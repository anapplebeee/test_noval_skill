#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_outline_vs_ledger.py — 章纲×台账写前矛盾预检（P1-1 · 事前约束）

背景（skill-fullauto-analysis P1-1 / v3 路线图）：写后打回是最大的成本黑洞，
写前对齐的成本只有它的十分之一。本脚本在调度 novelist 之前，用本章章纲行
对照三类台账做确定性矛盾检测——拦得住的都不该流到正文里。

检查项：
  A. 章纲存在性   —— outline.md 分章概要表必须有本章行 → 缺失 FAIL（章纲未登记不得动笔）。
  B. 人物在场性   —— 章纲点名的角色必须在状态机登记（否则写后 state diff 无法合入）→
                     未登记 WARN；status ≠ active 的角色出场 → FAIL。
  C. 临期伏笔安排 —— 开放伏笔剩余窗口 ≤5 章而章纲行未提及该 ID/关键词 → WARN
                     （本章不推进临期债务=违约风险）；已超窗由 check_foreshadow_ledger FAIL 兜底。
  D. 关系跳变预警 —— 章纲出现「结盟/联手/和解/破冰」且状态机关系为 antagonist → WARN
                     （跳变须有铺垫事件，防降智洗白）。
  E. 护栏泄露风险 —— 章纲出现「系统」+坦白/告诉/透露/公开组合 → WARN
                     （bible §四护栏第 1 条全书铁律，须作者裁决才能动）。
  F. 时间回归     —— 章纲行的日期早于 timeline.json 最后事件日期 → FAIL。

用法:
    python scripts/check_outline_vs_ledger.py --chapter 4        # 自动探测 novel/
    python scripts/check_outline_vs_ledger.py --chapter 4 --book-dir novel

退出码：0 通过（可含 WARN）/ 1 有 FAIL（拦截动笔）/ 2 参数或路径错误。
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


def _summary_table_section(outline_text: str):
    """定位「分章概要表」小节（#### 八、分章概要表 … 到下一个 ####/###）；找不到返回全文。"""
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
    """从分章概要表取本章行（≥6 列防误配其它表格）；返回 (整行文本, 各列 list) 或 None。"""
    section = _summary_table_section(outline_text)
    for ln in section.splitlines():
        s = ln.strip()
        m = re.match(rf"^\|\s*{ch}\s*\|(.+)$", s)
        if m:
            cols = [c.strip() for c in ("|" + m.group(1)).strip("|").split("|")]
            if len(cols) >= 6:   # 章|章名|概要|核心冲突|兑现点|钩型|语感
                return s, cols
    return None


def load_state(book: Path):
    p = book / "state" / "characters.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data.get("characters") or {}
    except (json.JSONDecodeError, OSError):
        return {}


