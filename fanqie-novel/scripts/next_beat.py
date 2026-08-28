#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""next_beat.py — next-beat 推演函数化（v4 问题#2：静态卷纲撑不起动态连载）

输入（全部自动探测自书目录）：
  状态机快照（goals/关系）+ 开放伏笔紧迫度 + 卷锚点倒计时 + 近 N 章兑现点类型分布

输出：
  3 个候选节拍卡（冲突方/赌注/兑现点/钩子类型/依据），按规则引擎排序：
    ① 临期伏笔优先（剩余窗口最小者优先安排推进/回收）
    ② 爽点类型去重（近 3 章已用兑现点降权，防重复感）
    ③ 节拍类型轮换（危机升级/信息揭示/关系转折/资源获取/倒计时压迫 五型轮换）
  低置信度（数据不足）时明确标注「建议人工复核」。

用法:
    python scripts/next_beat.py --chapter 12 --book-dir novel-bz

退出码：0 正常 / 2 参数错误。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

BEAT_TYPES = [
    ("危机升级", "外部压力加码，主角现有手段失效，被迫出新招"),
    ("信息揭示", "一条关键线索到位，旧认知被修正"),
    ("关系转折", "一段关系因事件发生级别变化（敌转盟/盟生隙）"),
    ("资源获取", "拿到推进主线的新工具/人手/情报渠道"),
    ("倒计时压迫", "期限可见地缩短，行动被迫提前"),
]

HOOK_TYPES = ["双悬念", "行动预告", "疑点", "威胁", "危机逆转"]


def resolve_book(v):
    if v:
        return Path(v)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand
    return ROOT / "novel"


def foreshadow_urgency(book: Path, ch: int):
    text = (book / "foreshadowing.md").read_text(encoding="utf-8", errors="replace") \
        if (book / "foreshadowing.md").exists() else ""
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if not re.match(r"^\|\s*F-\d+", s):
            continue
        cols = [c.strip() for c in s.strip("|").split("|")]
        if len(cols) < 5 or "回收" in cols[4] or "已收" in cols[4]:
            continue
        fid, content, embed_s, win_s = cols[0], cols[1], cols[2], cols[3]
        try:
            embed = int(re.search(r"\d+", embed_s).group())
        except AttributeError:
            continue
        mw = re.match(r"(?:Ch|ch)?0*(\d+)\s*[-—~]\s*(?:Ch|ch)?0*(\d+)", win_s)
        if mw:
            remain = int(mw.group(2)) - ch
        else:
            mn = re.search(r"(\d+)", win_s)
            if not mn:
                continue
            remain = embed + int(mn.group(1)) - ch
        out.append({"id": fid, "content": content[:40], "remain": max(remain, -99)})
    return sorted(out, key=lambda x: x["remain"])


def recent_payoffs(book: Path, ch: int, window=3):
    """近 window 章的兑现点类型（分章概要表第 5 列）。"""
    text = (book / "outline.md").read_text(encoding="utf-8", errors="replace") \
        if (book / "outline.md").exists() else ""
    types = []
    for ln in text.splitlines():
        s = ln.strip()
        m = re.match(r"^\|\s*(?:ch)?0*(\d+)\s*\|(.+)$", s)
        if m and int(m.group(1)) < ch:
            cols = [c.strip() for c in ("|" + m.group(2)).strip("|").split("|")]
            if len(cols) >= 4:
                types.append((int(m.group(1)), cols[3]))  # 第4列=兑现点
    return sorted(types)[-window:]


def volume_deadline(book: Path, ch: int):
    m = re.search(r"1[-—~](\d+)\s*章", (book / "outline.md").read_text(encoding="utf-8", errors="replace")) \
        if (book / "outline.md").exists() else None
    return int(m.group(1)) - ch if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description="next-beat 候选节拍推演")
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()
    ch = args.chapter
    book = resolve_book(args.book_dir)

    urgent = foreshadow_urgency(book, ch)
    payoffs = recent_payoffs(book, ch)
    deadline = volume_deadline(book, ch)

    print("=" * 64)
    print(f"next-beat 推演 · 第 {ch} 章 · {book.name}")
    print("=" * 64)
    ctx = [f"开放伏笔 {len(urgent)} 条"]
    if urgent:
        ctx.append(f"最临期 {urgent[0]['id']}(剩{urgent[0]['remain']}章)")
    if deadline is not None:
        ctx.append(f"卷末倒计时 {deadline} 章")
    print("输入:", "；".join(ctx), f"；近{len(payoffs)}章兑现点:",
          "、".join(t for _, t in payoffs) or "无")

    # 规则引擎排序
    used_types = {t for _, t in payoffs}
    candidates = []

    # 候选① 临期伏笔驱动（信息揭示）
    if urgent and urgent[0]["remain"] <= 6:
        f0 = urgent[0]
        candidates.append({
            "type": "信息揭示",
            "conflict": f"{f0['id']} 推进或部分回收：{f0['content']}",
            "payoff": "伏笔兑现(部分)" if f0["remain"] > 1 else "伏笔兑现",
            "hook": HOOK_TYPES[ch % len(HOOK_TYPES)],
            "why": f"临期优先：{f0['id']} 仅剩 {f0['remain']} 章",
            "score": 100,
        })
    # 候选② 卷末倒计时压迫
    if deadline is not None and deadline <= 10:
        candidates.append({
            "type": "倒计时压迫",
            "conflict": f"卷目标期限仅剩 {deadline} 章，原计划被迫压缩",
            "payoff": "危机逆转" if deadline <= 3 else "任务进度",
            "hook": "威胁",
            "why": f"卷锚点倒计时 {deadline} 章 ≤10",
            "score": 80,
        })
    # 候选③⑤ 类型轮换补位（去重近 3 章兑现点）
    rotated = [bt for bt in BEAT_TYPES
               if not any(bt[0] in t or t in bt[0] for t in used_types)]
    pool = rotated or BEAT_TYPES
    pick = pool[(ch - 1) % len(pool)]
    candidates.append({
        "type": pick[0],
        "conflict": f"按五型轮换进入「{pick[0]}」位：{pick[1]}",
        "payoff": pick[0],
        "hook": HOOK_TYPES[(ch + 1) % len(HOOK_TYPES)],
        "why": f"近3章兑现点去重后轮换至 {pick[0]}",
        "score": 60,
    })
    # 候选④ 危机升级保底（每 5 章节奏位）
    if ch % 5 == 0:
        candidates.append({
            "type": "危机升级",
            "conflict": "5 章节奏位：反派报复/环境反制落地，主角既有优势清零一次",
            "payoff": "危机逆转铺垫",
            "hook": "危机逆转",
            "why": "ch%5==0 大高潮/中低谷节奏位（张弛序列）",
            "score": 70,
        })

    candidates.sort(key=lambda c: -c["score"])
    low_confidence = not urgent and not payoffs
    for i, c in enumerate(candidates[:3], 1):
        print(f"\n候选{i} [{c['type']}] (匹配分 {c['score']})")
        print(f"  冲突方: {c['conflict']}")
        print(f"  兑现点: {c['payoff']}   钩型: {c['hook']}")
        print(f"  依据: {c['why']}")
    if low_confidence:
        print("\n⚠ 低置信度：伏笔/兑现历史不足——建议 architect 人工复核后再定纲")
    else:
        print("\n✅ 以上为规则引擎候选；定纲前由 architect 结合卷纲取舍（本工具不替代人裁决）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
