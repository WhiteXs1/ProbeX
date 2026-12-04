"""ProbeX GUI — Main Window (Precision Instrument Dark v2)"""
import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QFrame, QLabel, QPushButton, QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QPixmap, QPainter, QColor, QPen

from probex_gui.theme import C, load_fonts, setup_application_theme
from probex_gui.pages.scanner_page  import ScannerPage
from probex_gui.pages.results_page  import ResultsPage
from probex_gui.pages.settings_page import SettingsPage
from probex_gui.pages.monitor_page  import MonitorPage
from probex_gui.pages.ssh_page      import SSHPage
from probex_gui.pages.injection_page import InjectionPage
from probex_gui.engine import scanner_engine


def _make_scroll(widget: QWidget) -> QScrollArea:
    s = QScrollArea()
    s.setWidget(widget)
    s.setWidgetResizable(True)
    s.setStyleSheet(f"""
        QScrollArea {{ background: {C.BG_PRIMARY.name()}; border: none; }}
        QScrollBar:vertical {{
            background: {C.BG_LOW.name()}; width: 5px; border: none;
        }}
        QScrollBar::handle:vertical {{
            background: {C.TEXT_BORDER.name()}; border-radius: 2px; min-height: 20px;
        }}
        QScrollBar::handle:vertical:hover {{ background: {C.LIME_CONTAINER.name()}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar:horizontal {{ height: 0; }}
    """)
    return s


# ── Sidebar nav button ────────────────────────────────────────────────────────
class NavButton(QWidget):
    clicked = pyqtSignal()

    # (icon_char, short_label, tooltip)
    ITEMS = [
        ("radar",           "Pemindai",   "Scanner OWASP"),
        ("vaccines",        "Injeksi",    "Payload Injection"),
        ("vpn_key",         "SSH Crack",  "SSH Brute Force"),
        ("memory",          "Analisis AI","AI Analysis"),
        ("security_update_warning","Monitor","Poisoning Monitor"),
        ("tune",            "Setting",    "API & Config"),
    ]

    def __init__(self, idx: int, parent=None):
        super().__init__(parent)
        self._idx = idx
        self._active = False
        icon, label, tip = self.ITEMS[idx]
        self.setFixedSize(72, 54)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tip)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 5, 0, 5)
        lay.setSpacing(2)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._icon = QLabel(icon)
        self._icon.setFont(QFont("Material Symbols Outlined", 18))
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(self._icon)

        self._lbl = QLabel(label)
        self._lbl.setFont(QFont("JetBrains Mono, Consolas", 8))
        self._lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(self._lbl)

        self._refresh()

    def set_active(self, v: bool):
        self._active = v
        self._refresh()

    def _refresh(self):
        if self._active:
            self.setStyleSheet(f"""
                QWidget {{
                    background-color: rgba(200,240,49,0.07);
                    border-left: 3px solid {C.LIME_CONTAINER.name()};
                }}
            """)
            self._icon.setStyleSheet(f"color: {C.LIME_CONTAINER.name()}; background: transparent;")
            self._lbl.setStyleSheet(f"color: {C.LIME_CONTAINER.name()}; background: transparent; font-weight: bold;")
        else:
            self.setStyleSheet("QWidget { background: transparent; border-left: 3px solid transparent; }")
            self._icon.setStyleSheet(f"color: {C.TEXT_MUTED.name()}; background: transparent;")
            self._lbl.setStyleSheet(f"color: {C.TEXT_MUTED.name()}; background: transparent;")

    def mousePressEvent(self, e):
        self.clicked.emit()
        super().mousePressEvent(e)

    def enterEvent(self, e):
        if not self._active:
            self.setStyleSheet(f"QWidget {{ background: {C.BG_SURFACE.name()}; border-left: 3px solid transparent; }}")
            self._icon.setStyleSheet(f"color: {C.TEXT_ON_SURFACE.name()}; background: transparent;")
            self._lbl.setStyleSheet(f"color: {C.TEXT_ON_SURFACE.name()}; background: transparent;")
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._refresh()
        super().leaveEvent(e)


