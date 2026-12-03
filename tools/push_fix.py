"""把修复后的 installer.iss 推到仓库（用 PAT，连接器没有写权限）"""
import base64
import json
import os
import urllib.request

API = "https://api.github.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER, REPO, BRANCH = "Su995", "PCBoost", "main"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("需要 GITHUB_TOKEN")


def api(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "PCBoost-push",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=90) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else {}


parent = api("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")["object"]["sha"]
commit = api("GET", f"/repos/{OWNER}/{REPO}/commits/{parent}")
base_tree = commit["commit"]["tree"]["sha"]

with open(os.path.join(ROOT, "installer.iss"), "rb") as f:
    blob = api("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
               {"content": base64.b64encode(f.read()).decode(),
                "encoding": "base64"})

tree = api("POST", f"/repos/{OWNER}/{REPO}/git/trees", {
    "tree": [{"path": "installer.iss", "mode": "100644",
              "type": "blob", "sha": blob["sha"]}],
    "base_tree": base_tree})
new = api("POST", f"/repos/{OWNER}/{REPO}/git/commits", {
    "message": "修复安装完成自动启动报 740：Run 段改用 shellexec",
    "tree": tree["sha"], "parents": [parent]})
api("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}", {"sha": new["sha"]})
print("已推送，提交", new["sha"][:7])
