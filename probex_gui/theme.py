"""ProbeX GUI Theme — Precision Instrument Dark (v2)"""
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor, QFont

# ── Color tokens (exact from DESIGN.md) ──────────────────────────────────────
class C:
    BG_BASE        = QColor("#0e0f0c")
    BG_PRIMARY     = QColor("#131411")
    BG_LOW         = QColor("#1b1c19")
    BG_SURFACE     = QColor("#1f201d")
    BG_HIGH        = QColor("#2a2a27")
    BG_HIGHEST     = QColor("#343531")
    BG_INPUT       = QColor("#0e0f0c")

    TEXT_ON_SURFACE  = QColor("#e4e2dd")
    TEXT_PRIMARY     = QColor("#fdffe8")
    TEXT_ON_VARIANT  = QColor("#c5c9ae")
    TEXT_MUTED       = QColor("#8f937a")
    TEXT_BORDER      = QColor("#454934")
    BORDER           = QColor("#2a2c26")

    LIME             = QColor("#afd505")
    LIME_BRIGHT      = QColor("#caf233")
    LIME_CONTAINER   = QColor("#c8f031")
    LIME_ON          = QColor("#0a0d04")
    LIME_DIM         = QColor("#526600")

    RED              = QColor("#92011a")
    RED_BRIGHT       = QColor("#e5484d")
    RED_ON           = QColor("#ffdad8")
    RED_TEXT         = QColor("#ffb3b0")

    AMBER            = QColor("#e8a317")
    AMBER_DIM        = QColor("#ffba3e")

    SEV_CRITICAL  = QColor("#e5484d")
    SEV_HIGH      = QColor("#e5484d")
    SEV_MEDIUM    = QColor("#e8a317")
    SEV_LOW       = QColor("#afd505")
    SEV_INFO      = QColor("#8f937a")

    @classmethod
    def sev_color(cls, s: str) -> QColor:
        s = s.upper()
        if s in ("CRITICAL", "KRITIS", "VERY HIGH"): return cls.SEV_CRITICAL
        if s in ("HIGH", "TINGGI"):                  return cls.SEV_HIGH
        if s in ("MEDIUM", "SEDANG"):                return cls.SEV_MEDIUM
        if s in ("LOW", "RENDAH"):                   return cls.SEV_LOW
        return cls.SEV_INFO

# Legacy alias
ProbeXColors = C

# ── Shared style helpers ──────────────────────────────────────────────────────
def card(extra=""):
    return f"""
        background-color: {C.BG_SURFACE.name()};
        border: 1px solid {C.BORDER.name()};
        border-radius: 4px;
        {extra}
    """

def btn_lime():
    return f"""
        QPushButton {{
            background-color: {C.LIME_CONTAINER.name()};
            color: {C.LIME_ON.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px; font-weight: 700;
            border: none; border-radius: 4px;
            padding: 0 16px; letter-spacing: 1px;
        }}
        QPushButton:hover  {{ background-color: {C.LIME_BRIGHT.name()}; }}
        QPushButton:pressed {{ transform: scale(0.99); }}
        QPushButton:disabled {{
            background-color: {C.BG_HIGH.name()};
            color: {C.TEXT_MUTED.name()};
        }}
    """

def btn_secondary():
    return f"""
        QPushButton {{
            background-color: {C.BG_SURFACE.name()};
            color: {C.TEXT_ON_SURFACE.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px;
            border: 1px solid {C.BORDER.name()};
            border-radius: 4px; padding: 0 12px;
        }}
        QPushButton:hover {{
            background-color: {C.BG_HIGH.name()};
            border-color: {C.TEXT_MUTED.name()};
        }}
    """

def btn_danger():
    return f"""
        QPushButton {{
            background-color: transparent;
            color: {C.RED_BRIGHT.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px; font-weight: 600;
            border: 1px solid rgba(229,72,77,0.4);
            border-radius: 4px; padding: 0 12px;
        }}
        QPushButton:hover {{ background-color: rgba(229,72,77,0.1); }}
    """

def input_style():
    return f"""
        QLineEdit, QTextEdit, QPlainTextEdit {{
            background-color: {C.BG_BASE.name()};
            border: 1px solid {C.BORDER.name()};
            border-radius: 4px;
            color: {C.TEXT_ON_SURFACE.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 12px;
            padding: 0 8px;
            selection-background-color: {C.BG_HIGH.name()};
        }}
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
            border-color: {C.LIME_CONTAINER.name()};
        }}
        QComboBox {{
            background-color: {C.BG_BASE.name()};
            border: 1px solid {C.BORDER.name()};
            border-radius: 4px;
            color: {C.TEXT_ON_SURFACE.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px; padding: 0 8px;
        }}
        QComboBox:focus {{ border-color: {C.LIME_CONTAINER.name()}; }}
        QComboBox::drop-down {{ border: none; }}
        QComboBox QAbstractItemView {{
            background-color: {C.BG_SURFACE.name()};
            border: 1px solid {C.BORDER.name()};
            color: {C.TEXT_ON_SURFACE.name()};
        }}
        QSpinBox, QDoubleSpinBox {{
            background-color: {C.BG_BASE.name()};
            border: 1px solid {C.BORDER.name()};
            border-radius: 4px;
            color: {C.TEXT_ON_SURFACE.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px; padding: 0 4px;
        }}
        QSpinBox:focus, QDoubleSpinBox:focus {{ border-color: {C.LIME_CONTAINER.name()}; }}
        QSpinBox::up-button, QSpinBox::down-button,
        QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0; }}
    """

