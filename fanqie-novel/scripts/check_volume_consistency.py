#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_volume_consistency.py — 卷边界 checkpoint（卷间漂移审计）

长篇小说跨卷处最易无声漂移（人物性格/世界规则/金手指边界"突然不像了"）。
本脚本在每个卷边界做重基线审计，输出卷间漂移清单，供 Phase 3 分段审查
（10/50/100 章）与编辑门人工核对：

  A. 状态机基线：state/characters.json 的 updated_chapter 是否覆盖到上卷末
     （未覆盖 = 角色状态机没在卷边界重基线）
  B. 摘要覆盖：chapter-summaries.md 是否有卷边界相邻两章（卷末/卷首）摘要
  C. 上卷伏笔收束：回收窗口 = 上一卷（卷号 == N-1）的开放钩子，到本卷初仍未回收 → 漂移
  D. 卷纲审计单（人工核对项）：输出本卷卷纲原文 + 上卷末未回收伏笔清单，
     编辑门"卷首重读卷纲"并自查上卷目标兑现情况

用法：
  python scripts/check_volume_consistency.py --book-dir X:/doc/novel/我的钱会说话
  python scripts/check_volume_consistency.py --book-dir <书> --latest 65   # 模拟指定当前章
  python scripts/check_volume_consistency.py --json

