#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_knowledge_boundary.py — 认知边界反向检查（v4 问题#1 · P2-3）

背景：ch002 苏晚追问「你怎么知道抢黄灯」正是认知越权风险的活例——目前只靠
角色自觉与 editor 五链人工审计。本脚本把「谁知道什么」结构化后做机器兜底。

数据源（state/characters.json 每个角色新增可选字段）：
  "knowledge": [ { "fact": "...", "since_chapter": N, "source": "..." } ]

检查项：
  A. schema 合法 —— knowledge 条目必须有 fact + since_chapter(int)。
  B. 时间合法 —— since_chapter ≤ updated_chapter；章号倒挂 FAIL。
  C. 跨角色越权 —— 角色甲 knowledge 的某条 fact 与角色乙 secrets_known/
     knowledge 的某条内容高度重叠（二元组重合率 ≥0.5），而甲的对应登记
     since_chapter 晚于乙 → 不算违规（学习晚于知情是正常的）。
     真正拦截的是：**甲引用了乙的秘密，但甲从未登记过该知识** →
     仅当正文中出现该秘密的核心词且说话者非持有人时 WARN 提示人工复核
     （正文级语义判断仍归 editor 五链，本工具做台账级一致性）。
  D. 秘密-知情对照表输出 —— 供作者快速审阅「谁知道什么」。

用法:
    python scripts/check_knowledge_boundary.py --book-dir novel-bz

退出码：0 全过 / 1 存在 FAIL / 2 参数错误。
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent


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


def bigrams(s):
    if not isinstance(s, str):
        try:
            s = json.dumps(s, ensure_ascii=False)
        except (TypeError, ValueError):
            s = str(s)
    s = re.sub(r"[^\u4e00-\u9fff]", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else ({s} if s else set())


def overlap(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def main() -> int:
    ap = argparse.ArgumentParser(description="认知边界反向检查")
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()
    book = resolve_book(args.book_dir)
    state_path = book / "state" / "characters.json"

    fails, warns = [], []
    if not state_path.exists():
        print("⏭ 知情边界状态机文件不存在——本项未检查，不计通过（阶段 7 建档后启用）")
        return 3
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"❌ 解析失败: {e}")
        return 1
    chars = data.get("characters") or {}
    updated = data.get("updated_chapter", 0)

    print("=" * 64)
    print(f"check_knowledge_boundary · {book.name} · updated_chapter={updated} · 角色 {len(chars)}")
    print("=" * 64)

    # 收集所有知识/秘密条目
    ledger = {}   # (role, kind, idx) -> {"fact","since"}
    has_knowledge = False
    for name, c in chars.items():
        if not isinstance(c, dict):
            continue
        for kind in ("knowledge", "secrets_known"):
            for i, e in enumerate(c.get(kind) or []):
                if isinstance(e, dict):
                    fact = e.get("fact") or e.get("secret") or e.get("value") or ""
                    sc = e.get("since_chapter")
                else:
                    fact, sc = e, None
                if isinstance(fact, dict):
                    sc = fact.get("since_chapter", sc)
                    fact = fact.get("fact") or json.dumps(fact, ensure_ascii=False)
                ledger[(name, kind, i)] = {"fact": str(fact), "since": sc}
                if kind == "knowledge":
                    has_knowledge = True
                    # A/B. schema 与时间合法性
                    if not fact:
                        fails.append(f"[{name}] knowledge[{i}] 缺 fact")
                    if not isinstance(sc, int) or sc < 1:
                        fails.append(f"[{name}] knowledge[{i}] since_chapter 非法: {sc!r}")
                    elif sc > max(updated, 1) and updated > 0:
                        fails.append(f"[{name}] knowledge[{i}] since_chapter={sc} "
                                     f"超过 updated_chapter={updated}（未来知识）")

    # C. 跨角色越权（台账级）：甲 knowledge ≈ 乙秘密 且 甲登记缺失 → 结构上不可能
    #    （缺登记即不存在），因此本项转为：**同一事实被两人登记但来源矛盾**检测——
    #    若甲 knowledge.fact 与乙 secrets_known 高度重叠且甲.since < 乙.since，
    #    说明甲比秘密持有人更早知道 → FAIL。
    entries = [(k, v) for k, v in ledger.items()]
    checked = 0
    for (na, ka, ia), va in entries:
        ba = bigrams(va["fact"])
        if not ba:
            continue
        for (nb, kb, ib), vb in entries:
            if nb == na or kb != "secrets_known":
                continue
            bb = bigrams(vb["fact"])
            if overlap(ba, bb) >= 0.5 and isinstance(va["since"], int) and isinstance(vb["since"], int):
                checked += 1
                if va["since"] < vb["since"]:
                    fails.append(f"越权时序：[{na}] 于 ch{va['since']} 已知悉与 [{nb}] 秘密"
                                 f"高度重叠的事实，但 [{nb}] 直到 ch{vb['since']} 才登记——"
                                 f"谁先知道的？核对后修正 since_chapter 或补来源")

    # D. 秘密-知情对照表
    print("\n── 谁·知道什么 ──")
    by_char = defaultdict(list)
    for (name, kind, i), v in ledger.items():
        tag = "秘" if kind == "secrets_known" else "知"
        by_char[name].append(f"[{tag} ch{v.get('since', '?')}] {(v['fact'] or '')[:28]}…")
    for name in sorted(by_char):
        for line in by_char[name]:
            print(f"  {name:<6}{line}")

    print("-" * 64)
    if not has_knowledge:
        print("提示：尚无 knowledge[] 登记——本工具已就绪，写稿 diff 中按"
              '{"field":"knowledge.add","value":{"fact":"…","since_chapter":N}} 格式追加')
    if fails:
        for f in fails:
            print(f"❌ {f}")
        print(f"结果: FAIL —— {len(fails)} 失败 / 越权比对 {checked} 组")
        return 1
    print(f"结果: PASS —— 越权比对 {checked} 组，无时序矛盾"
          + (f"；{len(warns)} 提示" if warns else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
