#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_timeline_math.py — 结构化时间线复算门禁 · 第 14 项

背景（skill-quality-audit B1 / v2 D-O1）：bible §九 时间线总表判据一流，但推演
全靠 editor 人肉心算——本书记载过真实事故（ch1 下周三/ch2 周四/ch3 周三晚）。
本脚本把「纪律」变成「门禁」：数据在 novel/settings/timeline.json，每章台账步追加。

检查项：
  A. 台账可解析      —— timeline.json 缺失/损坏/无 events → FAIL。
  B. 日期算术闭合    —— date 必须 == anchor_date + day_offset（逐条复算）→ FAIL。
  C. 时序单调        —— events 按章号严格递增且 day_offset 非递减 → FAIL。
                        （章号倒退/同日倒流 = 规划矛盾）
  D. 覆盖完整性      —— chapters/ 已发布章节必须有对应事件行 → FAIL。
  E. bible 交叉对账  —— bible.md §九 中 ≥ anchor_date 的日期必须已登记进
                        timeline.json；两本台账漂移 → FAIL。
  F. 周几标注校验    —— 「YYYY-MM-DD（周X）」标注与真实日历不符 → FAIL
                        （正是本书曾发生的事故类型）。

用法:
    python scripts/check_timeline_math.py                    # 自动探测 novel/
    python scripts/check_timeline_math.py --book-dir novel

退出码：0 全过 / 1 存在 FAIL / 2 参数或路径错误。
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

WEEK_CN = {"一": 0, "二": 1, "三": 2, "四": 3, "五": 4, "六": 5, "日": 6, "天": 6}
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
WEEK_ANNO_RE = re.compile(r"(\d{4}-\d{2}-\d{2})[（(]?(周[一二三四五六日天])")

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


def published_chapters(book: Path):
    ch_dir = book / "chapters"
    nums = set()
    if ch_dir.exists():
        for f in sorted(ch_dir.glob("*.md")):
            m = re.search(r"(?:ch)?0*(\d+)", f.stem)
            if m:
                nums.add(int(m.group(1)))
    return nums


def main() -> int:
    ap = argparse.ArgumentParser(description="结构化时间线复算门禁")
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()

    book = resolve_book(args.book_dir)
    tl_path = book / "settings" / "timeline.json"

    print("=" * 60)
    print(f"check_timeline_math · 台账: {tl_path}")
    print("=" * 60)

    # A. 可解析性
    if not tl_path.exists():
        print("⏭ timeline.json 不存在——时间线复算未执行（本项记为未检查，不计通过；"
              "schema 见脚本头注释）")
        return 3
    try:
        data = json.loads(tl_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        fail(f"timeline.json 解析失败: {e}")
        return _exit()

    anchor_raw = data.get("anchor_date")
    events = data.get("events") or []
    try:
        anchor = dt.date.fromisoformat(anchor_raw)
    except (TypeError, ValueError):
        fail(f"anchor_date 非法: {anchor_raw!r}（须 YYYY-MM-DD）")
        return _exit()

    if not events:
        pub = published_chapters(book)
        if pub and len(pub) == 1:
            warn(f"第 {max(pub)} 章正文在途、时间线未登记（流水线 machine_gates 先于 ledger；ledger 后复检）")
        elif pub:
            fail("events 为空但已有已发布章节——时间线台账未登记任何事件")
        else:
            ok("新书未开更，events 为空（放行）")
        return _exit()

    # B. 日期算术闭合 + C. 时序单调
    prev_ch, prev_off = None, -1
    registered_dates = set()
    for ev in events:
        ch = ev.get("chapter")
        off = ev.get("day_offset")
        date_raw = ev.get("date")
        label = f"ch{ch}" if ch is not None else "planned"
        try:
            d = dt.date.fromisoformat(date_raw)
        except (TypeError, ValueError):
            fail(f"{label} date 非法: {date_raw!r}")
            continue
        if not isinstance(off, int):
            fail(f"{label} day_offset 必须为整数天，实际: {off!r}")
            continue
        expect = anchor + dt.timedelta(days=off)
        if d != expect:
            fail(f"{label} 算术断裂：date={d} ≠ anchor({anchor}) + offset({off}) = {expect}")
        registered_dates.add(d.isoformat())
        if ch is not None:
            if prev_ch is not None and ch <= prev_ch:
                fail(f"章节号非严格递增: …ch{prev_ch} → ch{ch}")
            if off < prev_off:
                fail(f"ch{ch} 的 day_offset({off}) 早于前一章({prev_off})——时间倒流")
            prev_ch, prev_off = ch, off

    ok_count = len(events)
    if not [f for f in fails]:
        ok(f"{ok_count} 条事件全部通过日期算术与时序复算（锚点 {anchor}）")

    # D. 覆盖完整性
    pub = published_chapters(book)
    covered = {ev.get("chapter") for ev in events if isinstance(ev.get("chapter"), int)}
    missing = sorted(pub - covered)
    if pub and missing:
        if missing == [max(pub)]:
            warn(f"第 {max(pub)} 章正文已存在但时间线未登记（在途章；ledger 台账步后复检）")
        else:
            fail(f"已发布但时间线未登记的章节: {missing}"
                 f"（阶段 7 台账步须同步追加 events 行）")

    # E. bible §九 交叉对账 + F. 周几标注校验
    bible = book / "settings" / "bible.md"
    if bible.exists():
        btext = bible.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"##\s*九、时间线总表(.*?)(?=\n##\s|\Z)", btext, re.S)
        section = m.group(1) if m else btext
        if m is None:
            warn("bible.md 未找到「九、时间线总表」节——交叉对账降级为全文扫描")
        for ds in DATE_RE.findall(section):
            try:
                bd = dt.date.fromisoformat(ds)
            except ValueError:
                continue
            if bd >= anchor and ds not in registered_dates:
                fail(f"bible §九 日期 {ds} 未登记进 timeline.json（两本台账漂移）")
        for ds, wk in WEEK_ANNO_RE.findall(section):
            wd = WEEK_CN.get(wk[1])
            try:
                real = dt.date.fromisoformat(ds).weekday()
            except ValueError:
                continue
            if wd is not None and wd != real:
                fail(f"周几标注错误: {ds} 标注为 {wk}，实际是"
                     f"{'周' + '一二三四五六日'[dt.date.fromisoformat(ds).weekday()]}")
        if not any(isinstance(f, str) and "周几标注错误" in f for f in fails) and section.strip():
            ok("bible §九 交叉对账与周几校验完成")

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
