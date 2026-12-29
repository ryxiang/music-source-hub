#!/usr/bin/env python3
"""同步上游洛雪（LX Music）音源到本仓库。

上游清单：
  1. hebijunge/musicfree-plugins@master  -> lx/hebijunge/  （六源合一 lx.plugin.js + 上游订阅清单）
  2. baiji6/molanyinyueyuan@main         -> lx/molan/      （墨澜音乐源全部版本 js + LICENSE）

同时：
  - 生成根目录 lx-list.json（自建聚合订阅清单，链接指向本仓库自身）
  - 更新 README.md 中 <!-- SYNC:BEGIN --> ~ <!-- SYNC:END --> 区块（最近同步状态）
  - 写入 sources.json（同步元数据）

本地与 GitHub Actions 通用；下载走 urllib，自动遵循 HTTPS_PROXY/HTTP_PROXY 环境变量。
"""

import http.client
import io
import json
import re
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CN_TZ = timezone(timedelta(hours=8))

UPSTREAMS = [
    {
        "key": "hebijunge",
        "owner": "hebijunge",
        "repo": "musicfree-plugins",
        "branch": "master",
        # 上游路径 -> 本仓库目标路径（相对仓库根）
        "files": {
            "plugins/lx.plugin.js": "lx/hebijunge/lx.plugin.js",
            "lx-list.json": "lx/hebijunge/lx-list.json",
        },
        "copy_root_js": False,
        "copy_license": False,
    },
    {
        "key": "molan",
        "owner": "baiji6",
        "repo": "molanyinyueyuan",
        "branch": "main",
        "files": {},  # 根目录 *.js 全部按原名拷贝到 lx/molan/
        "copy_root_js": True,
        "copy_license": True,
        "dest_dir": "lx/molan",
        "latest_js": True,  # 额外生成 latest.js，始终指向最新版（稳定链接）
    },
    {
        "key": "lumen",
        "owner": "Miao-moe",
        "repo": "Lumen-Music-Source",
        "branch": "main",
        # 只同步洛雪 LX 版 lumen.js（同文件名原地更新，链接天然稳定）
        "files": {"lumen.js": "lx/lumen/lumen.js"},
        "copy_root_js": False,
        "copy_license": False,
    },
    {
        "key": "pdone",
        "owner": "pdone",
        "repo": "lx-music-source",
        "branch": "main",
        # 野花/野草/星海/非常刀：均无可用原始仓库（见 README 溯源说明），
        # 全网以 pdone 仓库为事实分发源头
        "files": {
            "flower/latest.js": "lx/flower/latest.js",
            "grass/latest.js": "lx/grass/latest.js",
            "xinghai/latest.js": "lx/xinghai/latest.js",
            "feichangdao/latest.js": "lx/feichangdao/latest.js",
        },
        "copy_root_js": False,
        "copy_license": False,
    },
    {
        "key": "xzh767",
        "owner": "xzh767",
        "repo": "lxmusic-source-all",
        "branch": "main",
        "files": {},
        "copy_root_js": False,
        "copy_license": False,
        # 宇宙音源：上游文件名带版本号（宇宙音源 v1.0.3.js），按版本号挑最新同步为 latest.js
        "pick_latest": {"prefix": "宇宙音源", "dest": "lx/cosmos/latest.js"},
    },
    {
        # fish_music：已找到官方站点（脚本内置更新接口实锤），直链同步
        "key": "fish",
        "type": "url",
        "url": "https://m-api.ceseet.me/script",
        "meta_url": "https://m-api.ceseet.me/version.json",
        "files": {"script": "lx/fish/latest.js"},
    },
]

MAX_RETRY = 3


def log(msg: str) -> None:
    print(msg, flush=True)


