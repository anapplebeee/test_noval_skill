import sys
from pathlib import Path
sys.path.insert(0, r"X:\doc\fanqie-novel\scripts")
import check_chapter_quality as Q

HOT = [
    ("七楼的灯", r"X:\doc\fanqie-novel-corpus\fanqie-hot\七楼的灯"),
    ("序列", r"X:\doc\fanqie-novel-corpus\fanqie-hot\序列公路求生：我在末日升级物资"),
    ("脑内", r"X:\doc\fanqie-novel-corpus\fanqie-hot\脑内特搜组"),
    ("悬案", r"X:\doc\fanqie-novel-corpus\fanqie-hot\悬案大用2"),
    ("开局", r"X:\doc\fanqie-novel-corpus\fanqie-hot\开局被甩，我转身成为亿万富翁"),
]
words = ["广告", "链接", "活埋", "炸弹", "网址", "官网"]
for name, p in HOT:
    txt = "".join(f.read_text(encoding="utf-8", errors="replace") for f in Path(p).glob("*.md"))
    n = Q.cjk_len(txt)
    print(name, n, {w: txt.count(w) for w in words})
