#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_chapter_numbering.py — 章号跳号 / 重复 / 标题缺失（缺陷：章节结构断裂）

判据（客观、零容忍）：
  A. 文件名章号重复，或相邻章号出现 >1 的跳号（缺章）；
  B. 首行不是标题（不以 # 或「第X章/回/节」开头）；
  C. 标题中的章号与文件名章号不一致。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_chapter_numbering"
DEFECT = "章号跳号/重复/标题缺失"

RE_HEAD_NO = re.compile(r"第\s*([0-9零〇一二两三四五六七八九十百千万]+)\s*[章回节]")
RE_HEAD_ANY = re.compile(r"^\s*(#|第\s*[0-9零〇一二两三四五六七八九十百千万]+\s*[章回节])")


def scan(chapters, opts):
    out = []
    nums = [(c, c.num) for c in chapters if c.num is not None]
    seen = {}
    for c, n in nums:
        if n in seen:
            out.append(dc.finding(GATE, c, 0, "NUM-DUP",
                                  f"章号 {n} 重复（另一处：{seen[n]}）"))
        else:
            seen[n] = c.name
    for (c1, n1), (c2, n2) in zip(nums, nums[1:]):
        if n2 - n1 > 1:
            out.append(dc.finding(GATE, c2, 0, "NUM-GAP",
                                  f"章号从 {n1} 跳到 {n2}，缺 {n2 - n1 - 1} 章"))
        elif n2 < n1:
            out.append(dc.finding(GATE, c2, 0, "NUM-ORDER",
                                  f"章号从 {n1} 回退到 {n2}"))
    for ch in chapters:
        if not RE_HEAD_ANY.match(ch.heading):
            out.append(dc.finding(GATE, ch, 0, "HEAD-MISSING", "首行缺少章节标题"))
            continue
        m = RE_HEAD_NO.search(ch.heading)
        if m and ch.num is not None:
            hn = dc.to_num(m.group(1))
            if hn is not None and hn != ch.num:
                out.append(dc.finding(GATE, ch, 0, "HEAD-MISMATCH",
                                      f"标题章号 {hn} 与文件名章号 {ch.num} 不一致"))
        title = re.sub(r"^\s*#\s*", "", ch.heading)
        title = RE_HEAD_NO.sub("", title).strip(" ：:·-—")
        if not title:
            out.append(dc.finding(GATE, ch, 0, "TITLE-EMPTY", "章节标题为空"))
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
