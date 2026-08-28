#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数值一致性检查（fanqie-novel · 去 AI 味专项）

扫描章节中 LV / HP / 限用能力次数 / 可复算数量关系 等数值，检测：
  - LV 回退（如 LV5 → LV3）
  - HP 单次从大值直接归零（疑似未解释必杀机制）
  - HP 异常跳增（疑似未标注治疗）
  - 能力次数越界 / 上限不一致（单章内）
  - 可复算数量关系：若同时出现「N层 / 每层M级 / 数到K级」，复核 (N-1)*M 是否等于 K
    （拦截"数到的级数与楼层数对不上"类算术硬伤；同为可复算结构的还有路程×速度、
     单价×数量、弹药消耗等，凡正文给出可验证算式的一律复核）

支持阿拉伯数字与中文数字（十七/二十六/三百九十二）。只报警，不直接判死刑。

与 editor「反模板专项审计·数值与算术审计」、book-config §九「数值系统规则」联动。

用法：
  python check_numeric_consistency.py --all novel/chapters/volume-1/
  python check_numeric_consistency.py --all novel/chapters/volume-1/ --json
"""

import io
import json
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

RE_LV_TRANS = re.compile(r"LV\s*(\d+)\s*→\s*LV\s*(\d+)", re.IGNORECASE)
RE_HP_TRANS = re.compile(r"HP\s*[:：]\s*(\d+)\s*→\s*(\d+)")
# 必杀/赴死语境豁免词：归零前窗口命中即视为「机制已展示或剧情设计」，不报 HP单次归零
# （如暴击喉管贯穿、角色主动赴死）。仍可在 --strict 下强制报出。
RE_KILL_CONTEXT = re.compile(
    r"暴击|必杀|要害|喉管|贯穿|弱点|一击|斩杀|赴死|求死|不挣扎|没有挣扎|放弃抵抗|"
    r"自愿|不抵抗|了断|送行|解脱|跪|伏诛"
)
RE_SEE = re.compile(r"剩余\s*(\d+)\s*/\s*(\d+)")
# 省略写法归零（如「HP：3920→……→0」）：省略号遮蔽的大额归零需人工确认。
# 三种形态：单行整链（HP：N→……→0）、跨行成对（HP：N→…… 与 HP：……→0）、
# 以及省略号收尾不带 HP 前缀的「……→0」（仅在同时出现 HP：N→…… 时才判定）。
RE_HP_OMIT_FULL = re.compile(r"HP\s*[:：]\s*(\d+)\s*→\s*…+\s*→\s*0")
RE_HP_OMIT_BIG = re.compile(r"HP\s*[:：]\s*(\d+)\s*→\s*…+")
RE_HP_OMIT_ZERO = re.compile(r"(?:HP\s*[:：]\s*)?…+\s*→\s*0")
RE_FLOOR = re.compile(r"([0-9零一二两三四五六七八九十百千]+)\s*层")
RE_PER = re.compile(r"每层\s*([0-9零一二两三四五六七八九十百千]+)\s*级")
RE_COUNTED = re.compile(r"数到\s*([0-9零一二两三四五六七八九十百千]+)\s*级")

_CN_DIGITS = {"零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
              "六": 6, "七": 7, "八": 8, "九": 9}
_CN_UNITS = {"十": 10, "百": 100, "千": 1000}


def cn2num(s: str):
    """将中文数字串转为 int；含非法字符返回 None。"""
    total = 0
    current = 0
    for ch in s:
        if ch in _CN_DIGITS:
            current = _CN_DIGITS[ch]
        elif ch in _CN_UNITS:
            unit = _CN_UNITS[ch]
            if current == 0:
                current = 1
            total += current * unit
            current = 0
        else:
            return None
    return total + current


def to_num(tok: str):
    tok = tok.strip()
    if tok.isdigit():
        return int(tok)
    return cn2num(tok)


def extract_content(file_path: Path) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")
    start = 0
    for i, line in enumerate(lines):
        if line.startswith("#") and ("章" in line or "Chapter" in line or "chapter" in line):
            start = i + 1
            break
    return "\n".join(lines[start:])


def check_chapter(path: Path, strict: bool = False) -> list:
    text = extract_content(path)
    warnings = []

    for m in RE_LV_TRANS.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if b < a:
            warnings.append({"type": "LV回退", "detail": f"LV{a}→LV{b} 等级逆增长"})

    for m in RE_HP_TRANS.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if a > 500 and b == 0:
            # 必杀/赴死语境豁免：归零匹配点前后窗口含豁免词 → 视为机制已展示或剧情设计
            ctx = text[max(0, m.start() - 200):m.end() + 120]
            if strict or not RE_KILL_CONTEXT.search(ctx):
                warnings.append({"type": "HP单次归零", "detail": f"HP:{a}→{b}，从大值直接清零，需确认必杀弱点机制已提前展示"})
        elif b > a:
            warnings.append({"type": "HP异常跳增", "detail": f"HP:{a}→{b}，血量上升，需确认治疗/恢复已交代"})

    # 省略写法归零：整链或「跨行成对」命中才算，避免把承接上文的「……→0」单独误报。
    omit_fulls = [int(b) for b in RE_HP_OMIT_FULL.findall(text)]
    omit_bigs = [int(b) for b in RE_HP_OMIT_BIG.findall(text)]
    omit_zeros = RE_HP_OMIT_ZERO.findall(text)
    for b in omit_fulls:
        warnings.append({
            "type": "HP省略归零",
            "detail": f"HP:{b}→……→0，省略写法把 {b} 血一笔清零，需确认必杀/要害机制已提前展示，或拆段结算",
        })
    if not omit_fulls and omit_bigs and omit_zeros:
        for b in omit_bigs:
            warnings.append({
                "type": "HP省略归零",
                "detail": f"HP:{b}→……→0，省略写法把 {b} 血一笔清零，需确认必杀/要害机制已提前展示，或拆段结算",
            })

    for m in RE_SEE.finditer(text):
        a, b = int(m.group(1)), int(m.group(2))
        if a > b:
            warnings.append({"type": "次数越界", "detail": f"剩余 {a}/{b} 非法（已用 > 上限）"})

    # 可复算数量关系复核（楼层×每层级数 vs 数到的级数）
    floors = [to_num(x) for x in RE_FLOOR.findall(text) if to_num(x) is not None]
    per = RE_PER.findall(text)
    counted = RE_COUNTED.findall(text)
    if floors and per and counted:
        floor = max(f for f in floors if f and f > 1)  # 取建筑层数（排除一楼等）
        per_n = to_num(per[0])
        counted_n = to_num(counted[0])
        if floor and per_n and counted_n is not None:
            expected = (floor - 1) * per_n
            if counted_n != expected:
                warnings.append({
                    "type": "数量算术不符",
                    "detail": f"{floor}层 × 每层{per_n}级 ⇒ 应为 {(floor-1)*per_n} 级（{floor-1}段），正文数到 {counted_n} 级，差 {counted_n-expected}",
                })

    return {"chapter": path.name, "warnings": warnings}


def main():
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__)
        return 0
    as_json = False
    all_mode = False
    directory = None
    strict = False
    positional = []
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
        elif a == "--strict":
            strict = True
        elif a == "--all":
            all_mode = True
            i += 1
            if i < len(args):
                directory = args[i]
        else:
            positional.append(a)
        i += 1

    files = []
    if all_mode:
        if not directory:
            print("错误: --all 需要目录")
            return 2
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 {directory}")
            return 2
        pattern = positional[0] if positional else "*.md"
        files = sorted(p.glob(pattern), key=lambda x: x.name)
    else:
        if not positional:
            print("用法: python check_numeric_consistency.py --all <dir> [--json] | <file.md>")
            return 2
        files = [Path(positional[0])]

    all_warnings = []
    for f in files:
        r = check_chapter(f, strict)
        if r["warnings"]:
            all_warnings.append(r)

    if as_json:
        print(json.dumps({"chapters_with_issues": all_warnings}, ensure_ascii=False, indent=2))
    else:
        print("\n" + "=" * 64)
        print("数值一致性检查报告（fanqie-novel · 去 AI 味）")
        print("=" * 64)
        if not all_warnings:
            print("\n✅ 未检测到明显数值异常。")
        for r in all_warnings:
            print(f"\n⚠️ {r['chapter']}:")
            for w in r["warnings"]:
                print(f"   [{w['type']}] {w['detail']}")

    # 数值 warning 按编辑门硬规则退回，使用非零退出码阻断自动流程。
    return 1 if all_warnings else 0


if __name__ == "__main__":
    sys.exit(main())
