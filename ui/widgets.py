"""自绘控件：环形仪表、开关、实时曲线、矢量图标"""
import math

from PySide6.QtCore import QPointF, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QPolygonF)
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

from theme import ACCENT, BORDER, CARD, GREEN, ORANGE, RED, TEXT, TEXT2, TEXT3


# ============================ 忙碌按钮 ============================
class BusyButton(QPushButton):
    """点击后显示旋转进度圈并禁用，任务结束调用 set_busy(False) 复原

    只在按钮内部画一个小圆弧，不额外开窗口、不影响布局；
    60ms 一帧，CPU 开销可以忽略。
    """

    def __init__(self, text="", parent=None, spin_color="#ffffff"):
        super().__init__(text, parent)
        self._busy = False
        self._angle = 0
        self._text = text
        self._spin = QColor(spin_color)
        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)

    def set_busy(self, on, text=None):
        on = bool(on)
        if on == self._busy:
            return
        self._busy = on
        self.setEnabled(not on)
        if on:
            self._text = text or self.text()
            self.setText(text or "处理中…")
            self._angle = 0
            self._timer.start()
        else:
            self._timer.stop()
            self.setText(self._text)
        self.update()

    def is_busy(self):
        return self._busy

    def _tick(self):
        self._angle = (self._angle + 36) % 360
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        if not self._busy:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        d = 13
        r = QRectF(10, (self.height() - d) / 2, d, d)
        pen = QPen(self._spin, 2, Qt.SolidLine)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawArc(r, self._angle * 16, 110 * 16)
        p.end()


# ============================ 环形仪表 ============================
class Gauge(QWidget):
    def __init__(self, unit="%", color=ACCENT, diameter=108, parent=None):
        super().__init__(parent)
        self._ratio = 0.0
        self._text = "--"
        self._unit = unit
        self._color = QColor(color)
        self._d = diameter
        self._empty = True
        self.setFixedSize(diameter, diameter)

    def set_value(self, ratio, text=None, empty=False):
        self._ratio = max(0.0, min(1.0, ratio or 0.0))
        self._empty = empty
        if text is not None:
            self._text = text
        self.update()

    def set_color(self, color):
        self._color = QColor(color)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = 7
        r = QRectF(w / 2 + 1, w / 2 + 1, self._d - w - 2, self._d - w - 2)

        if self._empty:
            # 空状态：虚线细环 + 淡色文字，读起来是"待接入"而不是"坏了"
            pen = QPen(QColor("#3a3a43"), 3, Qt.CustomDashLine, Qt.RoundCap)
            pen.setDashPattern([1.2, 2.2])
            p.setPen(pen)
            p.drawArc(r, 225 * 16, -270 * 16)

            p.setPen(QColor("#4a4a54"))
            f = QFont("Segoe UI", 13)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignCenter, "--")
            p.end()
            return

        pen = QPen(QColor("#2f2f37"), w, Qt.SolidLine, Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(r, 225 * 16, -270 * 16)

        if self._ratio > 0.001:
            pen.setColor(self._color)
            p.setPen(pen)
            p.drawArc(r, 225 * 16, int(-270 * 16 * self._ratio))

        p.setPen(QColor(TEXT))
        f = QFont("Segoe UI", 17)
        f.setBold(True)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, self._text)
        p.end()


# ============================ 开关 ============================
class Switch(QWidget):
    toggled = Signal(bool)

    def __init__(self, checked=True, parent=None):
        super().__init__(parent)
        self._checked = checked
        self._enabled = True
        self.setFixedSize(40, 22)
        self.setCursor(Qt.PointingHandCursor)

    def isChecked(self):
        return self._checked

    def setChecked(self, value, emit=False):
        value = bool(value)
        if value == self._checked:
            return
        self._checked = value
        self.update()
        if emit:
            self.toggled.emit(value)

    def setEnabled(self, on):
        self._enabled = bool(on)
        super().setEnabled(on)
        self.update()

    def mousePressEvent(self, e):
        if not self._enabled or e.button() != Qt.LeftButton:
            return
        self._checked = not self._checked
        self.update()
        self.toggled.emit(self._checked)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self._enabled:
            bg = QColor("#3a3a42")
        else:
            bg = QColor(ACCENT) if self._checked else QColor("#3a3a42")
        p.setPen(Qt.NoPen)
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0, 0, 40, 22), 11, 11)

        p.setBrush(QColor("#ffffff" if self._enabled else "#6a6a74"))
        cx = 29 if self._checked else 11
        p.drawEllipse(QPointF(cx, 11), 8, 8)
        p.end()


