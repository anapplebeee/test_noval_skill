#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_evidence_citations.py — 评审引用真实性核验（G1 配套 · 堵「报告表演」）

G1 根因：editor/reader 与 novelist 同会话，自己做自己审，评审报告可能「编造引用」
（腾讯云八天工程复盘：加门控→报告可被表演→加证据检查）。本脚本把「引用须真实
存在」变成机器校验：解析评审报告里被引用的正文片段（「」/『』/"/章+行 标注），
回正文精确匹配，找不到即判为疑似编造 → FAIL。

用法：
  python check_evidence_citations.py --report novel/reports/ch042-editor.md --chapter novel/chapters/042.md
  python check_evidence_citations.py --report <报告.md> --chapters-dir novel/chapters
  python check_evidence_citations.py --report <报告.md> --text <正文.txt>

退出码：0 全部引用可核实；非 0 存在疑似编造引用（须人工复核或重评）。
"""
import argparse
import re
import sys
from pathlib import Path

# 匹配被引用/标注的正文片段：
#  中文引号「...」『...』、ASCII 双引号 "..."
#  以及「章N行M」/「ch042 L13」这类定位标注（仅提示，不强制匹配文本）
QUOTE_PATTERNS = [
    re.compile(r"「([^」]{4,60})」"),
    re.compile(r"『([^』]{4,60})』"),
    re.compile(r"“([^”]{4,60})”"),
    re.compile(r'"([^"]{4,60})"'),
]
LOC_PAT = re.compile(r"(?:章\s*\d+\s*行\s*\d+|ch\s*\d+\s*[Ll]\s*\d+|\d+\s*章.*?\d+\s*行)", re.I)


def extract_snippets(report_text: str):
    snips = []
    for pat in QUOTE_PATTERNS:
        for m in pat.finditer(report_text):
            s = m.group(1).strip()
            if len(s) >= 4:
                snips.append(s)
    # 去重保序
    seen, out = set(), []
    for s in snips:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True, help="评审报告文件")
    ap.add_argument("--chapter", help="单章正文文件")
    ap.add_argument("--chapters-dir", help="章节目录（递归扫描 *.md 作为正文库）")
    ap.add_argument("--text", help="直接传正文文本文件")
    args = ap.parse_args()

    rep = Path(args.report)
    if not rep.exists():
        print(f"错误: 报告不存在 {rep}")
        return 2
    report_text = rep.read_text(encoding="utf-8", errors="replace")
    snippets = extract_snippets(report_text)

    # 正文库
    bodies = []
    if args.text:
        bodies.append(Path(args.text).read_text(encoding="utf-8", errors="replace"))
    elif args.chapter:
        bodies.append(Path(args.chapter).read_text(encoding="utf-8", errors="replace"))
    elif args.chapters_dir:
        for f in sorted(Path(args.chapters_dir).rglob("*.md")):
            bodies.append(f.read_text(encoding="utf-8", errors="replace"))
    else:
        print("错误: 须提供 --chapter / --chapters-dir / --text 之一作为正文库")
        return 2

    full = "\n".join(bodies)

    print("=" * 64)
    print(f"评审引用核验（G1）· 报告 {rep.name} · 提取片段 {len(snippets)} 个")
    print("=" * 64)

    if not snippets:
        print("⚠ 未从报告提取到任何被引用片段（无「」/\"\"包裹文本）。")
        print("  若报告确实引用了正文，请确认引用用引号包裹；否则本检查不适用。")
        return 0

    missing = []
    for s in snippets:
        # 允许正文里该片段有少量标点/空格差异：先精确匹配，再去掉空白匹配
        if s in full:
            continue
        s_nospace = re.sub(r"\s+", "", s)
        if s_nospace and s_nospace in re.sub(r"\s+", "", full):
            continue
        missing.append(s)

    if not missing:
        print(f"✅ 全部 {len(snippets)} 个引用片段均可在正文中核实，无编造嫌疑。")
        return 0

    print(f"❌ {len(missing)}/{len(snippets)} 个引用片段未在正文中找到（疑似编造）：")
    for s in missing[:15]:
        print(f"  「{s[:50]}…」")
    if len(missing) > 15:
        print(f"  …（其余 {len(missing)-15} 个略）")
    print("-" * 64)
    print("结论：存在无法核实的引用，评审报告视为无效，须重评（G1 铁律）。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
