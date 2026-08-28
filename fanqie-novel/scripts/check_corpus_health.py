# -*- coding: utf-8 -*-
"""语料库内容质量体检：空章/短章/PUA未解码残留/疑似截断/银行段落洁净度"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_style_bank import iter_json_chapters  # noqa: E402
from corpus_path import default_hot_dir  # noqa: E402

HOT = Path(default_hot_dir())
PUA = re.compile(r"[\ue000-\uf8ff]")
META_MARKS = ["本章说", "作者的话", "求收藏", "求月票", "求推荐", "点击下一页",
              "未完待续", "PS:", "ps：", "(完)", "广告"]

book_report = []
pua_chapters = 0
short_chapters = 0
total_ch = 0
len_hist = Counter()

for d in sorted(HOT.iterdir()):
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

# ---- 银行 excerpt 洁净度 ----
bank = json.loads((Path("novel") / "style-bank.json").read_text(encoding="utf-8"))
bad = []
for scene, rows in bank["scenes"].items():
    for r in rows:
        ex = r["excerpt"]
        hits = [m for m in META_MARKS if m in ex]
        if PUA.search(ex):
            bad.append((scene, r["source"], "PUA残留"))
        elif hits:
            bad.append((scene, r["source"], f"元文本:{hits[0]}"))
        elif len(ex) > 240:
            bad.append((scene, r["source"], f"超长{len(ex)}"))
print(f"\n银行 112 条中问题段落: {len(bad)}")
for s, src, why in bad[:10]:
    print(f"  [{s}] {src}: {why}")