# ============================ 实时曲线 ============================
class LineChart(QWidget):
    def __init__(self, series, max_points=120, parent=None):
        super().__init__(parent)
        self._series = series                 # [(label, color)]
        self._buf = [[] for _ in series]
        self._max = max_points
        self.setMinimumHeight(150)

    def push(self, values):
        for i, v in enumerate(values):
            buf = self._buf[i]
            buf.append(max(0.0, min(100.0, float(v or 0))))
            if len(buf) > self._max:
                del buf[0]
        self.update()

    def clear(self):
        for b in self._buf:
            b.clear()
        self.update()

    def seed(self, rows):
        """用后台保留的历史一次性填满曲线

        rows 是「按序列分组」的二维数据：rows[0] 是第一条线的历史值。
        页面切走期间采样并没有停，切回来没必要让用户对着空图表等。
        """
        for i, vals in enumerate(rows):
            if i >= len(self._buf):
                break
            b = self._buf[i]
            b.clear()
            b.extend(max(0.0, min(100.0, float(v or 0))) for v in vals)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        pad = 6
        plot_h = h - pad * 2

        pen = QPen(QColor("#2a2a31"), 1, Qt.DashLine)
        p.setPen(pen)
        step = 48
        x = w - step
        while x > 8:
            p.drawLine(QPointF(x, pad), QPointF(x, h - pad))
            x -= step

        # 25 / 50 / 75 水平刻度，让大片区域有结构感
        for frac in (0.25, 0.5, 0.75):
            gy = pad + plot_h * frac
            p.setPen(QPen(QColor("#26262e"), 1, Qt.DashLine))
            p.drawLine(QPointF(0, gy), QPointF(w, gy))

        p.setPen(QPen(QColor("#33333b"), 1))
        p.drawLine(QPointF(0, h - pad), QPointF(w, h - pad))

        n = self._max
        for i, (_, color) in enumerate(self._series):
            buf = self._buf[i]
            if len(buf) < 2:
                continue
            if len(buf) < n:
                step = w / (len(buf) - 1)
                start = 0.0
            else:
                step = w / (n - 1)
                start = w - (len(buf) - 1) * step

            pts = [(start + j * step, pad + plot_h * (1 - v / 100.0))
                   for j, v in enumerate(buf)]

            line = QPainterPath()
            line.moveTo(*pts[0])
            for px, py in pts[1:]:
                line.lineTo(px, py)

            # 线下渐变填充，避免大片空图表显得单薄
            area = QPainterPath(line)
            area.lineTo(pts[-1][0], h - pad)
            area.lineTo(pts[0][0], h - pad)
            area.closeSubpath()

            grad = QLinearGradient(0, pad, 0, h - pad)
            top = QColor(color)
            top.setAlpha(38)
            bot = QColor(color)
            bot.setAlpha(0)
            grad.setColorAt(0.0, top)
            grad.setColorAt(1.0, bot)

            p.setPen(Qt.NoPen)
            p.setBrush(QBrush(grad))
            p.drawPath(area)

            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(line)
        p.end()


# ============================ 进度条 ============================
class Bar(QWidget):
    def __init__(self, color=ACCENT, height=6, parent=None):
        super().__init__(parent)
        self._ratio = 0.0
        self._color = color
        self.setFixedHeight(height)

    def set_value(self, ratio):
        self._ratio = max(0.0, min(1.0, ratio or 0.0))
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        h = self.height()
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#3a3a42"))
        p.drawRoundedRect(QRectF(0, 0, self.width(), h), h / 2, h / 2)
        if self._ratio > 0:
            p.setBrush(QColor(self._color))
            p.drawRoundedRect(QRectF(0, 0, self.width() * self._ratio, h), h / 2, h / 2)
        p.end()


