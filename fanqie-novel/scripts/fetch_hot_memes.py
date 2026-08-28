# -*- coding: utf-8 -*-
"""
fetch_hot_memes.py — 近 5 年网络热梗候选采集（能力 55）

抓取公开热榜（百度热搜 / 微博热搜 / 知乎热榜），输出候选梗清单
`hot-memes-YYYYMMDD.txt`（梗 + 热度 + 来源），供人工过「筛选五问」入库
book-config §十六 热梗快照。

用法：
    python scripts/fetch_hot_memes.py [--out DIR]

说明：
    - 百度热搜 / 知乎热榜走公开接口，一般可直抓；
    - 微博热搜反爬强，失败时打印 [人工补充] 提示，不中断；
    - 本脚本产出「候选」，入库筛选必须由人执行（梗的读者/场合/时效/
      人设/审核五问无法自动化）。
"""
import argparse
import datetime
import json
import os
import re
import sys
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")


def http_get(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_baidu():
    """百度热搜实时榜（HTML 解析，JSON→标签两级降级）。"""
    items = []
    try:
        html = http_get("https://top.baidu.com/board?tab=realtime")
        # 先试 JSON 提取
        m = re.search(r'window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*</script>', html, re.S)
        if not m:
            m = re.search(r'<!--\s*(\{.*?\})\s*-->', html, re.S)
        if m:
            data = json.loads(m.group(1))
            for card in data.get("data", {}).get("cards", []):
                for c in card.get("content", []):
                    w = c.get("word", "")
                    hot = c.get("hotScore") or c.get("desc") or ""
                    if w:
                        items.append((w, hot, "百度热搜"))
        # JSON 没中 → HTML 标签降级
        if not items:
            for m in re.finditer(r'class="c-single-text-ellipsis"[^>]*>(.*?)</', html, re.S):
                w = re.sub(r"<[^>]+>", "", m.group(1)).strip()
                if w and 2 <= len(w) <= 30:
                    items.append((w, "", "百度热搜"))
    except Exception as e:
        print("[百度热搜] 失败:", e, "→ 人工补充")
    return items


def fetch_zhihu():
    """知乎热榜公开 JSON 接口。"""
    items = []
    try:
        raw = http_get("https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit=50")
        data = json.loads(raw)
        for d in data.get("data", []):
            t = d.get("target", {})
            title = t.get("title", "")
            if title:
                items.append((title, str(d.get("detail_text", "")), "知乎热榜"))
    except Exception as e:
        print("[知乎热榜] 失败:", e, "→ 人工补充")
    return items


def fetch_weibo():
    """微博热搜（反爬强，尽力而为）。"""
    items = []
    try:
        html = http_get("https://s.weibo.com/top/summary")
        for m in re.finditer(r'<td class="td-02">\s*<a[^>]*>(.*?)</a>', html, re.S):
            w = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            if w:
                items.append((w, "", "微博热搜"))
    except Exception as e:
        print("[微博热搜] 失败:", e, "→ 人工补充")
    return items


def main():
    ap = argparse.ArgumentParser(description="近 5 年网络热梗候选采集")
    default_out = os.environ.get("FANQIE_BOOK_DIR") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "novel")
    ap.add_argument("--out", default=default_out,
                    help="输出目录（默认取环境变量 FANQIE_BOOK_DIR，否则为 ../novel）")
    args = ap.parse_args()

    all_items = []
    for fn in (fetch_baidu, fetch_weibo, fetch_zhihu):
        try:
            all_items.extend(fn())
        except Exception as e:
            print(f"[{fn.__name__}] 异常:", e)

    # 去重（跨源同名只留一个）
    seen, uniq = set(), []
    for w, hot, src in all_items:
        k = w.strip()
        if not k or k in seen:
            continue
        seen.add(k)
        uniq.append((k, hot, src))

    stamp = datetime.date.today().strftime("%Y%m%d")
    out = os.path.join(args.out, f"hot-memes-{stamp}.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write(f"# 热梗候选清单 {stamp}（来源：百度热搜/微博热搜/知乎热榜）\n")
        f.write("# 用法：人工过「筛选五问」后，入库 novel/settings/book-config.md §十六 热梗快照\n\n")
        for w, hot, src in uniq:
            f.write(f"- {w}\t{hot}\t{src}\n")
    print(f"候选 {len(uniq)} 条 → {out}")
    print("提示：梗的入库筛选（读者懂吗/场合对吗/时效内吗/人设匹配吗/审核能过吗）必须人工执行，"
          "规范见 references/41-pre-book-research.md §二")


if __name__ == "__main__":
    sys.exit(main())
