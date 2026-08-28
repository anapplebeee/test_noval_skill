#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_context_pack.py — 上下文包（context-pack）完整性门禁 · 管线自检第 12 项

背景：此前 11 项机器门禁全部盯着章节正文，管线自身产出物（context-pack）没有
任何质检——摘要断裂、人物卡零内容截断、伏笔垃圾行曾同时静默存在，而
check_all 依然 11/11 全绿。本脚本补上这块 meta 盲区（2026-08-24）。

检查项（对目标上下文包，默认=最新一个 context-pack-chNNN.md）：
  A. 摘要节完整性    —— 台账有数据但包内「> 无摘要」→ FAIL；
                        台账格式契约破坏（有疑似数据行却解析不出）→ FAIL。
  B. 伏笔表噪音行    —— ID 为「章/—/占位」或内容为「涉及伏笔」的解析噪音 → FAIL。
  C. 孤儿表格块      —— 无表头分隔行的孤立表格碎片 → FAIL。
  D. 零内容截断小节  —— 人物卡等标题行后紧跟省略注记（整节内容为零）→ FAIL。
  E. 顶层节号重复    —— 如两个「## 3.」→ WARN（不判死，提示人工确认）。

用法:
    python scripts/check_context_pack.py                    # 校验最新上下文包
    python scripts/check_context_pack.py --chapter 3        # 校验指定章
    python scripts/check_context_pack.py --all-packs        # 校验全部历史包
    python scripts/check_context_pack.py --book-dir novel

退出码：0 全过 / 1 存在 FAIL / 2 参数或路径错误。
"""
import argparse
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import build_context_pack as bcp  # noqa: E402  复用 recent_summaries / summaries_format_broken

SEP_ROW_RE = re.compile(r"^\|[\s:\-|]+\|\s*$")
HEAD_RE = re.compile(r"^##\s+")


def resolve_book(args_book: str) -> Path:
    if args_book:
        return Path(args_book)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand
    return ROOT / "novel"


def pack_sections(pack_text: str):
    """按顶层「## N.」切节 → [(标题行, [正文行])]；前言忽略。"""
    secs, cur_title, cur_body = [], None, []
    for line in pack_text.splitlines():
        if HEAD_RE.match(line):
            if cur_title is not None:
                secs.append((cur_title, cur_body))
            cur_title, cur_body = line.strip(), []
        elif cur_title is not None:
            cur_body.append(line)
    if cur_title is not None:
        secs.append((cur_title, cur_body))
    return secs


def get_section(secs, prefix: str):
    for title, body in secs:
        if title.startswith(prefix):
            return title, body
    return None, []


def check_a_summaries(book: Path, secs):
    """A. 摘要节：台账有数据但包内无摘要 / 台账格式破坏。"""
    fails, notes = [], []
    _, body = get_section(secs, "## 3.")
    joined = "\n".join(body)
    ledger = (book / "chapter-summaries.md").read_text(encoding="utf-8") \
        if (book / "chapter-summaries.md").exists() else ""
    parsed = bcp.recent_summaries(ledger)
    if "> 无摘要" in joined:
        if parsed:
            fails.append("包内为「无摘要」，但台账可解析出 %d 行——上下文包生成早于台账更新"
                         "或使用了旧版构建脚本，请重跑 build_context_pack.py" % len(parsed))
        elif bcp.summaries_format_broken(ledger):
            fails.append("台账存在疑似数据行但无法解析（格式契约破坏）——build_context_pack "
                         "应已报错拦截；请检查台账表格格式（期望「| 1 | …」或「| ch1 | …」）")
        else:
            notes.append("台账暂无摘要（新书合法空态）")
    return fails, notes