# ============================ 矢量图标 ============================
def icon(kind, color=TEXT2, size=20):
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    s = size
    u = s / 20.0

    def L(x1, y1, x2, y2):
        p.drawLine(QPointF(x1 * u, y1 * u), QPointF(x2 * u, y2 * u))

    if kind == "home":
        p.drawPolyline(QPolygonF([QPointF(3 * u, 9.5 * u), QPointF(10 * u, 3.5 * u),
                                  QPointF(17 * u, 9.5 * u)]))
        p.drawPolyline(QPolygonF([QPointF(5 * u, 9 * u), QPointF(5 * u, 16.5 * u),
                                  QPointF(15 * u, 16.5 * u), QPointF(15 * u, 9 * u)]))
    elif kind == "pulse":
        p.drawEllipse(QRectF(3 * u, 3 * u, 14 * u, 14 * u))
        p.drawPolyline(QPolygonF([QPointF(5.5 * u, 10 * u), QPointF(8 * u, 10 * u),
                                  QPointF(9.5 * u, 6.5 * u), QPointF(11.5 * u, 13.5 * u),
                                  QPointF(13 * u, 10 * u), QPointF(14.5 * u, 10 * u)]))
    elif kind == "power":
        p.drawArc(QRectF(4 * u, 4 * u, 12 * u, 12 * u), 60 * 16, 240 * 16)
        L(10, 2.5, 10, 9.5)
    elif kind == "list":
        for i, y in enumerate((6, 10, 14)):
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(4.5 * u, y * u), 1.1 * u, 1.1 * u)
            p.setBrush(Qt.NoBrush)
            L(8, y, 16.5, y)
    elif kind == "chip":
        p.drawRoundedRect(QRectF(5 * u, 5 * u, 10 * u, 10 * u), 1.5 * u, 1.5 * u)
        p.drawRect(QRectF(8 * u, 8 * u, 4 * u, 4 * u))
        for a in (7, 10, 13):
            L(a, 2.5, a, 5)
            L(a, 15, a, 17.5)
            L(2.5, a, 5, a)
            L(15, a, 17.5, a)
    elif kind == "gpu":
        p.drawRoundedRect(QRectF(2.5 * u, 5 * u, 15 * u, 10 * u), 1.5 * u, 1.5 * u)
        p.drawEllipse(QRectF(6 * u, 7.5 * u, 5 * u, 5 * u))
        L(14, 8.5, 16, 8.5)
        L(14, 11.5, 16, 11.5)
        L(7, 15, 7, 17.5)
    elif kind == "disk":
        p.drawRoundedRect(QRectF(2.5 * u, 6 * u, 15 * u, 8 * u), 2 * u, 2 * u)
        p.drawEllipse(QPointF(14.5 * u, 10 * u), 1.2 * u, 1.2 * u)
        L(5.5, 8.8, 10, 8.8)
    elif kind == "fan":
        p.drawEllipse(QRectF(3 * u, 3 * u, 14 * u, 14 * u))
        for ang in (0, 120, 240):
            a = math.radians(ang)
            p.drawLine(QPointF(10 * u, 10 * u),
                       QPointF((10 + 5.5 * math.cos(a)) * u, (10 + 5.5 * math.sin(a)) * u))
    elif kind == "shield":
        path = QPainterPath()
        path.moveTo(10 * u, 2.5 * u)
        path.lineTo(16.5 * u, 5 * u)
        path.lineTo(16.5 * u, 10 * u)
        path.cubicTo(16.5 * u, 14 * u, 13 * u, 16.5 * u, 10 * u, 17.5 * u)
        path.cubicTo(7 * u, 16.5 * u, 3.5 * u, 14 * u, 3.5 * u, 10 * u)
        path.lineTo(3.5 * u, 5 * u)
        path.closeSubpath()
        p.drawPath(path)
        p.drawPolyline(QPolygonF([QPointF(7 * u, 10 * u), QPointF(9.2 * u, 12.2 * u),
                                  QPointF(13 * u, 8 * u)]))
    elif kind == "clean":
        p.drawRoundedRect(QRectF(5 * u, 7 * u, 10 * u, 10 * u), 2 * u, 2 * u)
        L(10, 3, 10, 6.5)
        L(7.5, 4.8, 7.5, 6.5)
        L(12.5, 4.8, 12.5, 6.5)
    elif kind == "memory":
        p.drawRoundedRect(QRectF(2.5 * u, 7 * u, 15 * u, 7 * u), 1 * u, 1 * u)
        for a in (6, 9, 12, 15):
            L(a, 14, a, 17)
    elif kind == "process":
        p.drawRoundedRect(QRectF(3 * u, 3 * u, 14 * u, 14 * u), 2 * u, 2 * u)
        L(6.5, 8, 13.5, 8)
        L(6.5, 11, 13.5, 11)
        L(6.5, 14, 10.5, 14)
    elif kind == "gear":
        p.drawEllipse(QRectF(7 * u, 7 * u, 6 * u, 6 * u))
        for ang in range(0, 360, 45):
            a = math.radians(ang)
            p.drawLine(QPointF((10 + 5.2 * math.cos(a)) * u, (10 + 5.2 * math.sin(a)) * u),
                       QPointF((10 + 7.2 * math.cos(a)) * u, (10 + 7.2 * math.sin(a)) * u))
    elif kind == "logo":
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(0, 0, s, s), s * 0.28, s * 0.28)
        p.setBrush(QColor("#ffffff"))
        path = QPainterPath()
        path.moveTo(7 * u, 7 * u)
        path.lineTo(13 * u, 10 * u)
        path.lineTo(7 * u, 13 * u)
        path.closeSubpath()
        p.drawPath(path)
    else:
        p.drawRoundedRect(QRectF(3 * u, 3 * u, 14 * u, 14 * u), 3 * u, 3 * u)
        p.drawEllipse(QPointF(10 * u, 10 * u), 2 * u, 2 * u)
    p.end()
    return pm


