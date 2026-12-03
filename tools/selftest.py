"""离屏自检：启动窗口、逐页截图，用于验证渲染"""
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
win.resize(1180, 730)
win.move(-5000, -5000)
win.show()

print("等待采样与扫描…")
deadline = time.time() + 24
while time.time() < deadline:
    app.processEvents()
    time.sleep(0.02)

names = ["硬件监控", "首页", "进程调优", "开机启动", "服务管理"]
for i, name in enumerate(names):
    win.switch_page(i)
    for _ in range(40):
        app.processEvents()
        time.sleep(0.02)
    path = os.path.join(OUT, f"{i}_{name}.png")
    win.grab().save(path)
    print("saved", path)

w = getattr(win, "_worker", None)
if w is not None and w.isRunning():
    w.wait(30000)
win.sampler.stop()
win.sampler.wait(5000)
print("done")
