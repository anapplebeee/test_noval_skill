#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_audio_readability.py — 听书可读性启发式初筛（能力 23/31 辅助）

检查：
  1. 超长句（>60 汉字）数量：TTS 一口气读不完，听感差
  2. 同段落内「他/她/它」同音指代混杂：听书无法区分
  3. 括号注释（中英括号）：TTS 会读出括号或产生停顿
  4. 英文/数字串长度：TTS 播报质量不稳定
  5. 同音词风险对（必须人工复核）：如「权利/权力」「形式/形势」「反应/反映」

默认只报告；`--strict` 时任一 WARN 退出码 1。最终判定仍以
`references/13-audio-readability.md` 人工朗读测试为准。

用法:
    python scripts/check_audio_readability.py --all novel/chapters
    python scripts/check_audio_readability.py --all novel/chapters --strict --json
"""
import argparse
import json
import re
import sys
from pathlib import Path

HOMOPHONE_PAIRS = [
    ("权利", "权力"), ("形式", "形势"), ("反应", "反映"),
    ("需要", "须要"), ("报到", "报道"), ("必须", "必需"),
]
SENT_RE = re.compile(r"[^。！？…!?]*[。！？…!?]")
# 公司全称中的括号（如「澜湾置业（海市）有限公司」「xx（中国）集团」）是合法名称，
# TTS 按名称读即可，不算注释括号，豁免
COMPANY_PAREN_RE = re.compile(r"[（(][^（）()]{1,8}[)）]\s*(?:有限公司|集团|控股|银行|支行|分行|股份|厂|行)|(?:有限公司|集团|控股|银行|支行|分行|股份|厂|行)[（(][^（）()]{1,8}[)）]")


def han_count(s):
    return len(re.findall(r"[\u4e00-\u9fff]", s))


def analyze(path):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^#\s*第?\s*(\d+)\s*章", text, re.I | re.M)
    no = int(m.group(1)) if m else 0
    body = re.sub(r"^#.*$", "", text, flags=re.M)

    sentences = [s.strip() for s in SENT_RE.findall(body) if s.strip()]
    long_sentences = [s[:36] + "…" for s in sentences if han_count(s) > 60]

    paragraphs = [p for p in body.split("\n") if p.strip()]
    pronoun_mixed = []
    for p in paragraphs:
        flags = []
        if "他" in p:
            flags.append("他")
        if "她" in p:
            flags.append("她")
        if "它" in p:
            flags.append("它")
        if len(flags) >= 2:
            pronoun_mixed.append(p[:36] + "…")

    parens = [p[:36] + "…" for p in paragraphs
              if re.search(r"[（(].*?[)）]", p) and not COMPANY_PAREN_RE.search(p)]
    alnum = re.findall(r"[A-Za-z0-9][A-Za-z0-9\s+./%\-]{2,}", body)
    alnum = [s.strip()[:24] for s in alnum if len(s.strip()) >= 3][:20]

    homo_hits = []
    for a, b in HOMOPHONE_PAIRS:
        if a in body and b in body:
            homo_hits.append(f"{a}/{b}")

    warnings = []
    notices = []
    if long_sentences:
        warnings.append("超长句 " + str(len(long_sentences)) + " 处：" + " | ".join(long_sentences[:5]))
    if pronoun_mixed:
        notices.append("同段他/她/它混杂 " + str(len(pronoun_mixed)) + " 处（需人工听读确认指代是否清楚）：" + " | ".join(pronoun_mixed[:3]))
    if parens:
        warnings.append("括号注释 " + str(len(parens)) + " 处（TTS 不友好）：" + " | ".join(parens[:3]))
    if alnum:
        notices.append("英文/数字串 " + str(len(alnum)) + " 处：" + ", ".join(alnum[:8]))
    if homo_hits:
        warnings.append("同音词风险对：" + ", ".join(homo_hits) + "（须人工朗读确认语境）")

    return {"chapter": no, "file": str(path), "warnings": warnings, "notices": notices}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", help="章节目录")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("files", nargs="*", help="单章文件（未使用 --all 时）")
    args = ap.parse_args()

    if args.all:
        d = Path(args.all)
        if not d.exists():
            print(f"错误: 目录不存在 - {d}")
            return 2
        files = sorted(d.glob("*.md"))
    elif args.files:
        files = [Path(f) for f in args.files]
    else:
        ap.print_help()
        return 2

    rows = [analyze(p) for p in files]
    all_warnings = [w for r in rows for w in r["warnings"]]
    all_notices = [n for r in rows for n in r["notices"]]

    if args.json:
        print(json.dumps({"rows": rows, "warning_count": len(all_warnings), "notice_count": len(all_notices)}, ensure_ascii=False, indent=2))
    else:
        print("=" * 64)
        print("听书可读性启发式初筛（能力 23/31 辅助，非人工朗读替代）")
        print("=" * 64)
        for r in rows:
            if not r["warnings"] and not r["notices"]:
                continue
            print()
            print("ch" + str(r["chapter"]))
            for w in r["warnings"]:
                print("  ⚠️  " + w)
            for n in r["notices"]:
                print("  ℹ️  " + n)
        if not all_warnings:
            print("✅ 未发现阻断级听书可读性风险。")
        print()
        print("=" * 64)
        print("WARN " + str(len(all_warnings)) + " 项 / 提示 " + str(len(all_notices)) + " 项（--strict 只对 WARN 生效；最终以 13 号人工朗读测试为准）")
    return 1 if (args.strict and all_warnings) else 0
if __name__ == "__main__":
    sys.exit(main())
