#!/usr/bin/env python3
"""
ProbeX GUI v2.0 — CTF Web Exploitation Platform
================================================
Hackaton Codepolitan TNI — Web Exploitation Track

Usage:
    python3 run_gui.py
    python3 -m probex_gui
"""
import sys, os, signal, traceback
from pathlib import Path

# Add ProbeX core to path
sys.path.insert(0, str(Path(__file__).parent.parent / "extracted_probe" / "ProbeX"))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer

from probex_gui.theme import setup_application_theme
from probex_gui.main_window import ProbeXMainWindow
from probex_gui.engine import scanner_engine, ssh_engine, injection_engine, monitor_engine


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    app.setApplicationName("ProbeX")
    app.setApplicationVersion("2.0.0")
    app.setOrganizationName("ProbeX Security")

    setup_application_theme(app)

    # Graceful shutdown
    def _sig(signum, frame):
        for eng in (scanner_engine, ssh_engine, injection_engine, monitor_engine):
            try: eng.stop_scan() if hasattr(eng, 'stop_scan') else None
            except Exception: pass
        app.quit()
    signal.signal(signal.SIGINT,  _sig)
    signal.signal(signal.SIGTERM, _sig)
    t = QTimer(); t.start(500); t.timeout.connect(lambda: None)

    win = ProbeXMainWindow()
    win.show()
    code = app.exec()

    for eng in (scanner_engine, ssh_engine, injection_engine, monitor_engine):
        try: eng.cleanup()
        except Exception: pass

    sys.exit(code)


if __name__ == "__main__":
    main()
