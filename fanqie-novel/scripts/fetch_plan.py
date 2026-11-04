#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成全书章节计划（含前25/中25/后25 三段 [章名, 章号] 列表）。

用法:
    python scripts/fetch_plan.py                     # 读取 FANQIE_HOT_DIR / corpus/fanqie-hot
    python scripts/fetch_plan.py --hot-dir <语料目录>
    python scripts/fetch_plan.py --out <输出路径> --force

输出: scripts/plan-mid-end.json（front/mid/end 三段的 [章名, 章号] 列表）
目标文件已存在时必须显式 --force 才覆盖，避免误跑冲掉既有计划。

2026-08-31 解耦：原实现依赖 `crawl_fanqie.FanqieCrawler` 在线抓取章节 itemId。
语料已落盘 corpus/fanqie-hot（每本 <书名>/chNNN_标题.md + meta.json），
改为直接读本地语料构建计划，不再需要爬虫 / 验证码链路。
"""
import argparse
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corpus_path import default_hot_dir

DEFAULT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan-mid-end.json")

CH_RE = re.compile(r"^ch(\d+)_(.+)\.md$", re.I)


def parse_chapters(book_dir: str):
    """从本地语料目录解析 (章号, 标题) 列表，按章号升序。"""
    items = []
    for fn in os.listdir(book_dir):
        m = CH_RE.match(fn)
        if not m:
            continue
        items.append((int(m.group(1)), m.group(2)))
    items.sort(key=lambda x: x[0])
    return items


def main() -> int:
    ap = argparse.ArgumentParser(description="从本地热书语料生成三段章节计划")
    ap.add_argument("--hot-dir", default=default_hot_dir(),
                    help="热书语料目录（默认取 FANQIE_HOT_DIR，回退 corpus/fanqie-hot）")
    ap.add_argument("--out", default=DEFAULT_OUT, help="输出 JSON 路径（默认 scripts/plan-mid-end.json）")
    ap.add_argument("--force", action="store_true", help="目标文件已存在时允许覆盖")
    args = ap.parse_args()

    hot_dir = args.hot_dir
    if not os.path.isdir(hot_dir):
        print(f"错误: 语料目录不存在 {hot_dir}（用 --hot-dir 指定或设置 FANQIE_HOT_DIR）", file=sys.stderr)
        return 2

    out = os.path.abspath(args.out)
    if os.path.exists(out) and not args.force:
        print(f"错误: 目标已存在 {out}；确认覆盖请加 --force", file=sys.stderr)
        return 2

    books = sorted([b for b in os.listdir(hot_dir) if os.path.isdir(os.path.join(hot_dir, b))])
    plan = {}
    for i, b in enumerate(books):
        bdir = os.path.join(hot_dir, b)
        meta_path = os.path.join(bdir, "meta.json")
        bid, status = None, "未知"
        if os.path.isfile(meta_path):
            try:
                meta = json.load(io.open(meta_path, encoding="utf-8"))
                bid = meta.get("book_id")
                status = meta.get("status", status)
            except Exception:
                pass
        chapters = parse_chapters(bdir)
        n = len(chapters)
        if n == 0:
            plan[b] = {"book_id": bid, "error": "no local chapters"}
            print(f"[{i + 1}/{len(books)}] {b} 无本地章节，跳过", flush=True)
            continue
        plan[b] = {
            "book_id": bid, "total": n, "status": status,
            "front": [[t, no] for no, t in chapters[:25]],
            "mid": [[t, no] for no, t in chapters[n // 2 - 12: n // 2 + 13]],
            "end": [[t, no] for no, t in chapters[-25:]],
        }
        print(f"[{i + 1}/{len(books)}] {b} | 总{n}章", flush=True)
        time.sleep(0.01)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, out)
    ok = sum(1 for v in plan.values() if "front" in v)
    print(f"\n计划落盘 {out} | 成功 {ok}/{len(books)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
