"""打包成单文件 exe：python build.py（进程内完成，不派生子进程）"""
import os
import sys

# 让 PyInstaller 把「隔离子进程」退化为进程内调用，避免受限环境下 CreateProcess 被拒
sys._pyi_isolated_subprocess = True

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

DIST = os.path.join(ROOT, "dist")
BUILD = os.path.join(ROOT, "build")
ICON = os.path.join(ROOT, "assets", "icon.ico")

EXCLUDES = [
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
    "PySide6.QtWebChannel", "PySide6.QtQuick", "PySide6.QtQuick3D", "PySide6.QtQml",
    "PySide6.QtQuickWidgets", "PySide6.Qt3DCore", "PySide6.Qt3DRender",
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtCharts",
    "PySide6.QtDataVisualization", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtDesigner", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtBluetooth",
    "PySide6.QtPositioning", "PySide6.QtSerialPort", "PySide6.QtSensors",
    "PySide6.QtWebSockets", "PySide6.QtNetworkAuth", "PySide6.QtHelp",
    "tkinter", "unittest", "pydoc", "test", "lib2to3",
]


def main():
    console = "--console" in sys.argv
    name = "PCBoostDebug" if console else "PCBoost"

    if not os.path.isfile(ICON):
        from tools.make_icon import make
        print("生成图标:", make())

    # 进程内模式下 PySide6 钩子会重复创建 QCoreApplication 而报错，
    # 用一个空壳类顶替，钩子只用它抑制警告，不影响打包结果
    try:
        import PySide6.QtCore as _qc

        class _FakeApp:
            def __init__(self, *a, **k):
                pass

        _qc.QCoreApplication = _FakeApp
    except Exception as e:
        print("Qt 替身补丁失败:", e)

    import PyInstaller.__main__ as pim

    args = [
        "--noconfirm", "--clean",
        "--onefile",
        "--name", name,
        "--distpath", DIST,
        "--workpath", BUILD,
        "--specpath", BUILD,
        "--add-data", f"{os.path.join(ROOT, 'vendor', 'LHM')};LHM",
        "--add-data", f"{os.path.join(ROOT, 'assets', 'icon.ico')};assets",
        "--add-data", f"{os.path.join(ROOT, 'assets', 'logo.png')};assets",
        "--collect-all", "pythonnet",
        "--hidden-import", "clr_loader",
        "--hidden-import", "pythonnet",
    ]
    if console:
        args += ["--console"]
    else:
        args += ["--windowed", "--uac-admin"]
    if os.path.isfile(ICON):
        args += ["--icon", ICON]
    for m in EXCLUDES:
        args += ["--exclude-module", m]
    args.append(os.path.join(ROOT, "main.py"))

    print("开始打包…")
    pim.run(args)

    exe = os.path.join(DIST, name + ".exe")
    if os.path.isfile(exe):
        print(f"\n完成：{exe}  ({os.path.getsize(exe) / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
