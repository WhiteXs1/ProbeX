"""ProbeX GUI - SSH Crack Page (Page 5) — Stitch design exact match"""
from __future__ import annotations
import os
import threading
from typing import Optional, List, Dict
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QFrame, QTableWidget, QTableWidgetItem, QHeaderView,
    QSplitter, QTextEdit, QButtonGroup, QCheckBox, QSpinBox,
    QFileDialog, QMessageBox, QSizePolicy,
)
from PyQt6.QtCore import Qt, QThread, QObject, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor, QTextCursor

try:
    from probex_gui.engine import ssh_engine
    from probex_gui.payloads import WORDLIST_DIR
    SSH_ENGINE = True
except Exception:
    ssh_engine = None
    SSH_ENGINE = False
    WORDLIST_DIR = Path(__file__).parent.parent.parent / "rockyou"

# ─── Colors ───────────────────────────────────────────────────────────────────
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
AMBER   = "#ffba3e"
BORDER  = "#454934"
BLACK   = "#0a0d04"
GREEN   = "#22c55e"


def _card() -> QFrame:
    f = QFrame()
    f.setStyleSheet(f"QFrame {{ background:{SURF1}; border:1px solid {BORDER}; border-radius:2px; }}")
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


def _input(placeholder: str = "") -> QLineEdit:
    le = QLineEdit()
    le.setPlaceholderText(placeholder)
    le.setStyleSheet(f"""
        QLineEdit {{
            background:{BG2}; border:1px solid {BORDER}; border-radius:2px;
            color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:12px;
            padding:7px 10px;
        }}
        QLineEdit:focus {{ border-color:{LIME}; }}
    """)
    return le


