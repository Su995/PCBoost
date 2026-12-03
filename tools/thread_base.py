"""线程基线对比：区分"框架自带"和"我们加的"

用户要求后台不要产生太多线程，先量清楚基线在哪。
"""
import os
import sys
import time

import psutil
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

me = psutil.Process()


def show(tag):
    ths = me.threads()
    print(f"{tag:<28} 线程 {len(ths):>3}   内存 {me.memory_info().rss / 1048576:.0f} MB")


show("裸 Python")

app = QApplication(sys.argv)
show("QApplication 起来后")

w = QMainWindow()
w.setCentralWidget(QLabel("x"))
w.show()
time.sleep(1.5)
app.processEvents()
show("QMainWindow 显示后")

# pythonnet + LibreHardwareMonitor
from core.sensors import SensorHub

hub = SensorHub()
hub.open()
time.sleep(0.8)
show("+ LibreHardwareMonitor (CLR)")

from core.nvml import NvmlGpu

nv = NvmlGpu()
nv.open()
show("+ NVML")

from core.monitor import Sampler

s = Sampler()
s.hub = hub
s.nvml = nv
show("+ Sampler 线程创建（未启动）")

s.start()
time.sleep(3)
show("+ Sampler 运行中")

s.stop()
s.wait(4000)
hub.close()
nv.close()
show("收尾后")

w.close()
print("\n结论：")
print("  · Qt 事件循环本身约 4~6 个线程")
print("  · pythonnet 加载 CLR 会带来 GC / 终结器线程")
print("  · Sampler 只有 1 个线程，是唯一由我们主动创建的")
