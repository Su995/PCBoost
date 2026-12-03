"""快速核对传感器归一化结果"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.sensors import SensorHub

h = SensorHub()
ok = h.open()
s = h.read()
print("open       =", ok, h.error)
print("cpu_name   =", s["cpu_name"])
print("cpu_temp   =", s["cpu_temp"], "°C")
print("cpu_clock  =", s["cpu_clock"], "MHz")
print("cpu_power  =", s["cpu_power"], "W")
print("board_temp =", s["board_temp"], "°C")
print("fans       =", s["fans"])
print("disks      =", [(d["name"][:22], d["temp"]) for d in s["disks"]])
h.close()

print()
print("判定：")
print("  CPU 频率合理   :", "OK" if (s["cpu_clock"] or 0) > 800 else "异常（应 >800 MHz）")
print("  主板温度≠CPU   :",
      "OK" if s["board_temp"] is None or abs((s["board_temp"] or 0) - (s["cpu_temp"] or 0)) > 5
      else "异常（与 CPU 温度几乎相同）")
