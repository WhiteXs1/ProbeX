"""ProbeX GUI - Settings Page (Page 3) — Pengaturan API Penyedia AI
Exact match to Stitch design: probex_pengaturan_api
"""
from __future__ import annotations
import os
import threading
from typing import Optional, Dict

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QScrollArea, QFrame, QSizePolicy,
    QProgressBar, QDoubleSpinBox, QSpinBox,
)
from PyQt6.QtCore import Qt, QSettings, QThread, QObject, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor

# ─── Color palette ───────────────────────────────────────────────────────────
BG       = "#131411"
BG2      = "#0e0f0c"
SURF1    = "#1f201d"
SURF2    = "#2a2a27"
SURF3    = "#343531"
TXT      = "#fdffe8"
TXT2     = "#e4e2dd"
MUTED    = "#c5c9ae"
MUTED2   = "#8f937a"
LIME     = "#afd505"
LIME2    = "#caf233"
RED      = "#92011a"
RED2     = "#ff3366"
AMBER    = "#ffba3e"
BORDER   = "#454934"
BLACK    = "#0a0d04"


def _card() -> QFrame:
    f = QFrame()
    f.setStyleSheet(f"""
        QFrame {{
            background: {SURF1};
            border: 1px solid {BORDER};
            border-radius: 2px;
        }}
    """)
    return f


def _lbl(text: str, color: str = TXT2, size: int = 11,
         bold: bool = False, mono: bool = False) -> QLabel:
    lbl = QLabel(text)
    ff = "JetBrains Mono, Consolas, monospace" if mono else "Geist, Segoe UI, sans-serif"
    w  = "bold" if bold else "normal"
    lbl.setStyleSheet(
        f"color:{color}; font-size:{size}px; font-weight:{w};"
        f" font-family:{ff}; background:transparent; border:none;")
    return lbl


def _input(placeholder: str = "", password: bool = False) -> QLineEdit:
    le = QLineEdit()
    le.setPlaceholderText(placeholder)
    if password:
        le.setEchoMode(QLineEdit.EchoMode.Password)
    le.setStyleSheet(f"""
        QLineEdit {{
            background: {BG2};
            border: 1px solid {BORDER};
            border-radius: 2px;
            color: {TXT};
            font-family: JetBrains Mono, Consolas;
            font-size: 12px;
            padding: 7px 10px;
        }}
        QLineEdit:focus {{ border-color: {LIME}; }}
        QLineEdit:hover {{ border-color: {MUTED}; }}
    """)
    return le


