"""采样线程：psutil 系统指标 + 硬件传感器

性能设计（这是本程序自身不能拖慢系统的关键）：
  · CPU 负载 / 内存  psutil 每 tick（约 1 秒）  —— 约 1.3 ms
  · 显卡            NVML 直连每 tick          —— 约 0.2 ms
  · 进程扫描        每 2 tick                 —— 约 14 ms
  · CPU 温度/功耗   LHM 每 5 tick（5 秒）      —— 约 241 ms
  · 主板 / 机箱风扇 LHM 每 5 tick              —— 约 5 ms
  · 硬盘 SMART      LHM 每 30 tick（30 秒）    —— 约 144 ms
  · 窗口隐藏到托盘  整体降到 3 秒一次，且不扫描进程、不读传感器
  · 温度浮窗模式  主界面隐藏但仍每秒刷新温度和负载（不扫描进程）

为什么 CPU 要 5 秒才读一次：装了 PawnIO 驱动后，LibreHardwareMonitor
的 CPU 有 87 个传感器（每核心温度、每线程负载、每核频率），
单次 Update 要 241 ms——这是逐核读 MSR 的固有开销。
但这些量（温度、功耗、电压）受热惯性影响，5 秒一次完全够。
CPU 负载走 psutil，仍然是每秒刷新。

窗口可见且停留在需要温度的页面时约 5.6% 单核（按 24 线程折算整机 0.23%），
切到进程/启动/服务页约 0.9% 单核，隐藏到托盘约 0.02%。
实测见 tools/bench5.py。改造前是 185 ms/tick = 18.5% 单核。
"""
import time
from collections import deque
from datetime import datetime

import psutil
from PySide6.QtCore import QThread, Signal

from .nvml import NvmlGpu
from .sensors import SensorHub

HIGH_CPU = 25.0                      # 单进程 CPU 高占用阈值（%）
HIGH_MEM = 1536 * 1024 * 1024        # 单进程内存高占用阈值（1.5 GB）

VISIBLE_MS = 1000                    # 窗口可见时的刷新间隔
HIDDEN_MS = 3000                     # 隐藏到托盘时的刷新间隔
SLOW_EVERY = 5                       # CPU 温度/功耗、主板每 N tick 一次
STORAGE_EVERY = 30                   # 硬盘 SMART 每 N tick 一次
PROC_EVERY = 2                       # 进程扫描每 N tick 一次


