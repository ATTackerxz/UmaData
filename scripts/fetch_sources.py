#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""采集/抽取 UmaData 所需的原始数据到 raw/ 目录，并生成带哈希的来源清单。

支持两种后端：
  * local（默认）：从本机已存在的仓库快照中抽取，无需联网。
  * http        ：从 GitHub codeload 下载归档（需要联网，默认关闭）。

设计原则：
  * 原始数据只读落盘，不做任何清洗，清洗逻辑全部在 build_db.py 中。
  * 每个抽取出来的文件都记录 sha256 / 字节数 / 上游 commit / 抽取时间。
  * 幂等：重复执行时若哈希未变则跳过写入。
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import zipfile

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(REPO_ROOT, "raw")
MANIFEST_PATH = os.path.join(RAW_DIR, "_manifest.json")

DEFAULT_MIRROR = r"E:\UmaEngine\references\snapshots"

# 上游仓库与快照对应关系（commit 来自 snapshots/*.refs.txt 的实际抓取结果）
SOURCES = [
    {
        "key": "umasim",
        "name": "umasim (mee1080)",
        "kind": "simulator-data",
        "upstream": "https://github.com/mee1080/umasim",
        "archive_url": "https://codeload.github.com/mee1080/umasim/zip/2ddc3fdb1fe3ef7ad993dda83f49df4b0552e319",
        "branch": "main",
        "commit": "2ddc3fdb1fe3ef7ad993dda83f49df4b0552e319",
        "license": "AGPL-3.0-or-later",
        "server": "jp",
        "local_archive": "umasim-full.zip",
        "strip_prefix": "umasim-2ddc3fdb1fe3ef7ad993dda83f49df4b0552e319/",
        "out_dir": "umasim",
        "includes": [
            "data/*.txt",
            "data/*.md",
            "data/simulation/list.json",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/data/*.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/larc/*.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/uaf/*.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/Scenario.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/ScenarioCalculator.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/simulation2/SimulationEvents.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/simulation2/OutingEvents.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/simulation2/SimulationStateUpdater.kt",
            "core/src/commonMain/kotlin/io/github/mee1080/umasim/scenario/legend/*.kt",
            "race/src/commonMain/kotlin/io/github/mee1080/umasim/race/data/rawData.kt",
            "race/src/commonMain/kotlin/io/github/mee1080/umasim/race/data/constants.kt",
            "LICENSE",
            "README.md",
        ],
    },
    {
        "key": "umaai-master",
        "name": "UmaAi (hzyhhzy) master 分支",
        "kind": "simulator-data",
        "upstream": "https://github.com/hzyhhzy/UmaAi",
        "archive_url": "https://codeload.github.com/hzyhhzy/UmaAi/zip/e855d52e6bf7284269df84ab61aca4f687c19b26",
        "branch": "master",
        "commit": "e855d52e6bf7284269df84ab61aca4f687c19b26",
        "license": "MIT",
        "server": "cn",
        "local_dir": "master-source",
        "out_dir": "UmaAi-master",
        "includes": [
            "db/*.json",
            "UmaSimulator/GameDatabase/*",
            "UmaSimulator/Game/Game.h",
            "UmaSimulator/Game/Game.cpp",
            "UmaSimulator/SupportCard/*",
            "LICENSE.txt",
            "README.md",
        ],
    },
    {
        "key": "umaai-larc",
        "name": "UmaAi (hzyhhzy) LArc 分支",
        "kind": "simulator-data",
        "upstream": "https://github.com/hzyhhzy/UmaAi",
        "archive_url": "https://codeload.github.com/hzyhhzy/UmaAi/zip/d69b0c815e7e9bad503a40f0783ebb24c2f981af",
        "branch": "LArc",
        "commit": "d69b0c815e7e9bad503a40f0783ebb24c2f981af",
        "license": "MIT",
        "server": "cn",
        "local_dir": "LArc-source",
        "out_dir": "UmaAi-LArc",
        "includes": [
            "db/*.json",
            "UmaSimulator/GameDatabase/*",
            "UmaSimulator/Game/Game.h",
            "UmaSimulator/Game/Game.cpp",
            "UmaSimulator/SupportCard/*",
            "ConfigTemplate/*",
            "LICENSE.txt",
        ],
    },
    {
        "key": "umaai-uaf",
        "name": "UmaAi (hzyhhzy) UAF 分支",
        "kind": "simulator-data",
        "upstream": "https://github.com/hzyhhzy/UmaAi",
        "archive_url": "https://codeload.github.com/hzyhhzy/UmaAi/zip/5c310ddc3d4acccfdfbc6b94c2e53aa64907b33d",
        "branch": "UAF",
        "commit": "5c310ddc3d4acccfdfbc6b94c2e53aa64907b33d",
        "license": "MIT",
        "server": "cn",
        "local_dir": "UAF-source",
        "out_dir": "UmaAi-UAF",
        "includes": [
            "db/*.json",
            "UmaSimulator/GameDatabase/*",
            "UmaSimulator/Game/Game.h",
            "UmaSimulator/Game/Game.cpp",
            "UmaSimulator/SupportCard/*",
            "ConfigTemplate/*",
            "LICENSE.txt",
        ],
    },
    {
        "key": "umamusume-auto-trainer",
        "name": "UmamusumeAutoTrainer (shiokaze)",
        "kind": "automation-data",
        "upstream": "https://github.com/shiokaze/UmamusumeAutoTrainer",
        "archive_url": "https://codeload.github.com/shiokaze/UmamusumeAutoTrainer/zip/66d69ef73978b3443e9afff512279d3eeb82c297",
        "branch": "dev",
        "commit": "66d69ef73978b3443e9afff512279d3eeb82c297",
        "version_tag": "v2.2.5",
        "license": "unspecified",
        "server": "cn",
        "local_archive": "UmamusumeAutoTrainer-full.zip",
        "strip_prefix": "UmamusumeAutoTrainer-66d69ef73978b3443e9afff512279d3eeb82c297/",
        "out_dir": "UmamusumeAutoTrainer",
        "includes": [
            "resource/umamusume/data/*.csv",
            "module/umamusume/asset/*.py",
            "module/umamusume/define.py",
            "module/umamusume/types.py",
            "module/umamusume/script/cultivate_task/event/*.py",
            "module/umamusume/scenario/*.py",
            "bot/base/localization.py",
            "README.md",
        ],
    },
    {
        "key": "biligame-wiki",
        "name": "国服 Bilibili Wiki（赛马娘 WIKI）数据模块",
        "kind": "mediawiki-data",
        "upstream": "https://wiki.biligame.com/umamusume/",
        "api_url": "https://wiki.biligame.com/umamusume/api.php",
        "branch": None,
        "commit": None,
        # 静态兜底值；联网抓取时按各页实际 revid 重新计算
        "version_tag": "revid-159574@2026-11-30",
        "license": "unspecified",
        "license_notes": (
            "BWIKI 未通过 API 暴露 rightsinfo（siteinfo.rightsinfo 返回空）。"
            "本库只提取其中的游戏数据事实（ID、名称、归属关系），"
            "逐页记录 revid 与抓取时间以便溯源；不复制 Wiki 的说明性正文，"
            "也不对外二次分发页面内容。"
        ),
        "server": "cn",
        "out_dir": "biligame-wiki",
        "delay_seconds": 1.0,
        "pages": [
            {"title": "模块:事件数据库", "out": "modules/event_db.lua"},
            {"title": "模块:事件数据库2", "out": "modules/event_db2.lua"},
            {"title": "模块:事件简中数据库内容", "out": "modules/event_text_zh_hans.lua"},
            {"title": "模块:事件查询", "out": "modules/event_query.lua"},
            {"title": "模块:技能简中数据库内容", "out": "modules/skill_zh_hans.lua"},
            {"title": "模块:技能数据库内容", "out": "modules/skill_data.lua"},
            {"title": "模块:技能数据库内容2", "out": "modules/skill_data2.lua"},
            {"title": "模块:简中数据库内容", "out": "modules/common_text_zh_hans.lua"},
        ],
        # 事件详情页（正文命名空间）：{{事件}} 模板逐页给出 story_id、日文标题、
        # 简中标题、逐选项文本与逐选项效果文本。这些内容不在任何 模块: 数据页里，
        # 模块:事件数据库 只有 single_mode_story_data 归属注册表，没有任何效果字段。
        "event_pages": {
            "template": "模块:事件查询",
            "namespace": 0,
            "out_dir": "event_pages",
            "batch_titles": 50,
            "chunk_size": 1000,
        },
    },
    {
        "key": "uma-android-automation",
        "name": "uma-android-automation (steve1316) src/data",
        "kind": "github-data",
        "upstream": "https://github.com/steve1316/uma-android-automation",
        "base_url": (
            "https://raw.githubusercontent.com/steve1316/"
            "uma-android-automation/{commit}/"
        ),
        "branch": "master",
        "commit": "7eece8ee0141963edd6c67b3ffa9a6f0d28aae8e",
        "version_tag": "2026-11-27",
        "license": "GPL-3.0",
        "license_notes": (
            "GPL-3.0。本库只消费其抓取产出的 JSON 数据文件，未复制、未改写、"
            "未分发该仓库的任何代码；上游 LICENSE 原文已完整保留于 raw/ 下。"
            "数据为国际服（global）口径，与国服存在版本差，"
            "入库时逐条标注 server='global'。"
        ),
        "server": "global",
        "out_dir": "uma-android-automation",
        "delay_seconds": 0.5,
        "files": [
            "LICENSE",
            "src/data/README.md",
            "src/data/data_version.json",
            "src/data/characters.json",
            "src/data/supports.json",
            "src/data/scenarios.json",
            "src/data/skills.json",
        ],
    },
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def match_any(rel: str, patterns) -> bool:
    rel = rel.replace("\\", "/")
    for pat in patterns:
        if fnmatch.fnmatch(rel, pat):
            return True
        if fnmatch.fnmatch(os.path.basename(rel), pat):
            return True
    return False


def load_local_archive_bytes(mirror: str, src: dict) -> bytes | None:
    name = src.get("local_archive")
    if not name:
        return None
    path = os.path.join(mirror, name)
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as fp:
        return fp.read()


def download(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "UmaData-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


#: 需要联网抓取的数据源类型（其余源沿用 local 快照/归档逻辑）
ONLINE_KINDS = ("mediawiki-data", "github-data")

#: BWIKI 对非浏览器 User-Agent 直接返回自定义状态码 567，必须伪装成浏览器。
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def http_get(url: str, headers: dict | None = None, timeout: int = 180,
             retries: int = 3) -> bytes:
    """带重试的 GET；失败原因（含 567/超时）在最后一次重试后抛出。"""
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url, headers=headers or {"User-Agent": "UmaData-fetch/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            last = exc
            time.sleep(2 + 2 * attempt)
    raise last


def http_post_json(url: str, params: dict, headers: dict,
                   timeout: int = 180, retries: int = 3) -> dict:
    """POST 表单并解析 JSON 响应（MediaWiki API 对长查询更稳妥）。"""
    body = urllib.parse.urlencode(params).encode()
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=body, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except Exception as exc:
            last = exc
            time.sleep(2 + 2 * attempt)
    raise last


def write_raw(out_dir: str, rel: str, data: bytes, manifest: dict,
              source_key: str, fetched_at: str) -> bool:
    """原始字节落盘到 raw/<out_dir>/<rel> 并登记清单；返回内容是否变化。"""
    dest = os.path.join(RAW_DIR, out_dir, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    digest = sha256_bytes(data)
    old = sha256_file(dest) if os.path.isfile(dest) else None
    if old != digest:
        with open(dest, "wb") as fp:
            fp.write(data)
    manifest["files"].append({
        "source_key": source_key,
        "rel_path": f"{out_dir}/{rel}",
        "sha256": digest,
        "bytes": len(data),
        "changed": old != digest,
        "fetched_at": fetched_at,
    })
    return old != digest


def read_cached(out_dir: str, rel: str) -> bytes | None:
    """离线模式下读取 raw/ 中已下载的缓存文件。"""
    full = os.path.join(RAW_DIR, out_dir, rel.replace("/", os.sep))
    if not os.path.isfile(full):
        return None
    with open(full, "rb") as fp:
        return fp.read()


def fetch_wiki_pages(src: dict, network: bool, fetched_at: str,
                     manifest: dict) -> dict:
    """抓取 MediaWiki 数据模块的 wikitext，返回 {out_rel: {title,revid,...}}。

    逐页记录 revid 与抓取时间到 ``_fetch_info.json``，使离线重建也能复述
    数据版本（``source.version_tag``），保证构建可重复。
    """
    out_dir = src["out_dir"]
    info_path = os.path.join(RAW_DIR, out_dir, "_fetch_info.json")
    info: dict = {}
    if os.path.isfile(info_path):
        with open(info_path, encoding="utf-8-sig") as fp:
            info = json.load(fp)

    if network:
        info = {}
        headers = {"User-Agent": BROWSER_UA, "Accept": "application/json",
                   "Referer": src["upstream"]}
        for page in src["pages"]:
            payload = http_post_json(src["api_url"], {
                "action": "query", "prop": "revisions", "titles": page["title"],
                "rvprop": "content|ids|timestamp", "rvslots": "main",
                "rvlimit": "1", "format": "json",
            }, headers)
            pages = payload.get("query", {}).get("pages", {})
            rev = (list(pages.values())[0].get("revisions") or [{}])[0]
            slots = rev.get("slots", {}).get("main", {}) or {}
            text = slots.get("*") or rev.get("*") or ""
            data = text.encode("utf-8")
            write_raw(out_dir, page["out"], data, manifest, src["key"], fetched_at)
            info[page["out"]] = {
                "title": page["title"], "revid": rev.get("revid"),
                "timestamp": rev.get("timestamp"),
                "sha256": sha256_bytes(data), "bytes": len(data),
            }
            print(f"  [{src['key']}] {page['title']} revid={rev.get('revid')} "
                  f"{len(data)} bytes")
            time.sleep(src.get("delay_seconds", 1.0))
        os.makedirs(os.path.dirname(info_path), exist_ok=True)
        with open(info_path, "w", encoding="utf-8") as fp:
            json.dump(info, fp, ensure_ascii=False, indent=1, sort_keys=True)
    else:
        for page in src["pages"]:
            data = read_cached(out_dir, page["out"])
            if data is None:
                continue
            write_raw(out_dir, page["out"], data, manifest, src["key"], fetched_at)
    return info


def list_wiki_event_pages(src: dict, cfg: dict, headers: dict,
                          limit: int | None = None) -> list[str]:
    """列出引用事件查询模板的正文页标题，只保留 ``<归属>/<事件名>`` 形式。

    ``模块:事件查询`` 被每个事件详情页 transclude，因此它的 embeddedin 列表
    就是事件页全集。标题里 ``/`` 前一段是归属（角色/支援卡简中名），
    后一段是事件名（多为日文原文）。
    """
    titles: list[str] = []
    cont: dict = {}
    delay = src.get("delay_seconds", 1.0)
    while True:
        params = {
            "action": "query", "list": "embeddedin",
            "eititle": cfg["template"],
            "einamespace": str(cfg.get("namespace", 0)),
            "eilimit": "500", "format": "json",
        }
        params.update(cont)
        payload = http_post_json(src["api_url"], params, headers)
        titles.extend(item["title"]
                      for item in payload.get("query", {}).get("embeddedin", []))
        cont = payload.get("continue", {})
        if not cont or (limit and len(titles) >= limit):
            break
        time.sleep(delay)
    unique = sorted({t for t in titles if "/" in t})
    return unique[:limit] if limit else unique


def fetch_wiki_event_pages(src: dict, cfg: dict, network: bool, fetched_at: str,
                           manifest: dict, limit: int | None = None) -> dict:
    """抓取国服 Wiki 事件详情页的 wikitext，合并成少量 JSON 块写入 raw/。

    与 ``fetch_wiki_pages`` 分开的原因：事件页在**正文命名空间**且数量在数千级，
    逐页抓取太慢、逐页落盘会把 raw/ 碎片化。这里用 ``embeddedin`` 批量取标题、
    ``titles=A|B|...`` 批量取正文（每批 50 个），再按标题排序合并成 chunk 文件，
    使同一份上游状态永远产出同一份字节（构建可离线复现）。

    ``network=False`` 时沿用 raw/ 中已有的 chunk 文件重新登记清单，
    因此 ``build_db.py`` 始终不需要联网。
    """
    rel_dir = src["out_dir"] + "/" + cfg["out_dir"]
    abs_dir = os.path.join(RAW_DIR, rel_dir.replace("/", os.sep))
    info_path = os.path.join(abs_dir, "_fetch_info.json")
    summary: dict = {}
    if os.path.isfile(info_path):
        with open(info_path, encoding="utf-8-sig") as fp:
            summary = json.load(fp)

    if not network:
        chunks = []
        if os.path.isdir(abs_dir):
            chunks = sorted(name for name in os.listdir(abs_dir)
                            if name.startswith("chunk_") and name.endswith(".json"))
        for name in chunks:
            data = read_cached(rel_dir, name)
            if data is not None:
                write_raw(rel_dir, name, data, manifest, src["key"], fetched_at)
        summary["chunks"] = chunks
        return summary

    headers = {"User-Agent": BROWSER_UA, "Accept": "application/json",
               "Referer": src["upstream"]}
    titles = list_wiki_event_pages(src, cfg, headers, limit)
    print(f"  [{src['key']}] 事件详情页候选 {len(titles)} 个")
    delay = src.get("delay_seconds", 1.0)
    batch_size = max(1, int(cfg.get("batch_titles", 50)))
    records: list[dict] = []
    missing: list[str] = []
    for start in range(0, len(titles), batch_size):
        part = titles[start:start + batch_size]
        payload = http_post_json(src["api_url"], {
            "action": "query", "prop": "revisions", "titles": "|".join(part),
            "rvprop": "content|ids|timestamp", "rvslots": "main",
            "format": "json",
        }, headers)
        query = payload.get("query", {})
        alias = {n["from"]: n["to"] for n in query.get("normalized", [])}
        by_title: dict[str, dict] = {}
        for page in (query.get("pages") or {}).values():
            if "title" not in page or page.get("missing") is not None:
                continue
            rev = (page.get("revisions") or [{}])[0]
            slots = rev.get("slots", {}).get("main", {}) or {}
            by_title[page["title"]] = {
                "title": page["title"], "pageid": page.get("pageid"),
                "revid": rev.get("revid"), "timestamp": rev.get("timestamp"),
                "wikitext": slots.get("*") or rev.get("*") or "",
            }
        for title in part:
            rec = by_title.get(alias.get(title, title)) or by_title.get(title)
            if rec is None:
                missing.append(title)
            else:
                records.append(rec)
        done = min(start + batch_size, len(titles))
        if done % 1000 < batch_size or done == len(titles):
            print(f"    事件页 {done}/{len(titles)}")
        if start + batch_size < len(titles):
            time.sleep(delay)

    records.sort(key=lambda r: r["title"])
    chunk_size = max(1, int(cfg.get("chunk_size", 1000)))
    chunks: list[str] = []
    for index in range(0, len(records), chunk_size):
        name = "chunk_%03d.json" % (index // chunk_size)
        data = json.dumps({"pages": records[index:index + chunk_size]},
                          ensure_ascii=False, sort_keys=True).encode("utf-8")
        write_raw(rel_dir, name, data, manifest, src["key"], fetched_at)
        chunks.append(name)

    # 上游页面数减少时会留下多余的旧 chunk，必须清掉，否则离线重建会读到过期数据
    if os.path.isdir(abs_dir):
        keep = set(chunks)
        base = os.path.abspath(abs_dir) + os.sep
        for name in sorted(os.listdir(abs_dir)):
            if not (name.startswith("chunk_") and name.endswith(".json")):
                continue
            if name in keep:
                continue
            stale = os.path.abspath(os.path.join(abs_dir, name))
            if stale.startswith(base):
                os.remove(stale)
                print(f"    移除过期块 {name}")

    summary = {
        "template": cfg["template"],
        "generated_at": fetched_at,
        "candidate_titles": len(titles),
        "fetched_pages": len(records),
        "missing_pages": len(missing),
        "chunk_count": len(chunks),
        "chunk_size": chunk_size,
        "max_revid": max((r["revid"] or 0) for r in records) if records else None,
        "max_timestamp": (max((r["timestamp"] or "") for r in records)
                          if records else None),
        "chunks": chunks,
    }
    if missing:
        summary["missing_sample"] = missing[:10]
    os.makedirs(abs_dir, exist_ok=True)
    with open(info_path, "w", encoding="utf-8") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"  [{src['key']}] 事件详情页 {len(records)} 页 -> {len(chunks)} 个块 "
          f"max_revid={summary['max_revid']}")
    return summary


def fetch_github_files(src: dict, network: bool, fetched_at: str,
                       manifest: dict) -> None:
    """按固定 commit 抓取 GitHub 原始文件，保留上游目录结构。"""
    out_dir = src["out_dir"]
    base = src["base_url"].format(commit=src["commit"])
    headers = {"User-Agent": BROWSER_UA}
    for rel in src["files"]:
        if network:
            data = http_get(base + rel, headers)
            time.sleep(src.get("delay_seconds", 0.5))
        else:
            data = read_cached(out_dir, rel)
            if data is None:
                continue
        write_raw(out_dir, rel, data, manifest, src["key"], fetched_at)


def fetch_online_source(src: dict, network: bool, fetched_at: str,
                        manifest: dict, refresh_event_pages: bool = False,
                        event_pages_limit: int | None = None) -> dict:
    """处理联网数据源，返回写入 manifest["sources"] 的条目。"""
    entry = {k: v for k, v in src.items()
             if k not in ("pages", "files", "api_url", "base_url",
                          "delay_seconds", "event_pages")}
    entry["include_patterns"] = ([p["out"] for p in src.get("pages", [])]
                                 + list(src.get("files", [])))
    if src["kind"] == "mediawiki-data":
        info = fetch_wiki_pages(src, network, fetched_at, manifest)
        if info:
            entry["version_tag"] = "revid-%s@%s" % (
                max(v["revid"] for v in info.values() if v.get("revid")),
                max(v["timestamp"] or "" for v in info.values())[:10])
            entry["revision_ids"] = {k: v["revid"] for k, v in sorted(info.items())}
            entry["data_version"] = max(v["timestamp"] or "" for v in info.values())
        cfg = src.get("event_pages")
        if cfg:
            pages = fetch_wiki_event_pages(
                src, cfg, network or refresh_event_pages, fetched_at, manifest,
                limit=event_pages_limit)
            chunks = list(pages.get("chunks") or [])
            if chunks:
                entry["include_patterns"] = list(entry["include_patterns"]) + [
                    cfg["out_dir"] + "/" + name for name in chunks]
                entry["event_pages"] = {k: v for k, v in pages.items()
                                        if k != "chunks"}
    else:
        fetch_github_files(src, network, fetched_at, manifest)
        version_file = os.path.join(RAW_DIR, src["out_dir"],
                                    "src/data/data_version.json".replace("/", os.sep))
        if os.path.isfile(version_file):
            with open(version_file, encoding="utf-8-sig") as fp:
                upstream_version = json.load(fp)
            entry["version_tag"] = upstream_version.get("label") or entry["version_tag"]
            entry["data_version"] = upstream_version.get("version")

    count = sum(1 for f in manifest["files"] if f["source_key"] == src["key"])
    entry["file_count"] = count
    if count:
        entry["status"] = "ok"
    elif network:
        entry["status"] = "empty"
    else:
        entry["status"] = "skipped: 需联网（--refresh-online 或 --backend http --allow-network）"
    print(f"[{src['key']}] {count} files -> raw/{src['out_dir']} "
          f"({'network' if network else 'cache'})")
    return entry



def iter_members(src: dict, archive_bytes: bytes | None, mirror: str):
    """产出 (rel_path, data_bytes)。"""
    if archive_bytes is not None:
        prefix = src.get("strip_prefix", "")
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                name = info.filename
                if prefix and name.startswith(prefix):
                    rel = name[len(prefix):]
                else:
                    rel = name
                if not match_any(rel, src["includes"]):
                    continue
                yield rel.replace("/", os.sep), zf.read(info)
        return

    local_dir = src.get("local_dir")
    if local_dir:
        base = os.path.join(mirror, local_dir)
        if not os.path.isdir(base):
            return
        for root, _dirs, files in os.walk(base):
            for fname in files:
                full = os.path.join(root, fname)
                rel = os.path.relpath(full, base)
                if not match_any(rel, src["includes"]):
                    continue
                with open(full, "rb") as fp:
                    yield rel, fp.read()


def fetch(backend: str, mirror: str, allow_network: bool,
          refresh_online: bool = False, prior: dict | None = None,
          refresh_event_pages: bool = False,
          event_pages_limit: int | None = None) -> dict:
    os.makedirs(RAW_DIR, exist_ok=True)
    fetched_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    manifest = {
        "schema_version": 1,
        "generated_at": fetched_at,
        "backend": "online-refresh" if refresh_online else backend,
        "mirror": mirror if backend == "local" else None,
        "sources": [],
        "files": [],
    }
    prior_entry: dict = {}
    prior_files: dict = {}
    if refresh_online and prior:
        # 只刷新联网源时，其余源原样沿用既有清单，避免离线快照被清空
        manifest["mirror"] = prior.get("mirror")
        for item in prior.get("files", []):
            prior_files.setdefault(item["source_key"], []).append(item)
        for item in prior.get("sources", []):
            prior_entry[item["key"]] = item

    for src in SOURCES:
        online = src["kind"] in ONLINE_KINDS
        if refresh_online and not online:
            kept = prior_entry.get(src["key"])
            if kept:
                manifest["sources"].append(kept)
                kept_files = prior_files.get(src["key"], [])
                manifest["files"].extend(kept_files)
                print(f"[{src['key']}] 沿用既有清单 {len(kept_files)} files")
            continue
        if online:
            manifest["sources"].append(fetch_online_source(
                src, refresh_online or (backend == "http" and allow_network),
                fetched_at, manifest,
                refresh_event_pages=refresh_event_pages,
                event_pages_limit=event_pages_limit))
            continue
        entry = {k: v for k, v in src.items()
                 if k not in ("includes", "local_archive", "local_dir", "strip_prefix")}
        entry["include_patterns"] = src["includes"]
        archive_bytes = None
        archive_sha = None
        if backend == "local":
            archive_bytes = load_local_archive_bytes(mirror, src)
            if archive_bytes is not None:
                archive_sha = sha256_bytes(archive_bytes)
                entry["local_archive"] = src["local_archive"]
                entry["local_archive_sha256"] = archive_sha
            else:
                entry["local_dir"] = src.get("local_dir")
        elif backend == "http":
            if not allow_network:
                entry["status"] = "skipped: network disabled"
                manifest["sources"].append(entry)
                continue
            archive_bytes = download(src["archive_url"])
            archive_sha = sha256_bytes(archive_bytes)
            entry["downloaded_sha256"] = archive_sha

        count = 0
        out_base = os.path.join(RAW_DIR, src["out_dir"])
        for rel, data in iter_members(src, archive_bytes, mirror):
            dest = os.path.join(out_base, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            digest = sha256_bytes(data)
            old = None
            if os.path.isfile(dest):
                old = sha256_file(dest)
            if old != digest:
                with open(dest, "wb") as fp:
                    fp.write(data)
            manifest["files"].append({
                "source_key": src["key"],
                "rel_path": os.path.join(src["out_dir"], rel).replace("\\", "/"),
                "sha256": digest,
                "bytes": len(data),
                "changed": old != digest,
                "fetched_at": fetched_at,
            })
            count += 1
        entry["file_count"] = count
        entry["status"] = "ok" if count else "empty"
        manifest["sources"].append(entry)
        print(f"[{src['key']}] {count} files -> raw/{src['out_dir']}")
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="抽取 UmaData 原始数据源")
    ap.add_argument("--backend", choices=["local", "http"], default="local")
    ap.add_argument("--mirror", default=DEFAULT_MIRROR,
                    help="本地快照目录（backend=local 时使用）")
    ap.add_argument("--allow-network", action="store_true",
                    help="backend=http 时允许联网下载")
    ap.add_argument("--refresh-online", action="store_true",
                    help="只联网刷新 mediawiki/github 数据源，其余源沿用既有清单")
    ap.add_argument("--refresh-event-pages", action="store_true",
                    help="只联网刷新国服 Wiki 事件详情页，其余数据沿用 raw/ 缓存")
    ap.add_argument("--event-pages-limit", type=int, default=None,
                    help="调试用：只抓取前 N 个事件详情页")
    args = ap.parse_args(argv)

    prior = None
    if args.refresh_online:
        if os.path.isfile(MANIFEST_PATH):
            with open(MANIFEST_PATH, encoding="utf-8-sig") as fp:
                prior = json.load(fp)
        else:
            print(f"--refresh-online 需要既有 {MANIFEST_PATH}，请先执行一次完整采集")
            return 2

    manifest = fetch(args.backend, args.mirror, args.allow_network,
                     refresh_online=args.refresh_online, prior=prior,
                     refresh_event_pages=args.refresh_event_pages,
                     event_pages_limit=args.event_pages_limit)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fp:
        json.dump(manifest, fp, ensure_ascii=False, indent=2)
    total = len(manifest["files"])
    print(f"manifest: {MANIFEST_PATH} ({total} files)")
    empty = [s["key"] for s in manifest["sources"] if s.get("status") != "ok"]
    if empty:
        print("警告：以下数据源未取得内容 -> " + ", ".join(empty))
    return 0


if __name__ == "__main__":
    sys.exit(main())
