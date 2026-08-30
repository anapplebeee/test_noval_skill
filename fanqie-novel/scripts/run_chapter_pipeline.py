#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_chapter_pipeline.py — 写一章的机器侧流水线一键化（gap-audit 路线图 #13）

把「写一章」从 N 条命令收敛为 1 条：串联机器侧环节，模型写作本身留作外部步骤
（本脚本只调脚本，不调模型）。

链路：
  build_context_pack → [模型写作·外部] → check_all(18门) → 熵热点(G6)
  → AI参与度(G5) → 质量趋势(G4) → 统一报告

用法：
  python run_chapter_pipeline.py --book-dir <书目录> --chapter 42
  python run_chapter_pipeline.py --book-dir <书目录> --chapter 42 --skip-build

说明：
  - 模型写作（novelist 产出正文）由外部完成；本脚本在写作前后串起校验与采集。
  - 熵热点 / 质量趋势 为**预警**，默认不阻断；check_all 与 AI参与度 为硬闸。
  - 退出码：check_all 或 AI参与度 FAIL 时非 0；其余仅提示。
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent


def run(script: str, args: list, book_dir=None) -> dict:
    cmd = [sys.executable, str(SCRIPTS_DIR / script)] + args
    env = os.environ.copy()
    if book_dir:
        env["FANQIE_BOOK_DIR"] = str(book_dir)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", env=env)
        out = (proc.stdout or "") + (proc.stderr or "")
        return {"script": script, "rc": proc.returncode,
                "ok": proc.returncode == 0, "tail": out.strip().splitlines()[-4:]}
    except OSError as e:
        return {"script": script, "rc": -1, "ok": False, "tail": [f"无法运行: {e}"]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", required=True, help="书目录（含 novel/）")
    ap.add_argument("--chapter", type=int, required=True, help="章节号")
    ap.add_argument("--skip-build", action="store_true", help="跳过 build_context_pack")
    ap.add_argument("--history-dir", default=None, help="check_all --json 历史目录（质量趋势用）")
    args = ap.parse_args()

    bd = Path(args.book_dir)
    chapters_dir = bd / "novel" / "chapters"
    if not chapters_dir.exists():
        chapters_dir = bd / "chapters"
    if not chapters_dir.exists():
        print(f"错误: 找不到章节目录（试过 {bd/'novel'/'chapters'} 与 {bd/'chapters'}）")
        return 2

    print("=" * 64)
    print(f"章节流水线 · 书 {bd} · ch{args.chapter:03d}")
    print("=" * 64)

    results = []

    # 1. 上下文包（写作前）
    if not args.skip_build:
        print("\n[1] build_context_pack")
        r = run("build_context_pack.py", ["--chapter", str(args.chapter)])
        results.append(r)
        print(f"    {'✅' if r['ok'] else '⚠'} {r['script']} (rc={r['rc']})")

    # 2. 模型写作（外部）
    print("\n[2] 模型写作（外部步骤）")
    print(f"    → novelist 基于上方 context-pack 产出 ch{args.chapter:03d}.md")
    print(f"    → 完成后运行 apply_chapter_diff.py 时自动采集 AI 参与度")

    # 3. check_all 18 门（硬闸）
    print("\n[3] check_all 聚合预检（硬闸）")
    r = run("check_all.py", ["--all", str(chapters_dir), "--book-dir", str(bd)])
    results.append(r)
    print(f"    {'✅ 全绿' if r['ok'] else '❌ 存在 FAIL'} {r['script']} (rc={r['rc']})")
    for ln in r["tail"]:
        print(f"      {ln}")

    # 4. 熵热点（预警）
    print("\n[4] 熵热点扫描（G6·预警）")
    r = run("check_entropy_hotspots.py", ["--all", str(chapters_dir)])
    results.append(r)
    print(f"    {'✅' if r['ok'] else '⚠ 见热点'} {r['script']} (rc={r['rc']})")

    # 5. AI 参与度（硬闸·提交前）
    print("\n[5] AI 参与度合规（G5）")
    r = run("check_ai_disclosure.py", ["--book-dir", str(bd)])
    results.append(r)
    print(f"    {'✅' if r['ok'] else '❌ 缺失声明'} {r['script']} (rc={r['rc']})")
    for ln in r["tail"]:
        print(f"      {ln}")

    # 6. 质量趋势（预警）
    hist = args.history_dir or (bd / "novel" / "audit-history")
    if Path(hist).exists():
        print("\n[6] 质量趋势（G4·CED）")
        r = run("check_quality_trend.py", ["--history", str(hist)])
        results.append(r)
        print(f"    {'✅' if r['ok'] else '⚠ 趋势'} {r['script']} (rc={r['rc']})")
    else:
        print("\n[6] 质量趋势（G4）：未找到历史目录，跳过（build_book_audit 落盘后可用）")

    print("\n" + "=" * 64)
    hard_fail = [r for r in results if not r["ok"] and r["script"] in
                 ("check_all.py", "check_ai_disclosure.py")]
    if hard_fail:
        print("❌ 硬闸未过（check_all / AI参与度），须修复后重跑。")
        return 1
    print("✅ 硬闸通过；熵热点/质量趋势为预警项，请 editor 人工确认。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