def foreshadow_urgency(book: Path, ch: int):
    """解析伏笔台账 → [(ID, 内容, 剩余窗口章数)]。解析不出返回空。"""
    text = (book / "foreshadowing.md").read_text(encoding="utf-8", errors="replace") \
        if (book / "foreshadowing.md").exists() else ""
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if not re.match(r"^\|\s*F-\d+", s):
            continue
        cols = [c.strip() for c in s.strip("|").split("|")]
        if len(cols) < 5:
            continue
        fid, content, embed_s, win_s, status = cols[0], cols[1], cols[2], cols[3], cols[4]
        if "回收" in status or "已收" in status:
            continue
        try:
            embed = int(re.search(r"\d+", embed_s).group())
        except AttributeError:
            continue
        mw = re.match(r"(?:Ch|ch)?0*(\d+)\s*[-—~]\s*(?:Ch|ch)?0*(\d+)", win_s)
        if mw:                                   # 绝对窗口 Ch12-15
            remain = int(mw.group(2)) - ch
        else:
            mn = re.search(r"(\d+)", win_s)
            if not mn:
                continue
            remain = embed + int(mn.group(1)) - ch   # 相对窗口 N 章
        out.append((fid, content, remain))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="章纲×台账写前矛盾预检")
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()
    ch = args.chapter

    book = resolve_book(args.book_dir)
    print("=" * 64)
    print(f"check_outline_vs_ledger · 第 {ch} 章 · 书目录 {book}")
    print("=" * 64)

    # A. 章纲存在性
    outline_path = book / "outline.md"
    outline_text = outline_path.read_text(encoding="utf-8", errors="replace") if outline_path.exists() else ""
    row = outline_row(outline_text, ch)
    if not row:
        fail(f"分章概要表中无第 {ch} 竧行——章纲未登记，禁止动笔（先由 architect 补 §八 分章概要表）")
        return _exit()
    row_text, cols = row
    ok(f"章纲行命中：{cols[0] if cols else ''}（{len(row_text)} 字符）")

    # B. 人物在场性 vs 状态机
    state = load_state(book)
    known = set(state.keys())
    chars_md = book / "characters.md"
    if chars_md.exists():
        for ln in chars_md.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^#{2,3}\s+(.+?)（", ln.strip())
            if m:
                known.add(m.group(1).strip())
    mentioned = [n for n in sorted(known, key=len, reverse=True)
                 if len(n) >= 2 and n != "配角" and n in row_text]
    for name in mentioned:
        info = state.get(name)
        if info is None and any(name in k or k in name for k in state):
            continue  # 名称变体粗匹配放行
        if info is None:
            warn(f"角色「{name}」未入状态机——写后 state diff 无法合入（先在 characters.json 登记）")
        elif isinstance(info, dict) and info.get("status") not in (None, "active"):
            fail(f"角色「{name}」状态为 {info.get('status')!r}（非 active）却出现在第 {ch} 章章纲")
    if mentioned:
        ok(f"点名角色状态核对完成：{'、'.join(mentioned)}")

    # C. 临期伏笔兑现安排
    fss = foreshadow_urgency(book, ch)
    urgent = [(fid, content, r) for fid, content, r in fss if 0 <= r <= 5]
    for fid, content, remain in urgent:
        probe = fid
        keys = re.findall(r"[\u4e00-\u9fff]{2,6}", content)[:6]
        hit = probe in row_text or any(k in row_text for k in keys[:3])
        if hit:
            ok(f"{fid} 剩余 {remain} 章，本章有推进安排 ✓")
        else:
            warn(f"{fid} 剩余 {remain} 章临期，但章纲未见其 ID 或关键词——"
                 f"本章再不推进将逼近超窗（内容：{content[:36]}…）")
    overdue = [(fid, r) for fid, _, r in fss if r < 0]
    for fid, r in overdue:
        fail(f"{fid} 已超回收窗口 {-r} 章（check_foreshadow_ledger 应同时报红）")

    # D. 关系跳变预警
    if re.search(r"(结盟|联手|和解|破冰|化敌为友)", row_text):
        jump = [n for n, info in state.items()
                if isinstance(info, dict)
                and (info.get("relationships", {}) or {}).get(next((k for k in info.get("relationships", {}) if k in row_text), ""), {}).get("level") == "antagonist"
                and n in row_text]
        # 更直接的反向检查：主角视角对每个 antagonist
        protag = state.get(next((k for k, v in state.items() if isinstance(v, dict) and v.get("role") == "protagonist"), ""), {})
        for other, rel in (protag.get("relationships") or {}).items():
            if rel.get("level") == "antagonist" and other in row_text:
                warn(f"章纲含结好类词且「{other}」当前关系为 antagonist——关系跳变须有铺垫事件并随稿登记 relationship diff")
        _ = jump

    # E. 护栏泄露风险
    if "系统" in row_text and re.search(r"(坦白|告诉|透露|公开|说破)", row_text):
        warn("章纲疑似安排主角向他人透露「系统」——违反 bible §四护栏第 1 条全书铁律，须作者明示裁决后方可执行")

    #  F. 时间回归
    tl = book / "settings" / "timeline.json"
    if tl.exists():
        try:
            tld = json.loads(tl.read_text(encoding="utf-8"))
            events = tld.get("events") or []
            last_dates = [e.get("date") for e in events if e.get("date")]
            anchor = None
            try:
                anchor = dt.date.fromisoformat(tld.get("anchor_date"))
            except (TypeError, ValueError):
                pass
            # 锚点之前的日期=历史调查引用（如案发日），不参与时序比较
            row_dates = [d for d in re.findall(r"\d{4}-\d{2}-\d{2}", row_text)
                         if anchor is None or d >= anchor.isoformat()]
            if last_dates and row_dates:
                if min(row_dates) < max(last_dates):
                    fail(f"章纲日期 {min(row_dates)} 早于时间线最后事件 {max(last_dates)}——时间倒流")
                else:
                    ok(f"章纲日期 {row_dates[0]} 晚于最后事件，时序正常")
        except (json.JSONDecodeError, OSError):
            warn("timeline.json 解析失败，跳过时间回归检查")


def _exit() -> int:
    print("-" * 64)
    if fails:
        print(f"结果: 拦截 —— {len(fails)} 项失败, {len(warns)} 项告警（修复后再调度 novelist）")
        return 1
    if warns:
        print(f"结果: 放行（带告警）—— {len(warns)} 项告警交 novelist 写前知悉")
        return 0
    print("结果: 放行 —— 章纲与台账无矛盾")
    return 0


if __name__ == "__main__":
    sys.exit(main())
