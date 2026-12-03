"""PCBoost —— 本机自用的性能监控与优化工具"""
import os
import sys
import traceback


# ---- 崩溃日志：windowed 模式没有控制台，异常必须落到文件 ----
def _base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _log(msg):
    try:
        with open(os.path.join(_base_dir(), "crash.log"), "a", encoding="utf-8") as f:
            f.write(msg.rstrip() + "\n")
    except Exception:
        pass


sys.excepthook = lambda t, v, tb: _log("".join(traceback.format_exception(t, v, tb)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import psutil
from PySide6.QtCore import QEvent, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMenu,
                               QMessageBox, QPushButton, QSizeGrip, QStackedWidget,
                               QSystemTrayIcon, QVBoxLayout, QWidget)

import theme as T
from core import cleaner
from core.monitor import Sampler
from core.tasks import Worker
from core.util import fmt_bytes, is_admin
from ui.page_hardware import HardwarePage
from ui.page_home import HomePage
from ui.page_process import ProcessPage
from ui.page_services import ServicesPage
from ui.page_startup import StartupPage
from ui.mini_window import MiniWindow
from ui.widgets import app_logo, icon

NAV = [
    ("硬件监控", "chip"),
    ("首页", "home"),
    ("进程调优", "pulse"),
    ("开机启动", "power"),
    ("服务管理", "list"),
]


# ============================ 侧边栏 ============================
class NavItem(QWidget):
    clicked = Signal(int)

    def __init__(self, index, text, kind, parent=None):
        super().__init__(parent)
        self._index = index
        self._kind = kind
        self._active = False
        self.setFixedHeight(64)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_StyledBackground, True)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 10, 0, 8)
        lay.setSpacing(5)
        self.ico = QLabel()
        self.ico.setAlignment(Qt.AlignCenter)
        self.ico.setFixedHeight(22)
        lay.addWidget(self.ico)
        self.txt = QLabel(text)
        self.txt.setAlignment(Qt.AlignCenter)
        self.txt.setObjectName("navItem")
        lay.addWidget(self.txt)
        self.set_active(False)

    def set_active(self, on):
        self._active = on
        color = T.BLUE_L if on else T.TEXT2
        self.ico.setPixmap(icon(self._kind, color, 20))
        self.txt.setObjectName("navItemActive" if on else "navItem")
        self.txt.setStyleSheet(
            f"color:{T.BLUE_L if on else T.TEXT2};font-size:12px;")
        # 左侧竖条放在整项上，活动状态一眼可见
        self.setStyleSheet(
            f"background:{'#1b1e24' if on else 'transparent'};"
            f"border-left:3px solid {T.ACCENT if on else 'transparent'};")

    def enterEvent(self, _):
        if not self._active:
            self.setStyleSheet("background:#16161a;border-left:3px solid transparent;")

    def leaveEvent(self, _):
        if not self._active:
            self.setStyleSheet("background:transparent;border-left:3px solid transparent;")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self._index)


class Sidebar(QWidget):
    switched = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(108)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 14, 0, 12)
        lay.setSpacing(0)

        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(app_logo(36))
        lay.addWidget(logo)

        brand = QLabel("性能优化")
        brand.setAlignment(Qt.AlignCenter)
        brand.setStyleSheet(f"color:{T.TEXT};font-size:12px;padding:6px 0 14px 0;")
        lay.addWidget(brand)

        self.items = []
        for i, (text, kind) in enumerate(NAV):
            it = NavItem(i, text, kind)
            it.clicked.connect(self.switched.emit)
            lay.addWidget(it)
            self.items.append(it)
        lay.addStretch(1)

        ver = QLabel("v1.0.0 · 本地运行")
        ver.setAlignment(Qt.AlignCenter)
        ver.setStyleSheet(
            f"color:{T.TEXT3};font-size:10px;"
            f"border-top:1px solid {T.BORDER};padding-top:10px;")
        lay.addWidget(ver)

        self.set_active(0)

    def set_active(self, idx):
        for i, it in enumerate(self.items):
            it.set_active(i == idx)


