#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""热书之间的自然重合分布：用于给抄袭阈值找实测依据（只输出数值，不落原文）。"""
import json
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(r"X:\doc\fanqie-novel")
HOT = Path(r"X:\doc\fanqie-hot")
sys.path.insert(0, str(ROOT / "scripts"))
import defect_core as dc  # noqa: E402
import check_plagiarism as P  # noqa: E402

OWN = ["七楼的灯", "序列公路求生：我在末日升级物资", "封印天尊", "开局被甩，我转身成为亿万富翁",
       "海棠宫阙", "NBA：神级徽章，我投篮就变强", "穿越五零国家送我去留学", "都市读心神尊"]
REFS = ["脑内特搜组", "悬案大用2", "万古长生诀", "凤舞九阙：海王直播进行时", "代号影刺", "沧溟战记"]


def load(book, k):
    return [(f.name, f.read_text(encoding="utf-8", errors="replace"))
            for f in sorted((HOT / book).glob("*.md"))[:k]]


rows = []
for b in OWN:
    for name, text in load(b, 3):
        cur = P._shingles(text)
        ncur = dc.norm(text)
        for rb in REFS:
            for rn, rt in load(rb, 5):
                sh = P._shingles(rt)
                hit = len(cur & sh)
                if not hit:
                    continue
                contain = hit / len(cur)
                m = SequenceMatcher(None, ncur, dc.norm(rt), autojunk=False).find_longest_match(
                    0, len(ncur), 0, len(dc.norm(rt)))
                rows.append({"own": b, "ref": rb, "contain": round(contain, 4), "lcs": m.size})

contain = sorted(r["contain"] for r in rows)
lcs = sorted(r["lcs"] for r in rows)


def q(a, p):
    return a[min(len(a) - 1, int(len(a) * p))]


print(json.dumps({
    "pairs_with_any_10gram_overlap": len(rows),
    "contain": {"max": max(contain), "p99": q(contain, 0.99), "p95": q(contain, 0.95),
                "p50": q(contain, 0.5)},
    "lcs": {"max": max(lcs), "p99": q(lcs, 0.99), "p95": q(lcs, 0.95), "p50": q(lcs, 0.5)},
    "over_lcs_100": sum(1 for r in rows if r["lcs"] >= 100),
    "over_contain_006": sum(1 for r in rows if r["contain"] >= 0.06),
    "top": sorted(rows, key=lambda r: -r["lcs"])[:5],
}, ensure_ascii=False, indent=2))
