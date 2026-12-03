"""垃圾扫描与清理：只碰白名单目录里的临时文件"""
import ctypes
import os
import shutil
import time

CREATE_NO_WINDOW = 0x08000000
USER_TEMP = os.environ.get("TEMP", "")
LOCAL = os.environ.get("LOCALAPPDATA", "")
ROAMING = os.environ.get("APPDATA", "")

# (名称, 路径, 过滤模式)  pattern=None 表示整个目录内容
TARGETS = [
    ("用户临时文件", USER_TEMP, None),
    ("系统临时文件", r"C:\Windows\Temp", None),
    ("Windows 更新缓存", r"C:\Windows\SoftwareDistribution\Download", None),
    ("缩略图缓存", os.path.join(LOCAL, r"Microsoft\Windows\Explorer"), ("thumbcache_", "iconcache_")),
    ("崩溃转储", os.path.join(LOCAL, "CrashDumps"), None),
    ("Edge 浏览器缓存", os.path.join(LOCAL, r"Microsoft\Edge\User Data\Default\Cache"), None),
    ("Chrome 浏览器缓存", os.path.join(LOCAL, r"Google\Chrome\User Data\Default\Cache"), None),
    ("微信临时文件", os.path.join(ROAMING, r"Tencent\WeChat\Temp"), None),
]

# 绝不触碰的目录
PROTECTED = {os.path.abspath(p) for p in filter(None, [USER_TEMP, LOCAL, ROAMING])}


def _walk_size(path, patterns=None, budget=None):
    """返回 (字节数, 文件数)；budget 为截止时间戳"""
    total = 0
    count = 0
    stack = [path]
    while stack:
        if budget and time.time() > budget:
            break
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            if patterns and not e.name.startswith(patterns):
                                continue
                            total += e.stat(follow_symlinks=False).st_size
                            count += 1
                    except (OSError, PermissionError):
                        continue
        except (OSError, PermissionError):
            continue
    return total, count


def recycle_bin_size():
    class SHQUERYRBINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_ulong),
                    ("i64Size", ctypes.c_longlong),
                    ("i64NumItems", ctypes.c_longlong)]

    try:
        info = SHQUERYRBINFO()
        info.cbSize = ctypes.sizeof(info)
        ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        return int(info.i64Size), int(info.i64NumItems)
    except Exception:
        return 0, 0


def empty_recycle_bin():
    try:
        flags = 0x1 | 0x2 | 0x4          # 不确认 + 不显示进度 + 不显示声音
        hr = ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, flags)
        # S_OK(0) = 清空成功；S_FALSE(1) = 本来就是空的，也算成功
        return hr in (0, 1)
    except Exception:
        return False


def scan(progress=None):
    """扫描所有目标，返回 [{name,path,size,count,special}]"""
    items = []
    budget = time.time() + 25
    for name, path, patterns in TARGETS:
        if progress:
            progress(name)
        if not path or not os.path.isdir(path):
            continue
        size, count = _walk_size(path, patterns, budget)
        if count:
            items.append({"name": name, "path": path, "size": size,
                          "count": count, "special": False,
                          "patterns": patterns})

    size, count = recycle_bin_size()
    if count:
        items.append({"name": "回收站", "path": "", "size": size,
                      "count": count, "special": True})
    return items


def _clear_dir(path, patterns=None):
    freed = 0
    failed = 0
    if not os.path.isdir(path):
        return 0, 0
    try:
        entries = list(os.scandir(path))
    except OSError:
        return 0, 0
    for entry in entries:
        try:
            if patterns and not entry.name.startswith(patterns):
                continue
            if entry.is_dir(follow_symlinks=False):
                real = os.path.abspath(entry.path)
                if real in PROTECTED:
                    continue
                size, _ = _walk_size(entry.path)
                shutil.rmtree(entry.path, ignore_errors=True)
                if not os.path.exists(entry.path):
                    freed += size
                else:
                    failed += 1
            else:
                size = entry.stat(follow_symlinks=False).st_size
                os.remove(entry.path)
                freed += size
        except (OSError, PermissionError):
            failed += 1
    return freed, failed


def clean(items):
    """清理给定项，返回 (释放字节, 失败数)"""
    freed = 0
    failed = 0
    for it in items:
        if it.get("special"):
            if empty_recycle_bin():
                freed += it["size"]
            continue
        f, bad = _clear_dir(it["path"], it.get("patterns"))
        freed += f
        failed += bad
    return freed, failed


def trim_working_sets():
    """把空闲进程的工作集换出，返回 (处理进程数, 减少字节)"""
    import psutil
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    QUERY = 0x0400
    SET_QUOTA = 0x0100
    before = psutil.virtual_memory().used
    done = 0
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
        try:
            info = p.info
            mi = info["memory_info"]
            if mi is None or mi.rss < 80 * 1024 * 1024:
                continue
            if (info["cpu_percent"] or 0) > 1.0:
                continue
            h = kernel32.OpenProcess(QUERY | SET_QUOTA, False, info["pid"])
            if h:
                if kernel32.EmptyWorkingSet(h):
                    done += 1
                kernel32.CloseHandle(h)
        except Exception:
            continue
    after = psutil.virtual_memory().used
    return done, max(0, before - after)
