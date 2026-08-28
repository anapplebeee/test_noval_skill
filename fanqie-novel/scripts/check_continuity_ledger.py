#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连续性台账检查（fanqie-novel · 去 AI 味专项）

读取章节目录，扫描跨章状态：等级(LV)路径、限用能力剩余次数（如每日技能/道具/资源次数）、HP 路径、日期/跨日标记，
核对相邻章节是否出现「等级跳变无过程」「能力次数回升（跨日未标注）」「次数上限不一致」等连续性硬伤。
本脚本只报警，不直接判死刑——输出供小说家/编辑人工核对。

局限：仅识别结构化标记（LVx→LVy、剩余X/Y、弱点透视　X/Y、HP:a→b）。正文用散文交代的次数消耗
（如"三次机会全用完"）、省略写法（如"HP:3920→……→0"）、凭空出现的新数值属性
抓不到——这些由编辑在「数值与算术审计」「作者知识泄漏审计」中人工复核，脚本不替代人工。

与 editor「反模板专项审计·跨章状态审计」、book-config §九「数值系统规则」联动。

用法：
  python check_continuity_ledger.py --all novel/chapters/volume-1/
  python check_continuity_ledger.py --all novel/chapters/volume-1/ --json
  python check_continuity_ledger.py novel/chapters/volume-1/chapter-03.md
"""

import io
import json
import re
import sys
import os
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

RE_LV_TRANS = re.compile(r"LV\s*(\d+)\s*→\s*LV\s*(\d+)", re.IGNORECASE)
# 次数剩余两种正文格式都匹配：
#   「剩余2/3」「剩余 2/3」（旧式）
#   「弱点透视　3/3 → 2/3」「〔弱点透视：1/3〕」（新式，无「剩余」二字）
RE_SEE = re.compile(r"(?:剩余|透视)[:：·\s　]*(\d+)\s*/\s*(\d+)(?:\s*[→➔]\s*(\d+)\s*/\s*(\d+))?")
RE_HP_TRANS = re.compile(r"HP\s*[:：]\s*(\d+)\s*→\s*(\d+)")
DAY_MARKERS = ["新的一天", "第二天", "次日", "隔天", "天亮", "天刚亮", "清晨", "翌日", "过了夜",
               "睡了一觉", "第二天早上", "第二天晚上", "擦亮", "天擦亮", "凌晨"]
# 「N 天后 / 数日后 / 三天后」等相对跨日写法（ch20「三天后」即为此类）
RE_DAY_REL = re.compile(r"(?:[0-9零一二三四五六七八九十百]+\s*天?后|数日后|一周后|两日后|隔了\s*[0-9零一二三四五六七八九十百]+\s*天)")

# 豁免登记文件：书稿侧 novel/settings/check-exemptions.md（人工确认后登记；先确认、后豁免）
def _default_book_dir():
    """优先读环境变量 FANQIE_BOOK_DIR，否则回落到仓库内的 novel/。"""
    env = os.environ.get("FANQIE_BOOK_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[1] / "novel"

EXEMPTIONS_FILE = _default_book_dir() / "settings" / "check-exemptions.md"


def _ignored(name: str, ignore: set) -> bool:
    """章节名是否在豁免集（兼容 ch05 / ch05.md 两种写法）。"""
    base = name[:-3] if name.lower().endswith(".md") else name
    return name in ignore or base in ignore or base.lower() in {x.lower() for x in ignore}


def load_exemptions(section: str) -> set:
    """从豁免登记文件读取指定小节的条目（# 注释与空行跳过）。"""
    result = set()
    if not EXEMPTIONS_FILE.exists():
        return result
    cur = None
    for line in EXEMPTIONS_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("## "):
            cur = s[3:].strip()
            continue
        if s.startswith("#"):
            continue
        if cur == section and (s.startswith("-") or s.startswith("*")):
            item = s.lstrip("-* ").strip().split("——")[0].strip()
            if item:
                result.add(item)
    return result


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


def parse_chapter(path: Path) -> dict:
    text = extract_content(path)
    lv_trans = [(int(a), int(b)) for a, b in RE_LV_TRANS.findall(text)]
    see = []
    for m in RE_SEE.finditer(text):
        see.append((int(m.group(1)), int(m.group(2))))
        if m.group(3):
            see.append((int(m.group(3)), int(m.group(4))))
    hp_trans = [(int(a), int(b)) for a, b in RE_HP_TRANS.findall(text)]
    has_day = any(m in text for m in DAY_MARKERS) or bool(RE_DAY_REL.search(text))
    # 只追踪主角明确的升级过渡（LVx→LVy），避免把怪物等级（如 LV12 的BOSS）误判为主角等级
    lv_start = lv_trans[0][0] if lv_trans else None
    lv_end = lv_trans[-1][1] if lv_trans else None
    return {
        "name": path.name,
        "lv_trans": lv_trans,
        "lv_start": lv_start,
        "lv_end": lv_end,
        "see": see,
        "hp_trans": hp_trans,
        "has_day": has_day,
    }


