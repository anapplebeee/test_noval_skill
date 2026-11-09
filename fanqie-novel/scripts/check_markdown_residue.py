#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_markdown_residue.py — Markdown 结构残留（缺陷：排版语法混入正文）

判据（客观、零容忍）：除首行标题外，正文出现行内标题、粗体标记、链接语法、
表格分隔行、列表符号、引用符号，即判红——这些是模型把 Markdown 当排版语言的残留，
读者看到的是原始符号。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_markdown_residue"
DEFECT = "Markdown 结构语法残留"

RE_LINK = re.compile(r"\[[^\]\n]{1,40}\]\([^)\n]{1,120}\)")
RE_TABLE = re.compile(r"^\s*\|?[\s:|-]*\|[\s:|-]*\|?\s*$")
RE_BULLET = re.compile(r"^\s*[-*+]\s+\S")
RE_HEADING = re.compile(r"^\s*#{1,6}\s+\S")
RE_QUOTE = re.compile(r"^\s*>\s+\S")
RE_BOLD = re.compile(r"\*\*[^*\n]{1,30}\*\*")
# 纯符号分隔行（*** / --- 等）是合法排版分隔，不算缺陷；统计粗体配对前先剔除
RE_SYM_ONLY = re.compile(r"^\s*[*\-—=_·\s]+$")
# 网文常用 ** 做脏话屏蔽（如「“**，射手会不会玩”」），后接标点/右引号时不按 Markdown 粗体计
RE_MASK = re.compile(r"\*\*(?=[，。！？、；：,.!?;:）】”』])")


def scan(chapters, opts):
    out = []
    for ch in chapters:
        body_started = False
        for idx, ln in enumerate(ch.lines):
            if not ln.strip():
                continue
            offset = sum(len(x) + 1 for x in ch.lines[:idx])
            if not body_started:
                body_started = True
                continue  # 首行为章节标题，允许
            if RE_HEADING.match(ln):
                out.append(dc.finding(GATE, ch, offset, "MD-HEADING", "正文中出现 Markdown 标题"))
            elif RE_BULLET.match(ln):
                out.append(dc.finding(GATE, ch, offset, "MD-BULLET", "正文中出现列表符号"))
            elif RE_QUOTE.match(ln):
                out.append(dc.finding(GATE, ch, offset, "MD-QUOTE", "正文中出现引用符号 >"))
            elif RE_TABLE.match(ln) and "|" in ln:
                out.append(dc.finding(GATE, ch, offset, "MD-TABLE", "正文中出现表格语法"))
        for m in RE_LINK.finditer(ch.text):
            out.append(dc.finding(GATE, ch, m.start(), "MD-LINK", "正文中出现链接语法"))
        for m in RE_BOLD.finditer(ch.text):
            out.append(dc.finding(GATE, ch, m.start(), "MD-BOLD", "正文中出现 **粗体** 标记"))
        body_lines = [(i, RE_MASK.sub("", ln)) for i, ln in enumerate(ch.lines)
                      if not RE_SYM_ONLY.match(ln)]
        # 只在本行存在成对粗体、但全局标记为奇数时才判「未配对」；纯 **** 屏蔽串跳过
        odd = [(i, ln) for i, ln in body_lines if RE_BOLD.search(ln) and ln.count("**") % 2 == 1]
        if odd:
            idx = odd[0][0]
            offset = sum(len(x) + 1 for x in ch.lines[:idx])
            out.append(dc.finding(GATE, ch, offset, "MD-BOLD", "未配对的 ** 粗体标记"))
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