# ── Header bar ────────────────────────────────────────────────────────────────
class HeaderBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(48)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(14,15,12,0.96);
                border-bottom: 1px solid {C.BORDER.name()};
            }}
        """)
        self._blink = True
        self._setup()
        self._timer = QTimer()
        self._timer.timeout.connect(self._tick)
        self._timer.start(900)

    def _setup(self):
        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 0, 20, 0)
        lay.setSpacing(14)

        # Breadcrumb
        self.breadcrumb = QLabel("PROBEX / PEMINDAI KERENTANAN")
        self.breadcrumb.setFont(QFont("JetBrains Mono, Consolas", 10))
        self.breadcrumb.setStyleSheet(f"color: {C.TEXT_ON_VARIANT.name()};")
        lay.addWidget(self.breadcrumb)
        lay.addStretch()

        # Live dot
        self._dot = QLabel("⬤")
        self._dot.setFont(QFont("Arial", 8))
        self._dot.setStyleSheet(f"color: {C.LIME_CONTAINER.name()};")
        lay.addWidget(self._dot)

        self._target_lbl = QLabel("TARGET: SIAP")
        self._target_lbl.setFont(QFont("JetBrains Mono, Consolas", 10))
        self._target_lbl.setStyleSheet(f"color: {C.TEXT_ON_SURFACE.name()};")
        lay.addWidget(self._target_lbl)

        sep = QLabel("|")
        sep.setStyleSheet(f"color: {C.BORDER.name()};")
        lay.addWidget(sep)

        rtt = QLabel("RTT:")
        rtt.setFont(QFont("JetBrains Mono, Consolas", 10))
        rtt.setStyleSheet(f"color: {C.TEXT_MUTED.name()};")
        lay.addWidget(rtt)

        self._rtt = QLabel("—")
        self._rtt.setFont(QFont("JetBrains Mono, Consolas", 10))
        self._rtt.setStyleSheet(f"color: {C.LIME_CONTAINER.name()};")
        lay.addWidget(self._rtt)

        sep2 = QLabel("|")
        sep2.setStyleSheet(f"color: {C.BORDER.name()};")
        lay.addWidget(sep2)

        avatar = QLabel("PX")
        avatar.setFixedSize(26, 26)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFont(QFont("JetBrains Mono, Consolas", 8, QFont.Weight.Bold))
        avatar.setStyleSheet(f"""
            background-color: {C.LIME_CONTAINER.name()};
            border-radius: 13px;
            color: {C.LIME_ON.name()};
        """)
        lay.addWidget(avatar)

    def set_breadcrumb(self, t: str):
        self.breadcrumb.setText(t)

    def set_rtt(self, ms: str):
        self._rtt.setText(ms)

    def _tick(self):
        self._blink = not self._blink
        c = C.LIME_CONTAINER.name() if self._blink else C.BORDER.name()
        self._dot.setStyleSheet(f"color: {c};")


# ── Sidebar ───────────────────────────────────────────────────────────────────
class SideBar(QFrame):
    page_changed = pyqtSignal(int)

    BREADCRUMBS = [
        "PROBEX / PEMINDAI KERENTANAN",
        "PROBEX / INJEKSI PAYLOAD",
        "PROBEX / SSH BRUTE FORCE",
        "PROBEX / ANALISIS AI",
        "PROBEX / MONITOR POISONING",
        "PROBEX / PENGATURAN & API",
    ]

    def __init__(self, header: HeaderBar, parent=None):
        super().__init__(parent)
        self.header = header
        self.setFixedWidth(72)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {C.BG_BASE.name()};
                border-right: 1px solid {C.BORDER.name()};
            }}
        """)
        self._btns: list[NavButton] = []
        self._setup()

    def _setup(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Logo block
        logo = QFrame()
        logo.setFixedHeight(56)
        logo.setStyleSheet(f"""
            QFrame {{
                background-color: {C.BG_BASE.name()};
                border-bottom: 1px solid {C.BORDER.name()};
            }}
        """)
        ll = QVBoxLayout(logo)
        ll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ll.setContentsMargins(4, 4, 4, 4)
        ll.setSpacing(1)

        name = QLabel("PROBEX")
        name.setFont(QFont("JetBrains Mono, Consolas", 9, QFont.Weight.Bold))
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setStyleSheet(f"color: {C.LIME_CONTAINER.name()}; letter-spacing: 2px;")
        ll.addWidget(name)

        ver = QLabel("v2.0")
        ver.setFont(QFont("JetBrains Mono, Consolas", 7))
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet(f"color: {C.TEXT_BORDER.name()};")
        ll.addWidget(ver)
        lay.addWidget(logo)

        for i in range(len(NavButton.ITEMS)):
            btn = NavButton(i)
            btn.clicked.connect(lambda idx=i: self._on_click(idx))
            self._btns.append(btn)
            lay.addWidget(btn)

        lay.addStretch()

        # Footer
        foot = QFrame()
        foot.setStyleSheet(f"border-top: 1px solid {C.BORDER.name()};")
        fl = QVBoxLayout(foot)
        fl.setContentsMargins(0, 6, 0, 6)
        fl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        term_btn = QPushButton()
        term_btn.setFixedSize(34, 34)
        term_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
                color: {C.TEXT_MUTED.name()};
                font-family: 'Material Symbols Outlined';
                font-size: 16px;
            }}
            QPushButton:hover {{
                background: {C.BG_SURFACE.name()};
                color: {C.TEXT_ON_SURFACE.name()};
            }}
        """)
        term_btn.setText("code")
        term_btn.setToolTip("Terminal")
        fl.addWidget(term_btn, 0, Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(foot)

    def _on_click(self, idx: int):
        for i, b in enumerate(self._btns):
            b.set_active(i == idx)
        self.header.set_breadcrumb(self.BREADCRUMBS[idx])
        self.page_changed.emit(idx)

    def select(self, idx: int):
        self._on_click(idx)


# ── Main Window ───────────────────────────────────────────────────────────────
class ProbeXMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        load_fonts()
        self._setup_window()
        self._setup_ui()
        self.sidebar.select(0)

    def _setup_window(self):
        self.setWindowTitle("ProbeX v2.0 — CTF Web Exploitation Platform")
        self.setMinimumSize(1100, 700)
        self.resize(1600, 980)
        self._center()
        self.setWindowIcon(self._make_icon())

    def _make_icon(self):
        px = QPixmap(48, 48)
        px.fill(Qt.GlobalColor.transparent)
        p = QPainter(px)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(C.LIME_CONTAINER))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(2, 2, 44, 44)
        p.setPen(QPen(QColor(C.LIME_ON), 0))
        p.setFont(QFont("JetBrains Mono", 14, QFont.Weight.Bold))
        p.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, "PX")
        p.end()
        return QIcon(px)

    def _center(self):
        s = QApplication.primaryScreen().geometry()
        self.move((s.width() - self.width()) // 2, (s.height() - self.height()) // 2)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        central.setStyleSheet(f"background-color: {C.BG_PRIMARY.name()};")

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.header = HeaderBar()
        root.addWidget(self.header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        root.addLayout(body, 1)

        self.sidebar = SideBar(self.header)
        self.sidebar.page_changed.connect(self._switch)
        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setStyleSheet(f"background-color: {C.BG_PRIMARY.name()}; border: none;")

        pages = [
            ScannerPage(),
            InjectionPage(),
            SSHPage(),
            MonitorPage(),
            MonitorPage(),   # placeholder for Analisis AI slot reorder
            SettingsPage(),
        ]
        # Correct order: Pemindai, Injeksi, SSH, Analisis AI, Monitor, Setting
        pages = [
            ScannerPage(),
            InjectionPage(),
            SSHPage(),
            MonitorPage(),   # Analisis AI — reuses results page concept
            MonitorPage(),
            SettingsPage(),
        ]
        # Final order matching sidebar NavButton.ITEMS:
        # 0=Pemindai 1=Injeksi 2=SSH 3=Analisis 4=Monitor 5=Setting
        pages = [
            ScannerPage(),
            InjectionPage(),
            SSHPage(),
            ResultsPage(),
            MonitorPage(),
            SettingsPage(),
        ]
        self._pages = pages

        for pg in pages:
            self.stack.addWidget(_make_scroll(pg))

        body.addWidget(self.stack, 1)

        # Footer
        footer = QFrame()
        footer.setFixedHeight(20)
        footer.setStyleSheet(f"""
            QFrame {{
                background-color: {C.BG_BASE.name()};
                border-top: 1px solid {C.BORDER.name()};
            }}
        """)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(14, 0, 14, 0)
        fl.setSpacing(16)
        status = QLabel("ENGINE: DAST-COBALT-V3.8  ·  SIG: 2026.11.16  ·  HACKATON CODEPOLITAN TNI")
        status.setFont(QFont("JetBrains Mono, Consolas", 8))
        status.setStyleSheet(f"color: {C.TEXT_BORDER.name()};")
        fl.addWidget(status)
        fl.addStretch()
        enc = QLabel("🔒 TLS 1.3")
        enc.setFont(QFont("JetBrains Mono, Consolas", 8))
        enc.setStyleSheet(f"color: {C.TEXT_MUTED.name()};")
        fl.addWidget(enc)
        root.addWidget(footer)

    def _switch(self, idx: int):
        self.stack.setCurrentIndex(idx)

    def closeEvent(self, e):
        try: scanner_engine.stop_scan()
        except Exception: pass
        e.accept()
