"""忙碌按钮动画自检：只切换按钮状态截图，不真正执行优化动作"""
import os
import sys
import time

os.environ.pop("QT_QPA_PLATFORM", None)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PySide6.QtGui import QFont                        # noqa: E402
from PySide6.QtWidgets import QApplication              # noqa: E402

import theme as T                                       # noqa: E402
from main import MainWindow                             # noqa: E402

OUT = os.path.join(ROOT, "tools", "shots")
os.makedirs(OUT, exist_ok=True)

app = QApplication(sys.argv)
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(T.QSS)

win = MainWindow()
win.move(-5000, -5000)
win.show()

checks = []


def check(name, ok):
    checks.append(ok)
    print(("PASS " if ok else "FAIL ") + name)


def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


# 首页：立即优化 + 一键优化
win.switch_page(1)
pump(0.5)
win.p_home.set_optimizing(True)
win.p_home.set_mem_busy(True)
pump(0.3)
check("首页两个按钮进入忙碌态", win.p_home.opt_btn.is_busy()
      and win.p_home.mem_btn.is_busy())
win.grab().save(os.path.join(OUT, "anim_home.png"))
win.p_home.set_optimizing(False)
win.p_home.set_mem_busy(False)
check("首页按钮能复原", not win.p_home.opt_btn.is_busy()
      and win.p_home.opt_btn.text() == "立即优化"
      and not win.p_home.mem_btn.is_busy())

# 进程页
win.switch_page(2)
pump(0.2)
win.p_proc.set_busy(True)
pump(0.2)
check("进程按钮进入忙碌态", win.p_proc.btn.is_busy())
win.grab().save(os.path.join(OUT, "anim_process.png"))
win.p_proc.set_busy(False)
check("进程按钮能复原", not win.p_proc.btn.is_busy()
      and win.p_proc.btn.text() == "整理空闲进程")

# 启动页（不点真实动作，只切状态）
win.switch_page(3)
pump(0.2)
win.p_start.opt_btn.set_busy(True, "优化中…")
pump(0.2)
check("启动按钮进入忙碌态", win.p_start.opt_btn.is_busy())
win.grab().save(os.path.join(OUT, "anim_startup.png"))
win.p_start.opt_btn.set_busy(False)
check("启动按钮能复原", not win.p_start.opt_btn.is_busy()
      and win.p_start.opt_btn.text() == "禁用建议项")

win.sampler.stop()
win.sampler.wait(5000)
for w in list(win._workers):
    if w.isRunning():
        w.wait(30000)
print("done", f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
