"""Application entry point and Qt bootstrap."""

from __future__ import annotations

import ctypes
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication

from .config import APP_NAME, APP_SLUG, APP_VERSION, AUTHOR, resource_path
from .main_window import MainWindow
from .theme import application_font, build_stylesheet


def _configure_windows_taskbar() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(  # type: ignore[attr-defined]
            f"BT2.{APP_SLUG}"
        )
    except Exception:
        pass


def main() -> int:
    _configure_windows_taskbar()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(AUTHOR)
    app.setFont(application_font())
    app.setStyleSheet(build_stylesheet())

    icon_path = resource_path("assets", "app_icon.ico")
    if not icon_path.exists():
        icon_path = resource_path("assets", "app_icon.png")
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()
    window.show()
    return app.exec()
