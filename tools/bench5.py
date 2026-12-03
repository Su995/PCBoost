"""真实 tick 开销：跑满 60 个 tick，统计稳态平均值

重点验证 CPU 的 Update() 是否被正确限流到每 SLOW_EVERY 个 tick 一次。
"""
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import monitor
from core.monitor import Sampler

s = Sampler()
ok = s.hub.open()
nv = s.nvml.open()
print(f"SensorHub={ok}  NVML={nv}")
print(f"SLOW_EVERY={monitor.SLOW_EVERY}  STORAGE_EVERY={monitor.STORAGE_EVERY}  "
      f"PROC_EVERY={monitor.PROC_EVERY}")

N = 60


def run(label, need=True, active=True):
    s._need_sensors = need
    s._active = active
    s._tick = 0
    ts = []
    for i in range(N):
        t0 = time.perf_counter()
        d = s._sample()
        ts.append((time.perf_counter() - t0) * 1000)
        s._tick += 1
    # 丢掉前 3 个 tick（冷启动、首次分配）
    body = ts[3:]
    avg = statistics.mean(body)
    med = statistics.median(body)
    p95 = sorted(body)[int(len(body) * 0.95)]
    print(f"\n[{label}]  tick 数 {len(body)}")
    print(f"  平均 {avg:6.1f} ms   中位 {med:6.1f} ms   P95 {p95:6.1f} ms")
    print(f"  每秒占单核 {avg / 10:5.2f}%   （按 24 线程折算整机 {avg / 10 / 24:5.3f}%）")
    print(f"  末次数据: CPU {d.get('cpu_temp')}°C {d.get('cpu_clock'):.0f}MHz  "
          f"主板 {d.get('board_temp')}°C  GPU {d.get('gpu_temp')}°C  "
          f"风扇 {[f.get('rpm') or f.get('pct') for f in (d.get('fans') or [])]}  "
          f"硬盘 {[(x.get('name'), x.get('temp')) for x in (d.get('disks') or [])]}")
    return avg


print("\n" + "=" * 62)
print("场景一：停留在硬件监控 / 首页（需要温度）")
a1 = run("可见 + 需要传感器", need=True, active=True)

print("\n" + "=" * 62)
print("场景二：停留在进程 / 启动 / 服务页（不需要温度）")
a2 = run("可见 + 不需要传感器", need=False, active=True)

print("\n" + "=" * 62)
print("场景三：最小化到托盘")
a3 = run("隐藏 + 不需要传感器", need=False, active=False)

print("\n" + "=" * 62)
print("汇总")
print(f"  硬件页   {a1:6.1f} ms/tick → 单核 {a1 / 10:5.2f}%")
print(f"  其他页   {a2:6.1f} ms/tick → 单核 {a2 / 10:5.2f}%")
print(f"  托盘     {a3:6.1f} ms/3s  → 单核 {a3 / 30:5.2f}%")
print(f"  （改造前 185 ms/tick = 单核 18.50%）")

s.hub.close()
s.nvml.close()
