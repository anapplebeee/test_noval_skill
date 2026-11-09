#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十一轮：节拍项消融实验（V0 细拍 / V1 粗拍 / V2 删项）。

结论：节拍项无正收益、打乱负样本判别力不通过 → 已从正式评分器删除。
本脚本是节拍词表与三变体的**唯一留存处**（细拍作历史归档、粗拍作备选记录），
正式评分 `measure_structure_similarity.py` 只算功能 30 + 关系 25 + 曲线 20（75 分制）。

只读评测，不改任何门禁或权重；V2 的"75 分制 → 100 分制"只是尺度换算。
产物：逐本矩阵、边际贡献、Spearman、打乱负样本、粗拍 vs 细拍稳定性。

用法: python scripts/beat_ablation.py [--seeds 5] [--json _work/r11_ablation.json]
"""

import argparse
import copy
import json
import math
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_structure_similarity as M  # noqa: E402

BOOKS = [
    {"name": "玄幻《灵起凡尘》", "a": "_validation_fantasy/baseline-structure.md",
     "b": "_work/r9-fantasy-B.md", "same_source": True,
     "note": "自建基线书，A/B 同源，属弱样本"},
    {"name": "悬疑《七楼的灯》", "a": "_structure_profile/qld.md",
     "b": "_work/r9-mystery-B.md", "same_source": False, "note": "真实书"},
    {"name": "科幻《序列公路求生》", "a": "_structure_profile/seq-survival.md",
     "b": "_work/r9-scifi-B.md", "same_source": False, "note": "真实书"},
    {"name": "悬疑《脑内特搜组》", "a": "_structure_profile/nstsz.md",
     "b": "_work/r9-nstsz-B.md", "same_source": False,
     "note": "真实书；其历史 before 为自环节拍"},
    {"name": "悬疑《脑内特搜组》·自环对照", "a": "_structure_profile/nstsz.md",
     "b": "_work/r9-nstsz-B-raw.md", "same_source": True,
     "note": "输入=目标节拍，用于验证自环检测"},
]

# 第十一轮 V0 细拍词表（第十轮定稿：16 桶，含 日常/内省）。仅作归档，不再参与正式评分。
BEAT_ARCH = [
    ("察觉", ("目击", "看见", "现场", "窗后", "人影", "影子", "有东西", "看我",
             "盯着", "注视", "对视", "抬头", "回头", "被注视")),
    ("验证", ("校验", "验证", "比对", "核对", "计数", "规律", "三验", "墨龄",
             "纸批", "笔压", "测谎", "回放", "辨认", "复检")),
    ("反常", ("反常", "倒置", "漏洞", "悖论", "空帧", "空无", "空的", "缺失",
             "未寻获", "失踪", "没有", "却", "不符")),
    ("警告", ("警告", "短信", "禁令", "封口", "否认", "别", "禁", "二信")),
    ("取证", ("查", "翻出", "检索", "调阅", "档案", "取证", "布点", "安装",
             "装", "买", "雇", "潜入", "接入", "追", "走访", "询问", "审")),
    ("侵入", ("侵入", "自启", "自动", "越界", "扩散", "逼近", "封锁", "停靠",
             "开窗", "打开", "自己开")),
    ("代价", ("代价", "失眠", "怀疑", "脆弱", "停职", "降权", "受限", "恐惧",
             "心梗", "灭口", "封", "隐私")),
    ("揭示", ("揭示", "确认", "身份", "名单", "证词", "时间锚", "历史", "查到",
             "发现", "得知", "说", "证实", "细节")),
    ("对抗", ("对峙", "逼问", "质问", "摊牌", "冲突", "宣战", "追捕", "逃",
             "交手", "僵持")),
    ("转折", ("反转", "原来", "其实", "伪造", "伪装", "假的", "镜像", "离职",
             "背叛", "倒置")),
    ("回收", ("回收", "复现", "重合", "旧档", "同一", "编号", "签名", "遗体",
             "尸体", "病历", "也值过", "也做过", "缺失")),
    ("收束", ("收束", "交接", "新钩", "余韵", "闭合", "结束", "最后")),
    ("日常", ("日常", "起居", "吃饭", "睡觉", "闲聊", "散步", "作息", "例行",
             "平常", "晒太阳")),
    ("过渡", ("过渡", "等待", "守", "巡楼", "走访", "准备", "记录", "熬夜",
             "值夜", "加班", "计数")),
    ("内省", ("内省", "自省", "回想", "回忆", "心里", "念头", "想着", "暗自")),
    ("情绪", ("情绪", "恐惧", "呼吸", "悬置", "冷", "笑", "哭", "松", "释然",
             "温暖", "获救", "团聚", "安心", "悲悯", "压力")),
]

# V1：4 条题材无关粗拍（铺垫 / 升级 / 对抗 / 回收），全库统一词表。
# 顺序即优先级；不匹配任何键时回退到"铺垫"（粗拍必须只有 4 类）。
COARSE_BEATS = [
    ("对抗", ("对抗", "对峙", "逼问", "质问", "摊牌", "冲突", "宣战", "追捕",
              "逃", "交手", "僵持", "侵入", "越界", "扩散", "逼近", "封锁", "停靠",
              "自启", "自动", "代价", "失眠", "怀疑", "脆弱", "停职", "降权",
              "受限", "恐惧", "灭口", "心梗", "隐私", "封禁", "封杀")),
    ("回收", ("回收", "复现", "重合", "旧档", "同一", "编号", "签名", "遗体",
              "尸体", "病历", "收束", "交接", "余韵", "闭合", "结束", "最后", "新钩")),
    ("升级", ("揭示", "确认", "身份", "名单", "证词", "时间锚", "历史", "查到",
              "发现", "得知", "证实", "细节", "反常", "倒置", "漏洞", "悖论",
              "空帧", "空无", "空的", "缺失", "失踪", "没有", "不符", "转折",
              "反转", "原来", "其实", "伪造", "伪装", "假的", "镜像", "背叛", "离职")),
    ("铺垫", ("察觉", "目击", "看见", "现场", "窗后", "人影", "影子", "有东西",
              "注视", "抬头", "回头", "验证", "校验", "比对", "核对", "计数",
              "规律", "测谎", "回放", "辨认", "警告", "短信", "禁令", "封口",
              "否认", "取证", "查", "翻出", "检索", "调阅", "档案", "布点",
              "安装", "走访", "询问", "审", "等待", "守", "巡", "准备", "记录",
              "日常", "起居", "吃饭", "睡觉", "闲聊", "散步", "作息", "例行",
              "平常", "过渡", "熬夜", "值夜", "加班", "内省", "自省", "回想",
              "回忆", "心里", "念头", "情绪", "呼吸", "悬置", "笑", "哭", "释然",
              "温暖", "获救", "团聚", "安心", "悲悯", "压力")),
]

BEAT_MODES = ("fine", "coarse")


def _beat_arch(token: str) -> str:
    for arch, keys in BEAT_ARCH:
        if any(k in token for k in keys):
            return arch
    return token.strip()


def _beat_coarse(token: str) -> str:
    """V1 粗拍：任意节拍词 → 铺垫 / 升级 / 对抗 / 回收（四选一，必有归属）。"""
    for arch, keys in COARSE_BEATS:
        if any(k in token for k in keys):
            return arch
    return "铺垫"


def _beat_tokens(chs: list[dict]) -> list[str]:
    return [x.strip() for c in chs
            for x in re.split(r"[>＞、;；]", c.get("beat", "")) if x.strip()]


def beats(chs: list[dict], mode: str = "fine") -> list[str]:
    fn = _beat_arch if mode == "fine" else _beat_coarse
    return [fn(x) for x in _beat_tokens(chs)]


def beat_layer(pa: dict, pb: dict, mode: str = "fine") -> dict:
    """节拍层（25 分）：LCS 相似度；输入节拍与目标节拍同集时标为无效。"""
    ba, bb = beats(pa["chapters"], mode), beats(pb["chapters"], mode)
    lcs = M.lcs_len(ba, bb)
    sim = 2 * lcs / (len(ba) + len(bb)) if ba and bb else 0.0
    raw_a, raw_b = _beat_tokens(pa["chapters"]), _beat_tokens(pb["chapters"])
    self_loop = bool(raw_a and raw_b and M.multiset_f1(raw_a, raw_b) >= 0.999)
    return {"score": round(sim * 25, 2), "similarity": round(sim * 100, 2),
            "lcs": lcs, "self_loop": self_loop, "valid": not self_loop}


def spearman(x: list[float], y: list[float]) -> float:
    n = len(x)
    if n < 3:
        return 0.0

    def rank(v):
        order = sorted(range(n), key=lambda i: v[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r

    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((rx[i] - mx) * (ry[i] - my) for i in range(n))
    dx = math.sqrt(sum((v - mx) ** 2 for v in rx))
    dy = math.sqrt(sum((v - my) ** 2 for v in ry))
    return num / (dx * dy) if dx and dy else 0.0


def std(v: list[float]) -> float:
    if len(v) < 2:
        return 0.0
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / len(v))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--json", default="_work/r11_ablation.json")
    args = ap.parse_args()

    matrix, rows = {}, []
    for book in BOOKS:
        pa = M.parse_profile(book["a"])
        pb = M.parse_profile(book["b"])
        base = M.evaluate_profiles(pa, pb, path_a=book["a"], path_b=book["b"])
        rec = {"name": book["name"], "note": book["note"],
               "same_source": book["same_source"],
               "variants": {"none": {"raw": base["structure_raw"],
                                     "score": base["structure_similarity"],
                                     "beat_score": None, "beat_sim": None,
                                     "beat_valid": True, "self_loop": False,
                                     "fun": base["items"]["功能序列"]["score"],
                                     "rel": base["items"]["关系网"]["score"],
                                     "arc": base["items"]["升级曲线"]["score"]}}}
        for mode in BEAT_MODES:
            bt = beat_layer(pa, pb, mode)
            rec["variants"][mode] = {
                "raw": round(base["structure_raw"] + bt["score"], 2),
                "score": round(base["structure_raw"] + bt["score"], 2),
                "beat_score": bt["score"], "beat_sim": bt["similarity"],
                "beat_valid": bt["valid"], "self_loop": bt["self_loop"],
                "fun": base["items"]["功能序列"]["score"],
                "rel": base["items"]["关系网"]["score"],
                "arc": base["items"]["升级曲线"]["score"],
            }
        rows.append(rec)

    # 打乱负样本：随机打乱 A 的章节顺序，节拍层应显著下降
    shuffle = {}
    for book in BOOKS:
        pa0 = M.parse_profile(book["a"])
        pb = M.parse_profile(book["b"])
        out = {}
        for mode in BEAT_MODES:
            normal = beat_layer(pa0, pb, mode)["similarity"]
            vals = []
            for seed in range(args.seeds):
                pa = copy.deepcopy(pa0)
                random.Random(seed).shuffle(pa["chapters"])
                vals.append(beat_layer(pa, pb, mode)["similarity"])
            mean = sum(vals) / len(vals)
            out[mode] = {"normal": normal, "shuffled_mean": round(mean, 2),
                         "drop": round(normal - mean, 2),
                         "shuffled_range": [round(min(vals), 2), round(max(vals), 2)]}
        shuffle[book["name"]] = out

    # 汇总
    valid = [r for r in rows if r["variants"]["fine"]["beat_valid"]]
    summary = {
        "n_books": len(rows),
        "n_valid_beat": len(valid),
        "spearman_beat_vs_total": round(spearman(
            [r["variants"]["fine"]["beat_score"] for r in valid],
            [r["variants"]["fine"]["score"] for r in valid]), 4),
        "fine_scores": [r["variants"]["fine"]["score"] for r in valid],
        "coarse_scores": [r["variants"]["coarse"]["score"] for r in valid],
        "none_scores": [r["variants"]["none"]["score"] for r in valid],
        "fine_std": round(std([r["variants"]["fine"]["score"] for r in valid]), 2),
        "coarse_std": round(std([r["variants"]["coarse"]["score"] for r in valid]), 2),
        "none_std": round(std([r["variants"]["none"]["score"] for r in valid]), 2),
        "fine_beat_std": round(std([r["variants"]["fine"]["beat_score"] for r in valid]), 2),
        "coarse_beat_std": round(std([r["variants"]["coarse"]["beat_score"] for r in valid]), 2),
    }

    out = {"books": rows, "shuffle": shuffle, "summary": summary}
    Path(args.json).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # 打印矩阵
    print("=" * 96)
    print("① 逐本 × 逐变体矩阵（V2 括号内为 75 分制原始分，括号外为归一分）")
    print("=" * 96)
    print(f"{'书':<26}{'V0细拍':>10}{'V1粗拍':>10}{'V2删项':>14}  {'节拍有效':<10}")
    for r in rows:
        v = r["variants"]
        print(f"{r['name']:<26}{v['fine']['score']:>10.2f}{v['coarse']['score']:>10.2f}"
              f"{v['none']['score']:>9.2f}({v['none']['raw']:.2f})"
              f"  {'否(自环)' if not v['fine']['beat_valid'] else '是':<10}")

    print()
    print("=" * 96)
    print("② 边际贡献：V0 − V2（原始 75 制） / V0 − V2（归一 100 制） / 节拍层得分")
    print("=" * 96)
    for r in rows:
        v = r["variants"]
        m_raw = v["fine"]["raw"] - v["none"]["raw"]
        m_norm = v["fine"]["score"] - v["none"]["score"]
        print(f"{r['name']:<26} 原始 {m_raw:>+7.2f}   归一 {m_norm:>+7.2f}   "
              f"节拍 {v['fine']['beat_score'] if v['fine']['beat_score'] is not None else 0:>6.2f}"
              f"/25  {'' if v['fine']['beat_valid'] else '（无效，不计入）'}")

    print()
    print("=" * 96)
    print(f"③ 打乱负样本（A 章节顺序随机打乱，{args.seeds} 个种子）——节拍相似度应显著下降")
    print("=" * 96)
    print(f"{'书':<26}{'V0正常':>9}{'V0打乱':>9}{'V0跌幅':>9}{'V1正常':>9}{'V1打乱':>9}{'V1跌幅':>9}")
    for name, s in shuffle.items():
        f, c = s["fine"], s["coarse"]
        print(f"{name:<26}{f['normal']:>9.2f}{f['shuffled_mean']:>9.2f}{f['drop']:>+9.2f}"
              f"{c['normal']:>9.2f}{c['shuffled_mean']:>9.2f}{c['drop']:>+9.2f}")

    print()
    print("=" * 96)
    print("④ 汇总")
    print("=" * 96)
    for k, val in summary.items():
        print(f"  {k}: {val}")
    print(f"\n  明细已写入 {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
