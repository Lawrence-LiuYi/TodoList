"""深色/浅色主题：QSS 样式表 + 自绘控件共用的调色板。"""
from PyQt6.QtWidgets import QApplication

LIGHT = {
    "root_bg":     "rgba(247, 249, 252, 88%)",   # 半透明，配合毛玻璃
    "surface":     "#FFFFFF",
    "text":        "#24292F",
    "muted":       "#8B95A1",
    "border":      "#E4E8EE",
    "primary":     "#3B82F6",
    "primary_soft": "#EAF1FE",
    "track":       "#E7EBF1",
    "scroll":      "#C7D0DC",
    "danger":      "#EF4444",
    "ok":          "#16A34A",
    "warn":        "#D97706",
    "urgent":      "#DC2626",
}

DARK = {
    "root_bg":     "rgba(29, 31, 37, 91%)",
    "surface":     "#26282F",
    "text":        "#E8EAED",
    "muted":       "#9AA3AF",
    "border":      "#33363E",
    "primary":     "#5B9BFF",
    "primary_soft": "#2C3D59",
    "track":       "#31343C",
    "scroll":      "#4A4F5A",
    "danger":      "#F87171",
    "ok":          "#4ADE80",
    "warn":        "#FBBF24",
    "urgent":      "#F87171",
}

_current = "light"


def current() -> str:
    return _current


def palette(name=None) -> dict:
    """自绘控件在 paintEvent 里读取调色板，主题切换后重绘即生效。"""
    return DARK if (name or _current) == "dark" else LIGHT


def apply_theme(app: QApplication, name: str) -> None:
    global _current
    _current = "dark" if name == "dark" else "light"
    app.setStyleSheet(_build(_current))


def _build(mode: str) -> str:
    p = DARK if mode == "dark" else LIGHT
    return f"""
* {{
    font-family: "Microsoft YaHei UI", "PingFang SC", "Segoe UI", sans-serif;
    outline: none;
}}
#root {{
    background-color: {p['root_bg']};
    border: 1px solid {p['border']};
    border-radius: 12px;
}}
QLabel {{ color: {p['text']}; background: transparent; }}
#dateTitle {{ font-size: 15px; font-weight: 600; }}
#progressText {{ color: {p['muted']}; font-size: 12px; }}
#emptyLabel {{ color: {p['muted']}; font-size: 12px; padding-top: 26px; }}
#taskTitle {{ font-size: 13px; }}

QLineEdit {{
    background: {p['surface']}; color: {p['text']};
    border: 1px solid {p['border']}; border-radius: 10px;
    padding: 7px 11px; font-size: 13px;
    selection-background-color: {p['primary']}; selection-color: #FFFFFF;
}}
QLineEdit:focus {{ border: 1px solid {p['primary']}; }}
QLineEdit#editInput {{ padding: 3px 8px; }}

QToolButton {{
    background: transparent; border: none; border-radius: 8px;
    color: {p['muted']}; font-size: 13px;
}}
QToolButton:hover {{ background: {p['primary_soft']}; color: {p['primary']}; }}
QToolButton:pressed {{ background: {p['border']}; }}
#btnAdd {{ font-size: 15px; }}
#delBtn {{ font-size: 11px; border-radius: 6px; }}
#delBtn:hover {{ background: {p['danger']}22; color: {p['danger']}; }}

#taskRow {{ background: transparent; border: 1px solid transparent; border-radius: 10px; }}
#taskRow:hover {{ background: {p['surface']}; border: 1px solid {p['border']}; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 6px; margin: 2px 2px 2px 0; }}
QScrollBar::handle:vertical {{ background: {p['scroll']}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

QMenu {{
    background: {p['surface']}; border: 1px solid {p['border']};
    border-radius: 10px; padding: 6px;
}}
QMenu::item {{ padding: 6px 24px 6px 12px; border-radius: 6px; color: {p['text']}; }}
QMenu::item:selected {{ background: {p['primary_soft']}; color: {p['primary']}; }}
QMenu::separator {{ height: 1px; background: {p['border']}; margin: 5px 8px; }}

QCalendarWidget {{ background: {p['surface']}; border-radius: 10px; }}
QCalendarWidget QWidget {{ alternate-background-color: {p['primary_soft']}; }}
QCalendarWidget QToolButton {{ color: {p['text']}; padding: 4px 10px; font-size: 13px; }}
QCalendarWidget QToolButton:hover {{ background: {p['primary_soft']}; }}
QCalendarWidget #qt_calendar_navigationbar {{ background: {p['primary_soft']}; border-radius: 8px; }}
QCalendarWidget QAbstractItemView {{
    background: {p['surface']}; color: {p['text']};
    selection-background-color: {p['primary']}; selection-color: #FFFFFF; outline: 0;
}}
"""
