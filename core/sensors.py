"""硬件传感器层：通过 pythonnet 直接调用 LibreHardwareMonitorLib"""
import os
import sys

from .util import lhm_dir, run_hidden, is_admin

# 温度取值优先级。Intel 的规范读数是 CPU Package；AMD 常见 Core Average
CPU_TEMP_NAMES = ("CPU Package", "Core Average", "Core Max", "Core (Tctl/Tdie)")
# 主板温度优先取 SuperIO 的 System，绝不能取 "CPU"（那是 CPU 温度）
BOARD_TEMP_NAMES = ("System", "Motherboard", "Mainboard", "Temperature #1")

# LHM 的风扇名是英文的，界面上统一成中文
FAN_NAMES = {
    "CPU Fan": "CPU 风扇",
    "Fan #1": "机箱风扇 1",
    "Fan #2": "机箱风扇 2",
    "Fan #3": "机箱风扇 3",
    "Fan #4": "机箱风扇 4",
    "Fan #5": "机箱风扇 5",
    "System Fan": "机箱风扇",
    "Chassis Fan": "机箱风扇",
    "Pump": "水泵",
}

# 各类硬件的字段，用于"本 tick 不更新时沿用缓存"
GPU_KEYS = ("gpu_name", "gpu_temp", "gpu_hotspot", "gpu_fan", "gpu_power",
            "gpu_load", "gpu_clock", "gpu_mem_used")
CPU_KEYS = ("cpu_name", "cpu_temp", "cpu_package", "cpu_load",
            "cpu_power", "cpu_clock", "cpu_volt")


