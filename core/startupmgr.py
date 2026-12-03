"""开机启动项：注册表 Run 项 + 启动文件夹"""
import json
import os
import shutil
import winreg

from .util import app_data_dir

BACKUP_KEY = r"Software\PCBoost\DisabledStartup"
RUN_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

FILE_ATTRIBUTE_HIDDEN = 0x2
FILE_ATTRIBUTE_SYSTEM = 0x4

SOURCES = [
    ("HKCU", winreg.HKEY_CURRENT_USER, 0, "当前用户"),
    ("HKLM", winreg.HKEY_LOCAL_MACHINE, 0, "所有用户"),
    ("HKLM32", winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY, "所有用户(32位)"),
]

FOLDERS = [
    ("用户启动文件夹", os.path.join(os.environ.get("APPDATA", ""),
                                    r"Microsoft\Windows\Start Menu\Programs\Startup")),
    ("公共启动文件夹", os.path.join(os.environ.get("PROGRAMDATA", ""),
                                    r"Microsoft\Windows\Start Menu\Programs\Startup")),
]

# 启动文件夹里混着的系统文件，不是启动项。
# desktop.ini 是资源管理器用来存文件夹图标/视图的，两个启动文件夹各有一份，
# 不过滤就会在列表里出现两条莫名其妙的 "desktop"。
SKIP_FILES = {"desktop.ini", "thumbs.db", ".ds_store", "iconcache.db"}

# 建议禁用的关键词（远程控制、更新器、助手类）
SUGGEST_OFF = ("sunlogin", "awesun", "向日葵", "todesk", "teamviewer", "anydesk",
               "updater", "update", "helper", "assistant", "daemon", "launcher")


def _disabled_dir():
    d = os.path.join(app_data_dir(), "disabled_startup")
    os.makedirs(d, exist_ok=True)
    return d


def _index_path():
    return os.path.join(_disabled_dir(), "index.json")


def _load_index():
    try:
        with open(_index_path(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_index(idx):
    try:
        with open(_index_path(), "w", encoding="utf-8") as f:
            json.dump(idx, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _recommend(name):
    low = name.lower()
    return "建议禁用" if any(k in low for k in SUGGEST_OFF) else "保持现状"


def list_items():
    items = []

    # --- 注册表 ---
    for tag, root, extra, label in SOURCES:
        try:
            key = winreg.OpenKey(root, RUN_PATH, 0, winreg.KEY_READ | extra)
        except OSError:
            continue
        i = 0
        while True:
            try:
                name, value, _ = winreg.EnumValue(key, i)
            except OSError:
                break
            i += 1
            items.append({
                "id": f"reg|{tag}|{name}",
                "name": name,
                "cmd": value,
                "source": label,
                "kind": "reg",
                "tag": tag,
                "enabled": True,
                "recommend": _recommend(name),
            })
        winreg.CloseKey(key)

    # --- 已禁用的注册表项 ---
    for tag, root, extra, label in SOURCES:
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 f"{BACKUP_KEY}\\{tag}", 0, winreg.KEY_READ)
        except OSError:
            continue
        i = 0
        while True:
            try:
                name, value, _ = winreg.EnumValue(key, i)
            except OSError:
                break
            i += 1
            items.append({
                "id": f"reg|{tag}|{name}",
                "name": name,
                "cmd": value,
                "source": label,
                "kind": "reg",
                "tag": tag,
                "enabled": False,
                "recommend": _recommend(name),
            })
        winreg.CloseKey(key)

    # --- 启动文件夹 ---
    idx = _load_index()
    for label, folder in FOLDERS:
        if not folder or not os.path.isdir(folder):
            continue
        try:
            for entry in os.scandir(folder):
                if not entry.is_file():
                    continue
                low = entry.name.lower()
                if low in SKIP_FILES or low.startswith("~$"):
                    continue
                # 隐藏/系统属性的文件也不是用户放的启动项
                try:
                    if entry.stat(follow_symlinks=False).st_file_attributes & (
                            FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM):
                        continue
                except OSError:
                    pass
                items.append({
                    "id": f"dir|{label}|{entry.name}",
                    "name": os.path.splitext(entry.name)[0],
                    "cmd": entry.path,
                    "source": label,
                    "kind": "dir",
                    "tag": label,
                    "enabled": True,
                    "recommend": _recommend(entry.name),
                })
        except OSError:
            pass

    for key, meta in idx.items():
        items.append({
            "id": key,
            "name": os.path.splitext(os.path.basename(meta["name"]))[0],
            "cmd": meta["orig"],
            "source": meta["label"],
            "kind": "dir",
            "tag": meta["label"],
            "enabled": False,
            "recommend": _recommend(meta["name"]),
        })

    items.sort(key=lambda x: (not x["enabled"], x["name"].lower()))
    return items


def _reg_key(root, path, extra, write=False):
    access = (winreg.KEY_WRITE if write else winreg.KEY_READ) | extra
    return winreg.CreateKeyEx(root, path, 0, access) if write else winreg.OpenKey(root, path, 0, access)


def set_enabled(item, enabled):
    """返回 (成功, 提示)"""
    if item["kind"] == "reg":
        tag = item["tag"]
        src = next(s for s in SOURCES if s[0] == tag)
        _, root, extra, _ = src
        try:
            if enabled:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    f"{BACKUP_KEY}\\{tag}", 0, winreg.KEY_READ) as bk:
                    value, _ = winreg.QueryValueEx(bk, item["name"])
                with _reg_key(root, RUN_PATH, extra, write=True) as k:
                    winreg.SetValueEx(k, item["name"], 0, winreg.REG_SZ, value)
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                    f"{BACKUP_KEY}\\{tag}", 0, winreg.KEY_WRITE) as bk:
                    winreg.DeleteValue(bk, item["name"])
                return True, "已恢复开机启动"
            else:
                with _reg_key(root, RUN_PATH, extra) as k:
                    value, _ = winreg.QueryValueEx(k, item["name"])
                with _reg_key(winreg.HKEY_CURRENT_USER,
                              f"{BACKUP_KEY}\\{tag}", 0, write=True) as bk:
                    winreg.SetValueEx(bk, item["name"], 0, winreg.REG_SZ, value)
                with _reg_key(root, RUN_PATH, extra, write=True) as k:
                    winreg.DeleteValue(k, item["name"])
                return True, "已禁用开机启动"
        except PermissionError:
            return False, "权限不足，请以管理员身份运行"
        except FileNotFoundError:
            return False, "注册表项已不存在"
        except OSError as e:
            return False, f"操作失败：{e}"

    # 启动文件夹
    idx = _load_index()
    try:
        if enabled:
            meta = idx.get(item["id"])
            if not meta:
                return False, "备份丢失"
            os.makedirs(meta["folder"], exist_ok=True)
            shutil.move(os.path.join(_disabled_dir(), meta["stored"]), meta["orig"])
            idx.pop(item["id"], None)
            _save_index(idx)
            return True, "已恢复开机启动"
        else:
            orig = item["cmd"]
            folder = os.path.dirname(orig)
            stored = f"{abs(hash(item['id']))}_{os.path.basename(orig)}"
            shutil.move(orig, os.path.join(_disabled_dir(), stored))
            idx[item["id"]] = {"orig": orig, "stored": stored,
                               "folder": folder, "name": os.path.basename(orig),
                               "label": item["tag"]}
            _save_index(idx)
            return True, "已禁用开机启动"
    except PermissionError:
        return False, "权限不足，请以管理员身份运行"
    except OSError as e:
        return False, f"操作失败：{e}"
