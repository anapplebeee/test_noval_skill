#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""defect_core.py — 缺陷检测闸共用底座（第 14 轮门禁重设计）

设计原则（与风格度量彻底切割）：
  1. 只判「确定性缺陷」：同一种错误在任何题材、任何文风下都应判红。
  2. 一条闸只负责一类缺陷，输出必须可人工复核（文件:行 + 片段）。
  3. 告警一律按篇幅归一（每千汉字），阈值取自缺陷的客观性质（重复长度/相似度/配对奇偶），
     不使用语料分位数反推，也不使用「越像我们的成书越好」这类主观尺子。

统一接口：
    scan(chapters, opts) -> list[Finding]     # 各闸自己实现
    run(gate, defect, scan, add_args)          # 统一 CLI：--all / --json / 闸专属参数
退出码：0 通过 / 1 命中缺陷 / 2 参数错误。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
KEEP_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fffA-Za-z0-9]")
NUM_RE = re.compile(r"[0-9零〇一二两三四五六七八九十百千万]+")

CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000}


def cjk_len(text: str) -> int:
    return len(CJK_RE.findall(text))


def norm(text: str) -> str:
    """保留汉字/字母/数字，去掉空白与标点，用于重复与抄袭比对。"""
    return "".join(KEEP_RE.findall(text))


def to_num(tok: str):
    """阿拉伯数字或中文数字 → int；无法解析返回 None。"""
    tok = tok.strip()
    if not tok:
        return None
    if tok.isdigit():
        return int(tok)
    total, cur = 0, 0
    for ch in tok:
        if ch in CN_DIGITS:
            cur = CN_DIGITS[ch]
        elif ch in CN_UNITS:
            unit = CN_UNITS[ch]
            total += (cur or 1) * unit
            if unit >= 10000:
                total += 0
            cur = 0
        else:
            return None
    return total + cur


@dataclass
class Chapter:
    path: Path
    name: str
    text: str
    lines: list = field(repr=False)
    cjk: int = 0
    num: int | None = None
    heading: str = ""

    def line_of(self, offset: int) -> int:
        return self.text.count("\n", 0, max(0, offset)) + 1

    def snippet(self, offset: int, width: int = 46) -> str:
        ln = self.line_of(offset)
        raw = self.lines[ln - 1] if ln - 1 < len(self.lines) else ""
        return raw.strip()[:width]


def chapter_no(name: str):
    """从文件名解析章号：ch007 / 007_ / 第7章 均识别。"""
    m = re.search(r"(?:^|[^0-9])(?:ch|chapter|第)?0*(\d{1,5})(?=[^0-9]|$)", name, re.I)
    if not m:
        return None
    stem = Path(name).stem
    m2 = re.match(r"^(?:ch|chapter)?0*(\d{1,5})(?:_|$|\s)", stem, re.I)
    return int(m2.group(1)) if m2 else int(m.group(1))


def load_chapters(directory: Path, pattern: str = "*.md") -> list[Chapter]:
    out = []
    for f in sorted(directory.glob(pattern)):
        if f.name.startswith("."):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        heading = next((ln.strip() for ln in lines if ln.strip()), "")
        out.append(Chapter(path=f, name=f.name, text=text, lines=lines,
                           cjk=cjk_len(text), num=chapter_no(f.name), heading=heading))
    out.sort(key=lambda c: (c.num if c.num is not None else 10 ** 9, c.name))
    return out


def paragraphs(ch: Chapter):
    """按空行切段，返回 [(offset, text)]；跳过首个标题行。"""
    out = []
    pos = 0
    buf, start = [], 0
    for ln in ch.text.split("\n"):
        if not ln.strip():
            if buf:
                out.append((start, "\n".join(buf)))
                buf = []
        else:
            if not buf:
                start = pos
            buf.append(ln)
        pos += len(ln) + 1
    if buf:
        out.append((start, "\n".join(buf)))
    # 去掉首段标题（以 # 或「第x章/回」开头）
    if out and re.match(r"^\s*(#|第\s*[0-9零一二两三四五六七八九十百]+\s*[章回节])", out[0][1]):
        out = out[1:]
    return out


SENT_RE = re.compile(r"[^。！？!?…]+[。！？!?…]*")


def sentences(para: str):
    return [s.strip() for s in SENT_RE.findall(para) if s.strip()]


def finding(gate: str, ch: Chapter, offset: int, rule: str, detail: str,
            snippet: str | None = None) -> dict:
    return {
        "gate": gate,
        "file": ch.name,
        "line": ch.line_of(offset),
        "rule": rule,
        "detail": detail,
        "snippet": snippet if snippet is not None else ch.snippet(offset),
    }


def rate_per_1k(count: int, cjk: int) -> float:
    return round(count * 1000.0 / cjk, 3) if cjk else 0.0


def run(gate: str, defect: str, scan, add_args=None, argv=None) -> int:
    ap = argparse.ArgumentParser(description=f"{gate} · {defect}")
    ap.add_argument("--all", dest="directory", required=True)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--min-len", type=int, default=None, help="最小样本汉字数（默认不过滤）")
    if add_args:
        add_args(ap)
    args = ap.parse_args(argv)
    d = Path(args.directory)
    if not d.exists():
        print(f"错误: 目录不存在 {args.directory}")
        return 2
    chapters = load_chapters(d)
    if not chapters:
        print(f"错误: {d} 下无 .md 文件")
        return 2
    total_cjk = sum(c.cjk for c in chapters)
    findings = scan(chapters, args) or []
    findings = [f for f in findings if f]
    per_ch = {}
    for f in findings:
        per_ch[f["file"]] = per_ch.get(f["file"], 0) + 1
    hit_ratio = round(len(per_ch) / len(chapters), 4)
    payload = {
        "gate": gate, "defect": defect,
        "chapters": len(chapters), "cjk": total_cjk,
        "chapters_hit": len(per_ch), "hit_ratio": hit_ratio,
        "rate_per_1k": rate_per_1k(len(findings), total_cjk),
        "findings": findings,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if findings else 0

    print("=" * 72)
    print(f"{gate} · 缺陷：{defect}")
    print(f"{len(chapters)} 章 / {total_cjk} 汉字 / 命中 {len(per_ch)} 章 "
          f"({hit_ratio:.1%}) / {len(findings)} 处（{payload['rate_per_1k']} 处每千字）")
    print("=" * 72)
    if not findings:
        print("✅ 未检出该类缺陷")
        return 0
    for f in findings[:60]:
        print(f"❌ {f['file']}:{f['line']} [{f['rule']}] {f['detail']}")
        if f.get("snippet"):
            print(f"    …{f['snippet']}")
    if len(findings) > 60:
        print(f"…另有 {len(findings) - 60} 处")
    print("-" * 72)
    print(f"结果: FAIL —— {len(findings)} 处缺陷（须逐条人工复核后修改）")
    return 1


def main_guard(fn):
    try:
        sys.exit(fn())
    except BrokenPipeError:
        sys.exit(0)
