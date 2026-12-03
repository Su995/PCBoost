"""验证 NVML 直连读显卡是否可行、是否够快"""
import ctypes
import os
import time

paths = [
    r"C:\Windows\System32\nvml.dll",
    r"C:\Program Files\NVIDIA Corporation\NVSMI\nvml.dll",
]
dll = None
for p in paths:
    if os.path.isfile(p):
        dll = p
        break

print("nvml.dll:", dll or "未找到")
if not dll:
    raise SystemExit(1)

nvml = ctypes.WinDLL(dll)

print("nvmlInit:", nvml.nvmlInit_v2())

handle = ctypes.c_void_p()
rc = nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle))
print("GetHandle:", rc, "handle=", handle.value)


def bench(label, fn, n=20):
    fn()
    t0 = time.perf_counter()
    for _ in range(n):
        fn()
    dt = (time.perf_counter() - t0) / n * 1000
    print(f"  {label:<22} {dt:6.2f} ms/次")
    return dt


def read_temp():
    t = ctypes.c_uint()
    nvml.nvmlDeviceGetTemperature(handle, 0, ctypes.byref(t))
    return t.value


def read_util():
    class Util(ctypes.Structure):
        _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]
    u = Util()
    nvml.nvmlDeviceGetUtilizationRates(handle, ctypes.byref(u))
    return u.gpu


def read_clock():
    c = ctypes.c_uint()
    nvml.nvmlDeviceGetClockInfo(handle, 0, ctypes.byref(c))
    return c.value


def read_power():
    w = ctypes.c_uint()
    nvml.nvmlDeviceGetPowerUsage(handle, ctypes.byref(w))
    return w.value / 1000.0


def read_fan():
    f = ctypes.c_uint()
    nvml.nvmlDeviceGetFanSpeed(handle, ctypes.byref(f))
    return f.value


print("=== 读取结果 ===")
print("  温度:", read_temp(), "°C")
print("  负载:", read_util(), "%")
print("  频率:", read_clock(), "MHz")
print("  功耗:", read_power(), "W")
print("  风扇:", read_fan(), "%")

print("=== 耗时 ===")
t = 0
t += bench("温度", read_temp)
t += bench("负载", read_util)
t += bench("频率", read_clock)
t += bench("功耗", read_power)
t += bench("风扇百分比", read_fan)
print(f"  合计 {t:.2f} ms")

# 热点温度（需要 v2 接口，部分卡支持）
try:
    hot = ctypes.c_uint()
    rc = nvml.nvmlDeviceGetTemperatureThreshold(handle, 0, ctypes.byref(hot))
    print("  温度阈值 rc=", rc, "值=", hot.value)
except Exception as e:
    print("  阈值接口不可用:", e)

nvml.nvmlShutdown()
