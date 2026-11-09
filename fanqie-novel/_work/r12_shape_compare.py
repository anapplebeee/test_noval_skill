#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二轮：重写 3 章 vs 热书的文本层形态对比（只管形态，不评分）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"X:\doc\fanqie-novel\_work")))
sys.path.insert(0, str(Path(r"X:\doc\fanqie-novel\scripts")))
import r12_prose_ablation as A  # noqa: E402
import style_profiles as SP  # noqa: E402

NEW = Path(r"X:\doc\fanqie-novel\_validation_fantasy\chapters_round12")
OLD = Path(r"X:\doc\fanqie-novel\_validation_fantasy\chapters")

th = SP.load_profile("narrative-driven")
rows = []
groups = [
    ("重写3章(第十二轮)", [(p.name, p.read_text(encoding="utf-8")) for p in sorted(NEW.glob("*.md"))]),
    ("原成书3章", [(p.name, p.read_text(encoding="utf-8")) for p in sorted(OLD.glob("*.md")) if p.name in ("ch001.md", "ch003.md", "ch008.md")]),
    ("七楼的灯", A.load_book(A.CORPUS / "七楼的灯")),
    ("序列公路求生", A.load_book(A.CORPUS / "序列公路求生：我在末日升级物资")),
    ("脑内特搜组", A.load_book(A.CORPUS / "脑内特搜组")),
    ("悬案大用2", A.load_book(A.CORPUS / "悬案大用2")),
]
for name, texts in groups:
    e = A.eval_sample(texts, th)["means"]
    rows.append((name, e))

print(f"{'样本':<16}{'句均':>7}{'P25':>7}{'P50':>7}{'P75':>7}{'P90':>7}{'≥28%':>7}{'段均':>7}{'短段%':>7}{'长段%':>7}{'比喻':>7}")
for name, m in rows:
    print(f"{name:<16}{m['avg_sentence']:>7}{m['p25']:>7}{m['p50']:>7}{m['p75']:>7}{m['p90']:>7}"
          f"{m['share_ge28']:>7}{m['avg_para']:>7}{m['short_para_share']:>7}{m['long_para_share']:>7}{m['metaphor_density']:>7}")
