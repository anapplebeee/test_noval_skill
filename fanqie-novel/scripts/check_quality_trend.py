#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_quality_trend.py — 质量趋势（G4·从「过/不过」到「趋势」）

原有 18 道门禁全是二值门，能答「这章过不过」，答不了「这本书在变好还是变坏」。
借 ConStory-Bench (ACL 2026) 的 CED 口径（Consistency Error Density，每 10K
字错误数），统计每章告警密度并输出：
  - 滚动趋势：近 10 章 CED vs 前 10 章 CED
  - 中段专项：第 30–70 章区间单独统计（ConStory-Bench 证明中段是错误高发区）

输入：check_all --json 的历史记录目录（每章一次，命名 audit-chNNN.json）。
      book 级脚本（build_book_audit.py）应把每次全量门禁结果落盘到此目录。
      无历史时仅打印指引，不阻断。

用法：
  python check_quality_trend.py --history novel/audit-history
  python check_quality_trend.py --history novel/audit-history --strict

退出码：0 常态（趋势告警仅为提示）；--strict 且趋势显著恶化时非 0。
"""
import argparse
import json
import sys
from pathlib import Path


def load_history(hist_dir: Path):
    recs = []
    for jf in sorted(hist_dir.glob("audit-ch*.json")):
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        # 章号：从文件名提取数字
        m = __import__("re").search(r"ch(\d+)", jf.name)
        ch = int(m.group(1)) if m else len(recs) + 1
        warns = sum(r.get("warnings", 0) for r in data.get("results", []))
        recs.append({"ch": ch, "warns": warns})
    recs.sort(key=lambda x: x["ch"])
    return recs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--history", required=True, help="check_all --json 历史目录")
    ap.add_argument("--strict", action="store_true", help="趋势显著恶化才 FAIL")
    args = ap.parse_args()

    hist = Path(args.history)
    if not hist.exists():
        print(f"错误: 历史目录不存在 {hist}")
        return 2

    recs = load_history(hist)
    print("=" * 64)
    print(f"质量趋势（G4·CED）· 历史 {len(recs)} 章 · 目录 {hist}")
    print("=" * 64)

    if len(recs) < 4:
        print("⚠ 历史样本不足（<4 章），无法计算趋势。")
        print("  建议：build_book_audit.py 每次全量门禁后把 check_all --json 落盘到")
        print("        novel/audit-history/audit-chNNN.json，累积后即可看趋势。")
        return 0

    # CED 用告警数近似（无字数时退化为告警计数；有字数可除以千字）
    def ced(window):
        if not window:
            return 0.0
        return sum(r["warns"] for r in window) / len(window)

    n = len(recs)
    recent = recs[-10:]
    prev = recs[max(0, n - 20):-10] if n >= 20 else recs[:max(1, n - 10)]
    mid = [r for r in recs if 30 <= r["ch"] <= 70]

    ced_recent = ced(recent)
    ced_prev = ced(prev)
    ced_mid = ced(mid) if mid else 0.0

    delta = ced_recent - ced_prev
    trend = "改善 ▼" if delta < -0.05 else ("恶化 ▲" if delta > 0.05 else "持平 —")

    print(f"  近 10 章平均告警/章 : {ced_recent:.2f}  ({trend}，较前期 {ced_prev:.2f})")
    print(f"  前 10 章平均告警/章 : {ced_prev:.2f}")
    if mid:
        print(f"  中段(30–70章)平均   : {ced_mid:.2f}  （ConStory-Bench：中段高发区）")
    else:
        print(f"  中段(30–70章)       : 本书未到中段区间")

    # 单章最差 Top3
    worst = sorted(recs, key=lambda x: x["warns"], reverse=True)[:3]
    if worst and worst[0]["warns"] > 0:
        print("  最差章节 Top3:")
        for r in worst:
            print(f"    ch{r['ch']:<4} 告警 {r['warns']}")

    print("-" * 64)
    if delta > 0.05:
        print("⚠ 趋势恶化：近 10 章告警密度高于前期，建议 editor 介入排查。")
        return 1 if args.strict else 0
    print("✅ 趋势平稳或改善。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
