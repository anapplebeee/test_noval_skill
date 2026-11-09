#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_quote_balance.py — 引号结构断裂（缺陷：引号开闭关系被破坏）

中文网文允许「跨段引文」：一段以左引号开头、段末不收，下一段继续以左引号开头，
直到最后一段才收右引号。因此**不能用开闭总数相等**做判据（真实热书 48 开 / 46 闭属正常）。
本闸只抓两种客观断裂：
  A. 右引号多于左引号 —— 必然存在无主的右引号；
  B. 引文状态在段落边界断开：上一段结束时引号仍开着，但下一段不是以左引号续写，
     或整章结束时引号仍未闭合。
方括号/圆括号不参与跨段续写，仍按开闭相等判断。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_quote_balance"
DEFECT = "引号结构断裂（右引号无主 / 引文跨段断裂）"

PAIRS = [("“", "”", "双引号"), ("「", "」", "直角引号"), ("『", "』", "双直角引号")]
BRACKETS = [("（", "）", "圆括号"), ("【", "】", "方括号")]
CONT = ("“", "「", "『")


def _quote_breaks(ch):
    """返回 [(offset, detail)]：引文状态在段落边界断裂的位置。"""
    out = []
    for op, cl, label in PAIRS:
        if ch.text.count(cl) > ch.text.count(op):
            off = ch.text.find(cl)
            out.append((max(0, off), f"{label}右引号多于左引号"
                                     f"（开 {ch.text.count(op)} / 闭 {ch.text.count(cl)}）"))
        state = False
        last = -1
        for off, para in dc.paragraphs(ch):
            s = para.strip()
            if state and not s.startswith(CONT):
                out.append((last, f"{label}引文跨段断裂：上一段引号未闭合，下一段未以左引号续写"))
                state = False
            for i, c in enumerate(para):
                if c == op:
                    state, last = True, off + i
                elif c == cl and state:
                    state = False
        if state:
            out.append((max(0, last), f"{label}到章末仍未闭合"))
    return out


def scan(chapters, opts):
    out = []
    for ch in chapters:
        for off, detail in _quote_breaks(ch):
            out.append(dc.finding(GATE, ch, off, "QUOTE-BREAK", detail))
        for op, cl, label in BRACKETS:
            n_open, n_close = ch.text.count(op), ch.text.count(cl)
            if n_open != n_close:
                off = ch.text.find(cl)
                out.append(dc.finding(GATE, ch, max(0, off), "BRACKET",
                                      f"{label}不配对：开 {n_open} / 闭 {n_close}"))
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
