#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_derived_outline.py — 把 derive_slots 的槽位序列写成可评分的大纲（第九轮）。

正式链路：derive_slots（L1/L2/L3 归档）-> 本脚本（生成大纲）-> measure_structure_similarity（评分）。
本脚本只用 structure_rules 的题材无关规则：
- 功能族 -> 三拍节拍（`beat_track`）
- 强度按章位置线性 2->8
- 关系网只写原型（主角/谜面/协助者），不写任何书名/人名/专有设定

用法：
  python scripts/build_derived_outline.py --slots out.json --out outline.md --title "被测 B"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure_rules import intensity_at, relation_table  # noqa: E402


def build(slots: list[dict], title: str) -> str:
    total = len(slots)
    lines = [
        f"# {title}",
        "",
        "> 由 derive_slots.py 的槽位序列生成；节拍/强度/关系网由题材无关结构规则展开，"
        "不含任何具体书的人名、情节或专有设定。",
        "",
        "## 章节卡",
        "",
        "| 章 | 卷 | 功能族 | 节拍 | 强度 | 信息差 |",
        "|---|---|---|---|---|---|",
    ]
    for i, s in enumerate(slots, 1):
        lines.append(
            f"| {s.get('no', i)} | 1 | {s['family']} | {s.get('beat', '')} | "
            f"{intensity_at(i, total)} |  |")
    lines += ["", "## 关系网", "", relation_table(), ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="槽位 JSON -> 可评分结构大纲")
    ap.add_argument("--slots", required=True, help="derive_slots --json --out 的产物")
    ap.add_argument("--out", required=True, help="输出 Markdown")
    ap.add_argument("--title", default="归纳器推导的大纲（被测 B）")
    ap.add_argument("--chapters", type=int, default=0, help="只取前 N 章（0=全部，用于与 A 对齐）")
    args = ap.parse_args()

    data = json.loads(Path(args.slots).read_text(encoding="utf-8"))
    slots = data.get("slots") if isinstance(data, dict) else data
    if not slots:
        print("槽位为空，拒绝生成空大纲", file=sys.stderr)
        return 2
    if args.chapters and args.chapters > 0:
        slots = slots[:args.chapters]
    text = build(slots, args.title)
    Path(args.out).write_text(text, encoding="utf-8")
    print(f"{args.out} | chapters={len(slots)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