class SensorHub:
    """封装 LibreHardwareMonitor，读出归一化后的传感器字典"""

    def __init__(self):
        self.ok = False
        self.error = ""
        self.driver_ok = False
        self._computer = None
        self._cache = {}

    # ---------- 生命周期 ----------
    def open(self):
        try:
            d = lhm_dir()
            dll = os.path.join(d, "LibreHardwareMonitorLib.dll")
            if not os.path.isfile(dll):
                self.error = "未找到传感器组件"
                return False
            if d not in sys.path:
                sys.path.append(d)
            import clr  # noqa: F401
            clr.AddReference(dll)
            from LibreHardwareMonitor.Hardware import Computer

            c = Computer()
            for flag in ("IsCpuEnabled", "IsGpuEnabled", "IsMotherboardEnabled",
                         "IsStorageEnabled", "IsMemoryEnabled", "IsControllerEnabled"):
                try:
                    setattr(c, flag, True)
                except Exception:
                    pass
            c.Open()
            self._computer = c
            self.ok = True
            self.error = ""
            self._probe_driver()
            return True
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            self.ok = False
            return False

    def close(self):
        try:
            if self._computer is not None:
                self._computer.Close()
        except Exception:
            pass
        self._computer = None
        self.ok = False

    def reopen(self):
        self.close()
        return self.open()

    def _probe_driver(self):
        """CPU 温度读得到 → 驱动就绪"""
        data = self.read()
        self.driver_ok = data.get("cpu_temp") is not None

    # ---------- 读取 ----------
    def read(self, gpu=True, storage=True, board=True, cpu=True):
        """按需更新指定类别的硬件，未更新的沿用上次缓存

        gpu=False     跳过显卡（改由 NVML 提供，省 77 ms）
        storage=False 跳过硬盘 SMART（省 144 ms）
        board=False   跳过主板 / 机箱风扇（省 5 ms）
        cpu=False     跳过 CPU（省 241 ms，这是最大的一笔）

        注意：CPU 的 Update() 会逐个核心读 MSR，装了 PawnIO 驱动后有
        87 个传感器，单次 241 ms。所有调用方都必须能接受它被跳过。
        """
        out = {
            "cpu_name": None,
            "cpu_temp": None, "cpu_package": None, "cpu_load": None,
            "cpu_power": None, "cpu_clock": None, "cpu_volt": None,
            "gpu_name": None, "gpu_temp": None, "gpu_hotspot": None,
            "gpu_fan": None, "gpu_power": None, "gpu_load": None,
            "gpu_clock": None, "gpu_mem_used": None,
            "board_temp": None,
            "fans": [], "disks": [], "temps": [],
        }
        if not self.ok or self._computer is None:
            return out

        if self._cache:
            if not cpu:
                for k in CPU_KEYS:
                    out[k] = self._cache.get(k)
            if not gpu:
                for k in GPU_KEYS:
                    out[k] = self._cache.get(k)
            if not storage:
                out["disks"] = list(self._cache.get("disks") or [])
            if not board:
                out["board_temp"] = self._cache.get("board_temp")
                out["fans"] = list(self._cache.get("fans") or [])

        try:
            for hw in self._computer.Hardware:
                htype = str(hw.HardwareType)
                if htype == "Cpu":
                    if cpu:
                        self._collect(hw, out)
                elif htype.startswith("Gpu"):
                    if gpu:
                        self._collect(hw, out)
                elif htype == "Storage":
                    if storage:
                        self._collect(hw, out)
                elif htype in ("Motherboard", "SuperIO", "Cooler"):
                    if board:
                        self._collect(hw, out)
        except Exception:
            pass

        self._cache = dict(out)
        return out

    def _collect(self, hw, out, depth=0):
        try:
            hw.Update()
        except Exception:
            return
        htype = str(hw.HardwareType)
        name = str(hw.Name)
        sensors = list(hw.Sensors)

        if htype == "Cpu":
            if not out["cpu_name"]:
                out["cpu_name"] = name
            self._read_cpu(sensors, out)
        elif htype.startswith("Gpu"):
            self._read_gpu(sensors, out, name)
        elif htype == "Storage":
            self._read_disk(sensors, out, name)
        elif htype in ("Motherboard", "SuperIO", "Cooler"):
            self._read_board(sensors, out, name)

        if depth < 2:
            for sub in hw.SubHardware:
                self._collect(sub, out, depth + 1)

    # ---------- 各类硬件 ----------
    def _read_cpu(self, sensors, out):
        temps, loads, powers, clocks, volts = {}, {}, {}, {}, {}
        for s in sensors:
            try:
                st, sn, v = str(s.SensorType), str(s.Name), s.Value
            except Exception:
                continue
            if v is None:
                continue
            v = float(v)
            if st == "Temperature":
                temps[sn] = v
            elif st == "Load":
                loads[sn] = v
            elif st == "Power":
                powers[sn] = v
            elif st == "Clock":
                clocks[sn] = v
            elif st == "Voltage":
                volts[sn] = v

        for key in CPU_TEMP_NAMES:
            if key in temps:
                out["cpu_temp"] = temps[key]
                break
        if out["cpu_temp"] is None and temps:
            cores = [v for k, v in temps.items() if "Core" in k and "Distance" not in k]
            if cores:
                out["cpu_temp"] = max(cores)
        out["cpu_package"] = temps.get("CPU Package")

        if "CPU Total" in loads:
            out["cpu_load"] = loads["CPU Total"]
        elif loads:
            core_loads = [v for k, v in loads.items() if "Core" in k]
            if core_loads:
                out["cpu_load"] = sum(core_loads) / len(core_loads)

        if "CPU Package" in powers:
            out["cpu_power"] = powers["CPU Package"]
        elif "CPU Cores" in powers:
            out["cpu_power"] = powers["CPU Cores"]

        # 14 代酷睿的时钟叫 P-Core #1 / E-Core #1，没有 "CPU Core #1"。
        # Bus Speed 是总线频率（100 MHz），绝不能当核心频率用。
        core_clocks = [v for k, v in clocks.items()
                       if "Core" in k and "Bus" not in k and v > 200]
        if core_clocks:
            out["cpu_clock"] = max(core_clocks)

        if "CPU Core" in volts:
            out["cpu_volt"] = volts["CPU Core"]
        elif "CPU Core #1" in volts:
            out["cpu_volt"] = volts["CPU Core #1"]

        for k, v in temps.items():
            if "Distance" in k:
                continue
            out["temps"].append((k, v))

    def _read_gpu(self, sensors, out, name):
        if out["gpu_name"] is None:
            out["gpu_name"] = name
        for s in sensors:
            try:
                st, sn, v = str(s.SensorType), str(s.Name), s.Value
            except Exception:
                continue
            if v is None:
                continue
            v = float(v)
            if st == "Temperature":
                if sn == "GPU Core":
                    out["gpu_temp"] = v
                elif "Hot Spot" in sn:
                    out["gpu_hotspot"] = v
            elif st == "Fan":
                if out["gpu_fan"] is None:
                    out["gpu_fan"] = v
            elif st == "Power":
                if sn == "GPU Package" or out["gpu_power"] is None:
                    out["gpu_power"] = v
            elif st == "Load":
                if sn == "GPU Core":
                    out["gpu_load"] = v
                elif "Memory" in sn and "Used" in sn:
                    out["gpu_mem_used"] = v
            elif st == "Clock":
                if sn in ("GPU Core", "GPU Core Clock"):
                    out["gpu_clock"] = v
            elif st == "SmallData" and "Memory Used" in sn:
                out["gpu_mem_used"] = v

    def _read_disk(self, sensors, out, name):
        temps = {}
        life = None
        for s in sensors:
            try:
                st, sn, v = str(s.SensorType), str(s.Name), s.Value
            except Exception:
                continue
            if v is None:
                continue
            v = float(v)
            if st == "Temperature":
                temps[sn] = v
            elif st == "Level" and sn == "Life":
                life = v

        # NVMe 叫 "Composite Temperature"，SATA 盘（SSD/机械盘）就叫 "Temperature"，
        # 只认前者会导致所有 SATA 盘温度显示为空
        temp = temps.get("Composite Temperature")
        if temp is None:
            temp = temps.get("Temperature")
        if temp is None:
            for k, v in temps.items():
                if "Warning" not in k and "Critical" not in k:
                    temp = v
                    break

        if temp is not None or life is not None:
            out["disks"].append({"name": name, "temp": temp, "life": life})
        elif not any(d["name"] == name for d in out["disks"]):
            out["disks"].append({"name": name, "temp": None, "life": None})

    def _read_board(self, sensors, out, name):
        temps = {}
        for s in sensors:
            try:
                st, sn, v = str(s.SensorType), str(s.Name), s.Value
            except Exception:
                continue
            if v is None:
                continue
            v = float(v)
            if st == "Temperature":
                temps[sn] = v
                out["temps"].append((sn, v))
            elif st == "Fan":
                if v > 0:
                    out["fans"].append({"name": FAN_NAMES.get(sn, sn), "rpm": v})

        # 只认真正的机箱/主板温度，避免把 SuperIO 的 "CPU" 当成主板温度
        if out["board_temp"] is None:
            for key in BOARD_TEMP_NAMES:
                if key in temps:
                    out["board_temp"] = temps[key]
                    break

    # ---------- 驱动 ----------
    @staticmethod
    def install_driver():
        """用 winget 安装 PawnIO 签名驱动"""
        if not is_admin():
            return False, "需要管理员权限"
        out = run_hidden([
            "winget", "install", "--id", "namazso.PawnIO", "-e",
            "--accept-package-agreements", "--accept-source-agreements",
            "--disable-interactivity",
        ], timeout=240)
        low = out.lower()
        if "successfully installed" in low or "已成功安装" in out or "已找到已安装" in out:
            return True, "安装完成"
        if "already installed" in low or "已安装" in out:
            return True, "驱动已存在"
        return False, (out.strip()[-300:] or "安装失败")
