import json
from pathlib import Path

G = json.load(open(r"X:\doc\fanqie-novel\_work\r13_gates.json", encoding="utf-8"))
A = json.load(open(r"X:\doc\fanqie-novel\_work\r13_ablation_fixed.json", encoding="utf-8"))
B = json.load(open(r"X:\doc\fanqie-novel\_work\r13_ablation_buggy.json", encoding="utf-8"))
out = []

names = list(G["matrix"].keys())
scripts = [r["script"] for r in G["matrix"][names[0]]["results"]]
out.append("SAMPLE|" + "|".join(names))
for s in scripts:
    row = [s]
    for n in names:
        r = [x for x in G["matrix"][n]["results"] if x["script"] == s][0]
        row.append("S" if r.get("skipped") else ("P" if r.get("ok") else "F"))
    out.append("|".join(row))

out.append("")
out.append("HOT FAILS")
for n in names[:5]:
    fails = [r["script"] for r in G["matrix"][n]["results"] if not r.get("skipped") and not r.get("ok")]
    out.append(f"{n}|{len(fails)}|{','.join(fails)}")

out.append("")
cq = G["chapter_quality"]
labels = list(next(iter(cq.values()))["hits"].keys())
out.append("CQ|BOOK|N|" + "|".join(labels))
for n, v in cq.items():
    out.append(f"CQ|{n}|{v['n']}|" + "|".join(str(v["hits"][l]) for l in labels))

out.append("")
out.append("DIMS_FIXED|样本|" + "|".join(A["weights"].keys()))
for k, v in A["samples"].items():
    out.append(f"DIMS|{k}|" + "|".join(str(v["dims"][d]) for d in A["weights"]))
out.append("")
out.append("DIMS_BUGGY|样本|" + "|".join(B["weights"].keys()))
for k, v in B["samples"].items():
    out.append(f"DBUG|{k}|" + "|".join(str(v["dims"][d]) for d in B["weights"]))
out.append("")
out.append("BOOK|raw44|norm")
for k, v in A["samples"].items():
    out.append(f"RAW|{k}|{v['raw']}|{v['norm']}")

Path(r"X:\doc\fanqie-novel\_work\r13_report_data.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
