"""ProbeX GUI - AI Analysis Page (Page 2) - Stitch Design"""
import os
import json
import threading
from typing import List, Dict, Any, Optional
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter, QFrame, QLabel,
    QPushButton, QComboBox, QLineEdit, QTextEdit, QTableWidget,
    QTableWidgetItem, QHeaderView, QScrollArea, QMessageBox,
    QProgressBar, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QThread, pyqtSlot, QObject
from PyQt6.QtGui import QFont, QColor, QCursor, QTextCharFormat, QTextCursor

from probex_gui.theme import ProbeXColors, ProbeXStyles, C, load_fonts
from probex_gui.engine import scanner_engine, ScanResult, ScanSession

# ── Color shortcuts ───────────────────────────────────────────────────────────
BG0    = "#131411"
BG1    = "#0e0f0c"
BG2    = "#1f201d"
BG3    = "#2a2a27"
BORDER = "#454934"
LIME   = "#afd505"
LIME2  = "#caf233"
RED    = "#92011a"
RED2   = "#ff3366"
AMBER  = "#ffba3e"
TXT    = "#fdffe8"
TXT2   = "#e4e2dd"
MUTED  = "#c5c9ae"
DIM    = "#8f937a"
BLACK  = "#0a0d04"
BG4    = "#343531"


def _sev_color(severity: str) -> str:
    return {
        "Critical": RED2, "Very High": RED2,
        "High": RED2,
        "Medium": AMBER,
        "Low": LIME,
        "Info": DIM,
    }.get(severity, DIM)


def _card_style(extra=""):
    return f"background:{BG2}; border:1px solid {BORDER}; border-radius:2px; {extra}"


# ── AI worker thread ──────────────────────────────────────────────────────────
class AIWorker(QObject):
    response_chunk = pyqtSignal(str)
    finished       = pyqtSignal(str)
    error          = pyqtSignal(str)

    def __init__(self, api_key: str, base_url: str, model: str,
                 messages: list, effort: str):
        super().__init__()
        self.api_key  = api_key
        self.base_url = base_url
        self.model    = model
        self.messages = messages
        self.effort   = effort

    @pyqtSlot()
    def run(self):
        try:
            import requests as req
            system_prompt = (
                "Kamu adalah ahli keamanan siber (penetration tester) tingkat senior. "
                "Analisis hasil scan/injeksi dengan detail teknis: jelaskan kerentanan, "
                "dampak (CVSS, OWASP category), bukti eksploitasi, dan langkah perbaikan "
                "dengan contoh kode patch. Jawab dalam Bahasa Indonesia kecuali untuk "
                "nama teknis/kode. Jangan ragu-ragu, berikan analisis yang tajam dan tepat."
            )

            payload = {
                "model": self.model,
                "messages": [{"role": "system", "content": system_prompt}] + self.messages,
                "stream": True,
                "temperature": 0.2 if self.effort == "Presisi" else 0.7,
                "max_tokens": 4096,
            }

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }

            url = self.base_url.rstrip("/") + "/chat/completions"
            full_text = ""

            with req.post(url, json=payload, headers=headers,
                          stream=True, timeout=60) as resp:
                if resp.status_code != 200:
                    self.error.emit(f"API Error {resp.status_code}: {resp.text[:200]}")
                    return
                for line in resp.iter_lines():
                    if not line:
                        continue
                    line = line.decode("utf-8", errors="ignore")
                    if line.startswith("data: "):
                        data = line[6:]
                        if data.strip() == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0]["delta"].get("content", "")
                            if delta:
                                full_text += delta
                                self.response_chunk.emit(delta)
                        except Exception:
                            pass

            self.finished.emit(full_text)

        except ImportError:
            self.error.emit("requests library tidak terinstall. Jalankan: pip install requests")
        except Exception as e:
            self.error.emit(str(e))


