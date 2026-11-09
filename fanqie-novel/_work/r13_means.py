import json
d = json.load(open(r"X:\doc\fanqie-novel\_work\r13_ablation_fixed.json", encoding="utf-8"))
for k, v in d["samples"].items():
    m = v["means"]
    print(f"{k:<22} 段均 {m['avg_para']:>6} 对话 {m['ratio']:>5}% 转折 {m['turn_density']:>5} 套话章 {m['ban_hits']} 段首重复 {m['open_dup']} 句尾重复 {m['end_dup']} 卡 {m['card']}")
