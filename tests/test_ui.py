"""Compact main window, contextual import controls, and settings navigation."""
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from fldropper import ui
from fldropper.config import default_config, load


@pytest.fixture
def app():
    return QApplication.instance() or ui.create_application()


def test_idle_and_details_keep_window_size(app, tmp_path):
    window = ui.MainWindow(tmp_path / "config.json")
    window.show()
    app.processEvents()
    try:
        size = window.size()
        assert window.last_drop_label.isHidden()
        assert window.progress.isHidden()
        assert window.cancel_button.isHidden()
        assert window.open_button.isHidden()
        assert window.details_button.isHidden()
        window.details.appendPlainText("Copied preset.fst")
        assert window.details_button.isVisible()
        QTest.mouseClick(window.details_button, ui.Qt.MouseButton.LeftButton)
        app.processEvents()
        assert window.details_dialog.isVisible()
        assert window.size() == size
        window.details_dialog.close()
        assert not window.details_dialog.isVisible()
        assert window.details.toPlainText() == "Copied preset.fst"
    finally:
        window.close()


def test_worker_cancel_shows_and_clears_contextual_controls(app, tmp_path):
    window = ui.MainWindow(tmp_path / "config.json")
    window.show()
    size = window.size()
    finished = []
    try:
        window.start_worker(lambda worker: worker.cancel.wait(5), finished.append)
        app.processEvents()
        assert window.progress.isVisible()
        assert window.cancel_button.isVisible()
        assert not window.drop.isEnabled()
        QTest.mouseClick(window.cancel_button, ui.Qt.MouseButton.LeftButton)
        deadline = time.monotonic() + 5
        while window.worker is not None and time.monotonic() < deadline:
            QTest.qWait(10)
        assert window.worker is None
        assert finished == [True]
        assert window.progress.isHidden()
        assert window.cancel_button.isHidden()
        assert window.drop.isEnabled()
        assert window.size() == size
    finally:
        if window.worker is not None:
            window.worker.cancel.set()
            window.worker.wait(5000)
            app.processEvents()
        window.close()


def test_manage_destinations_preserves_selection(app, monkeypatch, tmp_path):
    path = tmp_path / "config.json"
    window = ui.MainWindow(path)
    opened = []
    def settings_exec(dialog):
        opened.append(dialog.tabs.tabText(dialog.tabs.currentIndex()))
        return QDialog.DialogCode.Rejected
    monkeypatch.setattr(ui.Settings, "exec", settings_exec)
    try:
        window.destinations.setCurrentIndex(window.destinations.findData("__manage__"))
        assert opened == ["Destinations"]
        assert window.destinations.currentData() == "auto"
        assert window.config.last_selection == load(path).last_selection == "auto"
    finally:
        window.close()


def test_settings_tabs_search_and_plugin_folder_cancel(app, monkeypatch, tmp_path):
    original = default_config()
    path = tmp_path / "config.json"
    dialog = ui.Settings(original, path)
    try:
        assert [dialog.tabs.tabText(i) for i in range(dialog.tabs.count())] == ["Folders", "Destinations", "Advanced"]
        assert dialog.tabs.widget(0).isAncestorOf(dialog.roots["fl_install"])
        assert dialog.tabs.widget(1).isAncestorOf(dialog.table)
        assert dialog.tabs.widget(2).isAncestorOf(dialog.always_replace)
        dialog.destination_search.setText(".zfo")
        visible = [dialog.table.item(row, 0).text() for row in range(dialog.table.rowCount())
                   if not dialog.table.isRowHidden(row)]
        assert visible == ["ZGameEditor HUD fonts"]
        dialog.destination_search.clear()
        assert not any(dialog.table.isRowHidden(row) for row in range(dialog.table.rowCount()))
        monkeypatch.setattr(ui.QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
        monkeypatch.setattr(ui.QInputDialog, "getText", lambda *args: ("My Plugin", True))
        dialog.add_plugin_folder()
        assert dialog.config.destinations[-1].extra["plugin_name"] == "My Plugin"
        assert dialog.config.destinations[-1].path == str(tmp_path)
        assert len(dialog.config.destinations) == len(original.destinations) + 1
        dialog.reject()
        assert not path.exists()
        assert not any(d.name == "My Plugin" for d in original.destinations)
    finally:
        dialog.close()
