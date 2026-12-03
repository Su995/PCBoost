"""Windows 服务管理：读取启动类型、按组批量开关"""
import json

from .util import run_hidden, is_admin

GROUPS = [
    ("打印机、扫描仪和传真", ["spooler", "PrintNotify"]),
    ("蓝牙", ["bthserv", "BTAGService", "BthAvctpSvc", "BluetoothUserService", "bthhfsrv"]),
    ("VPN 和代理", ["RasMan", "IKEEXT", "PolicyAgent", "WinHttpAutoProxySvc", "NcaSvc", "SstpSvc"]),
    ("本地网络共享", ["LanmanServer", "LanmanWorkstation", "FDResPub", "SSDPSRV",
                     "upnphost", "fdPHost", "HomeGroupListener"]),
    ("远程控制", ["TermService", "UmRdpService", "SessionEnv", "RemoteRegistry", "RpcLocator"]),
    ("Windows 诊断与反馈", ["DiagTrack", "dmwappushservice", "DPS", "WdiServiceHost",
                            "WdiSystemHost", "WerSvc"]),
    ("虚拟化 Hyper-V", ["vmms", "vmcompute", "HvHost", "vmicheartbeat", "vmicvss",
                        "vmickvpexchange", "vmicshutdown", "vmicguestinterface",
                        "vmicrdv", "vmictimeschedule", "vmictimesync"]),
]

PS_LIST = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "Get-CimInstance Win32_Service | "
    "Select-Object Name,DisplayName,State,StartMode,PathName | ConvertTo-Json -Compress"
)


def list_services():
    out = run_hidden(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_LIST],
                     timeout=25)
    out = out.strip()
    if not out:
        return []
    try:
        data = json.loads(out)
    except Exception:
        return []
    if isinstance(data, dict):
        data = [data]
    rows = []
    for d in data:
        rows.append({
            "name": d.get("Name") or "",
            "display": d.get("DisplayName") or d.get("Name") or "",
            "state": d.get("State") or "",
            "mode": d.get("StartMode") or "",
            "path": d.get("PathName") or "",
        })
    return rows


def build_groups(services):
    """把服务归入预设分组，只返回有服务的组"""
    by_name = {s["name"].lower(): s for s in services}
    result = []
    used = set()
    for title, names in GROUPS:
        members = []
        for n in names:
            s = by_name.get(n.lower())
            if s:
                members.append(s)
                used.add(s["name"].lower())
        if members:
            result.append({"title": title, "members": members})
    return result, used


def set_start_type(name, mode):
    """mode: auto / demand / disabled"""
    if not is_admin():
        return False, "需要管理员权限"
    out = run_hidden(["sc.exe", "config", name, "start=", mode], timeout=15)
    low = out.lower()
    if "success" in low or "成功" in out:
        return True, "已更新"
    return False, out.strip()[:160] or "操作失败"


def start_service(name):
    out = run_hidden(["sc.exe", "start", name], timeout=20)
    return "success" in out.lower() or "成功" in out


def stop_service(name):
    out = run_hidden(["sc.exe", "stop", name], timeout=20)
    return "success" in out.lower() or "成功" in out
