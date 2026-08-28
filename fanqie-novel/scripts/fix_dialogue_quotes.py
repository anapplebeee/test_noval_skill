#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fix_dialogue_quotes.py — 章节对话引号规范化（写作管线固化步骤）

背景：部分编辑器/工具链会把中文弯引号 "" 落盘为半角直引号 "，导致
check_dialogue_ratio 对话统计为 0%、排版观感劣化。本脚本把成对直引号
还原为全角弯引号（奇数个直引号时最后一个悬空引号保持原样并告警）。

用法:
    python scripts/fix_dialogue_quotes.py <章节目录|单章路径> [--dry-run]
例:
    python scripts/fix_dialogue_quotes.py novel/chapters
    python scripts/fix_dialogue_quotes.py novel/chapters/001.md --dry-run

建议接入点：novelist 交稿自检前、orchestrator language_pass 步之后。
"""
import argparse
import sys
from pathlib import Path

LQ, RQ = "\u201c", "\u201d"


def fix_text(text: str):
    out = []
    open_q = True
    fixed = 0
    for ch in text:
        if ch == '"':
            out.append(LQ if open_q else RQ)
            open_q = not open_q
            fixed += 1
        else:
            out.append(ch)
    return "".join(out), fixed, (not open_q)  # 悬空=True


def main():
    ap = argparse.ArgumentParser(description="章节对话引号规范化")
    ap.add_argument("target", help="章节目录或单章 .md 路径")
    ap.add_argument("--dry-run", action="store_true", help="只报告不写盘")
    args = ap.parse_args()

    target = Path(args.target)
    if target.is_dir():
        files = sorted(target.glob("*.md"))
    elif target.suffix == ".md":
        files = [target]
    else:
        print(f"错误: {target} 不是目录或 .md 文件")
        return 2
    if not files:
        print(f"未找到 .md 文件: {target}")
        return 2

    total_fixed, warn_dangling = 0, []
    for f in files:
        t = f.read_text(encoding="utf-8")
        if '"' not in t:
            continue
        new_t, n, dangling = fix_text(t)
        if dangling:
            warn_dangling.append(f.name)
        if not args.dry_run:
            f.write_text(new_t, encoding="utf-8")
        total_fixed += n
        print(f"{'[dry] ' if args.dry_run else ''}{f.name}: 替换 {n} 个直引号")

    print(f"合计替换 {total_fixed} 个" + ("（dry-run 未写盘）" if args.dry_run else ""))
    for name in warn_dangling:
        print(f"⚠ {name}: 直引号为奇数，末尾存在悬空引号，请人工核对")
    return 0


if __name__ == "__main__":
    sys.exit(main())
