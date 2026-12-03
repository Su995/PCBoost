"""创建 v1.0.0 Release 并上传安装包

安装包通过 Release 分发，官网下载按钮指向这个地址。
令牌从 GITHUB_TOKEN 读。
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


def call(base, method, path, body=None, raw=None, ctype="application/json",
         ok=(200, 201, 204)):
    data = None
    if raw is not None:
        data = raw
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        base + path, data=data, method=method,
        headers={"Authorization": f"Bearer {TOKEN}",
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": "PCBoost-release",
                 "Content-Type": ctype})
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
    st, rel = call(API, "POST", f"/repos/{OWNER}/{REPO}/releases", {
        "tag_name": TAG,
        "name": "PCBoost 1.0.0",
        "body": ("本机自用的 Windows 性能监控与优化工具。\n\n"
                 "· 官网：https://su995.github.io/PCBoost/\n"
                 "· 五页功能：硬件监控 / 首页 / 进程调优 / 开机启动 / 服务管理\n"
                 "· 整机 CPU 占用约 0.25%，常驻内存约 220 MB\n\n"
                 "需要 Windows 10/11 x64 + 管理员权限。"),
        "draft": False,
        "prerelease": False,
    }, ok=(200, 201, 422))
    if st == 422:
        st, rel = call(API, "GET", f"/repos/{OWNER}/{REPO}/releases/tags/{TAG}")
        if st != 200:
            raise SystemExit(f"Release 已存在但读取失败 {st}: {rel}")
        print("Release 已存在，复用")
    elif st not in (200, 201):
        raise SystemExit(f"建 Release 失败 {st}: {rel}")
    else:
        print(f"已创建 Release {TAG}")

    name = os.path.basename(EXE)
    with open(EXE, "rb") as f:
        raw = f.read()
    st, asset = call(UPLOAD, "POST",
                     f"/repos/{OWNER}/{REPO}/releases/{rel['id']}/assets"
                     f"?name={name}",
                     raw=raw, ctype="application/octet-stream", ok=(200, 201))
    if st not in (200, 201):
        raise SystemExit(f"上传安装包失败 {st}: {asset}")
    print(f"已上传 {name}  {len(raw) / 1048576:.1f} MB")
    print(f"下载：{asset['browser_download_url']}")


if __name__ == "__main__":
    main()
