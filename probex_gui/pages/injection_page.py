"""ProbeX GUI — Injection Page (Precision Instrument Dark v2)"""
from typing import Dict, Any, List
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QComboBox, QCheckBox, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QSplitter, QTextEdit, QSizePolicy, QScrollArea,
)
from PyQt6.QtGui import QFont, QColor, QTextCharFormat, QTextCursor
from PyQt6.QtCore import Qt, QTimer

from probex_gui.theme import (C, btn_lime, btn_secondary, btn_danger,
                               table_style, terminal_style, checkbox_style, scrollbar_style)
from probex_gui.engine import injection_engine


PAYLOAD_TYPES = [
    ("SQL Injection",           "database",    C.SEV_CRITICAL,  "Tinggi",   "sql",
     ["Error-based parsing", "Boolean-based blind probe", "Time-based sleep(5)", "UNION-based SELECT"]),
    ("Cross-Site Scripting",    "code_blocks", C.SEV_MEDIUM,    "Sedang",   "xss",
     ["Reflected SVG/img payload", "DOM innerHTML context probe", "Stored XSS via comment"]),
    ("Command Injection",       "terminal",    C.SEV_CRITICAL,  "Tinggi",   "cmd",
     ["OS pipe separator (; | &&)", "Out-of-band DNS (Burp Collab)", "Blind via sleep/ping"]),
    ("SSTI",                    "integration_instructions", C.SEV_CRITICAL, "Tinggi", "ssti",
     ["Jinja2/Twig {{7*7}} probe", "Mako ${7*7}", "Pebble #{7*7}"]),
    ("SSRF Vectors",            "cloud_sync",  C.SEV_CRITICAL,  "Tinggi",   "ssrf",
     ["http://169.254.169.254/", "file:///etc/passwd", "dict://localhost:6379/"]),
    ("LFI / Path Traversal",    "folder_open", C.SEV_HIGH,      "Tinggi",   "lfi",
     ["../../../etc/passwd", "%2e%2e%2fetc%2fpasswd", "php://filter/convert.base64-encode"]),
]


def _lbl(t, fs=10, color=None, bold=False, mono=False):
    l = QLabel(t)
    fam = "JetBrains Mono, Consolas" if mono else "Geist, Segoe UI, Arial"
    l.setFont(QFont(fam, fs, QFont.Weight.Bold if bold else QFont.Weight.Normal))
    l.setStyleSheet(f"color: {color or C.TEXT_ON_SURFACE.name()}; background: transparent;")
    return l