def http_get(url: str, timeout: int = 60) -> bytes:
    last_err = None
    for attempt in range(1, MAX_RETRY + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "music-source-hub-sync"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
            # HTTPException 覆盖 IncompleteRead / RemoteDisconnected 等中断场景
            last_err = e
            if attempt < MAX_RETRY:
                log(f"  下载失败({attempt}/{MAX_RETRY})，重试: {url} -> {e}")
    raise RuntimeError(f"下载失败（已重试 {MAX_RETRY} 次）: {url} -> {last_err}")


def fetch_latest_commit(owner: str, repo: str, branch: str) -> dict | None:
    """取上游分支最新 commit（仅用于记录元数据，失败不影响同步）。"""
    try:
        raw = http_get(f"https://api.github.com/repos/{owner}/{repo}/commits/{branch}", timeout=30)
        data = json.loads(raw.decode("utf-8"))
        return {
            "sha": data.get("sha"),
            "date": (data.get("commit") or {}).get("author", {}).get("date"),
        }
    except Exception as e:  # noqa: BLE001
        log(f"  获取 {owner}/{repo}@{branch} commit 信息失败（忽略）: {e}")
        return None


def fetch_upstream_tree(u: dict) -> dict:
    """拉取上游内容，返回 {上游相对路径: bytes}。

    type=url 型：直接 GET u['url'] 单文件（如 fish 官方站点直链），
    并尝试 u['meta_url']（版本元数据 JSON）供 commit 信息展示。
    """
    if u.get("type") == "url":
        log(f"拉取上游直链 {u['url']} ...")
        content = http_get(u["url"], timeout=120)
        meta = {}
        if u.get("meta_url"):
            try:
                meta = json.loads(http_get(u["meta_url"], timeout=60).decode("utf-8", "replace"))
            except Exception as e:
                log(f"  元数据获取失败（不阻断）: {e}")
        u["_meta"] = meta
        log(f"  已下载 {len(content) // 1024} KB" + (f"（官方版本 v{meta.get('version')}）" if meta.get("version") else ""))
        return {"script": content}
    url = f"https://codeload.github.com/{u['owner']}/{u['repo']}/tar.gz/refs/heads/{u['branch']}"
    log(f"拉取上游快照 {u['owner']}/{u['repo']}@{u['branch']} ...")
    blob = http_get(url, timeout=300)
    tree = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            # 去掉 tarball 顶层目录 {repo}-{branch}/
            name = member.name.split("/", 1)[1] if "/" in member.name else member.name
            tree[name] = tf.extractfile(member).read()
    log(f"  上游共 {len(tree)} 个文件（tarball {len(blob) // 1024} KB）")
    return tree


def parse_semver(text: str):
    nums = re.findall(r"\d+", text)
    return tuple(int(n) for n in nums) if nums else (0,)


def header_version(text: str) -> str:
    """从脚本头部读 @version：优先纯数字版本号，否则保留原文（如「夏·小满」）。"""
    m = re.search(r"@version\s*v?([0-9][0-9.]*)", text)
    if m:
        return m.group(1)
    m = re.search(r"@version\s*(.+)", text)
    return m.group(1).strip() if m else "unknown"


def header_field(text: str, field: str) -> str | None:
    m = re.search(rf"@{field}\s*(.+)", text)
    return m.group(1).strip() if m else None


def copy_upstream(u: dict, tree: dict) -> dict:
    """把选中的上游文件拷入本仓库，返回本次拷贝摘要（changed 表示内容是否有实际变化）。"""
    copied = []
    changed = False

    def write_if_needed(dest: Path, data: bytes) -> None:
        nonlocal changed
        if dest.exists() and dest.read_bytes() == data:
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        changed = True

    for src, dst in u["files"].items():
        if src not in tree:
            raise RuntimeError(f"上游 {u['owner']}/{u['repo']} 缺少预期文件: {src}，请检查上游结构是否变更")
        dest = REPO_ROOT / dst
        write_if_needed(dest, tree[src])
        copied.append(dst)
        log(f"  已同步 {src} -> {dst} ({len(tree[src]) // 1024} KB)")

    if u.get("pick_latest"):
        p = u["pick_latest"]
        candidates = sorted(
            (parse_semver(m.group(1)), m.group(1), n)
            for n in tree
            if n.startswith(p["prefix"])
            and n.endswith(".js")
            and (m := re.search(r"v?(\d+(?:\.\d+)+)", n))
        )
        if not candidates:
            raise RuntimeError(f"上游 {u['owner']}/{u['repo']} 找不到 {p['prefix']}*.js")
        _, latest_ver, latest_name = candidates[-1]
        dest = REPO_ROOT / p["dest"]
        write_if_needed(dest, tree[latest_name])
        copied.append(p["dest"])
        log(f"  已选 {latest_name} -> {p['dest']} (v{latest_ver})")

    if u.get("copy_root_js"):
        dest_dir = REPO_ROOT / u["dest_dir"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        js_names = sorted(n for n in tree if re.fullmatch(r"[^/]+\.js", n))
        if not js_names:
            raise RuntimeError(f"上游 {u['owner']}/{u['repo']} 根目录没有 js 文件")
        for name in js_names:
            write_if_needed(dest_dir / name, tree[name])
            copied.append(f"{u['dest_dir']}/{name}")
        log(f"  已同步 {len(js_names)} 个 js 文件 -> {u['dest_dir']}/ : {', '.join(js_names)}")

        if u.get("latest_js"):
            versions = sorted(
                (parse_semver(m.group(1)), m.group(1), n)
                for n in js_names
                if (m := re.search(r"v(\d+(?:\.\d+)*)", n))
            )
            if not versions:
                raise RuntimeError(f"上游 {u['owner']}/{u['repo']} 的 js 文件名都带不上版本号")
            _, latest_ver, latest_name = versions[-1]
            write_if_needed(dest_dir / "latest.js", tree[latest_name])
            copied.append(f"{u['dest_dir']}/latest.js")
            log(f"  latest.js <- {latest_name} (v{latest_ver})")

    if u.get("copy_license"):
        dest = REPO_ROOT / u["dest_dir"] / "LICENSE"
        if "LICENSE" in tree:
            write_if_needed(dest, tree["LICENSE"])
            copied.append(f"{u['dest_dir']}/LICENSE")
            log(f"  已同步 LICENSE -> {u['dest_dir']}/LICENSE")

    if u.get("type") == "url":
        meta = u.get("_meta") or {}
        commit = {
            "sha": str(meta.get("version") or "direct"),
            "date": str(meta.get("builtAt") or "unknown"),
        }
    else:
        commit = fetch_latest_commit(u["owner"], u["repo"], u["branch"])

    return {"copied": copied, "changed": changed, "commit": commit}


def detect_own_repo() -> str:
    """推断本仓库的 owner/name，用于生成指向自身的 raw 链接。"""
    env = None
    import os

    env = os.environ.get("GITHUB_REPOSITORY")
    if env:
        return env
    try:
        import subprocess

        out = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=REPO_ROOT, capture_output=True, text=True, timeout=20,
        )
        m = re.search(r"github\.com[:/](.+?)(?:\.git)?/?$", out.stdout.strip())
        if m:
            return m.group(1)
    except Exception:
        pass
    return "ryxiang/music-source-hub"


def build_aggregated_list(results: dict) -> list[dict]:
    """根据同步结果提取各音源元信息（版本、作者、描述）。"""
    entries = []

    # 六源合一：从 lx.plugin.js 头部读 @version / @author
    lx_js = (REPO_ROOT / "lx/hebijunge/lx.plugin.js").read_text(encoding="utf-8", errors="replace")
    entries.append({
        "key": "hebijunge",
        "name": "六源合一",
        "author": (header_field(lx_js, "author") or "hebijunge"),
        "version": header_version(lx_js),
        "description": "QQ音乐/网易云/酷狗/酷我/咪咕/汽水 六源合一的洛雪 LX 自定义源",
        "file": "lx/hebijunge/lx.plugin.js",
        "upstream": "hebijunge/musicfree-plugins",
    })

    # 墨澜：取版本号最高的 js
    molan_dir = REPO_ROOT / "lx/molan"
    versions = []
    for f in molan_dir.glob("*.js"):
        m = re.search(r"v(\d+(?:\.\d+)*)", f.name)
        if m:
            versions.append((parse_semver(m.group(1)), m.group(1), f.name))
    if not versions:
        raise RuntimeError("lx/molan 下没有可识别版本的墨澜 js 文件")
    versions.sort()
    _, latest_ver, _ = versions[-1]
    entries.append({
        "key": "molan",
        "name": "墨澜音乐源",
        "author": "白姬9527",
        "version": latest_ver,
        "description": "QQ/网易云/酷我/酷狗/咪咕 五平台 90+ 后端聚合，多后端轮询自动降级",
        "file": "lx/molan/latest.js",
        "upstream": "baiji6/molanyinyueyuan",
    })
    # 拾光（Lumen）：从 lumen.js 头部读 @version / @author
    lumen_js = (REPO_ROOT / "lx/lumen/lumen.js").read_text(encoding="utf-8", errors="replace")
    entries.append({
        "key": "lumen",
        "name": "拾光音源",
        "author": (header_field(lumen_js, "author") or "栀夏"),
        "version": header_version(lumen_js),
        "description": "聚合五平台、汽水音乐与 MF 转 LX 上游的自定义音源（支持 LX / MusicFree / 澜音）",
        "file": "lx/lumen/lumen.js",
        "upstream": "Miao-moe/Lumen-Music-Source",
    })

    # 宇宙音源：Toskysun，QQ 群分发，从 xzh767 收录池同步
    cosmos_js = (REPO_ROOT / "lx/cosmos/latest.js").read_text(encoding="utf-8", errors="replace")
    entries.append({
        "key": "cosmos",
        "name": "宇宙音源",
        "author": (header_field(cosmos_js, "author") or "Toskysun"),
        "version": header_version(cosmos_js),
        "description": "六平台聚合拼好源（作者 QQ 群 1064805856 分发，经 xzh767 收录池同步）",
        "file": "lx/cosmos/latest.js",
        "upstream": "xzh767/lxmusic-source-all",
        "upstream_key": "xzh767",
    })

    # 野花/野草/星海/非常刀/fish：查不到可用原始仓库，统一从 pdone 同步
    for key, cn_name, author, desc in [
        ("flower", "野花音源", "佚名（作者不明）",
         "网络流传的匿名闭源音源（私有 API 后端），可用性以实际为准"),
        ("grass", "野草音源", "佚名（作者不明）",
         "网络流传的匿名闭源音源（私有 API 后端），可用性以实际为准"),
        ("xinghai", "星海音乐源", None,
         "GDAPI/ChKSz API 聚合，全平台 24bit FLAC（作者官网已不可访问，经 pdone 收录池同步）"),
        ("feichangdao", "非常刀音源", None,
         "多 API 聚合音源（作者 Telegram 群 t.me/gydjlfk 分发，无公开仓库）"),
    ]:
        js = (REPO_ROOT / f"lx/{key}/latest.js").read_text(encoding="utf-8", errors="replace")
        entries.append({
            "key": key,
            "name": cn_name,
            "author": (author or header_field(js, "author") or "佚名（作者不明）"),
            "version": header_version(js),
            "description": desc,
            "file": f"lx/{key}/latest.js",
            "upstream": "pdone/lx-music-source",
            "upstream_key": "pdone",
        })

    # fish_music：官方站点直链（脚本内置更新接口实锤，官方已领先 pdone 多个版本）
    fish_js = (REPO_ROOT / "lx/fish/latest.js").read_text(encoding="utf-8", errors="replace")
    entries.append({
        "key": "fish",
        "name": "fish_music",
        "author": (header_field(fish_js, "author") or "大鱼吃小鱼"),
        "version": header_version(fish_js),
        "description": "全五源聚合音源（官方站点 m-api.ceseet.me 分发，TG 群 yus_share）",
        "file": "lx/fish/latest.js",
        "upstream": "m-api.ceseet.me",
        "upstream_url": "https://m-api.ceseet.me/",
        "upstream_key": "fish",
    })
    return entries


def write_outputs(results: dict, entries: list[dict]) -> dict:
    """生成根目录聚合订阅清单 + sources.json + README 自动区块。

    只有音源文件内容有实际变化时才刷新 last_sync 与上游 commit 信息，
    否则复用旧的 sources.json，保证上游没更新时本仓库零提交。
    """
    own = detect_own_repo()
    base = f"https://raw.githubusercontent.com/{own}/main"

    plugins = []
    for e in entries:
        plugins.append({
            "name": e["name"],
            "author": e["author"],
            "version": e["version"],
            "description": e["description"],
            "url": f"{base}/{urllib.parse.quote(e['file'])}",
        })
    (REPO_ROOT / "lx-list.json").write_text(
        json.dumps({"name": "洛雪音源聚合", "plugins": plugins},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    log(f"已生成 lx-list.json（{len(plugins)} 个音源，指向 {own}）")

    # 判断是否需要刷新时间戳与上游元数据
    changed = any(bool(v.get("changed")) for v in results.values())
    prev = {}
    if not changed:
        try:
            prev = json.loads((REPO_ROOT / "sources.json").read_text(encoding="utf-8"))
        except Exception:
            prev = {}
    if changed or not prev.get("last_sync"):
        now = datetime.now(CN_TZ).strftime("%Y-%m-%d %H:%M")
    else:
        now = prev["last_sync"]

    molan_count = len(list((REPO_ROOT / "lx/molan").glob("*.js")))
    sources = {
        "last_sync": now,
        "own_repo": own,
        "upstreams": {},
        "sources": [],
    }
    lines = [f"**最近同步**：{now}（UTC+8）", ""]
    key_to_u = {u["key"]: u for u in UPSTREAMS}
    for e in entries:
        ukey = e.get("upstream_key", e["key"])
        u = key_to_u[ukey]
        info = results[ukey]
        if changed or not prev.get("upstreams", {}).get(ukey):
            sha = (info.get("commit") or {}).get("sha") or "unknown"
            cdate = (info.get("commit") or {}).get("date") or "unknown"
        else:
            old = prev["upstreams"][ukey]
            sha = old.get("sha", "unknown")
            cdate = old.get("date", "unknown")
        sources["upstreams"][ukey] = {"repo": e["upstream"], "sha": sha, "date": cdate}
        sources["sources"].append({k: e[k] for k in ("key", "name", "version", "file", "upstream")})
        up_link = e.get("upstream_url") or f"https://github.com/{e['upstream']}"
        lines.append(
            f"- **{e['name']}** v{e['version']} · 上游 [{e['upstream']}]({up_link}) "
            f"`{sha[:8]}`（{cdate}）"
        )
    lines.append(f"- 墨澜历史版本共 {molan_count} 个文件，见 `lx/molan/`")

    # README 自动区块
    readme = REPO_ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    block = "\n".join(lines) + "\n"
    if "<!-- SYNC:BEGIN -->" in text and "<!-- SYNC:END -->" in text:
        text = re.sub(
            r"<!-- SYNC:BEGIN -->.*?<!-- SYNC:END -->",
            "<!-- SYNC:BEGIN -->\n" + block + "<!-- SYNC:END -->",
            text, flags=re.S,
        )
        readme.write_text(text, encoding="utf-8", newline="\n")
        log("已更新 README 同步状态区块")

    (REPO_ROOT / "sources.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    log("已写入 sources.json")
    return sources


HUB_PRIORITY = ["lumen", "cosmos", "xinghai", "feichangdao", "hebijunge", "molan", "flower", "grass", "fish"]


def update_hub_allinone(entries: list[dict]) -> None:
    """按仓库内实际音源清单更新 hub 聚合音源的 HUB_SOURCES 区块（确定性生成，保证本地与 CI 一致）。"""
    hub_path = REPO_ROOT / "lx/allinone/hub-allinone.js"
    if not hub_path.exists():
        return
    by_key = {e["key"]: e for e in entries}
    ordered = [by_key[k] for k in HUB_PRIORITY if k in by_key]
    ordered += [e for e in entries if e["key"] not in HUB_PRIORITY]
    base = f"https://raw.githubusercontent.com/{detect_own_repo()}/main"
    items = [
        {"id": e["key"], "name": e["name"], "url": f"{base}/{urllib.parse.quote(e['file'])}"}
        for e in ordered
    ]
    items_json = json.dumps(items, ensure_ascii=False, indent=2).replace("\n", "\n  ")
    block = (
        "/* HUB_SOURCES:BEGIN —— 此区块由 scripts/sync_upstream.py 自动维护，"
        "手工改动会在下次同步时被覆盖 */\n"
        f"  const HUB_SOURCES = {items_json}\n"
        "  /* HUB_SOURCES:END */"
    )
    text = hub_path.read_text(encoding="utf-8")
    new_text, n = re.subn(
        r"/\* HUB_SOURCES:BEGIN[\s\S]*?HUB_SOURCES:END \*/",
        lambda m: block,
        text,
        count=1,
    )
    if n != 1:
        raise RuntimeError("hub-allinone.js 中未找到 HUB_SOURCES 区块标记")
    if new_text != text:
        hub_path.write_text(new_text, encoding="utf-8", newline="\n")
        log(f"已更新聚合音源子源清单（{len(items)} 个子源）")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    results = {}
    for u in UPSTREAMS:
        tree = fetch_upstream_tree(u)
        results[u["key"]] = copy_upstream(u, tree)

    entries = build_aggregated_list(results)
    write_outputs(results, entries)
    update_hub_allinone(entries)
    log("\n同步完成 ✅" + ("（本次有内容更新）" if any(v.get("changed") for v in results.values()) else "（上游无变化）"))
    for e in entries:
        log(f"  {e['name']} 当前版本: v{e['version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
