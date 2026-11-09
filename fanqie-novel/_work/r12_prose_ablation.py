#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十二轮：文本层五项指标判别力消融（不参与正式分，仅实验）。

输入：真实热书 4 本 + 我们成书 + 负样本（章序打乱 / 段序打乱 / AI 腔 / 跨题材）。
输出：/X:/doc/fanqie-novel/_work/r12_prose_ablation.json + 屏幕表。

判定口径：
  * 每项指标按其 rubric 权重计分（固定 narrative-driven 阈值，即"以七楼的灯为尺"）。
  * 若负样本分数 ≥ 正样本均值（或打乱前后变化为 0），记「无判别力」。
  * 删除基线：raw = 去该项后的原始分（未归一），norm = 按剩余权重归一。
"""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"X:\doc\fanqie-novel\scripts")))
import check_chapter_quality as Q  # noqa: E402
import style_profiles as SP  # noqa: E402

CORPUS = Path(r"X:\doc\fanqie-novel-corpus\fanqie-hot")
OURS = Path(r"X:\doc\fanqie-novel\_validation_fantasy\chapters")
OUT = Path(r"X:\doc\fanqie-novel\_work\r12_prose_ablation.json")
SEED = 20261109

BOOKS = {
    "qld": ("七楼的灯", CORPUS / "七楼的灯"),
    "seq": ("序列公路求生", CORPUS / "序列公路求生：我在末日升级物资"),
    "nst": ("脑内特搜组", CORPUS / "脑内特搜组"),
    "xa2": ("悬案大用2", CORPUS / "悬案大用2"),
    "ours": ("我们的成书(玄幻)", OURS),
    "fantasy": ("跨题材(玄幻热书)", CORPUS / "被圣女推倒后，我无敌了"),
}

# 五项被消融指标在 rubric 中的权重（48 号文件 5.1）
W = {
    "dialogue": 14,      # 对话区间
    "sent_mean": 9,      # 句长（均值）
    "para": 9,           # 段长（均值）
    "narration": 7,      # 连叙密度（段长族）
    "hook": 10,          # 章末钩子
    "hook_type": 8,      # 钩子类型
    "metaphor": 8,       # 比喻密度
}
OTHER_W = 14 + 10 + 7 + 4  # 三要素卡 14 + 套路句 10 + 句式重复 7 + 转折 4

# 指标 → rubric 维度映射
GROUPS = {
    "1 句长分布": ["sent_mean"],
    "2 段长": ["para", "narration"],
    "3 比喻密度": ["metaphor"],
    "4 章末钩子": ["hook", "hook_type"],
    "5 对话占比": ["dialogue"],
}


def load_book(d: Path, min_cjk=800):
    texts = []
    for f in sorted(d.glob("*.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        if Q.cjk_len(t) >= min_cjk:
            texts.append((f.name, t))
    return texts


def shuffle_chapters(texts):
    rnd = random.Random(SEED)
    idx = list(range(len(texts)))
    rnd.shuffle(idx)
    return [(texts[i][0], texts[i][1]) for i in idx]


def shuffle_paras(texts, seed=SEED):
    rnd = random.Random(seed)
    out = []
    for name, t in texts:
        lines = [ln for ln in t.splitlines() if ln.strip()]
        head = [ln for ln in lines if ln.startswith("#")]
        body = [ln for ln in lines if not ln.startswith("#")]
        rnd.shuffle(body)
        out.append((name, "\n".join(head + body)))
    return out


def shuffle_sentences(texts, seed=SEED):
    """句序打乱（保留段落边界与段数）：破坏句际衔接，但不改句长/段长分布。"""
    rnd = random.Random(seed)
    out = []
    for name, t in texts:
        new_lines = []
        for ln in t.splitlines():
            if ln.startswith("#") or not ln.strip():
                new_lines.append(ln)
                continue
            parts = re.split(r"([。！？!?…])", ln)
            sents, buf = [], ""
            for p in parts:
                buf += p
                if p and p in "。！？!?…":
                    sents.append(buf)
                    buf = ""
            if buf.strip():
                sents.append(buf)
            if len(sents) > 1:
                rnd.shuffle(sents)
            new_lines.append("".join(sents))
        out.append((name, "\n".join(new_lines)))
    return out


AI_SLOP = [
    """# 第1章 命运的开端
