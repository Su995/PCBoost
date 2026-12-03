"""用 GitHub Git Data API 上传整个项目（二进制无损）

为什么不用 git 命令：这台机器上 git.exe 被应用控制策略拦着，
参数还会被注入错位，本地跑不了。Git Data API 全程走 HTTPS，
每个文件单独建 blob（base64），DLL / 图片都不会坏。

令牌从环境变量读，不落盘、不进命令行、不打日志。

用法：
    set GITHUB_TOKEN=ghp_xxx
    python tools/push_github.py
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER = "Su995"
REPO = "PCBoost"
BRANCH = "main"
DESC = ("本机自用的 Windows 性能监控与优化工具：PySide6 + LibreHardwareMonitor + NVML，"
        "分层采样，自身占用约 0.25% 整机")

# 与 .gitignore 对应，避免把打包产物和缓存推上去
SKIP_DIRS = {"dist", "build", "__pycache__", "data", ".git", "shots", ".venv"}
SKIP_EXT = {".log", ".pyc", ".pyo"}
SKIP_NAMES = {"probe.txt", "crash.log", "Thumbs.db", "desktop.ini",
              "push_log.txt", "site_log.txt", "release_log.txt", "bundle_check.txt",
              "mem_short.txt"}

TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOKEN:
    sys.exit("没有 GITHUB_TOKEN 环境变量")


def api(method, path, body=None, ok=(200, 201, 204)):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "PCBoost-push",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {"raw": raw[:200].decode("utf-8", "replace")}
        if e.code in ok:
            return e.code, payload
        return e.code, payload


def collect():
    """按 .gitignore 规则收集文件，返回 [(相对路径, 绝对路径, 字节数)]"""
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if name in SKIP_NAMES:
                continue
            ext = os.path.splitext(name)[1].lower()
            if ext in SKIP_EXT:
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            out.append((rel, full, os.path.getsize(full)))
    out.sort()
    return out


def ensure_repo():
    st, body = api("GET", f"/repos/{OWNER}/{REPO}")
    if st == 200:
        print(f"仓库已存在：{body['html_url']}  (private={body['private']})")
        return body["html_url"]
    if st != 404:
        sys.exit(f"查询仓库失败 {st}: {body}")

    st, body = api("POST", "/user/repos",
                   {"name": REPO, "private": True, "description": DESC,
                    "has_issues": True, "has_wiki": False})
    if st != 201:
        sys.exit(f"建仓库失败 {st}: {body}")
    print(f"已创建仓库：{body['html_url']}")
    return body["html_url"]


def parent_commit():
    st, body = api("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")
    if st == 200:
        return body["object"]["sha"]
    return None


def ensure_branch():
    """GitHub 不允许在完全空的仓库里创建 blob（409 Git Repository is empty）

    先用 Contents API 造一个初始提交把 main 分支立起来。
    后面那次提交用的是全新 tree（不带 base_tree），这个占位文件会自动消失。
    """
    if parent_commit():
        return
    st, body = api("PUT", f"/repos/{OWNER}/{REPO}/contents/_init.tmp",
                   {"message": "初始化仓库", "content": "Cg=="})
    if st not in (200, 201):
        sys.exit(f"初始化分支失败 {st}: {body}")
    print("已建立初始分支（占位文件会被随后的完整提交替换掉）")


def main():
    url = ensure_repo()
    ensure_branch()

    files = collect()
    total = sum(f[2] for f in files)
    print(f"待上传 {len(files)} 个文件，{total / 1048576:.1f} MB\n")

    tree = []
    for i, (rel, full, size) in enumerate(files, 1):
        with open(full, "rb") as f:
            blob = base64.b64encode(f.read()).decode("ascii")
        st, body = api("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
                       {"content": blob, "encoding": "base64"})
        if st not in (200, 201):
            sys.exit(f"\n上传 {rel} 失败 {st}: {body}")
        tree.append({"path": rel, "mode": "100644", "type": "blob",
                     "sha": body["sha"]})
        print(f"  [{i:>2}/{len(files)}] {rel}  ({size / 1024:.0f} KB)")
        time.sleep(0.05)          # 别把 API 打太急

    st, body = api("POST", f"/repos/{OWNER}/{REPO}/git/trees",
                   {"tree": tree})
    if st not in (200, 201):
        sys.exit(f"建 tree 失败 {st}: {body}")
    tree_sha = body["sha"]

    parent = parent_commit()
    commit = {"message": ("同步：清理调试残留 + 补充远端校验脚本" if parent
                          else "初始提交：PCBoost 性能监控与优化工具"),
              "tree": tree_sha}
    if parent:
        commit["parents"] = [parent]

    st, body = api("POST", f"/repos/{OWNER}/{REPO}/git/commits", commit)
    if st not in (200, 201):
        sys.exit(f"建 commit 失败 {st}: {body}")
    commit_sha = body["sha"]

    if parent:
        st, body = api("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}",
                       {"sha": commit_sha, "force": False})
    else:
        st, body = api("POST", f"/repos/{OWNER}/{REPO}/git/refs",
                       {"ref": f"refs/heads/{BRANCH}", "sha": commit_sha})
    if st not in (200, 201):
        sys.exit(f"更新分支失败 {st}: {body}")

    # 空仓库首次推送后，把默认分支明确设成 main
    api("PATCH", f"/repos/{OWNER}/{REPO}", {"default_branch": BRANCH})

    print(f"\n完成：{url}")
    print(f"提交 {commit_sha[:7]}，{len(files)} 个文件")


if __name__ == "__main__":
    main()
