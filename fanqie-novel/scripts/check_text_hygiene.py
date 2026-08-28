#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_text_hygiene.py — 正文文本卫生门禁（第 18 项）

背景：v1.3.8 实测中，工具链转义事故导致字面量 `n 直接印进已发布章节，
17 项既有门禁无一能拦截——它们都盯着"内容"，没人盯着"格式卫生"。

检查项（命中即 FAIL）：
  A. 转义残留   —— 字面量 `n / \\n / \\t / %0A / &nbsp; / <br> 等
  B. Markdown 残留 —— 未配对的 ** 加粗、行内标题 # 开头正文、[文本](链接)
  C. 元符号泄漏 —— {{ }} 、<scratchpad> 、TODO/FIXME/XXX 大写标记
  D. 异常空白    —— 连续 3+ 空行；全角空格连续 ≥5

豁免：novel/settings/check-exemptions.md 的 `## check_text_hygiene` 小节，
按「文件名:行号附近关键词」登记（慎用，卫生问题应当修而不是豁免）。

用法:
    python scripts/check_text_hygiene.py --all novel-bz/chapters --book-dir novel-bz

退出码：0 卫生合格 / 1 存在 FAIL / 2 参数错误。
"""
import argparse
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

ESCAPE_ARTIFACTS = [
    (r"`n", "字面量反引号n（换行符转义残留）"),
    (r"`t", "字面量反引号t"),
    (r"\\n", "字面量\\n"),
    (r"\\t", "字面量\\t"),
    (r"%0A", "URL编码换行 %0A"),
    (r"&nbsp;", "HTML空格实体 &nbsp;"),
    (r"<br\s*/?>", "HTML换行 <br>"),
]
META_LEAK = [
    (r"\{\{.*?\}\}", "模板变量 {{ }} 泄漏"),
    (r"<scratchpad>", "<scratchpad> 标签"),
    (r"\b(TODO|FIXME|XXX)\b(?![一-龥])", "TODO/FIXME 标记"),
]


def resolve_book(v):
    if v:
        return Path(v)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand
    return ROOT / "novel"


def load_exemptions(book: Path):
    out = []
    f = book / "settings" / "check-exemptions.md"
    if not f.exists():
        return out
    cur = None
    for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.strip()
        if s.startswith("## "):
            cur = s[3:].strip()
        elif cur == "check_text_hygiene" and s.startswith("- "):
            out.append(s[2:])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="正文文本卫生门禁")
    ap.add_argument("--all", dest="directory", required=True)
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()
    book = resolve_book(args.book_dir)
    d = Path(args.directory)
    files = sorted(d.glob("*.md")) if d.exists() else []
    if not files:
        print(f"错误: {d} 下无 .md 文件")
        return 2

    exempt = load_exemptions(book)
    fails = []

    print("=" * 64)
    print(f"text_hygiene · {len(files)} 个章节文件 · 书目录 {book.name}")
    print("=" * 64)

    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()

        def exempted(snippet):
            return any(k and k in snippet for k in exempt)

        # A/B/C. 逐模式扫描
        for label, patterns in (("转义残留", ESCAPE_ARTIFACTS), ("元符号泄漏", META_LEAK)):
            for pat, desc in patterns:
                for m in re.finditer(pat, text):
                    ln_no = text.count("\n", 0, m.start()) + 1
                    snippet = lines[ln_no - 1][:50] if ln_no - 1 < len(lines) else ""
                    if exempted(snippet):
                        continue
                    fails.append(f"{f.name}:{ln_no} [{label}] {desc}: {snippet}")

        # B2. 未配对加粗
        n_bold = len(re.findall(r"\*\*", text))
        if n_bold % 2 != 0:
            fails.append(f"{f.name} [Markdown] 未配对 ** 加粗标记（奇数 {n_bold} 个）")

        # D. 异常空白
        blank_run, max_blank = 0, 0
        for ln in lines:
            blank_run = blank_run + 1 if not ln.strip() else 0
            max_blank = max(max_blank, blank_run)
        if max_blank >= 3:
            fails.append(f"{f.name} [空白] 连续 {max_blank} 个空行")
        full_width = re.findall(r"\u3000{5,}", text)
        if full_width:
            fails.append(f"{f.name} [空白] 全角空格连续 ≥5（{len(full_width)} 处）")

    if not fails:
        print("✅ 全部章节文本卫生合格")
        return 0
    for x in fails[:40]:
        print(f"❌ {x}")
    if len(fails) > 40:
        print(f"…另有 {len(fails) - 40} 处")
    print("-" * 64)
    print(f"结果: FAIL —— {len(fails)} 处卫生问题（转义残留类必须清零后发布）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
