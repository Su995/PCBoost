"""替换 Release 里的安装包（先删旧 asset 再传新的）

因为 v1.0.0 同名 asset 不能覆盖，需要先删。
"""
import json
import os
import urllib.error
import urllib.request

API = "https://api.github.com"
UPLOAD = "https://uploads.github.com"
OWNER, REPO, TAG = "Su995", "PCBoost", "v1.0.0"
EXE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "dist", "PCBoost-Setup-1.0.0.exe")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("需要 GITHUB_TOKEN")


def call(base, method, path, body=None, raw=None, ok=(200, 201, 204)):
    data = raw if raw is not None else (
        json.dumps(body).encode("utf-8") if body is not None else None)
    req = urllib.request.Request(
        base + path, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": "PCBoost-release",
                 "Content-Type": ("application/octet-stream" if raw is not None
                                  else "application/json")})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            txt = r.read()
            return r.status, (json.loads(txt) if txt else {})
    except urllib.error.HTTPError as e:
        txt = e.read()
        try:
            payload = json.loads(txt)
        except Exception:
            payload = {"raw": txt[:300].decode("utf-8", "replace")}
        if e.code in ok:
            return e.code, payload
        return e.code, payload


def main():
    st, rel = call(API, "GET", f"/repos/{OWNER}/{REPO}/releases/tags/{TAG}")
    if st != 200:
        raise SystemExit(f"读 Release 失败 {st}: {rel}")

    for a in rel.get("assets", []):
        if a["name"] == os.path.basename(EXE):
            st, _ = call(API, "DELETE", f"/repos/{OWNER}/{REPO}/releases/assets/{a['id']}")
            print(f"已删除旧 asset {a['name']}  (下载 {a['download_count']} 次)")

    with open(EXE, "rb") as f:
        raw = f.read()
    st, asset = call(UPLOAD, "POST",
                     f"/repos/{OWNER}/{REPO}/releases/{rel['id']}/assets"
                     f"?name={os.path.basename(EXE)}",
                     raw=raw)
    if st not in (200, 201):
        raise SystemExit(f"上传失败 {st}: {asset}")
    print(f"已上传修复版 {len(raw) / 1048576:.1f} MB")
    print(asset["browser_download_url"])


if __name__ == "__main__":
    main()
