#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_hook_agenda.py — 钩子议程执行比对（G3·钩子治理从事后改事前·比对半）

`build_hook_agenda.py` 在写章前生成 `novel/hook-agenda-chNNN.md`（本章计划推进/回收的
钩子清单）。本脚本在写章后运行，比对「议程计划」与「章节实际执行」：

  - 议程里「回收窗口 == 本章」的钩子，本章是否真的推进/回收了
      · 正文出现该钩子内容片段 → 视为「已推进/提及」
      · 伏笔台账该钩子状态翻为「回收」且回收章 == 本章 → 视为「已回收」
      · 两者皆无 → 预警（--strict 时 FAIL）：回收窗口到期但未处理
  - 窗口 > 本章的钩子 → 信息项（计划在未来章处理）

纯标准库；不依赖 LLM。无议程文件时退化为指引（退出码 2，不阻断）。

用法：
  python check_hook_agenda.py --chapter 42
  python check_hook_agenda.py --chapter 42 --book-dir <书目录>
  python check_hook_agenda.py --chapter 42 --strict        # 到期未处理才 FAIL
  python check_hook_agenda.py --chapter 42 --agenda novel/hook-agenda-ch042.md

退出码：0 正常（含预警但不阻断）；1 --strict 下到期未处理；2 无议程/参数错误。
"""
import argparse
import os
import re
import sys
from pathlib import Path

CH_RE = re.compile(r"(?:ch|第)\s*(\d+)\s*(?:章)?", re.I)
WINDOW_RE = re.compile(r"(?:预计)?(?:回收)?窗口\s*[:：]\s*ch?\s*(\d+)", re.I)
DONE_WORDS = ["已回收", "已闭环", "回收完"]


def find_agenda(ch: int, book_dir: Path | None) -> Path | None:
    cands = []
    if book_dir:
        cands.append(book_dir / "novel" / f"hook-agenda-ch{ch:03d}.md")
        cands.append(book_dir / f"hook-agenda-ch{ch:03d}.md")
    cands.append(Path("novel") / f"hook-agenda-ch{ch:03d}.md")
    cands.append(Path(f"hook-agenda-ch{ch:03d}.md"))
    if os.environ.get("FANQIE_BOOK_DIR"):
        b = Path(os.environ["FANQIE_BOOK_DIR"])
        cands.append(b / "novel" / f"hook-agenda-ch{ch:03d}.md")
    for c in cands:
        if c.exists():
            return c
    return None


def find_ledger(book_dir: Path | None) -> Path | None:
    cands = []
    if book_dir:
        cands += [book_dir / "novel" / "foreshadowing.md",
                  book_dir / "foreshadowing.md"]
    cands += [Path("novel/foreshadowing.md"), Path("foreshadowing.md")]
    if os.environ.get("FANQIE_BOOK_DIR"):
        b = Path(os.environ["FANQIE_BOOK_DIR"])
        cands += [b / "novel" / "foreshadowing.md", b / "foreshadowing.md"]
    for c in cands:
        if c.exists():
            return c
    return None


def find_chapter(ch: int, book_dir: Path | None) -> Path | None:
    cands = []
    if book_dir:
        cands.append(book_dir / "novel" / "chapters" / f"ch{ch:03d}.md")
        cands.append(book_dir / "chapters" / f"ch{ch:03d}.md")
    for pat in (f"novel/chapters/{ch:03d}.md", f"novel/chapters/ch{ch:03d}.md",
                f"chapters/{ch:03d}.md", f"chapters/ch{ch:03d}.md"):
        cands.append(Path(pat))
    for c in cands:
        if c.exists():
            return c
    return None


def parse_agenda(text: str) -> list:
    """解析议程表格：| 钩子ID | 内容 | 埋设章 | 回收窗口 | 本章计划 |"""
    rows = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        if re.match(r"\|\s*-+", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 4:
            continue
        # 表头识别
        if cells[0] in ("钩子ID", "钩子") or cells[0].startswith("钩子"):
            continue
        hid = cells[0]
        content = cells[1] if len(cells) > 1 else ""
        mw = CH_RE.search(cells[3]) if len(cells) > 3 else None
        window = int(mw.group(1)) if mw else None
        rows.append({"id": hid, "content": content, "window": window})
    return rows


def _search_token(content: str) -> str:
    """取钩子内容里最可能出现在正文的关键片段（首个标点前，最长 10 字）。"""
    c = re.split(r"[：:，。；、！？\n「」""'']", content)[0].strip()
    return c[:10] if len(c) >= 2 else content[:10]


def chapter_mentions(chapter_text: str, content: str) -> bool:
    """钩子内容是否在正文中出现（启发式：取首个关键片段做子串匹配）。"""
    token = _search_token(content)
    if len(token) >= 2 and token in chapter_text:
        return True
    # 退路：整段前 6 字
    head = content[:6]
    return len(head) >= 2 and head in chapter_text


def ledger_recovered(ledger_text: str, hid: str, ch: int) -> bool:
    """议程钩子 ID 是否在伏笔台账中已回收且回收章 == 本章（仅表格格式 ID 能对上）。"""
    for line in ledger_text.splitlines():
        if line.strip().startswith("|") and not re.match(r"\|\s*-+", line.strip()):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not cells or cells[0] != hid:
                continue
            if any(w in line for w in DONE_WORDS):
                rm = re.search(r"(?:已回收|已闭环)\s*[:：]?\s*(?:ch|第)?\s*(\d+)", line, re.I)
                rch = int(rm.group(1)) if rm else None
                if rch is None:
                    # 状态为回收但无回收章：保守视为已回收（不判未处理）
                    return True
                return rch == ch
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", type=int, required=True, help="目标章号")
    ap.add_argument("--book-dir", default=None)
    ap.add_argument("--agenda", default=None, help="指定议程文件路径（默认自动探测）")
    ap.add_argument("--strict", action="store_true", help="回收窗口到期未处理 → FAIL")
    args = ap.parse_args()

    ch = args.chapter
    bd = Path(args.book_dir) if args.book_dir else None

    agenda = Path(args.agenda) if args.agenda else find_agenda(ch, bd)
    if not agenda or not agenda.exists():
        print(f"⚠ 未找到钩子议程 novel/hook-agenda-ch{ch:03d}.md")
        print("  写章前请先跑 build_hook_agenda.py --chapter %d 生成议程，再写章后跑本脚本比对。" % ch)
        return 2

    rows = parse_agenda(agenda.read_text(encoding="utf-8", errors="replace"))
    if not rows:
        print(f"议程 {agenda} 无有效钩子行（或仅是「无窗口内开放钩子」占位）。")
        return 0

    chapter = find_chapter(ch, bd)
    chapter_text = chapter.read_text(encoding="utf-8", errors="replace") if chapter else ""
    if not chapter:
        print(f"⚠ 未找到本章正文 novel/chapters/{ch:03d}.md，无法比对实际执行。")

    ledger = find_ledger(bd)
    ledger_text = ledger.read_text(encoding="utf-8", errors="replace") if ledger else ""

    print("=" * 64)
    print(f"钩子议程比对（G3）· ch{ch:03d} · 议程 {len(rows)} 条计划钩子")
    print("=" * 64)

    due_unhandled = []
    for r in rows:
        hid, content, window = r["id"], r["content"], r["window"]
        if window is None:
            window = 30
        if window < ch:
            # 议程生成时窗口应 >= 本章；这里万一有历史议程窗口已过期，按到期处理
            status = "窗口过期"
        elif window == ch:
            # 到期章：必须处理
            mentioned = chapter_text and chapter_mentions(chapter_text, content)
            recovered = ledger_text and ledger_recovered(ledger_text, hid, ch)
            if recovered:
                status = "已回收 ✅"
            elif mentioned:
                status = "已推进/提及 ✅"
            else:
                status = "到期未处理 ⚠"
                due_unhandled.append(hid)
        else:
            # 窗口在未来章：计划项
            status = f"计划(窗口 ch{window})"
        print(f"  [{status}] {hid}  {content[:30]}")

    print("-" * 64)
    if due_unhandled:
        print(f"⚠ {len(due_unhandled)} 条钩子回收窗口到期（ch{ch}）但本章未推进/回收：")
        for h in due_unhandled:
            print(f"    {h}")
        if args.strict:
            print("❌ --strict：到期未处理即 FAIL。请在本章推进或回收这些钩子，或顺延窗口。")
            return 1
        print("（建议：写后补推进/回收，或顺延窗口；非 --strict 不阻断）")
    else:
        print("✅ 到期钩子均已处理（提及或回收）；未来章计划项正常排程。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
