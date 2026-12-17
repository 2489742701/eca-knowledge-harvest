#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ECA 采料站 · 本地搜索（不联网）

在 data/ 下所有已拉回的 harvest.json 里按关键词搜条目，供本地 Agent / 符号机器
"从中搜索资料"。纯标准库、只读、不写任何文件、不联网。

用法：
    python scripts/search.py "knowledge graph"        # 搜标题+摘要+来源
    python scripts/search.py "causal" --source gnews   # 只搜某个源
    python scripts/search.py "graph" --limit 20 --json # 机读输出（给符号机器）

匹配口径：关键词按空格切成词，全部命中（AND）才算；大小写不敏感。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def iter_items():
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "*", "harvest.json"))):
        stamp = os.path.basename(os.path.dirname(path))
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        for rec in d.get("results", []):
            for it in rec.get("items", []):
                yield {"_stamp": stamp, "_topic": rec.get("topic"),
                       "_source": rec.get("source"), **it}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", help="搜索词（空格分隔，全部命中）")
    ap.add_argument("--source", default="", help="只搜某个源，如 gnews/arxiv")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--json", action="store_true", help="输出 JSON（给符号机器）")
    a = ap.parse_args()

    words = [w.lower() for w in a.query.split() if w]
    hits = []
    for it in iter_items():
        if a.source and it.get("_source") != a.source:
            continue
        blob = json.dumps(it, ensure_ascii=False).lower()
        if all(w in blob for w in words):
            hits.append(it)
    hits = hits[:a.limit]

    if a.json:
        print(json.dumps({"query": a.query, "n": len(hits), "hits": hits},
                         ensure_ascii=False, indent=1))
    else:
        print("[search] '%s' → %d 条" % (a.query, len(hits)))
        for it in hits:
            print("  · [%s/%s %s] %s" % (it.get("_source"), it.get("_topic"),
                                        it.get("_stamp", "")[:8],
                                        (it.get("title") or it.get("snippet") or "")[:100]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
