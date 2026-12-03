"""不开窗口，直接读 onefile 归档，确认关键文件都打进去了

exe 被 SAC 拦着跑不起来时，用这个验证打包是否完整。
注意：Python 模块在 PYZ 子归档里，顶层 TOC 只能看到 dll 和资源。
"""
import os
import sys

from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader

EXE = r"E:\PCBoost\dist\PCBoost.exe"
r = CArchiveReader(EXE)
top = list(r.toc.keys())
print(f"顶层条目 {len(top)} 个，exe {os.path.getsize(EXE) / 1048576:.1f} MB\n")

# --- 顶层：DLL / 资源 ---
print("=== 顶层（DLL 与资源）===")
for m in ("LibreHardwareMonitorLib.dll", "HidSharp.dll"):
    hit = [n for n in top if n.replace("\\", "/").endswith(m)]
    print(f"  {'[OK]' if hit else '[!!]'} {m:<30} {hit[0] if hit else '缺失'}")

pyz_name = next((n for n in top if n.endswith(".pyz")), None)
if not pyz_name:
    print("  [!!] 找不到 PYZ 归档")
    sys.exit(1)

# PYZ 是嵌在 exe 里的一段字节，先取出来落成临时文件再读
import tempfile

data = r.extract(pyz_name)
tmp = os.path.join(tempfile.gettempdir(), "pcboost_pyz.pyz")
with open(tmp, "wb") as f:
    f.write(data)
pyz = ZlibArchiveReader(tmp)
mods = set(pyz.toc.keys())
print(f"\n=== PYZ 模块 {len(mods)} 个 ===")

MUST = [
    "theme",
    "core.monitor", "core.sensors", "core.nvml", "core.cleaner",
    "core.startupmgr", "core.svcmgr", "core.util", "core.tasks",
    "ui.page_hardware", "ui.page_home", "ui.page_process",
    "ui.page_startup", "ui.page_services", "ui.widgets", "ui.mini_window",
    "psutil", "clr", "clr_loader", "pythonnet",
]
bad = []
for m in MUST:
    ok = m in mods
    if not ok:
        bad.append(m)
    print(f"  {'[OK]' if ok else '[!!]'} {m}")

# 入口脚本在 CArchive 里（名字是 main，不是模块），单独确认
print(f"  {'[OK]' if 'main' in top else '[!!]'} 入口脚本 main")
if "main" not in top:
    bad.append("main")

# 界面图标资源
for m in ("assets/icon.ico", "assets/logo.png"):
    hit = [n for n in top if n.replace("\\", "/") == m]
    print(f"  {'[OK]' if hit else '[!!]'} {m}")
    if not hit:
        bad.append(m)

# nvml.dll 不打包，它由显卡驱动装在 System32，运行时按名搜索
sysroot = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
nvml = os.path.join(sysroot, "nvml.dll")
print(f"\n=== 系统 nvml.dll ===")
print(f"  {'[OK]' if os.path.isfile(nvml) else '[--]'} {nvml}"
      f"{'' if os.path.isfile(nvml) else '（没有 NVIDIA 驱动时会缺失，程序会退回 LHM）'}")

print("\n结论：" + ("全部关键模块就位" if not bad else f"缺失 {bad}"))
sys.exit(1 if bad else 0)
