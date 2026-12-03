"""深色主题：配色常量 + 全局 QSS"""

BG      = "#18181a"
SIDEBAR = "#0f0f11"
CARD    = "#232327"
CARD2   = "#1d1d21"
BORDER  = "#2e2e34"
BORDER2 = "#26262b"
ACCENT  = "#1f7cf5"
ACCENT_H= "#2d8bff"
ACCENT_D= "#1668d4"
TEXT    = "#e7e7ea"
TEXT2   = "#8b8b94"
TEXT3   = "#5f5f68"
RED     = "#e5484d"
GREEN   = "#2ecc71"
ORANGE  = "#f0a020"
BLUE_L  = "#4a9eff"

FONT = '"Microsoft YaHei UI", "Segoe UI", sans-serif'

QSS = f"""
* {{
    font-family: {FONT};
    outline: none;
}}
QWidget#root {{
    background: {BG};
}}
QWidget {{
    color: {TEXT};
    font-size: 13px;
}}

/* ---------- 侧边栏 ---------- */
QWidget#sidebar {{
    background: {SIDEBAR};
    border-right: 1px solid {BORDER};
}}
QLabel#navItem {{
    color: {TEXT2};
    font-size: 12px;
}}
QLabel#navItem:hover {{
    color: {TEXT};
}}
QLabel#navItemActive {{
    color: {BLUE_L};
    font-size: 12px;
}}

/* ---------- 标题栏 ---------- */
QWidget#titlebar {{
    background: {BG};
}}
QPushButton#winBtn, QPushButton#winClose {{
    background: transparent;
    border: none;
    color: {TEXT2};
    font-size: 14px;
    font-weight: 600;
    font-family: "Segoe UI Symbol", sans-serif;
}}
QPushButton#winBtn:hover {{
    background: #2a2a30;
    color: {TEXT};
}}
QPushButton#winBtn:pressed {{
    background: #35353d;
    color: {TEXT};
}}
QPushButton#winClose:hover {{
    background: {RED};
    color: #ffffff;
}}
QPushButton#winClose:pressed {{
    background: #c73b40;
    color: #ffffff;
}}

/* ---------- 卡片 ---------- */
QFrame#card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
}}
QFrame#cardFlat {{
    background: {CARD2};
    border: 1px solid {BORDER2};
    border-radius: 8px;
}}
QLabel#cardTitle {{
    color: {TEXT};
    font-size: 14px;
    font-weight: 600;
}}
QLabel#heroTitle {{
    color: {TEXT};
    font-size: 17px;
    font-weight: 600;
}}
QLabel#heroSub {{
    color: {TEXT2};
    font-size: 12px;
}}
QLabel#metric {{
    color: {TEXT2};
    font-size: 11px;
}}
QLabel#metricValue {{
    color: {TEXT};
    font-size: 13px;
    font-weight: 600;
}}
QLabel#bigValue {{
    color: {TEXT};
    font-size: 14px;
    font-weight: 600;
}}
QLabel#hint {{
    color: {TEXT3};
    font-size: 11px;
}}

/* ---------- 按钮 ---------- */
QPushButton#primary {{
    background: {ACCENT};
    color: #ffffff;
    border: none;
    border-radius: 4px;
    padding: 9px 26px;
    font-size: 13px;
}}
QPushButton#primary:hover  {{ background: {ACCENT_H}; }}
QPushButton#primary:pressed {{ background: {ACCENT_D}; }}

QPushButton#ghost {{
    background: transparent;
    color: {BLUE_L};
    border: 1px solid {ACCENT};
    border-radius: 4px;
    padding: 6px 18px;
    font-size: 12px;
}}
QPushButton#ghost:hover {{ background: rgba(31,124,245,0.12); }}
QPushButton#ghost:disabled {{ color: {TEXT3}; border-color: {BORDER}; }}

QPushButton#rowAction {{
    background: transparent;
    color: {TEXT};
    border: none;
    font-size: 12px;
    text-align: right;
    padding-right: 6px;
}}
QPushButton#rowAction:hover {{ color: {BLUE_L}; }}

/* ---------- 表格 ---------- */
QTableWidget {{
    background: transparent;
    border: none;
    gridline-color: transparent;
    color: {TEXT};
    font-size: 12px;
}}
QTableWidget::item {{
    border-bottom: 1px solid {BORDER2};
    padding-left: 10px;
    padding-right: 6px;
}}
QTableWidget::item:selected {{
    background: #1d2a3d;
    color: {TEXT};
}}
QHeaderView::section {{
    background: #26262b;
    color: {TEXT2};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 8px 4px;
    font-size: 12px;
    font-weight: 400;
}}
QTableCornerButton::section {{ background: #26262b; border: none; }}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{
    background: transparent;
    width: 6px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: #3d3d45;
    border-radius: 3px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{ background: #4d4d57; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 0px; }}

QToolTip {{
    background: #2a2a30;
    color: {TEXT};
    border: 1px solid {BORDER};
    padding: 5px;
    font-size: 12px;
}}
QMenu {{
    background: #26262b;
    border: 1px solid {BORDER};
    color: {TEXT};
}}
QMenu::item {{ padding: 6px 24px; }}
QMenu::item:selected {{ background: {ACCENT}; }}

QMessageBox, QDialog {{
    background: {CARD};
}}
QMessageBox QLabel, QDialog QLabel {{
    color: {TEXT};
    font-size: 13px;
}}
QMessageBox QPushButton, QDialog QPushButton {{
    background: #33333b;
    color: {TEXT};
    border: none;
    border-radius: 4px;
    padding: 7px 20px;
    min-width: 64px;
}}
QMessageBox QPushButton:hover, QDialog QPushButton:hover {{
    background: #3d3d47;
}}
QScrollArea {{ background: transparent; border: none; }}
"""
