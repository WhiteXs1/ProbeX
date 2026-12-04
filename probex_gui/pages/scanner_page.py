"""ProbeX GUI — Scanner Page (Precision Instrument Dark v2)"""
from typing import Dict, Any
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QTextEdit, QButtonGroup, QMessageBox, QScrollArea,
    QSizePolicy,
)
from PyQt6.QtGui import QTextCursor, QFont, QColor
from PyQt6.QtCore import Qt, QTimer

from probex_gui.theme import C, btn_lime, btn_secondary, btn_danger, card, table_style, terminal_style, scrollbar_style, checkbox_style
from probex_gui.engine import scanner_engine, ScanResult, ScanSession

# ── Severity color map ────────────────────────────────────────────────────────
SEV = {
    "Critical": C.SEV_CRITICAL.name(), "High": C.SEV_HIGH.name(),
    "TINGGI": C.SEV_HIGH.name(),       "Medium": C.SEV_MEDIUM.name(),
    "SEDANG": C.SEV_MEDIUM.name(),     "Low": C.SEV_LOW.name(),
    "RENDAH": C.SEV_LOW.name(),
}

MODULES = [
    ("Broken Access Control / IDOR",        "A01:2021", "TINGGI",     "broken_access_control"),
    ("Injeksi (SQLi / NoSQL / Command)",     "A03:2021", "TINGGI",     "injection"),
    ("Server-Side Request Forgery (SSRF)",   "A10:2021", "TINGGI",     "ssrf"),
    ("Authentication & Session Flaws",       "A07:2021", "TINGGI",     "auth_flaws"),
    ("Cross-Site Scripting (XSS)",           "A03:2021", "SEDANG",     "xss"),
    ("Security Misconfiguration",            "A05:2021", "SEDANG",     "misconfig"),
    ("Sensitive Data Exposure",              "A02:2021", "SEDANG",     "sensitive_data"),
    ("Business Logic Flaw",                  "A04:2021", "BERVARIASI", "business_logic"),
]

MODULE_ENGINE_MAP = {
    "broken_access_control": "Broken Access Control / IDOR",
    "injection":             "Injeksi (SQLi / NoSQL / Command)",
    "ssrf":                  "Server-Side Request Forgery (SSRF)",
    "auth_flaws":            "Authentication & Session Flaws",
    "xss":                   "Cross-Site Scripting (XSS)",
    "misconfig":             "Security Misconfiguration",
    "sensitive_data":        "Sensitive Data Exposure",
    "business_logic":        "Business Logic Flaw",
}

def _lbl(text, font_size=10, color=None, bold=False, mono=False):
    l = QLabel(text)
    fam = "JetBrains Mono, Consolas" if mono else "Geist, Segoe UI, Arial"
    w = QFont.Weight.Bold if bold else QFont.Weight.Normal
    l.setFont(QFont(fam, font_size, w))
    l.setStyleSheet(f"color: {color or C.TEXT_ON_SURFACE.name()}; background: transparent;")
    return l

def _seg_btn(text, active=False):
    b = QPushButton(text)
    b.setCheckable(True)
    b.setChecked(active)
    b.setFont(QFont("JetBrains Mono, Consolas", 10))
    b.setFixedHeight(26)
    b.setStyleSheet(f"""
        QPushButton {{
            background: {'#2a2a27' if active else 'transparent'};
            border: {'1px solid ' + C.LIME_CONTAINER.name() if active else 'none'};
            color: {C.LIME_CONTAINER.name() if active else C.TEXT_MUTED.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 10px; border-radius: 3px; padding: 0 10px;
        }}
        QPushButton:hover {{ color: {C.TEXT_ON_SURFACE.name()}; background: {C.BG_HIGH.name()}; }}
        QPushButton:checked {{
            background: {C.BG_HIGH.name()};
            border: 1px solid {C.LIME_CONTAINER.name()};
            color: {C.LIME_CONTAINER.name()};
        }}
    """)
    return b


