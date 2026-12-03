"""把官网发布到 GitHub Pages，并把仓库主页链接指向它

做三件事：
  1. 把 docs/index.html 推到仓库（Git Data API，单个 blob）
  2. 把仓库设为 public —— 免费账号的 Pages 只对公开仓库开放
  3. 开启 Pages（source = main:/docs），并把仓库 homepage 设为官网地址

令牌从 GITHUB_TOKEN 环境变量读；仓库公开后，官网地址：
    https://<owner>.github.io/<repo>/

用法：
    set GITHUB_TOKEN=ghp_xxx
    python tools/publish_site.py
"""
import base64
import json
import os
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER, REPO, BRANCH = "Su995", "PCBoost", "main"
SITE_FILE = os.path.join(ROOT, "docs", "index.html")
README_FILE = os.path.join(ROOT, "README.md")
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("需要 GITHUB_TOKEN 环境变量")


def api(method, path, body=None, ok=(200, 201, 204)):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "PCBoost-publish-site",
            "Content-Type": "application/json",
        })
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {"raw": raw[:300].decode("utf-8", "replace")}
        if e.code in ok:
            return e.code, payload
        return e.code, payload


def head_sha():
    st, body = api("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/{BRANCH}")
    if st != 200:
        raise SystemExit(f"读分支失败 {st}: {body}")
    return body["object"]["sha"]


def push_site():
    parent = head_sha()
    st, head_commit = api("GET", f"/repos/{OWNER}/{REPO}/commits/{parent}")
    if st != 200:
        raise SystemExit(f"读 commit 失败 {st}: {head_commit}")
    base_tree_sha = head_commit["commit"]["tree"]["sha"]

    tree = []
    for path, label in ((SITE_FILE, "docs/index.html"),
                        (README_FILE, "README.md")):
        with open(path, "rb") as f:
            content = base64.b64encode(f.read()).decode("ascii")
        st, blob = api("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
                       {"content": content, "encoding": "base64"})
        if st not in (200, 201):
            raise SystemExit(f"建 blob 失败 {label} {st}: {blob}")
        tree.append({"path": label, "mode": "100644",
                     "type": "blob", "sha": blob["sha"]})

    st, newtree = api("POST", f"/repos/{OWNER}/{REPO}/git/trees",
                      {"tree": tree, "base_tree": base_tree_sha})
    if st not in (200, 201):
        raise SystemExit(f"建 tree 失败 {st}: {newtree}")

    st, commit = api("POST", f"/repos/{OWNER}/{REPO}/git/commits", {
        "message": "新增官网详情页，开启 GitHub Pages",
        "tree": newtree["sha"], "parents": [parent]})
    if st not in (200, 201):
        raise SystemExit(f"建 commit 失败 {st}: {commit}")

    st, _ = api("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/{BRANCH}",
                {"sha": commit["sha"]})
    if st != 200:
        raise SystemExit(f"更新分支失败 {st}")
    print(f"已推送 docs/index.html + README.md  提交 {commit['sha'][:7]}")


def make_public():
    st, repo = api("PATCH", f"/repos/{OWNER}/{REPO}", {"private": False})
    if st != 200:
        raise SystemExit(f"设为公开失败 {st}: {repo}")
    print("仓库已设为公开（免费账号 Pages 的前提）")


def enable_pages(site_url):
    st, pages = api("GET", f"/repos/{OWNER}/{REPO}/pages")
    if st == 200:
        print(f"Pages 已存在，状态：{pages.get('status')}")
        return
    st, pages = api("POST", f"/repos/{OWNER}/{REPO}/pages", {
        "build_type": "legacy",
        "source": {"branch": BRANCH, "path": "/docs"}})
    if st not in (200, 201):
        raise SystemExit(f"开启 Pages 失败 {st}: {pages}")
    print("已提交 Pages 构建请求")

    # 等构建完成（最多 90 秒）
    for _ in range(30):
        time.sleep(3)
        st, p = api("GET", f"/repos/{OWNER}/{REPO}/pages")
        status = p.get("status", "?")
        print(f"  Pages 状态：{status}")
        if status == "built":
            break
        if status in ("build_error",):
            raise SystemExit(f"Pages 构建失败：{p}")
    else:
        print("  构建仍在进行，稍后会自动完成")


def set_homepage(site_url):
    st, repo = api("PATCH", f"/repos/{OWNER}/{REPO}", {"homepage": site_url})
    if st != 200:
        raise SystemExit(f"设置 homepage 失败 {st}: {repo}")
    print(f"仓库 homepage 已设为 {site_url}")


def main():
    site_url = f"https://{OWNER.lower()}.github.io/{REPO}/"
    print(f"目标官网：{site_url}\n")
    push_site()
    make_public()
    enable_pages(site_url)
    set_homepage(site_url)
    print(f"\n完成！打开 {site_url} 查看")
    print("GitHub 仓库右侧 About 区也会显示这个网址")


if __name__ == "__main__":
    main()
