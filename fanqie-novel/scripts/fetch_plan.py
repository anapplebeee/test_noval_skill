# -*- coding: utf-8 -*-
"""生成全书章节计划（含前25/中25/后25 三段 [章名, 章号] 列表）。

用法: python scripts/fetch_plan.py
输出: scripts/plan-mid-end.json（含 front/mid/end 三段的 [章名, 章号] 列表）

2026-08-31 解耦：原实现依赖 `crawl_fanqie.FanqieCrawler` 在线抓取章节 itemId。
语料已落盘 corpus/fanqie-hot（每本 <书名>/chNNN_标题.md + meta.json），
改为直接读本地语料构建计划，不再需要爬虫 / 验证码链路。
"""
import io, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corpus_path import default_hot_dir

HOT_DIR = default_hot_dir()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan-mid-end.json")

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


def main():
    global HOT_DIR
    for i, a in enumerate(sys.argv):
        if a == "--hot-dir" and i + 1 < len(sys.argv):
            HOT_DIR = sys.argv[i + 1]
        elif a.startswith("--hot-dir="):
            HOT_DIR = a.split("=", 1)[1]
    books = sorted([b for b in os.listdir(HOT_DIR) if os.path.isdir(os.path.join(HOT_DIR, b))])
    plan = {}
    for i, b in enumerate(books):
        bdir = os.path.join(HOT_DIR, b)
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
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    ok = sum(1 for v in plan.values() if "front" in v)
    print(f"\n计划落盘 {OUT} | 成功 {ok}/{len(books)}")


if __name__ == "__main__":
    main()
