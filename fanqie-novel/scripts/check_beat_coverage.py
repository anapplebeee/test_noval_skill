#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_beat_coverage.py — 章纲→正文保真度检测（P2-4 · beat 落点覆盖）

背景（skill-quality-audit B4）：章节卡/章纲行写完后，没有任何机制验证正文真的实现了
它们——novelist 可能写出一章"很精彩但不干纲里的事"，五链审计也查不出（链没断，
只是断在了纲上）。本脚本从 outline.md 分章概要表提取本章 beat 关键词
（章名/概要/核心冲突的内容词），统计其在正文中的覆盖率。

定位：**提示级告警，不判死**——关键词未命中 ≠ 剧情未实现（换措辞很正常）；
但覆盖率过低时应人工对照章纲读一遍正文。退出码恒 0（除参数错误=2）。

用法:
    python scripts/check_beat_coverage.py --chapter 3            # 自动探测 novel/
    python scripts/check_beat_coverage.py --chapter 3 --threshold 0.4

输出示例:
    beat 覆盖率 6/9 (67%) —— 达标
    未命中: 「举报信」「联名」
"""
import argparse
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

CJK_RUN = re.compile(r"[\u4e00-\u9fff]{2,6}")
# 边界剥离专用（极保守）：只剥真正的语法尾字，防止「还债刚需→债刚」这类内容损伤
EDGE_STRIP = set("的了着是呢吧吗啊嘛哦呀们这那个")
# 二元组过滤用（较宽）
FUNCTION_CHARS = set(
    "的了着是在有不没他她我你您们这那个也很就都还又被把和跟对从向到于上下里外中来说吧吗呢啊嘛哦呀"
    "一二两三四五六七八九十百千万零亿几每第人来去说出过起看说想走叫让给便才只再又先次"
    "如何什么已经因为所以但是然后可以可能应该需要开始进行表示"
)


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


def _summary_table_section(outline_text: str):
    """定位「分章概要表」小节；找不到返回全文。"""
    lines = outline_text.splitlines()
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^#{2,4}.*分章概要表", ln.strip()):
            start = i + 1
            break
    if start is None:
        return outline_text
    end = len(lines)
    for j in range(start, len(lines)):
        if re.match(r"^#{2,4}\s", lines[j]):
            end = j
            break
    return "\n".join(lines[start:end])


def outline_row(outline_text: str, ch: int):
    section = _summary_table_section(outline_text)
    for ln in section.splitlines():
        s = ln.strip()
        m = re.match(rf"^\|\s*{ch}\s*\|(.+)$", s)
        if m:
            cols = [c.strip() for c in ("|" + m.group(1)).strip("|").split("|")]
            if len(cols) >= 6:
                return cols
    return None


def _clean_segments(cell: str):
    """按标点切分 → 去两端虚字 → 返回干净词段列表。"""
    segs = []
    for seg in re.split(r"[^\u4e00-\u9fff]+", cell):
        seg = seg.strip()
        while seg and seg[0] in EDGE_STRIP:
            seg = seg[1:]
        while seg and seg[-1] in EDGE_STRIP:
            seg = seg[:-1]
        if len(seg) >= 2:
            segs.append(seg)
    return segs


def extract_beats(cols):
    """章名+概要+核心冲突 → [(来源字段, 干净词段)]；段级判定：任一二元组命中正文即算落点。"""
    beats = []
    seen = set()
    for field, cell in zip(("章名", "概要", "核心冲突"), cols[:4]):
        if not cell or len(cell) < 2:
            continue
        for seg in _clean_segments(cell):
            if len(seg) < 2 or seg in seen:
                continue
            seen.add(seg)
            grams = {seg} if len(seg) == 2 else {seg[i:i + 2] for i in range(len(seg) - 1)}
            grams = {g for g in grams
                     if sum(1 for c in g if c not in FUNCTION_CHARS) >= 1}
            if grams:
                beats.append((field, seg, grams))
    return beats


def main() -> int:
    ap = argparse.ArgumentParser(description="章纲→正文 beat 落点覆盖检测（提示级）")
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--book-dir", default=None)
    ap.add_argument("--threshold", type=float, default=0.4)
    args = ap.parse_args()
    ch = args.chapter
    book = resolve_book(args.book_dir)

    outline_path = book / "outline.md"
    if not outline_path.exists():
        print(f"错误: 找不到 {outline_path}")
        return 2
    row = outline_row(outline_path.read_text(encoding="utf-8", errors="replace"), ch)
    if not row:
        print(f"错误: 分章概要表无第 {ch} 竧行（先补章纲；可跑 check_outline_vs_ledger 确认）")
        return 2

    ch_dir = book / "chapters"
    hits_files = sorted(ch_dir.glob(f"*{ch:03d}*.md")) if ch_dir.exists() else []
    if not hits_files:
        hits_files = sorted(ch_dir.glob(f"*{ch}*.md")) if ch_dir.exists() else []
    if not hits_files:
        print(f"错误: 找不到第 {ch} 章正文文件")
        return 2
    body = hits_files[0].read_text(encoding="utf-8", errors="replace")

    beats = extract_beats(row)
    if not beats:
        print("beat 关键词提取为空（章纲行过短？），跳过检测")
        return 0
    covered, missing = [], []
    for field, seg, grams in beats:
        if any(g in body for g in grams):
            covered.append((field, seg))
        else:
            missing.append((field, seg))
    ratio = len(covered) / len(beats)

    print("=" * 60)
    print(f"check_beat_coverage · 第 {ch} 章 · {hits_files[0].name}")
    print("=" * 60)
    print(f"beat 段数: {len(beats)}（章名/概要/核心冲突按标点切分的语义段）")
    print(f"覆盖率: {len(covered)}/{len(beats)} ({ratio:.0%}) —— 段内任一二元组在正文命中即算落点")
    if missing:
        print("未落点段落:")
        for field, seg in missing:
            print(f"  - [{field}] {seg}")
    if ratio >= args.threshold:
        print(f"结果: 达标（≥{args.threshold:.0%}）—— 章纲要素在正文有落点")
    else:
        print(f"⚠ 结果: 低于阈值 {args.threshold:.0%} —— 正文可能偏纲，"
              f"请人工对照分章概要表复核（提示级告警，不拦截）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