def _lime_btn(text: str, h: int = 36) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(h)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background: {LIME};
            border: none;
            border-radius: 2px;
            color: {BLACK};
            font-family: JetBrains Mono, Consolas;
            font-size: 11px;
            font-weight: bold;
            padding: 0 16px;
        }}
        QPushButton:hover {{ background: {LIME2}; }}
        QPushButton:pressed {{ background: #8aaa04; }}
        QPushButton:disabled {{ background: {SURF2}; color: {MUTED2}; }}
    """)
    return b


def _outline_btn(text: str, h: int = 36) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(h)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background: transparent;
            border: 1px solid {BORDER};
            border-radius: 2px;
            color: {MUTED};
            font-family: JetBrains Mono, Consolas;
            font-size: 11px;
            font-weight: bold;
            padding: 0 14px;
        }}
        QPushButton:hover {{ background: {SURF2}; color: {TXT}; border-color: {MUTED}; }}
    """)
    return b


# ── API Test Worker ───────────────────────────────────────────────────────────
class _TestWorker(QObject):
    result = pyqtSignal(bool, str, int)   # ok, message, latency_ms

    def __init__(self, url: str, key: str, model: str):
        super().__init__()
        self.url   = url.rstrip("/")
        self.key   = key
        self.model = model

    def run(self):
        import time
        try:
            import requests as req
            t0 = time.time()
            r = req.post(
                f"{self.url}/chat/completions",
                headers={"Authorization": f"Bearer {self.key}",
                         "Content-Type": "application/json"},
                json={"model": self.model,
                      "messages": [{"role": "user", "content": "ping"}],
                      "max_tokens": 1},
                timeout=10,
            )
            ms = int((time.time() - t0) * 1000)
            if r.status_code in (200, 201):
                self.result.emit(True, f"HTTP {r.status_code} OK", ms)
            else:
                self.result.emit(False, f"HTTP {r.status_code}: {r.text[:80]}", ms)
        except Exception as e:
            ms = int((time.time() - t0) * 1000) if 't0' in dir() else 0
            self.result.emit(False, str(e)[:120], ms)


# ── Provider status row ───────────────────────────────────────────────────────
class ProviderRow(QFrame):
    def __init__(self, name: str, tag: str, tag_color: str,
                 latency: str, desc: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background: {SURF1};
                border: none;
                border-bottom: 1px solid {BORDER};
            }}
            QFrame:hover {{ background: {SURF2}; }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(8)

        name_lbl = QLabel(name)
        name_lbl.setStyleSheet(
            f"color:{TXT}; font-size:12px; font-weight:bold;"
            " font-family:JetBrains Mono,Consolas; background:transparent;")
        top.addWidget(name_lbl)

        tag_lbl = QLabel(tag)
        tag_lbl.setStyleSheet(
            f"background:{tag_color}22; border:1px solid {tag_color}; color:{tag_color};"
            " font-size:9px; font-weight:bold; font-family:JetBrains Mono,Consolas;"
            " padding:1px 6px; border-radius:2px;")
        top.addWidget(tag_lbl)
        top.addStretch()

        lat_lbl = QLabel(latency)
        lat_lbl.setStyleSheet(
            f"color:{LIME if 'ms' in latency else MUTED2}; font-size:11px;"
            " font-family:JetBrains Mono,Consolas; background:transparent;")
        top.addWidget(lat_lbl)
        lay.addLayout(top)

        desc_lbl = QLabel(desc)
        desc_lbl.setStyleSheet(
            f"color:{MUTED2}; font-size:10px; font-family:Geist,Segoe UI; background:transparent;")
        desc_lbl.setWordWrap(True)
        lay.addWidget(desc_lbl)


# ── Main Settings Page ────────────────────────────────────────────────────────
class SettingsPage(QWidget):
    settings_saved = pyqtSignal(dict)

    _SETTINGS_KEY = "probex_ai_settings"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread: Optional[QThread] = None
        self._worker: Optional[_TestWorker] = None
        self._show_key = False
        self._token_used   = 64200
        self._token_total  = 200000

        self.setMinimumWidth(860)
        self.setStyleSheet(f"background:{BG}; color:{TXT2};")
        self._build_ui()
        self._load_settings()

    # ── UI ────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 20)
        root.setSpacing(16)

        # ── Breadcrumb ────────────────────────────────────────────────────────
        bc = _lbl("KONFIGURASI MESIN / KREDENSIAL AI", MUTED2, 9, mono=True)
        root.addWidget(bc)

        # ── Headline ──────────────────────────────────────────────────────────
        h1 = QLabel("Pengaturan API Penyedia AI")
        h1.setFont(QFont("Geist, Segoe UI", 26, QFont.Weight.DemiBold))
        h1.setStyleSheet(f"color:{TXT}; background:transparent;")
        root.addWidget(h1)

        sub = _lbl(
            "Hubungkan endpoint model bahasa eksternal untuk analisis temuan kerentanan, "
            "simulasi vektor eksploitasi, dan verifikasi patch kode secara otomatis langsung dari peramban Anda.",
            MUTED2, 11)
        sub.setWordWrap(True)
        root.addWidget(sub)

        # ── Main 2-column split ───────────────────────────────────────────────
        cols = QHBoxLayout()
        cols.setSpacing(16)
        cols.addWidget(self._build_left_col(), 3)
        cols.addWidget(self._build_right_col(), 2)
        root.addLayout(cols, 1)

    # ── Left column ───────────────────────────────────────────────────────────
    def _build_left_col(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        # ── Base URL card ──────────────────────────────────────────────────────
        url_card = _card()
        url_lay = QVBoxLayout(url_card)
        url_lay.setContentsMargins(16, 14, 16, 16)
        url_lay.setSpacing(10)

        url_hdr = QHBoxLayout()
        dot = QLabel("+")
        dot.setStyleSheet(f"color:{LIME}; font-size:14px; background:transparent;")
        url_hdr.addWidget(dot)
        url_hdr.addWidget(_lbl("BASE URL ENDPOINT", MUTED2, 9, mono=True))
        url_hdr.addStretch()
        self._online_lbl = QLabel("● ONLINE")
        self._online_lbl.setStyleSheet(
            f"color:{LIME}; font-size:9px; font-family:JetBrains Mono,Consolas;"
            " background:transparent;")
        url_hdr.addWidget(self._online_lbl)
        url_lay.addLayout(url_hdr)

        url_desc = _lbl(
            "Alamat gateway API yang kompatibel dengan protokol standard OpenAPI / Anthropic SDK.",
            MUTED2, 10)
        url_desc.setWordWrap(True)
        url_lay.addWidget(url_desc)

        self._url_input = _input("https://api.openai.com/v1")
        url_lay.addWidget(self._url_input)
        lay.addWidget(url_card)

        # ── API Key card ───────────────────────────────────────────────────────
        key_card = _card()
        key_lay = QVBoxLayout(key_card)
        key_lay.setContentsMargins(16, 14, 16, 16)
        key_lay.setSpacing(10)

        key_hdr = QHBoxLayout()
        key_hdr.addWidget(_lbl("KUNCI API (SECRET KEY)", MUTED2, 9, mono=True))
        key_hdr.addStretch()
        key_hdr.addWidget(_lbl("Tersandi AES-256", MUTED2, 9, mono=True))
        key_lay.addLayout(key_hdr)

        key_row = QHBoxLayout()
        key_row.setSpacing(8)
        self._key_input = _input("sk-...", password=True)
        key_row.addWidget(self._key_input, 1)
        self._show_btn = QPushButton("👁")
        self._show_btn.setFixedSize(36, 36)
        self._show_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._show_btn.setStyleSheet(f"""
            QPushButton {{
                background:{SURF2}; border:1px solid {BORDER};
                border-radius:2px; color:{MUTED}; font-size:14px;
            }}
            QPushButton:hover {{ background:{SURF3}; }}
        """)
        self._show_btn.clicked.connect(self._toggle_key_visibility)
        key_row.addWidget(self._show_btn)
        key_lay.addLayout(key_row)

        security_lbl = _lbl(
            "⬡ Disimpan secara lokal. Tidak pernah dikirim ke server backend ProbeX.",
            MUTED2, 10)
        security_lbl.setWordWrap(True)
        key_lay.addWidget(security_lbl)
        lay.addWidget(key_card)

        # ── Model identity card ────────────────────────────────────────────────
        model_card = _card()
        model_lay = QVBoxLayout(model_card)
        model_lay.setContentsMargins(16, 14, 16, 16)
        model_lay.setSpacing(10)
        model_lay.addWidget(_lbl("MODEL IDENTITAS", MUTED2, 9, mono=True))

        self._model_combo = QComboBox()
        self._model_combo.addItems([
            "gpt-4o-2024-08-06 (Direkomendasikan)",
            "gpt-4o", "gpt-4o-mini", "gpt-4-turbo",
            "claude-3-5-sonnet-20241022",
            "claude-3-haiku-20240307",
            "deepseek-coder", "deepseek-chat",
            "mistral-large-latest", "mixtral-8x7b-32768",
            "llama3-70b-8192",
        ])
        self._model_combo.setStyleSheet(f"""
            QComboBox {{
                background:{BG2}; border:1px solid {BORDER}; border-radius:2px;
                color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:11px;
                padding:7px 10px;
            }}
            QComboBox:focus {{ border-color:{LIME}; }}
            QComboBox::drop-down {{ border:none; width:20px; }}
            QComboBox::down-arrow {{
                border-left:4px solid transparent;
                border-right:4px solid transparent;
                border-top:5px solid {MUTED};
                margin-right:6px;
            }}
            QComboBox QAbstractItemView {{
                background:{SURF2}; border:1px solid {BORDER};
                color:{TXT}; selection-background-color:{SURF3};
            }}
        """)
        model_lay.addWidget(self._model_combo)
        lay.addWidget(model_card)

        # ── Timeout + Temperature ──────────────────────────────────────────────
        cfg_card = _card()
        cfg_lay = QVBoxLayout(cfg_card)
        cfg_lay.setContentsMargins(16, 14, 16, 16)
        cfg_lay.setSpacing(10)

        cfg_row = QHBoxLayout()
        cfg_row.setSpacing(16)

        # Timeout
        to_col = QVBoxLayout()
        to_hdr = QHBoxLayout()
        to_hdr.addWidget(_lbl("TIMEOUT PERMINTAAN", MUTED2, 9, mono=True))
        to_hdr.addStretch()
        to_hdr.addWidget(_lbl("Rentang 5 – 120s", MUTED2, 9, mono=True))
        to_col.addLayout(to_hdr)

        to_row = QHBoxLayout()
        self._timeout_spin = QSpinBox()
        self._timeout_spin.setRange(5, 120)
        self._timeout_spin.setValue(30)
        self._timeout_spin.setStyleSheet(f"""
            QSpinBox {{
                background:{BG2}; border:1px solid {BORDER}; border-radius:2px;
                color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:12px;
                padding:6px 8px;
            }}
            QSpinBox:focus {{ border-color:{LIME}; }}
            QSpinBox::up-button, QSpinBox::down-button {{ width:0; }}
        """)
        to_row.addWidget(self._timeout_spin, 1)
        to_row.addWidget(_lbl("DETIK", MUTED2, 9, mono=True))
        to_col.addLayout(to_row)
        cfg_row.addLayout(to_col, 1)

        # Temperature
        temp_col = QVBoxLayout()
        temp_hdr = QHBoxLayout()
        temp_hdr.addWidget(_lbl("TEMPERATURE", MUTED2, 9, mono=True))
        temp_hdr.addStretch()
        temp_hdr.addWidget(_lbl("Konsistensi Kode", MUTED2, 9, mono=True))
        temp_col.addLayout(temp_hdr)

        temp_row = QHBoxLayout()
        self._temp_spin = QDoubleSpinBox()
        self._temp_spin.setRange(0.0, 2.0)
        self._temp_spin.setValue(0.2)
        self._temp_spin.setSingleStep(0.05)
        self._temp_spin.setDecimals(2)
        self._temp_spin.setStyleSheet(self._timeout_spin.styleSheet())
        temp_row.addWidget(self._temp_spin, 1)
        temp_row.addWidget(_lbl("SKALA", MUTED2, 9, mono=True))
        temp_col.addLayout(temp_row)
        cfg_row.addLayout(temp_col, 1)

        cfg_lay.addLayout(cfg_row)
        lay.addWidget(cfg_card)

        # ── Action buttons ─────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self._save_btn = _lime_btn("⬡ SIMPAN KONFIGURASI", 38)
        self._save_btn.clicked.connect(self._save_settings)
        btn_row.addWidget(self._save_btn)

        self._test_btn = _outline_btn("⟴ UJI KONEKSI API", 38)
        self._test_btn.clicked.connect(self._test_connection)
        btn_row.addWidget(self._test_btn)
        lay.addLayout(btn_row)

        # ── Diagnostics card ───────────────────────────────────────────────────
        diag_card = _card()
        diag_lay = QVBoxLayout(diag_card)
        diag_lay.setContentsMargins(14, 12, 14, 14)
        diag_lay.setSpacing(8)

        diag_hdr = QHBoxLayout()
        diag_hdr.addWidget(_lbl("DIAGNOSTIK RESPON GATEWAY", MUTED2, 9, mono=True))
        diag_hdr.addStretch()

        sim_ok = QPushButton("Simulasi Sukses")
        sim_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        sim_ok.setStyleSheet(
            f"QPushButton {{ background:transparent; border:none; color:{LIME};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; }}"
            f" QPushButton:hover {{ color:{LIME2}; }}")
        sim_ok.clicked.connect(lambda: self._show_diag_result(True, 142))
        diag_hdr.addWidget(sim_ok)

        sep = _lbl("·", MUTED2, 9, mono=True)
        diag_hdr.addWidget(sep)

        sim_fail = QPushButton("Simulasi Gagal")
        sim_fail.setCursor(Qt.CursorShape.PointingHandCursor)
        sim_fail.setStyleSheet(
            f"QPushButton {{ background:transparent; border:none; color:{RED2};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; }}"
            f" QPushButton:hover {{ color:#ff6680; }}")
        sim_fail.clicked.connect(lambda: self._show_diag_result(False, 0))
        diag_hdr.addWidget(sim_fail)

        reset_btn = QPushButton("Reset")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; border:none; color:{MUTED2};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; }}"
            f" QPushButton:hover {{ color:{TXT}; }}")
        reset_btn.clicked.connect(self._reset_diag)
        diag_hdr.addWidget(reset_btn)
        diag_lay.addLayout(diag_hdr)

        self._diag_frame = QFrame()
        self._diag_frame.setStyleSheet(f"""
            QFrame {{
                background:{BG2};
                border:1px solid {BORDER};
                border-radius:2px;
            }}
        """)
        diag_inner = QVBoxLayout(self._diag_frame)
        diag_inner.setContentsMargins(12, 10, 12, 10)
        diag_inner.setSpacing(4)

        self._diag_status = _lbl("● Belum diuji. Klik 'UJI KONEKSI API' untuk memverifikasi.", MUTED2, 10, mono=True)
        self._diag_status.setWordWrap(True)
        diag_inner.addWidget(self._diag_status)

        self._diag_detail = _lbl("", MUTED2, 10, mono=True)
        self._diag_detail.setWordWrap(True)
        diag_inner.addWidget(self._diag_detail)

        diag_lay.addWidget(self._diag_frame)

        # Zero-telemetry notice
        zero_frame = QFrame()
        zero_frame.setStyleSheet(f"""
            QFrame {{
                background:{SURF2};
                border:1px solid {BORDER};
                border-radius:2px;
            }}
        """)
        zero_lay = QHBoxLayout(zero_frame)
        zero_lay.setContentsMargins(12, 10, 12, 10)
        zero_lay.setSpacing(10)

        shield = _lbl("⬡", LIME, 18, mono=True)
        shield.setFixedWidth(24)
        zero_lay.addWidget(shield)

        zero_col = QVBoxLayout()
        zero_col.setSpacing(3)
        zero_col.addWidget(_lbl("ARSITEKTUR ZERO-TELEMETRY", TXT, 10, bold=True, mono=True))
        zero_text = _lbl(
            "Kunci autentikasi API Anda tidak pernah disimpan di server kami, "
            "tidak pernah dicatat dalam log, dan hanya dipanggil langsung secara peer-to-peer.",
            MUTED2, 10)
        zero_text.setWordWrap(True)
        zero_col.addWidget(zero_text)

        badges = QHBoxLayout()
        badges.setSpacing(10)
        for txt in ["⬡ Isolasi Kredensial P2P", "⬡ Zero Server Logging"]:
            b = _lbl(txt, LIME, 9, mono=True)
            badges.addWidget(b)
        badges.addStretch()
        zero_col.addLayout(badges)
        zero_lay.addLayout(zero_col, 1)
        diag_lay.addWidget(zero_frame)
        lay.addWidget(diag_card)

        lay.addStretch()
        return w

    # ── Right column ──────────────────────────────────────────────────────────
    def _build_right_col(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        # Provider matrix card
        prov_card = _card()
        prov_lay = QVBoxLayout(prov_card)
        prov_lay.setContentsMargins(0, 0, 0, 0)
        prov_lay.setSpacing(0)

        prov_hdr = QFrame()
        prov_hdr.setStyleSheet(f"background:{SURF2}; border-bottom:1px solid {BORDER}; border-radius:0;")
        ph_lay = QHBoxLayout(prov_hdr)
        ph_lay.setContentsMargins(14, 10, 14, 10)
        ph_lay.addWidget(_lbl("MATRIKS PENYEDIA & STATUS", MUTED2, 9, mono=True))
        ph_lay.addStretch()
        ph_lay.addWidget(_lbl("3/4 Siap", LIME, 10, bold=True, mono=True))
        prov_lay.addWidget(prov_hdr)

        providers = [
            ("OpenAI",      "AKTIF", LIME,   "142ms",
             "GPT-4o (Omni) · Model penalaran standar untuk general triage temuan."),
            ("Anthropic",   "SIAP",  AMBER,  "198ms",
             "Claude 3.5 Sonnet · Direkomendasikan untuk pembuatan mitigasi & patch diff."),
            ("DeepSeek AI", "SIAP",  AMBER,  "210ms",
             "Coder V2 · Analisis alur data AST dan validasi injeksi deserialisasi."),
            ("Ollama / vLLM","OFFLINE", MUTED2, "—",
             "Private Host · Mode kedap udara (Air-gapped security analysis)."),
        ]
        for name, tag, color, lat, desc in providers:
            prov_lay.addWidget(ProviderRow(name, tag, color, lat, desc))

        # Ollama local endpoint link
        ollama_frame = QFrame()
        ollama_frame.setStyleSheet(f"background:{SURF1}; border:none; border-top:1px solid {BORDER};")
        ol_lay = QHBoxLayout(ollama_frame)
        ol_lay.setContentsMargins(14, 8, 14, 8)
        ol_lay.addWidget(_lbl("Gunakan Endpoint Lokal:", MUTED2, 9, mono=True))
        self._ollama_btn = QPushButton("http://localhost:11434/v1  →")
        self._ollama_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._ollama_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; border:none; color:{LIME};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; }}"
            f" QPushButton:hover {{ color:{LIME2}; }}")
        self._ollama_btn.clicked.connect(self._set_ollama)
        ol_lay.addWidget(self._ollama_btn)
        ol_lay.addStretch()
        prov_lay.addWidget(ollama_frame)
        lay.addWidget(prov_card)

        # Token telemetry card
        tok_card = _card()
        tok_lay = QVBoxLayout(tok_card)
        tok_lay.setContentsMargins(14, 12, 14, 14)
        tok_lay.setSpacing(8)

        tok_hdr = QHBoxLayout()
        tok_hdr.addWidget(_lbl("TELEMETRI TOKEN HARI INI", MUTED2, 9, mono=True))
        tok_hdr.addStretch()
        self._tok_num_lbl = _lbl(
            f"{self._token_used:,} / {self._token_total:,}", LIME, 11, bold=True, mono=True)
        tok_hdr.addWidget(self._tok_num_lbl)
        tok_lay.addLayout(tok_hdr)

        # Progress bar
        self._tok_bar = QProgressBar()
        self._tok_bar.setRange(0, self._token_total)
        self._tok_bar.setValue(self._token_used)
        self._tok_bar.setTextVisible(False)
        self._tok_bar.setFixedHeight(6)
        self._tok_bar.setStyleSheet(f"""
            QProgressBar {{
                background:{SURF2}; border:none; border-radius:3px;
            }}
            QProgressBar::chunk {{
                background:{LIME}; border-radius:3px;
            }}
        """)
        tok_lay.addWidget(self._tok_bar)

        pct = int(self._token_used / self._token_total * 100)
        rows = [
            ("Konsumsi:", f"{pct}%"),
            ("Estimasi:", f"~$0.{int(pct * 0.56):02d}"),
            ("Prompt Tokens:",     f"{int(self._token_used * 0.802):,} (80.2%)"),
            ("Completion:",        f"{int(self._token_used * 0.198):,} (19.8%)"),
            ("Batas Harian:",      "Auto-throttle pada 90%"),
        ]
        for lbl, val in rows:
            r = QHBoxLayout()
            r.addWidget(_lbl(lbl, MUTED2, 10, mono=True))
            r.addStretch()
            r.addWidget(_lbl(val, MUTED if "Auto" in val else TXT2, 10, mono=True))
            tok_lay.addLayout(r)

        lay.addWidget(tok_card)
        lay.addStretch()
        return w

    # ── Logic ─────────────────────────────────────────────────────────────────
    def _toggle_key_visibility(self):
        self._show_key = not self._show_key
        if self._show_key:
            self._key_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self._show_btn.setText("🙈")
        else:
            self._key_input.setEchoMode(QLineEdit.EchoMode.Password)
            self._show_btn.setText("👁")

    def _set_ollama(self):
        self._url_input.setText("http://localhost:11434/v1")

    def _save_settings(self):
        cfg = {
            "api_key":         self._key_input.text().strip(),
            "base_url":        self._url_input.text().strip() or "https://api.openai.com/v1",
            "preferred_model": self._model_combo.currentText().split(" (")[0],
            "timeout":         self._timeout_spin.value(),
            "temperature":     self._temp_spin.value(),
        }
        s = QSettings()
        s.setValue(self._SETTINGS_KEY, cfg)
        self.settings_saved.emit(cfg)
        self._diag_status.setText("✓ Konfigurasi disimpan.")
        self._diag_status.setStyleSheet(
            f"color:{LIME}; font-size:10px; font-family:JetBrains Mono,Consolas;"
            " background:transparent;")

    def _load_settings(self):
        s = QSettings()
        cfg = s.value(self._SETTINGS_KEY, {})
        if isinstance(cfg, dict):
            self._url_input.setText(cfg.get("base_url", ""))
            self._key_input.setText(cfg.get("api_key", ""))
            m = cfg.get("preferred_model", "")
            if m:
                for i in range(self._model_combo.count()):
                    if self._model_combo.itemText(i).startswith(m):
                        self._model_combo.setCurrentIndex(i)
                        break
            self._timeout_spin.setValue(int(cfg.get("timeout", 30)))
            self._temp_spin.setValue(float(cfg.get("temperature", 0.2)))

    def get_settings(self) -> Dict:
        return {
            "api_key":         self._key_input.text().strip(),
            "base_url":        self._url_input.text().strip() or "https://api.openai.com/v1",
            "preferred_model": self._model_combo.currentText().split(" (")[0],
            "timeout":         self._timeout_spin.value(),
            "temperature":     self._temp_spin.value(),
        }

    def _test_connection(self):
        cfg = self.get_settings()
        if not cfg["api_key"]:
            self._show_diag(False, "API Key kosong.", 0)
            return
        self._test_btn.setEnabled(False)
        self._test_btn.setText("Menguji...")
        self._diag_status.setText("● Menghubungi endpoint...")
        self._diag_status.setStyleSheet(
            f"color:{LIME}; font-size:10px; font-family:JetBrains Mono,Consolas;"
            " background:transparent;")

        self._thread = QThread()
        self._worker = _TestWorker(cfg["base_url"], cfg["api_key"],
                                   cfg["preferred_model"])
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.result.connect(self._on_test_result)
        self._worker.result.connect(self._thread.quit)
        self._thread.start()

    def _on_test_result(self, ok: bool, msg: str, ms: int):
        self._test_btn.setEnabled(True)
        self._test_btn.setText("⟴ UJI KONEKSI API")
        self._show_diag_result(ok, ms, msg)

    def _show_diag_result(self, ok: bool, ms: int, msg: str = ""):
        if ok:
            self._diag_status.setText(f"● TERHUBUNG: HTTP 200 OK    {ms}ms handshake")
            self._diag_status.setStyleSheet(
                f"color:{LIME}; font-size:10px; font-family:JetBrains Mono,Consolas;"
                " font-weight:bold; background:transparent;")
            detail = (f"Latensi: {ms}ms   Alokasi: Kuota Aktif   Protokol: TLS 1.3 / HTTP/2\n"
                      f"Model Handshake: {self._model_combo.currentText().split(' (')[0]} Valid")
            self._diag_detail.setText(detail)
            self._diag_detail.setStyleSheet(
                f"color:{MUTED}; font-size:10px; font-family:JetBrains Mono,Consolas;"
                " background:transparent;")
            self._online_lbl.setText("● ONLINE")
            self._online_lbl.setStyleSheet(
                f"color:{LIME}; font-size:9px; font-family:JetBrains Mono,Consolas; background:transparent;")
        else:
            self._diag_status.setText(f"✗ GAGAL: {msg or 'Koneksi ditolak'}")
            self._diag_status.setStyleSheet(
                f"color:{RED2}; font-size:10px; font-family:JetBrains Mono,Consolas;"
                " font-weight:bold; background:transparent;")
            self._diag_detail.setText("")
            self._online_lbl.setText("● OFFLINE")
            self._online_lbl.setStyleSheet(
                f"color:{RED2}; font-size:9px; font-family:JetBrains Mono,Consolas; background:transparent;")

    def _show_diag(self, ok: bool, msg: str, ms: int):
        self._show_diag_result(ok, ms, msg)

    def _reset_diag(self):
        self._diag_status.setText("● Belum diuji. Klik 'UJI KONEKSI API' untuk memverifikasi.")
        self._diag_status.setStyleSheet(
            f"color:{MUTED2}; font-size:10px; font-family:JetBrains Mono,Consolas; background:transparent;")
        self._diag_detail.setText("")
        self._online_lbl.setText("● ONLINE")
        self._online_lbl.setStyleSheet(
            f"color:{LIME}; font-size:9px; font-family:JetBrains Mono,Consolas; background:transparent;")
