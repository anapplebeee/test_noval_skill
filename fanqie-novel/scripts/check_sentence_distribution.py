"""句长分布形状诊断（双峰检测）· 仅观测，不判 PASS/FAIL。

新增诊断脚本，不替代 check_chapter_quality 的句长门禁，也不修改后者阈值。
判定口径（第六轮验收硬指标）：
  P25 ≥ 16、P50 ≥ 24、≥28 字句占比 ≥ 65%、且不存在连续 3 句 > 45 字。

**第十二轮作废说明（2026-11-09）**：上述阈值经判别力测试判为无判别力——
4 本真实热书（七楼的灯/序列公路求生/脑内特搜组/悬案大用2）逐章 0% 通过，
只有我们自己的成书 12/12 通过。该指标衡量的是"像不像我们自己的长句风格"，
与"像不像热书"无关。已从评分与门禁用途作废，仅保留数值观测（退出码恒为 0）。

用法：python scripts/check_sentence_distribution.py --all chapters/ [--json]
"""
import json
import re
import sys
from pathlib import Path

import check_chapter_quality as Q

SENT_SPLIT = re.compile(r"[。！？!?…\n]+")

# 归档阈值：只用于标注"偏离"，不再作为 PASS/FAIL 判据。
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
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    as_json = "--json" in args
    if "--all" in args:
        d = Path(args[args.index("--all") + 1])
        files = sorted(d.glob("*.md"))
    elif "--file" in args:
        files = [Path(args[args.index("--file") + 1])]
    else:
        print(__doc__)
        return 2
    rows, deviated = [], 0
    for p in files:
        res = analyze_text(p.read_text(encoding="utf-8"))
        res["file"] = p.name
        rows.append(res)
        if res["reasons"]:
            deviated += 1
        if not as_json:
            mark = "·" if res["ok"] else "△"
            print(f"{mark} {p.name}  P25 {res['p25']} · P50 {res['p50']} · ≥28 {res['share_ge28']}% · "
                  f"连续>45 {res['max_run_gt45']}  {'; '.join(res['reasons'])}")
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    print(f"观测完成：{len(files)} 章，其中 {deviated} 章偏离旧阈值（旧阈值仅作标注，不判 PASS/FAIL）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
