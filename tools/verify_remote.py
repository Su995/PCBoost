"""核对远端仓库是否完整：文件数、体积、二进制大小是否与本地一致

令牌从 GITHUB_TOKEN 环境变量读。
"""
import json
import os
import urllib.error
import urllib.request

API = "https://api.github.com"
OWNER, REPO = "Su995", "PCBoost"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("需要 GITHUB_TOKEN")


def get(path):
    req = urllib.request.Request(
        API + path,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "PCBoost-verify"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


st, repo = get(f"/repos/{OWNER}/{REPO}")
print(f"仓库: {repo.get('html_url')}  private={repo.get('private')}  "
      f"默认分支={repo.get('default_branch')}")
print(f"仓库主页链接: {repo.get('homepage') or '未设置'}")

st, commits = get(f"/repos/{OWNER}/{REPO}/commits?per_page=3")
for c in commits:
    print(f"  提交 {c['sha'][:7]}  {c['commit']['message'].splitlines()[0]}")

st, tree = get(f"/repos/{OWNER}/{REPO}/git/trees/main?recursive=1")
blobs = [x for x in tree["tree"] if x["type"] == "blob"]
print(f"远端文件数: {len(blobs)}")
junk = [x["path"] for x in blobs
        if x["path"] in ("tools/probe_out.txt", "tools/extract_exe_icon.py")]
print(f"调试残留: {junk or '无'}")

root = r"E:\PCBoost"
checks = [
    "README.md", "main.py", "core/monitor.py", "ui/widgets.py",
    "assets/logo.png", "assets/icon.ico", "assets/icon_src.jpg",
    "vendor/LHM/LibreHardwareMonitorLib.dll",
    "vendor/LHM/HidSharp.dll",
]
print("\n关键文件体积比对（本地 / 远端）：")
bad = 0
for p in checks:
    local = os.path.getsize(os.path.join(root, p.replace("/", os.sep)))
    remote = next((x["size"] for x in blobs if x["path"] == p), None)
    ok = remote == local
    bad += not ok
    print(f"  {'[OK]' if ok else '[!!]'} {p:<45} {local:>8} / {remote}")

leftover = [x["path"] for x in blobs if x["path"].startswith("_init")]
print(f"\n初始占位文件残留: {leftover or '无'}")
print("结论: " + ("全部文件完整，二进制未损坏" if not bad and not leftover
                  else "有文件不一致，需要检查"))
