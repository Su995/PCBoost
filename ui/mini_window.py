"""温度浮窗：置顶小窗，随时看 CPU / 显卡温度

- 无边框、圆角、半透明，默认贴在屏幕右下角
- 鼠标拖动位置，双击恢复主界面，右键有菜单（置顶开关 / 退出）
- 位置记在 data/mini_pos.json，下次打开还在原处
- 只显示数据，不持有采样线程；数据由 MainWindow 转发过来
"""
import json
import os

from PySide6.QtCore import QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import theme as T
from core.util import app_data_dir
from ui.widgets import temp_color

W, H = 210, 142


class MiniWindow(QWidget):
    restore = Signal()          # 请求恢复主界面
    quit_requested = Signal()   # 从浮窗退出程序

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(W, H)
        self.setWindowTitle("PCBoost 温度浮窗")
        self.setCursor(Qt.PointingHandCursor)

        self._drag = None
        self._pinned = True
        self._close_hover = False
        self._data = {}
        self._pos_file = os.path.join(app_data_dir(), "mini_pos.json")

        self._restore_pos()

    # ---------- 位置 ----------
    def _close_rect(self):
        return QRectF(W - 26, 6, 20, 20)

    def _restore_pos(self):
        """恢复到上次位置；位置已不在任何屏幕内则回到右下角"""
        try:
            with open(self._pos_file, encoding="utf-8") as f:
                p = json.load(f)
            x, y = int(p["x"]), int(p["y"])
            for screen in QApplication.screens():
                if screen.availableGeometry().contains(QPoint(x, y)):
                    self.move(x, y)
                    return
        except Exception:
            pass
        g = QApplication.primaryScreen().availableGeometry()
        self.move(g.right() - W - 24, g.bottom() - H - 24)

    def _save_pos(self):
        try:
            with open(self._pos_file, "w", encoding="utf-8") as f:
                json.dump({"x": self.x(), "y": self.y()}, f)
        except Exception:
            pass

    def save_position(self):
        """主窗口恢复/退出时调用，不触发 closeEvent（否则会反过来唤出主界面）"""
        self._save_pos()

    # ---------- 数据 ----------
    def set_data(self, d):
        self._data = d or {}
        self.update()

    # ---------- 绘制 ----------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        # 圆角卡片
        p.setPen(QPen(QColor("#45454f"), 1))
        p.setBrush(QColor("#1b1b22"))
        p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)

        # 标题行
        f = QFont("Microsoft YaHei UI", 9)
        p.setFont(f)
        p.setPen(QColor(T.TEXT3))
        p.drawText(QRectF(14, 6, 80, 20), Qt.AlignLeft | Qt.AlignVCenter, "PCBoost")

        # 状态灯：传感器就绪为绿，否则灰
        ok = bool(self._data.get("sensor_ok"))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(T.GREEN if ok else T.TEXT3))
        p.drawEllipse(QRectF(69, 13, 6, 6))

        # 右上角关闭
        cr = self._close_rect()
        p.setBrush(QColor("#3a3a44") if self._close_hover else QColor("#2b2b33"))
        p.drawRoundedRect(cr, 5, 5)
        p.setPen(QColor(T.TEXT if self._close_hover else T.TEXT2))
        f2 = QFont("Segoe UI", 10)
        p.setFont(f2)
        p.drawText(cr, Qt.AlignCenter, "×")

        # 分隔线
        p.setPen(QColor("#2e2e37"))
        p.drawLine(12, 30, W - 12, 30)

        # 两行温度
        self._temp_row(p, 34, "CPU", self._data.get("cpu_temp"))
        self._temp_row(p, 70, "显卡", self._data.get("gpu_temp"))

        # 底部负载
        cpu = self._data.get("cpu")
        gpu = self._data.get("gpu")
        txt = []
        if cpu is not None:
            txt.append(f"CPU {cpu:.0f}%")
        if gpu is not None:
            txt.append(f"GPU {gpu:.0f}%")
        p.setPen(QColor(T.TEXT3))
        p.setFont(QFont("Microsoft YaHei UI", 9))
        p.drawText(QRectF(14, 106, W - 28, 18), Qt.AlignLeft | Qt.AlignVCenter,
                   "  ·  ".join(txt) if txt else "等待采样…")

        # 双击提示单独一行，避免和负载文字挤在一起
        p.setPen(QColor("#4a4a55"))
        p.setFont(QFont("Microsoft YaHei UI", 8))
        p.drawText(QRectF(14, 123, W - 28, 15), Qt.AlignRight | Qt.AlignVCenter,
                   "双击还原")

        p.end()

    def _temp_row(self, p, y, label, value):
        p.setPen(QColor(T.TEXT2))
        p.setFont(QFont("Microsoft YaHei UI", 10))
        p.drawText(QRectF(14, y, 46, 34), Qt.AlignLeft | Qt.AlignVCenter, label)

        text = "--" if value is None else f"{value:.0f}°"
        p.setPen(QColor(temp_color(value)))
        f = QFont("Segoe UI", 22)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRectF(58, y - 2, W - 72, 36), Qt.AlignRight | Qt.AlignVCenter, text)

    # ---------- 交互 ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            if self._close_rect().contains(e.position()):
                self.restore.emit()
                return
            self._drag = e.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            self.move(e.globalPosition().toPoint() - self._drag)
            return
        hover = self._close_rect().contains(e.position())
        if hover != self._close_hover:
            self._close_hover = hover
            self.update()

    def mouseReleaseEvent(self, e):
        if self._drag is not None:
            self._drag = None
            self._save_pos()
        if self._close_rect().contains(e.position()) and self._close_hover:
            self._close_hover = False
            self.update()

    def mouseDoubleClickEvent(self, e):
        if not self._close_rect().contains(e.position()):
            self.restore.emit()

    def leaveEvent(self, _):
        if self._close_hover:
            self._close_hover = False
            self.update()

    def contextMenuEvent(self, e):
        menu = QMenu(self)
        a_restore = QAction("恢复主界面", self)
        a_restore.triggered.connect(self.restore.emit)
        a_pin = QAction("取消置顶" if self._pinned else "保持置顶", self)
        a_pin.triggered.connect(self._toggle_pin)
        a_quit = QAction("退出 PCBoost", self)
        a_quit.triggered.connect(self.quit_requested.emit)
        menu.addAction(a_restore)
        menu.addSeparator()
        menu.addAction(a_pin)
        menu.addAction(a_quit)
        menu.exec(e.globalPos())

    def _toggle_pin(self):
        self._pinned = not self._pinned
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self._pinned:
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def closeEvent(self, e):
        # 浮窗被系统关闭时回主界面，而不是让程序只剩一个托盘图标
        self._save_pos()
        self.restore.emit()
        e.accept()