退出码：发现漂移（A-C 任一项）→ 1；无 → 0。
"""
import argparse
import io
import json
import os
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOOK = ROOT / "novel"
CH_RE = re.compile(r"(\d{3,4})")
SUM_RE = re.compile(r"ch\s*(\d{1,4})", re.I)


def read_or_empty(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def latest_chapter(book: Path) -> int:
    d = book / "chapters"
    if not d.exists():
        return 0
    nums = []
    for f in d.glob("*.md"):
        m = CH_RE.search(f.stem)
        if m:
            nums.append(int(m.group(1)))
    return max(nums) if nums else 0


def current_volume(anchors: dict, ch: int):
    """返回 ch 所在卷号；越过最后一卷则返回最后一卷。"""
    for vol, (s, e) in sorted(anchors.items()):
        if s <= ch <= e:
            return vol
    if anchors:
        last = max(anchors)
        if ch > anchors[last][1]:
            return last + 1  # 越界：视为下一卷（边界未定义）
    return None


def boundary_audit(book: Path, vol: int, start: int, anchors: dict, latest: int,
                   state_updated: int, sum_text: str, frows: list) -> list:
    """对「进入第 vol 卷」的边界做审计，返回漂移清单（每条 dict）。"""
    drift = []
    prev_vol = vol - 1

    # A. 状态机基线
    if state_updated and state_updated < start - 1:
        drift.append({
            "type": "状态机未重基线",
            "severity": "P1",
            "detail": f"进入卷{vol}（ch{start} 起）时角色状态机 updated_chapter=ch{state_updated}，"
                      f"未覆盖到上卷末 ch{start - 1}——过卷前请重跑状态机 diff 重基线",
        })

    # B. 摘要覆盖
    covered = {int(m) for m in SUM_RE.findall(sum_text)}
    for need in (start - 1, start):
        if need not in covered:
            drift.append({
                "type": "卷边界摘要缺失",
                "severity": "P2",
                "detail": f"卷{vol} 边界缺 ch{need} 的 chapter-summaries 条目（卷末/卷首摘要，防跨卷断链）",
            })

    # C. 上卷伏笔收束：卷号 == 上一卷 的开放钩子
    for r in frows:
        if r["状态"] == "开放" and r.get("卷窗口") and r.get("卷号") == prev_vol:
            drift.append({
                "type": "上卷伏笔未收束",
                "severity": "P1",
                "detail": f"[{r['id']}]「{r['内容'][:30]}」回收窗口=卷{prev_vol}（止于 ch{anchors.get(prev_vol, (0, 0))[1]}），"
                          f"已进入卷{vol}仍未回收——过卷漂移，需在卷首补收束或明确改期",
            })

    return drift


def volume_audit_sheet(book: Path, vol: int, anchors: dict, frows: list) -> list:
    """卷纲审计单（D，人工核对项）：本卷卷纲原文 + 本卷应收钩子 + 上卷末未回收。"""
    outline = read_or_empty(book / "outline.md")
    lines = []
    # 本卷卷纲段落
    m = re.search(rf"#{{3,4}}\s*【第\s*{vol}\s*卷.*?(?=\n#{{3,4}}\s*【第|\Z)", outline, re.S)
    if m:
        lines.append("### 本卷卷纲（卷首重读）")
        lines.append(m.group(0).strip()[:800])
        lines.append("")
    # 本卷应收钩子（卷号 == 本卷）
    due = [r for r in frows if r.get("卷窗口") and r.get("卷号") == vol and r["状态"] == "开放"]
    if due:
        lines.append(f"### 本卷（卷{vol}）应收钩子 {len(due)} 条（卷末前必须推进/回收）")
        for r in due:
            lines.append(f"- [{r['id']}] {r['内容'][:50]}")
        lines.append("")
    # 上卷末未回收（编辑自查上卷目标兑现）
    prev = vol - 1
    leftover = [r for r in frows if r.get("卷窗口") and r.get("卷号") == prev and r["状态"] == "开放"]
    if leftover:
        lines.append(f"### 上卷（卷{prev}）遗留未回收 {len(leftover)} 条（编辑自查：是故意延展还是漂移？）")
        for r in leftover:
            lines.append(f"- [{r['id']}] {r['内容'][:50]}")
        lines.append("")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default=str(DEFAULT_BOOK))
    ap.add_argument("--latest", type=int, default=0, help="指定当前章（默认取 chapters/ 最大章号）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    book = Path(args.book_dir)
    if not book.exists():
        print(f"错误: 书目录不存在 - {book}")
        return 2

    sys.path.insert(0, str(ROOT / "scripts"))
    import check_foreshadow_ledger as cfl

    anchors = cfl.parse_volume_anchors(book)
    latest = args.latest or latest_chapter(book)
    if not anchors:
        print("未找到卷锚点：outline.md 需含「【第 N 卷 卷纲】「…」（X-Y 章）」格式，跳过审计。")
        return 0

    # 伏笔行
    ledger = book / "foreshadowing.md"
    frows = []
    if ledger.exists():
        text = read_or_empty(ledger)
        frows = cfl.parse_table(ledger) if cfl.HEADER_RE.search(text) else cfl.parse_list(ledger)

    # 状态机与摘要
    state_updated = 0
    st = book / "state" / "characters.json"
    if st.exists():
        try:
            state_updated = int(json.loads(read_or_empty(st)).get("updated_chapter", 0) or 0)
        except Exception:
            pass
    sum_text = read_or_empty(book / "chapter-summaries.md")

    cur_vol = current_volume(anchors, latest)
    drift_all = []
    sheets = []
    # 已跨过的卷边界：进入卷 N（N<=cur_vol 且 N>1）时审计
    for vol in sorted(anchors):
        if vol <= 1:
            continue
        s, e = anchors[vol]
        if latest >= s:
            drift_all += boundary_audit(book, vol, s, anchors, latest, state_updated, sum_text, frows)
    # 审计单始终覆盖当前卷（卷首重读卷纲 + 本卷应收钩子 + 上卷遗留自查）
    if cur_vol and cur_vol in anchors:
        sheets += volume_audit_sheet(book, cur_vol, anchors, frows)

    if args.json:
        print(json.dumps({"latest": latest, "current_volume": cur_vol,
                          "volume_anchors": {str(k): v for k, v in anchors.items()},
                          "drift": drift_all}, ensure_ascii=False, indent=2))
        return 1 if drift_all else 0

    print("=" * 64)
    print(f"卷边界一致性审计（check_volume_consistency）· 当前章 ch{latest} · 当前卷 卷{cur_vol}")
    print("=" * 64)
    print("卷锚点: " + "、".join(f"卷{k}=ch{v[0]}-{v[1]}" for k, v in sorted(anchors.items())))
    if not drift_all and not sheets:
        print("\n✅ 尚未跨过卷边界（或边界检查全部通过），无卷间漂移。")
    if drift_all:
        print(f"\n⚠️ 发现 {len(drift_all)} 处卷间漂移：")
        for d in drift_all:
            print(f"  [{d['severity']}] {d['type']} · {d['detail']}")
    if sheets:
        out = book / "volume-checkpoint.md"
        body = ["# 卷边界审计单（volume-checkpoint.md，check_volume_consistency.py 生成）", "",
                f"> 当前 ch{latest} · 卷{cur_vol} · 生成时间见台账。编辑门卷首重读以下卷纲并自查。", ""]
        body += sheets
        out.write_text("\n".join(body), encoding="utf-8")
        print(f"\n📋 卷纲审计单 -> {out}（{len(sheets)} 节，人工核对项）")
    return 1 if drift_all else 0


if __name__ == "__main__":
    sys.exit(main())