夜幕降临，城市的喧嚣渐渐褪去，霓虹灯的光芒在雨水中晕染开来。林越站在高楼的窗前，心中五味杂陈，仿佛整个世界都在这一刻安静了下来。他不禁想起了自己的过去，那些画面一幕幕浮现在眼前，深深地刻在他的记忆里。他知道，自己的生活从这一刻起，将彻底改变。
雨还在下，思绪也在不断地翻涌。他默默地握紧了拳头，感受到一种前所未有的力量在身体里流淌。这种感觉说不清道不明，却又无比真实，仿佛沉睡多年的某种东西正在慢慢苏醒。他深深地叹了一口气，眼神变得无比坚定。
过去的委屈，过去的痛苦，过去的屈辱，全都在这一刻涌上心头。他想起那些嘲笑他的面孔，想起那些看不起他的眼神，想起那些曾经让他无地自容的瞬间。所有的情绪在这一刻汇聚成一股洪流，冲击着他的内心。
"我一定会让所有人刮目相看。"他低声说道，声音里带着不容置疑的决心。窗外的雨声越来越大，仿佛在为他伴奏。他知道，这只是一个开始，一个全新的开始，一个注定不平凡的起点。
未来会怎样，他不知道。但他清楚地知道，从这一刻起，他不再是以前的那个他。命运的车轮已经开始转动，而他，将站在这车轮的最中央。""",
    """# 第2章 觉醒
阳光透过窗帘的缝隙洒进来，新的一天开始了。林越睁开眼睛，感受到身体里那股陌生的力量依然存在。他缓缓坐起身，脑海中涌现出无数陌生的信息，仿佛有一扇门在脑海里被打开了。他不禁感到一阵眩晕，又感到一阵兴奋。
这是一种难以形容的感觉。过去的他平凡普通，现在的他却仿佛拥有了整个世界。他走到镜子前，看着镜子里那个熟悉又陌生的人，心中百感交集。镜子里的那双眼睛，似乎比昨天更加深邃，更加有神。
他试着伸出手，空气中的尘埃仿佛都在他的感知中变得清晰起来。他不禁笑了，笑得无比畅快。多年来积压在心底的不甘，在这一刻烟消云散。他知道，自己终于等到了这一天，等到了命运垂青的这一天。
楼下的街道依旧喧闹，人来人往，车水马龙。可他站在窗前，却觉得整个世界都不一样了。那些曾经高高在上的人，那些曾经不可一世的人，在他眼中都变得渺小起来。他深深地吸了一口气，把这份力量记在心里。
"从今天开始，"他对着镜子里的自己说，"我要拿回属于我的一切。"他的声音很轻，却带着一种穿透一切的力量。这一刻，他仿佛听见了命运的回应。""",
    """# 第3章 第一个对手
