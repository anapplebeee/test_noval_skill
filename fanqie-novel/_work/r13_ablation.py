#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十三轮：剩余 5 个 scoring 维度逐项判别力消融（实验，不参与正式分）。

固定尺子：narrative-driven（来源《七楼的灯》），不按被测书重推阈值。
正样本：4 本真实热书 + 我们的成书 + 对话驱动热书 + 跨题材热书。
负样本：章序打乱 / 段序打乱 / 句序打乱 / AI 腔劣质。
"""
import json
import random
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"X:\doc\fanqie-novel\scripts")))
import check_chapter_quality as Q  # noqa: E402
import style_profiles as SP  # noqa: E402

CORPUS = Path(r"X:\doc\fanqie-novel-corpus\fanqie-hot")
OURS = Path(r"X:\doc\fanqie-novel\_validation_fantasy")
OURS_CH = OURS / "chapters"
OUT = Path(r"X:\doc\fanqie-novel\_work\r13_ablation.json")
SEED = 20261109

W = {"段长": 9, "三要素卡": 14, "套路句": 10, "句式重复": 7, "转折密度": 4}
TOTAL_W = sum(W.values())

BOOKS = [
    ("七楼的灯", CORPUS / "七楼的灯", "narrative-driven", True),
    ("序列公路求生", CORPUS / "序列公路求生：我在末日升级物资", "narrative-driven", True),
    ("脑内特搜组", CORPUS / "脑内特搜组", "narrative-driven", True),
    ("悬案大用2", CORPUS / "悬案大用2", "narrative-driven", True),
    ("开局被甩(对话驱动)", CORPUS / "开局被甩，我转身成为亿万富翁", "narrative-driven", True),
    ("我们的成书(玄幻)", OURS_CH, "narrative-driven", True),
    ("被圣女推倒(跨题材)", CORPUS / "被圣女推倒后，我无敌了", "narrative-driven", True),
]

AI_SLOP = [
"""# 第1章 命运的开端
夜幕降临，城市的喧嚣渐渐褪去，霓虹灯的光芒在雨水中晕染开来。林越站在高楼的窗前，心中五味杂陈，仿佛整个世界都在这一刻安静了下来。他不禁想起了自己的过去，那些画面一幕幕浮现在眼前，深深地刻在他的记忆里。他知道，自己的生活从这一刻起，将彻底改变。
雨还在下，思绪也在不断地翻涌。他默默地握紧了拳头，感受到一种前所未有的力量在身体里流淌。这种感觉说不清道不明，却又无比真实，仿佛沉睡多年的某种东西正在慢慢苏醒。他深深地叹了一口气，眼神变得无比坚定。
过去的委屈，过去的痛苦，过去的屈辱，全都在这一刻涌上心头。他想起那些嘲笑他的面孔，想起那些看不起他的眼神，想起那些曾经让他无地自容的瞬间。所有的情绪在这一刻汇聚成一股洪流，冲击着他的内心。
"我一定会让所有人刮目相看。"他低声说道，声音里带着不容置疑的决心。窗外的雨声越来越大，仿佛在为他伴奏。他知道，这只是一个开始，一个全新的开始，一个注定不平凡的起点。""",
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


def load_book(d: Path, min_cjk=800):
    texts = []
    for f in sorted(d.glob("*.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        if Q.cjk_len(t) >= min_cjk:
            texts.append((f.name, t))
    return texts


def shuffle_chapters(texts):
    rnd = random.Random(SEED)
    idx = list(range(len(texts))); rnd.shuffle(idx)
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
    rnd = random.Random(seed)
    out = []
    for name, t in texts:
        new_lines = []
        for ln in t.splitlines():
            if ln.startswith("#") or not ln.strip():
                new_lines.append(ln); continue
            parts = re.split(r"([。！？!?…])", ln)
            sents, buf = [], ""
            for p in parts:
                buf += p
                if p and p in "。！？!?…":
                    sents.append(buf); buf = ""
            if buf.strip():
                sents.append(buf)
            if len(sents) > 1:
                rnd.shuffle(sents)
            new_lines.append("".join(sents))
        out.append((name, "\n".join(new_lines)))
    return out


def dims_of(res, th):
    t_lo = th.get("turn_density", (0.0, 999.0))[0]
    return {
        "段长": Q._graded(W["段长"], res["avg_para"] <= th["para_avg_max"],
                          max(0.0, res["avg_para"] - th["para_avg_max"]) / max(th["para_avg_max"], 1e-6)),
        "三要素卡": Q._graded(W["三要素卡"], res["card_ok"]),
        "套路句": Q._graded(W["套路句"], not res["ban_hits"]),
        "句式重复": Q._graded(W["句式重复"], not res["open_dup"] and not res["end_dup"]),
        "转折密度": Q._graded(W["转折密度"], res["turn_density"] >= t_lo,
                           max(0.0, t_lo - res["turn_density"]) / max(t_lo, 1e-6)),
    }


def eval_sample(texts, th, book_dir=None, profile="narrative-driven"):
    cfg = {"dialogue": (20, 55), "sentence_max": 40, "para_avg_max": 180,
           "para_max": 400, "_explicit": set(), "genre": "mystery"}
    rows, dims = [], []
    for name, t in texts:
        card = Q.find_card(book_dir, Path(name).stem) if book_dir else None
        res = Q.analyze(t, cfg, card, thresholds=th, profile=profile, corpus_mode=True)
        rows.append(res)
        dims.append(dims_of(res, th))
    n = len(rows)
    mean_d = {k: round(sum(d[k] for d in dims) / n, 3) for k in W}
    raw = round(sum(mean_d.values()), 2)  # 归一前原始分（满 44）
    norm = round(raw / TOTAL_W * 100, 2)
    # 每一维在章节内的标准差（用于噪声基线）
    std_d = {k: round(statistics.pstdev([d[k] for d in dims]), 3) if n > 1 else 0.0 for k in W}
    means = {
        "avg_para": round(sum(r["avg_para"] for r in rows) / n, 2),
        "turn_density": round(sum(r["turn_density"] for r in rows) / n, 2),
        "ban_hits": sum(1 for r in rows if r["ban_hits"]),
        "open_dup": sum(1 for r in rows if r["open_dup"]),
        "end_dup": sum(1 for r in rows if r["end_dup"]),
        "card": sum(1 for r in rows if r["card_ok"]),
        "ratio": round(sum(r["ratio"] for r in rows) / n, 2),
    }
    return {"n": n, "dims": mean_d, "std": std_d, "raw": raw, "norm": norm, "means": means}


def main():
    th = SP.load_profile("narrative-driven")
    samples = {}
    for name, d, prof, has_cards in BOOKS:
        texts = load_book(d)
        if not texts:
            print(f"!! {name} 无可用章节"); continue
        bd = d if (has_cards and name.startswith("我们的")) else None
        if name.startswith("我们的"):
            bd = OURS
        samples[name] = {"kind": "pos", "base": eval_sample(texts, th, bd, prof)}
        if name == "七楼的灯":
            samples["七楼的灯·章序打乱"] = {"kind": "neg", "base": eval_sample(shuffle_chapters(texts), th)}
            samples["七楼的灯·段序打乱"] = {"kind": "neg", "base": eval_sample(shuffle_paras(texts), th)}
            samples["七楼的灯·句序打乱"] = {"kind": "neg", "base": eval_sample(shuffle_sentences(texts), th)}
    samples["AI腔劣质(构造)"] = {"kind": "neg", "base": eval_sample([(f"ai{i}.md", t) for i, t in enumerate(AI_SLOP)], th)}

    # ---- A. 每样本分数
    print("=" * 118)
    print("A. 逐样本：五维得分均值 / 归一前原始分 44 制 / 归一后百分制")
    print("=" * 118)
    print(f"{'样本':<20}{'章':>3}" + "".join(f"{k:>8}" for k in W) + f"{'raw/44':>9}{'norm':>8}")
    for k, s in samples.items():
        b = s["base"]
        print(f"{k:<20}{b['n']:>3}" + "".join(f"{b['dims'][d]:>8}" for d in W)
              + f"{b['raw']:>9}{b['norm']:>8}")

    # ---- B. 删除基线
    print()
    print("=" * 118)
    print("B. 删除某项：raw（未归一）与 norm（按剩余权重归一），Δ = norm - 现 norm")
    print("=" * 118)
    for k, s in samples.items():
        b = s["base"]
        print(f"[{k}] 现 raw {b['raw']} / norm {b['norm']}")
        for d, w in W.items():
            raw2 = round(b["raw"] - b["dims"][d], 2)
            norm2 = round(raw2 / (TOTAL_W - w) * 100, 2)
            print(f"   -{d:<6} 权重 {w:>2}  dim得分 {b['dims'][d]:>6}  raw {raw2:>7}  norm {norm2:>7}  Δ {round(norm2-b['norm'],2):>7}")

    # ---- C. 正负对照 / 打乱位移
    print()
    print("=" * 118)
    print("C. 每维正向均值 vs 负样本；打乱位移（原始分，非归一）")
    print("=" * 118)
    pos = [k for k, s in samples.items() if s["kind"] == "pos"]
    neg = [k for k, s in samples.items() if s["kind"] == "neg"]
    print(f"{'指标':<8}{'满权':>4}{'正向均值':>9}{'负向均值':>9}{'Δ(正-负)':>9}{'AI腔':>9}"
          f"{'章乱Δ':>8}{'段乱Δ':>8}{'句乱Δ':>8}{'章节内σ均值':>12}")
    for d in W:
        pm = round(sum(samples[k]["base"]["dims"][d] for k in pos) / len(pos), 3)
        nm = round(sum(samples[k]["base"]["dims"][d] for k in neg) / len(neg), 3)
        ai = samples["AI腔劣质(构造)"]["base"]["dims"][d]
        base = samples["七楼的灯"]["base"]["dims"][d]
        c1 = samples["七楼的灯·章序打乱"]["base"]["dims"][d] - base
        c2 = samples["七楼的灯·段序打乱"]["base"]["dims"][d] - base
        c3 = samples["七楼的灯·句序打乱"]["base"]["dims"][d] - base
        sig = round(sum(samples[k]["base"]["std"][d] for k in pos) / len(pos), 3)
        print(f"{d:<8}{W[d]:>4}{pm:>9}{nm:>9}{round(pm-nm,3):>9}{ai:>9}"
              f"{round(c1,3):>8}{round(c2,3):>8}{round(c3,3):>8}{sig:>12}")

    # ---- D. 逐书逐维（看是否零方差）
    print()
    print("=" * 118)
    print("D. 四本热书+我们成书 的单项得分（分层能力）")
    print("=" * 118)
    books = ["七楼的灯", "序列公路求生", "脑内特搜组", "悬案大用2", "开局被甩(对话驱动)", "我们的成书(玄幻)", "被圣女推倒(跨题材)"]
    print(f"{'指标':<8}" + "".join(f"{b[:9]:>11}" for b in books) + f"{'极差':>8}{'样本数':>7}")
    for d in W:
        vals = [samples[b]["base"]["dims"][d] for b in books if b in samples]
        rng = round(max(vals) - min(vals), 3) if vals else 0
        ndist = len({round(v, 2) for v in vals})
        print(f"{d:<8}" + "".join(f"{v:>11}" for v in vals) + f"{rng:>8}{ndist:>7}")

    result = {"weights": W, "total_w": TOTAL_W,
              "thresholds": {k: v for k, v in th.items() if not k.startswith("_")},
              "samples": {k: v["base"] for k, v in samples.items()},
              "kinds": {k: v["kind"] for k, v in samples.items()}}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nJSON: {OUT}")


if __name__ == "__main__":
    main()
