# -*- coding: utf-8 -*-
"""生成 49 本全书章节计划（含前25/中25/后25 三段 itemId 列表）。

用法: python scripts/fetch_plan.py
输出: scripts/plan-mid-end.json（含 front/mid/end 三段的 [章名, itemId] 列表）
"""
import io, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crawl_fanqie import FanqieCrawler
from corpus_path import default_hot_dir

HOT_DIR = default_hot_dir()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan-mid-end.json")


def main():
    global HOT_DIR
    for i, a in enumerate(sys.argv):
        if a == "--hot-dir" and i + 1 < len(sys.argv):
            HOT_DIR = sys.argv[i + 1]
        elif a.startswith("--hot-dir="):
            HOT_DIR = a.split("=", 1)[1]
    books = sorted([b for b in os.listdir(HOT_DIR) if os.path.isdir(os.path.join(HOT_DIR, b))])
    c = FanqieCrawler(delay=(300, 600))
    plan = {}
    for i, b in enumerate(books):
        meta = json.load(io.open(os.path.join(HOT_DIR, b, "meta.json"), encoding="utf-8"))
        bid = meta["book_id"]
        try:
            name, status, chapters = c.fetch_chapters(bid)
            items = list(chapters.items())
            n = len(items)
            plan[b] = {
                "book_id": bid, "total": n, "status": status,
                "front": [[t, iid] for t, iid in items[:25]],
                "mid": [[t, iid] for t, iid in items[n//2 - 12: n//2 + 13]],
                "end": [[t, iid] for t, iid in items[-25:]],
            }
            print(f"[{i+1}/{len(books)}] {b} | 总{n}章", flush=True)
        except Exception as e:
            print(f"[{i+1}/{len(books)}] {b} 失败: {str(e)[:100]}", flush=True)
            plan[b] = {"book_id": bid, "error": str(e)[:200]}
        time.sleep(0.5)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    ok = sum(1 for v in plan.values() if "front" in v)
    print(f"\n计划落盘 {OUT} | 成功 {ok}/{len(books)}")


if __name__ == "__main__":
    main()
