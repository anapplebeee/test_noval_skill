#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_dialogue_attribution.py — 连续对话缺归属（缺陷：读者无法判断谁在说话）

判据（客观）：连续 ≥6 个纯对话段落（除引号内容外没有任何「谁说/怎么说的」叙述），
且这段连续对话里一次归属标记都没有，判红。
阈值 6 来自排版可读性：短促交锋 2-5 句无需归属，超过 5 句即无法追踪说话人。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_dialogue_attribution"
DEFECT = "连续对话缺归属"

QUOTED = re.compile(r"[“「『][^”」』]*[”」』]")
ATTRIB = re.compile(r"说|问|答|道|喊|叫|吼|笑|骂|叹|哼|低声|高声|开口|回应|嘟囔|补充|解释")


def _is_pure_dialogue(para: str) -> bool:
    s = para.strip()
    if not s or s[0] not in "“「『\"":
        return False
    outside = QUOTED.sub("", s).strip(" \t\u3000，。！？…—、,.!?")
    return dc.cjk_len(outside) <= 2


def scan(chapters, opts):
    out = []
    run_len = 0
    run_start = 0
    run_has_attr = False
    for ch in chapters:
        run_len = 0
        run_has_attr = False
        for off, para in dc.paragraphs(ch):
            if _is_pure_dialogue(para):
                if run_len == 0:
                    run_start = off
                run_len += 1
            else:
                if run_len >= 6 and not run_has_attr:
                    out.append(dc.finding(
                        GATE, ch, run_start, "NO-ATTR",
                        f"连续 {run_len} 段纯对话无任何归属标记"))
                run_len = 0
                run_has_attr = bool(ATTRIB.search(para)) if para.strip() else False
        if run_len >= 6 and not run_has_attr:
            out.append(dc.finding(GATE, ch, run_start, "NO-ATTR",
                                  f"连续 {run_len} 段纯对话无任何归属标记"))
    return out


def _args(ap):
    ap.add_argument("--run", type=int, default=6)


def main():
    return dc.run(GATE, DEFECT, scan, _args)


if __name__ == "__main__":
    dc.main_guard(main)
