#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二轮回归：旧 rubric（100 制 11 维）vs 新 rubric（存活维度归一到 100）逐本对照。

只读评测，不改门禁；语料模式（不评三要素卡，按剩余权重归一）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"X:\doc\fanqie-novel\scripts")))
import check_chapter_quality as Q  # noqa: E402
import style_profiles as SP  # noqa: E402

CORPUS = Path(r"X:\doc\fanqie-novel-corpus\fanqie-hot")
OURS = Path(r"X:\doc\fanqie-novel\_validation_fantasy\chapters")

BOOKS = [
    ("七楼的灯", CORPUS / "七楼的灯", "narrative-driven"),
    ("序列公路求生", CORPUS / "序列公路求生：我在末日升级物资", "narrative-driven"),
    ("脑内特搜组", CORPUS / "脑内特搜组", "narrative-driven"),
    ("悬案大用2", CORPUS / "悬案大用2", "narrative-driven"),
    ("开局被甩（对话驱动）", CORPUS / "开局被甩，我转身成为亿万富翁", "dialogue-driven"),
    ("我们的成书(玄幻)", OURS, "narrative-driven"),
]

OLD_W = {
    "对话区间": 14, "句长": 9, "段长": 9, "连叙密度": 7, "章末钩子": 10,
    "钩子类型": 8, "比喻密度": 8, "三要素卡": 14, "套路句": 10,
    "句式重复": 7, "转折密度": 4,
}


def old_dims(res, th):
    lo, hi = th["dialogue"]
    m_lo, m_hi = th.get("metaphor", (0.0, 999.0))
    allowed = set(th.get("hook_types") or Q.HOOK_TYPES) - {"平收"}
    return {
        "对话区间": Q._graded(OLD_W["对话区间"], lo <= res["ratio"] <= hi,
                              Q._interval_excess(res["ratio"], lo, hi)),
        "句长": Q._graded(OLD_W["句长"], res["avg_sentence"] <= th["sentence_max"],
                          max(0.0, res["avg_sentence"] - th["sentence_max"]) / max(th["sentence_max"], 1e-6)),
        "段长": Q._graded(OLD_W["段长"], res["avg_para"] <= th["para_avg_max"],
                          max(0.0, res["avg_para"] - th["para_avg_max"]) / max(th["para_avg_max"], 1e-6)),
        "连叙密度": Q._graded(OLD_W["连叙密度"], res["narration_run"] <= th["narration_run_max"],
                              max(0.0, res["narration_run"] - th["narration_run_max"]) / max(th["narration_run_max"], 1)),
        "章末钩子": Q._graded(OLD_W["章末钩子"], res["hook"]),
        "钩子类型": Q._graded(OLD_W["钩子类型"], res["hook_type"] in allowed and res["hook_type"] != "平收"),
        "比喻密度": Q._graded(OLD_W["比喻密度"], m_lo <= res["metaphor_density"] <= m_hi,
                              Q._interval_excess(res["metaphor_density"], m_lo, m_hi)),
        "套路句": Q._graded(OLD_W["套路句"], not res["ban_hits"]),
        "句式重复": Q._graded(OLD_W["句式重复"], not res["open_dup"] and not res["end_dup"]),
        "转折密度": Q._graded(OLD_W["转折密度"], res["turn_density"] >= th.get("turn_density", (0, 0))[0],
                              max(0.0, th.get("turn_density", (0, 0))[0] - res["turn_density"])
                              / max(th.get("turn_density", (0, 0))[0], 1e-6)),
    }


def run(name, d, profile):
    th = SP.load_profile(profile)
    texts = [(f, f.read_text(encoding="utf-8", errors="replace")) for f in sorted(d.glob("*.md"))]
    texts = [(f, t) for f, t in texts if Q.cjk_len(t) >= 800]
    old_scores, new_scores, results = [], [], []
    for f, t in texts:
        res = Q.analyze(t, {"dialogue": (20, 55), "sentence_max": 40, "para_avg_max": 180,
                            "para_max": 400, "_explicit": set()},
                        Q.find_card(d, f.stem), thresholds=th, profile=profile, corpus_mode=True)
        res["chapter"] = f.name
        results.append(res)
        od = old_dims(res, th)
        applicable = sum(w for k, w in OLD_W.items() if k != "三要素卡")
        old_scores.append(round(sum(od.values()) / applicable * 100, 2))
        new_scores.append(res["rubric"])
    hook = Q.hook_distribution_score(results, th) or 0.0
    old_book = round(sum(old_scores) / len(old_scores) * 0.9 + hook * 0.1, 2)
    new_book = round(sum(new_scores) / len(new_scores) * 0.9 + hook * 0.1, 2)
    return {
        "book": name, "profile": profile, "n": len(texts),
        "old_mean": round(sum(old_scores) / len(old_scores), 2),
        "new_mean": round(sum(new_scores) / len(new_scores), 2),
        "old_book": old_book, "new_book": new_book,
        "delta": round(new_book - old_book, 2),
        "hook_score": hook,
        "old_min": min(old_scores), "new_min": min(new_scores),
    }


def main():
    rows = [run(*b) for b in BOOKS]
    out = Path(r"X:\doc\fanqie-novel\_work\r12_regression.json")
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{'书':<20}{'章':>3}{'旧书级分':>10}{'新书级分':>10}{'Δ':>8}{'旧最低章':>10}{'新最低章':>10}")
    for r in rows:
        print(f"{r['book']:<20}{r['n']:>3}{r['old_book']:>10}{r['new_book']:>10}{r['delta']:>8}"
              f"{r['old_min']:>10}{r['new_min']:>10}")
    print(f"\nJSON: {out}")


if __name__ == "__main__":
    main()