傍晚时分，天边的云被晚霞染成了金红色。林越走下楼梯，脚步沉稳，气息内敛。他的出现，立刻引起了大厅里所有人的注意。那些目光里有惊讶，有疑惑，也有不屑。他全都看在眼里，却一句话也没有说。
对面的年轻人站了起来，脸上带着傲慢的笑容。"你就是林越？"对方问，语气里充满了挑衅。林越看着他，眼神平静，仿佛在看一个无关紧要的人。这种平静，反而让对方更加恼怒。
"我劝你最好认清自己的位置。"年轻人向前一步，声音提高了几分。周围的人都屏住了呼吸，气氛紧张到了极点。林越依旧没有说话，他只是静静地站着，仿佛一座无法逾越的高山。
就在这时，他缓缓抬起了手。动作很慢，却带着一种不可阻挡的气势。空气仿佛在这一刻凝固了，所有人的心跳都漏了一拍。年轻人脸上的笑容僵住了，取而代之的是难以置信的惊恐。
"这不可能……"年轻人后退了两步，声音发抖。林越收回手，转身离开，没有再看他一眼。大厅里鸦雀无声，所有人都在这一刻明白了一个事实：一个全新的时代，已经到来。""",
]


def metrics_of_text(t: str, th: dict) -> dict:
    body = Q.strip_md(t)
    total = Q.cjk_len(body)
    quotes = Q.QUOTE_RE.findall(body)
    dialogue = sum(Q.cjk_len(q) for q in quotes)
    ratio = (dialogue / total * 100) if total else 0.0

    sents = [s for s in re.split(r"[。！？!?…\n]+", body) if Q.cjk_len(s) >= 2]
    lens = sorted(Q.cjk_len(s) for s in sents)
    mean_s = (sum(lens) / len(lens)) if lens else 0.0
    share28 = (sum(1 for x in lens if x >= 28) / len(lens) * 100) if lens else 0.0
    run = best = 0
    for x in lens:
        if x > 45:
            run += 1
            best = max(best, run)
        else:
            run = 0
    p = lambda q: SP.percentile(lens, q) if lens else 0.0

    paras = [x.strip() for x in re.split(r"\n\s*\n|\n", body) if Q.cjk_len(x) >= 1]
    para_lens = [Q.cjk_len(x) for x in paras]
    avg_p = (sum(para_lens) / len(para_lens)) if para_lens else 0.0
    short_share = (sum(1 for x in para_lens if x < 40) / len(para_lens) * 100) if para_lens else 0.0
    long_share = (sum(1 for x in para_lens if x >= 120) / len(para_lens) * 100) if para_lens else 0.0

    metaphor = round(len(re.findall(r"像|仿佛|如同|宛如|好似", body)) / total * 1000, 2) if total else 0.0

    run_nar = best_run = 0
    for x in paras:
        if Q.QUOTE_RE.search(x):
            run_nar = 0
        else:
            run_nar += 1
            best_run = max(best_run, run_nar)

    hook_type = SP.classify_hook(body[-220:])
    return {
        "total": total, "ratio": round(ratio, 2), "avg_sentence": round(mean_s, 2),
        "p25": round(p(0.25), 1), "p50": round(p(0.50), 1), "p75": round(p(0.75), 1),
        "p90": round(p(0.90), 1), "share_ge28": round(share28, 1), "max_run_gt45": best,
        "avg_para": round(avg_p, 2), "short_para_share": round(short_share, 1),
        "long_para_share": round(long_share, 1), "narration_run": best_run,
        "metaphor_density": metaphor, "hook_type": hook_type,
    }


def dims_of(m: dict, th: dict) -> dict:
    lo, hi = th["dialogue"]
    m_lo, m_hi = th.get("metaphor", (0.0, 999.0))
    allowed = set(th.get("hook_types") or Q.HOOK_TYPES) - {"平收"}
    return {
        "dialogue": Q._graded(W["dialogue"], lo <= m["ratio"] <= hi,
                              Q._interval_excess(m["ratio"], lo, hi)),
        "sent_mean": Q._graded(W["sent_mean"], m["avg_sentence"] <= th["sentence_max"],
                               max(0.0, m["avg_sentence"] - th["sentence_max"]) / max(th["sentence_max"], 1e-6)),
        "para": Q._graded(W["para"], m["avg_para"] <= th["para_avg_max"],
                          max(0.0, m["avg_para"] - th["para_avg_max"]) / max(th["para_avg_max"], 1e-6)),
        "narration": Q._graded(W["narration"], m["narration_run"] <= th["narration_run_max"],
                               max(0.0, m["narration_run"] - th["narration_run_max"]) / max(th["narration_run_max"], 1)),
        "hook": Q._graded(W["hook"], m["hook_type"] != "平收"),
        "hook_type": Q._graded(W["hook_type"], m["hook_type"] in allowed and m["hook_type"] != "平收"),
        "metaphor": Q._graded(W["metaphor"], m_lo <= m["metaphor_density"] <= m_hi,
                              Q._interval_excess(m["metaphor_density"], m_lo, m_hi)),
    }


def eval_sample(texts, th):
    rows = [metrics_of_text(t, th) for _, t in texts]
    dims = [dims_of(r, th) for r in rows]
    n = len(rows)
    mean = lambda k: round(sum(r[k] for r in rows) / n, 2)
    avgdims = {k: round(sum(d[k] for d in dims) / n, 2) for k in W}
    hook_counts = {}
    for r in rows:
        hook_counts[r["hook_type"]] = hook_counts.get(r["hook_type"], 0) + 1
    hook_score = None
    target = th.get("hook_distribution") or {}
    if target:
        actual = {k: v / n for k, v in hook_counts.items()}
        keys = set(target) | set(actual)
        tvd = 0.5 * sum(abs(actual.get(k, 0) - target.get(k, 0)) for k in keys)
        hook_score = round(max(0.0, 1 - tvd) * 100, 2)
    raw_total = round(sum(avgdims.values()), 2)  # 已含 7 维，再加 OTHER_W 前的原始分
    # 句长分布形状（check_sentence_distribution 的阈值，当前不参与评分）
    shape_pass = sum(1 for r in rows if r["p25"] >= 16 and r["p50"] >= 24
                     and r["share_ge28"] >= 65 and r["max_run_gt45"] <= 2)
    return {
        "n": n,
        "means": {k: mean(k) for k in ("ratio", "avg_sentence", "p25", "p50", "p75", "p90",
                                       "share_ge28", "max_run_gt45", "avg_para",
                                       "short_para_share", "long_para_share",
                                       "narration_run", "metaphor_density")},
        "dims": avgdims,
        "raw_7": raw_total,
        "rubric": round((raw_total + OTHER_W) , 2),   # 含无法在语料模式评的三要素卡等，仅作参考
        "hook_counts": hook_counts,
        "hook_score": hook_score,
        "shape_pass_chapters": shape_pass,
        "shape_pass_rate": round(shape_pass / n * 100, 1),
    }


def main():
    th = SP.load_profile("narrative-driven")
    samples = {}

    for key in ("qld", "seq", "nst", "xa2", "ours", "fantasy"):
        name, d = BOOKS[key]
        texts = load_book(d)
        if not texts:
            print(f"!! {name} 无可用章节")
            continue
        samples[key] = {"name": name, "base": eval_sample(texts, th)}
        # 负样本只对 qld 构造（同一本书，控制变量）
        if key == "qld":
            samples["qld_chapter_shuffle"] = {"name": "七楼的灯·章序打乱",
                                              "base": eval_sample(shuffle_chapters(texts), th)}
            samples["qld_para_shuffle"] = {"name": "七楼的灯·段序打乱",
                                           "base": eval_sample(shuffle_paras(texts), th)}
            samples["qld_sent_shuffle"] = {"name": "七楼的灯·句序打乱",
                                           "base": eval_sample(shuffle_sentences(texts), th)}

    samples["ai_slop"] = {"name": "AI 腔劣质样本(构造)", "base": eval_sample([(f"ai{i}.md", t) for i, t in enumerate(AI_SLOP)], th)}

    result = {"thresholds": {k: v for k, v in th.items() if not k.startswith("_")},
              "profile": "narrative-driven", "samples": samples}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------------- 打印 ----------------
    print("=" * 110)
    print("A. 逐样本指标均值（固定 narrative-driven 阈值，来源：七楼的灯）")
    print("=" * 110)
    hdr = f"{'样本':<18}{'章':>3}{'对话%':>7}{'句均':>7}{'P25':>7}{'P50':>7}{'P75':>7}{'P90':>7}{'≥28%':>7}{'段均':>7}{'短段%':>7}{'比喻':>7}{'钩子分':>7}{'rubric':>8}"
    print(hdr)
    for k, s in samples.items():
        b = s["base"]
        m = b["means"]
        print(f"{s['name']:<18}{b['n']:>3}{m['ratio']:>7}{m['avg_sentence']:>7}{m['p25']:>7}{m['p50']:>7}"
              f"{m['p75']:>7}{m['p90']:>7}{m['share_ge28']:>7}{m['avg_para']:>7}"
              f"{m['short_para_share']:>7}{m['metaphor_density']:>7}"
              f"{(b['hook_score'] if b['hook_score'] is not None else 0):>7}{b['rubric']:>8}")

    print()
    print("=" * 110)
    print("B. 每项指标得分（满权重=正向样本若达标）与负样本对照")
    print("=" * 110)
    pos = ["qld", "seq", "nst", "xa2", "ours"]
    neg = ["qld_chapter_shuffle", "qld_para_shuffle", "qld_sent_shuffle", "ai_slop"]
    print(f"{'指标':<12}{'满权':>5}" + "".join(f"{k:>9}" for k in pos) + " | " + "".join(f"{k[-10:]:>12}" for k in neg))
    for g, keys in GROUPS.items():
        full = sum(W[x] for x in keys)
        row = f"{g:<12}{full:>5}"
        for k in pos:
            row += f"{samples[k]['base']['dims'][keys[0]] if len(keys)==1 else round(sum(samples[k]['base']['dims'][x] for x in keys),2):>9}"
        row += " | "
        for k in neg:
            v = samples[k]["base"]["dims"]
            row += f"{(v[keys[0]] if len(keys)==1 else round(sum(v[x] for x in keys),2)):>12}"
        print(row)

    print()
    print("=" * 110)
    print("C. 删除基线：去掉该项后的原始分（raw）与按剩余权重归一（norm）")
    print("=" * 110)
    base_all = ["qld", "seq", "nst", "xa2", "ours"]
    for k in base_all:
        b = samples[k]["base"]
        total_raw = b["raw_7"] + OTHER_W
        print(f"[{samples[k]['name']}] 满权重合计 {total_raw}")
        for g, keys in GROUPS.items():
            cut = sum(W[x] for x in keys)
            raw = round(total_raw - sum(b["dims"][x] for x in keys), 2)
            remain = 100 - cut
            norm = round(raw * 100 / remain, 2)
            print(f"   -{g:<12} 扣权重 {cut:>2}  raw {raw:>7}  norm {norm:>7}  (现分 {round(total_raw,2):>7} → Δ {round(norm-total_raw,2):>7})")

    print()
    print("=" * 110)
    print("D. 句长分布形状（P25≥16 / P50≥24 / ≥28字≥65% / 连续>45≤2）通过率")
    print("=" * 110)
    for k in list(samples):
        b = samples[k]["base"]
        print(f"{samples[k]['name']:<22} {b['shape_pass_chapters']}/{b['n']} = {b['shape_pass_rate']}%")
    print(f"\nJSON: {OUT}")


if __name__ == "__main__":
    main()
