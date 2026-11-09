#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_escape_residue.py — 转义 / HTML 实体残留（缺陷：机器转义产物混入正文）

判据（客观、零容忍）：正文出现字面量换行符、URL 编码换行、HTML 实体，即判红。
这类字符不可能是作者写作意图，只可能来自工具链转义事故。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_escape_residue"
DEFECT = "转义/HTML 实体残留（机器产物混入正文）"

PATTERNS = [
    (re.compile(r"`n(?![a-zA-Z])"), "字面量 `n（换行转义）"),
    (re.compile(r"\\n"), "字面量 \\n"),
    (re.compile(r"\\t"), "字面量 \\t"),
    (re.compile(r"\\u[0-9a-fA-F]{4}"), "Unicode 转义 \\uXXXX"),
    (re.compile(r"%0A", re.I), "URL 编码换行 %0A"),
    (re.compile(r"&nbsp;", re.I), "HTML 实体 &nbsp;"),
    (re.compile(r"<br\s*/?>", re.I), "HTML 标签 <br>"),
    (re.compile(r"&#\d{2,5};"), "HTML 数字实体 &#...;"),
]


def scan(chapters, opts):
    out = []
    for ch in chapters:
        for pat, desc in PATTERNS:
            for m in pat.finditer(ch.text):
                out.append(dc.finding(GATE, ch, m.start(), "ESCAPE", desc))
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
