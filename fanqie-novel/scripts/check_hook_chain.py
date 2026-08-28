#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_hook_chain.py — 章末钩子强度链检查（能力 22 双悬念 + 37 黄金链辅助）

把每章章末钩子按 0-3 级串成曲线（口径同 check_opening_retention）：
  3=行动倒计时/具体威胁，2=具体行动预告，1=事实疑点，0=无检出
红线：
  - 连续 ≥2 章 ≤1 级：钩子链疲软，退回补强
  - 前 3 章任一章 ≤1 级：黄金期钩子不合格
  - （等级曲线仅供参考：3/2 连续出现不视为问题，0/1 连续才是疲软）

用法:
    python scripts/check_hook_chain.py --all novel/chapters
    python scripts/check_hook_chain.py --all novel/chapters --strict --json
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_opening_retention import analyze  # noqa: E402

DEFAULT_TERMS = "账本,查账,算账,对账,调度金,系统,面板,任务,金手指,能力,觉醒,血条,看见,浮现"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", required=True)
    ap.add_argument("--chapters", type=int, default=0, help="只检查前 N 章；0=全部")
    ap.add_argument("--terms", default=DEFAULT_TERMS)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = Path(args.all)
    if not d.exists():
        print(f"错误: 目录不存在 - {d}")
        return 2
    terms = [t.strip() for t in args.terms.split(",") if t.strip()]
    files = sorted([p for p in d.glob("*.md") if re.search(r"\d{3,4}", p.name)])
    if args.chapters:
        files = files[: args.chapters]
    rows = [analyze(p, terms) for p in files]
    levels = [r["hook_level"] for r in rows]

    warnings = []
    run_start, run = 0, 0
    for i, lv in enumerate(levels):
        if lv <= 1:
            if run == 0:
                run_start = i
            run += 1
            if run >= 2:
                warnings.append(f"连续 {run} 章钩子 ≤1 级：ch{rows[run_start]['chapter']}-ch{rows[i]['chapter']}")
        else:
            run = 0
    for r in rows[:3]:
        if r["hook_level"] <= 1:
            warnings.append(f"前 3 章钩子不合格：ch{r['chapter']} 为 {r['hook_level']} 级")

    curve = "  ".join(f"ch{r['chapter']}:{r['hook_level']}" for r in rows)
    if args.json:
        print(json.dumps({"curve": curve, "levels": [{"chapter": r["chapter"], "level": r["hook_level"], "title": r["title"]} for r in rows], "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        print("=" * 64)
        print("章末钩子强度链检查（0-3 级）")
        print("=" * 64)
        print(curve)
        for w in warnings:
            print("⚠️  " + w)
        if not warnings:
            print("✅ 钩子链健康：无连续疲软、前 3 章达标、无同质段。")
    return 1 if (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