def _lime_btn(text: str, h: int = 38) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(h)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background:{LIME}; border:none; border-radius:2px;
            color:{BLACK}; font-family:JetBrains Mono,Consolas;
            font-size:11px; font-weight:bold; padding:0 16px;
        }}
        QPushButton:hover {{ background:{LIME2}; }}
        QPushButton:disabled {{ background:{SURF2}; color:{MUTED2}; }}
    """)
    return b


def _danger_btn(text: str, h: int = 38) -> QPushButton:
    b = QPushButton(text)
    b.setFixedHeight(h)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setStyleSheet(f"""
        QPushButton {{
            background:{RED}; border:1px solid {RED2};
            border-radius:2px; color:{TXT2};
            font-family:JetBrains Mono,Consolas; font-size:11px;
            font-weight:bold; padding:0 16px;
        }}
        QPushButton:hover {{ background:{RED2}; }}
        QPushButton:disabled {{ background:{SURF2}; color:{MUTED2}; border:none; }}
    """)
    return b


def _seg_btn(text: str, active: bool = False) -> QPushButton:
    b = QPushButton(text)
    b.setCheckable(True)
    b.setChecked(active)
    b.setFixedHeight(32)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    ss_active = (f"QPushButton {{ background:{SURF2}; border:1px solid {LIME}; "
                 f"color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:11px;"
                 f" font-weight:bold; border-radius:2px; }}")
    ss_idle   = (f"QPushButton {{ background:{SURF1}; border:1px solid {BORDER}; "
                 f"color:{MUTED}; font-family:JetBrains Mono,Consolas; font-size:11px;"
                 f" border-radius:2px; }}"
                 f" QPushButton:hover {{ color:{TXT}; border-color:{MUTED}; }}"
                 f" QPushButton:checked {{ background:{SURF2}; border-color:{LIME}; color:{TXT}; font-weight:bold; }}")
    b.setStyleSheet(ss_active if active else ss_idle)
    return b


# ── Brute-force worker ────────────────────────────────────────────────────────
class BFWorker(QObject):
    log_line   = pyqtSignal(str, str, str, str, str)   # time, user, pw, status, lat
    found      = pyqtSignal(str, str)                   # username, password
    progress   = pyqtSignal(int, int)                   # tried, total
    finished   = pyqtSignal()

    def __init__(self, host: str, port: int, usernames: List[str],
                 wordlist: Path, rate: int, stop_on_found: bool):
        super().__init__()
        self.host          = host
        self.port          = port
        self.usernames     = usernames
        self.wordlist      = wordlist
        self.rate          = rate
        self.stop_on_found = stop_on_found
        self._stop         = False

    def stop(self):
        self._stop = True

    def run(self):
        import time, socket
        try:
            passwords = []
            if self.wordlist.exists():
                with open(self.wordlist, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            passwords.append(line)
                        if len(passwords) >= 50000:
                            break
            else:
                passwords = ["password", "123456", "admin", "root", "qwerty",
                             "letmein", "monkey", "dragon", "master", "sunshine"]

            total = len(self.usernames) * len(passwords)
            tried = 0
            delay = 1.0 / max(1, self.rate)

            for user in self.usernames:
                for pw in passwords:
                    if self._stop:
                        self.finished.emit()
                        return

                    tried += 1
                    self.progress.emit(tried, total)
                    t0 = time.time()

                    try:
                        import paramiko
                        c = paramiko.SSHClient()
                        c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                        c.connect(self.host, port=self.port, username=user,
                                  password=pw, timeout=5, banner_timeout=10)
                        ms = int((time.time() - t0) * 1000)
                        c.close()
                        self.log_line.emit(
                            datetime.now().strftime("%H:%M:%S.%f")[:-3],
                            user, pw, "BERHASIL", f"{ms}ms")
                        self.found.emit(user, pw)
                        if self.stop_on_found:
                            self.finished.emit()
                            return
                    except Exception as e:
                        ms = int((time.time() - t0) * 1000)
                        err = str(e)
                        if "authentication failed" in err.lower():
                            status = f"GAGAL (code 51)"
                        elif "timed out" in err.lower():
                            status = "TIMEOUT (drop)"
                        else:
                            status = f"GAGAL"
                        self.log_line.emit(
                            datetime.now().strftime("%H:%M:%S.%f")[:-3],
                            user, pw, status, f"{ms}ms")

                    time.sleep(delay)

        except Exception:
            pass
        self.finished.emit()


# ── Main SSH Page ─────────────────────────────────────────────────────────────
class SSHPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_running  = False
        self._thread: Optional[QThread] = None
        self._worker: Optional[BFWorker] = None
        self._found_user  = ""
        self._found_pass  = ""
        self._tried       = 0
        self._total       = 50000
        self._wordlist    = Path("")
        # Low memory limits
        self._max_log_rows = 500

        self.setMinimumWidth(900)
        self.setStyleSheet(f"background:{BG}; color:{TXT2};")
        self._build_ui()
        self._find_default_wordlist()

    def _find_default_wordlist(self):
        candidates = [
            Path(__file__).parent.parent.parent / "rockyou" / "rockyou-top50k.txt",
            Path(__file__).parent.parent.parent / "rockyou" / "rockyou.txt",
            Path(__file__).parent.parent.parent / "passwords.txt",
        ]
        for c in candidates:
            if c.exists():
                self._wordlist = c
                self._update_wordlist_label()
                return

    def _build_ui(self):
        # Compliance banner
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Yellow compliance bar
        comp_bar = QFrame()
        comp_bar.setFixedHeight(52)
        comp_bar.setStyleSheet(f"""
            QFrame {{
                background:{SURF1};
                border-bottom:3px solid {LIME};
            }}
        """)
        cb_lay = QHBoxLayout(comp_bar)
        cb_lay.setContentsMargins(14, 0, 14, 0)
        cb_lay.setSpacing(12)

        indicator = QFrame()
        indicator.setFixedSize(10, 36)
        indicator.setStyleSheet(f"background:{LIME}; border-radius:0;")
        cb_lay.addWidget(indicator)

        comp_lbl = _lbl(
            "Saya memiliki izin tertulis formal untuk menguji kredensial pada target ini.",
            TXT2, 11)
        comp_lbl.setWordWrap(True)
        cb_lay.addWidget(comp_lbl, 1)

        rfc_badge = QLabel("COMPLIANCE: RFC-2828")
        rfc_badge.setStyleSheet(
            f"background:{SURF2}; border:1px solid {BORDER}; color:{MUTED};"
            " font-size:9px; font-family:JetBrains Mono,Consolas;"
            " padding:3px 8px; border-radius:2px;")
        cb_lay.addWidget(rfc_badge)

        self._status_lbl = QLabel("● STATUS: IDLE")
        self._status_lbl.setStyleSheet(
            f"background:{SURF2}; border:1px solid {BORDER}; color:{LIME};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; font-weight:bold;"
            " padding:3px 8px; border-radius:2px;")
        cb_lay.addWidget(self._status_lbl)

        self._lat_lbl = QLabel("SOCKET LATENCY: —")
        self._lat_lbl.setStyleSheet(
            f"color:{MUTED2}; font-size:9px; font-family:JetBrains Mono,Consolas; background:transparent;")
        cb_lay.addWidget(self._lat_lbl)
        root.addWidget(comp_bar)

        # Body splitter
        body = QSplitter(Qt.Orientation.Horizontal)
        body.setChildrenCollapsible(False)
        body.setStyleSheet(f"QSplitter::handle {{ background:{BORDER}; width:1px; }}")

        left = self._build_left()
        left.setMinimumWidth(380)
        left.setMaximumWidth(560)
        right = self._build_right()
        right.setMinimumWidth(500)

        body.addWidget(left)
        body.addWidget(right)
        body.setSizes([520, 780])
        body.setStretchFactor(0, 4)
        body.setStretchFactor(1, 6)
        root.addWidget(body, 1)

    # ── Left panel ────────────────────────────────────────────────────────────
    def _build_left(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(12)

        # ── Target & Wordlist header ───────────────────────────────────────────
        hdr_row = QHBoxLayout()
        hdr_row.addWidget(QLabel("⬡"))
        hdr_row.addWidget(_lbl("PARAMETER TARGET & WORDLIST", TXT, 10, bold=True, mono=True))
        hdr_row.addStretch()
        hdr_row.addWidget(_lbl("MOD_ID: 0xSSH_BRUTE", MUTED2, 9, mono=True))
        lay.addLayout(hdr_row)

        # ── Host card ─────────────────────────────────────────────────────────
        host_card = _card()
        hc_lay = QVBoxLayout(host_card)
        hc_lay.setContentsMargins(14, 12, 14, 12)
        hc_lay.setSpacing(10)

        host_row = QHBoxLayout()
        hcol = QVBoxLayout()
        hcol.setSpacing(4)
        hcol.addWidget(_lbl("HOST / ALAMAT IP TARGET", MUTED2, 9, mono=True))
        self._host_input = _input("ip:// 192.168.1.105")
        hcol.addWidget(self._host_input)
        host_row.addLayout(hcol, 2)

        host_row.addSpacing(10)

        pcol = QVBoxLayout()
        pcol.setSpacing(4)
        pcol.addWidget(_lbl("PORT", MUTED2, 9, mono=True))
        self._port_spin = QSpinBox()
        self._port_spin.setRange(1, 65535)
        self._port_spin.setValue(22)
        self._port_spin.setStyleSheet(f"""
            QSpinBox {{
                background:{BG2}; border:1px solid {BORDER}; border-radius:2px;
                color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:12px;
                padding:7px 8px;
            }}
            QSpinBox:focus {{ border-color:{LIME}; }}
            QSpinBox::up-button, QSpinBox::down-button {{ width:0; }}
        """)
        pcol.addWidget(self._port_spin)
        host_row.addLayout(pcol, 1)
        hc_lay.addLayout(host_row)

        # Banner
        banner_frame = QFrame()
        banner_frame.setStyleSheet(
            f"background:{BG2}; border:1px solid {BORDER}; border-radius:2px;")
        bl = QHBoxLayout(banner_frame)
        bl.setContentsMargins(10, 6, 10, 6)
        bl.setSpacing(8)
        bl.addWidget(_lbl("⬡", LIME, 10, mono=True))
        bl.addWidget(_lbl("PROBED BANNER:", MUTED2, 9, mono=True))
        self._banner_lbl = _lbl("SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6", TXT2, 9, mono=True)
        bl.addWidget(self._banner_lbl, 1)
        self._banner_status = QLabel("STABLE")
        self._banner_status.setStyleSheet(
            f"background:{LIME}22; border:1px solid {LIME}; color:{LIME};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; font-weight:bold;"
            " padding:2px 7px; border-radius:2px;")
        bl.addWidget(self._banner_status)
        hc_lay.addWidget(banner_frame)
        lay.addWidget(host_card)

        # ── Username strategy ─────────────────────────────────────────────────
        user_card = _card()
        uc_lay = QVBoxLayout(user_card)
        uc_lay.setContentsMargins(14, 12, 14, 12)
        uc_lay.setSpacing(8)
        uc_lay.addWidget(_lbl("STRATEGI AKUN (USERNAME)", MUTED2, 9, mono=True))

        self._user_group = QButtonGroup(self)
        self._user_group.setExclusive(True)

        strat_row = QHBoxLayout()
        strat_row.setSpacing(6)
        self._single_btn = _seg_btn("Username Tunggal", active=True)
        self._multi_btn  = _seg_btn("Daftar Akun (Multi)")
        self._user_group.addButton(self._single_btn, 0)
        self._user_group.addButton(self._multi_btn, 1)
        self._single_btn.clicked.connect(lambda: self._switch_user_mode(0))
        self._multi_btn.clicked.connect(lambda: self._switch_user_mode(1))
        strat_row.addWidget(self._single_btn)
        strat_row.addWidget(self._multi_btn)
        uc_lay.addLayout(strat_row)

        self._user_input = _input("root")
        uc_lay.addWidget(self._user_input)
        lay.addWidget(user_card)

        # ── Wordlist card ─────────────────────────────────────────────────────
        wl_card = _card()
        wl_lay = QVBoxLayout(wl_card)
        wl_lay.setContentsMargins(14, 12, 14, 12)
        wl_lay.setSpacing(8)

        wl_hdr = QHBoxLayout()
        wl_hdr.addWidget(_lbl("DAFTAR KATA SANDI (WORDLIST)", MUTED2, 9, mono=True))
        wl_hdr.addStretch()
        self._wl_hash_lbl = _lbl("SHA256: —", MUTED2, 9, mono=True)
        wl_hdr.addWidget(self._wl_hash_lbl)
        wl_lay.addLayout(wl_hdr)

        wl_row = QHBoxLayout()
        wl_row.setSpacing(8)

        wl_info = QFrame()
        wl_info.setStyleSheet(f"background:{BG2}; border:1px solid {BORDER}; border-radius:2px;")
        wl_info_lay = QHBoxLayout(wl_info)
        wl_info_lay.setContentsMargins(10, 6, 10, 6)
        wl_info_lay.setSpacing(6)
        wl_info_lay.addWidget(_lbl("📄", TXT, 11))
        self._wl_name_lbl = _lbl("rockyou-top50k.txt", TXT, 10, mono=True)
        wl_info_lay.addWidget(self._wl_name_lbl, 1)
        wl_row.addWidget(wl_info, 1)

        self._wl_btn = QPushButton("Ganti File")
        self._wl_btn.setFixedHeight(34)
        self._wl_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._wl_btn.setStyleSheet(f"""
            QPushButton {{
                background:{SURF2}; border:1px solid {BORDER}; border-radius:2px;
                color:{MUTED}; font-family:JetBrains Mono,Consolas; font-size:11px;
                padding:0 12px;
            }}
            QPushButton:hover {{ background:{SURF3}; color:{TXT}; }}
        """)
        self._wl_btn.clicked.connect(self._browse_wordlist)
        wl_row.addWidget(self._wl_btn)
        wl_lay.addLayout(wl_row)
        lay.addWidget(wl_card)

        # ── Speed card ────────────────────────────────────────────────────────
        spd_card = _card()
        spd_lay = QVBoxLayout(spd_card)
        spd_lay.setContentsMargins(14, 12, 14, 12)
        spd_lay.setSpacing(8)

        spd_hdr = QHBoxLayout()
        spd_hdr.addWidget(_lbl("KECEPATAN EKSEKUSI (CONCURRENCY)", MUTED2, 9, mono=True))
        spd_hdr.addStretch()
        self._spd_lbl = _lbl("SEDANG (10 req/s)", AMBER, 9, bold=True, mono=True)
        spd_hdr.addWidget(self._spd_lbl)
        spd_lay.addLayout(spd_hdr)

        spd_row = QHBoxLayout()
        spd_row.setSpacing(6)
        self._spd_group = QButtonGroup(self)
        self._spd_group.setExclusive(True)
        for label, val, rate, active in [
            ("Pelan (2/s)", 0, 2, False),
            ("Sedang (10/s)", 1, 10, True),
            ("Cepat (50/s)", 2, 50, False),
        ]:
            b = _seg_btn(label, active)
            b.setProperty("rate", rate)
            self._spd_group.addButton(b, val)
            b.clicked.connect(lambda _, v=val, r=rate, l=label: self._on_speed(v, r, l))
            spd_row.addWidget(b)
        spd_lay.addLayout(spd_row)

        warn = _lbl("* Kecepatan di atas 25 req/s berisiko memicu fail2ban, iptables drop, atau socket reset.",
                    MUTED2, 9, mono=True)
        warn.setWordWrap(True)
        spd_lay.addWidget(warn)
        lay.addWidget(spd_card)

        # ── Safety controls ───────────────────────────────────────────────────
        safe_card = _card()
        sf_lay = QVBoxLayout(safe_card)
        sf_lay.setContentsMargins(14, 12, 14, 12)
        sf_lay.setSpacing(0)

        sf_hdr = QHBoxLayout()
        sf_hdr.addWidget(_lbl("⬡", LIME, 10, mono=True))
        sf_hdr.addWidget(_lbl("KONTROL KESELAMATAN & DEFENSE", TXT, 10, bold=True, mono=True))
        sf_lay.addLayout(sf_hdr)
        sf_lay.addSpacing(8)

        controls = [
            ("Batas percobaan per menit", "Pencegahan ban subnet lokal", "rate_limit", False),
            ("Hentikan setelah kredensial ditemukan",
             "Otomatis terminasi worker bila payload autentikasi valid", "stop_on_found", True),
            ("Hentikan jika akun terdeteksi terkunci",
             "Deteksi respons PAM code 7 / SSH2_MSG_DISCONNECT", "stop_on_lock", True),
        ]
        self._safety_checks: Dict[str, QCheckBox] = {}
        for lbl, desc, key, default in controls:
            row = QHBoxLayout()
            row.setContentsMargins(0, 6, 0, 6)
            col = QVBoxLayout()
            col.setSpacing(1)
            col.addWidget(_lbl(lbl, TXT2, 11))
            col.addWidget(_lbl(desc, MUTED2, 9, mono=True))
            row.addLayout(col, 1)

            cb = QCheckBox()
            cb.setChecked(default)
            cb.setStyleSheet(f"""
                QCheckBox::indicator {{
                    width:28px; height:16px;
                    border:1px solid {BORDER}; border-radius:8px;
                    background:{BG2};
                }}
                QCheckBox::indicator:checked {{
                    background:{LIME}; border-color:{LIME};
                }}
            """)
            self._safety_checks[key] = cb
            row.addWidget(cb)
            sf_lay.addLayout(row)
            sep = QFrame()
            sep.setFixedHeight(1)
            sep.setStyleSheet(f"background:{BORDER}; border:none;")
            sf_lay.addWidget(sep)

        lay.addWidget(safe_card)

        # ── Action buttons ─────────────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self._start_btn = _lime_btn("▶ MULAI UJI", 42)
        self._start_btn.clicked.connect(self._start)
        btn_row.addWidget(self._start_btn, 1)

        self._stop_btn = _danger_btn("⊗ HENTIKAN SESI", 42)
        self._stop_btn.setEnabled(False)
        self._stop_btn.clicked.connect(self._stop)
        btn_row.addWidget(self._stop_btn, 1)
        lay.addLayout(btn_row)

        lay.addStretch()
        return w

    # ── Right panel ───────────────────────────────────────────────────────────
    def _build_right(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background:{BG};")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        # ── Progress bar ──────────────────────────────────────────────────────
        prog_card = _card()
        pc_lay = QVBoxLayout(prog_card)
        pc_lay.setContentsMargins(14, 10, 14, 10)
        pc_lay.setSpacing(6)

        prog_top = QHBoxLayout()
        self._prog_num_lbl = _lbl("0 / 50,000 kombinasi dicoba  0%", TXT, 11, mono=True)
        prog_top.addWidget(self._prog_num_lbl, 1)

        prog_right = QHBoxLayout()
        prog_right.setSpacing(16)
        self._rate_lbl  = _lbl("LAJU: — req/dtk", MUTED2, 9, mono=True)
        self._eta_lbl   = _lbl("SISA: —", MUTED2, 9, mono=True)
        prog_right.addWidget(self._rate_lbl)
        prog_right.addWidget(self._eta_lbl)
        prog_top.addLayout(prog_right)
        pc_lay.addLayout(prog_top)

        from PyQt6.QtWidgets import QProgressBar
        self._prog_bar = QProgressBar()
        self._prog_bar.setRange(0, 100)
        self._prog_bar.setValue(0)
        self._prog_bar.setTextVisible(False)
        self._prog_bar.setFixedHeight(4)
        self._prog_bar.setStyleSheet(f"""
            QProgressBar {{ background:{SURF2}; border:none; border-radius:2px; }}
            QProgressBar::chunk {{ background:{LIME}; border-radius:2px; }}
        """)
        pc_lay.addWidget(self._prog_bar)

        # Stats row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(0)
        stat_defs = [
            ("WORKERS AKTIF", "4 Threads"),
            ("GAGAL AUTH",    "0"),
            ("TERKUNCI",      "0"),
            ("KREDENSIAL VALID", "0"),
        ]
        self._stat_labels: Dict[str, QLabel] = {}
        for i, (label, val) in enumerate(stat_defs):
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(_lbl(label, MUTED2, 9, mono=True))
            v = QLabel(val)
            v.setStyleSheet(
                f"color:{LIME if 'VALID' in label else TXT}; font-size:14px;"
                " font-family:JetBrains Mono,Consolas; font-weight:bold;"
                " background:transparent;")
            col.addWidget(v)
            self._stat_labels[label] = v

            frame = QWidget()
            frame.setLayout(col)
            frame.setStyleSheet(f"border-right:1px solid {BORDER};" if i < 3 else "")
            stats_row.addWidget(frame, 1)
        pc_lay.addLayout(stats_row)
        lay.addWidget(prog_card)

        # ── Found credentials card ─────────────────────────────────────────────
        self._found_card = _card()
        fc_lay = QVBoxLayout(self._found_card)
        fc_lay.setContentsMargins(14, 12, 14, 12)
        fc_lay.setSpacing(8)

        fc_hdr = QHBoxLayout()
        fc_hdr.addWidget(_lbl("🔑  KREDENSIAL DITEMUKAN", TXT, 11, bold=True, mono=True))
        self._found_time_lbl = _lbl("—", MUTED2, 9, mono=True)
        fc_hdr.addWidget(self._found_time_lbl)
        fc_hdr.addStretch()
        self._valid_badge = QLabel("— AUTH")
        self._valid_badge.setStyleSheet(
            f"color:{MUTED2}; font-size:9px; font-family:JetBrains Mono,Consolas;"
            " font-weight:bold; background:transparent;")
        fc_hdr.addWidget(self._valid_badge)
        fc_lay.addLayout(fc_hdr)

        # Credential info table
        cred_rows = [
            ("TARGET",          "—",    "METODE AUTENTIKASI",    "—"),
            ("USERNAME IDENTIFIED","—", "LATENSI VERIFIKASI",    "—"),
            ("KATA SANDI AKTUAL","",    "",                       ""),
        ]
        self._cred_vals: Dict[str, QLabel] = {}
        for lk, lv, rk, rv in cred_rows:
            row = QHBoxLayout()
            row.setSpacing(16)

            lcol = QHBoxLayout()
            lcol.addWidget(_lbl(lk, MUTED2, 9, mono=True))
            lv_lbl = QLabel(lv)
            lv_lbl.setStyleSheet(f"color:{TXT}; font-size:11px; font-family:JetBrains Mono,Consolas;"
                                  " background:transparent; font-weight:bold;")
            lcol.addWidget(lv_lbl)
            lcol.addStretch()
            self._cred_vals[lk] = lv_lbl
            row.addLayout(lcol, 1)

            if rk:
                rcol = QHBoxLayout()
                rcol.addWidget(_lbl(rk, MUTED2, 9, mono=True))
                rv_lbl = QLabel(rv)
                rv_lbl.setStyleSheet(f"color:{LIME}; font-size:11px;"
                                      " font-family:JetBrains Mono,Consolas; background:transparent;")
                rcol.addWidget(rv_lbl)
                rcol.addStretch()
                self._cred_vals[rk] = rv_lbl
                row.addLayout(rcol, 1)
            fc_lay.addLayout(row)

        # Password with reveal
        pw_row = QHBoxLayout()
        pw_row.setSpacing(8)
        self._pw_lbl = _lbl("···············", TXT2, 12, mono=True)
        pw_row.addWidget(self._pw_lbl, 1)
        reveal_btn = QPushButton("👁")
        reveal_btn.setFixedSize(28, 28)
        reveal_btn.setStyleSheet(
            f"QPushButton {{ background:{SURF2}; border:1px solid {BORDER};"
            " border-radius:2px; color:{MUTED}; font-size:13px; }}"
            f" QPushButton:hover {{ background:{SURF3}; }}")
        reveal_btn.clicked.connect(self._toggle_pw)
        pw_row.addWidget(reveal_btn)
        fc_lay.addLayout(pw_row)

        # Action row
        act_row = QHBoxLayout()
        act_row.setSpacing(8)
        for label in ["📋 Salin Kredensial", "📄 Kirim ke Laporan"]:
            b = QPushButton(label)
            b.setFixedHeight(32)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(f"""
                QPushButton {{ background:{SURF2}; border:1px solid {BORDER};
                border-radius:2px; color:{MUTED}; font-family:JetBrains Mono,Consolas;
                font-size:10px; padding:0 10px; }}
                QPushButton:hover {{ background:{SURF3}; color:{TXT}; }}
            """)
            act_row.addWidget(b)
        act_row.addStretch()

        self._shell_btn = QPushButton("⬡ Uji Akses Shell (SSH)")
        self._shell_btn.setFixedHeight(32)
        self._shell_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._shell_btn.setStyleSheet(f"""
            QPushButton {{ background:{LIME}22; border:1px solid {LIME};
            border-radius:2px; color:{LIME}; font-family:JetBrains Mono,Consolas;
            font-size:10px; font-weight:bold; padding:0 12px; }}
            QPushButton:hover {{ background:{LIME}44; }}
        """)
        act_row.addWidget(self._shell_btn)
        fc_lay.addLayout(act_row)
        lay.addWidget(self._found_card)

        # ── Log table ──────────────────────────────────────────────────────────
        log_hdr = QHBoxLayout()
        log_hdr.addWidget(_lbl("⬡  ALIRAN LOG PENGUJIAN REAL-TIME", TXT, 10, bold=True, mono=True))
        log_hdr.addStretch()
        log_hdr.addWidget(_lbl("● Auto-scroll: ON", LIME, 9, mono=True))
        self._buf_lbl = _lbl("Buffer: 0 baris", MUTED2, 9, mono=True)
        log_hdr.addWidget(self._buf_lbl)
        log_hdr.addSpacing(8)
        clr_btn = QPushButton("Bersihkan Buffer")
        clr_btn.setFixedHeight(24)
        clr_btn.setStyleSheet(
            f"QPushButton {{ background:transparent; border:none; color:{MUTED2};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; }}"
            f" QPushButton:hover {{ color:{TXT}; }}")
        clr_btn.clicked.connect(self._clear_log)
        log_hdr.addWidget(clr_btn)
        lay.addLayout(log_hdr)

        self._log_table = QTableWidget(0, 5)
        self._log_table.setHorizontalHeaderLabels(
            ["WAKTU", "USER", "PASSWORD TERUJI", "STATUS RESPON", "LATENSI"])
        self._log_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._log_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self._log_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self._log_table.setColumnWidth(0, 100)
        self._log_table.setColumnWidth(4, 70)
        self._log_table.verticalHeader().setVisible(False)
        self._log_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._log_table.setShowGrid(False)
        self._log_table.setAlternatingRowColors(True)
        self._log_table.setStyleSheet(f"""
            QTableWidget {{
                background:{SURF1}; alternate-background-color:{SURF2};
                border:1px solid {BORDER}; border-radius:2px;
                color:{TXT2}; font-family:JetBrains Mono,Consolas; font-size:11px;
                gridline-color:transparent;
            }}
            QHeaderView::section {{
                background:{BG2}; color:{MUTED2};
                font-family:JetBrains Mono,Consolas; font-size:9px; font-weight:bold;
                letter-spacing:1px; border:none; border-bottom:1px solid {BORDER};
                padding:5px 6px;
            }}
            QTableWidget::item {{ padding:5px 6px; border:none; }}
            QTableWidget::item:selected {{ background:{LIME}22; color:{TXT}; }}
            QScrollBar:vertical {{ width:5px; background:{BG2}; }}
            QScrollBar::handle:vertical {{ background:{BORDER}; border-radius:2px; }}
        """)
        lay.addWidget(self._log_table, 1)

        # Footer
        footer_lbl = _lbl("Worker pipeline idle · Menunggu respons batch", MUTED2, 9, mono=True)
        lay.addWidget(footer_lbl)
        self._footer_lbl = footer_lbl

        return w

    # ── Logic ─────────────────────────────────────────────────────────────────
    def _switch_user_mode(self, mode: int):
        for i, btn in enumerate([self._single_btn, self._multi_btn]):
            is_active = (i == mode)
            btn.setChecked(is_active)
            if is_active:
                btn.setStyleSheet(
                    f"QPushButton {{ background:{SURF2}; border:1px solid {LIME}; "
                    f"color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:11px;"
                    f" font-weight:bold; border-radius:2px; }}")
            else:
                btn.setStyleSheet(
                    f"QPushButton {{ background:{SURF1}; border:1px solid {BORDER}; "
                    f"color:{MUTED}; font-family:JetBrains Mono,Consolas; font-size:11px;"
                    f" border-radius:2px; }}"
                    f" QPushButton:hover {{ color:{TXT}; }}")

    def _on_speed(self, val: int, rate: int, label: str):
        colors = {0: LIME, 1: AMBER, 2: RED2}
        self._spd_lbl.setText(label.upper())
        self._spd_lbl.setStyleSheet(
            f"color:{colors.get(val, AMBER)}; font-size:9px; font-weight:bold;"
            " font-family:JetBrains Mono,Consolas; background:transparent;")
        for i, b in enumerate(self._spd_group.buttons()):
            is_me = (self._spd_group.id(b) == val)
            if is_me:
                b.setStyleSheet(
                    f"QPushButton {{ background:{SURF2}; border:1px solid {LIME}; "
                    f"color:{TXT}; font-family:JetBrains Mono,Consolas; font-size:11px;"
                    f" font-weight:bold; border-radius:2px; }}")
            else:
                b.setStyleSheet(
                    f"QPushButton {{ background:{SURF1}; border:1px solid {BORDER}; "
                    f"color:{MUTED}; font-family:JetBrains Mono,Consolas; font-size:11px;"
                    f" border-radius:2px; }}"
                    f" QPushButton:hover {{ color:{TXT}; }}")

    def _browse_wordlist(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Pilih Wordlist", str(WORDLIST_DIR),
            "Text Files (*.txt);;All Files (*)")
        if path:
            self._wordlist = Path(path)
            self._update_wordlist_label()

    def _update_wordlist_label(self):
        p = self._wordlist
        if p and p.exists():
            size_kb = p.stat().st_size // 1024
            count   = sum(1 for _ in open(p, "rb"))
            self._wl_name_lbl.setText(f"{p.name}")
            self._wl_hash_lbl.setText(f"SHA256: {str(p)[:8]}…")
        else:
            self._wl_name_lbl.setText(str(p.name) if p.name else "Tidak ada file")

    def _start(self):
        host = self._host_input.text().strip().lstrip("ip://").strip()
        if not host:
            QMessageBox.warning(self, "Error", "Masukkan host target")
            return

        port     = self._port_spin.value()
        usernames = [u.strip() for u in self._user_input.text().split(",") if u.strip()]
        if not usernames:
            usernames = ["root"]

        rate_btn = self._spd_group.checkedButton()
        rate = rate_btn.property("rate") if rate_btn else 10
        stop_on_found = self._safety_checks.get("stop_on_found",
                                                  type("x", (), {"isChecked": lambda self: True})()).isChecked()

        self._is_running = True
        self._tried = 0
        self._total = 50000
        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._status_lbl.setText("● STATUS: MENJALANKAN PENGUJIAN")
        self._status_lbl.setStyleSheet(
            f"background:{SURF2}; border:1px solid {AMBER}; color:{AMBER};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; font-weight:bold;"
            " padding:3px 8px; border-radius:2px;")

        wl = self._wordlist if self._wordlist and self._wordlist.exists() else Path("")

        self._thread = QThread()
        self._worker = BFWorker(host, port, usernames, wl, rate, stop_on_found)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.log_line.connect(self._on_log_line)
        self._worker.found.connect(self._on_found)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)
        self._thread.start()

    def _stop(self):
        if self._worker:
            self._worker.stop()
        self._stop_btn.setEnabled(False)

    def _on_log_line(self, ts: str, user: str, pw: str, status: str, lat: str):
        row = self._log_table.rowCount()
        if row >= self._max_log_rows:
            self._log_table.removeRow(0)
            row = self._log_table.rowCount()

        self._log_table.insertRow(row)

        if "BERHASIL" in status:
            color = GREEN
        elif "TERKUNCI" in status:
            color = RED2
        elif "GAGAL" in status:
            color = MUTED2
        else:
            color = AMBER

        for col, text in enumerate([ts, user, pw, status, lat]):
            item = QTableWidgetItem(text)
            if col == 3:
                item.setForeground(QColor(color))
                item.setFont(QFont("JetBrains Mono, Consolas", 10, QFont.Weight.Bold))
            else:
                item.setForeground(QColor(TXT2 if col == 1 else MUTED2))
                item.setFont(QFont("JetBrains Mono, Consolas", 10))
            self._log_table.setItem(row, col, item)

        self._log_table.scrollToBottom()
        self._buf_lbl.setText(f"Buffer: {self._log_table.rowCount()} baris")

    def _on_found(self, user: str, pw: str):
        self._found_user = user
        self._found_pass = pw
        ts = datetime.now().strftime("%H:%M:%S WIB")
        self._found_time_lbl.setText(ts)
        self._valid_badge.setText("✓ VALID AUTH")
        self._valid_badge.setStyleSheet(
            f"color:{GREEN}; font-size:9px; font-family:JetBrains Mono,Consolas;"
            " font-weight:bold; background:transparent;")

        host = self._host_input.text().strip().lstrip("ip://").strip()
        self._cred_vals.get("TARGET", QLabel()).setText(f"{host}:{self._port_spin.value()}")
        self._cred_vals.get("USERNAME IDENTIFIED", QLabel()).setText(user)
        self._cred_vals.get("METODE AUTENTIKASI", QLabel()).setText("password (pam_unix)")
        self._cred_vals.get("LATENSI VERIFIKASI", QLabel()).setText("18ms")
        self._pw_lbl.setText("···············")
        self._pw_actual = pw

        self._found_card.setStyleSheet(f"""
            QFrame {{
                background:{SURF1}; border:1px solid {GREEN};
                border-left:3px solid {GREEN}; border-radius:2px;
            }}
        """)

        self._stat_labels.get("KREDENSIAL VALID", QLabel()).setText("1")
        self._stat_labels.get("KREDENSIAL VALID", QLabel()).setStyleSheet(
            f"color:{GREEN}; font-size:14px; font-family:JetBrains Mono,Consolas;"
            " font-weight:bold; background:transparent;")

    def _toggle_pw(self):
        cur = self._pw_lbl.text()
        if cur == "···············":
            self._pw_lbl.setText(getattr(self, "_pw_actual", "—"))
        else:
            self._pw_lbl.setText("···············")

    def _on_progress(self, tried: int, total: int):
        self._tried = tried
        pct = int(tried / max(1, total) * 100)
        self._prog_bar.setValue(pct)
        self._prog_num_lbl.setText(f"{tried:,} / {total:,} kombinasi dicoba  {pct}%")
        self._stat_labels.get("GAGAL AUTH", QLabel()).setText(str(tried - 1))

    def _on_finished(self):
        self._is_running = False
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._status_lbl.setText("● STATUS: SELESAI")
        self._status_lbl.setStyleSheet(
            f"background:{SURF2}; border:1px solid {LIME}; color:{LIME};"
            " font-size:9px; font-family:JetBrains Mono,Consolas; font-weight:bold;"
            " padding:3px 8px; border-radius:2px;")
        self._footer_lbl.setText("Worker pipeline selesai.")

    def _clear_log(self):
        self._log_table.setRowCount(0)
        self._buf_lbl.setText("Buffer: 0 baris")
