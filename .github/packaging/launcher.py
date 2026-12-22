"""Frozen-only entry point; source launches retain their existing behavior."""
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication
from fldropper import config


def packaged_config_path() -> Path:
    return Path(QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppConfigLocation)) / "config.json"


# Do this before ui imports default_config_path. Never write into the bundle.
QApplication.setOrganizationName("FLDropper")
QApplication.setApplicationName("FLDropper")
config.default_config_path = packaged_config_path

if "--packaging-smoke-test" in sys.argv:
    from fltools import inspect_bytes, FLPaths
    from tempfile import TemporaryDirectory
    from fldropper.branding import APP_IMAGE
    from fldropper.ui import MainWindow, create_application
    app = create_application()
    assert inspect_bytes(b"").reason
    assert FLPaths().location("preset-sytrus") is None
    assert APP_IMAGE.is_file(), "Missing packaged artwork"
    with TemporaryDirectory() as temporary:
        config_path = Path(temporary) / "config.json"
        generated = config.load(config_path)
        assert any(d.id == "zge-fonts" for d in generated.destinations)
        assert any(d.id == "preset-albino3" for d in generated.destinations)
        window = MainWindow(config_path=config_path)
        window.show()
        app.processEvents()
        assert config_path.is_file(), "Missing generated configuration"
        window.close()
else:
    from fldropper.ui import main
    main()