class ModuleRow(QFrame):
    def __init__(self, name, owasp, sev, key, parent=None):
        super().__init__(parent)
        self.key = key
        clr = C.SEV_HIGH.name() if sev == "TINGGI" else (C.SEV_MEDIUM.name() if sev == "SEDANG" else C.SEV_INFO.name())
        self.setFixedHeight(50)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QFrame {{
                background: transparent;
                border-bottom: 1px solid rgba(42,44,38,0.6);
            }}
            QFrame:hover {{ background: {C.BG_HIGH.name()}; }}
        """)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 12, 0)
        lay.setSpacing(0)

        bar = QFrame()
        bar.setFixedWidth(3)
        bar.setStyleSheet(f"background: {clr}; border: none;")
        lay.addWidget(bar)

        txt = QVBoxLayout()
        txt.setContentsMargins(10, 6, 0, 6)
        txt.setSpacing(1)
        n = QLabel(name)
        n.setFont(QFont("JetBrains Mono, Consolas", 11, QFont.Weight.Medium))
        n.setStyleSheet(f"color: {C.TEXT_PRIMARY.name()}; background: transparent;")
        txt.addWidget(n)
        o = QLabel(owasp)
        o.setFont(QFont("JetBrains Mono, Consolas", 9))
        o.setStyleSheet(f"color: {C.TEXT_BORDER.name()}; background: transparent;")
        txt.addWidget(o)
        lay.addLayout(txt, 1)

        s_lbl = QLabel(sev)
        s_lbl.setFont(QFont("JetBrains Mono, Consolas", 10, QFont.Weight.Bold))
        s_lbl.setStyleSheet(f"color: {clr}; background: transparent;")
        lay.addWidget(s_lbl)

        self.checkbox = QCheckBox()
        self.checkbox.setChecked(True)
        self.checkbox.setStyleSheet(checkbox_style())
        lay.addWidget(self.checkbox)


class ScannerPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_scanning = False
        self._high = self._med = self._var = self._safe = 0
        self.module_rows: Dict[str, ModuleRow] = {}
        # Low memory limits
        self._max_terminal_lines = 500
        self._max_findings_rows = 200
        self._setup_ui()
        self._connect_engine()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        # ── Hero header ──────────────────────────────────────────────────────
        hdr = QWidget()
        hdr.setStyleSheet("background: transparent;")
        hl = QVBoxLayout(hdr)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(3)

        badge_row = QHBoxLayout()
        dot = QFrame(); dot.setFixedSize(6, 6)
        dot.setStyleSheet(f"background: {C.LIME_CONTAINER.name()}; border: none;")
        badge_row.addWidget(dot)
        badge_row.addWidget(_lbl("Modul Penetrasi Aktif · Target Pipeline", 10,
                                  C.LIME.name(), mono=True))
        badge_row.addStretch()
        hl.addLayout(badge_row)

        title = QLabel("Pindai Website")
        title.setFont(QFont("Geist, Segoe UI, Arial", 24, QFont.Weight.DemiBold))
        title.setStyleSheet(f"color: {C.TEXT_PRIMARY.name()}; letter-spacing: -0.5px;")
        hl.addWidget(title)

        sub = QLabel("Analisis kerentanan OWASP Top 10 dengan emulasi payload deterministik dan pemetaan endpoint presisi.")
        sub.setFont(QFont("Geist, Segoe UI, Arial", 13))
        sub.setStyleSheet(f"color: {C.TEXT_ON_VARIANT.name()};")
        hl.addWidget(sub)
        root.addWidget(hdr)

        # ── Scan input bar ───────────────────────────────────────────────────
        input_frame = QFrame()
        input_frame.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_LOW.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 6px;
            }}
        """)
        il = QHBoxLayout(input_frame)
        il.setContentsMargins(5, 5, 5, 5)
        il.setSpacing(4)

        self.protocol_combo = QComboBox()
        self.protocol_combo.addItems(["https://", "http://"])
        self.protocol_combo.setFixedSize(90, 36)
        self.protocol_combo.setFont(QFont("JetBrains Mono, Consolas", 11, QFont.Weight.Bold))
        self.protocol_combo.setStyleSheet(f"""
            QComboBox {{
                background: {C.BG_SURFACE.name()};
                border: none; border-radius: 4px;
                color: {C.LIME_CONTAINER.name()};
                font-weight: 700; padding: 0 8px;
            }}
            QComboBox::drop-down {{ border: none; width: 0; }}
            QComboBox QAbstractItemView {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                color: {C.TEXT_ON_SURFACE.name()};
            }}
        """)
        il.addWidget(self.protocol_combo)

        self.target_input = QLineEdit()
        self.target_input.setPlaceholderText("target-domain.id/api/v2")
        self.target_input.setFixedHeight(36)
        self.target_input.setFont(QFont("JetBrains Mono, Consolas", 12))
        self.target_input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent; border: none;
                color: {C.TEXT_PRIMARY.name()};
                font-family: 'JetBrains Mono', Consolas, monospace;
                font-size: 12px; padding: 0 8px;
            }}
        """)
        self.target_input.returnPressed.connect(self._start_scan)
        il.addWidget(self.target_input, 1)

        self.start_btn = QPushButton("MULAI PINDAI  →")
        self.start_btn.setFixedHeight(36)
        self.start_btn.setFont(QFont("JetBrains Mono, Consolas", 11, QFont.Weight.Bold))
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_btn.setStyleSheet(btn_lime())
        self.start_btn.clicked.connect(self._start_scan)
        il.addWidget(self.start_btn)
        root.addWidget(input_frame)

        # Auth checkbox
        auth_row = QHBoxLayout()
        self.auth_check = QCheckBox("Saya memiliki otorisasi penuh untuk melakukan penetrasi pada target ini.")
        self.auth_check.setChecked(True)
        self.auth_check.setFont(QFont("JetBrains Mono, Consolas", 11))
        self.auth_check.setStyleSheet(checkbox_style())
        auth_row.addWidget(self.auth_check)
        auth_row.addStretch()
        fmt_lbl = _lbl("FORMAT: FQDN / CIDR IPv4", 10, C.TEXT_MUTED.name(), mono=True)
        auth_row.addWidget(fmt_lbl)
        root.addLayout(auth_row)

        # Low memory mode checkbox
        lowmem_row = QHBoxLayout()
        self.low_memory_check = QCheckBox("Mode Hemat Memori (RAM < 4GB) — batas baris log & tabel")
        self.low_memory_check.setChecked(False)
        self.low_memory_check.setFont(QFont("JetBrains Mono, Consolas", 10))
        self.low_memory_check.setStyleSheet(checkbox_style())
        lowmem_row.addWidget(self.low_memory_check)
        lowmem_row.addStretch()
        root.addLayout(lowmem_row)

        # ── Config row ───────────────────────────────────────────────────────
        cfg_row = QHBoxLayout()
        cfg_row.setSpacing(10)
        cfg_row.addWidget(self._build_mode_card())
        cfg_row.addWidget(self._build_rate_card())
        cfg_row.addWidget(self._build_depth_card())
        root.addLayout(cfg_row)

        # ── Main workspace ───────────────────────────────────────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background: " + C.BORDER.name() + "; width: 1px; }")
        splitter.setHandleWidth(1)

        splitter.addWidget(self._build_left())
        splitter.addWidget(self._build_right())
        splitter.setSizes([420, 780])
        root.addWidget(splitter, 1)

    # ── Config cards ─────────────────────────────────────────────────────────
    def _config_card(self, title, hint=""):
        f = QFrame()
        f.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        lay = QVBoxLayout(f)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(5)
        hdr = QHBoxLayout()
        hdr.addWidget(_lbl(title, 10, C.TEXT_MUTED.name(), mono=True))
        hdr.addStretch()
        if hint:
            hdr.addWidget(_lbl(hint, 10, C.LIME.name(), mono=True))
        lay.addLayout(hdr)
        return f, lay

    def _build_mode_card(self):
        f, lay = self._config_card("MODE INSPEKSI", "AKTIF")
        btn_row = QFrame()
        btn_row.setStyleSheet(f"background: {C.BG_BASE.name()}; border-radius: 3px; padding: 2px;")
        br = QHBoxLayout(btn_row)
        br.setContentsMargins(2, 2, 2, 2)
        br.setSpacing(2)
        self._mode_group = QButtonGroup(self)
        for txt, active in [("Dinamis (DAST)", True), ("Statis (SAST)", False)]:
            b = _seg_btn(txt, active)
            self._mode_group.addButton(b)
            br.addWidget(b)
        lay.addWidget(btn_row)
        return f

    def _build_rate_card(self):
        f, lay = self._config_card("THROTTLING")
        self._rate_lbl = _lbl("50 req/dtk", 10, C.TEXT_ON_VARIANT.name(), mono=True)
        lay.itemAt(0).layout().addWidget(self._rate_lbl)
        btn_row = QFrame()
        btn_row.setStyleSheet(f"background: {C.BG_BASE.name()}; border-radius: 3px; padding: 2px;")
        br = QHBoxLayout(btn_row)
        br.setContentsMargins(2, 2, 2, 2)
        br.setSpacing(2)
        self._rate_group = QButtonGroup(self)
        for txt, val in [("10 r/s", 10), ("50 r/s", 50), ("200 r/s", 200)]:
            b = _seg_btn(txt, val == 50)
            b.setProperty("val", val)
            b.clicked.connect(lambda _, v=val: self._rate_lbl.setText(f"{v} req/dtk"))
            self._rate_group.addButton(b)
            br.addWidget(b)
        lay.addWidget(btn_row)
        return f

    def _build_depth_card(self):
        f, lay = self._config_card("KEDALAMAN CRAWL", "L3 · Optimum")
        btn_row = QFrame()
        btn_row.setStyleSheet(f"background: {C.BG_BASE.name()}; border-radius: 3px; padding: 2px;")
        br = QHBoxLayout(btn_row)
        br.setContentsMargins(2, 2, 2, 2)
        br.setSpacing(2)
        self._depth_group = QButtonGroup(self)
        for txt, val in [("L1 · Cepat", 1), ("L3 · Rekom.", 3), ("L5 · Teliti", 5)]:
            b = _seg_btn(txt, val == 3)
            b.setProperty("val", val)
            self._depth_group.addButton(b)
            br.addWidget(b)
        lay.addWidget(btn_row)
        return f

    # ── Left panel: modules ───────────────────────────────────────────────────
    def _build_left(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(8)

        # Module list card
        mod_frame = QFrame()
        mod_frame.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        ml = QVBoxLayout(mod_frame)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)

        # Module header
        mh = QFrame()
        mh.setFixedHeight(38)
        mh.setStyleSheet(f"background: {C.BG_LOW.name()}; border-bottom: 1px solid {C.BORDER.name()}; border-radius: 0;")
        mhl = QHBoxLayout(mh)
        mhl.setContentsMargins(12, 0, 12, 0)
        mhl.setSpacing(8)
        mhl.addWidget(_lbl("Jenis Celah", 14, C.TEXT_PRIMARY.name()))
        self._module_count_lbl = QLabel("8/8 Aktif")
        self._module_count_lbl.setFont(QFont("JetBrains Mono, Consolas", 10))
        self._module_count_lbl.setStyleSheet(f"""
            color: {C.LIME_CONTAINER.name()};
            background: rgba(200,240,49,0.08);
            border: 1px solid rgba(200,240,49,0.3);
            border-radius: 3px;
            padding: 1px 6px;
        """)
        mhl.addWidget(self._module_count_lbl)
        mhl.addStretch()
        owasp_lbl = _lbl("OWASP TOP 10", 10, C.TEXT_MUTED.name(), mono=True)
        mhl.addWidget(owasp_lbl)
        ml.addWidget(mh)

        for name, owasp, sev, key in MODULES:
            row = ModuleRow(name, owasp, sev, key)
            row.checkbox.stateChanged.connect(self._update_module_count)
            self.module_rows[key] = row
            ml.addWidget(row)

        lay.addWidget(mod_frame)

        # Advanced options collapsible
        adv = self._build_adv_panel()
        lay.addWidget(adv)
        lay.addStretch()
        return w

    def _build_adv_panel(self):
        f = QFrame()
        f.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        fl = QVBoxLayout(f)
        fl.setContentsMargins(12, 10, 12, 10)
        fl.setSpacing(8)

        fl.addWidget(_lbl("PARAMETER LANJUTAN", 10, C.TEXT_MUTED.name(), mono=True))

        def row(label, widget):
            r = QHBoxLayout()
            r.addWidget(_lbl(label, 11, C.TEXT_ON_VARIANT.name()))
            r.addStretch()
            r.addWidget(widget)
            fl.addLayout(r)

        spin_ss = f"""
            QSpinBox, QDoubleSpinBox {{
                background: {C.BG_BASE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 3px;
                color: {C.TEXT_ON_SURFACE.name()};
                font-family: 'JetBrains Mono', Consolas, monospace;
                font-size: 11px; padding: 0 6px;
            }}
            QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {C.LIME_CONTAINER.name()}; }}
            QSpinBox::up-button, QSpinBox::down-button,
            QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; }}
        """

        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, 50); self.threads_spin.setValue(5)
        self.threads_spin.setFixedSize(70, 28); self.threads_spin.setStyleSheet(spin_ss)
        row("Threads", self.threads_spin)

        self.delay_spin = QDoubleSpinBox()
        self.delay_spin.setRange(0.0, 30.0); self.delay_spin.setValue(0.5)
        self.delay_spin.setSingleStep(0.5)
        self.delay_spin.setFixedSize(70, 28); self.delay_spin.setStyleSheet(spin_ss)
        row("Jeda (s)", self.delay_spin)

        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(1, 120); self.timeout_spin.setValue(10)
        self.timeout_spin.setFixedSize(70, 28); self.timeout_spin.setStyleSheet(spin_ss)
        row("Timeout (s)", self.timeout_spin)

        for text, attr, default in [
            ("Mode Aman",       "safe_mode_check",        True),
            ("Ikuti Redirect",  "follow_redirects_check", True),
            ("Verifikasi SSL",  "verify_ssl_check",       True),
        ]:
            cb = QCheckBox(text)
            cb.setChecked(default)
            cb.setFont(QFont("JetBrains Mono, Consolas", 11))
            cb.setStyleSheet(checkbox_style())
            setattr(self, attr, cb)
            fl.addWidget(cb)

        return f

    # ── Right panel: live scan output ─────────────────────────────────────────
    def _build_right(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 0, 0, 0)
        lay.setSpacing(10)

        # Progress card
        prog_frame = QFrame()
        prog_frame.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        pfl = QVBoxLayout(prog_frame)
        pfl.setContentsMargins(14, 12, 14, 12)
        pfl.setSpacing(8)

        top_row = QHBoxLayout()
        title_lbl = _lbl("PEMINDAIAN AKTIF", 11, C.TEXT_PRIMARY.name(), bold=True, mono=True)
        top_row.addWidget(title_lbl)
        top_row.addStretch()

        self._progress_lbl = QLabel("0%")
        self._progress_lbl.setFont(QFont("JetBrains Mono, Consolas", 22, QFont.Weight.Bold))
        self._progress_lbl.setStyleSheet(f"color: {C.LIME_CONTAINER.name()}; background: transparent;")
        top_row.addWidget(self._progress_lbl)

        self.stop_btn = QPushButton("HENTIKAN")
        self.stop_btn.setFixedHeight(30)
        self.stop_btn.setFont(QFont("JetBrains Mono, Consolas", 10, QFont.Weight.Bold))
        self.stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stop_btn.setStyleSheet(btn_danger())
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_scan)
        top_row.addWidget(self.stop_btn)
        pfl.addLayout(top_row)

        self._target_display = _lbl("—", 10, C.TEXT_BORDER.name(), mono=True)
        pfl.addWidget(self._target_display)

        # Stat row
        stat_row = QHBoxLayout()
        stat_row.setSpacing(10)
        def mk_stat(attr, color):
            l = QLabel("0")
            l.setFont(QFont("JetBrains Mono, Consolas", 10))
            l.setStyleSheet(f"color: {color}; background: transparent;")
            setattr(self, attr, l)
            return l
        stat_row.addWidget(mk_stat("_stat_high", C.SEV_HIGH.name()))
        stat_row.addWidget(_lbl("·", 10, C.BORDER.name()))
        stat_row.addWidget(mk_stat("_stat_med", C.SEV_MEDIUM.name()))
        stat_row.addWidget(_lbl("·", 10, C.BORDER.name()))
        stat_row.addWidget(mk_stat("_stat_var", C.SEV_INFO.name()))
        stat_row.addWidget(_lbl("·", 10, C.BORDER.name()))
        stat_row.addWidget(mk_stat("_stat_safe", C.SEV_LOW.name()))
        stat_row.addStretch()
        pfl.addLayout(stat_row)
        lay.addWidget(prog_frame)

        # Terminal
        lay.addWidget(_lbl("TELEMETRI REAL-TIME", 9, C.TEXT_BORDER.name(), mono=True))
        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        self.terminal.setFont(QFont("JetBrains Mono, Consolas", 11))
        self.terminal.setFixedHeight(170)
        self.terminal.setStyleSheet(terminal_style())
        self.terminal.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)
        lay.addWidget(self.terminal)

        # Findings table
        lay.addWidget(_lbl("TEMUAN", 9, C.TEXT_BORDER.name(), mono=True))
        self.findings_table = QTableWidget(0, 4)
        self.findings_table.setHorizontalHeaderLabels(["TINGKAT", "CELAH", "LOKASI / PARAMETER", "KEYAKINAN"])
        self.findings_table.horizontalHeader().setStretchLastSection(True)
        self.findings_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.findings_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.findings_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.findings_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.findings_table.setColumnWidth(0, 86)
        self.findings_table.setColumnWidth(3, 86)
        self.findings_table.verticalHeader().setVisible(False)
        self.findings_table.setShowGrid(False)
        self.findings_table.setStyleSheet(table_style())
        lay.addWidget(self.findings_table, 1)

        # Footer row
        fr = QHBoxLayout()
        self._showing_lbl = _lbl("Menampilkan 0 dari 0 celah", 10, C.TEXT_MUTED.name(), mono=True)
        fr.addWidget(self._showing_lbl)
        fr.addStretch()
        exp_btn = QPushButton("Export Report")
        exp_btn.setFixedHeight(28)
        exp_btn.setFont(QFont("JetBrains Mono, Consolas", 10))
        exp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        exp_btn.setStyleSheet(btn_secondary())
        fr.addWidget(exp_btn)
        lay.addLayout(fr)
        return w

    # ── Engine ────────────────────────────────────────────────────────────────
    def _connect_engine(self):
        scanner_engine.set_callbacks(
            result=self._on_result,
            progress=self._on_progress,
            log=self._on_log,
            finished=self._on_finished,
        )

    def _update_module_count(self):
        total  = len(self.module_rows)
        active = sum(1 for r in self.module_rows.values() if r.checkbox.isChecked())
        self._module_count_lbl.setText(f"{active}/{total} Aktif")

    def _get_rate(self):
        b = self._rate_group.checkedButton()
        return b.property("val") if b else 50

    def _get_depth(self):
        b = self._depth_group.checkedButton()
        return b.property("val") if b else 3

    def _start_scan(self):
        target = self.target_input.text().strip()
        if not target:
            QMessageBox.warning(self, "Error", "Masukkan target URL"); return
        if not self.auth_check.isChecked():
            QMessageBox.warning(self, "Error", "Centang pernyataan otorisasi"); return

        proto = self.protocol_combo.currentText()
        full  = proto + target

        mods = [MODULE_ENGINE_MAP[k] for k, r in self.module_rows.items() if r.checkbox.isChecked()]
        if not mods:
            QMessageBox.warning(self, "Error", "Pilih minimal satu modul"); return

        self.findings_table.setRowCount(0)
        self.terminal.clear()
        self._high = self._med = self._var = self._safe = 0
        self._update_stats()
        self._progress_lbl.setText("0%")
        self._target_display.setText(full)
        self._showing_lbl.setText("Menampilkan 0 dari 0 celah")
        self.is_scanning = True
        self.start_btn.setEnabled(False)
        self.start_btn.setText("PINDAI BERJALAN...")
        self.stop_btn.setEnabled(True)

        self._log(f"[INIT] ProbeX v2.0 — target: {full}")
        self._log(f"[MODULES] {len(mods)} modul dipilih")
        self._log("[CONFIG] rate={self._get_rate()}r/s depth={self._get_depth()} "
                  f"threads={self.threads_spin.value()} delay={self.delay_spin.value()}s")
        self._log("─" * 56)

        low_memory = self.low_memory_check.isChecked()

        scanner_engine.start_scan(
            targets=[full], modules=mods,
            threads=self.threads_spin.value(),
            delay=self.delay_spin.value(),
            rate_limit=self._get_rate(),
            timeout=self.timeout_spin.value(),
            safe_mode=self.safe_mode_check.isChecked(),
            follow_redirects=self.follow_redirects_check.isChecked(),
            verify_ssl=self.verify_ssl_check.isChecked(),
            low_memory=low_memory,
        )

    def _stop_scan(self):
        scanner_engine.stop_scan()
        self._log("[USER] Pemindaian dihentikan")
        self.stop_btn.setEnabled(False)

    def _on_result(self, result: ScanResult):
        s = result.severity
        if s in ("Critical", "High"):
            self._high += 1; sev_txt = "TINGGI"; clr = C.SEV_HIGH.name()
        elif s == "Medium":
            self._med  += 1; sev_txt = "SEDANG"; clr = C.SEV_MEDIUM.name()
        elif s == "Low":
            self._safe += 1; sev_txt = "RENDAH"; clr = C.SEV_LOW.name()
        else:
            self._var  += 1; sev_txt = "INFO";   clr = C.SEV_INFO.name()

        # Limit findings table rows to prevent memory bloat
        row = self.findings_table.rowCount()
        if row >= self._max_findings_rows:
            self.findings_table.removeRow(0)
            row = self.findings_table.rowCount()

        self.findings_table.insertRow(row)

        s_item = QTableWidgetItem(sev_txt)
        s_item.setForeground(QColor(clr))
        s_item.setFont(QFont("JetBrains Mono, Consolas", 10, QFont.Weight.Bold))
        self.findings_table.setItem(row, 0, s_item)
        self.findings_table.setItem(row, 1, QTableWidgetItem(result.vuln_type))
        loc = result.url + (f" · {result.parameter}" if result.parameter else "")
        self.findings_table.setItem(row, 2, QTableWidgetItem(loc))
        self.findings_table.setItem(row, 3, QTableWidgetItem(f"{result.confidence*100:.0f}%"))
        self.findings_table.scrollToBottom()
        self._showing_lbl.setText(f"Menampilkan {row+1} dari {row+1} celah")
        self._update_stats()
        self._log(f"[TEMUAN] {sev_txt} | {result.vuln_type} | {result.url}")

    def _on_progress(self, p: Dict):
        pct = p.get("percent", 0)
        self._progress_lbl.setText(f"{pct}%")
        mod = p.get("module", "")
        if mod:
            self._log(f"[PROGRES] {p.get('current',0)}/{p.get('total',0)} — {mod}")

    def _on_log(self, msg: str):
        self._log(msg)

    def _on_finished(self, session: ScanSession):
        self._log(f"\n[SELESAI] {session.duration:.1f}s — {len(session.findings)} celah ditemukan")
        self._progress_lbl.setText("100%")
        self.is_scanning = False
        self.start_btn.setEnabled(True)
        self.start_btn.setText("MULAI PINDAI  →")
        self.stop_btn.setEnabled(False)

    def _update_stats(self):
        self._stat_high.setText(f"{self._high} Tinggi")
        self._stat_med.setText(f"{self._med} Sedang")
        self._stat_var.setText(f"{self._var} Varies")
        self._stat_safe.setText(f"{self._safe} Rendah")

    def _log(self, msg: str):
        cur = self.terminal.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        ts  = datetime.now().strftime("%H:%M:%S")
        fmt = self.terminal.currentCharFormat()

        from PyQt6.QtGui import QTextCharFormat
        def _write(text, color):
            cf = QTextCharFormat()
            cf.setForeground(QColor(color))
            cur.setCharFormat(cf)
            cur.insertText(text)

        _write(f"[{ts}] ", C.TEXT_BORDER.name())
        if "[TEMUAN]" in msg or "[SUCCESS]" in msg:
            _write(msg + "\n", C.LIME_BRIGHT.name())
        elif "[ERROR]" in msg or "[VULN]" in msg:
            _write(msg + "\n", C.SEV_HIGH.name())
        elif "[WARN]" in msg:
            _write(msg + "\n", C.AMBER.name())
        else:
            _write(msg + "\n", C.TEXT_ON_VARIANT.name())

        self.terminal.setTextCursor(cur)
        self.terminal.ensureCursorVisible()

        # Limit terminal lines to prevent memory bloat
        doc = self.terminal.document()
        if doc.blockCount() > self._max_terminal_lines:
            cursor = QTextCursor(doc)
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            cursor.movePosition(QTextCursor.MoveOperation.Down,
                                QTextCursor.MoveMode.KeepAnchor,
                                doc.blockCount() - self._max_terminal_lines)
            cursor.removeSelectedText()
            cursor.deleteChar()
