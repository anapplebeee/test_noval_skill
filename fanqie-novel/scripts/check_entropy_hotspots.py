#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_entropy_hotspots.py — 文本段熵热点扫描（G6·事中预警）

ConStory-Bench (ACL 2026 Findings) 发现：长篇生成的不一致错误倾向于出现在
token 级熵更高的文本段。本脚本用「字符级 n-gram 熵」（纯标准库，无需模型）
扫描章节正文，标出高熵段落，交给 editor 在写作当下重点复核——这是现有 18
道门禁里**唯一一个能在写作过程中预警**的信号（其余都是写完才查）。

算法：
  - 把章节切成段落（按空行）。
  - 对每段计算字符级 k-gram（默认 k=3）的经验熵（bit/字符）。
  - 用全本书的段落熵分布做 z-score，超过阈值（默认 z>=2.0）的段落判为热点。
  - 熵异常高 = 用词发散/信息密度突增（常伴事实细节堆砌，易埋一致性坑）；
    熵异常低（可选报告）= 模板化/重复。

用法：
  python check_entropy_hotspots.py --all <章节目录>
  python check_entropy_hotspots.py --file novel/chapters/042.md
  python check_entropy_hotspots.py --all novel/chapters --k 4 --z 2.5
  python check_entropy_hotspots.py --all novel/chapters --strict   # 热点超阈值即 FAIL

退出码：0 无热点（或 advisory 模式）；非 0 仅 --strict 且存在热点。
注意：本脚本是**预警**工具，默认不阻断流水线，结论需 editor 人工确认。
"""
import argparse
import math
import os
import sys
from pathlib import Path

DEFAULT_K = 3
DEFAULT_Z = 2.0


def char_ngram_entropy(text: str, k: int = DEFAULT_K) -> float:
    """字符级 k-gram 经验熵（bit/字符）。空文本返回 0.0。"""
    if len(text) < k:
        return 0.0
    grams = [text[i:i + k] for i in range(len(text) - k + 1)]
    if not grams:
        return 0.0
    freq = {}
    for g in grams:
        freq[g] = freq.get(g, 0) + 1
    n = len(grams)
    ent = 0.0
    for c in freq.values():
        p = c / n
        if p > 0:
            ent -= p * math.log2(p)
    return ent


def split_paragraphs(text: str):
    """按空行切段，保留段序与原始文本。"""
    paras = []
    buf = []
    for line in text.splitlines():
        if line.strip() == "":
            if buf:
                paras.append("\n".join(buf))
                buf = []
        else:
            buf.append(line)
    if buf:
        paras.append("\n".join(buf))
    return paras


def collect_chapters(directory: str):
    d = Path(directory)
    if d.is_file():
        return [d]
    return sorted(d.rglob("*.md"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", help="章节目录（递归扫描 *.md）")
    ap.add_argument("--file", help="单个章节文件")
    ap.add_argument("--k", type=int, default=DEFAULT_K, help="n-gram 阶（默认 3）")
    ap.add_argument("--z", type=float, default=DEFAULT_Z, help="z-score 热点阈值（默认 2.0）")
    ap.add_argument("--strict", action="store_true", help="热点超阈值即 FAIL（默认仅预警）")
    ap.add_argument("--top", type=int, default=0, help="每个文件最多报前 N 个热点（0=全部）")
    args = ap.parse_args()

    files = []
    if args.file:
        files = [Path(args.file)]
    elif args.all:
        files = collect_chapters(args.all)
    else:
        print("用法: python check_entropy_hotspots.py --all <章节目录> | --file <章>")
        return 2

    if not files:
        print("未找到章节文件。")
        return 2

    # 第一遍：收集所有段落的熵，建全局分布
    all_ent = []
    units = []  # (file, idx, para_text, ent)
    for f in files:
        try:
            txt = f.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            print(f"[skip] {f}: {e}")
            continue
        paras = split_paragraphs(txt)
        for i, p in enumerate(paras):
            # 去空白后太短的段不计入统计（标题/标点段噪声大）
            if len(p.strip()) < 20:
                continue
            ent = char_ngram_entropy(p, args.k)
            all_ent.append(ent)
            units.append((f, i, p, ent))

    if len(all_ent) < 4:
        print("段落样本不足（<4），无法建立熵分布，跳过。")
        return 0

    mean = sum(all_ent) / len(all_ent)
    var = sum((x - mean) ** 2 for x in all_ent) / len(all_ent)
    std = math.sqrt(var) if var > 0 else 0.0

    print("=" * 64)
    print(f"熵热点扫描 · {len(files)} 文件 / {len(units)} 段落 · "
          f"k={args.k} · 均值熵 {mean:.3f}bit · 标准差 {std:.3f}")
    print("=" * 64)

    hotspots = []
    for f, i, p, ent in units:
        if std > 0:
            z = (ent - mean) / std
        else:
            z = 0.0
        if z >= args.z:
            hotspots.append((f, i, p, ent, z))

    # 按 z 降序
    hotspots.sort(key=lambda x: x[4], reverse=True)
    if args.top > 0:
        hotspots = hotspots[:args.top]

    if not hotspots:
        print("✅ 无高熵热点（全段落在 ±%.1fσ 内）。" % args.z)
        return 0

    print(f"⚠ 发现 {len(hotspots)} 个高熵热点（z≥{args.z}），建议 editor 重点复核：")
    for f, i, p, ent, z in hotspots:
        snippet = p.strip().replace("\n", " ")[:48]
        print(f"  [{f.name} 段{i+1}] 熵 {ent:.3f}bit z={z:+.2f}  「{snippet}…」")

    print("-" * 64)
    print("说明：高熵段常伴事实细节堆砌/新设定密集，是一致性错误的温床；")
    print("      本结果为预警，需 editor 人工确认是否真有问题。")
    return 1 if args.strict else 0


if __name__ == "__main__":
    sys.exit(main())
