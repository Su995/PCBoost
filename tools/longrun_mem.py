"""长时间运行内存观察：停在进程调优页，检查是否有泄漏

用法：python tools/longrun_mem.py [秒数]   默认 600 秒
只读取本进程 RSS，不启动任何服务、不清理任何文件。
"""
import gc
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import psutil                                      # noqa: E402
from PySide6.QtGui import QFont                    # noqa: E402
from PySide6.QtWidgets import QApplication          # noqa: E402

import theme as T                                   # noqa: E402
from main import MainWindow                         # noqa: E402

SECONDS = int(sys.argv[1]) if len(sys.argv) > 1 else 600
app = QApplication(sys.argv)
app.setFont(QFont("Microsoft YaHei UI", 9))
app.setStyleSheet(T.QSS)

win = MainWindow()
win.move(-5000, -5000)
win.show()
win.switch_page(2)          # 进程调优页

me = psutil.Process()
t0 = time.time()
samples = []


def mb(n):
    return n / 1024 / 1024


while time.time() - t0 < SECONDS:
    app.processEvents()
    rss = me.memory_info().rss
    samples.append((time.time() - t0, rss))
    # 顺带记录内部缓冲区长度，确认它们都是有界的
    time.sleep(2)

win.sampler.stop()
win.sampler.wait(5000)
for w in list(win._workers):
    if w.isRunning():
        w.wait(30000)
gc.collect()
end = me.memory_info().rss

first = samples[0][1]
peak = max(rss for _, rss in samples)
last = samples[-1][1]
print(f"运行 {SECONDS} 秒，采样 {len(samples)} 次")
print(f"起始 RSS   {mb(first):.1f} MB")
print(f"峰值 RSS   {mb(peak):.1f} MB")
print(f"结束 RSS   {mb(last):.1f} MB（gc 后 {mb(end):.1f} MB）")
print(f"净变化     {mb(end - first):+.1f} MB")
print(f"曲线缓冲   {len(win.p_proc.chart._buf[0])} 点（上限 120）")
print(f"日志缓冲   {len(win.sampler._log)} 条（上限 300）")
print(f"历史缓冲   {len(win.sampler._hist)} 点（上限 120）")
print(f"日志表行数 {win.p_proc.table.rowCount()} 行")
