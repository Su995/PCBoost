"""隔离测试：只启用 CPU 时 Update 的耗时，确认开销来源"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.util import lhm_dir

d = lhm_dir()
sys.path.append(d)
import clr
clr.AddReference(os.path.join(d, "LibreHardwareMonitorLib.dll"))
from LibreHardwareMonitor.Hardware import Computer


def build(**flags):
    c = Computer()
    for k, v in flags.items():
        setattr(c, k, v)
    c.Open()
    return c


def bench(label, hw, n=5):
    hw.Update()
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        hw.Update()
        ts.append((time.perf_counter() - t0) * 1000)
    print(f"{label:<30} 平均 {sum(ts)/len(ts):7.1f} ms  ({min(ts):.1f}~{max(ts):.1f})")
    return sum(ts) / len(ts)


print("=== 只开 CPU ===")
c1 = build(IsCpuEnabled=True)
cpu = next(h for h in c1.Hardware if str(h.HardwareType) == "Cpu")
print("传感器数量:", len(list(cpu.Sensors)))
t_cpu = bench("CPU.Update()", cpu)

print("\n=== 传感器明细（前 12 个）===")
for s in list(cpu.Sensors)[:12]:
    print(f"   {str(s.SensorType):<12} {str(s.Name)}")
c1.Close()

print("\n=== 只开主板（SuperIO）===")
c2 = build(IsMotherboardEnabled=True)
mb = next((h for h in c2.Hardware if str(h.HardwareType) == "Motherboard"), None)
if mb:
    bench("Motherboard.Update()", mb)
    for sub in mb.SubHardware:
        bench(f"  SuperIO.Update()", sub)
c2.Close()