class Sampler(QThread):
    sampled = Signal(dict)
    sensor_ready = Signal(bool, str)     # ok, 说明

    def __init__(self, parent=None):
        super().__init__(parent)
        self._alive = True
        self._reopen = False
        self._active = True
        self._need_sensors = True
        self._float = False          # 温度浮窗显示中：主窗口虽隐藏，仍按前台频率采样
        self._tick = 0
        self.hub = SensorHub()
        self.nvml = NvmlGpu()
        self._ncpu = psutil.cpu_count(logical=True) or 1
        self._prev_procs = {}
        self._log = deque(maxlen=300)
        # 曲线历史：页面切走时采样照常进行，切回来可以立刻填满图表，
        # 否则用户要盯着空图表等好几秒
        self._hist = deque(maxlen=120)
        self._log_keys = set()
        self._last_procs = ([], 0, 0)
        self._io_prev = None
        psutil.cpu_percent(interval=None)

    # ---------- 生命周期 ----------
    def stop(self):
        self._alive = False

    def set_active(self, on):
        """窗口可见性变化：隐藏时降频，减少后台占用"""
        self._active = bool(on)

    def set_float_mode(self, on):
        """温度浮窗模式：主界面隐藏时仍每秒刷新温度，但继续跳过进程扫描"""
        on = bool(on)
        if on and not self._float:
            self._tick = 0
        self._float = on

    def set_need_sensors(self, on):
        """当前页面是否要显示温度/硬盘这类传感器数据

        进程调优、开机启动、服务管理三页只用到 CPU 负载和内存，
        这两项走 psutil 只要 1.3 ms，完全没必要每 5 秒付 241 ms
        去读一遍 CPU 的 87 个传感器。
        """
        on = bool(on)
        if on and not self._need_sensors:
            # 刚切回需要温度的页面，别让用户对着 5 秒前的旧数据
            self._tick = 0
        self._need_sensors = on

    def request_reopen(self):
        """外部（如装完驱动后）请求重载传感器"""
        self._reopen = True

    def run(self):
        ok = self.hub.open()
        self.nvml.open()
        self.sensor_ready.emit(ok, self.hub.error)
        while self._alive:
            if self._reopen:
                self._reopen = False
                try:
                    self.hub.reopen()
                    self.nvml.close()
                    self.nvml.open()
                    self.sensor_ready.emit(self.hub.ok, self.hub.error)
                except Exception:
                    pass
            t0 = time.time()
            try:
                self.sampled.emit(self._sample())
            except Exception:
                pass
            self._tick += 1
            wait = (VISIBLE_MS if (self._active or self._float) else HIDDEN_MS) / 1000.0
            left = wait - (time.time() - t0)
            while left > 0 and self._alive:
                step = min(0.1, left)
                self.msleep(int(step * 1000))
                left -= step
        self.hub.close()
        self.nvml.close()

    # ---------- 采样 ----------
    def _sample(self):
        slow = (self._tick % SLOW_EVERY == 0)             # CPU 温度 / 主板 / 机箱风扇
        very_slow = (self._tick % STORAGE_EVERY == 0)     # 硬盘 SMART

        # 页面不需要温度时，LHM 整个跳过，只留 psutil + NVML
        need = self._need_sensors or self._float
        slow = slow and need
        very_slow = very_slow and need

        # 显卡统一走 NVML（0.2 ms），LHM 那边完全不碰显卡，
        # 否则风扇显示会在百分比和转速之间来回跳。
        # NVML 不可用时退回 LHM，每 2 tick 更新一次。
        gpu_update = (not self.nvml.ok) and (self._tick % 2 == 0)
        s = self.hub.read(gpu=gpu_update, storage=very_slow,
                          board=slow, cpu=slow)

        if self.nvml.ok:
            # LHM 缓存里的显卡字段是打开时抓的，会一直不动，必须清掉
            s["gpu_fan"] = None
            s["gpu_hotspot"] = None
            for k, v in self.nvml.read().items():
                if v is not None:
                    s[k] = v
            if not s.get("gpu_name"):
                s["gpu_name"] = self.nvml.name()

        cpu_pct = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()

        freq = s.get("cpu_clock")
        if not freq:
            f = psutil.cpu_freq()
            freq = f.current if f else 0

        disks_io = psutil.disk_io_counters()
        busy = 0.0
        if disks_io and self._io_prev:
            read = disks_io.read_bytes - self._io_prev[0]
            write = disks_io.write_bytes - self._io_prev[1]
            busy = min(100.0, (read + write) / (200 * 1024 * 1024) * 100)
        self._io_prev = (disks_io.read_bytes, disks_io.write_bytes) if disks_io else None

        if self._active and (self._tick % PROC_EVERY == 0 or not self._last_procs[0]):
            self._last_procs = self._scan_procs()
        procs, total, high = self._last_procs

        score = self._score(cpu_pct, mem.percent, busy)
        self._hist.append((score, round(cpu_pct, 1), round(mem.percent, 1)))

        return {
            "ts": time.time(),
            "cpu": cpu_pct,
            "cpu_name": s.get("cpu_name") or "",
            "cpu_temp": s.get("cpu_temp"),
            "cpu_power": s.get("cpu_power"),
            "cpu_clock": freq or 0,
            "cpu_volt": s.get("cpu_volt"),
            "gpu_name": s.get("gpu_name"),
            "gpu": s.get("gpu_load"),
            "gpu_temp": s.get("gpu_temp"),
            "gpu_fan": s.get("gpu_fan"),
            "gpu_fan_pct": s.get("gpu_fan_pct"),
            "gpu_power": s.get("gpu_power"),
            "gpu_clock": s.get("gpu_clock"),
            "gpu_hotspot": s.get("gpu_hotspot"),
            "board_temp": s.get("board_temp"),
            "fans": s.get("fans") or [],
            "disks": s.get("disks") or [],
            "mem_used": mem.used,
            "mem_total": mem.total,
            "mem_percent": mem.percent,
            "disk_busy": busy,
            "smooth": score,
            "procs": procs,
            "total_procs": total,
            "high_procs": high,
            "log": list(self._log)[:120],
            "hist": tuple(self._hist),
            "driver_ok": self.hub.driver_ok,
            "sensor_ok": self.hub.ok,
            "uptime": time.time() - psutil.boot_time(),
        }

    def _scan_procs(self):
        rows = []
        high = 0
        total = 0
        seen = {}
        now = datetime.now()
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
            try:
                info = p.info
                pid = info["pid"]
                name = info["name"] or f"pid {pid}"
                if pid == 0 or name == "System Idle Process":
                    continue
                cpu = (info["cpu_percent"] or 0.0) / self._ncpu
                mi = info["memory_info"]
                rss = mi.rss if mi else 0
                total += 1
                seen[pid] = name
                if cpu >= HIGH_CPU or rss >= HIGH_MEM:
                    high += 1
                rows.append({"pid": pid, "name": name, "cpu": cpu, "mem": rss})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # 只记录"曾经高占用"的进程退出。系统上进程频繁启停（浏览器标签页、
        # 后台服务），逐条记录会让日志表每秒重建，纯属噪音。
        for pid, name in self._prev_procs.items():
            if pid not in seen and (pid, "high") in self._log_keys:
                self._push_log(now, name, None, None, "高占用进程已退出")

        for r in rows:
            if r["cpu"] >= HIGH_CPU or r["mem"] >= HIGH_MEM:
                key = (r["pid"], "high")
                if key not in self._log_keys:
                    why = "CPU 占用偏高" if r["cpu"] >= HIGH_CPU else "内存占用偏高"
                    self._push_log(now, r["name"], r["cpu"], r["mem"], why)
        self._log_keys = {(r["pid"], "high") for r in rows
                          if r["cpu"] >= HIGH_CPU or r["mem"] >= HIGH_MEM}
        self._prev_procs = seen

        rows.sort(key=lambda x: (x["cpu"], x["mem"]), reverse=True)
        return rows[:40], total, high

    def _push_log(self, when, name, cpu, mem, action):
        self._log.appendleft({
            "time": when.strftime("%m.%d %H:%M:%S"),
            "name": name,
            "cpu": cpu,
            "mem": mem,
            "action": action,
        })

    def log_action(self, name, action):
        self._push_log(datetime.now(), name, None, None, action)

    @staticmethod
    def _score(cpu, mem, disk):
        pen = 0.0
        if cpu > 35:
            pen += (cpu - 35) * 0.85
        if mem > 65:
            pen += (mem - 65) * 1.05
        if disk > 60:
            pen += (disk - 60) * 0.4
        return max(5, min(100, round(100 - pen)))
