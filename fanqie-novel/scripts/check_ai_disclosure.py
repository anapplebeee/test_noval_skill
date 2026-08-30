#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_ai_disclosure.py — AI 参与度声明合规门禁（G5·合规产出物）

背景：番茄/晋江/起点等平台均要求标注 AI 参与度（见 analysis/skill-gap-audit
2026-08-30.md §一.1）。原 skill 生成物中**没有任何字段能证明人工参与了多少**，
提交平台前存在合规风险。

本脚本在「提交平台前」必跑，检查两项：
  1. book-config（模板或本书）包含「§二十 AI 参与度声明」——声明 AI 承担环节、
     人工承担环节、人工改写比例自评；
  2. 本书存在 novel/ai-involvement.md 且已有采集记录（由 apply_chapter_diff.py
     在每次修订时自动写入 diff 行数/总行数，即「可举证的人工参与度」）。

任一缺失 → FAIL（阻断提交），退出码非 0。

用法：
  python check_ai_disclosure.py --config novel/settings/book-config.md
  python check_ai_disclosure.py --book-dir <书目录>
  python check_ai_disclosure.py --template   # 仅校验随附模板是否已含 §二十

退出码：0 合规齐备；非 0 缺失声明或采集记录。
"""
import argparse
import os
import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = SKILL_ROOT / "references" / "book-config.template.md"


def find_config(args) -> Path | None:
    if args.config:
        p = Path(args.config)
        return p if p.exists() else None
    if args.template:
        return TEMPLATE if TEMPLATE.exists() else None
    if args.book_dir:
        # book_dir 指向 novel/ 工作区（与 check_money_ledger/build_hook_agenda 约定一致）
        cand = Path(args.book_dir) / "settings" / "book-config.md"
        if cand.exists():
            return cand
        # 兼容集中式：book_dir 下直接 book-config.md
        cand2 = Path(args.book_dir) / "book-config.md"
        return cand2 if cand2.exists() else None
    # 默认：环境变量指向的书目录
    bd = os.environ.get("FANQIE_BOOK_DIR")
    if bd:
        cand = Path(bd) / "settings" / "book-config.md"
        if cand.exists():
            return cand
    return None


def has_disclosure_section(text: str) -> bool:
    """检测 §二十 AI 参与度声明 段是否存在（容错多种写法）。"""
    patterns = [
        r"AI\s*参与度",
        r"参与声明",
        r"人工参与",
        r"§\s*二十",
    ]
    has_section = False
    for line in text.splitlines():
        if re.match(r"^#{1,4}\s*.*(AI\s*参与度|参与声明|人工参与).*", line):
            has_section = True
            break
    # 退一步：全文出现关键词 + 出现「二十」章节号也算
    if not has_section and re.search(r"§\s*二十", text) and re.search(r"AI\s*参与度|人工参与", text):
        has_section = True
    return has_section


def check_involvement_log(book_dir: Path | None) -> tuple[bool, str]:
    if not book_dir:
        return False, "未提供书目录，无法核对 ai-involvement.md"
    # book_dir 指向 novel/ 工作区
    cand = book_dir / "ai-involvement.md"
    if not cand.exists():
        return False, f"缺失 {book_dir / 'ai-involvement.md'}（apply_chapter_diff.py 会自动采集）"
    try:
        lines = [l for l in cand.read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.strip().startswith("#")]
    except OSError:
        return False, "ai-involvement.md 读取失败"
    if len(lines) < 1:
        return False, "ai-involvement.md 为空（尚无任何修订采集记录）"
    return True, f"已采集 {len(lines)} 条人工参与度记录"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", help="book-config.md 路径")
    ap.add_argument("--book-dir", help="书目录（用于定位 novel/ai-involvement.md）")
    ap.add_argument("--template", action="store_true", help="仅校验随附模板")
    args = ap.parse_args()

    print("=" * 64)
    print("AI 参与度合规门禁（G5）")
    print("=" * 64)

    cfg = find_config(args)
    if not cfg:
        print("❌ 未找到 book-config（--config / --book-dir / --template 均失败）")
        return 1

    text = cfg.read_text(encoding="utf-8", errors="replace")
    ok_section = has_disclosure_section(text)
    print(f"  [1] §二十 AI 参与度声明：{'✅ 存在' if ok_section else '❌ 缺失'}  ({cfg.name})")

    # 采集记录仅在真实书目录时核对
    book_dir = None
    if args.book_dir:
        book_dir = Path(args.book_dir)
    elif os.environ.get("FANQIE_BOOK_DIR"):
        book_dir = Path(os.environ["FANQIE_BOOK_DIR"])
    ok_log, msg_log = (True, "（模板模式跳过采集记录核对）") if args.template else check_involvement_log(book_dir)
    print(f"  [2] 人工参与度采集记录：{'✅ ' + msg_log if ok_log else '❌ ' + msg_log}")

    if ok_section and ok_log:
        print("=" * 64)
        print("✅ AI 参与度合规齐备，可提交平台。")
        return 0
    print("=" * 64)
    print("❌ 合规缺失：提交平台前须补齐（声明 + 采集记录），否则存在违规风险。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