def scrollbar_style():
    return f"""
        QScrollBar:vertical {{
            background: {C.BG_LOW.name()}; width: 5px; border: none;
        }}
        QScrollBar::handle:vertical {{
            background: {C.TEXT_BORDER.name()}; border-radius: 2px; min-height: 20px;
        }}
        QScrollBar::handle:vertical:hover {{ background: {C.LIME.name()}; }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        QScrollBar:horizontal {{
            background: {C.BG_LOW.name()}; height: 5px; border: none;
        }}
        QScrollBar::handle:horizontal {{
            background: {C.TEXT_BORDER.name()}; border-radius: 2px; min-width: 20px;
        }}
        QScrollBar::handle:horizontal:hover {{ background: {C.LIME.name()}; }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    """

def table_style():
    return f"""
        QTableWidget {{
            background-color: {C.BG_SURFACE.name()};
            color: {C.TEXT_ON_SURFACE.name()};
            gridline-color: {C.BORDER.name()};
            border: 1px solid {C.BORDER.name()};
            border-radius: 0;
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px;
            selection-background-color: {C.BG_HIGH.name()};
        }}
        QTableWidget::item {{ padding: 5px 8px; border: none; }}
        QTableWidget::item:selected {{ background-color: {C.BG_HIGH.name()}; }}
        QHeaderView::section {{
            background-color: {C.BG_HIGH.name()};
            color: {C.TEXT_MUTED.name()};
            border: none; border-bottom: 1px solid {C.BORDER.name()};
            padding: 5px 8px;
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 10px; font-weight: 600; letter-spacing: 0.07em;
        }}
        {scrollbar_style()}
    """

def checkbox_style():
    return f"""
        QCheckBox {{
            color: {C.TEXT_ON_SURFACE.name()};
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px; spacing: 7px;
        }}
        QCheckBox::indicator {{
            width: 14px; height: 14px;
            border: 1px solid {C.BORDER.name()};
            border-radius: 2px;
            background-color: transparent;
        }}
        QCheckBox::indicator:checked {{
            background-color: {C.LIME_CONTAINER.name()};
            border-color: {C.LIME_CONTAINER.name()};
            image: none;
        }}
        QCheckBox::indicator:hover {{ border-color: {C.LIME_CONTAINER.name()}; }}
    """

def terminal_style():
    return f"""
        QTextEdit {{
            background-color: {C.BG_BASE.name()};
            color: {C.TEXT_ON_VARIANT.name()};
            border: none;
            font-family: 'JetBrains Mono', Consolas, monospace;
            font-size: 11px;
            padding: 8px;
            selection-background-color: {C.BG_HIGH.name()};
        }}
        {scrollbar_style()}
    """

def global_stylesheet():
    return f"""
        * {{ box-sizing: border-box; }}
        QMainWindow, QDialog {{
            background-color: {C.BG_PRIMARY.name()};
        }}
        QWidget {{
            color: {C.TEXT_ON_SURFACE.name()};
            font-family: 'Geist', 'Segoe UI', Arial, sans-serif;
            font-size: 13px;
        }}
        QFrame {{ border: none; }}
        QLabel {{ background: transparent; border: none; }}
        {input_style()}
        {scrollbar_style()}
        {checkbox_style()}
        QToolTip {{
            background-color: {C.BG_HIGH.name()};
            border: 1px solid {C.BORDER.name()};
            color: {C.TEXT_ON_SURFACE.name()};
            padding: 5px 9px; font-size: 11px; border-radius: 3px;
        }}
        QSplitter::handle {{ background-color: {C.BORDER.name()}; }}
        QSplitter::handle:horizontal {{ width: 1px; }}
        QSplitter::handle:vertical   {{ height: 1px; }}
        QSplitter::handle:hover {{ background-color: {C.LIME_CONTAINER.name()}; }}
        QMessageBox {{ background-color: {C.BG_SURFACE.name()}; }}
        QScrollArea {{ background: transparent; border: none; }}
        QProgressBar {{
            border: none; border-radius: 2px;
            background-color: {C.BG_HIGH.name()};
            text-align: center;
            color: {C.TEXT_ON_SURFACE.name()};
            font-size: 10px;
            font-family: 'JetBrains Mono', Consolas, monospace;
        }}
        QProgressBar::chunk {{
            background-color: {C.LIME_CONTAINER.name()};
            border-radius: 2px;
        }}
    """

class ProbeXStyles:
    @staticmethod
    def card(extra=""): return card(extra)
    @staticmethod
    def btn_lime(): return btn_lime()
    @staticmethod
    def btn_secondary(): return btn_secondary()
    @staticmethod
    def btn_danger(): return btn_danger()
    @staticmethod
    def table_style(): return table_style()
    @staticmethod
    def terminal_style(): return terminal_style()
    @staticmethod
    def checkbox_style(): return checkbox_style()
    @staticmethod
    def scrollbar_style(): return scrollbar_style()

def load_fonts():
    return {
        "mono":    QFont("JetBrains Mono, Consolas", 11),
        "body":    QFont("Geist, Segoe UI, Arial", 11),
        "small":   QFont("JetBrains Mono, Consolas", 10),
        "heading": QFont("Geist, Segoe UI, Arial", 24),
        "label":   QFont("JetBrains Mono, Consolas", 10),
        "terminal":QFont("JetBrains Mono, Consolas", 11),
        "code":    QFont("JetBrains Mono, Consolas", 11),
        "ui":      QFont("Geist, Segoe UI, Arial", 11),
    }

def setup_application_theme(app: QApplication):
    app.setStyleSheet(global_stylesheet())
    app.setFont(QFont("Geist, Segoe UI, Arial", 11))
