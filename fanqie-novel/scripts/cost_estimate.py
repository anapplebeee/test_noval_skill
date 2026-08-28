#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cost_estimate.py — 单章成本基线估算器（路线图 P0：先算账再优化）

方法：扫描书目录中每章的实际产物体积（上下文包/剧情稿/正文/三门报告/state diff），
按「角色调用 = 输入产物 + 输出产物」还原每次重型调用的字符量，经 token 折算系数
与模型单价输出单章成本；并给出量产档（fluent-drafting：省略 reader 门）对比。

折算假设（可用参数覆盖）：中文 1 字 ≈ --ratio 个 token（默认 0.75，主流国产模型经验值）。
价格单位：元 / 百万 token。

用法:
    python scripts/cost_estimate.py --book-dir novel-bz
    python scripts/cost_estimate.py --book-dir novel-bz --price-in 2 --price-out 8
    python scripts/cost_estimate.py --book-dir novel-bz --chapters-per-day 5

退出码：0 正常 / 2 参数错误。
"""
import argparse
import json
import os
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent


def resolve_book(v):
    if v:
        return Path(v)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    return ROOT / "novel"


def fsize(p: Path) -> int:
    try:
        return len(p.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="单章成本基线估算器")
    ap.add_argument("--book-dir", default=None)
    ap.add_argument("--price-in", type=float, default=2.0, help="输入价 元/百万token")
    ap.add_argument("--price-out", type=float, default=8.0, help="输出价 元/百万token")
    ap.add_argument("--ratio", type=float, default=0.75, help="中文→token 折算系数")
    ap.add_argument("--chapters-per-day", type=int, default=2)
    args = ap.parse_args()
    book = resolve_book(args.book_dir)

    if not (book / "chapters").exists():
        print(f"错误: {book}/chapters 不存在")
        return 2

    def tok(chars):
        return int(chars * args.ratio)

    def cost(i_chars, o_chars):
        return tok(i_chars) * args.price_in / 1e6 + tok(o_chars) * args.price_out / 1e6

    # 调用结构：(阶段, 输入来源, 输出来源, 是否量产档保留)
    STAGE_CALLS = [
        ("novelist·剧情稿", ["pack"], None, True),
        ("novelist·语言稿", ["pack", "plot"], ["chapter"], True),
        ("editor门", ["chapter"], ["editor"], True),
        ("reader门", ["chapter"], ["reader"], False),
        ("proofreader", ["chapter"], ["proofread"], True),
        ("novelist·statediff", ["chapter"], ["diff"], True),
        ("fix-agent(均摊1轮)", ["chapter", "editor"], [], True),
    ]

    chapters = sorted((book / "chapters").glob("*.md"))
    rows = []
    for ch_file in chapters:
        import re
        m = re.search(r"(?:ch)?0*(\d+)", ch_file.stem)
        if not m:
            continue
        n = int(m.group(1))
        nn = f"{n:03d}"
        files = {
            "pack": book / f"context-pack-ch{nn}.md",
            "plot": book / "reports" / f"ch{nn}-draft-plot.md",
            "chapter": ch_file,
            "editor": book / "reports" / f"ch{nn}-editor-gate.md",
            "reader": book / "reports" / f"ch{nn}-reader-gate.md",
            "proofread": book / "reports" / f"ch{nn}-proofreader.md",
            "diff": book / "state" / f"state-diff-ch{nn}.json",
        }
        sizes = {k: fsize(p) for k, p in files.items()}
        full = lite = 0.0
        detail = []
        for name, ins, outs, keep in STAGE_CALLS:
            i_chars = sum(sizes.get(k, 0) for k in ins)
            o_chars = sum(sizes.get(k, 0) for k in (outs or []))
            o_chars = max(o_chars, 400)   # 报告类输出下限估计（骨架也有）
            c = cost(i_chars, o_chars)
            full += c
            if keep:
                lite += c
                detail.append(f"{name} ¥{c:.3f}")
        rows.append({"n": n, "full": full, "lite": lite,
                     "chars": sizes["chapter"]})

    if not rows:
        print("无章节可估算")
        return 0

    W = 64
    print("=" * W)
    print(f"单章成本基线 · {book.name} · 价入{args.price_in}/出{args.price_out} 元每百万token"
          f" · 折算{args.ratio}")
    print("=" * W)
    for r in rows:
        print(f"ch{r['n']:03d} 正文{r['chars']:>5}字  全量双门 ¥{r['full']:.3f}  "
              f"量产档 ¥{r['lite']:.3f}")
    avg_f = sum(r["full"] for r in rows) / len(rows)
    avg_l = sum(r["lite"] for r in rows) / len(rows)
    print("-" * W)
    print(f"均值: 全量双门 ¥{avg_f:.3f}/章 · 量产档 ¥{avg_l:.3f}/章 "
          f"(节省 {(1 - avg_l / avg_f) * 100:.0f}%)")
    month_f = avg_f * args.chapters_per_day * 30
    month_l = avg_l * args.chapters_per_day * 30
    print(f"月度投影({args.chapters_per_day}章/日×30): 全量 ¥{month_f:.0f} · "
          f"量产档 ¥{month_l:.0f}")
    print("-" * W)
    print("说明: 基于《死者备注》式产物体积的静态估算；未含 fix-agent 多轮、")
    print("      重跑门禁与评审采样的放大系数。真实记账请用 orchestrator.py cost。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
