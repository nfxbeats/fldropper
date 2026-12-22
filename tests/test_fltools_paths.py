from pathlib import Path
import subprocess
import sys

from fltools import CONTENT_LOCATIONS, Location, discover_roots
from fltools import paths as discovery
from fldropper.config import default_config


def test_known_paths_and_shared_catalog(monkeypatch, tmp_path):
    monkeypatch.setattr(discovery, "root_candidates", lambda: [])
    install, shared = tmp_path / "Install", tmp_path / "Image-Line"
    paths = discover_roots(fl_install=install, shared_data=shared)
    assert paths.user_data == shared / "FL Studio"
    assert paths.location("zge") == shared / "ZGameEditor Visualizer/Effects"
    assert paths.location("preset-sytrus") == paths.user_data / "Presets/Plugin presets/Generators/Sytrus"
    assert paths.location("zge-fonts").is_relative_to(install)
    assert paths.plugin_presets("Patcher", kind="effect") == {"preset-patcher": paths.location("preset-patcher")}
    assert len(paths.plugin_presets("Patcher")) == 2
    assert paths.known_locations(extension="ZGEProj") == {"zge": paths.location("zge")}
    assert paths.known_locations(existing_only=True) == {}
    assert not shared.exists()
    paths.location("zge").mkdir(parents=True)
    assert paths.known_locations(existing_only=True) == {"zge": paths.location("zge")}
    ids = [entry.id for entry in CONTENT_LOCATIONS]
    assert len(ids) == len(set(ids))
    assert {location.value for location in Location} == set(ids)
    assert paths.location(Location.ZGE_PROJECTS) == paths.location("zge")
    assert paths.location(Location.SYTRUS_PRESETS) == paths.location("preset-sytrus")
    assert set(paths.search_locations("zge")) == {"zge", "zge-fonts", "visualizer"}
    assert paths.search_locations("sytrus") == {"preset-sytrus": paths.location(Location.SYTRUS_PRESETS)}
    for dest in default_config().destinations:
        if dest.root != "absolute":
            assert paths.location(dest.id) == paths.as_dict()[dest.root] / dest.path


def test_ambiguous_roots_and_custom_override(monkeypatch, tmp_path):
    install = tmp_path / "Install"
    shared = tmp_path / "Image-Line"
    candidates = [("fl_install", install, "source"), ("fl_install", tmp_path / "Other", "source"),
                  ("user_data", shared / "FL Studio", "source"), ("shared_data", shared, "source")]
    monkeypatch.setattr(discovery, "root_candidates", lambda: candidates)
    paths = discover_roots()
    assert paths.fl_install is None
    assert paths.location("zge-fonts") is None
    assert paths.candidates == tuple(candidates)
    paths = discover_roots(fl_install=install, user_data=tmp_path / "Custom")
    assert paths.fl_install == install
    assert paths.user_data == tmp_path / "Custom"
    assert paths.shared_data is None


def test_windows_documents_parent_is_shared_root(monkeypatch, tmp_path):
    shared = tmp_path / "Image-Line"
    user = shared / "FL Studio"
    user.mkdir(parents=True)
    monkeypatch.setattr(discovery.sys, "platform", "win32")
    monkeypatch.setattr(discovery, "registry_candidates", lambda **_: [])
    monkeypatch.setattr(discovery, "documents_folder", lambda: tmp_path)
    monkeypatch.setattr(discovery, "installation_suggestions", lambda: [])
    paths = discover_roots()
    assert paths.user_data == user
    assert paths.shared_data == shared


def test_package_requires_no_app_or_third_party_imports():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, "-S", "-c",
                             "import sys, fltools; assert 'fldropper' not in sys.modules; assert fltools.inspect_bytes(b'').reason"],
                            cwd=root, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
