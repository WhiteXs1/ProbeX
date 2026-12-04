"""ProbeX GUI - Monitor Page (Page 4) — Apache Log Monitor (Real-Time Simulation)"""
from __future__ import annotations
import random
import csv
import os
from datetime import datetime
from collections import deque
from typing import List, Dict, Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QScrollArea, QFrame, QTableWidget,
    QTableWidgetItem, QHeaderView, QSplitter, QSizePolicy,
    QFileDialog, QMessageBox, QTextEdit, QAbstractItemView,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QThread, QObject, QRect, QPointF
from PyQt6.QtGui import (
    QFont, QColor, QPainter, QPen, QBrush, QLinearGradient, QPalette
)

try:
    from probex_gui.theme import load_fonts
except ImportError:
    def load_fonts():
        return {}

# ─── Color palette ───────────────────────────────────────────────────────────
BG      = "#131411"
BG2     = "#0e0f0c"
SURF1   = "#1f201d"
SURF2   = "#2a2a27"
SURF3   = "#343531"
TXT     = "#fdffe8"
TXT2    = "#e4e2dd"
MUTED   = "#c5c9ae"
MUTED2  = "#8f937a"
LIME    = "#afd505"
LIME2   = "#caf233"
RED     = "#92011a"
RED2    = "#ff3366"
ORANGE  = "#f97316"
YELLOW  = "#fbbf24"
BORDER  = "#454934"
BLACK   = "#0a0d04"


def _label(text: str, color: str = TXT, size: int = 11,
           bold: bool = False, mono: bool = False) -> QLabel:
    lbl = QLabel(text)
    ff = "JetBrains Mono, Consolas, monospace" if mono else "Geist, Segoe UI, sans-serif"
    w  = "bold" if bold else "normal"
    lbl.setStyleSheet(
        f"color:{color}; font-size:{size}px; font-weight:{w};"
        f" font-family:{ff}; background:transparent; border:none;"
    )
    return lbl


def _card(parent=None) -> QFrame:
    f = QFrame(parent)
    f.setStyleSheet(f"""
        QFrame {{
            background: {SURF1};
            border: 1px solid {BORDER};
            border-radius: 2px;
        }}
    """)
    return f


def _outline_btn(text: str, color: str = MUTED) -> QPushButton:
    b = QPushButton(text)
    b.setStyleSheet(f"""
        QPushButton {{
            background: transparent;
            border: 1px solid {BORDER};
            border-radius: 2px;
            color: {color};
            font-family: JetBrains Mono, Consolas;
            font-size: 10px;
            font-weight: bold;
            padding: 4px 10px;
        }}
        QPushButton:hover {{ background: {SURF2}; color: {TXT}; }}
        QPushButton:checked {{ border-color: {LIME}; color: {LIME}; background: {SURF3}; }}
    """)
    return b


def _lime_btn(text: str) -> QPushButton:
    b = QPushButton(text)
    b.setStyleSheet(f"""
        QPushButton {{
            background: {LIME};
            border: none;
            border-radius: 2px;
            color: {BLACK};
            font-family: JetBrains Mono, Consolas;
            font-size: 10px;
            font-weight: bold;
            padding: 5px 12px;
        }}
        QPushButton:hover {{ background: {LIME2}; }}
    """)
    return b


# ─── Pulsing blink dot ────────────────────────────────────────────────────────
class _BlinkDot(QLabel):
    def __init__(self, on_color=RED2, off_color=RED, interval=800):
        super().__init__("⬤")
        self._on  = on_color
        self._off = off_color
        self._state = True
        self._update()
        t = QTimer(self)
        t.timeout.connect(self._blink)
        t.start(interval)

    def _update(self):
        c = self._on if self._state else self._off
        self.setStyleSheet(f"color:{c}; font-size:9px; background:transparent; border:none;")

    def _blink(self):
        self._state = not self._state
        self._update()


