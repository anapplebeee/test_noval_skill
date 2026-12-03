#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_time_order.py — 时间线倒流（缺陷：后文事件早于前文）

判据（客观）：
  A. 跨章显式日期回退：本章首个「X月X日」早于上一章最后出现的日期；
  B. 章内「第 N 天」计数序列下降（第5天 → 第3天）；
  C. 章内显式日期序列下降（3月5日 → 3月1日）。
只认正文中明确写出的日期/天数，不做语义推断——推断类时间线留给人工。

「第 N 天」的判定（区分叙事内相对日与绝对计数日，不做整段排除）：
  - 「第一天/第二天」在中文里常是「当天/次日」的相对叙事表达（如「第二天人就没了」
    「第二天天没亮」），不是日期刻度；
  - 判为相对日（不参与比较）当且仅当二者之一：
      a) 上下文有相对日线索：「到了/等到/次日/翌日/隔天/已是/直到」+ 第N天，
         或「第二天」后接「一早/早上/天没亮/醒来/傍晚/晚上」等时段词；
      b) 该 N≤2 的天数在本章内附近（≤240 汉字）没有其他「第N天」，或与最近一处
         天数相差 >3 天（如「第七天……第二天」），视为不同计数序列。
  - 反之，若 N≤2 的「第二天」紧邻另一处计数日（如「第三天……第二天」），则按计数日
    参与比较并判回退——真实的一两天级倒流仍可检出，不是整段豁免。
  - 距离 >240 汉字的两处天数视为不同场景，不互相比较（避免把新场景的「第二天」误判）。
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
# 相对日线索：出现在「第N天」之前（如「到了第二天」）或之后（如「第二天一早」）
REL_BEFORE = re.compile(r"(?:到了|等到|次日|翌日|隔天|已是|直到|这是|那是)\s*$")
REL_AFTER = re.compile(r"^\s*(?:一早|一早起|早上|早晨|清晨|天亮|天没亮|醒来|起来|傍晚|晚上|夜里|中午|下午|上午)")
MAX_DAY_GAP = 240  # 两处天数相距超过此值视为不同场景，不互相比较


def _dates(text):
    out = []
    for m in RE_DATE.finditer(text):
        y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
        key = ((int(y) if y else 0), mo, d)
        out.append((key, m.start()))
    return out


def _days(text):
    """返回 [(value, start, is_relative)]。

    N>=3 默认是显式计数日；N<=2 先看相对日线索，再看是否紧邻其他天数
    （紧邻则视为计数序列的一环，否则视为「次日」式相对表达）。
    """
    raw = []
    for m in RE_DAY.finditer(text):
        v = dc.to_num(m.group(1))
        if v is None:
            continue
        raw.append((v, m.start(), m.end()))

    out = []
    for i, (v, s, e) in enumerate(raw):
        rel = False
        if v <= 2:
            before = text[max(0, s - 8):s]
            after = text[e:e + 8]
            if REL_BEFORE.search(before) or REL_AFTER.search(after):
                rel = True
            else:
                near = [(abs(s - s2), v2) for j, (v2, s2, e2) in enumerate(raw) if j != i]
                near = [(d, v2) for d, v2 in near if d <= MAX_DAY_GAP]
                if not near:
                    rel = True  # 孤立出现，作「次日」解
                else:
                    _, v_near = min(near)
                    # 只有与邻近计数日相差 ≤3 天，才认为同属一个计数序列
                    rel = abs(v - v_near) > 3
        out.append((v, s, rel))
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

        # 区分叙事内相对日（第二天=次日）与显式计数日：相对日不参与比较，
        # 但紧邻计数序列的「第二天」仍按计数日判定（真实的一两天级倒流可检出）。
        days = [(v, o) for v, o, rel in _days(ch.text) if not rel]
        for (v1, o1), (v2, o2) in zip(days, days[1:]):
            if o2 - o1 > MAX_DAY_GAP:
                continue  # 相距过远，视为不同场景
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
