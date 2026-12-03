"""性能剖析：拆解一次采样的耗时，找出真正的开销"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import psutil

from core.sensors import SensorHub


def bench(label, fn, n=5):
    fn()  # 预热
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000)
    print(f"{label:<28} 平均 {sum(ts)/len(ts):7.1f} ms   最大 {max(ts):7.1f} ms")
    return sum(ts) / len(ts)


print("=== 单次采样耗时拆解 ===")

hub = SensorHub()
ok = hub.open()
print(f"SensorHub.open() = {ok}")
if not ok:
    sys.exit(1)

t_sensor = bench("hub.read() 全部硬件 Update", hub.read)

# 只更新 CPU+GPU，跳过存储/主板（SMART 查询很慢）
def read_fast():
    for hw in hub._computer.Hardware:
        try:
            t = str(hw.HardwareType)
            if t.startswith("Gpu") or t == "Cpu":
                hw.Update()
        except Exception:
            pass


t_fast = bench("仅 CPU/GPU Update", read_fast)

psutil.cpu_percent(interval=None)
psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"])  # 预热缓存


def scan_all():
    n = 0
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
        try:
            p.info
            n += 1
        except Exception:
            pass
    return n


t_proc = bench("psutil 遍历全部进程", scan_all)

def diskio():
    psutil.disk_io_counters()


t_disk = bench("disk_io_counters", diskio)

print()
print("=== 汇总（按 1 秒一次采样推算）===")
total = t_sensor + t_proc + t_disk
print(f"当前实现每次采样 ≈ {total:.1f} ms → 每秒占用单核 {total/10:.2f}%")
print(f"优化后（传感器只更 CPU/GPU + 进程降频）≈ {t_fast + t_disk:.1f} ms")

hub.close()

print()
print("=== 进程自身占用 ===")
me = psutil.Process()
print(f"当前进程 RSS = {me.memory_info().rss / 1024 / 1024:.0f} MB")
print(f"线程数 = {me.num_threads()}")
