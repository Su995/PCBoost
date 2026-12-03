"""验证分层采样后的真实开销"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core.monitor import Sampler

s = Sampler()
ok = s.hub.open()
nv = s.nvml.open()
print(f"SensorHub = {ok}   NVML = {nv}")

print("\n=== 逐 tick 计时（模拟真实运行 12 tick）===")
fast, slow = [], []
for i in range(12):
    s._tick = i
    t0 = time.perf_counter()
    d = s._sample()
    dt = (time.perf_counter() - t0) * 1000
    kind = "慢速" if i % 10 == 0 else "快速"
    (slow if kind == "慢速" else fast).append(dt)
    print(f"  tick {i:>2} [{kind}] {dt:7.1f} ms   "
          f"GPU {d.get('gpu_temp')}°C/{d.get('gpu')}%   "
          f"风扇 {d.get('gpu_fan_pct')}%  进程 {d.get('total_procs')}")

avg_fast = sum(fast) / len(fast) if fast else 0
avg_all = (sum(fast) + sum(slow)) / (len(fast) + len(slow))
print()
print(f"快速 tick 平均 {avg_fast:.1f} ms")
print(f"含慢速 tick 平均 {avg_all:.1f} ms  → 每秒占单核 {avg_all/10:.2f}%")
print(f"改造前为 185 ms → 18.50%")

# 模拟隐藏状态（不扫进程 + 3 秒间隔）
print("\n=== 隐藏到托盘时 ===")
s._active = False
s._tick = 5
ts = []
for _ in range(5):
    t0 = time.perf_counter()
    s._sample()
    ts.append((time.perf_counter() - t0) * 1000)
avg_hidden = sum(ts) / len(ts)
print(f"单次 {avg_hidden:.1f} ms，3 秒一次 → 每秒占单核 {avg_hidden/30:.2f}%")

s.hub.close()
s.nvml.close()
