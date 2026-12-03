"""通用格式化与系统工具"""
import os
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000


def run_hidden(args, timeout=8):
    """静默执行命令，返回 stdout 文本"""
    try:
        p = subprocess.run(
            args,
            capture_output=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        for enc in ("utf-8", "gbk", "latin-1"):
            try:
                return p.stdout.decode(enc, errors="strict")
            except Exception:
                continue
        return p.stdout.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def is_admin():
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def fmt_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(n)} B"
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def fmt_gb(n):
    return f"{(n or 0) / (1024 ** 3):.1f} GB"


def static_info():
    """不随采样变化的本机信息，只读一次"""
    import platform
    info = {"os": "-", "mem": 0, "arch": "-"}
    try:
        info["os"] = f"{platform.system()} {platform.release()}"
    except Exception:
        pass
    try:
        import psutil
        info["mem"] = psutil.virtual_memory().total
    except Exception:
        pass
    try:
        info["arch"] = platform.machine()
    except Exception:
        pass
    return info


def project_root():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def app_data_dir():
    """配置与日志优先放在程序目录，避免写系统盘"""
    for base in (os.path.join(project_root(), "data"),
                 os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PCBoost")):
        try:
            os.makedirs(base, exist_ok=True)
            probe = os.path.join(base, ".w")
            with open(probe, "w") as f:
                f.write("1")
            os.remove(probe)
            return base
        except OSError:
            continue
    return os.path.expanduser("~")


def lhm_dir():
    """传感器组件目录：打包后优先用内置副本，开发时用工程 vendor"""
    if getattr(sys, "frozen", False):
        for p in (os.path.join(getattr(sys, "_MEIPASS", ""), "LHM"),
                  os.path.join(project_root(), "LHM")):
            if os.path.isdir(p):
                return p
    p = os.path.join(project_root(), "vendor", "LHM")
    if os.path.isdir(p):
        return p
    return os.path.join(app_data_dir(), "LHM")


def asset_path(name):
    """资源文件（图标等）：打包后在 _MEIPASS 里，开发时在 assets/"""
    cands = []
    if getattr(sys, "frozen", False):
        cands.append(os.path.join(getattr(sys, "_MEIPASS", ""), "assets", name))
        cands.append(os.path.join(project_root(), "assets", name))
    cands.append(os.path.join(project_root(), "assets", name))
    for p in cands:
        if os.path.isfile(p):
            return p
    return ""
