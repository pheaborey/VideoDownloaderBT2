"""Visual theme for the application."""

from __future__ import annotations

from PySide6.QtGui import QFont, QFontDatabase

BG = "#0B0D13"
BG_ALT = "#0F121B"
SURFACE = "#151925"
SURFACE_ALT = "#1A1F2D"
INPUT = "#0E1119"
BORDER = "#252C3F"
BORDER_STRONG = "#343D55"
TEXT = "#F4F6FC"
MUTED = "#8B94A9"
MUTED_DARK = "#626C82"
ACCENT = "#7C5CFF"
ACCENT_HOVER = "#8D70FF"
ACCENT_SOFT = "#CFC4FF"
MINT = "#21D4B4"
DANGER = "#FF5D73"
WARNING = "#FFB454"

PREFERRED_FONTS = [
    "Segoe UI Variable Text",
    "Segoe UI",
    "SF Pro Display",
    "SF Pro Text",
    "Inter",
    "Ubuntu",
    "Noto Sans",
    "Arial",
]


def choose_font_family() -> str:
    available = set(QFontDatabase.families())
    for family in PREFERRED_FONTS:
        if family in available:
            return family
    return QFont().defaultFamily()


def application_font() -> QFont:
    font = QFont(choose_font_family(), 10)
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    return font


