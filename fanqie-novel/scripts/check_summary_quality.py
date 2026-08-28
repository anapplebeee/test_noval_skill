#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_summary_quality.py — 章节摘要台账质检门禁 · 第 13 项

背景（skill-quality-audit-v2 C5）：chapter-summaries.md 是状态机、叙事记忆、
context-pack、五链审计的共同数据源——单点故障却零质检。novelist 偷懒写成一行
废话或列错位，整条一致性链路跟着烂，直到几十章后以剧情漂移显形。

检查项：
  A. 台账存在性      —— 有已发布章节但台账缺失/无表格 → FAIL。
  B. 表头契约        —— 必须 6 列：章｜出场人物｜关键事件｜兑现点｜新钩子｜登记日期。
  C. 列数一致        —— 数据行列数 ≠ 6 → FAIL（防摘要内含「|」撑破列结构）。
  D. 必填字段非空    —— 出场人物/关键事件/兑现点/新钩子 任一为空 → FAIL。
  E. 字段最低信息量  —— 关键事件 <15 字 或 新钩子 <6 字 → WARN（敷衍式摘要）。
  F. 章号连续        —— 章号须从 1 连续递增（跳章=漏登记）。
  G. 章节对齐        —— chapters/ 已发布章节文件必须有对应摘要行（按 chNNN/N 提取）。

用法:
    python scripts/check_summary_quality.py                  # 自动探测 novel/
    python scripts/check_summary_quality.py --book-dir novel

退出码：0 全过 / 1 存在 FAIL / 2 参数或路径错误。
"""
import argparse
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

REQUIRED_COLS = ["章", "出场人物", "关键事件", "兑现点", "新钩子", "登记日期"]
ROW_RE = re.compile(r"^\|\s*(?:ch)?(\d+)\s*\|")
SEP_RE = re.compile(r"^\|[\s:\-|]+\|\s*$")
CH_FILE_RE = re.compile(r"(?:ch)?0*(\d+)")

fails = []
warns = []


def fail(msg):
    fails.append(msg)
    print(f"❌ {msg}")


def warn(msg):
    warns.append(msg)
    print(f"⚠ {msg}")


def ok(msg):
    print(f"✅ {msg}")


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


def split_row(line: str):
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [c.strip() for c in body.split("|")]


def published_chapters(book: Path):
    """从 novel/chapters/ 提取已发布章节号集合。"""
    ch_dir = book / "chapters"
    if not ch_dir.exists():
        return set(), ch_dir
    nums = set()
    for f in sorted(ch_dir.glob("*.md")):
        m = CH_FILE_RE.search(f.stem)
        if m:
            nums.add(int(m.group(1)))
    return nums, ch_dir


def main() -> int:
    ap = argparse.ArgumentParser(description="章节摘要台账质检门禁")
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()

    book = resolve_book(args.book_dir)
    ledger = book / "chapter-summaries.md"
    ch_nums, ch_dir = published_chapters(book)

    print("=" * 60)
    print(f"check_summary_quality · 台账: {ledger}")
    print("=" * 60)

    if not ledger.exists():
        if ch_nums:
            fail(f"已有 {len(ch_nums)} 个已发布章节，但摘要台账不存在（一致性链路断供）")
        else:
            ok("新书未开更，台账尚未建立（放行）")
        return _exit()

    text = ledger.read_text(encoding="utf-8", errors="replace")

    # B. 表头契约
    header_idx, header_cols = None, None
    data_rows = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.strip().startswith("|"):
            cols = split_row(ln)
            if SEP_RE.match(ln):
                continue
            if header_idx is None:
                header_idx, header_cols = i, cols
                continue
            m = ROW_RE.match(ln.strip())
            if m:
                data_rows.append((int(m.group(1)), cols))
            elif cols and any(c for c in cols):
                fail(f"第 {i + 1} 行疑似数据行但无法解析章号（格式契约破坏）: {ln[:50]}")

    if header_idx is None:
        if ch_nums:
            fail("台账文件存在但没有任何表格行（一致性链路断供）")
        else:
            ok("台账为空且尚无已发布章节（放行）")
        return _exit()

    if header_cols != REQUIRED_COLS:
        fail(f"表头列不符契约：期望 {REQUIRED_COLS}，实际 {header_cols}")

    if not data_rows:
        if ch_nums:
            if ch_nums == {max(ch_nums)}:
                warn(f"第 {max(ch_nums)} 章正文在途、摘要未登记（流水线 machine_gates 先于 ledger 台账步；ledger 后复检）")
            else:
                fail("台账有表头但 0 条摘要记录，而已有已发布章节")
        else:
            ok("台账仅初始化、尚无章节（放行）")
        return _exit()

    # F. 章号连续
    nums = [n for n, _ in data_rows]
    expected = list(range(1, max(nums) + 1))
    if sorted(nums) != sorted(set(nums)):
        dup = sorted({n for n in nums if nums.count(n) > 1})
        fail(f"章号重复登记: {dup}")
    missing_in_ledger = sorted(set(expected) - set(nums))
    if missing_in_ledger:
        fail(f"章号断档（缺摘要）: {missing_in_ledger}")

    # C/D/E. 行级检查
    field_idx = {name: REQUIRED_COLS.index(name) for name in REQUIRED_COLS}
    for n, cols in data_rows:
        label = f"ch{n}"
        if len(cols) != len(REQUIRED_COLS):
            fail(f"{label} 列数为 {len(cols)}（期望 {len(REQUIRED_COLS)}）——摘要内含未转义「|」会撑破列结构并污染下游解析")
            continue
        for name in ("出场人物", "关键事件", "兑现点", "新钩子"):
            val = cols[field_idx[name]]
            if not val or val in {"—", "-", "待补", "TODO"}:
                fail(f"{label} 必填字段「{name}」为空/占位")
        if len(cols[field_idx["关键事件"]]) < 15:
            warn(f"{label} 「关键事件」不足 15 字（敷衍式摘要会让叙事记忆/context-pack 断供细节）")
        if len(cols[field_idx["新钩子"]]) < 6:
            warn(f"{label} 「新钩子」不足 6 字（钩子链审计将无从接应）")
        if not re.match(r"\d{4}-\d{2}-\d{2}", cols[field_idx["登记日期"]] or ""):
            warn(f"{label} 「登记日期」非 YYYY-MM-DD 格式: {cols[field_idx['登记日期']]!r}")

    # G. 章节对齐（chapters/ 文件 vs 台账）
    if ch_nums and ch_dir.exists():
        unsummarized = sorted(ch_nums - set(nums))
        if unsummarized:
            # 最新章可能处于「已落盘、未过台账步」的在途状态（流水线 machine_gates 先于 ledger）
            if unsummarized == [max(ch_nums)]:
                warn(f"第 {max(ch_nums)} 章正文已存在但摘要未登记（在途章；ledger 台账步后复检）")
            else:
                fail(f"已发布但无摘要的章节: {unsummarized}")
        ghost = sorted(set(nums) - ch_nums)
        if ghost:
            warn(f"台账有摘要但 chapters/ 找不到正文文件的章节（确认是否归档移位）: {ghost}")

    if not fails:
        ok(f"{len(data_rows)} 条摘要全部通过结构与完整性检查")
    return _exit()


def _exit() -> int:
    print("-" * 60)
    if fails:
        print(f"结果: FAIL —— {len(fails)} 项失败, {len(warns)} 项告警")
        return 1
    if warns:
        print(f"结果: PASS（带告警）—— {len(warns)} 项告警须人工确认")
        return 0
    print("结果: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
