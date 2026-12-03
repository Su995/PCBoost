"""真实运行测试：把程序跑起来，测量它实际占用多少 CPU / 内存

这是对"优化工具不能拖慢系统"的最终验证——不是模拟 tick，
而是启动真实进程，用 psutil 从外部观测。
"""
import os
import subprocess
import sys
import time

import psutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYW = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
if not os.path.isfile(PYW):
    PYW = sys.executable

NC = psutil.cpu_count(logical=True) or 1
DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 45
WARMUP = 10            # 启动预热

print(f"启动 {PYW} main.py ...")
proc = subprocess.Popen(
    [PYW, os.path.join(ROOT, "main.py")],
    cwd=ROOT,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)

try:
    time.sleep(WARMUP)
    if proc.poll() is not None:
        print(f"[!!] 进程已退出，返回码 {proc.returncode}")
        raise SystemExit(1)

    p = psutil.Process(proc.pid)
    # 先取一次基线，让 cpu_percent 有参照
    p.cpu_percent(interval=None)

    print(f"预热 {WARMUP}s 完成，开始观测 {DURATION}s（可见窗口状态）\n")
    print(f"{'时间':>6} {'CPU(单核%)':>11} {'CPU(整机%)':>11} {'内存MB':>9} {'线程':>5}")
    print("-" * 50)

    samples = []
    for i in range(DURATION):
        time.sleep(1)
        if proc.poll() is not None:
            print(f"[!!] 进程在第 {i+1} 秒退出")
            break
        try:
            cpu = p.cpu_percent(interval=None)     # 相对单核
            rss = p.memory_info().rss / 1024 / 1024
            thr = p.num_threads()
        except psutil.NoSuchProcess:
            break
        samples.append((cpu, rss, thr))
        if (i + 1) % 5 == 0 or i == 0:
            print(f"{i+1:>5}s {cpu:>11.2f} {cpu/NC:>11.3f} {rss:>9.1f} {thr:>5}")

    if samples:
        avg_cpu = sum(s[0] for s in samples) / len(samples)
        max_cpu = max(s[0] for s in samples)
        avg_rss = sum(s[1] for s in samples) / len(samples)
        max_rss = max(s[1] for s in samples)
        avg_thr = sum(s[2] for s in samples) / len(samples)
        print("\n=== 结果 ===")
        print(f"平均 CPU    {avg_cpu:.2f}% 单核 = {avg_cpu/NC:.3f}% 整机（{NC} 线程）")
        print(f"峰值 CPU    {max_cpu:.2f}% 单核 = {max_cpu/NC:.3f}% 整机")
        print(f"平均内存    {avg_rss:.0f} MB（峰值 {max_rss:.0f} MB）")
        print(f"平均线程    {avg_thr:.0f}")

        # 内存趋势：后半段对比前半段，判断是否有泄漏
        half = len(samples) // 2
        if half >= 3:
            first = sum(s[1] for s in samples[:half]) / half
            second = sum(s[1] for s in samples[half:]) / (len(samples) - half)
            drift = second - first
            mins = len(samples) / 60.0
            print(f"\n内存趋势    前半 {first:.1f} MB → 后半 {second:.1f} MB"
                  f"（{drift:+.1f} MB / {mins:.1f} 分钟）")
            if drift > 8:
                print("            [!!] 增长明显，可能存在泄漏")
            else:
                print("            [OK] 基本平稳，无泄漏迹象")

finally:
    print("\n关闭程序…")
    try:
        proc.terminate()
        proc.wait(timeout=6)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    print("已退出")
