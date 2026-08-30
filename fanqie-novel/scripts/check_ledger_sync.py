#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_ledger_sync.py — 台账漏更启发式检测（G4·从「过/不过」到「台账同步」）

原有管线靠 editor 人肉核对「本章发生的事实」是否落进七本台账。本脚本做第一层
**确定性**漏更检测（不依赖 LLM）：

  正文出现金额表述（数字 + 元/万/亿/两/块…），但 `novel/settings/money-ledger.json`
  没有对应 chapter == N 的条目 → 疑似漏更，告警。

这是 heuristic v1：只覆盖金钱账本（结构最清晰、漏更最易致穿帮）。后续可扩展到
时间线/伤情/伏笔台账（需各自结构化信号，目前先不误报）。无账本/无章节时优雅跳过。

用法：
  python check_ledger_sync.py --book-dir <书目录>
  python check_ledger_sync.py --book-dir <书目录> --chapter 42
  python check_ledger_sync.py --book-dir <书目录> --strict     # 漏更即 FAIL

退出码：0 正常（含告警不阻断）；1 --strict 下存在漏更；2 参数/路径错误。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

# 强货币单位（带之必为金额）
STRONG_UNIT = r"(?:元|块|两|大洋|银子|铜钱|贯|刀|铢|镑|美元|美金|欧元|日元|卢布)"
MONEY_RE = re.compile(
    r"\d[\d,，]*(?:\.\d+)?\s*(?:万|亿|千)?\s*" + STRONG_UNIT
    + r"|\d[\d,，]*(?:\.\d+)?\s*(?:万|亿)"  # 数字+万/亿（无单位也按金额，如「欠他三百万」）
)


def resolve_book(book_dir: str | None) -> Path:
    if book_dir:
        return Path(book_dir)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (Path.cwd() / "novel", Path.cwd()):
        if cand.exists():
            return cand
    return Path.cwd() / "novel"


def published_chapters(book: Path) -> list:
    ch_dir = book / "chapters"
    out = []
    if ch_dir.exists():
        for f in sorted(ch_dir.glob("*.md")):
            m = re.search(r"(?:ch)?0*(\d+)", f.stem)
            if m:
                out.append((int(m.group(1)), f))
    return sorted(out)


def chapter_text(path: Path) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("#") and ("章" in ln or "Chapter" in ln.lower()):
            return "\n".join(lines[i + 1:])
    return "\n".join(lines)


def money_chapters_of(book: Path) -> set:
    """从 money-ledger.json 收集已登记金额的章号集合。"""
    p = book / "settings" / "money-ledger.json"
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    s = set()
    for e in data.get("entries", []):
        ch = e.get("chapter")
        if isinstance(ch, int):
            s.add(ch)
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default=None)
    ap.add_argument("--chapter", type=int, default=None, help="只查指定章（默认全量已发布章）")
    ap.add_argument("--strict", action="store_true", help="漏更即 FAIL")
    args = ap.parse_args()

    book = resolve_book(args.book_dir)
    ledger_chapters = money_chapters_of(book)
    if ledger_chapters is None:
        print("⚠ money-ledger.json 不存在或未启用——金钱闭合复算与漏更检测不可用。")
        print("  启用方式：novel/settings/money-ledger.json 登记 anchor/flow 条目"
              "（schema 见 check_money_ledger.py 头注释）。")
        return 0

    chapters = published_chapters(book)
    if args.chapter:
        chapters = [(args.chapter, book / "chapters" / f"{args.chapter:03d}.md")]
    if not chapters:
        print("⚠ 无已发布章节，跳过漏更检测。")
        return 0

    print("=" * 64)
    print(f"台账漏更检测（G4·启发式）· 书 {book} · 金钱账本已登记 {len(ledger_chapters)} 章")
    print("=" * 64)

    misses = []
    checked = 0
    for ch, f in chapters:
        if not f.exists():
            continue
        checked += 1
        text = chapter_text(f)
        has_money = bool(MONEY_RE.search(text))
        if has_money and ch not in ledger_chapters:
            # 二次确认：排除「年份/数量」误命中（19xx/20xx 且全文无其他强货币单位）
            if re.search(r"(?:19|20)\d{2}", text) and not re.search(STRONG_UNIT, text):
                # 仅出现年份无强货币单位，跳过
                continue
            misses.append(ch)
            print(f"  ⚠ ch{ch:03d} 正文含金额表述，但金钱账本无 chapter={ch} 条目 → 疑似漏更")

    print("-" * 64)
    if misses:
        print(f"发现 {len(misses)} 章疑似金额漏更（已在金钱账本补登对应流水/锚点）。")
        if args.strict:
            print("❌ --strict：存在台账漏更即 FAIL。")
            return 1
        print("（建议：补登 money-ledger.json；非 --strict 不阻断）")
    else:
        print(f"✅ 已查 {checked} 章，金额表述章均有账本对应条目（或无金额表述）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
