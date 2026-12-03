"""细化剖析：CPU / GPU / 存储 / 主板 各自的 Update 耗时"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.sensors import SensorHub

hub = SensorHub()
if not hub.open():
    print("open failed:", hub.error)
    sys.exit(1)

by_type = {}
for hw in hub._computer.Hardware:
    t = str(hw.HardwareType)
    by_type.setdefault(t, []).append(hw)

print("=== 硬件清单 ===")
for t, lst in by_type.items():
    for hw in lst:
        print(f"  {t:<14} {hw.Name}  子硬件={len(list(hw.SubHardware))}")


def timeit(hw, n=6):
    hw.Update()
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        hw.Update()
        ts.append((time.perf_counter() - t0) * 1000)
    return sum(ts) / len(ts), min(ts), max(ts)


print()
print("=== 各硬件 Update 耗时 ===")
for t, lst in by_type.items():
    for hw in lst:
        avg, lo, hi = timeit(hw)
        print(f"  {t:<14} {hw.Name[:34]:<34} 平均 {avg:6.1f} ms  ({lo:.1f}~{hi:.1f})")
        for sub in hw.SubHardware:
            sa, slo, shi = timeit(sub)
            print(f"      └ {str(sub.HardwareType):<12} {sub.Name[:30]:<30} 平均 {sa:6.1f} ms")

hub.close()
