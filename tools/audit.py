"""功能审计：验证核心逻辑，不触碰真实用户数据"""
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import cleaner, startupmgr, svcmgr

OK = "[OK]  "
BAD = "[!!]  "
WARN = "[--]  "


def head(t):
    print(f"\n=== {t} ===")


def audit_clear_dir():
    """_clear_dir 的 patterns 过滤是否生效"""
    head("清理过滤逻辑")
    tmp = tempfile.mkdtemp(prefix="pcb_audit_")
    try:
        for n in ("thumbcache_1.db", "iconcache_2.db", "keepme.txt"):
            with open(os.path.join(tmp, n), "wb") as f:
                f.write(b"x" * 100)
        sub = os.path.join(tmp, "subdir")
        os.makedirs(sub)
        with open(os.path.join(sub, "inner.bin"), "wb") as f:
            f.write(b"y" * 50)

        freed, failed = cleaner._clear_dir(tmp, ("thumbcache_", "iconcache_"))
        left = sorted(os.listdir(tmp))
        if "keepme.txt" in left and "subdir" in left:
            print(OK + f"过滤生效：只删了缓存文件，保留 {left}")
        else:
            print(BAD + f"过滤失效：残留 {left}")
        if freed == 200:
            print(OK + f"释放字节数正确：{freed}")
        else:
            print(WARN + f"释放字节数 = {freed}（预期 200）")

        # 无过滤时应清空
        freed2, _ = cleaner._clear_dir(tmp)
        left2 = os.listdir(tmp)
        if not left2:
            print(OK + "无过滤模式可清空目录")
        else:
            print(BAD + f"无过滤模式残留：{left2}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def audit_recycle():
    head("回收站")
    size, count = cleaner.recycle_bin_size()
    print(OK + f"读取成功：{size / 1024 / 1024:.1f} MB / {count} 项")
    print(WARN + "清空动作不在审计范围（会真删文件），仅验证读取")


def audit_scan():
    head("垃圾扫描")
    t0 = time.time()
    items = cleaner.scan()
    dt = time.time() - t0
    total = sum(i["size"] for i in items)
    print(OK + f"扫描完成 {dt:.1f}s，{len(items)} 类，合计 {total / 1024 ** 3:.2f} GB")
    for i in items:
        pat = i.get("patterns")
        print(f"        {i['name']:<14} {i['size'] / 1024 ** 2:>9.1f} MB "
              f"{i['count']:>6} 项  过滤={pat or '全部'}")
    if dt > 30:
        print(WARN + "扫描超过 30 秒，预算可能被截断")


def audit_startup():
    head("开机启动项")
    items = startupmgr.list_items()
    en = [i for i in items if i["enabled"]]
    sug = [i for i in en if i["recommend"] == "建议禁用"]
    print(OK + f"读到 {len(items)} 项（启用 {len(en)}，建议禁用 {len(sug)}）")
    for i in items[:6]:
        flag = "启用" if i["enabled"] else "禁用"
        print(f"        [{flag}] {i['name'][:32]:<32} {i['source']}")


def audit_services():
    head("服务读取")
    t0 = time.time()
    svcs = svcmgr.list_services()
    dt = time.time() - t0
    if not svcs:
        print(BAD + f"读取失败或超时（{dt:.1f}s）")
        return
    groups, used = svcmgr.build_groups(svcs)
    print(OK + f"{len(svcs)} 个服务，{dt:.1f}s，归入 {len(groups)} 组")
    for g in groups:
        modes = [m["mode"] for m in g["members"]]
        off = sum(1 for m in modes if m == "Disabled")
        print(f"        {g['title']:<20} {len(g['members'])} 项，已禁用 {off}")


def audit_sensors():
    head("传感器")
    from core.sensors import SensorHub
    hub = SensorHub()
    ok = hub.open()
    print(OK + f"SensorHub.open() = {ok}" if ok else BAD + f"打开失败：{hub.error}")
    if not ok:
        return
    s = hub.read()
    print(f"        CPU  = {s.get('cpu_name')}")
    print(f"        GPU  = {s.get('gpu_name')}")
    print(f"        CPU 温度 = {s.get('cpu_temp')}  负载 = {s.get('cpu_load')}")
    print(f"        GPU 温度 = {s.get('gpu_temp')}  风扇 = {s.get('gpu_fan')}")
    print(f"        主板温度 = {s.get('board_temp')}  机箱风扇 = {s.get('fans')}")
    print(f"        硬盘 = {len(s.get('disks') or [])} 块")
    if s.get("cpu_temp") is None:
        print(WARN + "CPU 温度为空 → 未装 PawnIO 驱动（程序内有安装入口）")
    hub.close()


if __name__ == "__main__":
    print("PCBoost 功能审计")
    audit_clear_dir()
    audit_recycle()
    audit_scan()
    audit_startup()
    audit_services()
    audit_sensors()
    print("\n审计结束")
