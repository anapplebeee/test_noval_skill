#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_memory_tiers.py — 分层记忆合成（G2·解长篇中段崩坏）

Continuum Flow 的核心是把扁平摘要压缩成 L0→L3 递归主干。本脚本做 L2/L3 两层
（纯确定性规则，不依赖 LLM）：

  L2 卷级主干：chapter-summaries.md 按卷锚点（outline.md「第 N 卷（X-Y 章）」）
      分组，每卷合成一份主干（卷首/卷末 lead + 含信号词的关键事件），写入
      novel/memory-tier-L2.md。

  L3 全书主干：卷主干滚动合并，长度封顶（默认 8K 字）；超长时从最旧卷起逐卷
      丢弃细节、只留卷标题，保证「近期卷详细、远古卷只留骨架」。写入
      novel/memory-tier-L3.md，供 build_context_pack §5d 中程主干注入。

  锁定机制：book-config 中声明的 lock 情节点（见下方「锁定」小节），永不压缩，
      始终原样置顶于 L3（对应 Continuum Flow 的 Semantic Retention）。

输入格式约定（无则优雅跳过并给指引）：
  - novel/chapter-summaries.md：每章摘要，支持「## chN」/「### N. 章名」/「| chN | …」表
  - novel/outline.md：卷锚点「### 【第 N 卷 卷纲】「…」（X-Y 章，约…）」或「## 卷 N（chX-chY）」
  - novel/settings/book-config.md：锁定小节标题含「锁定」二字，下列表项即 lock 情节点

用法：
  python build_memory_tiers.py --book-dir <书目录>
  python build_memory_tiers.py --book-dir <书目录> --vol-size 50   # 无 outline 时每 50 章一卷
  python build_memory_tiers.py --book-dir <书目录> --max-chars 8000

