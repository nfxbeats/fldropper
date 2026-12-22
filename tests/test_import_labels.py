"""Non-plugin imports must not display a plugin-identification failure."""
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from fldropper.config import Destination, default_config, save
from fldropper.ui import MainWindow, create_application


@pytest.mark.parametrize("filename,label", [
    ("Font.TTF", "HUD font"), ("Font.ZFO", "HUD font"),
    ("sound.wav", "File"), ("image.png", "File"), ("notes.txt", "File"),
    ("song.flp", "File"), ("object.zgeproj", "File"),
    ("score.fsc", "Score/MIDI file"), ("notes.mid", "Score/MIDI file"),
    ("envelope.chenv", "Channel envelope"),
])
def test_non_plugin_copy_has_neutral_or_content_specific_label(tmp_path, filename, label):
    app = QApplication.instance() or create_application()
    source = tmp_path / filename
    source.write_bytes(b"content copied without execution")
    target = tmp_path / "target"
    target.mkdir()
    config = default_config()
    config.destinations = [Destination("custom", "General content", [], path=str(target), automatic=False)]
    config.last_selection = "custom"
    config_path = tmp_path / "config.json"
    save(config, config_path)
    window = MainWindow(config_path)
    try:
        size = window.size()
        window.import_paths([source])
        deadline = time.monotonic() + 10
        while window.worker is not None and time.monotonic() < deadline:
            QTest.qWait(10)
            time.sleep(0.001)
        assert window.worker is None
        assert "1 copied" in window.status.text()
        assert (target / filename).read_bytes() == source.read_bytes()
        assert window.last_drop_label.text() == f"{label}: {filename}"
        assert "Plugin not identified" not in window.details.toPlainText()
        assert not window.last_drop_label.isHidden()
        assert window.progress.isHidden() and window.cancel_button.isHidden()
        assert not window.open_button.isHidden()
        assert window.result_target == target
        assert window.size() == size
    finally:
        window.close()
        app.processEvents()
