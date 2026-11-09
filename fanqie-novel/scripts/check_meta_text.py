#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_meta_text.py — 占位符 / 元文本残留（缺陷：非正文内容混入正文）

判据（客观、零容忍）：出现待办标记、模板变量、待补占位、AI 自称、作者按语，
或「本章完/未完待续」出现在正文中段（而非全文末尾），即判红。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_meta_text"
DEFECT = "占位符/元文本残留"

PATTERNS = [
    (re.compile(r"\{\{[^{}\n]{0,60}\}\}"), "模板变量 {{ }}"),
    (re.compile(r"\b(?:TODO|FIXME|TBD|WIP)\b"), "待办标记"),
    (re.compile(r"(?:待补充|此处待补|待填写|占位符|内容待定|未完成稿)"), "待补占位"),
    (re.compile(r"(?:作为|我是)(?:一个|一名)?(?:AI|人工智能|语言模型|大模型)"), "AI 自称/元文本"),
    (re.compile(r"(?:作者注|作者按|作者的话|作者有话说)[:：]?"), "作者按语"),
    (re.compile(r"(?<![A-Za-z])(?:PS|P\.S\.)[:：]"), "PS 式附言"),
    (re.compile(r"<[a-zA-Z/][^>\n]{0,40}>"), "HTML/XML 标签残留"),
]


def scan(chapters, opts):
    out = []
    for ch in chapters:
        for pat, desc in PATTERNS:
            for m in pat.finditer(ch.text):
                out.append(dc.finding(GATE, ch, m.start(), "META", desc))
        # 「本章完 / 未完待续」只允许出现在最后 3 个非空行
        nonempty = [i for i, ln in enumerate(ch.lines) if ln.strip()]
        tail_start = nonempty[-3] if len(nonempty) >= 3 else 0
        for idx, ln in enumerate(ch.lines):
            if idx >= tail_start:
                continue
            if re.search(r"本章完|未完待续|全文完", ln):
                off = sum(len(x) + 1 for x in ch.lines[:idx])
                out.append(dc.finding(GATE, ch, off, "META-TAIL", "「本章完/未完待续」出现在正文中段"))
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
