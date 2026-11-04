#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
measure_text_similarity.py — 两份文本/两本书的重合度评测（结构同构验收用）

口径（零第三方依赖）：
  1) 5-gram 重合率 = 新文本 5-gram 集合中出现在参照文本里的比例（containment）
  2) 最长公共子串（LCS）占比 = LCS 汉字长度 / 新文本汉字长度
  两项取最大值，作为"文本相似度"。默认 ≤10% 视为合格。

用法:
    python measure_text_similarity.py --a <原书目录|文件|json> --b <新书目录|文件|json> [--max 10] [--json]
    python measure_text_similarity.py A.md B.md            # 位置参数亦可
    python measure_text_similarity.py A.md B.md --window 20  # 只取前 N 章（目录模式）

路径支持:
    * 目录：合并其中 *.md（自动跳过 context-pack / 摘要 / 报告类文件）
    * 书目录：优先读章节 *.md；若无则读 *.json（需含 chapters[].content）
    * 单文件：.md / .txt / .json

退出码: 0 合格；1 超阈值；2 用法/路径错误。
"""

import argparse
import json
import re
import sys
from pathlib import Path

CJK_ALNUM = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")
SKIP_PREFIX = ("context-pack", "chapter-summaries", "run-log", "validation-report")
SKIP_PARTS = ("__pycache__",)

MIN_LEN = 5  # 5-gram


# ---------------------------------------------------------------- 读取

def _norm(text: str) -> str:
    """只保留汉字与字母数字，去空白与标点，统一小写。"""
    return "".join(CJK_ALNUM.findall(text)).lower()


def _from_json(p: Path) -> str:
    data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    if isinstance(data, dict) and isinstance(data.get("chapters"), list):
        return "\n".join(str(c.get("content", "")) for c in data["chapters"])
    if isinstance(data, list):
        return "\n".join(str(c.get("content", "")) if isinstance(c, dict) else str(c) for c in data)
    raise ValueError(f"{p} 里没有 chapters[].content")


def load_text(target: str, window: int | None = None) -> tuple[str, int]:
    p = Path(target)
    if not p.exists():
        raise FileNotFoundError(target)
    if p.is_file():
        if p.suffix.lower() == ".json":
            return _norm(_from_json(p)), 1
        return _norm(p.read_text(encoding="utf-8", errors="replace")), 1

    files = []
    for f in sorted(p.rglob("*")):
        if not f.is_file() or any(part in SKIP_PARTS for part in f.parts):
            continue
        if f.name.startswith(SKIP_PREFIX):
            continue
        if f.suffix.lower() in (".md", ".txt"):
            files.append(f)
    if window:
        files = files[:window]
    if files:
        return _norm("\n".join(f.read_text(encoding="utf-8", errors="replace") for f in files)), len(files)
    jsons = [f for f in sorted(p.glob("*.json")) if f.name != "meta.json"]
    if jsons:
        return _norm("\n".join(_from_json(f) for f in jsons)), len(jsons)
    raise FileNotFoundError(f"{p} 下没有可读的 .md/.txt/.json")


# ---------------------------------------------------------------- 指标

def ngrams(s: str, n: int = MIN_LEN) -> set[str]:
    if len(s) < n:
        return {s} if s else set()
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def five_gram(a: str, b: str) -> dict:
    ga, gb = ngrams(a), ngrams(b)
    if not gb:
        return {"containment": 0.0, "jaccard": 0.0, "tested_grams": 0}
    inter = len(ga & gb)
    return {
        "containment": round(inter / len(gb) * 100, 2),
        "jaccard": round(inter / len(ga | gb) * 100, 2),
        "tested_grams": len(gb),
        "overlap_grams": inter,
    }


class SuffixAutomaton:
    """后缀自动机：线性求最长公共子串（精确，无哈希碰撞）。"""

    __slots__ = ("nxt", "link", "length", "last")

    def __init__(self, s: str):
        self.nxt = [{}]
        self.link = [-1]
        self.length = [0]
        self.last = 0
        for ch in s:
            self._extend(ch)

    def _extend(self, ch: str):
        cur = len(self.nxt)
        self.nxt.append({})
        self.link.append(0)
        self.length.append(self.length[self.last] + 1)
        p = self.last
        while p != -1 and ch not in self.nxt[p]:
            self.nxt[p][ch] = cur
            p = self.link[p]
        if p == -1:
            self.link[cur] = 0
        else:
            q = self.nxt[p][ch]
            if self.length[p] + 1 == self.length[q]:
                self.link[cur] = q
            else:
                clone = len(self.nxt)
                self.nxt.append(dict(self.nxt[q]))
                self.link.append(self.link[q])
                self.length.append(self.length[p] + 1)
                while p != -1 and self.nxt[p].get(ch) == q:
                    self.nxt[p][ch] = clone
                    p = self.link[p]
                self.link[q] = self.link[cur] = clone
        self.last = cur

    def longest_common_substring(self, t: str) -> tuple[int, str]:
        v, l, best, end = 0, 0, 0, 0
        for i, ch in enumerate(t):
            while v and ch not in self.nxt[v]:
                v = self.link[v]
                l = self.length[v]
            if ch in self.nxt[v]:
                v = self.nxt[v][ch]
                l += 1
            else:
                v, l = 0, 0
            if l > best:
                best, end = l, i + 1
        return best, t[end - best:end]


def longest_common(a: str, b: str) -> dict:
    if not a or not b:
        return {"length": 0, "ratio": 0.0, "snippet": ""}
    sam = SuffixAutomaton(a)
    ln, snip = sam.longest_common_substring(b)
    return {
        "length": ln,
        "ratio": round(ln / len(b) * 100, 2) if b else 0.0,
        "snippet": snip,
    }


# ---------------------------------------------------------------- 主流程

def evaluate(a: str, b: str, window: int | None = None) -> dict:
    ta, na = load_text(a, window)
    tb, nb = load_text(b, window)
    if not ta or not tb:
        raise ValueError("输入文本为空")
    g = five_gram(ta, tb)
    lcs = longest_common(ta, tb)
    lcs["snippet"] = lcs["snippet"][:160]
    score = max(g["containment"], lcs["ratio"])
    return {
        "a": {"path": a, "chars": len(ta), "files": na},
        "b": {"path": b, "chars": len(tb), "files": nb},
        "five_gram": g,
        "lcs": lcs,
        "text_similarity": round(score, 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="两份文本/两本书的 5-gram 重合率与最长公共子串评测")
    ap.add_argument("pos_a", nargs="?", help="参照文本（原书）")
    ap.add_argument("pos_b", nargs="?", help="被测文本（新书）")
    ap.add_argument("--a", dest="opt_a", help="参照文本路径")
    ap.add_argument("--b", dest="opt_b", help="被测文本路径")
    ap.add_argument("--max", type=float, default=10.0, help="合格上限百分比，默认 10")
    ap.add_argument("--window", type=int, default=None, help="目录模式只取前 N 章")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    a = args.opt_a or args.pos_a
    b = args.opt_b or args.pos_b
    if not a or not b:
        ap.print_help()
        return 2
    try:
        res = evaluate(a, b, args.window)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误: {exc}")
        return 2

    res["threshold"] = args.max
    res["passed"] = res["text_similarity"] <= args.max
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"参照 A: {a}  ({res['a']['chars']} 字 / {res['a']['files']} 份)")
        print(f"被测 B: {b}  ({res['b']['chars']} 字 / {res['b']['files']} 份)")
        print(f"5-gram 重合率 : {res['five_gram']['containment']}%  "
              f"(Jaccard {res['five_gram']['jaccard']}%)")
        print(f"最长公共子串  : {res['lcs']['length']} 字 = {res['lcs']['ratio']}%")
        if res["lcs"]["snippet"] and res["lcs"]["length"] >= 20:
            print(f"最长重合片段  : {res['lcs']['snippet']}")
        print(f"文本相似度    : {res['text_similarity']}%（上限 {args.max}%）"
              f" -> {'PASS' if res['passed'] else 'FAIL'}")
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