def check_b_foreshadow_noise(secs):
    """B. 伏笔表噪音行（说明行/占位行被当成条目注入）。"""
    fails = []
    _, body = get_section(secs, "## 4.")
    bad_ids = {"章", "—", "-", ""}
    for ln in body:
        s = ln.strip()
        if not s.startswith("|") or SEP_ROW_RE.match(s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        rid, desc = cells[1], cells[2]
        if rid in bad_ids or ("待" in rid and "登记" in rid) or desc in {"涉及伏笔", "—", "-", ""}:
            fails.append(f"伏笔表噪音行: {s[:60]}")
    return fails


def check_c_orphan_tables(secs):
    """C. 孤儿表格块：连续 | 行组成的块缺少「表头+分隔行」。"""
    fails = []
    for title, body in secs:
        block = []

        def flush():
            if not block:
                return
            second = block[1].strip() if len(block) > 1 else ""
            if len(block) == 1 or not SEP_ROW_RE.match(second):
                fails.append(f"[{title[:20]}] 孤儿表格碎片: {block[0].strip()[:50]}")

        for ln in body:
            if ln.strip().startswith("|"):
                block.append(ln)
            else:
                flush()
                block.clear()
        flush()
    return fails


def check_d_zero_content_truncation(secs):
    """D. 标题后紧跟省略注记 = 整节内容为零（如人物卡某角色被完全截掉）。"""
    fails = []
    for title, body in secs:
        merged = [title] + body
        for i, ln in enumerate(merged):
            if re.match(r"^#{2,4}\s+", ln.strip()):
                nxt = next((x for x in merged[i + 1:] if x.strip()), "")
                if nxt.strip().startswith("> （本节余下省略"):
                    name = ln.strip().lstrip("#").strip()
                    fails.append(f"零内容截断: 「{name}」整节被截掉（仅剩标题）")
    return fails


def check_e_duplicate_section_numbers(secs):
    warns = []
    seen = {}
    for title, _ in secs:
        m = re.match(r"^##\s+(\d+[a-z]?)\.", title)
        if m:
            key = m.group(1)
            if key in seen:
                warns.append(f"节号 {key} 重复：「{title}」（与「{seen[key]}」撞号）")
            else:
                seen[key] = title
    return warns


def validate_pack(pack_path: Path, book: Path):
    text = pack_path.read_text(encoding="utf-8")
    secs = pack_sections(text)
    fails, notes = [], []

    f, n = check_a_summaries(book, secs)
    fails += f
    notes += n
    fails += check_b_foreshadow_noise(secs)
    fails += check_c_orphan_tables(secs)
    fails += check_d_zero_content_truncation(secs)
    warns = check_e_duplicate_section_numbers(secs)

    print(f"\n--- {pack_path.name} ---")
    for x in fails:
        print(f"❌ {x}")
    for w in warns:
        print(f"⚠️ {w}")
    for x in notes:
        print(f"ℹ️ {x}")
    if not fails and not warns:
        print("✅ 完整性五项检查通过（摘要注入/伏笔噪音/孤儿表格/零内容截断/节号唯一）")
    return fails, warns


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default="", help="书工作区目录（默认 FANQIE_BOOK_DIR 或 novel/）")
    ap.add_argument("--chapter", type=int, default=0, help="校验指定章的上下文包")
    ap.add_argument("--all-packs", action="store_true", help="校验全部历史包（默认只查最新）")
    args = ap.parse_args()

    book = resolve_book(args.book_dir)
    if not book.exists():
        print(f"错误: 书目录不存在 - {book}")
        return 2

    packs = sorted(book.glob("context-pack-ch*.md"),
                   key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    if not packs:
        print("ℹ️ 未找到 context-pack-ch*.md（新书未进入写作阶段，跳过本项检查）")
        return 0

    if args.chapter:
        targets = [p for p in packs if re.search(rf"ch{args.chapter:03d}$|ch{args.chapter}$", p.stem)]
        if not targets:
            print(f"错误: 未找到第 {args.chapter} 章的上下文包（先运行 build_context_pack.py）")
            return 2
    elif args.all_packs:
        targets = packs
    else:
        targets = packs[-1:]

    all_fails, all_warns = [], []
    for p in targets:
        fails, warns = validate_pack(p, book)
        all_fails += fails
        all_warns += warns

    print("\n" + "=" * 48)
    if all_fails:
        print(f"结果: ❌ 上下文包完整性 FAIL（{len(all_fails)} 处损坏，{len(all_warns)} 处告警）")
        print("修复方式：重跑 python scripts/build_context_pack.py --chapter N 后复查。")
        return 1
    print(f"结果: ✅ 上下文包完整性通过（告警 {len(all_warns)} 处，请人工确认）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
