"""列出每块硬盘的全部传感器，确认温度字段的真实名称"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.sensors import SensorHub

h = SensorHub()
h.open()
for hw in h._computer.Hardware:
    if str(hw.HardwareType) != "Storage":
        continue
    hw.Update()
    print(f"=== {hw.Name} ===")
    for s in hw.Sensors:
        st = str(s.SensorType)
        if s.Value is None:
            continue
        print(f"   {st:<14} {str(s.Name):<26} {s.Value}")
    for sub in hw.SubHardware:
        sub.Update()
        print(f"   [sub] {str(sub.HardwareType)} : {sub.Name}")
        for s in sub.Sensors:
            if s.Value is None:
                continue
            print(f"        {str(s.SensorType):<14} {str(s.Name):<26} {s.Value}")
h.close()
