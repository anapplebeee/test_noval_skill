#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_number_conflict.py — 数值矛盾（缺陷：同一计量对象前后数值不一致）

判据（客观）：
  A. 血量上限矛盾：HP 当前值 > 上限，或 剩余 a/b 中 a > b；
  B. 章内同一键位矛盾：同一「前缀键 + 单位」（如「走了…公里」「他今年…岁」）
     出现两个不同数值，且后一处没有「又/再/共/累计/总共/一共/合计」这类累加词。
阈值来源于缺陷定义（同一对象不可能同时等于两个值）；A 类零容忍，B 类要求键位一致。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_number_conflict"
DEFECT = "数值矛盾（同一对象前后不一致）"

RE_HP = re.compile(r"HP\s*[:：]\s*(\d+)\s*/\s*(\d+)", re.I)
RE_LEFT = re.compile(r"剩余\s*(\d+)\s*/\s*(\d+)")
RE_MEASURE = re.compile(
    r"([\u4e00-\u9fff]{2,8}?)([0-9零〇一二两三四五六七八九十百千万]+)\s*(公里|千米|米|岁|万元|元|斤|公斤|人)")
ACCUM = re.compile(r"又|再|共|累计|总共|一共|合计|加起|连同")


def scan(chapters, opts):
    out = []
    for ch in chapters:
        for m in RE_HP.finditer(ch.text):
            cur, cap = int(m.group(1)), int(m.group(2))
            if cur > cap:
                out.append(dc.finding(GATE, ch, m.start(), "HP-OVER",
                                      f"HP {cur}/{cap}：当前值大于上限"))
        for m in RE_LEFT.finditer(ch.text):
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                out.append(dc.finding(GATE, ch, m.start(), "LEFT-OVER",
                                      f"剩余 {a}/{b}：剩余数大于上限"))

        slot = {}
        for m in RE_MEASURE.finditer(ch.text):
            key, val, unit = m.group(1), dc.to_num(m.group(2)), m.group(3)
            if val is None:
                continue
            ctx = ch.text[max(0, m.start() - 12):m.start()]
            if ACCUM.search(ctx):
                continue
            k = (key, unit)
            if k in slot and slot[k][0] != val:
                prev_val, prev_off = slot[k]
                out.append(dc.finding(
                    GATE, ch, m.start(), "MEASURE",
                    f"「{key}…{unit}」前后不一致：{prev_val} → {val}"
                    f"（前一处第 {ch.line_of(prev_off)} 行）"))
            elif k not in slot:
                slot[k] = (val, m.start())
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
