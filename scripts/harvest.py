#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ECA 知识采集站 · 拉取脚本

只做一件事：按 config/topics.json 里的主题词，从公开学术 API 拉取条目，
写成 data/ 下的 JSON。不联网进任何图、不碰主项目、不用任何个人 token。

设计红线（写死在代码里，改之前先想清楚）：
  1. 只用公开 API（arXiv / OpenAlex / Wikipedia），不需要 API key。
     ★ 绝不读取、打印、写入任何凭据；认证只靠 GitHub 内置 GITHUB_TOKEN，
     且那个 token 在 workflow 里只有一个用途：把本仓库的产出 commit 回来。
     ★ 本脚本不读环境变量里的任何个人 token，不读 ~/.git-credentials。
  2. 单源失败不影响其它源（Wikipedia 在部分网络超时 ⇒ 优雅跳过并出声）。
  3. 主题词从 config/topics.json 读；可由 workflow_dispatch 的 topics 参数覆盖
     ⇒ 符号机器将来调 GitHub API 触发时就靠这个参数"下达命令"。
  4. 只写 data/ 目录，不碰仓库外任何路径，不碰主项目代码与 memories.json。

用法：
    python scripts/harvest.py [--topics "知识图谱,符号推理"] [--outdir data] [--limit 5]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "eca-knowledge-harvest/1.0 (+github-actions)"
TIMEOUT = 30


def _log(*a):
    print("[harvest]", *a, flush=True)


def _get_json(url: str, timeout: int = TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _get_text(url: str, timeout: int = TIMEOUT):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_arxiv(topic: str, limit: int = 3):
    """arXiv Atom API → 极简条目。无需 key。"""
    import xml.etree.ElementTree as ET
    q = urllib.parse.quote('all:"%s"' % topic)
    url = ("https://export.arxiv.org/api/query?search_query=%s&start=0"
           "&max_results=%d&sortBy=relevance" % (q, limit))
    xml = _get_text(url)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(xml)
    out = []
    for e in root.findall("a:entry", ns):
        out.append({
            "title": (e.findtext("a:title", "", ns) or "").strip().replace("\n", " "),
            "summary": (e.findtext("a:summary", "", ns) or "").strip().replace("\n", " ")[:600],
            "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)][:5],
            "url": (e.findtext("a:id", "", ns) or "").strip(),
            "published": (e.findtext("a:published", "", ns) or "")[:10],
        })
    return out


def fetch_openalex(topic: str, limit: int = 3):
    """OpenAlex works API → 极简条目。无需 key。"""
    q = urllib.parse.quote(topic)
    url = "https://api.openalex.org/works?search=%s&per-page=%d&mailto=eca-harvest@example.com" % (q, limit)
    data = _get_json(url)
    out = []
    for w in (data.get("results") or []):
        out.append({
            "title": w.get("title") or w.get("display_name") or "",
            "year": w.get("publication_year"),
            "cited_by_count": w.get("cited_by_count"),
            "doi": w.get("doi"),
            "url": w.get("id"),
            "type": w.get("type"),
        })
    return out


def fetch_wikipedia(topic: str, limit: int = 3):
    """Wikipedia 搜索 API → 标题 + 摘要。本地常超时，上云才够得着；失败交给上层跳过。"""
    q = urllib.parse.quote(topic)
    url = ("https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch=%s"
           "&srlimit=%d&format=json" % (q, limit))
    data = _get_json(url)
    out = []
    for r in (data.get("query", {}).get("search") or []):
        import re
        snippet = re.sub(r"<[^>]+>", "", r.get("snippet", ""))
        out.append({"title": r.get("title"), "snippet": snippet[:400]})
    return out


def fetch_gnews(topic: str, limit: int = 3):
    """Google News RSS 搜索 → 标题/链接/日期/来源。无需 key，云端可达；失败交给上层跳过。"""
    import xml.etree.ElementTree as ET
    q = urllib.parse.quote(topic)
    url = "https://news.google.com/rss/search?q=%s&hl=en-US&gl=US&ceid=US:en" % q
    xml = _get_text(url)
    root = ET.fromstring(xml)
    out = []
    for item in root.findall(".//item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        date = (item.findtext("pubDate") or "")[:16]
        src_el = item.find("source")
        source = (src_el.text or "") if src_el is not None else ""
        out.append({"title": title, "url": link, "date": date, "source": source})
    return out


SOURCES = {"arxiv": fetch_arxiv, "openalex": fetch_openalex,
           "wikipedia": fetch_wikipedia, "gnews": fetch_gnews}


def load_topics():
    import json, os
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "topics.json")
    d = json.load(open(p, encoding="utf-8"))
    return d.get("topics", []), d.get("sources", list(SOURCES)), d.get("per_topic", 3)


def main():
    import json, os, sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    topics, sources, per_topic = load_topics()
    # workflow_dispatch 传入的主题覆盖配置（符号机器"下令"拉指定词的口）
    if "--topics" in sys.argv:
        i = sys.argv.index("--topics")
        if i + 1 < len(sys.argv):
            topics = [t.strip() for t in sys.argv[i + 1].split(",") if t.strip()] or topics
    if "--sources" in sys.argv:
        i = sys.argv.index("--sources")
        if i + 1 < len(sys.argv):
            wanted = [s.strip() for s in sys.argv[i + 1].split(",") if s.strip()]
            # 只认登记的源，忽略拼错的名字（不静默吞掉：下面对未知名出声）
            sources = wanted or sources
    if "--limit" in sys.argv:
        i = sys.argv.index("--limit")
        if i + 1 < len(sys.argv):
            try:
                per_topic = max(1, int(sys.argv[i + 1]))
            except ValueError:
                pass
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = os.path.join(root, "data", stamp)
    os.makedirs(out_dir, exist_ok=True)
    manifest = {"stamp": stamp, "topics": topics, "sources": sources, "results": [], "errors": []}
    for topic in topics:
        for src in sources:
            fn = SOURCES.get(src)
            if not fn:
                manifest["errors"].append({"topic": topic, "source": src, "error": "未知源"})
                continue
            try:
                items = fn(topic, per_topic)
                rec = {"topic": topic, "source": src, "n": len(items), "items": items}
                manifest["results"].append(rec)
                _log("OK", src, topic, len(items))
            except Exception as e:  # noqa: BLE001 — 单源失败不影响整批（降级出声）
                manifest["errors"].append({"topic": topic, "source": src,
                                           "error": "%s: %s" % (type(e).__name__, str(e)[:160])})
                _log("SKIP", src, topic, type(e).__name__)
    path = os.path.join(out_dir, "harvest.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    _log("落盘", path, "| 结果 %d 条 | 跳过 %d 条" % (len(manifest["results"]), len(manifest["errors"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
