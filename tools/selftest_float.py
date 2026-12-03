"""温度浮窗自检：不弹到屏幕上，验证显隐、数据转发和采样状态切换"""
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
win.switch_page(2)          # 故意停在不需要传感器的页面，验证浮窗会强制打开传感器

for _ in range(100):        # 约 2 秒，等第一批采样
    app.processEvents()
    time.sleep(0.02)

checks = []


def check(name, ok, extra=""):
    checks.append(ok)
    print(("PASS " if ok else "FAIL ") + name + ("  " + extra if extra else ""))


# 初始状态：进程页不需要传感器
check("进程页不开传感器", not win.sampler._need_sensors)
check("托盘菜单未勾选", not win.act_float.isChecked())

# 切到浮窗
win.toggle_float(True)
for _ in range(30):
    app.processEvents()
    time.sleep(0.02)

check("浮窗可见", win.mini.isVisible())
check("主界面隐藏", not win.isVisible())
check("浮窗强制开传感器", win.sampler._need_sensors)
check("浮窗进入高频采样", win.sampler._float)
check("主界面隐藏时降频", not win.sampler._active)
check("托盘菜单已勾选", win.act_float.isChecked())

# 数据转发：直接喂一组可辨识的值
fake = {"cpu_temp": 72.4, "gpu_temp": 81.6, "cpu": 33.0, "gpu": 67.0,
        "sensor_ok": True, "mem_percent": 50}
win._on_sample(fake)
check("采样数据转发到浮窗", win.mini._data.get("cpu_temp") == 72.4
      and win.mini._data.get("gpu_temp") == 81.6)
win.mini.grab().save(os.path.join(OUT, "float.png"))
print("saved", os.path.join(OUT, "float.png"))

# 托盘反向操作
win.act_float.trigger()
for _ in range(20):
    app.processEvents()
    time.sleep(0.02)
check("托盘菜单可还原", not win.mini.isVisible() and win.isVisible())
check("还原后退出浮窗采样", not win.sampler._float and not win.sampler._need_sensors)

# 标题栏按钮的无参切换路径
win.toggle_float()
for _ in range(20):
    app.processEvents()
    time.sleep(0.02)
check("无参切换能打开", win.mini.isVisible() and win.sampler._float)
win.mini.restore.emit()
for _ in range(20):
    app.processEvents()
    time.sleep(0.02)
check("浮窗双击信号能还原", not win.mini.isVisible() and win.isVisible())

win.sampler.stop()
win.sampler.wait(5000)
for w in list(win._workers):
    if w.isRunning():
        w.wait(30000)
print("done", f"{sum(checks)}/{len(checks)} passed")
sys.exit(0 if all(checks) else 1)
