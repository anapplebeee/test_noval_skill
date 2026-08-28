# -*- coding: utf-8 -*-
"""批量补充抓取热书「中 25 + 后 25」章。

用法:
  py -3.12 scripts/crawl_mid_end.py --books 5            # 前 5 本
  py -3.12 scripts/crawl_mid_end.py --book <书名关键字>  # 指定一本
  py -3.12 scripts/crawl_mid_end.py --all                # 全部 49 本
  py -3.12 scripts/crawl_mid_end.py --all --session-budget 180   # 每会话预算（默认180章）

  运行环境：需 Python 3.12 + curl_cffi + lxml（本机装在 3.12；默认 python=3.14 无依赖）。

行为:
  - 读 scripts/plan-mid-end.json（49 本全书目录计划，由 fetch_plan 生成）
  - 每本抓 mid 25 章 + end 25 章，落盘 corpus/fanqie-hot/<书名>/mid-25.json / end-25.json
  - 会话失效判定:连续 3 章空内容 -> 停止,提示跑 captcha_once.py 后重跑续传
  - resume:已落盘且章数 >= 目标章数的段自动跳过
"""
import argparse, io, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crawl_fanqie import FanqieCrawler
from corpus_path import default_hot_dir

HOT_DIR = default_hot_dir()
PLAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan-mid-end.json")
EMPTY_STREAK_LIMIT = 3


def load_plan():
    return json.load(io.open(PLAN, encoding="utf-8"))


def safe_name(name):
    return re.sub(r'[\\/:*?"<>|]', "", name).strip()


def seg_path(book_dir, seg):
    return os.path.join(book_dir, f"{seg}-25.json")


SEG_FILE = {"front": "front-25.json", "mid": "mid-25.json", "end": "end-25.json"}


def already_done(book_dir, seg):
    p = os.path.join(book_dir, SEG_FILE[seg])
    if not os.path.exists(p):
        return False
    try:
        data = json.load(io.open(p, encoding="utf-8"))
        return len(data.get("chapters", [])) >= 25
    except Exception:
        return False


