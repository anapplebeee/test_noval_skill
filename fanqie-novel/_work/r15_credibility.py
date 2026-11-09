#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十五轮可信度核算：语料普查 / 逐本误杀 / Wilson 区间 / 留一法 / 均衡性。

复用第十四轮的干净集定义（8 本热书 × 前 8 个合格章）。
不落原文，只输出统计量。
"""
import importlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(r"X:\doc\fanqie-novel")
OUT = ROOT / "_work" / "r15_credibility.json"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "_work"))
import r14_eval as R  # noqa: E402

GATES = [
    ("escape", "check_escape_residue"), ("markdown", "check_markdown_residue"),
    ("meta", "check_meta_text"), ("quote", "check_quote_balance"),
    ("dup", "check_dup_text"), ("number", "check_number_conflict"),
    ("time", "check_time_order"), ("compliance", "check_compliance"),
    ("plagiarism", "check_plagiarism"),
]
DRIVE = {
    "七楼的灯": "叙述", "序列公路求生：我在末日升级物资": "叙述", "封印天尊": "叙述",
    "开局被甩，我转身成为亿万富翁": "对话", "海棠宫阙": "混合",
    "NBA：神级徽章，我投篮就变强": "混合", "穿越五零国家送我去留学": "对话",
    "都市读心神尊": "混合",
}


def wilson(x, n, z=1.959964):
    if n == 0:
        return (0.0, 1.0)
    p = x / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def cp_upper_zero(n, alpha=0.05):
    return 1 - alpha ** (1 / n)


def n_for_zero_upper(target=0.05, z=1.959964):
    n = 1
    while True:
        if wilson(0, n, z)[1] <= target:
            return n
        n += 1


def main():
    books = {name: R.load_book(name) for name, _ in R.BOOKS}
    census = {}
    clean = []
    for name, items in books.items():
        cjks = [R.dc.cjk_len(t) for _, t in items]
        cjks_sorted = sorted(cjks)
        census[name] = {
            "genre": dict(R.BOOKS)[name], "drive": DRIVE[name],
            "chapters": len(items), "cjk": sum(cjks),
            "min": min(cjks), "median": cjks_sorted[len(cjks_sorted) // 2], "max": max(cjks),
            "dialogue_share": round(sum(R.dialogue_share(t) for _, t in items) / len(items), 4),
        }
        clean.extend((name, fn, t) for fn, t in items)

    fp_counts, per_book = {}, {}
    details = {}
    for gname, mod in GATES:
        scan = importlib.import_module(mod).scan
        counts = {b: 0 for b in books}
        det = []
        for b, fn, text in clean:
            fs = scan([R.mk(fn, text)], R.OPTS)
            if fs:
                counts[b] += 1
                det.append(f"{b}/{fn}:{len(fs)}")
        fp_counts[gname] = sum(counts.values())
        per_book[gname] = {b: round(c / len(books[b]), 4) for b, c in counts.items()}
        details[gname] = det

    # 章号闸按书
    scan_num = importlib.import_module("check_chapter_numbering").scan
    num_hits = {}
    for b, items in books.items():
        chs = [R.mk(fn, t) for fn, t in items]
        num_hits[b] = bool(scan_num(chs, R.OPTS))
    fp_counts["numbering"] = sum(num_hits.values())
    per_book["numbering"] = {b: (1.0 if v else 0.0) for b, v in num_hits.items()}
    details["numbering"] = [b for b, v in num_hits.items() if v]

    n = len(clean)
    intervals = {}
    for g, x in fp_counts.items():
        lo, hi = wilson(x, n)
        intervals[g] = {"hits": x, "n": n, "rate": round(x / n, 4),
                        "wilson95": [round(lo, 4), round(hi, 4)],
                        "cp_upper95": round(cp_upper_zero(n) if x == 0 else 1.0, 4),
                        "per_book": per_book[g]}

    # 留一法：阈值全部为固定客观阈值，无任何语料分位参与；留出后阈值不变，逐本误杀率即 per_book
    loo = {}
    for g in fp_counts:
        vals = per_book[g]
        loo[g] = {"max_book_rate": max(vals.values()),
                  "books_over_5pct": [b for b, v in vals.items() if v > 0.05]}

    summary = {
        "books": len(books), "chapters": n,
        "cjk_total": sum(c["cjk"] for c in census.values()),
        "census": census,
        "mutation_counts": R.run_matrix.__doc__ and None,
        "fp": intervals,
        "loo": loo,
        "required_n_wilson_zero": n_for_zero_upper(0.05),
        "required_n_cp_zero": math.ceil(math.log(0.05) / math.log(0.95)),
        "leakage": {
            "clean_books": sorted(books),
            "ref_book": R.REF_BOOK,
            "ref_in_clean": R.REF_BOOK in books,
            "mutation_source": "每个变异体由同章干净文本注入单一缺陷生成（配对设计，不独立）",
        },
    }
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("books", "chapters", "cjk_total",
                                              "required_n_wilson_zero", "required_n_cp_zero")},
                     ensure_ascii=False))
    for b, c in census.items():
        print(f"{b}\t{c['genre']}\t{c['drive']}\t{c['chapters']}章\t{c['cjk']}字\t"
              f"min/med/max={c['min']}/{c['median']}/{c['max']}\t对话{c['dialogue_share']:.1%}")
    for g, v in intervals.items():
        print(f"{g:<11} {v['hits']}/{v['n']} = {v['rate']:.1%}  Wilson95={v['wilson95']}  "
              f"超5%的书={loo[g]['books_over_5pct']}  max_book={loo[g]['max_book_rate']:.1%}")
        if details[g]:
            print("    " + " | ".join(details[g]))
    print(f"JSON: {OUT}")


if __name__ == "__main__":
    main()
