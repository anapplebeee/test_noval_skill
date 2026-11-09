#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_time_order.py — 时间线倒流（缺陷：后文事件早于前文）

判据（客观）：
  A. 跨章显式日期回退：本章首个「X月X日」早于上一章最后出现的日期；
  B. 章内「第 N 天」序列下降（第5天 → 第3天）；
  C. 章内显式日期序列下降（3月5日 → 3月1日）。
只认正文中明确写出的日期/天数，不做语义推断——推断类时间线留给人工。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_time_order"
DEFECT = "时间线倒流（显式日期/天数回退）"

RE_DATE = re.compile(r"(?:(\d{2,4})\s*年\s*)?(\d{1,2})\s*月\s*(\d{1,2})\s*[日号]")
RE_DAY = re.compile(r"第\s*([0-9零〇一二两三四五六七八九十百千万]+)\s*天")


def _dates(text):
    out = []
    for m in RE_DATE.finditer(text):
        y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
        key = ((int(y) if y else 0), mo, d)
        out.append((key, m.start()))
    return out


def scan(chapters, opts):
    out = []
    last_date = None
    for ch in chapters:
        ds = _dates(ch.text)
        if last_date and ds:
            a, b = last_date, ds[0][0]
            same_scale = (a[0] == b[0])  # 同年，或都没写年份
            if same_scale and (a[1], a[2]) > (b[1], b[2]):
                out.append(dc.finding(
                    GATE, ch, ds[0][1], "DATE-BACK",
                    f"本章日期 {b[1]}月{b[2]}日 早于上一章 {a[1]}月{a[2]}日"))
        if ds:
            last_date = ds[-1][0]

        # 「第一天/第二天」是「当天/次日」的口语写法，不当作天数计数器；
        # 只比较 第三天及以上的显式计数，避免把「第二天人就没了」误判为时间倒流。
        days = [(dc.to_num(m.group(1)), m.start()) for m in RE_DAY.finditer(ch.text)]
        days = [(v, o) for v, o in days if v is not None and v >= 3]
        for (v1, o1), (v2, o2) in zip(days, days[1:]):
            if v2 < v1:
                out.append(dc.finding(GATE, ch, o2, "DAY-BACK",
                                      f"「第{v1}天」之后出现「第{v2}天」，天数回退"))
        prev = None
        for key, off in ds:
            if prev and (key[1], key[2]) < (prev[1], prev[2]) \
                    and (key[0] == prev[0] or key[0] == 0 or prev[0] == 0):
                out.append(dc.finding(GATE, ch, off, "DATE-BACK-IN",
                                      f"章内日期回退：{prev[1]}月{prev[2]}日 → {key[1]}月{key[2]}日"))
            prev = key
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
