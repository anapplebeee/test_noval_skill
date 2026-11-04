#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_foreshadow_deps.py — 伏笔依赖图校验（v4 问题#4：伏笔无依赖图）

数据源：novel-bz/settings/foreshadow-deps.json（deps: {伏笔ID: [前置ID,...]}）
校验规则：
  A. 引用完整 —— deps 中出现未登记的伏笔 ID → FAIL。
  B. 循环依赖 —— 依赖图存在环 → FAIL（拓扑排序不可能）。
  C. 时序矛盾 —— 前置伏笔的回收窗口结束章 ≤ 本项埋设章 → FAIL
                  （前置必须先回收或仍在开放，不能「先还债再借钱」）。
  D. 同卷拓扑提示 —— 前置仍开放且其窗口晚于本项窗口 → WARN
                  （回收顺序应与依赖方向一致，先因后果）。

用法:
    python scripts/check_foreshadow_deps.py --book-dir novel-bz

退出码：0 全过（可含 WARN）/ 1 存在 FAIL / 2 参数错误。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

fails = []
warns = []


def fail(m):
    fails.append(m)
    print(f"❌ {m}")


def warn(m):
    warns.append(m)
    print(f"⚠ {m}")


def resolve_book(v):
    if v:
        return Path(v)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    return ROOT / "novel"


def parse_foreshadow(book: Path):
    """→ {ID: {"embed": int, "win_end": int|None, "status": str}}"""
    path = book / "foreshadowing.md"
    out = {}
    if not path.exists():
        return out
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.strip()
        if not re.match(r"^\|\s*F-\d+", s):
            continue
        cols = [c.strip() for c in s.strip("|").split("|")]
        if len(cols) < 5:
            continue
        fid, embed_s, win_s, status = cols[0], cols[2], cols[3], cols[4]
        try:
            embed = int(re.search(r"\d+", embed_s).group())
        except AttributeError:
            continue
        mw = re.match(r"(?:Ch|ch)?0*(\d+)\s*[-—~]\s*(?:Ch|ch)?0*(\d+)", win_s)
        if mw:
            win_end = int(mw.group(2))
        else:
            mn = re.search(r"(\d+)", win_s)
            win_end = embed + int(mn.group(1)) if mn else None
        out[fid] = {"embed": embed, "win_end": win_end,
                    "open": "开" in status or "推" in status}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="伏笔依赖图校验")
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()
    book = resolve_book(args.book_dir)

    dep_path = book / "settings" / "foreshadow-deps.json"
    if not dep_path.exists():
        print(f"⏭ {dep_path} 不存在——伏笔依赖图未建立，本项未检查，不计通过")
        return 3
    try:
        deps = json.loads(dep_path.read_text(encoding="utf-8")).get("deps") or {}
    except (json.JSONDecodeError, OSError) as e:
        fail(f"依赖文件解析失败: {e}")
        return _exit()

    table = parse_foreshadow(book)
    print("=" * 60)
    print(f"check_foreshadow_deps · 依赖条目 {len(deps)} · 台账伏笔 {len(table)}")
    print("=" * 60)

    # A. 引用完整
    edges = {}
    for fid, pres in deps.items():
        if fid not in table:
            fail(f"{fid} 在依赖图中但不在台账")
            continue
        ok_pres = []
        for pre in pres:
            if pre not in table:
                fail(f"{fid} 依赖的 {pre} 未在台账登记")
            else:
                ok_pres.append(pre)
        edges[fid] = ok_pres

    # B. 循环依赖（DFS 找环）
    color = {}

    def dfs(node, stack):
        color[node] = 1
        for nxt in edges.get(node, []):
            if color.get(nxt) == 1:
                fail(f"循环依赖：{' → '.join(stack + [node, nxt])}")
            elif color.get(nxt, 0) == 0:
                dfs(nxt, stack + [node])
        color[node] = 2

    for n in list(edges):
        if color.get(n, 0) == 0:
            dfs(n, [])

    # C/D. 时序矛盾与顺序提示
    for fid, pres in edges.items():
        me = table[fid]
        for pre in pres:
            p = table[pre]
            if p["win_end"] is not None and p["win_end"] <= me["embed"]:
                fail(f"时序矛盾：前置 {pre} 回收窗口止于第 {p['win_end']} 章，"
                     f"不晚于 {fid} 埋设章({me['embed']})——先还债再借钱")
            elif p.get("open") and p["win_end"] is not None and me["win_end"] is not None \
                    and p["win_end"] > me["win_end"]:
                warn(f"回收顺序提示：{fid}(窗止{me['win_end']}) 早于前置 {pre}"
                     f"(窗止{p['win_end']})——先收果后收因，确认是否有意为之")

    if not fails and deps:
        ok = "✅"
        print(f"✅ 依赖图 {len(deps)} 条全部通过：引用完整 / 无环 / 时序一致")

    def _exit():
        print("-" * 60)
        if fails:
            print(f"结果: FAIL —— {len(fails)} 失败 / {len(warns)} 提示")
            return 1
        print(f"结果: PASS" + (f"（{len(warns)} 提示）" if warns else ""))
        return 0
    return _exit()


if __name__ == "__main__":
    sys.exit(main())
