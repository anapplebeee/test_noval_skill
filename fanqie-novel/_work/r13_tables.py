import json
A = json.load(open(r"X:\doc\fanqie-novel\_work\r13_ablation_fixed.json", encoding="utf-8"))
W = A["weights"]
T = sum(W.values())
print("样本 | raw/44 | norm% | " + " | ".join(f"删{k}:raw→norm(Δ)" for k in W))
for k, v in A["samples"].items():
    b = v["dims"]
    raw = round(sum(b.values()), 2)
    norm = round(raw / T * 100, 2)
    cells = []
    for d, w in W.items():
        raw2 = round(raw - b[d], 2)
        norm2 = round(raw2 / (T - w) * 100, 2)
        cells.append(f"{raw2}→{norm2}({round(norm2-norm,2):+})")
    print(f"{k} | {raw} | {norm} | " + " | ".join(cells))

print()
print("段长-only 模拟（原 P90 阈值 46.62）")
for k, v in A["samples"].items():
    s = v["dims"]["段长"]
    print(f"{k}: {s}/9 → {round(s/9*100,2)}")

print()
print("若用绝对上限 120 的段长得分为（平均段长来自 means）")
for k, v in A["samples"].items():
    ap = v["means"]["avg_para"]
    print(f"{k}: avg_para={ap}")
