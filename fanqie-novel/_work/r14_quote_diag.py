#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
from pathlib import Path
ROOT = Path(r"X:\doc\fanqie-novel")
sys.path.insert(0, str(ROOT / "scripts"))
import defect_core as dc
import check_quote_balance as Q

HOT = Path(r"X:\doc\fanqie-hot")
BOOKS = ["七楼的灯", "序列公路求生：我在末日升级物资", "封印天尊", "开局被甩，我转身成为亿万富翁",
         "海棠宫阙", "NBA：神级徽章，我投篮就变强", "穿越五零国家送我去留学", "都市读心神尊"]

for b in BOOKS:
    for f in sorted((HOT / b).glob("*.md"))[:12]:
        t = f.read_text(encoding="utf-8", errors="replace")
        ch = dc.Chapter(path=f, name=f.name, text=t, lines=t.splitlines(), cjk=dc.cjk_len(t),
                        num=dc.chapter_no(f.name), heading="")
        fs = Q.scan([ch], None)
        if fs:
            print(f"\n### {b}/{f.name} cjk={ch.cjk}")
            for x in fs:
                print("   ", x["detail"], "line", x["line"])
                para = [p for off, p in dc.paragraphs(ch) if off <= ch.text.find("\n" * 0)]
                print("    snippet:", x["snippet"][:60])