def build_stylesheet(font_family: str | None = None) -> str:
    family = font_family or choose_font_family()
    return f"""
    * {{
        font-family: "{family}";
        color: {TEXT};
        outline: none;
    }}

    QWidget#Root {{
        background: qlineargradient(x1:0, y1:0, x2:0.9, y2:1,
            stop:0 {BG}, stop:0.55 {BG_ALT}, stop:1 #0C0F17);
    }}

    QMainWindow {{
        background: {BG};
    }}

    QFrame#Card {{
        background-color: rgba(21, 25, 37, 0.94);
        border: 1px solid {BORDER};
        border-radius: 18px;
    }}

    QFrame#HeroCard {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #191E30, stop:0.55 #151925, stop:1 #121722);
        border: 1px solid #2A3146;
        border-radius: 20px;
    }}

    QFrame#SoftCard {{
        background-color: rgba(26, 31, 45, 0.72);
        border: 1px solid {BORDER};
        border-radius: 14px;
    }}

    QFrame#PlaylistRow {{
        background-color: rgba(17, 21, 33, 0.78);
        border: 1px solid #22293B;
        border-radius: 11px;
    }}

    QFrame#PlaylistRow:hover {{
        background-color: rgba(28, 34, 50, 0.95);
        border-color: #303951;
    }}

    QFrame#QueueRow {{
        background-color: rgba(17, 21, 33, 0.82);
        border: 1px solid #22293B;
        border-radius: 10px;
    }}

    QLabel#QueueTitle {{
        font-size: 11px;
        font-weight: 600;
    }}

    QLabel#QueueMeta {{
        color: {MUTED};
        font-size: 10px;
    }}

    QLabel#QueuePercent {{
        color: {MUTED};
        font-size: 10px;
        font-weight: 700;
    }}

    QPushButton#QueueAction {{
        background-color: #151A27;
        border: 1px solid #293146;
        border-radius: 7px;
        color: #A8B0C3;
        padding: 4px 8px;
        font-size: 10px;
        font-weight: 600;
    }}

    QPushButton#QueueAction:hover {{
        background-color: #202738;
        border-color: #3A4560;
        color: {TEXT};
    }}

    QPushButton#QueueAction:disabled {{
        color: {MUTED_DARK};
        border-color: #242A3A;
    }}

    QLabel {{
        background: transparent;
    }}

    QLabel#AppTitle {{
        font-size: 19px;
        font-weight: 700;
        letter-spacing: 0.2px;
    }}

    QLabel#AppSubtitle {{
        color: {MUTED};
        font-size: 11px;
        letter-spacing: 0.4px;
    }}

    QLabel#HeroTitle {{
        font-size: 30px;
        font-weight: 800;
        letter-spacing: -0.4px;
    }}

    QLabel#HeroSubtitle {{
        color: {MUTED};
        font-size: 13px;
    }}

    QLabel#SectionTitle {{
        font-size: 15px;
        font-weight: 700;
    }}

    QLabel#FieldLabel {{
        color: {MUTED};
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.4px;
    }}

    QLabel#Muted {{
        color: {MUTED};
        font-size: 12px;
    }}

    QLabel#TinyMuted {{
        color: {MUTED_DARK};
        font-size: 11px;
    }}

    QLabel#MediaTitle {{
        font-size: 18px;
        font-weight: 700;
    }}

    QLabel#MediaMeta {{
        color: {MUTED};
        font-size: 12px;
    }}

    QLabel#RowTitle {{
        font-size: 12px;
        font-weight: 600;
    }}

    QLabel#EmptyIcon {{
        background-color: rgba(124, 92, 255, 0.12);
        border: 1px solid rgba(124, 92, 255, 0.28);
        border-radius: 24px;
        color: {ACCENT_SOFT};
        font-size: 28px;
        font-weight: 700;
        min-width: 48px;
        max-width: 48px;
        min-height: 48px;
        max-height: 48px;
    }}

    QLabel#StepChip {{
        background-color: rgba(255, 255, 255, 0.035);
        border: 1px solid #242B3D;
        border-radius: 9px;
        color: {MUTED};
        font-size: 10px;
        font-weight: 600;
        padding: 6px 10px;
    }}

    QLabel#IndexBadge {{
        background-color: rgba(124, 92, 255, 0.15);
        border: 1px solid rgba(124, 92, 255, 0.34);
        border-radius: 8px;
        color: {ACCENT_SOFT};
        font-size: 10px;
        font-weight: 700;
        padding: 3px 7px;
    }}

    QLabel#Badge {{
        background-color: rgba(33, 212, 180, 0.12);
        border: 1px solid rgba(33, 212, 180, 0.28);
        border-radius: 9px;
        color: {MINT};
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.5px;
        padding: 5px 10px;
    }}

    QLabel#BadgeViolet {{
        background-color: rgba(124, 92, 255, 0.14);
        border: 1px solid rgba(124, 92, 255, 0.34);
        border-radius: 9px;
        color: {ACCENT_SOFT};
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.5px;
        padding: 5px 10px;
    }}

    QLineEdit {{
        background-color: {INPUT};
        border: 1px solid #2A3145;
        border-radius: 11px;
        padding: 10px 12px;
        color: {TEXT};
        font-size: 13px;
        selection-background-color: {ACCENT};
        selection-color: white;
    }}

    QLineEdit:hover {{
        border-color: #354059;
    }}

    QLineEdit:focus {{
        border-color: {ACCENT};
    }}

    QLineEdit#UrlInput {{
        padding: 13px 15px;
        font-size: 14px;
        border-radius: 12px;
    }}

    QPushButton {{
        border: none;
        border-radius: 10px;
        padding: 9px 14px;
        font-size: 12px;
        font-weight: 600;
    }}

    QPushButton#PrimaryButton {{
        background-color: {ACCENT};
        color: white;
        padding: 11px 22px;
        font-size: 13px;
        font-weight: 700;
    }}

    QPushButton#PrimaryButton:hover {{
        background-color: {ACCENT_HOVER};
    }}

    QPushButton#PrimaryButton:pressed {{
        background-color: #6B4DEB;
    }}

    QPushButton#PrimaryButton:disabled {{
        background-color: #34304F;
        color: #837D9C;
    }}

    QPushButton#SecondaryButton {{
        background-color: {SURFACE_ALT};
        border: 1px solid {BORDER_STRONG};
        color: {TEXT};
    }}

    QPushButton#SecondaryButton:hover {{
        background-color: #242B3D;
        border-color: #46506B;
    }}

    QPushButton#SecondaryButton:disabled {{
        color: {MUTED_DARK};
        border-color: #2A3042;
    }}

    QPushButton#GhostButton {{
        background-color: transparent;
        border: 1px solid transparent;
        color: {MUTED};
        padding: 7px 10px;
    }}

    QPushButton#GhostButton:hover {{
        background-color: rgba(255, 255, 255, 0.05);
        color: {TEXT};
    }}

    QPushButton#DangerButton {{
        background-color: rgba(255, 93, 115, 0.12);
        border: 1px solid rgba(255, 93, 115, 0.35);
        color: #FF98A7;
    }}

    QPushButton#DangerButton:hover {{
        background-color: rgba(255, 93, 115, 0.2);
    }}

    QPushButton#OpenButton {{
        background-color: rgba(33, 212, 180, 0.12);
        border: 1px solid rgba(33, 212, 180, 0.3);
        color: {MINT};
    }}

    QPushButton#OpenButton:hover {{
        background-color: rgba(33, 212, 180, 0.2);
    }}

    QPushButton[qualityPill="true"] {{
        background-color: #111521;
        border: 1px solid #2A3145;
        border-radius: 9px;
        color: {MUTED};
        padding: 8px 14px;
        font-size: 11px;
        font-weight: 600;
    }}

    QPushButton[qualityPill="true"]:hover {{
        border-color: #46506B;
        color: {TEXT};
    }}

    QPushButton[qualityPill="true"]:checked {{
        background-color: rgba(124, 92, 255, 0.18);
        border-color: {ACCENT};
        color: {ACCENT_SOFT};
    }}

    QCheckBox {{
        color: {TEXT};
        font-size: 12px;
        spacing: 8px;
    }}

    QCheckBox::indicator {{
        width: 17px;
        height: 17px;
        border-radius: 5px;
        border: 1px solid #3B455E;
        background-color: {INPUT};
    }}

    QCheckBox::indicator:hover {{
        border-color: {ACCENT};
    }}

    QCheckBox::indicator:checked {{
        background-color: {ACCENT};
        border-color: {ACCENT};
    }}

    QProgressBar {{
        background-color: #0D1018;
        border: none;
        border-radius: 5px;
        min-height: 9px;
        max-height: 9px;
        text-align: center;
        color: transparent;
    }}

    QProgressBar::chunk {{
        border-radius: 5px;
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {ACCENT}, stop:1 {MINT});
    }}

    QScrollArea {{
        background: transparent;
        border: none;
    }}

    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}

    QScrollBar:vertical {{
        background: transparent;
        width: 9px;
        margin: 2px;
    }}

    QScrollBar::handle:vertical {{
        background: #333C52;
        border-radius: 4px;
        min-height: 28px;
    }}

    QScrollBar::handle:vertical:hover {{
        background: #46506B;
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
        height: 0;
    }}

    QToolTip {{
        background-color: #202738;
        color: {TEXT};
        border: 1px solid #3A4560;
        border-radius: 7px;
        padding: 6px;
        font-size: 11px;
    }}

    QMenu {{
        background-color: {SURFACE_ALT};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 6px;
    }}

    QMenu::item {{
        padding: 7px 18px;
        border-radius: 6px;
    }}

    QMenu::item:selected {{
        background-color: rgba(124, 92, 255, 0.2);
    }}
    """
