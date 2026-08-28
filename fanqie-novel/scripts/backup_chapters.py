#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""backup_chapters.py — 章节修订前版本留存（B5 防改崩无法回滚）

用途：任何对已存在章节的修订（editor 门 FAIL 召回 novelist、分段审查回溯、
全书优化工单、手动润色）执行**前**，先把当前版本快照进 `chapters/.bak/`。

版本模型（固定双槽轮转，无删除操作，跨环境安全）：
  - `.bak/<章节名>.rev1.md` —— 最新快照（本次修订前的版本）
  - `.bak/<章节名>.rev2.md` —— 上一版快照（上上次修订前的版本）
  - 每次备份：rev1 内容滚动到 rev2，当前章节写入 rev1；内容与 rev1 相同则跳过
  - 回滚：把 rev1（最近一版）或 rev2（上上一版）复制回章节目录覆盖即可
  - `.bak/BACKUP-LOG.md` 追加备份时间线（谁在何时存了哪章）

用法：
  python scripts/backup_chapters.py novel/chapters/001.md        # 单章
  python scripts/backup_chapters.py --all novel/chapters/        # 整卷（批量修订前）
  python scripts/backup_chapters.py --auto                       # 自动探测 novel/chapters/

输出：逐章报告 + 汇总；退出码 0 正常，2 用法错误。
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def backup_chapter(chapter: Path) -> str:
    """备份单章（双槽轮转），返回状态描述。"""
    if not chapter.exists():
        return f"跳过（不存在）: {chapter}"
    text = chapter.read_text(encoding="utf-8")
    bdir = chapter.parent / ".bak"
    bdir.mkdir(exist_ok=True)
    rev1 = bdir / f"{chapter.name}.rev1.md"
    rev2 = bdir / f"{chapter.name}.rev2.md"

    if rev1.exists() and rev1.read_text(encoding="utf-8") == text:
        return f"跳过（与最新备份相同）: {chapter.name}"

    rolled = "，原 rev1→rev2" if rev1.exists() else ""
    if rev1.exists():
        rev2.write_text(rev1.read_text(encoding="utf-8"), encoding="utf-8")
    rev1.write_text(text, encoding="utf-8")

    # 时间线日志（追加，不删除）
    log = bdir / "BACKUP-LOG.md"
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"- {stamp} {chapter.name} 存入 rev1{rolled}\n")
    return f"已备份: {chapter.name} -> .bak/{chapter.name}.rev1.md{rolled}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", help="章节文件或目录；省略时需配 --auto")
    ap.add_argument("--all", action="store_true", help="目标为目录，备份目录下全部 *.md（不含 .bak）")
    ap.add_argument("--auto", action="store_true", help="自动探测 novel/chapters/ 下全部章节")
    args = ap.parse_args()

    chapters = []
    if args.auto:
        d = ROOT / "novel" / "chapters"
        if not d.exists():
            print(f"错误: 未找到章节目录 {d}")
            return 2
        chapters = sorted(d.glob("*.md"), key=lambda p: p.name)
    elif args.all:
        d = Path(args.target) if args.target else None
        if not d or not d.is_dir():
            print("错误: --all 需要一个存在的目录")
            return 2
        chapters = sorted(d.glob("*.md"), key=lambda p: p.name)
    elif args.target:
        chapters = [Path(args.target)]
    else:
        print(__doc__)
        return 2

    done = skipped = 0
    for ch in chapters:
        msg = backup_chapter(ch)
        print(msg)
        if msg.startswith("已备份"):
            done += 1
        else:
            skipped += 1
    print(f"\n汇总：备份 {done} 章，跳过 {skipped} 章（每章固定保留 rev1 最新 / rev2 上一版）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