def check(chapters: list, ignore: set) -> dict:
    warnings = []
    ledger = []
    prev = None
    last_lv = None
    for ch in chapters:
        row = {
            "chapter": ch["name"],
            "lv_path": "→".join(f"{a}->{b}" for a, b in ch["lv_trans"]) or (str(ch["lv_end"]) if ch["lv_end"] else "-"),
            "see_seq": "/".join(f"{a}/{b}" for a, b in ch["see"]) or "-",
            "hp_path": "→".join(f"{a}->{b}" for a, b in ch["hp_trans"]) or "-",
            "day_mark": "是" if ch["has_day"] else "否",
        }
        ledger.append(row)

        # LV 跨章跳变检测（含「章外升级」：中间章节未显示 LV 时的跳变）
        # ignore：--ignore 参数或豁免登记文件中的章节（设计豁免）
        if last_lv is not None and ch["lv_start"] is not None and not _ignored(ch["name"], ignore):
            if ch["lv_start"] != last_lv and not (ch["lv_trans"] and ch["lv_trans"][0][0] == last_lv):
                warnings.append({
                    "chapter": ch["name"],
                    "type": "LV跳变无过程",
                    "detail": f"上章已知 LV{last_lv} → 本章首 LV{ch['lv_start']}，中间无 LV→LV 过渡（疑似章外升级）",
                })
        if ch["lv_end"] is not None:
            last_lv = ch["lv_end"]
        elif ch["lv_start"] is not None:
            last_lv = ch["lv_start"]

        if prev and prev["see"] and ch["see"]:
            prev_last = prev["see"][-1][0]
            curr_first = ch["see"][0][0]
            if curr_first > prev_last and not (prev["has_day"] or ch["has_day"]):
                warnings.append({
                    "chapter": ch["name"],
                    "type": "能力次数回升",
                    "detail": f"上章末剩余 {prev_last} → 本章首剩余 {curr_first}，无跨日标记，疑似次数冲突或跨日未标注",
                })

        denoms = {b for _, b in ch["see"]}
        if len(denoms) > 1:
            warnings.append({
                "chapter": ch["name"],
                "type": "次数上限不一致",
                "detail": f"同一章出现多种每日上限：{sorted(denoms)}",
            })
        for a, b in ch["see"]:
            if a > b:
                warnings.append({
                    "chapter": ch["name"],
                    "type": "次数越界",
                    "detail": f"剩余 {a}/{b} 非法（已用 > 上限）",
                })
        prev = ch
    return {"ledger": ledger, "warnings": warnings}


def print_report(result: dict):
    print("\n" + "=" * 70)
    print("连续性台账检查报告（fanqie-novel · 去 AI 味）")
    print("=" * 70)
    print(f"{'章节':<26}{'LV路径':<14}{'次数剩余':<14}{'HP路径':<16}{'跨日'}")
    print("-" * 70)
    for r in result["ledger"]:
        print(f"{r['chapter'][:24]:<26}{r['lv_path']:<14}{r['see_seq']:<14}{r['hp_path']:<16}{r['day_mark']}")
    print("-" * 70)
    if result["warnings"]:
        print(f"\n⚠️ 发现 {len(result['warnings'])} 处连续性疑点：")
        for w in result["warnings"]:
            print(f"  [{w['type']}] {w['chapter']}: {w['detail']}")
    else:
        print("\n✅ 未检测到明显的跨章等级跳变 / 能力次数冲突。")


def main():
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__)
        return 0
    as_json = False
    all_mode = False
    directory = None
    ignore = set()
    positional = []
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
        elif a == "--ignore":
            i += 1
            if i < len(args):
                ignore = {x.strip() for x in args[i].split(",") if x.strip()}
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
            print("用法: python check_continuity_ledger.py --all <dir> [--json] | <file.md>")
            return 2
        files = [Path(positional[0])]

    chapters = [parse_chapter(f) for f in files]
    ignore = ignore | load_exemptions("check_continuity_ledger")
    result = check(chapters, ignore)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_report(result)

    # warning 必须经人工确认或修复后才能放行，因此以非零退出码阻断自动门。
    return 1 if result["warnings"] else 0


if __name__ == "__main__":
    sys.exit(main())
