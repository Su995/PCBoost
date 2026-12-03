"""显卡数据：直接调用驱动自带的 nvml.dll

LibreHardwareMonitor 走 NVAPI 读显卡要 77 ms/次，而 NVML 只要 0.17 ms，
数据完全一致。这里只取界面需要的几项，失败则整体降级（由 LHM 兜底）。
"""
import ctypes
import os

NVML_LIB_PATHS = (
    r"C:\Windows\System32\nvml.dll",
    r"C:\Program Files\NVIDIA Corporation\NVSMI\nvml.dll",
)

NVML_SUCCESS = 0
TEMP_GPU = 0
CLOCK_GRAPHICS = 0


class _Utilization(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class NvmlGpu:
    def __init__(self):
        self.ok = False
        self.error = ""
        self._lib = None
        self._handle = ctypes.c_void_p()

    def open(self):
        try:
            path = next((p for p in NVML_LIB_PATHS if os.path.isfile(p)), None)
            if not path:
                self.error = "未找到 nvml.dll"
                return False
            lib = ctypes.WinDLL(path)
            if lib.nvmlInit_v2() != NVML_SUCCESS:
                self.error = "nvmlInit 失败"
                return False
            handle = ctypes.c_void_p()
            if lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle)) != NVML_SUCCESS:
                self.error = "未找到显卡设备"
                lib.nvmlShutdown()
                return False
            self._lib = lib
            self._handle = handle
            self.ok = True
            self.error = ""
            return True
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            self.ok = False
            return False

    def close(self):
        try:
            if self._lib is not None:
                self._lib.nvmlShutdown()
        except Exception:
            pass
        self._lib = None
        self.ok = False

    def read(self):
        """返回界面需要的显卡字段，读不到的为 None"""
        out = {"gpu_temp": None, "gpu_load": None, "gpu_clock": None,
               "gpu_power": None, "gpu_fan_pct": None, "gpu_mem_pct": None}
        if not self.ok:
            return out
        lib, h = self._lib, self._handle

        def call(fn, *args):
            try:
                return fn(*args) == NVML_SUCCESS
            except Exception:
                return False

        v = ctypes.c_uint()
        if call(lib.nvmlDeviceGetTemperature, h, TEMP_GPU, ctypes.byref(v)):
            out["gpu_temp"] = float(v.value)

        u = _Utilization()
        if call(lib.nvmlDeviceGetUtilizationRates, h, ctypes.byref(u)):
            out["gpu_load"] = float(u.gpu)
            out["gpu_mem_pct"] = float(u.memory)

        if call(lib.nvmlDeviceGetClockInfo, h, CLOCK_GRAPHICS, ctypes.byref(v)):
            out["gpu_clock"] = float(v.value)

        if call(lib.nvmlDeviceGetPowerUsage, h, ctypes.byref(v)):
            out["gpu_power"] = v.value / 1000.0

        if call(lib.nvmlDeviceGetFanSpeed, h, ctypes.byref(v)):
            out["gpu_fan_pct"] = float(v.value)

        return out

    def name(self):
        if not self.ok:
            return None
        try:
            buf = ctypes.create_string_buffer(96)
            if self._lib.nvmlDeviceGetName(self._handle, buf, 96) == NVML_SUCCESS:
                return buf.value.decode("utf-8", "ignore")
        except Exception:
            pass
        return None