# ─── Stat mini-card ───────────────────────────────────────────────────────────
class _StatCard(QFrame):
    def __init__(self, title: str, value: str, badge: str = "",
                 badge_color: str = LIME, subtitle: str = ""):
        super().__init__()
        self.setStyleSheet(f"""
            QFrame {{
                background: {SURF1};
                border: 1px solid {BORDER};
                border-radius: 2px;
                padding: 2px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(3)

        hdr = QHBoxLayout()
        hdr.addWidget(_label(title, MUTED2, 9, True, True))
        hdr.addStretch()
        if badge:
            bdg = _label(badge, badge_color, 9, True, True)
            bdg.setStyleSheet(
                f"color:{badge_color}; font-size:9px; font-weight:bold;"
                f" font-family:JetBrains Mono,Consolas;"
                f" background:{SURF2}; border:1px solid {badge_color};"
                " border-radius:2px; padding:1px 5px;"
            )
            hdr.addWidget(bdg)
        lay.addLayout(hdr)

        self.val_lbl = _label(value, TXT, 15, True)
        lay.addWidget(self.val_lbl)

        if subtitle:
            lay.addWidget(_label(subtitle, MUTED2, 9))

    def set_value(self, v: str):
        self.val_lbl.setText(v)


# ─── Line chart widget ────────────────────────────────────────────────────────
class _ChartWidget(QWidget):
    """QPainter-based rolling line chart for poisoning frequency."""

    def __init__(self, capacity: int = 60, parent=None):
        super().__init__(parent)
        self._data: deque[float] = deque([0.0] * capacity, maxlen=capacity)
        self._capacity = capacity
        self.setMinimumHeight(140)
        self.setStyleSheet(f"background:{BG2}; border:1px solid {BORDER}; border-radius:2px;")

    def push(self, value: float):
        self._data.append(value)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        pad_l, pad_r, pad_t, pad_b = 36, 12, 12, 24

        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        # Background
        p.fillRect(0, 0, w, h, QColor(BG2))

        data_list = list(self._data)
        max_val = max(data_list) if any(d > 0 for d in data_list) else 1.0

        # Grid lines (3 horizontal)
        pen_grid = QPen(QColor(BORDER))
        pen_grid.setWidth(1)
        p.setPen(pen_grid)
        for i in range(4):
            y = pad_t + int(plot_h * i / 3)
            p.drawLine(pad_l, y, pad_l + plot_w, y)
            val = max_val * (1 - i / 3)
            p.setPen(QColor(MUTED2))
            p.setFont(QFont("JetBrains Mono", 7))
            p.drawText(2, y + 4, f"{int(val):3d}")
            p.setPen(pen_grid)

        # X axis labels
        p.setPen(QColor(MUTED2))
        p.setFont(QFont("JetBrains Mono", 7))
        for i in range(0, self._capacity, 10):
            x = pad_l + int(plot_w * i / (self._capacity - 1))
            p.drawText(x - 8, h - 4, f"-{self._capacity - i}s")

        if len(data_list) < 2:
            p.end()
            return

        # Gradient fill
        path_points = []
        for i, val in enumerate(data_list):
            x = pad_l + int(plot_w * i / (self._capacity - 1))
            y = pad_t + int(plot_h * (1 - val / max_val))
            path_points.append((x, y))

        # Draw filled area (orange with low alpha)
        from PyQt6.QtGui import QPolygonF
        poly = QPolygonF()
        poly.append(QPointF(path_points[0][0], pad_t + plot_h))
        for px, py in path_points:
            poly.append(QPointF(px, py))
        poly.append(QPointF(path_points[-1][0], pad_t + plot_h))

        grad = QLinearGradient(0, pad_t, 0, pad_t + plot_h)
        grad.setColorAt(0, QColor(ORANGE + "88"))
        grad.setColorAt(1, QColor(ORANGE + "00"))
        p.setBrush(QBrush(grad))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawPolygon(poly)

        # Draw line
        pen_line = QPen(QColor(ORANGE))
        pen_line.setWidth(2)
        p.setPen(pen_line)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i in range(1, len(path_points)):
            x0, y0 = path_points[i - 1]
            x1, y1 = path_points[i]
            p.drawLine(x0, y0, x1, y1)

        # Peak marker
        if data_list:
            peak_idx = data_list.index(max(data_list))
            px, py = path_points[peak_idx]
            p.setPen(QPen(QColor(RED2), 1))
            p.setBrush(QBrush(QColor(RED2)))
            p.drawEllipse(px - 4, py - 4, 8, 8)
            p.setPen(QColor(TXT))
            p.setFont(QFont("JetBrains Mono", 7))
            p.drawText(px + 6, py - 2, f"↑{int(max(data_list))}")

        p.end()


# ─── Apache log simulator ─────────────────────────────────────────────────────
_IPS = [
    "185.220.101.47", "194.165.16.11", "10.0.0.1", "192.168.1.105",
    "45.33.32.156",   "172.67.75.84",  "23.95.0.14","77.88.5.242",
    "203.0.113.42",   "198.51.100.7",  "1.2.3.4",   "5.6.7.8",
]
_PATHS = [
    "/", "/index.php", "/wp-login.php", "/admin", "/api/v1/users",
    "/api/v2/token", "/search?q=test", "/contact", "/static/app.js",
    "/uploads/file.php",
]
_ATTACK_PATHS = [
    "/index.php?page=../../etc/passwd",
    "/search?q=1' OR '1'='1",
    "/api/v1/users?id=1 UNION SELECT * FROM users--",
    "/<script>alert(document.cookie)</script>",
    "/api/v2/data?file=/etc/passwd%00",
    "/wp-admin/admin-ajax.php?action=../../config",
    "/cgi-bin/.%2e/%2e%2e/etc/passwd",
]
_METHODS  = ["GET", "GET", "GET", "POST", "POST", "PUT", "DELETE"]
_UAS      = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "sqlmap/1.7.8#stable (https://sqlmap.org)",
    "curl/7.88.1",
    "python-requests/2.31.0",
    "Nikto/2.1.6",
    "Mozilla/5.0 (compatible; Googlebot/2.1)",
    "X-Forwarded-For: {{7*7}}",
]
_ATTACK_TYPES = [
    "LFI Attempt", "SQL Injection", "XSS Payload",
    "Log Poisoning", "Cache Smuggling", "Path Traversal",
]
_STATUS_WEIGHTS = [200]*8 + [301, 302, 400, 401, 403, 404, 500, 503]


def _gen_log() -> Dict:
    is_attack = random.random() < 0.12
    ip        = random.choice(_IPS)
    method    = random.choice(_METHODS)
    path      = random.choice(_ATTACK_PATHS if is_attack else _PATHS)
    ua        = random.choice(_UAS)
    status    = str(random.choice(_STATUS_WEIGHTS))
    if is_attack:
        status = random.choice(["200", "403", "500"])
    return {
        "time":     datetime.now().strftime("%H:%M:%S.%f")[:-3],
        "ip":       ip,
        "method":   method,
        "path":     path[:60],
        "ua":       ua[:55],
        "status":   status,
        "attack":   is_attack,
        "atk_type": random.choice(_ATTACK_TYPES) if is_attack else "",
    }


# ─── Alert item widget ────────────────────────────────────────────────────────
class _AlertItem(QFrame):
    block_clicked  = pyqtSignal(str)
    detail_clicked = pyqtSignal(str)

    def __init__(self, level: str, title: str, ago: str, ip: str, action: str):
        super().__init__()
        self.setStyleSheet(f"""
            QFrame {{
                background: {SURF2};
                border: 1px solid {BORDER};
                border-radius: 2px;
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(4)

        level_colors = {"KRITIS": RED2, "SEDANG": ORANGE, "INFO": "#3b82f6"}
        level_col = level_colors.get(level, MUTED)

        hdr = QHBoxLayout()
        badge = _label(f" {level} ", level_col, 9, True, True)
        badge.setStyleSheet(
            f"color:{level_col}; font-size:9px; font-weight:bold;"
            f" font-family:JetBrains Mono,Consolas;"
            f" background:{SURF3}; border:1px solid {level_col};"
            " border-radius:2px; padding:1px 5px;"
        )
        hdr.addWidget(badge)
        hdr.addWidget(_label(title, TXT2, 10, True))
        hdr.addStretch()
        hdr.addWidget(_label(ago, MUTED2, 9))
        lay.addLayout(hdr)

        ip_row = QHBoxLayout()
        ip_row.addWidget(_label(ip, MUTED, 9, False, True))
        ip_row.addStretch()
        act_btn = QPushButton(action)
        act_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none;
                color: {LIME}; font-size: 9px;
                font-family: JetBrains Mono, Consolas;
                text-decoration: underline;
            }}
        """)
        act_btn.clicked.connect(lambda: self.block_clicked.emit(ip))
        ip_row.addWidget(act_btn)
        lay.addLayout(ip_row)


# ─── MONITOR PAGE ─────────────────────────────────────────────────────────────
class MonitorPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_live  = True
        self._blocked_ips: set = set()
        self._total_req  = 1_284_920
        self._suspicious = 48
        self.setMinimumWidth(880)
        self._anomali    = 7
        self._blocked    = 19
        self._waf_drop   = 334
        self._req_rate   = 142
        self._chart_data: deque[float] = deque([0.0] * 60, maxlen=60)
        self._log_rows: list = []
        self._max_rows = 250
        # Low memory limits
        self._max_log_rows = 500
        self._max_alert_rows = 200

        self.setStyleSheet(f"background:{BG}; color:{TXT};")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._build_top_bar(root)
        self._build_stats_row(root)
        self._build_filter_row(root)
        self._build_workspace(root)

        # Timers — NOT started automatically; start only when user activates monitoring
        self._log_timer = QTimer(self)
        self._log_timer.timeout.connect(self._add_log_row)

        self._chart_timer = QTimer(self)
        self._chart_timer.timeout.connect(self._update_chart)

        self._blink_timer = QTimer(self)
        self._blink_timer.timeout.connect(self._update_stats_counters)

        self._is_monitoring = False

    # ── Top bar ───────────────────────────────────────────────────────────────
    def _build_top_bar(self, root):
        bar = QFrame()
        bar.setFixedHeight(44)
        bar.setStyleSheet(f"background:{SURF1}; border-bottom:1px solid {BORDER};")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(16, 0, 16, 0)
        lay.setSpacing(0)

        info = _label(
            "TARGET: apache-cluster-node-04  |  /var/log/apache2/access.log"
            "  |  PID: 41922  |  DAEMON: httpd-worker",
            MUTED2, 9, False, True
        )
        lay.addWidget(info)
        lay.addStretch()

        blink = _BlinkDot(RED2, RED, 800)
        lay.addWidget(blink)
        lay.addSpacing(4)
        self._live_lbl = _label("IDLE — Tekan tombol untuk mulai", MUTED2, 9, True, True)
        lay.addWidget(self._live_lbl)
        lay.addSpacing(14)

        self._pause_btn = QPushButton("▶  MULAI PEMANTAUAN")
        self._pause_btn.setCheckable(True)
        self._pause_btn.setStyleSheet(f"""
            QPushButton {{
                background: {LIME}22;
                border: 1px solid {LIME};
                border-radius: 2px;
                color: {LIME};
                font-size: 10px;
                font-family: JetBrains Mono, Consolas;
                font-weight: bold;
                padding: 5px 14px;
            }}
            QPushButton:checked {{
                background: {YELLOW}22;
                border-color: {YELLOW}; color: {YELLOW};
            }}
        """)
        self._pause_btn.clicked.connect(self._toggle_pause)
        lay.addWidget(self._pause_btn)
        root.addWidget(bar)

    # ── Stats row ─────────────────────────────────────────────────────────────
    def _build_stats_row(self, root):
        row = QFrame()
        row.setStyleSheet(f"background:{BG}; border:none;")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(10)

        self._stat_req   = _StatCard("PERMINTAAN DITERIMA", f"{self._total_req:,}",
                                     f"+{self._req_rate} req/s", LIME, "Diakumulasi 5h 3m")
        self._stat_sus   = _StatCard("MENCURIGAKAN", str(self._suspicious),
                                     "", RED2, "vektor teridentifikasi")
        self._stat_anom  = _StatCard("ANOMALI", str(self._anomali),
                                     "⚠ ALERT", ORANGE)
        self._stat_block = _StatCard("DIBLOKIR OTOMATIS", f"{self._blocked} IP",
                                     "", RED2, "di karantina")
        self._stat_waf   = _StatCard("WAF DROP", str(self._waf_drop),
                                     "● AKTIF", RED2,
                                     f"TERAKHIR DIPERBARUI: {datetime.now().strftime('%H:%M:%S')}")

        for card in [self._stat_req, self._stat_sus, self._stat_anom,
                     self._stat_block, self._stat_waf]:
            lay.addWidget(card, 1)

        root.addWidget(row)

    # ── Filter row ────────────────────────────────────────────────────────────
    def _build_filter_row(self, root):
        row = QFrame()
        row.setStyleSheet(f"background:{BG}; border:none;")
        lay = QHBoxLayout(row)
        lay.setContentsMargins(16, 0, 16, 10)
        lay.setSpacing(8)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Cari IP, path, user-agent…")
        self._search.setStyleSheet(f"""
            QLineEdit {{
                background: {BG2}; border: 1px solid {BORDER};
                border-radius: 2px; color: {TXT};
                font-family: JetBrains Mono, Consolas; font-size: 11px;
                padding: 5px 10px;
            }}
            QLineEdit:focus {{ border-color: {LIME}; }}
        """)
        self._search.textChanged.connect(self._apply_filter)
        lay.addWidget(self._search, 2)

        def _combo(placeholder: str, items: list) -> QComboBox:
            cb = QComboBox()
            cb.addItems(items)
            cb.setStyleSheet(f"""
                QComboBox {{
                    background: {BG2}; border: 1px solid {BORDER};
                    border-radius: 2px; color: {TXT};
                    font-family: JetBrains Mono, Consolas; font-size: 10px;
                    padding: 5px 8px;
                }}
                QComboBox::drop-down {{ border: none; width: 20px; }}
                QComboBox QAbstractItemView {{
                    background: {SURF2}; border: 1px solid {BORDER};
                    color: {TXT}; selection-background-color: {SURF3};
                }}
            """)
            return cb

        self._sev_combo = _combo("Tingkat Keparahan", [
            "Semua (Normal + Anomali)", "Normal (2xx)", "Anomali", "Kritis",
        ])
        lay.addWidget(self._sev_combo)

        self._type_combo = _combo("Jenis Deteksi", [
            "Log Poisoning & Cache Smuggling", "SQL Injection", "LFI / Path Traversal",
            "XSS Payload", "Semua Jenis",
        ])
        lay.addWidget(self._type_combo)

        # Time filter buttons
        for label in ["15s", "1j", "24j"]:
            btn = _outline_btn(label)
            if label == "1j":
                btn.setStyleSheet(btn.styleSheet().replace(
                    f"border: 1px solid {BORDER}", f"border: 1px solid {LIME}"
                ).replace(f"color: {MUTED}", f"color: {LIME}"))
            lay.addWidget(btn)

        export_btn = _outline_btn("▼  Ekspor Log", LIME)
        export_btn.clicked.connect(self._export_csv)
        lay.addWidget(export_btn)
        root.addWidget(row)

    # ── Main workspace ────────────────────────────────────────────────────────
    def _build_workspace(self, root):
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background: transparent; width: 10px; }")
        splitter.setChildrenCollapsible(False)

        left  = self._build_left_panel()
        right = self._build_right_panel()
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([600, 400])

        wrapper = QWidget()
        wrapper.setStyleSheet(f"background:{BG};")
        wl = QHBoxLayout(wrapper)
        wl.setContentsMargins(16, 0, 16, 16)
        wl.addWidget(splitter)
        root.addWidget(wrapper, 1)

    # ── Left panel ────────────────────────────────────────────────────────────
    def _build_left_panel(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 8, 0)
        lay.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        hdr.addWidget(_label("Aliran Log Server Real-Time", TXT, 12, True))
        hdr.addStretch()
        buf_lbl = _label(f"Buffer: {self._max_rows} baris · Auto-scroll: ON", MUTED2, 9, False, True)
        self._buf_lbl = buf_lbl
        hdr.addWidget(buf_lbl)
        self._autoscroll_btn = _outline_btn("AUTO-SCROLL", LIME)
        self._autoscroll_btn.setCheckable(True)
        self._autoscroll_btn.setChecked(True)
        hdr.addWidget(self._autoscroll_btn)
        lay.addLayout(hdr)

        # Table
        self._table = QTableWidget(0, 6)
        self._table.setHorizontalHeaderLabels(["WAKTU", "IP KLIEN", "METHOD", "PATH", "HEADER/UA", "STATUS"])
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self._table.setColumnWidth(0, 90)
        self._table.setColumnWidth(1, 110)
        self._table.setColumnWidth(2, 55)
        self._table.setColumnWidth(5, 60)
        self._table.verticalHeader().setVisible(False)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(False)
        self._table.setStyleSheet(f"""
            QTableWidget {{
                background: {BG2};
                border: 1px solid {BORDER};
                border-radius: 2px;
                color: {TXT};
                font-family: JetBrains Mono, Consolas;
                font-size: 10px;
                gridline-color: {BORDER};
            }}
            QTableWidget::item {{ padding: 3px 6px; border: none; }}
            QTableWidget::item:selected {{ background: {SURF3}; }}
            QHeaderView::section {{
                background: {SURF2};
                color: {MUTED2};
                font-size: 9px;
                font-weight: bold;
                font-family: JetBrains Mono, Consolas;
                border: none;
                border-bottom: 1px solid {BORDER};
                padding: 5px 6px;
            }}
            QScrollBar:vertical {{ width: 0px; }}
            QScrollBar:horizontal {{ height: 0px; }}
        """)
        self._table.cellClicked.connect(self._on_row_click)
        lay.addWidget(self._table, 1)

        # Raw log display
        self._raw_lbl = _label("", LIME, 9, False, True)
        self._raw_lbl.setWordWrap(True)
        self._raw_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._raw_lbl.setStyleSheet(
            f"color:{LIME}; font-size:9px; font-family:JetBrains Mono,Consolas;"
            f" background:{BG2}; border:1px solid {BORDER}; border-radius:2px;"
            " padding:6px; margin-top:4px;"
        )
        lay.addWidget(self._raw_lbl)

        # Alert cards
        anom_card = QFrame()
        anom_card.setStyleSheet(f"""
            QFrame {{
                background: {SURF1};
                border: 1px solid {ORANGE};
                border-radius: 2px;
            }}
        """)
        al = QVBoxLayout(anom_card)
        al.setContentsMargins(12, 10, 12, 10)
        al.setSpacing(4)
        al.addWidget(_label("🔸  DIAGNOSA ANOMALI PAYLOAD", ORANGE, 10, True))
        al.addWidget(_label(
            "Cache poisoning via X-Forwarded-Host terdeteksi pada endpoint /api/v2/data. "
            "Response dikembalikan dari cache yang telah tercemar (X-Cache: HIT). "
            "Payload log poisoning ditemukan di field User-Agent.",
            MUTED, 9
        ))
        lay.addWidget(anom_card)

        def_card = QFrame()
        def_card.setStyleSheet(f"""
            QFrame {{
                background: {SURF1};
                border: 1px solid {LIME};
                border-radius: 2px;
            }}
        """)
        dl = QVBoxLayout(def_card)
        dl.setContentsMargins(12, 10, 12, 10)
        dl.setSpacing(4)
        dl.addWidget(_label("✅  TINDAKAN DEFENSIF OTOMATIS", LIME, 10, True))
        dl.addWidget(_label(
            "WAF rule #2041 aktif: DROP semua request dengan X-Forwarded-Host tidak terotorisasi. "
            "19 IP dikarantina selama 3600 detik. ModSecurity audit log diperbarui.",
            MUTED, 9
        ))
        lay.addWidget(def_card)
        return w

    # ── Right panel ───────────────────────────────────────────────────────────
    def _build_right_panel(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:vertical { width: 0px; }
            QScrollBar:horizontal { height: 0px; }
        """)
        w = QWidget()
        w.setStyleSheet(f"background:{BG};")
        scroll.setWidget(w)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 0, 0, 0)
        lay.setSpacing(14)

        # Chart card
        chart_card = _card()
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(8)
        cl.addWidget(_label("Frekuensi Upaya Poisoning", TXT2, 11, True))
        cl.addWidget(_label("Periode: 60 detik terakhir · Interval: 2s", MUTED2, 9, False, True))
        self._chart = _ChartWidget(60)
        cl.addWidget(self._chart)
        lay.addWidget(chart_card)

        # Alerts card
        alert_card = _card()
        al_lay = QVBoxLayout(alert_card)
        al_lay.setContentsMargins(14, 12, 14, 12)
        al_lay.setSpacing(8)

        al_hdr = QHBoxLayout()
        al_hdr.addWidget(_label("⚠  Peringatan Aktif", YELLOW, 11, True))
        al_hdr.addStretch()
        al_hdr.addWidget(_label("5 TIDAK TERSELESAIKAN", RED2, 9, True, True))
        al_lay.addLayout(al_hdr)

        alerts_data = [
            ("KRITIS", "Cache Poisoning via X-Forwarded-Host", "2m lalu",
             "185.220.101.47", "Lihat Detail & Blokir CIDR"),
            ("KRITIS", "LFI: /etc/passwd via path traversal", "5m lalu",
             "194.165.16.11",  "Lihat Detail & Blokir CIDR"),
            ("SEDANG", "SQL Injection di ?id= parameter", "9m lalu",
             "45.33.32.156",   "Lihat Detail & Purge Cache"),
            ("SEDANG", "Log Poisoning via User-Agent", "14m lalu",
             "77.88.5.242",    "Lihat Detail & Purge Cache"),
            ("INFO",   "Port Scan terdeteksi dari /24 subnet", "21m lalu",
             "1.2.3.0/24",     "Lihat Detail & Blokir CIDR"),
        ]
        self._alert_items = []
        for level, title, ago, ip, action in alerts_data:
            item = _AlertItem(level, title, ago, ip, action)
            item.block_clicked.connect(self._block_ip)
            al_lay.addWidget(item)
            self._alert_items.append(item)

        link = QPushButton("Buka Semua Elemen Peringatan (24 Jam)")
        link.setStyleSheet(f"""
            QPushButton {{
                background: transparent; border: none;
                color: {LIME}; font-size: 9px;
                font-family: JetBrains Mono, Consolas;
                text-decoration: underline;
                text-align: left;
            }}
        """)
        al_lay.addWidget(link)
        lay.addWidget(alert_card)

        lay.addStretch()
        return scroll

    # ─────────────────────────────────────────────────────────────────────────
    # Simulation
    # ─────────────────────────────────────────────────────────────────────────
    def _add_log_row(self):
        if not self._is_live:
            return
        entry = _gen_log()
        self._log_rows.append(entry)
        # Limit _log_rows list to prevent memory bloat
        if len(self._log_rows) > self._max_log_rows:
            self._log_rows = self._log_rows[-self._max_log_rows:]

        # Update counters
        self._total_req += random.randint(80, 200)
        if entry["attack"]:
            self._suspicious += 1
            if random.random() < 0.3:
                self._anomali += 1
            if random.random() < 0.2:
                self._waf_drop += 1

        row_i = self._table.rowCount()
        # Trim if needed
        if row_i >= self._max_log_rows:
            self._table.removeRow(0)
            row_i = self._table.rowCount()

        self._table.insertRow(row_i)
        self._table.setRowHeight(row_i, 22)

        cells = [
            entry["time"], entry["ip"], entry["method"],
            entry["path"], entry["ua"], entry["status"],
        ]
        for col, val in enumerate(cells):
            item = QTableWidgetItem(val)
            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)

            # Row coloring
            if entry["attack"]:
                item.setBackground(QColor(ORANGE + "33"))
                item.setForeground(QColor(ORANGE))
            else:
                status = int(entry["status"])
                if status >= 500:
                    item.setForeground(QColor(RED2))
                elif status >= 400:
                    item.setForeground(QColor(YELLOW))
                else:
                    item.setForeground(QColor(MUTED))

            self._table.setItem(row_i, col, item)

        # Attack type badge in STATUS column
        if entry["attack"]:
            atk_item = QTableWidgetItem(f"⚠ {entry['atk_type']}")
            atk_item.setForeground(QColor(ORANGE))
            atk_item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
            self._table.setItem(row_i, 5, atk_item)

        if self._autoscroll_btn.isChecked():
            self._table.scrollToBottom()

        self._apply_filter()

    def _update_chart(self):
        # Count attacks in recent log
        recent = self._log_rows[-10:] if len(self._log_rows) >= 10 else self._log_rows
        freq = sum(1 for e in recent if e["attack"]) * random.uniform(0.8, 1.4)
        self._chart.push(freq)

    def _update_stats_counters(self):
        self._req_rate = random.randint(100, 220)
        self._stat_req.set_value(f"{self._total_req:,}")
        self._stat_sus.set_value(str(self._suspicious))
        self._stat_anom.set_value(str(self._anomali))

    def _toggle_pause(self):
        self._is_live = not self._pause_btn.isChecked()
        if self._is_live:
            # First time start OR resume
            self._is_monitoring = True
            self._log_timer.start(500)
            self._chart_timer.start(2000)
            self._blink_timer.start(3000)
            self._pause_btn.setText("⏸  JEDA PEMANTAUAN")
            self._live_lbl.setText("● LIVE STREAMING")
            self._live_lbl.setStyleSheet(
                f"color:{RED2}; font-size:9px; font-weight:bold;"
                " font-family:JetBrains Mono,Consolas; background:transparent; border:none;")
        else:
            self._log_timer.stop()
            self._chart_timer.stop()
            self._blink_timer.stop()
            self._pause_btn.setText("▶  LANJUTKAN PEMANTAUAN")
            self._live_lbl.setText("⏸ DIJEDA")
            self._live_lbl.setStyleSheet(
                f"color:{YELLOW}; font-size:9px; font-weight:bold;"
                " font-family:JetBrains Mono,Consolas; background:transparent; border:none;")

    def _apply_filter(self):
        query = self._search.text().lower()
        for row in range(self._table.rowCount()):
            visible = True
            if query:
                match = False
                for col in range(self._table.columnCount()):
                    item = self._table.item(row, col)
                    if item and query in item.text().lower():
                        match = True
                        break
                visible = match
            self._table.setRowHidden(row, not visible)

    def _on_row_click(self, row: int, col: int):
        if row < len(self._log_rows):
            e = self._log_rows[row]
            raw = (
                f'{e["ip"]} - - [{e["time"]}] '
                f'"{e["method"]} {e["path"]} HTTP/1.1" '
                f'{e["status"]} 1024 "-" "{e["ua"]}"'
            )
            self._raw_lbl.setText(raw)

    def _block_ip(self, ip: str):
        self._blocked_ips.add(ip)
        self._blocked += 1
        self._stat_block.set_value(f"{self._blocked} IP")
        # Highlight rows with this IP
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 1)
            if item and item.text() == ip:
                for col in range(self._table.columnCount()):
                    ci = self._table.item(row, col)
                    if ci:
                        ci.setBackground(QColor(RED + "55"))

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Ekspor Log", "apache_log_export.csv", "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["WAKTU", "IP KLIEN", "METHOD", "PATH", "USER-AGENT", "STATUS", "ATTACK", "TYPE"])
                for e in self._log_rows:
                    writer.writerow([
                        e["time"], e["ip"], e["method"], e["path"],
                        e["ua"], e["status"], e["attack"], e["atk_type"]
                    ])
            QMessageBox.information(self, "Ekspor Berhasil", f"Log berhasil diekspor ke:\n{path}")
        except Exception as ex:
            QMessageBox.critical(self, "Ekspor Gagal", str(ex))
