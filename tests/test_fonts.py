"""HUD font defaults, upgrade behavior, and routing through the normal pipeline."""
import os
import threading
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from fldropper.catalog import CATALOG_REVISION, HUD_FONT_PATH
from fldropper.config import ConfigError, default_config, load, parse, resolve, save
from fldropper.discovery import install_candidates
from fldropper.routing import compatible
from fldropper.transfers import Job, run_jobs, scan


def fonts(config):
    return next(d for d in config.destinations if d.id == "zge-fonts")


@pytest.mark.parametrize("filename", ["Font.ttf", "Font.TTF", "Font.zfo", "Font.ZFO"])
def test_font_routes_copy_to_detected_install(tmp_path, filename):
    installation = tmp_path / "Image-Line/FL Studio 2026"
    target = installation / HUD_FONT_PATH
    target.mkdir(parents=True)
    (installation / "FL64.exe").touch()
    candidates = install_candidates([installation.parent])
    assert candidates == [installation]
    config = default_config()
    config.roots["fl_install"] = str(candidates[0])
    source = tmp_path / filename
    source.write_bytes(b"font contents")
    assert [d.id for d in compatible(config, source, automatic=True)] == ["zge-fonts"]
    base, resolved = resolve(config, fonts(config))
    assert (base, resolved) == (installation, target)
    cancel = threading.Event()
    package = scan(source, config.zip_limits, cancel)
    result = run_jobs([Job(package, base, resolved)], config.zip_limits, cancel,
                      lambda _: "skip", lambda _: None)
    assert result.copied == 1 and result.failed == 0
    assert (target / filename).read_bytes() == source.read_bytes() == b"font contents"


def test_font_resolution_follows_selected_install_and_respects_override(tmp_path):
    config = default_config()
    destination = fonts(config)
    with pytest.raises(ConfigError, match="fl install"):
        resolve(config, destination)
    for name in ("FL Studio 2025", "FL Studio 2026"):
        config.roots["fl_install"] = str(tmp_path / name)
        assert resolve(config, destination)[1] == tmp_path / name / HUD_FONT_PATH
    destination.root, destination.path = "absolute", str(tmp_path / "custom fonts")
    assert resolve(config, destination)[1] == tmp_path / "custom fonts"
    assert not destination.accepts(Path("Font.otf"))


def test_font_upgrade_adds_once_and_preserves_settings(tmp_path):
    path = tmp_path / "config.json"
    config = default_config()
    config.destinations.remove(fonts(config))
    config.extra["catalog_revision"] = 17
    config.extra["future"] = {"preserve": True}
    config.last_selection = "samples"
    config.roots["fl_install"] = str(tmp_path / "chosen installation")
    before = parse(config.to_dict()).to_dict()
    save(config, path)
    upgraded = load(path)
    assert fonts(upgraded).to_dict() == fonts(default_config()).to_dict()
    assert upgraded.roots == config.roots
    assert upgraded.last_selection == "samples"
    assert upgraded.extra["future"] == {"preserve": True}
    assert upgraded.extra["catalog_revision"] == CATALOG_REVISION
    without_new_entry = upgraded.to_dict()
    without_new_entry["destinations"] = [d for d in without_new_entry["destinations"] if d["id"] != "zge-fonts"]
    without_new_entry["catalog_revision"] = 17
    assert without_new_entry == before
    save(upgraded, path)
    assert load(path).to_dict() == upgraded.to_dict()
    upgraded.destinations.remove(fonts(upgraded))
    save(upgraded, path)
    assert not any(d.id == "zge-fonts" for d in load(path).destinations)


def test_font_upgrade_keeps_existing_customized_destination(tmp_path):
    path = tmp_path / "config.json"
    config = default_config()
    config.extra["catalog_revision"] = 17
    destination = fonts(config)
    destination.name = "My fonts"
    destination.root, destination.path = "absolute", str(tmp_path / "my fonts")
    destination.enabled = destination.automatic = False
    destination.extra["future"] = True
    save(config, path)
    upgraded = load(path)
    assert [d.to_dict() for d in upgraded.destinations if d.id == "zge-fonts"] == [destination.to_dict()]


def test_shipped_defaults_and_fresh_install_include_fonts(tmp_path):
    root = Path(__file__).resolve().parents[1]
    for config in (load(root / "example-config.json"), load(root / "fldropper/defaults.json"),
                   load(tmp_path / "new config.json")):
        assert fonts(config).to_dict() == fonts(default_config()).to_dict()
        assert not any(config.roots.values())


def test_upgraded_font_destination_in_ui_and_background_import(tmp_path):
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from fldropper.ui import MainWindow, create_application

    app = QApplication.instance() or create_application()
    path = tmp_path / "config.json"
    config = default_config()
    config.destinations.remove(fonts(config))
    config.extra["catalog_revision"] = 17
    config.roots["fl_install"] = str(tmp_path / "installation")
    target = Path(config.roots["fl_install"]) / HUD_FONT_PATH
    target.mkdir(parents=True)
    save(config, path)
    sources = [tmp_path / name for name in ("First.TTF", "Second.ZFO")]
    for source in sources:
        source.write_bytes(b"font data")
    window = MainWindow(path)
    try:
        assert window.destinations.findData("zge-fonts") >= 0
        window.import_paths(sources)
        deadline = time.monotonic() + 10
        while window.worker is not None and time.monotonic() < deadline:
            QTest.qWait(10)
            time.sleep(0.001)
        assert window.worker is None
        assert "2 copied" in window.status.text()
        assert window.last_drop_label.text() == "HUD font: Second.ZFO"
        for source in sources:
            assert (target / source.name).read_bytes() == source.read_bytes()
        assert fonts(load(path)).extensions == [".ttf", ".zfo"]
    finally:
        window.close()
        app.processEvents()