class PayloadCard(QFrame):
    def __init__(self, name, icon_txt, color: QColor, sev, key, subs, parent=None):
        super().__init__(parent)
        self.key = key
        self._open = (key == "sql")
        self._color = color
        self._subs: List[QCheckBox] = []
        self._setup(name, icon_txt, color, sev, subs)

    def _setup(self, name, icon_txt, color, sev, subs):
        self.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Header
        self._hdr = QFrame()
        self._hdr.setFixedHeight(44)
        self._hdr.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hdr.setStyleSheet(f"""
            QFrame {{
                background: rgba(42,42,39,0.4);
                border: none; border-radius: 0;
            }}
            QFrame:hover {{ background: {C.BG_HIGH.name()}; }}
        """)
        self._hdr.mousePressEvent = lambda _: self._toggle()
        hl = QHBoxLayout(self._hdr)
        hl.setContentsMargins(0, 0, 10, 0)
        hl.setSpacing(0)

        bar = QFrame()
        bar.setFixedWidth(3)
        bar.setStyleSheet(f"background: {color.name()}; border: none;")
        hl.addWidget(bar)

        ico = QLabel(icon_txt)
        ico.setFont(QFont("Material Symbols Outlined", 15))
        ico.setStyleSheet(f"color: {color.name()}; background: transparent; padding: 0 7px;")
        hl.addWidget(ico)

        txt = QVBoxLayout()
        txt.setSpacing(0)
        n = QLabel(name)
        n.setFont(QFont("JetBrains Mono, Consolas", 11, QFont.Weight.Medium))
        n.setStyleSheet(f"color: {C.TEXT_ON_SURFACE.name()}; background: transparent;")
        txt.addWidget(n)
        s = QLabel(f"Severity: {sev}")
        s.setFont(QFont("JetBrains Mono, Consolas", 9))
        s.setStyleSheet(f"color: {color.name()}; font-weight: 600; background: transparent;")
        txt.addWidget(s)
        hl.addLayout(txt, 1)

        cnt = QLabel(f"{len(subs)*4} payload")
        cnt.setFont(QFont("JetBrains Mono, Consolas", 10))
        cnt.setStyleSheet(f"""
            background: {C.BG_BASE.name()};
            border: 1px solid {C.BORDER.name()};
            color: {C.TEXT_ON_VARIANT.name()};
            border-radius: 2px; padding: 1px 7px;
        """)
        hl.addWidget(cnt)

        self._arrow = QLabel("▼" if self._open else "▶")
        self._arrow.setFont(QFont("Arial", 10))
        self._arrow.setStyleSheet(f"color: {C.TEXT_MUTED.name()}; background: transparent; padding: 0 4px;")
        hl.addWidget(self._arrow)
        lay.addWidget(self._hdr)

        # Sub-options
        self._body = QFrame()
        self._body.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_BASE.name()};
                border-top: 1px solid {C.BORDER.name()};
                border-radius: 0;
            }}
        """)
        self._body.setVisible(self._open)
        bl = QVBoxLayout(self._body)
        bl.setContentsMargins(24, 7, 10, 7)
        bl.setSpacing(6)
        for sub in subs:
            cb = QCheckBox(sub)
            cb.setChecked(True)
            cb.setFont(QFont("JetBrains Mono, Consolas", 10))
            cb.setStyleSheet(checkbox_style())
            bl.addWidget(cb)
            self._subs.append(cb)
        lay.addWidget(self._body)

    def _toggle(self):
        self._open = not self._open
        self._body.setVisible(self._open)
        self._arrow.setText("▼" if self._open else "▶")

    def active_subs(self):
        return [cb.text() for cb in self._subs if cb.isChecked()]


class InjectionPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._payload_cards: List[PayloadCard] = []
        # Low memory limits
        self._max_results_rows = 200
        self._setup_ui()
        self._connect_engine()

    def _setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(10)

        # ── Target command bar ───────────────────────────────────────────────
        cmd_frame = QFrame()
        cmd_frame.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        cfl = QVBoxLayout(cmd_frame)
        cfl.setContentsMargins(12, 10, 12, 10)
        cfl.setSpacing(8)

        # Top row
        top = QHBoxLayout()
        top.setSpacing(6)

        self.method_combo = QComboBox()
        self.method_combo.addItems(["POST", "GET", "PUT", "PATCH"])
        self.method_combo.setFixedSize(72, 34)
        self.method_combo.setFont(QFont("JetBrains Mono, Consolas", 11, QFont.Weight.Bold))
        self.method_combo.setStyleSheet(f"""
            QComboBox {{
                background: {C.BG_BASE.name()}; border: 1px solid {C.BORDER.name()};
                border-radius: 4px; color: {C.LIME_CONTAINER.name()};
                font-weight: 700; padding: 0 8px;
            }}
            QComboBox:focus {{ border-color: {C.LIME_CONTAINER.name()}; }}
            QComboBox::drop-down {{ border: none; width: 0; }}
            QComboBox QAbstractItemView {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                color: {C.TEXT_ON_SURFACE.name()};
            }}
        """)
        top.addWidget(self.method_combo)

        url_wrap = QFrame()
        url_wrap.setFixedHeight(34)
        url_wrap.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_BASE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
            QFrame:focus-within {{ border-color: {C.LIME_CONTAINER.name()}; }}
        """)
        uwl = QHBoxLayout(url_wrap)
        uwl.setContentsMargins(8, 0, 8, 0); uwl.setSpacing(4)
        pfx = QLabel("https://")
        pfx.setFont(QFont("JetBrains Mono, Consolas", 11))
        pfx.setStyleSheet(f"color: {C.TEXT_BORDER.name()}; background: transparent;")
        uwl.addWidget(pfx)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("target-endpoint.tld/api/v1/resource")
        self.url_input.setFont(QFont("JetBrains Mono, Consolas", 12))
        self.url_input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent; border: none;
                color: {C.TEXT_ON_SURFACE.name()};
                font-family: 'JetBrains Mono', Consolas, monospace;
                font-size: 12px;
            }}
        """)
        uwl.addWidget(self.url_input, 1)
        top.addWidget(url_wrap, 1)

        param_wrap = QFrame()
        param_wrap.setFixedSize(150, 34)
        param_wrap.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_BASE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
            QFrame:focus-within {{ border-color: {C.LIME_CONTAINER.name()}; }}
        """)
        pwl = QHBoxLayout(param_wrap)
        pwl.setContentsMargins(8, 0, 8, 0); pwl.setSpacing(3)
        plbl = QLabel("param:")
        plbl.setFont(QFont("JetBrains Mono, Consolas", 10))
        plbl.setStyleSheet(f"color: {C.TEXT_BORDER.name()}; background: transparent;")
        pwl.addWidget(plbl)
        self.param_input = QLineEdit()
        self.param_input.setPlaceholderText("username")
        self.param_input.setFont(QFont("JetBrains Mono, Consolas", 11))
        self.param_input.setStyleSheet(f"""
            QLineEdit {{
                background: transparent; border: none;
                color: {C.LIME.name()};
                font-family: 'JetBrains Mono', Consolas, monospace;
            }}
        """)
        pwl.addWidget(self.param_input, 1)
        top.addWidget(param_wrap)

        self.run_btn = QPushButton("▶  JALANKAN PENGUJIAN")
        self.run_btn.setFixedHeight(34)
        self.run_btn.setFont(QFont("JetBrains Mono, Consolas", 11, QFont.Weight.Bold))
        self.run_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_btn.setStyleSheet(btn_lime())
        self.run_btn.clicked.connect(self._start_attack)
        top.addWidget(self.run_btn)
        cfl.addLayout(top)

        # Sub-bar
        sub = QFrame()
        sub.setStyleSheet(f"border-top: 1px solid {C.BORDER.name()}; border-radius: 0;")
        sl = QHBoxLayout(sub)
        sl.setContentsMargins(0, 7, 0, 0)
        sl.setSpacing(8)

        dot_wrap = QLabel("⬤")
        dot_wrap.setFont(QFont("Arial", 7))
        dot_wrap.setStyleSheet(f"color: {C.LIME_CONTAINER.name()}; background: transparent;")
        sl.addWidget(dot_wrap)
        sl.addWidget(_lbl("Throttling:", 11, C.TEXT_ON_SURFACE.name(), mono=True))
        sl.addWidget(_lbl("15 req/dtk", 11, C.LIME.name(), mono=True))
        sl.addWidget(_lbl("·", 11, C.BORDER.name()))
        sl.addWidget(_lbl("Mode: Probe Non-Destruktif Aman (ID: INJ-9921)", 11, C.TEXT_MUTED.name(), mono=True))
        sl.addStretch()
        self._progress_lbl = _lbl("PROGRESS: 0% (0/0)", 11, C.TEXT_ON_VARIANT.name(), mono=True)
        sl.addWidget(self._progress_lbl)
        cfl.addWidget(sub)
        root.addWidget(cmd_frame)

        # ── Main workspace ───────────────────────────────────────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet(f"QSplitter::handle {{ background: {C.BORDER.name()}; width: 1px; }}")
        splitter.setHandleWidth(1)
        splitter.addWidget(self._build_left())
        splitter.addWidget(self._build_right())
        splitter.setSizes([300, 900])
        root.addWidget(splitter, 1)

    def _build_left(self):
        w = QWidget(); w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 8, 0); lay.setSpacing(0)

        hdr = QFrame()
        hdr.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_LOW.name()};
                border: 1px solid {C.BORDER.name()};
                border-bottom: none;
                border-radius: 4px 4px 0 0;
            }}
        """)
        hl = QHBoxLayout(hdr); hl.setContentsMargins(12, 8, 12, 8)
        hl.addWidget(_lbl("Konfigurasi Payload", 10, C.TEXT_ON_VARIANT.name(), mono=True))
        hl.addStretch()
        self._active_lbl = QLabel("6 Aktif")
        self._active_lbl.setFont(QFont("JetBrains Mono, Consolas", 10))
        self._active_lbl.setStyleSheet(f"color: {C.TEXT_MUTED.name()}; background: transparent;")
        hl.addWidget(self._active_lbl)
        lay.addWidget(hdr)

        # Scroll area for cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"""
            QScrollArea {{ background: {C.BG_BASE.name()}; border: 1px solid {C.BORDER.name()}; border-radius: 0 0 4px 4px; }}
            {scrollbar_style()}
        """)
        inner = QWidget(); inner.setStyleSheet(f"background: {C.BG_BASE.name()};")
        il = QVBoxLayout(inner); il.setContentsMargins(6, 6, 6, 6); il.setSpacing(5)

        for args in PAYLOAD_TYPES:
            card = PayloadCard(*args)
            self._payload_cards.append(card)
            il.addWidget(card)

        # Custom payload box
        cust = QFrame()
        cust.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        cl = QVBoxLayout(cust); cl.setContentsMargins(10, 8, 10, 8); cl.setSpacing(5)
        ch = QHBoxLayout()
        ch.addWidget(_lbl("Payload Kustom", 10, C.TEXT_ON_SURFACE.name(), bold=True, mono=True))
        ch.addStretch()
        ch.addWidget(_lbl("CANARY RAW", 10, C.TEXT_BORDER.name(), mono=True))
        cl.addLayout(ch)

        self.custom_payload = QTextEdit()
        self.custom_payload.setFont(QFont("JetBrains Mono, Consolas", 11))
        self.custom_payload.setFixedHeight(72)
        self.custom_payload.setStyleSheet(f"""
            QTextEdit {{
                background: {C.BG_BASE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
                color: {C.LIME.name()};
                font-family: 'JetBrains Mono', Consolas, monospace;
                font-size: 11px;
                padding: 5px 7px;
            }}
            QTextEdit:focus {{ border-color: {C.LIME_CONTAINER.name()}; }}
        """)
        self.custom_payload.setPlainText("' UNION SELECT 1,prbx_canary,3 -- -")
        cl.addWidget(self.custom_payload)

        add_btn = QPushButton("+ Tambah ke Antrian Pengujian")
        add_btn.setFixedHeight(30)
        add_btn.setFont(QFont("JetBrains Mono, Consolas", 10))
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(btn_secondary())
        cl.addWidget(add_btn)
        il.addWidget(cust)
        il.addStretch()

        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)
        return w

    def _build_right(self):
        w = QWidget(); w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 0, 0, 0); lay.setSpacing(10)

        # Results table
        tbl_frame = QFrame()
        tbl_frame.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        tfl = QVBoxLayout(tbl_frame)
        tfl.setContentsMargins(0, 0, 0, 0); tfl.setSpacing(0)

        th = QFrame()
        th.setFixedHeight(38)
        th.setStyleSheet(f"background: {C.BG_LOW.name()}; border-bottom: 1px solid {C.BORDER.name()}; border-radius: 0;")
        thl = QHBoxLayout(th); thl.setContentsMargins(12, 0, 12, 0)
        thl.addWidget(_lbl("Stream Eksekusi Injeksi", 10, C.TEXT_ON_SURFACE.name(), bold=True, mono=True))
        self._vuln_badge = QLabel("0 Terdeteksi")
        self._vuln_badge.setFont(QFont("JetBrains Mono, Consolas", 10))
        self._vuln_badge.setStyleSheet(f"""
            background: rgba(229,72,77,0.1);
            border: 1px solid rgba(229,72,77,0.4);
            color: {C.SEV_HIGH.name()};
            border-radius: 3px; padding: 1px 6px;
        """)
        thl.addWidget(self._vuln_badge)
        thl.addStretch()
        flt_btn = QPushButton("Filter: Anomali")
        flt_btn.setFixedHeight(26)
        flt_btn.setFont(QFont("JetBrains Mono, Consolas", 10))
        flt_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        flt_btn.setStyleSheet(btn_secondary())
        thl.addWidget(flt_btn)
        tfl.addWidget(th)

        self.results_table = QTableWidget(0, 6)
        self.results_table.setHorizontalHeaderLabels(["#", "PAYLOAD", "JENIS", "STATUS HTTP", "INDIKASI", "PARAM"])
        self.results_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.results_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.results_table.setColumnWidth(0, 36); self.results_table.setColumnWidth(2, 70)
        self.results_table.setColumnWidth(3, 90); self.results_table.setColumnWidth(5, 90)
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.setShowGrid(False)
        self.results_table.setStyleSheet(table_style())
        tfl.addWidget(self.results_table)
        lay.addWidget(tbl_frame, 1)

        # Raw inspector
        insp = QFrame()
        insp.setStyleSheet(f"""
            QFrame {{
                background: {C.BG_SURFACE.name()};
                border: 1px solid {C.BORDER.name()};
                border-radius: 4px;
            }}
        """)
        il = QVBoxLayout(insp); il.setContentsMargins(0, 0, 0, 0); il.setSpacing(0)

        ih = QFrame()
        ih.setFixedHeight(36)
        ih.setStyleSheet(f"background: {C.BG_LOW.name()}; border-bottom: 1px solid {C.BORDER.name()};")
        ihl = QHBoxLayout(ih); ihl.setContentsMargins(12, 0, 12, 0)
        ihl.addWidget(_lbl("Raw Request Inspector", 10, C.TEXT_ON_VARIANT.name(), mono=True))
        ihl.addStretch()
        for txt in ["Copy cURL", "Re-send", "Raw View"]:
            b = QPushButton(txt); b.setFixedHeight(24)
            b.setFont(QFont("JetBrains Mono, Consolas", 10))
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(btn_secondary())
            ihl.addWidget(b)
        il.addWidget(ih)

        self.raw_inspector = QTextEdit()
        self.raw_inspector.setReadOnly(True)
        self.raw_inspector.setFont(QFont("JetBrains Mono, Consolas", 11))
        self.raw_inspector.setFixedHeight(130)
        self.raw_inspector.setStyleSheet(terminal_style())
        self.raw_inspector.setPlainText(
            "POST /api/endpoint HTTP/1.1\n"
            "Host: target.id\n"
            "Content-Type: application/json\n\n"
            '{"username": "— awaiting test —"}'
        )
        il.addWidget(self.raw_inspector)
        lay.addWidget(insp)
        return w

    # ── Engine ────────────────────────────────────────────────────────────────
    def _connect_engine(self):
        injection_engine.set_callbacks(
            result=self._on_result,
            progress=self._on_progress,
            finished=self._on_finished,
        )

    def _start_attack(self):
        url = self.url_input.text().strip()
        if not url:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Error", "Masukkan URL target"); return
        param = self.param_input.text().strip() or "username"
        types = [c.key for c in self._payload_cards]
        self.run_btn.setText("⏹  HENTIKAN")
        self.run_btn.setStyleSheet(btn_danger())
        self.run_btn.clicked.disconnect()
        self.run_btn.clicked.connect(self._stop_attack)
        self.results_table.setRowCount(0)
        self._vuln_count = 0
        injection_engine.start_attack(
            url="https://" + url, parameter=param,
            injection_types=types, rate_limit=15,
        )

    def _stop_attack(self):
        injection_engine.stop_attack()
        self.run_btn.setText("▶  JALANKAN PENGUJIAN")
        self.run_btn.setStyleSheet(btn_lime())
        self.run_btn.clicked.disconnect()
        self.run_btn.clicked.connect(self._start_attack)

    def _on_result(self, r: Dict):
        row = self.results_table.rowCount()
        # Limit results table rows to prevent memory bloat
        if row >= self._max_results_rows:
            self.results_table.removeRow(0)
            row = self.results_table.rowCount()

        self.results_table.insertRow(row)
        is_vuln = r.get("status") == "VULNERABLE"
        status_code = r.get("status_code", 0)
        clr = C.SEV_HIGH.name() if is_vuln else C.TEXT_MUTED.name()

        def _item(txt, color=None):
            i = QTableWidgetItem(str(txt))
            i.setForeground(QColor(color or C.TEXT_ON_SURFACE.name()))
            i.setFont(QFont("JetBrains Mono, Consolas", 11))
            return i

        self.results_table.setItem(row, 0, _item(str(row + 1), C.TEXT_BORDER.name()))
        payload = r.get("payload", "")[:60]
        self.results_table.setItem(row, 1, _item(payload))
        self.results_table.setItem(row, 2, _item(r.get("type", "").upper(), clr))
        self.results_table.setItem(row, 3, _item(f"{status_code}", clr if is_vuln else C.TEXT_MUTED.name()))
        ind = "Ya — Anomali Terdeteksi" if is_vuln else "Tidak — Sanitasi Baik"
        self.results_table.setItem(row, 4, _item(ind, clr))
        self.results_table.setItem(row, 5, _item(r.get("parameter", ""), C.LIME.name() if is_vuln else C.TEXT_MUTED.name()))
        self.results_table.scrollToBottom()

        if is_vuln:
            self._vuln_count = getattr(self, "_vuln_count", 0) + 1
            self._vuln_badge.setText(f"{self._vuln_count} Terdeteksi")
            pname = r.get("parameter", "p")
            self.raw_inspector.setPlainText(
                "POST https://" + self.url_input.text() + " HTTP/1.1\n"
                "Content-Type: application/json\n\n" +
                '{' + '"' + pname + '"' + ': "' + payload + '"}'
            )

    def _on_progress(self, p: Dict):
        pct = p.get("percent", 0)
        cur = p.get("current", 0); tot = p.get("total", 0)
        self._progress_lbl.setText(f"PROGRESS: {pct}% ({cur}/{tot})")

    def _on_finished(self, stats: Dict):
        self._stop_attack()