def fetch_segment(c, book, seg, entries, workers=3):
    """抓一段 25 章（并发）。返回 (ok, chapters, empty_streak)。"""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    bdir = os.path.join(HOT_DIR, safe_name(book))
    os.makedirs(bdir, exist_ok=True)
    meta = json.load(io.open(os.path.join(bdir, "meta.json"), encoding="utf-8"))
    out = {"book_id": meta["book_id"], "name": meta["name"],
           "segment": seg, "chapters": []}
    empty_streak = 0
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fetch_text, iid): (no, title, iid)
                for no, (title, iid) in enumerate(entries, 1)}
        for fut in as_completed(futs):
            no, title, iid = futs[fut]
            try:
                text = fut.result()
            except Exception:
                text = ""
            results[no] = (title, text)
    for no in sorted(results):
        title, text = results[no]
        if not text or len(text) < 10:
            empty_streak += 1
            if empty_streak >= EMPTY_STREAK_LIMIT:
                # 通道失效,保存已抓部分,返回失败
                with open(seg_path(bdir, seg), "w", encoding="utf-8") as f:
                    json.dump(out, f, ensure_ascii=False)
                return False, out["chapters"], empty_streak
        else:
            empty_streak = 0
        out["chapters"].append({"no": no, "title": title, "content": text})
        if no % 10 == 0:
            print(f"  [{seg}] {no}/25 ...", flush=True)
    with open(seg_path(bdir, seg), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    return True, out["chapters"], empty_streak

def fetch_text(iid):
    """正文获取：主通道=第三方代理 API（ying-ck 方案，免 cookie/免滑块/免 PUA 解码）；
    失败先重试，结果 <400 字视为截断/失败；降级=自研 reader SSR + api/reader/full。"""
    import curl_cffi.requests as creq
    from lxml import etree as _etree
    last_err = None
    for attempt in range(3):
        try:
            r = creq.get(f"http://101.35.133.34:5000/api/raw_full?item_id={iid}",
                         impersonate="chrome", timeout=30)
            if r.status_code == 200:
                obj = json.loads(r.text)
                if obj.get("code") == 200:
                    raw = obj.get("data", {}).get("content", "")
                    # 清洗 HTML：提取 <p> 文本
                    # 注意：bytes 输入必须显式 utf-8 解析器，否则无编码声明的
                    # HTML 会被 lxml 按 latin-1 解码成乱码（UTF-8→mojibake）
                    try:
                        parser = _etree.HTMLParser(encoding="utf-8")
                        ps = _etree.HTML(raw.encode("utf-8"), parser).xpath("//p/text()")
                    except Exception:
                        ps = []
                    if ps:
                        text = "\n".join(p.strip() for p in ps)
                    else:
                        raw = re.sub(r"</p>", "\n", raw)
                        raw = re.sub(r"<p[^>]*>", "", raw)
                        text = re.sub(r"<[^>]+>", "", raw).strip()
                    if len(text) >= 400:
                        return text
                    last_err = f"内容过短({len(text)}字,疑似截断)"
            else:
                last_err = f"HTTP {r.status_code}"
        except Exception as e:
            last_err = str(e)[:120]
        time.sleep(0.6 * (attempt + 1))
    # 降级：旧链路（SSR 截断 + api 已失效,仅作最后尝试）
    try:
        text = _legacy_fetch(iid)
        if len(text) >= 400:
            return text
        last_err = f"降级链路内容过短({len(text)}字)"
    except Exception as e:
        last_err = str(e)[:120]
    return ""


_LEGACY_CRAWLER = None


def _legacy_fetch(iid):
    global _LEGACY_CRAWLER
    if _LEGACY_CRAWLER is None:
        _LEGACY_CRAWLER = FanqieCrawler(delay=(100, 200))
    return _LEGACY_CRAWLER.fetch_chapter(iid)


def process_book(c, book, plan, session_budget, budget_counter, workers=3):
    segs = {"front": plan["front"], "mid": plan["mid"], "end": plan["end"]}
    print(f"== {book} | 总{plan.get('total','?')}章 ==", flush=True)
    bdir = os.path.join(HOT_DIR, safe_name(book))
    for seg in ("front", "mid", "end"):
        if already_done(bdir, seg):
            print(f"  [{seg}] 已有完成文件,跳过", flush=True)
            continue
        if budget_counter[0] <= 0:
            print("  ! 会话预算用尽,停止(请滑块后重跑续传)", flush=True)
            return False
        entries = segs[seg]
        need = min(25, len(entries))
        if need < 25:
            print(f"  [{seg}] 目录不足 25 章({len(entries)}),按实际抓", flush=True)
        ok, chapters, streak = fetch_segment(c, book, seg, entries[:need], workers)
        budget_counter[0] -= len(chapters)
        if not ok:
            print(f"  ! [{seg}] 会话失效(连续{streak}章空),停止本轮", flush=True)
            return False
        print(f"  [{seg}] 完成 {len(chapters)} 章 | 剩余预算 {budget_counter[0]}", flush=True)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--books", type=int, default=3)
    ap.add_argument("--book", help="书名关键字")
    ap.add_argument("--hot-dir", default=None,
                    help="热书语料目录（默认取环境变量 FANQIE_HOT_DIR，否则仓库内 corpus/fanqie-hot）")
    ap.add_argument("--session-budget", type=int, default=180)
    ap.add_argument("--workers", type=int, default=3, help="并发请求数")
    ap.add_argument("--delay", default="60,150")
    args = ap.parse_args()
    global HOT_DIR
    if args.hot_dir:
        HOT_DIR = args.hot_dir

    plan = load_plan()
    lo, hi = map(int, args.delay.split(","))
    books = list(plan.keys())
    if args.book:
        books = [b for b in books if args.book in b]
        if not books:
            print("未找到匹配书"); sys.exit(1)
    elif args.all:
        pass
    else:
        books = books[: args.books]

    c = FanqieCrawler(delay=(lo, hi))
    budget = [args.session_budget]
    done, failed = 0, 0
    for b in books:
        try:
            cont = process_book(c, b, plan[b], args.session_budget, budget, args.workers)
            if cont:
                done += 1
            else:
                failed += 1
                break
        except Exception as e:
            print(f"! {b} 异常: {str(e)[:120]}", flush=True)
            failed += 1
    print(f"\n完成 {done} 本,中断 {failed} 本 | 剩余预算 {budget[0]}")
    if failed:
        print(">>> 会话失效/预算用尽: 先跑 `python scripts/captcha_once.py <itemId>` 手动过滑块,")
        print("    再重跑同一命令续传(resume 自动跳过已完成段)")


if __name__ == "__main__":
    main()
