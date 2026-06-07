from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from app.config import load_config, setup_logging
from app.ui.main_window import MainWindow


def main() -> int:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting Score to MusicXML application")

    app = QApplication(sys.argv)
    app.setApplicationName("Score to MusicXML")
    app.setOrganizationName("Local")

    config = load_config()
    window = MainWindow(config=config)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