def icon_label(kind, color=TEXT2, size=20):
    lb = QLabel()
    lb.setPixmap(icon(kind, color, size))
    lb.setFixedSize(size, size)
    lb.setScaledContents(True)
    return lb


# ============================ 应用图标 ============================
_LOGO_CACHE = {}


def app_logo(size=32):
    """应用图标位图（assets/logo.png）

    按 2 倍像素加载再标记 dpr，高分屏下不会糊。缺图时退回矢量 logo，
    保证任何情况下界面都不会出现空图标。
    """
    key = int(size)
    pm = _LOGO_CACHE.get(key)
    if pm is not None:
        return pm

    try:
        from core.util import asset_path
        path = asset_path("logo.png")
    except Exception:
        path = ""

    if path:
        src = QPixmap(path)
        if not src.isNull():
            # 源图 256，2 倍像素最多取到 512 就没意义了
            ratio = 2 if size * 2 <= 256 else 1
            pm = src.scaled(size * ratio, size * ratio,
                            Qt.KeepAspectRatio, Qt.SmoothTransformation)
            pm.setDevicePixelRatio(ratio)
            _LOGO_CACHE[key] = pm
            return pm

    pm = icon("logo", ACCENT, size)
    _LOGO_CACHE[key] = pm
    return pm


# ============================ 通用小部件 ============================
def card(parent=None):
    f = QFrame(parent)
    f.setObjectName("card")
    return f


def label(text, name=None, color=None, size=None, bold=False):
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    style = []
    if color:
        style.append(f"color:{color};")
    if size:
        style.append(f"font-size:{size}px;")
    if bold:
        style.append("font-weight:600;")
    if style:
        lb.setStyleSheet("".join(style))
    return lb


def pill(text, color, bg):
    lb = QLabel(text)
    lb.setStyleSheet(
        f"color:{color};background:{bg};border:1px solid {color};"
        "border-radius:3px;padding:3px 10px;font-size:11px;"
    )
    return lb


def vbox(widget, margins=(0, 0, 0, 0), spacing=0):
    lay = QVBoxLayout(widget)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay


def hbox(widget, margins=(0, 0, 0, 0), spacing=0):
    lay = QHBoxLayout(widget)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return lay


def hr(color=BORDER):
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background:{color};border:none;")
    return f


def temp_color(v):
    if v is None:
        return TEXT3
    if v >= 85:
        return RED
    if v >= 70:
        return ORANGE
    return ACCENT


def load_color(v):
    if v is None:
        return TEXT3
    if v >= 85:
        return RED
    if v >= 65:
        return ORANGE
    return GREEN