# ── Finding list item ─────────────────────────────────────────────────────────
class FindingItem(QFrame):
    clicked = pyqtSignal(object)

    def __init__(self, finding: ScanResult, parent=None):
        super().__init__(parent)
        self.finding  = finding
        self.selected = False
        self._build()
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def _build(self):
        self.setStyleSheet(f"QFrame {{ background:{BG2}; border:none; border-bottom:1px solid {BORDER}; }}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(8)

        col = _sev_color(self.finding.severity)
        badge = QLabel(self.finding.severity.upper())
        badge.setStyleSheet(
            f"background:{col}22; border:1px solid {col}; color:{col};"
            " font-size:9px; font-weight:bold; font-family:JetBrains Mono,Consolas;"
            " padding:2px 6px; border-radius:2px;")
        top.addWidget(badge)

        title = QLabel(self.finding.title)
        title.setStyleSheet(f"color:{TXT}; font-size:11px; font-family:JetBrains Mono,Consolas; font-weight:600;")
        title.setWordWrap(False)
        top.addWidget(title, 1)
        lay.addLayout(top)

        url_lbl = QLabel(self.finding.url[:80] + ("…" if len(self.finding.url) > 80 else ""))
        url_lbl.setStyleSheet(f"color:{DIM}; font-size:9px; font-family:JetBrains Mono,Consolas;")
        lay.addWidget(url_lbl)

        if self.finding.parameter:
            param_lbl = QLabel(f"param: {self.finding.parameter}")
            param_lbl.setStyleSheet(f"color:{MUTED}; font-size:9px; font-family:JetBrains Mono,Consolas;")
            lay.addWidget(param_lbl)

    def set_selected(self, sel: bool):
        self.selected = sel
        if sel:
            self.setStyleSheet(
                f"QFrame {{ background:{BG3}; border:none;"
                f" border-left:3px solid {LIME}; border-bottom:1px solid {BORDER}; }}")
        else:
            self.setStyleSheet(
                f"QFrame {{ background:{BG2}; border:none; border-bottom:1px solid {BORDER}; }}")

    def mousePressEvent(self, event):
        self.clicked.emit(self.finding)
        super().mousePressEvent(event)


# ── Main Results/AI Page ──────────────────────────────────────────────────────
class ResultsPage(QWidget):
    """AI Analysis Page — findings list + detail + AI chat"""

    # Memory limits for low-RAM systems
    MAX_FINDINGS = 200
    MAX_CHAT_HISTORY = 50

    def __init__(self, parent=None):
        super().__init__(parent)
        self.fonts           = load_fonts()
        self.findings: List[ScanResult] = []
        self.selected: Optional[ScanResult] = None
        self._items: List[FindingItem] = []
        self._ai_thread: Optional[QThread] = None
        self._ai_history: List[Dict] = []
        self._settings: Dict = {}   # populated by settings page signal
        self.setMinimumWidth(880)
        self._setup_ui()

    # ── UI setup ──────────────────────────────────────────────────────────────
    def _setup_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setStyleSheet(f"""
            QSplitter::handle:horizontal {{
                background: {BORDER};
                width: 1px;
            }}
            QScrollBar:vertical {{ width:5px; background:{BG1}; }}
            QScrollBar::handle:vertical {{ background:{BORDER}; border-radius:2px; }}
        """)
        root.addWidget(splitter)

        left = self._build_left()
        left.setMinimumWidth(300)
        left.setMaximumWidth(420)
        right = self._build_right()
        right.setMinimumWidth(500)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([360, 900])
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 5)

    # ── LEFT: findings list ───────────────────────────────────────────────────
    def _build_left(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG1}; border-right:1px solid {BORDER};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Header
        hdr = QFrame()
        hdr.setFixedHeight(48)
        hdr.setStyleSheet(f"background:{BG2}; border-bottom:1px solid {BORDER};")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(14, 0, 14, 0)
        t = QLabel("TEMUAN SCAN")
        t.setStyleSheet(f"color:{LIME}; font-size:10px; font-weight:bold;"
                        " font-family:JetBrains Mono,Consolas; letter-spacing:1px;")
        hl.addWidget(t)
        hl.addStretch()
        self._count_lbl = QLabel("0")
        self._count_lbl.setStyleSheet(
            f"background:{BG3}; border:1px solid {BORDER}; color:{MUTED};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; padding:2px 7px; border-radius:2px;")
        hl.addWidget(self._count_lbl)
        lay.addWidget(hdr)

        # Severity filter bar
        fbar = QFrame()
        fbar.setStyleSheet(f"background:{BG2}; border-bottom:1px solid {BORDER};")
        fl = QHBoxLayout(fbar)
        fl.setContentsMargins(8, 6, 8, 6)
        fl.setSpacing(4)
        self._filter_btns: Dict[str, QPushButton] = {}
        for label, key in [("Semua","all"),("Critical","critical"),("High","high"),
                            ("Medium","medium"),("Low","low")]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(key == "all")
            btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            btn.setStyleSheet(self._filter_btn_style(key == "all"))
            btn.clicked.connect(lambda _, k=key: self._apply_filter(k))
            fl.addWidget(btn)
            self._filter_btns[key] = btn
        lay.addWidget(fbar)

        # Scroll list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"QScrollArea {{ background:{BG1}; border:none; }}"
                             f" QScrollBar:vertical {{ width:5px; background:{BG1}; }}"
                             f" QScrollBar::handle:vertical {{ background:{BORDER}; border-radius:2px; }}")
        self._list_container = QWidget()
        self._list_container.setStyleSheet(f"background:{BG1};")
        self._list_layout = QVBoxLayout(self._list_container)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        self._list_layout.setSpacing(0)
        self._list_layout.addStretch()
        scroll.setWidget(self._list_container)
        lay.addWidget(scroll, 1)

        # Empty state
        self._empty_lbl = QLabel("Belum ada temuan.\nJalankan scan terlebih dahulu.")
        self._empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_lbl.setStyleSheet(f"color:{DIM}; font-size:11px; font-family:JetBrains Mono,Consolas;")
        self._empty_lbl.setWordWrap(True)
        self._list_layout.insertWidget(0, self._empty_lbl)

        return w

    def _filter_btn_style(self, active: bool) -> str:
        if active:
            return (f"QPushButton {{ background:{BG3}; border:1px solid {LIME}; color:{LIME};"
                    " font-size:9px; font-family:JetBrains Mono,Consolas; font-weight:bold;"
                    " padding:2px 8px; border-radius:2px; }}")
        return (f"QPushButton {{ background:transparent; border:1px solid {BORDER}; color:{DIM};"
                " font-size:9px; font-family:JetBrains Mono,Consolas;"
                " padding:2px 8px; border-radius:2px; }}"
                f" QPushButton:hover {{ color:{TXT}; border-color:{MUTED}; }}")

    def _apply_filter(self, key: str):
        for k, btn in self._filter_btns.items():
            btn.setChecked(k == key)
            btn.setStyleSheet(self._filter_btn_style(k == key))
        for item in self._items:
            sev = item.finding.severity.lower()
            if key == "all":
                item.setVisible(True)
            elif key == "critical":
                item.setVisible(sev == "critical")
            elif key == "high":
                item.setVisible(sev in ("high", "critical"))
            elif key == "medium":
                item.setVisible(sev == "medium")
            elif key == "low":
                item.setVisible(sev == "low")

    # ── RIGHT: detail + AI chat ───────────────────────────────────────────────
    def _build_right(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG0};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Top toolbar
        toolbar = QFrame()
        toolbar.setFixedHeight(48)
        toolbar.setStyleSheet(f"background:{BG2}; border-bottom:1px solid {BORDER};")
        tl = QHBoxLayout(toolbar)
        tl.setContentsMargins(16, 0, 16, 0)
        tl.setSpacing(12)

        dot = QLabel("●")
        dot.setStyleSheet(f"color:{LIME}; font-size:10px;")
        tl.addWidget(dot)
        title = QLabel("ANALISIS AI & DETAIL TEMUAN")
        title.setStyleSheet(f"color:{TXT}; font-size:11px; font-weight:bold;"
                            " font-family:JetBrains Mono,Consolas; letter-spacing:1px;")
        tl.addWidget(title)
        tl.addStretch()

        # AI analyze button
        self._analyze_btn = QPushButton("🤖 Analisis dengan AI")
        self._analyze_btn.setFixedHeight(30)
        self._analyze_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._analyze_btn.setStyleSheet(
            f"QPushButton {{ background:{LIME}; color:{BLACK}; border:none; border-radius:2px;"
            " font-size:10px; font-weight:bold; font-family:JetBrains Mono,Consolas;"
            " padding:0 14px; }}"
            f" QPushButton:hover {{ background:{LIME2}; }}"
            f" QPushButton:disabled {{ background:{BG3}; color:{DIM}; }}")
        self._analyze_btn.clicked.connect(self._ai_analyze_current)
        tl.addWidget(self._analyze_btn)
        lay.addWidget(toolbar)

        # Main vertical splitter: detail on top, AI chat on bottom
        vsplit = QSplitter(Qt.Orientation.Vertical)
        vsplit.setChildrenCollapsible(False)
        lay.addWidget(vsplit, 1)

        vsplit.addWidget(self._build_detail_panel())
        vsplit.addWidget(self._build_ai_chat_panel())
        vsplit.setSizes([400, 320])

        return w

    # ── Detail panel ──────────────────────────────────────────────────────────
    def _build_detail_panel(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG0};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(20, 16, 20, 8)
        lay.setSpacing(12)

        self._detail_scroll = QScrollArea()
        self._detail_scroll.setWidgetResizable(True)
        self._detail_scroll.setStyleSheet(
            f"QScrollArea {{ background:{BG0}; border:none; }}"
            f" QScrollBar:vertical {{ width:5px; background:{BG0}; }}"
            f" QScrollBar::handle:vertical {{ background:{BORDER}; border-radius:2px; }}")
        self._detail_content = QWidget()
        self._detail_content.setStyleSheet(f"background:{BG0};")
        self._detail_layout = QVBoxLayout(self._detail_content)
        self._detail_layout.setContentsMargins(0, 0, 0, 0)
        self._detail_layout.setSpacing(12)

        self._placeholder = QLabel("← Pilih temuan dari daftar untuk melihat detail\ndan mulai analisis AI")
        self._placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._placeholder.setStyleSheet(f"color:{DIM}; font-size:12px; font-family:JetBrains Mono,Consolas;")
        self._placeholder.setWordWrap(True)
        self._placeholder.setMinimumHeight(200)
        self._detail_layout.addWidget(self._placeholder)
        self._detail_layout.addStretch()

        self._detail_scroll.setWidget(self._detail_content)
        lay.addWidget(self._detail_scroll, 1)
        return w

    def _show_detail(self, finding: ScanResult):
        self._placeholder.setVisible(False)
        # Clear old widgets except placeholder and stretch
        while self._detail_layout.count() > 2:
            item = self._detail_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        col = _sev_color(finding.severity)

        # ── Severity + badge row ──────────────────────────────────────────────
        badge_row = QHBoxLayout()
        badge_row.setSpacing(8)

        sev_badge = QLabel(f"  {finding.severity.upper()}  ")
        sev_badge.setStyleSheet(
            f"background:{col}22; border:1px solid {col}; color:{col};"
            " font-size:11px; font-weight:bold; font-family:JetBrains Mono,Consolas;"
            " padding:4px 10px; border-radius:2px;")
        badge_row.addWidget(sev_badge)

        conf_badge = QLabel(f"Confidence: {int(finding.confidence * 100)}%")
        conf_badge.setStyleSheet(
            f"background:{BG3}; border:1px solid {BORDER}; color:{MUTED};"
            " font-size:10px; font-family:JetBrains Mono,Consolas;"
            " padding:4px 10px; border-radius:2px;")
        badge_row.addWidget(conf_badge)

        ts_badge = QLabel(f"⏱ {finding.timestamp}")
        ts_badge.setStyleSheet(
            f"background:{BG3}; border:1px solid {BORDER}; color:{DIM};"
            " font-size:10px; font-family:JetBrains Mono,Consolas;"
            " padding:4px 10px; border-radius:2px;")
        badge_row.addWidget(ts_badge)
        badge_row.addStretch()

        bw = QWidget()
        bw.setStyleSheet("background:transparent;")
        bw.setLayout(badge_row)
        self._detail_layout.insertWidget(0, bw)

        # ── Title ─────────────────────────────────────────────────────────────
        title_lbl = QLabel(finding.title)
        title_lbl.setStyleSheet(
            f"color:{TXT}; font-size:18px; font-weight:bold;"
            " font-family:JetBrains Mono,Consolas;")
        title_lbl.setWordWrap(True)
        self._detail_layout.insertWidget(1, title_lbl)

        # ── Info table ────────────────────────────────────────────────────────
        tbl = QTableWidget(5, 2)
        tbl.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        tbl.horizontalHeader().setVisible(False)
        tbl.verticalHeader().setVisible(False)
        tbl.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tbl.setFixedHeight(170)
        tbl.setStyleSheet(ProbeXStyles.table_style())
        rows = [
            ("URL Target", finding.url),
            ("Parameter", finding.parameter or "-"),
            ("Metode", finding.method),
            ("Jenis", finding.vuln_type),
            ("Bukti", finding.evidence[:120] or "-"),
        ]
        for i, (k, v) in enumerate(rows):
            ki = QTableWidgetItem(k)
            ki.setForeground(QColor(DIM))
            ki.setFont(QFont("JetBrains Mono, Consolas", 10))
            vi = QTableWidgetItem(v)
            vi.setForeground(QColor(TXT2))
            vi.setFont(QFont("JetBrains Mono, Consolas", 10))
            tbl.setItem(i, 0, ki)
            tbl.setItem(i, 1, vi)
        self._detail_layout.insertWidget(2, tbl)

    # ── AI chat panel ─────────────────────────────────────────────────────────
    def _build_ai_chat_panel(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG1}; border-top:1px solid {BORDER};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # Chat header bar
        chat_hdr = QFrame()
        chat_hdr.setFixedHeight(40)
        chat_hdr.setStyleSheet(f"background:{BG2}; border-bottom:1px solid {BORDER};")
        hl = QHBoxLayout(chat_hdr)
        hl.setContentsMargins(14, 0, 14, 0)
        hl.setSpacing(12)

        chat_title = QLabel("💬 CHAT AI — ANALISIS KEAMANAN")
        chat_title.setStyleSheet(
            f"color:{LIME}; font-size:9px; font-weight:bold;"
            " font-family:JetBrains Mono,Consolas; letter-spacing:1px;")
        hl.addWidget(chat_title)
        hl.addStretch()

        # Model selector
        model_lbl = QLabel("Model:")
        model_lbl.setStyleSheet(f"color:{DIM}; font-size:9px; font-family:JetBrains Mono,Consolas;")
        hl.addWidget(model_lbl)

        self._model_combo = QComboBox()
        self._model_combo.addItems([
            "gpt-4o", "gpt-4o-mini", "gpt-4-turbo",
            "claude-3-5-sonnet-20241022", "claude-3-haiku-20240307",
            "deepseek-coder", "deepseek-chat",
            "mistral-large-latest", "mixtral-8x7b-32768",
            "llama3-70b-8192",
        ])
        self._model_combo.setFixedWidth(220)
        self._model_combo.setStyleSheet(
            f"QComboBox {{ background:{BG3}; border:1px solid {BORDER}; color:{TXT2};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; padding:3px 8px; }}"
            f" QComboBox::drop-down {{ border:none; width:16px; }}"
            f" QComboBox QAbstractItemView {{ background:{BG3}; color:{TXT2}; border:1px solid {BORDER}; }}")
        hl.addWidget(self._model_combo)

        # Effort selector
        effort_lbl = QLabel("Upaya:")
        effort_lbl.setStyleSheet(f"color:{DIM}; font-size:9px; font-family:JetBrains Mono,Consolas;")
        hl.addWidget(effort_lbl)

        self._effort_combo = QComboBox()
        self._effort_combo.addItems(["Presisi", "Seimbang", "Kreatif"])
        self._effort_combo.setFixedWidth(90)
        self._effort_combo.setStyleSheet(self._model_combo.styleSheet())
        hl.addWidget(self._effort_combo)

        # Token counter
        self._token_lbl = QLabel("Token: —")
        self._token_lbl.setStyleSheet(
            f"background:{BG3}; border:1px solid {BORDER}; color:{MUTED};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; padding:3px 8px; border-radius:2px;")
        hl.addWidget(self._token_lbl)

        # Clear button
        clr_btn = QPushButton("Bersihkan")
        clr_btn.setFixedHeight(26)
        clr_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        clr_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; border:1px solid {BORDER}; color:{DIM};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; padding:0 8px; border-radius:2px; }}"
            f" QPushButton:hover {{ color:{TXT}; border-color:{MUTED}; }}")
        clr_btn.clicked.connect(self._clear_chat)
        hl.addWidget(clr_btn)
        lay.addWidget(chat_hdr)

        # Chat history display
        self._chat_display = QTextEdit()
        self._chat_display.setReadOnly(True)
        self._chat_display.setStyleSheet(
            f"QTextEdit {{ background:{BG0}; border:none; color:{TXT2};"
            " font-size:11px; font-family:JetBrains Mono,Consolas; padding:12px; }}"
            f" QScrollBar:vertical {{ width:5px; background:{BG0}; }}"
            f" QScrollBar::handle:vertical {{ background:{BORDER}; border-radius:2px; }}")
        lay.addWidget(self._chat_display, 1)

        # Input row
        input_row = QFrame()
        input_row.setFixedHeight(48)
        input_row.setStyleSheet(f"background:{BG2}; border-top:1px solid {BORDER};")
        il = QHBoxLayout(input_row)
        il.setContentsMargins(12, 8, 12, 8)
        il.setSpacing(8)

        self._chat_input = QLineEdit()
        self._chat_input.setPlaceholderText(
            "Tanya AI tentang temuan ini… (Enter untuk kirim)")
        self._chat_input.setStyleSheet(
            f"QLineEdit {{ background:{BG1}; border:1px solid {BORDER}; color:{TXT};"
            " font-size:11px; font-family:JetBrains Mono,Consolas; padding:6px 10px;"
            " border-radius:2px; }}"
            f" QLineEdit:focus {{ border-color:{LIME}; }}")
        self._chat_input.returnPressed.connect(self._send_chat)
        il.addWidget(self._chat_input, 1)

        send_btn = QPushButton("Kirim ▶")
        send_btn.setFixedHeight(32)
        send_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        send_btn.setStyleSheet(
            f"QPushButton {{ background:{LIME}; color:{BLACK}; border:none; border-radius:2px;"
            " font-size:10px; font-weight:bold; font-family:JetBrains Mono,Consolas;"
            " padding:0 16px; }}"
            f" QPushButton:hover {{ background:{LIME2}; }}"
            f" QPushButton:disabled {{ background:{BG3}; color:{DIM}; }}")
        send_btn.clicked.connect(self._send_chat)
        il.addWidget(send_btn)
        self._send_btn = send_btn
        lay.addWidget(input_row)

        # AI status bar
        self._ai_status = QLabel("")
        self._ai_status.setFixedHeight(20)
        self._ai_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._ai_status.setStyleSheet(
            f"background:{BG2}; color:{DIM}; font-size:9px;"
            " font-family:JetBrains Mono,Consolas; border-top:1px solid {BORDER};")
        lay.addWidget(self._ai_status)

        return w

    # ── AI logic ──────────────────────────────────────────────────────────────
    def _ai_analyze_current(self):
        if not self.selected:
            self._append_chat("system",
                "⚠ Pilih temuan dulu dari daftar di sebelah kiri, baru klik Analisis.")
            return
        ctx = (
            f"Analisis kerentanan berikut dari hasil scan ProbeX:\n\n"
            f"Jenis: {self.selected.title}\n"
            f"URL: {self.selected.url}\n"
            f"Parameter: {self.selected.parameter or '-'}\n"
            f"Severity: {self.selected.severity}\n"
            f"Confidence: {int(self.selected.confidence * 100)}%\n"
            f"Bukti: {self.selected.evidence or '-'}\n\n"
            "Berikan:\n"
            "1. Penjelasan teknis mengapa ini berbahaya\n"
            "2. Kategori OWASP Top 10 yang relevan\n"
            "3. Contoh eksploitasi nyata\n"
            "4. Langkah perbaikan dengan contoh kode patch\n"
            "5. Rekomendasi mitigasi tambahan"
        )
        self._send_to_ai(ctx)

    def _send_chat(self):
        text = self._chat_input.text().strip()
        if not text:
            return
        self._chat_input.clear()
        self._send_to_ai(text)

    def _send_to_ai(self, user_msg: str):
        api_key  = self._settings.get("api_key", "")
        base_url = self._settings.get("base_url", "https://api.openai.com/v1")
        model    = self._model_combo.currentText()
        effort   = self._effort_combo.currentText()

        if not api_key:
            self._append_chat("system",
                "⚠ API Key belum diset. Buka halaman Pengaturan (⚙) dan isi API Key terlebih dahulu.")
            return

        self._append_chat("user", user_msg)
        self._ai_history.append({"role": "user", "content": user_msg})
        # Limit chat history to prevent memory bloat
        if len(self._ai_history) > self.MAX_CHAT_HISTORY:
            self._ai_history = self._ai_history[-self.MAX_CHAT_HISTORY:]

        self._ai_status.setText("● AI sedang berpikir…")
        self._send_btn.setEnabled(False)
        self._analyze_btn.setEnabled(False)

        # Append empty assistant bubble that we stream into
        self._append_chat("assistant", "")
        self._current_ai_text = ""

        self._ai_thread = QThread()
        self._worker = AIWorker(api_key, base_url, model,
                                list(self._ai_history), effort)
        self._worker.moveToThread(self._ai_thread)
        self._ai_thread.started.connect(self._worker.run)
        self._worker.response_chunk.connect(self._on_ai_chunk)
        self._worker.finished.connect(self._on_ai_done)
        self._worker.error.connect(self._on_ai_error)
        self._worker.finished.connect(self._ai_thread.quit)
        self._worker.error.connect(self._ai_thread.quit)
        self._ai_thread.start()

    @pyqtSlot(str)
    def _on_ai_chunk(self, chunk: str):
        self._current_ai_text += chunk
        # Update the last assistant bubble in display
        cursor = self._chat_display.textCursor()
        # We track position via a simple approach: replace last assistant block
        full_html = self._chat_display.toHtml()
        # Append to display
        cursor = self._chat_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(chunk)
        self._chat_display.ensureCursorVisible()

    @pyqtSlot(str)
    def _on_ai_done(self, full_text: str):
        self._ai_history.append({"role": "assistant", "content": full_text})
        # Estimate tokens (rough: 1 token ≈ 4 chars)
        total_chars = sum(len(m["content"]) for m in self._ai_history)
        self._token_lbl.setText(f"~{total_chars // 4} token")
        self._ai_status.setText("✓ Selesai")
        self._send_btn.setEnabled(True)
        self._analyze_btn.setEnabled(True)

    @pyqtSlot(str)
    def _on_ai_error(self, err: str):
        self._append_chat("system", f"❌ Error AI: {err}")
        self._ai_status.setText("✗ Error")
        self._send_btn.setEnabled(True)
        self._analyze_btn.setEnabled(True)

    def _append_chat(self, role: str, text: str):
        c = self._chat_display.textCursor()
        c.movePosition(QTextCursor.MoveOperation.End)
        self._chat_display.setTextCursor(c)

        if role == "user":
            self._chat_display.append(
                f'\n<span style="color:{LIME};font-weight:bold;font-family:JetBrains Mono,Consolas;">'
                f'[KAMU]</span> <span style="color:{TXT2};">{text}</span>\n')
        elif role == "assistant":
            self._chat_display.append(
                f'<span style="color:{AMBER};font-weight:bold;font-family:JetBrains Mono,Consolas;">'
                f'[AI]</span> <span style="color:{TXT2};">{text}</span>')
        else:
            self._chat_display.append(
                f'<span style="color:{DIM};font-style:italic;">{text}</span>\n')
        self._chat_display.ensureCursorVisible()

    def _clear_chat(self):
        self._chat_display.clear()
        self._ai_history.clear()
        self._token_lbl.setText("Token: —")
        self._ai_status.setText("")

    # ── Public API ────────────────────────────────────────────────────────────
    def add_finding(self, finding: ScanResult):
        """Called by scanner page when a new result arrives."""
        # Limit findings list to prevent memory bloat
        if len(self.findings) >= self.MAX_FINDINGS:
            # Remove oldest finding and its widget
            old_item = self._items.pop(0)
            old_item.deleteLater()
            self.findings.pop(0)

        self.findings.append(finding)
        item = FindingItem(finding)
        item.clicked.connect(self._on_item_clicked)
        # Insert before the stretch
        self._list_layout.insertWidget(self._list_layout.count() - 1, item)
        self._items.append(item)
        self._empty_lbl.setVisible(False)
        self._count_lbl.setText(str(len(self.findings)))
        # Auto-select first
        if len(self.findings) == 1:
            self._on_item_clicked(finding)

    def _on_item_clicked(self, finding: ScanResult):
        self.selected = finding
        for item in self._items:
            item.set_selected(item.finding is finding)
        self._show_detail(finding)

    def update_session(self, session: ScanSession):
        """Replace all findings with a new session."""
        # Clear
        for item in self._items:
            item.deleteLater()
        self._items.clear()
        self.findings.clear()
        self.selected = None
        self._empty_lbl.setVisible(True)
        self._count_lbl.setText("0")
        for f in session.findings:
            self.add_finding(f)

    def set_ai_settings(self, settings: Dict):
        """Called by settings page to inject API key/URL."""
        self._settings = settings
        model = settings.get("preferred_model", "")
        if model:
            idx = self._model_combo.findText(model)
            if idx >= 0:
                self._model_combo.setCurrentIndex(idx)
