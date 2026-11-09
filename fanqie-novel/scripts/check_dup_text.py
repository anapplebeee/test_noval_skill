#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_dup_text.py — 本书内重复段落/句子（缺陷：自我复用粘贴）

判据（客观）：
  A. 段落级：规范化（去标点空白）后 ≥50 汉字的两段，相似度 ≥0.95 → 判红（同一段贴了两次）。
  B. 句子级：规范化后 ≥20 汉字的句子，在同一章出现 ≥2 次 → 判红。
阈值来源是缺陷本身的定义（「同一段文字出现两次」），不是语料分位数：
50 字以下不判（避免「他点了点头」这类合法短句）；20 字以下不判句子级。
"""
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_dup_text"
DEFECT = "本书内重复段落/句子（自我复用）"

MIN_PARA = 50
MIN_SENT = 20
SIM = 0.95


def scan(chapters, opts):
    out = []
    min_para = getattr(opts, "min_para", None) or MIN_PARA
    min_sent = getattr(opts, "min_sent", None) or MIN_SENT

    # A. 段落级（跨章 + 章内）
    items = []  # (chapter, offset, norm, cjk)
    for ch in chapters:
        for off, para in dc.paragraphs(ch):
            n = dc.norm(para)
            if len(n) >= min_para:
                items.append((ch, off, n, dc.cjk_len(para)))
    buckets = {}
    for it in items:
        buckets.setdefault(it[2][:12], []).append(it)
    for group in buckets.values():
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                a, b = group[i], group[j]
                if a[0].name == b[0].name and abs(a[1] - b[1]) < 2:
                    continue
                if abs(len(a[2]) - len(b[2])) > max(len(a[2]), len(b[2])) * 0.2:
                    continue
                ratio = SequenceMatcher(None, a[2], b[2]).ratio()
                if ratio >= SIM:
                    out.append(dc.finding(
                        GATE, b[0], b[1], "DUP-PARA",
                        f"与 {a[0].name}:{a[0].line_of(a[1])} 重复（相似度 {ratio:.3f}，{b[3]} 字）"))

    # B. 句子级（同章内）
    for ch in chapters:
        seen = {}
        for off, para in dc.paragraphs(ch):
            base = off
            for sent in dc.sentences(para):
                n = dc.norm(sent)
                if len(n) < min_sent:
                    continue
                if n in seen:
                    out.append(dc.finding(
                        GATE, ch, base, "DUP-SENT",
                        f"句子与本章第 {ch.line_of(seen[n])} 行重复（{len(n)} 字）：{sent[:24]}…"))
                else:
                    seen[n] = base
                base += len(sent)
    return out


def _args(ap):
    ap.add_argument("--min-para", type=int, default=MIN_PARA)
    ap.add_argument("--min-sent", type=int, default=MIN_SENT)


def main():
    return dc.run(GATE, DEFECT, scan, _args)


if __name__ == "__main__":
    dc.main_guard(main)
