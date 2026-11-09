import sys, statistics
from pathlib import Path
sys.path.insert(0, r"X:\doc\fanqie-novel\scripts")
import check_chapter_quality as Q
import style_profiles as SP

HOT = [
    ("七楼的灯", r"X:\doc\fanqie-novel-corpus\fanqie-hot\七楼的灯"),
    ("序列公路求生", r"X:\doc\fanqie-novel-corpus\fanqie-hot\序列公路求生：我在末日升级物资"),
    ("脑内特搜组", r"X:\doc\fanqie-novel-corpus\fanqie-hot\脑内特搜组"),
    ("悬案大用2", r"X:\doc\fanqie-novel-corpus\fanqie-hot\悬案大用2"),
    ("开局被甩", r"X:\doc\fanqie-novel-corpus\fanqie-hot\开局被甩，我转身成为亿万富翁"),
]
CFG = {"dialogue": (20, 55), "sentence_max": 40, "para_avg_max": 180, "para_max": 400, "_explicit": set()}
MAP = [("对话占比", "对话占比"), ("平均句长", "平均句长"), ("平均段长", "平均段长"),
       ("单段最长", "单段最长"), ("连续", "连叙"), ("章末无钩子", "章末钩子"),
       ("章末钩子类型", "钩子类型"), ("比喻密度", "比喻"), ("转折密度", "转折密度"),
       ("套路句", "套路句"), ("段首重复", "段首重复"), ("句尾重复", "句尾重复"),
       ("三要素卡", "三要素卡"), ("rubric", "rubric<75")]
labels = [l for _, l in MAP]
print("BOOK|PROFILE|N|" + "|".join(labels))
for name, p in HOT:
    files = [f for f in sorted(Path(p).glob("*.md")) if Q.cjk_len(f.read_text(encoding="utf-8", errors="replace")) >= 800]
    texts = [f.read_text(encoding="utf-8", errors="replace") for f in files]
    pre = [Q.analyze(t, CFG, None, thresholds=SP.load_profile("mixed"), profile="mixed", corpus_mode=True) for t in texts]
    ratio = statistics.mean(r["ratio"] for r in pre)
    prof = SP.detect_profile("mystery", ratio)
    th = SP.load_profile(prof)
    hits = {l: 0 for l in labels}
    for t in texts:
        r = Q.analyze(t, CFG, None, thresholds=th, profile=prof, corpus_mode=False)
        for msg in r["fails"]:
            for k, l in MAP:
                if k in msg:
                    hits[l] += 1
    print(f"{name}|{prof}|{len(texts)}|" + "|".join(str(hits[l]) for l in labels))
