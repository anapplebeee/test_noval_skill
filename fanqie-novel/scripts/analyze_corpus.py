#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""analyze_corpus.py — 共享语料库覆盖度分析（规模/赛道/场景×文风格子/薄格诊断）

用法:
    python scripts/analyze_corpus.py                     # 分析 + 写 analysis/corpus-coverage.md
    python scripts/analyze_corpus.py --hot-dir corpus/fanqie-hot --no-report

输出:
    - 控制台摘要
    - analysis/corpus-coverage.md（--no-report 关闭落盘）
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

from build_style_bank import classify_track, iter_json_chapters  # noqa: E402
from corpus_path import default_hot_dir  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="语料库覆盖度分析")
    ap.add_argument("--hot-dir", default=default_hot_dir())
    ap.add_argument("--bank", default=None, help="style-bank.json（默认 novel/style-bank.json）")
    ap.add_argument("--report", default=str(ROOT / "analysis" / "corpus-coverage.md"))
    ap.add_argument("--no-report", action="store_true")
    args = ap.parse_args()

    hot = Path(args.hot_dir)
    bank_path = Path(args.bank) if args.bank else ROOT / "novel" / "style-bank.json"

    # ---- 语料库侧 ----
    n_books = n_ch = n_valid_ch = 0
    total_chars = 0
    book_tracks = {}
    for d in sorted(hot.iterdir()):
        if not d.is_dir():
            continue
        meta = d / "meta.json"
        sample = []
        main_json = d / f"{d.name}.json"
        if main_json.exists():
            try:
                data = json.loads(main_json.read_text(encoding="utf-8"))
                chs = data.get("chapters", [])
                n_books += 1
                n_ch += len(chs)
                # 有效章口径：番茄免费模式会把整章拆成 30-50 字微段 chapterItemId，
                # <500 字碎片无法成块进银行，统计上单列
                n_valid_ch += sum(1 for c in chs if len(c.get("content", "")) >= 500)
                total_chars += sum(len(c.get("content", "")) for c in chs)
                sample = [c.get("content", "")[:1500] for c in chs[:12]]
            except Exception:
                pass
        if sample:
            book_tracks[d.name] = classify_track(d.name + "\n" + "".join(sample))

    track_stat = Counter(book_tracks.values())

    # ---- 银行侧 ----
    bank = json.loads(bank_path.read_text(encoding="utf-8"))
    cells = defaultdict(int)
    tone_stat = Counter()
    track_stat_bank = Counter()
    src_stat = Counter()
    n_entries = 0
    for scene, rows in bank.get("scenes", {}).items():
        for r in rows:
            n_entries += 1
            tone = r.get("tone", "通用")
            track = r.get("track", "通用")
            tone_stat[tone] += 1
            track_stat_bank[track] += 1
            cells[(scene, tone)] += 1
            src_stat[r.get("source", "?").split("·")[0]] += 1
    tones = sorted(tone_stat)
    scenes = sorted(bank.get("scenes", {}))

    # 薄格诊断
    thin_cells = [(s, t, c) for (s, t), c in sorted(cells.items()) if c < 3]
    empty_cells = []
    active_tones = [t for t in tones if t != "通用"]
    for t in active_tones:
        for s in scenes:
            if cells.get((s, t), 0) == 0:
                empty_cells.append((s, t))

    top_src = src_stat.most_common(5)
    conc = sum(c for _, c in top_src) / max(n_entries, 1)

    lines = []
    lines.append("# 语料库覆盖度分析\n")
    lines.append(f"> 生成：scripts/analyze_corpus.py · 语料 {args.hot_dir}\n")
    lines.append("## 一、语料库规模\n")
    lines.append(f"- 在榜书：**{n_books} 本**；章节 JSON 累计 {n_ch} 章"
                 f"（其中完整章 **{n_valid_ch}**，余为番茄免费模式微段碎片，不进银行）；"
                 f"正文约 **{total_chars / 10000:.0f} 万字**\n")
    lines.append(f"- 范文银行：{n_entries} 条（{len(scenes)} 场景 × {len(tones)} 文风）\n")
    lines.append("\n## 二、赛道分布（按书）\n")
    for t, c in track_stat.most_common():
        bar = "#" * max(1, c // 2)
        lines.append(f"- {t}：{c} 本 {bar}")
    lines.append("\n## 三、文风格子（银行条目按调性）\n")
    for t, c in tone_stat.most_common():
        lines.append(f"- {t}：{c} 条")
    lines.append("\n## 四、场景 × 文风矩阵\n")
    header = "| 场景 | " + " | ".join(tones) + " |"
    sep = "|" + "---|" * (len(tones) + 1)
    lines += [header, sep]
    for s in scenes:
        row = [str(cells.get((s, t), 0)) if cells.get((s, t)) else "·" for t in tones]
        lines.append(f"| {s} | " + " | ".join(row) + " |")
    lines.append("\n## 五、薄格与空格诊断\n")
    lines.append(f"- 空格（活跃文风 × 场景 无备选）：**{len(empty_cells)} 格**"
                 + ("：" + "、".join(f"{t}×{s}" for s, t in empty_cells[:12]) if empty_cells else ""))
    lines.append(f"- 薄格（<3 条）：{len(thin_cells)} 格")
    lines.append(f"- 来源集中度：Top5 书占 {conc * 100:.0f}%（>40% 需警惕单一热书腔）\n")
    lines.append("## 六、优化建议\n")
    recs = []
    if len(active_tones) < 4 or min(tone_stat[t] for t in active_tones) < 10:
        weak = [t for t in active_tones if tone_stat[t] < 10]
        recs.append(f"补抓幽默/温情向在榜书扩充文风格子（当前薄弱：{'、'.join(weak) or '无'}）——幽默章 few-shot 备选不足")
    if empty_cells:
        recs.append(f"空格优先：{len(empty_cells)} 个「文风×场景」格无备选，注入时该调性会退化为跨场景取段")
    if conc > 0.4:
        recs.append("来源集中度偏高：提高 --per-scene 或补充新书稀释单一书占比")
    if not recs:
        recs.append("各维度健康；维持增量换血节奏（每次榜单换血补 8-10 本）")
    for r in recs:
        lines.append(f"- {r}")

    text = "\n".join(lines) + "\n"
    print(text)
    if not args.no_report:
        Path(args.report).parent.mkdir(exist_ok=True)
        Path(args.report).write_text(text, encoding="utf-8")
        print(f"-- 报告已写入 {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