# ============================ 标题栏 ============================
class TitleBar(QWidget):
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self._win = window
        self._drag = None
        self.setObjectName("titlebar")
        self.setFixedHeight(40)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addStretch(1)

        self.tip = QLabel("")
        self.tip.setStyleSheet(f"color:{T.TEXT3};font-size:11px;padding-right:12px;")
        lay.addWidget(self.tip)

        for text, slot, name, tip in (
                ("◱", self._win.toggle_float, "winBtn", "缩小成温度浮窗"),
                ("—", self._min, "winBtn", "最小化"),
                ("□", self._max, "winBtn", "最大化"),
                ("✕", self._close, "winClose", "隐藏到托盘")):
            b = QPushButton(text)
            b.setObjectName(name)
            b.setFixedSize(44, 40)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            lay.addWidget(b)

    def _min(self):
        self._win.showMinimized()

    def _max(self):
        if self._win.isMaximized():
            self._win.showNormal()
        else:
            self._win.showMaximized()

    def _close(self):
        self._win.hide_to_tray()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag = e.globalPosition().toPoint() - self._win.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self._drag is not None and e.buttons() & Qt.LeftButton:
            if self._win.isMaximized():
                self._win.showNormal()
                self._drag = QPoint(self._win.width() // 2, 20)
            self._win.move(e.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, _):
        self._drag = None

    def mouseDoubleClickEvent(self, _):
        self._max()


# ============================ 主窗口 ============================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setObjectName("root")
        self.setWindowTitle("PCBoost 性能优化")
        self.resize(1180, 730)
        self.setMinimumSize(1040, 660)

        self._last = {}
        self._workers = []
        self._scanning = False
        # 浮窗只负责显示，采样仍由主窗口的 Sampler 统一提供
        self.mini = MiniWindow(self)
        self.mini.restore.connect(self._restore)
        self.mini.quit_requested.connect(self._quit)
        self._build()

        self.sampler = Sampler(self)
        self.sampler.sampled.connect(self._on_sample)
        self.sampler.sensor_ready.connect(self._on_sensor_ready)
        self.sampler.start()

        QTimer.singleShot(900, self._auto_scan)

    # ------------------------------------------------------------------
    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.switched.connect(self.switch_page)
        root.addWidget(self.sidebar)

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)

        self.titlebar = TitleBar(self)
        cl.addWidget(self.titlebar)

        self.stack = QStackedWidget()
        self.pages = []

        self.p_hw = HardwarePage()
        self.p_home = HomePage()
        self.p_proc = ProcessPage()
        self.p_start = StartupPage()
        self.p_svc = ServicesPage()

        for p in (self.p_hw, self.p_home, self.p_proc, self.p_start, self.p_svc):
            self.stack.addWidget(p)
            self.pages.append(p)

        cl.addWidget(self.stack, 1)
        root.addWidget(content, 1)

        # 信号
        self.p_hw.request_driver.connect(self.install_driver)
        self.p_home.request_clean.connect(self.start_clean)
        self.p_home.request_memopt.connect(self.trim_memory)
        self.p_home.goto_process.connect(lambda: self.switch_page(2))
        self.p_home.kill_process.connect(self.kill_process)
        self.p_proc.kill_process.connect(self.kill_process)
        self.p_proc.request_optimize.connect(self.trim_memory)
        for p in (self.p_start, self.p_svc):
            p.toast.connect(self.toast)

        self.grip = QSizeGrip(self)
        self.grip.setFixedSize(16, 16)

        # 悬浮提示
        self.toast_label = QLabel("", self)
        self.toast_label.setStyleSheet(
            f"background:#2a2a32;color:{T.TEXT};border:1px solid {T.BORDER};"
            "border-radius:5px;padding:8px 18px;font-size:12px;")
        self.toast_label.hide()
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast_label.hide)

        self._setup_tray()
        self.switch_page(0)

    # ------------------------------------------------------------------
    def _setup_tray(self):
        pm = app_logo(32)
        self.tray = QSystemTrayIcon(QIcon(pm), self)
        self.tray.setToolTip("PCBoost 性能优化")
        menu = QMenu()
        act_show = QAction("显示主界面", self)
        act_show.triggered.connect(self._restore)
        self.act_float = QAction("温度浮窗", self)
        self.act_float.setCheckable(True)
        self.act_float.triggered.connect(self.toggle_float)
        act_quit = QAction("退出", self)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_show)
        menu.addAction(self.act_float)
        menu.addSeparator()
        menu.addAction(act_quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda r: self._restore() if r == QSystemTrayIcon.DoubleClick else None)
        self.tray.show()

    # ---------- 温度浮窗 ----------
    def toggle_float(self, checked=None):
        """checked=None 表示反转；托盘菜单会传入目标状态"""
        show = (not self.mini.isVisible()) if checked is None else bool(checked)
        if show == self.mini.isVisible():
            self._sync_tray_action()
            return
        if show:
            if self._last:
                self.mini.set_data(self._last)
            self.mini.show()
            self.mini.raise_()
            self.mini.activateWindow()
            self.hide()
        else:
            self._restore()
        self._sync_sampler()
        self._sync_tray_action()

    def _restore_from_float(self):
        self._restore()

    def _sync_tray_action(self):
        if hasattr(self, "act_float"):
            self.act_float.setChecked(self.mini.isVisible())

    def _sync_sampler(self):
        """采样频率只由主窗口可见性 + 浮窗状态决定，避免各处互相覆盖"""
        if not hasattr(self, "sampler"):
            return
        floating = self.mini.isVisible()
        self.sampler.set_float_mode(floating)
        self.sampler.set_active(self.isVisible() and not self.isMinimized())
        self.sampler.set_need_sensors(floating or self.stack.currentIndex() <= 1)

    def _restore(self):
        if self.mini.isVisible():
            self.mini.hide()
            self.mini.save_position()
            self._sync_tray_action()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self._sync_sampler()

    def _quit(self):
        try:
            self.sampler.stop()
            self.sampler.wait(1500)
        except Exception:
            pass
        if self.mini.isVisible():
            self.mini.hide()
            self.mini.save_position()
        self.tray.hide()
        QApplication.quit()

    def hide_to_tray(self):
        if self.mini.isVisible():
            self.mini.hide()
            self.mini.save_position()
            self._sync_tray_action()
        self.hide()
        self.tray.showMessage("PCBoost", "已最小化到托盘，双击图标可恢复",
                              QSystemTrayIcon.Information, 2500)

    def closeEvent(self, e):
        self._quit()

    def showEvent(self, e):
        super().showEvent(e)
        self._sync_sampler()

    def hideEvent(self, e):
        super().hideEvent(e)
        self._sync_sampler()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange:
            self._sync_sampler()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "grip"):
            self.grip.move(self.width() - 18, self.height() - 18)

    def switch_page(self, idx):
        self.stack.setCurrentIndex(idx)
        self.sidebar.set_active(idx)
        # 只有硬件监控页和首页会显示温度/硬盘，其余页面不必付传感器的开销
        self._sync_sampler()
        page = self.pages[idx]
        if self._last and hasattr(page, "on_sample"):
            page.on_sample(self._last)

    # ------------------------------------------------------------------
    def _on_sample(self, data):
        self._last = data
        page = self.stack.currentWidget()
        if hasattr(page, "on_sample"):
            page.on_sample(data)
        if self.mini.isVisible():
            self.mini.set_data(data)

    def _on_sensor_ready(self, ok, err):
        if not ok and err:
            self.toast(f"传感器未就绪：{err}")

    # ------------------------------------------------------------------
    def toast(self, msg, ms=2600):
        self.toast_label.setText(msg)
        self.toast_label.adjustSize()
        w = self.toast_label.width()
        self.toast_label.move((self.width() - w) // 2, self.height() - 70)
        self.toast_label.show()
        self.toast_label.raise_()
        self._toast_timer.start(ms)

    # ------------------------------------------------------------------
    def _spawn(self, fn, on_done, on_fail=None):
        """统一托管后台线程，避免 QThread 被覆盖后仍在运行时析构"""
        w = Worker(fn)
        w.done.connect(on_done)
        w.failed.connect(on_fail or (lambda e: self.toast(f"操作失败：{e}")))
        w.finished.connect(lambda: self._workers.remove(w) if w in self._workers else None)
        self._workers.append(w)
        w.start()
        return w

    def _auto_scan(self):
        self._run_scan(silent=True)

    def start_clean(self):
        self._run_scan(silent=False)

    def _run_scan(self, silent):
        if self._scanning:
            return
        self._scanning = True
        self.p_home.set_scanning(True)
        if not silent:
            self.p_home.set_optimizing(True)
        self.toast("正在扫描系统垃圾…")
        self._spawn(cleaner.scan, lambda items: self._on_scanned(items, silent),
                    lambda e: (self._end_scan(), self.p_home.set_optimizing(False),
                               self.toast(f"扫描失败：{e}")))

    def _end_scan(self):
        self._scanning = False
        self.p_home.set_scanning(False)

    def _on_scanned(self, items, silent):
        self.p_home.set_junk(items, scanning=False)
        self._end_scan()
        total = sum(i["size"] for i in items)
        if silent:
            if total:
                self.toast(f"发现 {fmt_bytes(total)} 可清理垃圾")
            return
        if not total:
            self.toast("系统很干净，没有可清理的内容")
            return
        detail = "\n".join(f"· {i['name']}：{fmt_bytes(i['size'])}（{i['count']} 项）"
                           for i in items)
        box = QMessageBox(self)
        box.setWindowTitle("确认清理")
        box.setText(f"共发现 {fmt_bytes(total)} 可清理内容：\n\n{detail}\n\n"
                    "只会删除临时文件与缓存，不会动你的个人文档。")
        box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        box.button(QMessageBox.Ok).setText("立即清理")
        box.button(QMessageBox.Cancel).setText("取消")
        if box.exec() != QMessageBox.Ok:
            return

        self.toast("正在清理…")
        self.p_home.set_optimizing(True)
        self._spawn(lambda: cleaner.clean(items), self._on_cleaned,
                    lambda e: (self.p_home.set_optimizing(False),
                               self.toast(f"清理失败：{e}")))

    def _on_cleaned(self, result):
        self.p_home.set_optimizing(False)
        freed, failed = result
        msg = f"已释放 {fmt_bytes(freed)}"
        if failed:
            msg += f"，{failed} 项被占用已跳过"
        self.toast(msg)
        QTimer.singleShot(600, lambda: self._run_scan(silent=True))

    def trim_memory(self):
        self.toast("正在整理内存…")
        self.p_home.set_mem_busy(True)
        self.p_proc.set_busy(True)

        def done(r):
            self.p_home.set_mem_busy(False)
            self.p_proc.set_busy(False)
            self.toast(f"已整理 {r[0]} 个空闲进程，工作集减少 {fmt_bytes(r[1])}")

        def fail(e):
            self.p_home.set_mem_busy(False)
            self.p_proc.set_busy(False)
            self.toast(f"整理失败：{e}")

        self._spawn(cleaner.trim_working_sets, done, fail)

    def kill_process(self, pid, name):
        try:
            p = psutil.Process(pid)
            p.terminate()
            try:
                p.wait(timeout=2)
            except psutil.TimeoutExpired:
                p.kill()
            self.toast(f"已结束 {name}")
            self.sampler.log_action(name, "进程管理已结束")
        except psutil.NoSuchProcess:
            self.toast(f"{name} 已不存在")
        except psutil.AccessDenied:
            self.toast(f"权限不足，无法结束 {name}")
        except Exception as e:
            self.toast(f"结束失败：{e}")

    def install_driver(self):
        if not is_admin():
            QMessageBox.warning(self, "需要管理员权限",
                                "安装传感器驱动需要以管理员身份运行本程序。\n"
                                "请右键程序 → 以管理员身份运行。")
            return
        box = QMessageBox(self)
        box.setWindowTitle("安装传感器驱动")
        box.setText("将安装 PawnIO 签名驱动（开源，来自 winget 官方源）。\n\n"
                    "它是 LibreHardwareMonitor 读取 CPU 温度、主板温度、\n"
                    "机箱风扇转速所必需的组件，安装后无需重启。\n\n是否继续？")
        box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        box.button(QMessageBox.Ok).setText("开始安装")
        box.button(QMessageBox.Cancel).setText("取消")
        if box.exec() != QMessageBox.Ok:
            return

        self.toast("正在安装驱动，请稍候…")
        from core.sensors import SensorHub
        self._spawn(SensorHub.install_driver, self._on_driver)

    def _on_driver(self, result):
        ok, msg = result
        self.toast(msg if ok else f"安装失败：{msg}")
        if ok:
            self.sampler.request_reopen()
            QTimer.singleShot(1500, lambda: self.toast("驱动已就绪，正在读取传感器…"))


def probe():
    """打包自检：不开窗口，检查关键依赖是否随包正确落地"""
    out = os.path.join(_base_dir(), "probe.txt")
    try:
        open(out, "w", encoding="utf-8").close()
    except Exception:
        pass

    def w(s):
        try:
            with open(out, "a", encoding="utf-8") as f:
                f.write(str(s) + "\n")
        except Exception:
            pass

    from core.util import lhm_dir
    w(f"frozen = {getattr(sys, 'frozen', False)}")
    w(f"MEIPASS = {getattr(sys, '_MEIPASS', '-')}")
    d = lhm_dir()
    w(f"LHM dir = {d}  存在={os.path.isdir(d)}")
    if os.path.isdir(d):
        dlls = [f for f in sorted(os.listdir(d)) if f.lower().endswith(".dll")]
        w(f"   dll 数量 = {len(dlls)}")
        w("   " + ", ".join(dlls[:8]))
    try:
        from core.sensors import SensorHub
        hub = SensorHub()
        ok = hub.open()
        w(f"SensorHub.open() = {ok}  err={hub.error}")
        if ok:
            s = hub.read()
            for k in ("cpu_name", "gpu_name", "cpu_temp", "cpu_load",
                      "gpu_temp", "gpu_fan", "fans", "disks"):
                w(f"{k} = {s.get(k)}")
            hub.close()
    except Exception:
        w("传感器异常:\n" + traceback.format_exc())
    w("done")
    return 0


def main():
    if "--probe" in sys.argv:
        sys.exit(probe())
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setApplicationName("PCBoost")
    app.setFont(QFont("Microsoft YaHei UI", 9))
    app.setStyleSheet(T.QSS)

    # 任务栏 / Alt-Tab 用多尺寸 ico，Windows 会自己挑最合适的一档
    try:
        from core.util import asset_path
        ico = asset_path("icon.ico")
        if ico:
            app.setWindowIcon(QIcon(ico))
    except Exception:
        pass

    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        _log("启动失败:\n" + traceback.format_exc())
        raise
