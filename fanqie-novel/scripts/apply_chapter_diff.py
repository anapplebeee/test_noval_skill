#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_chapter_diff.py — 全书优化闭环·逐章最小修订（P0-2 执行阶段）

把「修订后文本」应用到目标章节：先备份（backup_chapters 双槽快照）→
按原文件换行风格写入 → 输出 unified diff 供编辑门复核。

最小修订原则（44 号档案）：只动工单定位的段落，禁止整章重写；diff 是
修订质量的证据——diff 行数 > 章内工单定位段字数 × 3 时视为超范围。

用法：
  python scripts/apply_chapter_diff.py novel/chapters/005.md revised-005.md
  python scripts/apply_chapter_diff.py <章> <修订稿> --dry-run     # 只预览 diff
  python scripts/apply_chapter_diff.py <章> <修订稿> --no-backup  # 不备份（默认会备份）
  python scripts/apply_chapter_diff.py <章> <修订稿> --stat        # 只出统计

退出码：0 应用成功/无差异；2 用法/文件错误。
"""
import argparse
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def newline_style(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chapter", help="目标章节文件")
    ap.add_argument("revised", help="修订后文本文件（完整章节，非补丁）")
    ap.add_argument("--dry-run", action="store_true", help="只输出 diff，不写文件不备份")
    ap.add_argument("--no-backup", action="store_true", help="应用前不备份（默认备份）")
    ap.add_argument("--stat", action="store_true", help="只输出 diff 统计")
    args = ap.parse_args()

    ch = Path(args.chapter)
    rev = Path(args.revised)
    if not ch.exists():
        print(f"错误: 目标章节不存在 - {ch}")
        return 2
    if not rev.exists():
        print(f"错误: 修订稿不存在 - {rev}")
        return 2

    old = ch.read_text(encoding="utf-8")
    new = rev.read_text(encoding="utf-8")
    if old == new:
        print("无差异：修订稿与当前章节内容相同，未做任何改动。")
        return 0

    diff = list(difflib.unified_diff(old.splitlines(keepends=True),
                                     new.splitlines(keepends=True),
                                     fromfile=str(ch), tofile=str(rev), n=2))
    added = sum(1 for l in diff if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in diff if l.startswith("-") and not l.startswith("---"))
    if args.stat:
        print(f"diff 统计：+{added} / -{removed} 行（{ch.name}）")
        return 0

    if args.dry_run:
        print("".join(diff))
        print(f"\n[dry-run] 未写入。将 +{added}/-{removed} 行。")
        return 0

    if not args.no_backup:
        sys.path.insert(0, str(ROOT / "scripts"))
        from backup_chapters import backup_chapter
        print(backup_chapter(ch))

    nl = newline_style(old)
    ch.write_text(new.replace("\r\n", "\n").replace("\n", nl), encoding="utf-8")
    print("".join(diff))
    print(f"\n✅ 已应用修订（{ch.name}，+{added}/-{removed} 行）。"
          f"修订范围检查：{removed} 行删除 ≤ 工单定位段*3 为宜，超出请人工确认。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
