"""句长分布形状诊断（双峰检测）。

新增诊断脚本，不替代 check_chapter_quality 的句长门禁，也不修改后者阈值。
判定口径（第六轮验收硬指标）：
  P25 ≥ 16、P50 ≥ 24、≥28 字句占比 ≥ 65%、且不存在连续 3 句 > 45 字。

用法：python scripts/check_sentence_distribution.py --all chapters/ [--json]
"""
import json
import re
import sys
from pathlib import Path

import check_chapter_quality as Q

SENT_SPLIT = re.compile(r"[。！？!?…\n]+")

MIN_P25 = 16
MIN_P50 = 24
MIN_SHARE28 = 65.0
MAX_RUN_GT45 = 2


def cjk_len(s: str) -> int:
    return Q.cjk_len(s)


def percentile(sorted_vals, q):
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo, hi = int(pos), min(int(pos) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def analyze_text(text: str) -> dict:
    text = Q.strip_md(text)
    lens = [cjk_len(s.strip()) for s in SENT_SPLIT.split(text) if cjk_len(s.strip()) >= 2]
    lens_sorted = sorted(lens)
    share = (sum(1 for x in lens if x >= 28) / len(lens) * 100) if lens else 0.0
    run = best = 0
    for x in lens:
        if x > 45:
            run += 1
            best = max(best, run)
        else:
            run = 0
    p25 = percentile(lens_sorted, 0.25)
    p50 = percentile(lens_sorted, 0.50)
    reasons = []
    if p25 < MIN_P25:
        reasons.append(f"P25 {p25:.1f} < {MIN_P25}")
    if p50 < MIN_P50:
        reasons.append(f"P50 {p50:.1f} < {MIN_P50}")
    if share < MIN_SHARE28:
        reasons.append(f"≥28 字占比 {share:.1f}% < {MIN_SHARE28}%")
    if best > MAX_RUN_GT45:
        reasons.append(f"连续 {best} 句 >45 字 > {MAX_RUN_GT45}")
    return {
        "n": len(lens),
        "p25": round(p25, 1),
        "p50": round(p50, 1),
        "share_ge28": round(share, 1),
        "max_run_gt45": best,
        "ok": not reasons,
        "reasons": reasons,
    }


def main() -> int:
    files = []
    args = sys.argv[1:]
    as_json = "--json" in args
    if "--all" in args:
        d = Path(args[args.index("--all") + 1])
        files = sorted(d.glob("*.md"))
    elif "--file" in args:
        files = [Path(args[args.index("--file") + 1])]
    else:
        print(__doc__)
        return 2
    rows, bad = [], 0
    for p in files:
        res = analyze_text(p.read_text(encoding="utf-8"))
        res["file"] = p.name
        rows.append(res)
        if not res["ok"]:
            bad += 1
        if not as_json:
            mark = "✅" if res["ok"] else "❌"
            print(f"{mark} {p.name}  P25 {res['p25']} · P50 {res['p50']} · ≥28 {res['share_ge28']}% · "
                  f"连续>45 {res['max_run_gt45']}  {'; '.join(res['reasons'])}")
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    print(f"结果：{len(files) - bad}/{len(files)} 章通过句长分布形状检查")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
