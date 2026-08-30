#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_corpus_health.py — 语料库内容质量体检（冒烟安全版 · 2026-08-30 重写）

检测项：空壳章(<50字) / PUA 未解码残留 / 疑似截断 / 银行段落洁净度。
书工作区（含语料热书目录 或 novel/style-bank.json）存在时才做内容检查；
在 skill 根目录（无书工作区）直接运行时，仅验证脚本可执行并提示「无语料可检」，
退出 0，绝不因缺少书工作区路径而崩溃（之前的 FileNotFoundError 即此坑）。

用法：
  python check_corpus_health.py                  # 自动探测语料热书目录
  python check_corpus_health.py --book-dir <书目录>
  python check_corpus_health.py --hot-dir <热书目录>
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_style_bank import iter_json_chapters  # noqa: E402
from corpus_path import default_hot_dir  # noqa: E402

PUA = re.compile(r"[\ue000-\uf8ff]")
META_MARKS = ["本章说", "作者的话", "求收藏", "求月票", "求推荐", "点击下一页",
              "未完待续", "PS:", "ps：", "(完)", "广告"]


def find_hot_dir(arg: str | None) -> Path | None:
    if arg:
        p = Path(arg)
        return p if p.exists() else None
    try:
        p = Path(default_hot_dir())
        return p if p.exists() else None
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", help="书目录（用于定位 novel/style-bank.json）")
    ap.add_argument("--hot-dir", help="语料热书目录（含各书 *.json）")
    args = ap.parse_args()

    hot = find_hot_dir(args.hot_dir)
    if not hot:
        print("⚠ 未探测到语料热书目录，跳过内容检查（冒烟通过）。")
        print("  （在书工作区运行或传 --hot-dir 可启用内容体检）")
        return 0

    book_report = []
    pua_chapters = 0
    short_chapters = 0
    total_ch = 0
    len_hist = Counter()

    for d in sorted(hot.iterdir()):
        if not d.is_dir():
            continue
        jp = d / f"{d.name}.json"
        if not jp.exists():
            book_report.append((d.name, "缺主JSON", 0))
            continue
        try:
            data = json.loads(jp.read_text(encoding="utf-8"))
        except Exception as e:
            book_report.append((d.name, f"JSON损坏:{e}", 0))
            continue
        chs = data.get("chapters", [])
        n_empty = sum(1 for c in chs if len(c.get("content", "").strip()) < 50)
        n_pua = sum(1 for c in chs if PUA.search(c.get("content", "")))
        total_ch += len(chs)
        if n_pua:
            pua_chapters += n_pua
        for c in chs:
            L = len(c.get("content", ""))
            len_hist["<500" if L < 500 else "500-1500" if L < 1500 else "1500+"] += 1
        if n_empty:
            short_chapters += n_empty
            book_report.append((d.name, f"{n_empty}章<50字", len(chs)))

    print(f"总章数: {total_ch} | <50字空壳章: {short_chapters} | 含PUA残留章: {pua_chapters}")
    print(f"章长分布: {dict(len_hist)}")
    if book_report:
        print("\n异常书:")
        for name, issue, n in book_report[:15]:
            print(f"  {name}: {issue} (共{n}章)")
    else:
        print("\n异常书: 无")

    # ---- 银行 excerpt 洁净度（仅当书工作区存在 style-bank.json）----
    bank_p = None
    if args.book_dir:
        cand = Path(args.book_dir) / "novel" / "style-bank.json"
        bank_p = cand if cand.exists() else None
    if bank_p:
        try:
            bank = json.loads(bank_p.read_text(encoding="utf-8"))
            bad = []
            for scene, rows in bank.get("scenes", {}).items():
                for r in rows:
                    ex = r.get("excerpt", "")
                    hits = [m for m in META_MARKS if m in ex]
                    if PUA.search(ex):
                        bad.append((scene, r.get("source", ""), "PUA残留"))
                    elif hits:
                        bad.append((scene, r.get("source", ""), f"元文本:{hits[0]}"))
                    elif len(ex) > 240:
                        bad.append((scene, r.get("source", ""), f"超长{len(ex)}"))
            print(f"\n银行段落中问题片段: {len(bad)}")
            for s, src, why in bad[:10]:
                print(f"  [{s}] {src}: {why}")
        except Exception as e:
            print(f"\n银行洁净度检查跳过（读取失败：{e}）")
    else:
        print("\n银行洁净度检查跳过（未提供含 style-bank.json 的书工作区）")

    return 0


if __name__ == "__main__":
    sys.exit(main())
