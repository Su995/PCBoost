"""探测 LibreHardwareMonitorLib 能读到的所有传感器"""
import os, sys, traceback

LHM = os.path.join(os.environ["LOCALAPPDATA"], "PCBoost", "LHM")
sys.path.append(LHM)

print("LHM dir:", LHM, os.path.isdir(LHM))
try:
    import clr
    print("pythonnet OK")
except Exception as e:
    print("pythonnet FAIL:", e)
    raise SystemExit(1)

dll = os.path.join(LHM, "LibreHardwareMonitorLib.dll")
clr.AddReference(dll)
from LibreHardwareMonitor.Hardware import Computer

c = Computer()
c.IsCpuEnabled = True
c.IsGpuEnabled = True
c.IsMotherboardEnabled = True
c.IsStorageEnabled = True
c.IsMemoryEnabled = True
c.IsControllerEnabled = True
c.Open()

def dump(hw, indent="  "):
    hw.Update()
    print(f"{indent}== {hw.HardwareType} | {hw.Name}")
    for s in hw.Sensors:
        st = str(s.SensorType)
        print(f"{indent}   {st:<12} {s.Name:<28} {s.Value}")
    for sub in hw.SubHardware:
        dump(sub, indent + "    ")

for hw in c.Hardware:
    try:
        dump(hw)
    except Exception:
        traceback.print_exc()

c.Close()
print("done")