退出码：0 正常（含跳过指引）；2 参数/路径错误。
"""
import argparse
import os
import re
import sys
from pathlib import Path

# 关键事件信号词（命中即视为值得进卷主干的「变化」）
SIGNAL = ["承诺", "约定", "死", "杀", "叛", "婚", "离", "真相", "反转", "建", "立",
          "崩", "获", "失", "握", "敌", "盟", "秘", "局", "醒", "归", "逃", "陷",
          "救", "仇", "复", "暴露", "现", " reveal", "揭", "锁", "开", "闭", "终", "始"]
VOL_ANCHOR_RE = re.compile(
    r"第\s*(\d+)\s*卷[^\n（(]{0,30}[（(]\s*(\d+)\s*[-~至到]\s*(\d+)\s*章")
VOL_ANCHOR_RE2 = re.compile(r"卷\s*(\d+)\s*[（(]\s*ch?\s*(\d+)\s*[-~至到]\s*ch?\s*(\d+)")


def chapter_head_re():
    return re.compile(r"^#{1,4}\s*(?:ch|第|章节)?\s*0*(\d+)", re.I)


def parse_summaries(path: Path) -> list:
    """返回 [(ch, title, lines)]。"""
    text = path.read_text(encoding="utf-8", errors="replace")
    out = []
    cur = None
    ch_re = chapter_head_re()
    for ln in text.splitlines():
        m = ch_re.match(ln.strip())
        if m:
            if cur:
                out.append(cur)
            cur = (int(m.group(1)), ln.strip().lstrip("#").strip(), [])
            continue
        # 表格行：「| ch12 | ... 」或「| 12 | ...」
        if ln.strip().startswith("|") and cur is None:
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if cells and re.match(r"(?:ch|第)?\s*0*\d+", cells[0], re.I):
                cm = re.match(r"(?:ch|第)?\s*0*(\d+)", cells[0], re.I)
                if cm:
                    out.append((int(cm.group(1)), cells[0], [c for c in cells[1:]]))
            continue
        if cur is not None:
            if ln.strip():
                cur[2].append(ln.strip())
    if cur:
        out.append(cur)
    return out


def parse_volumes(book: Path) -> list:
    """返回 [(vol, start, end)]。无 outline 时返回 []。"""
    p = book / "outline.md"
    if not p.exists():
        return []
    vols = []
    for m in VOL_ANCHOR_RE.finditer(p.read_text(encoding="utf-8")):
        vols.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    if not vols:
        for m in VOL_ANCHOR_RE2.finditer(p.read_text(encoding="utf-8")):
            vols.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    vols.sort()
    return vols


def parse_locks(book: Path) -> list:
    """从 book-config 提取 lock 情节点（标题含「锁定」的小节下列表项）。"""
    p = book / "settings" / "book-config.md"
    if not p.exists():
        return []
    locks = []
    cur = False
    for ln in p.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s.startswith("#") and "锁定" in s:
            cur = True
            continue
        if s.startswith("#") and cur:
            cur = False
        if cur and (s.startswith("-") or s.startswith("*")):
            item = s.lstrip("-* ").strip()
            if item:
                locks.append(item)
    return locks


def lead_of(lines: list) -> str:
    for ln in lines:
        if ln and not ln.startswith("|"):
            return ln
    return (lines[0] if lines else "")[:60]


def synth_volume(vol, s, e, summ_by_ch: dict) -> list:
    """合成单卷主干，返回 markdown 行列表。"""
    in_range = [ch for ch in summ_by_ch if s <= ch <= e]
    in_range.sort()
    out = [f"## 第{vol}卷（ch{s}–ch{e}）", f"> 章节数：{len(in_range)}"]
    if in_range:
        out.append(f"> 卷首：ch{in_range[0]} {lead_of(summ_by_ch[in_range[0]][1])[:50]}")
        out.append(f"> 卷末：ch{in_range[-1]} {lead_of(summ_by_ch[in_range[-1]][1])[:50]}")
    events = []
    for ch in in_range:
        for ln in summ_by_ch[ch][1]:
            if any(k in ln for k in SIGNAL):
                events.append(f"  - ch{ch}：{ln[:80]}")
                break
    if events:
        out.append("")
        out.append("**关键事件（含变化信号词）：**")
        out += events
    out.append("")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default=None)
    ap.add_argument("--vol-size", type=int, default=50, help="无 outline 时每 N 章一卷")
    ap.add_argument("--max-chars", type=int, default=8000, help="L3 全书主干字数上限")
    args = ap.parse_args()

    if args.book_dir:
        book = Path(args.book_dir)
    else:
        env = os.environ.get("FANQIE_BOOK_DIR")
        book = Path(env) if env and Path(env).exists() else Path.cwd() / "novel"
    if not book.exists():
        print(f"错误: 书目录不存在 {book}")
        return 2

    summ_path = book / "chapter-summaries.md"
    if not summ_path.exists():
        print(f"⚠ {summ_path} 不存在——先写满前几章摘要再合成分层记忆。")
        print("  期望格式：每章「## chN」/「### N. 章名」标题 + 摘要正文。")
        return 0

    summaries = parse_summaries(summ_path)
    if not summaries:
        print(f"⚠ {summ_path} 无有效章摘要（需「## chN」类标题）。")
        return 0
    summ_by_ch = {ch: (title, lines) for ch, title, lines in summaries}
    all_ch = sorted(summ_by_ch)
    lo, hi = all_ch[0], all_ch[-1]

    vols = parse_volumes(book)
    if not vols:
        # 无 outline：按固定卷大小切
        n = args.vol_size
        v = 1
        s = lo
        while s <= hi:
            e = min(s + n - 1, hi)
            vols.append((v, s, e))
            v += 1
            s = e + 1

    locks = parse_locks(book)

    # L2 卷主干
    l2 = ["# L2 卷级主干（build_memory_tiers.py 自动合成）", "",
          f"> 共 {len(vols)} 卷；锁定情节点 {len(locks)} 条（见 L3 置顶）。", ""]
    for vol, s, e in vols:
        l2 += synth_volume(vol, s, e, summ_by_ch)

    out_l2 = book / "memory-tier-L2.md"
    out_l2.write_text("\n".join(l2) + "\n", encoding="utf-8")

    # L3 全书主干：lock 置顶 + 卷主干合并封顶
    l3 = ["# L3 全书主干（build_memory_tiers.py 自动合成 · 中程记忆）", ""]
    if locks:
        l3 += ["## 锁定情节点（永不压缩）", ""]
        l3 += [f"- {x}" for x in locks]
        l3.append("")
    l3.append("## 卷主干（近期卷详细，远古卷仅留标题）")
    l3.append("")

    # 从最近卷往前保留，超长则丢弃最旧卷细节
    vol_blocks = [synth_volume(vol, s, e, summ_by_ch) for vol, s, e in vols]
    kept = list(vol_blocks)
    full = "# L3 全书主干（build_memory_tiers.py 自动合成 · 中程记忆）\n\n" + (
        "\n".join(l3[3:]) + "\n") + "\n".join("\n".join(b) for b in kept)
    # 逐卷丢弃最旧卷的细节（仅留标题行），直到字数达标
    while len(full) > args.max_chars and len(kept) > 1:
        kept.pop(0)
        # 被丢弃卷只留标题
        dropped_vol = vols[len(vol_blocks) - len(kept) - 1]
        kept.insert(0, [f"## 第{dropped_vol[0]}卷（ch{dropped_vol[1]}–ch{dropped_vol[2]}） 〔已压缩·仅留标题〕", ""])
        full = ("# L3 全书主干\n\n" + "\n".join(l3[3:]) + "\n" +
                "\n".join("\n".join(b) for b in kept))

    l3 += [item for block in kept for item in block]
    out_l3 = book / "memory-tier-L3.md"
    out_l3.write_text("\n".join(l3) + "\n", encoding="utf-8")

    print(f"L2 卷主干 -> {out_l2}（{len(vols)} 卷）")
    l3_chars = len("\n".join(l3))
    print(f"L3 全书主干 -> {out_l3}（{len(l3)} 行 / {l3_chars} 字，上限 {args.max_chars}）")
    if locks:
        print(f"锁定情节点 {len(locks)} 条已置顶（永不压缩）。")
    print("提示：build_context_pack.py §5d「中程主干」可注入 memory-tier-L3.md。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
