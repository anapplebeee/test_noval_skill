#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
style_profiles.py — 门禁分型与阈值推导（2026-11-05 第二轮）

解决的问题：旧门禁用一套"对话 20%-55%、连叙 ≤7 段"的爽文口径去量所有书，
叙述驱动的热书（《七楼的灯》对话 8.6%、连叙最长 188 段）必然 FAIL——
是尺子错了，不是书错了。

本模块做三件事：

  1. 分型：`dialogue-driven` / `narrative-driven` / `mixed`。
     由题材包默认 + 目标书实测对话均值决定（实测优先）。
  2. 阈值推导：每个参数都从目标书**逐章实测分布**取分位数，并记录样本量。
     不再允许拍脑袋常数。推导规则见 `references/52-style-profile.md`。
  3. 口径加载：阈值可落盘为 JSON（`references/style-profiles/<profile>.json`），
     门禁按分型读取；JSON 缺失时退回本文件内的同源先验（由同一推导脚本产出）。

推导规则（n = 逐章样本数，要求 n ≥ 5）：
  * 双侧区间（对话占比 / 比喻密度 / 转折密度）= [P10, P90]
  * 单侧上界（平均句长 / 平均段长）= P90
  * 极端值上界（单段最长 / 连续无对话段）= P90 × 1.2（小样本留安全系数）
  * 套路词上限 = 每千字命中次数的 P90（总结腔仍为 0，不参与推导）
  * 句式重复上限 = max(3, P90(单章最大重复次数))
  * 钩子类型分布 = 逐章钩子类型计数（结构档案 hook 列，n=章数）

用法:
    python style_profiles.py --build <语料目录> --profile narrative-driven \
        --book "七楼的灯" --platform "番茄小说" --hook-table <结构档案.md> \
        --out references/style-profiles/narrative-driven.json
    python style_profiles.py --show narrative-driven
"""

import json
import math
import re
import sys
from pathlib import Path

PROFILES = ("dialogue-driven", "narrative-driven", "mixed")

# 题材包 → 默认分型；实际分型再由目标书实测对话均值修正（见 detect_profile）
GENRE_PROFILE_DEFAULTS = {
    "mystery": "narrative-driven",
    "scifi": "narrative-driven",
    "historical": "mixed",
    "fantasy": "mixed",
    "urban-growth": "dialogue-driven",
    "romance": "dialogue-driven",
    "infinite": "mixed",
}

MIN_SAMPLE = 5  # 推导阈值的最少章数
MIN_CHAPTER_CJK = 800  # 单章完整样本下限（低于此为试读尾巴/目录页，不参与统计）

# 兜底先验：由 build 脚本对目标书实测产出。JSON 缺失时使用。
# 数值来源见 references/style-profiles/*.json 的 derivation 字段。
PROFILE_PRIORS = {
    "narrative-driven": {
        "dialogue": [1.8, 22.1], "sentence_max": 31.2, "para_avg_max": 47.4,
        "para_max": 300, "narration_run_max": 200,
        "metaphor": [3.1, 6.9], "turn_density": [1.9, 4.7],
        "open_dup_max": 5, "end_dup_max": 5,
        "ban_per_1k": {"这一刻": 0.6, "不禁": 0.2, "仿佛": 2.0, "似乎": 0.4,
                       "无声地": 0.3, "默默地": 0.2, "不是…而是…": 0.4},
        "hook_types": ["宣言", "悬置", "禁令", "悬念", "新钩"],
        "hook_distribution": {"宣言": 0.5, "悬置": 0.4, "禁令": 0.03,
                              "悬念": 0.03, "新钩": 0.03},
        "derivation": {"book": "七楼的灯", "sample_n": 10, "method": "P10-P90 / P90 / P90×1.2"},
    },
    "dialogue-driven": {
        "dialogue": [20.0, 55.0], "sentence_max": 40.0, "para_avg_max": 180.0,
        "para_max": 400, "narration_run_max": 7,
        "metaphor": [0.5, 4.0], "turn_density": [2.0, 6.0],
        "open_dup_max": 3, "end_dup_max": 3,
        "ban_per_1k": {"这一刻": 1.0, "不禁": 1.0, "仿佛": 0.0, "似乎": 0.0,
                       "无声地": 1.0, "默默地": 1.0, "不是…而是…": 2.0},
        "hook_types": ["宣言", "悬置", "疑问", "禁令", "新钩"],
        "hook_distribution": {"宣言": 0.4, "悬置": 0.3, "疑问": 0.2,
                              "禁令": 0.05, "新钩": 0.05},
        "derivation": {"book": "（爽文旧校准）", "sample_n": 0, "method": "2026-11-04 旧口径"},
    },
    "mixed": {
        "dialogue": [8.0, 40.0], "sentence_max": 40.0, "para_avg_max": 120.0,
        "para_max": 400, "narration_run_max": 20,
        "metaphor": [1.0, 6.5], "turn_density": [1.5, 6.0],
        "open_dup_max": 4, "end_dup_max": 4,
        "ban_per_1k": {"这一刻": 0.8, "不禁": 0.5, "仿佛": 1.0, "似乎": 0.3,
                       "无声地": 0.5, "默默地": 0.5, "不是…而是…": 1.0},
        "hook_types": ["宣言", "悬置", "疑问", "禁令", "悬念", "新钩"],
        "hook_distribution": {"宣言": 0.35, "悬置": 0.35, "疑问": 0.15,
                              "禁令": 0.05, "悬念": 0.05, "新钩": 0.05},
        "derivation": {"book": "（两型并集中位）", "sample_n": 0, "method": "合并先验"},
    },
}

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{1,500})[”\"」』]")
SENT_SPLIT = re.compile(r"[。！？!?…\n]+")

BAN_TERMS = ["这一刻", "不禁", "仿佛", "似乎", "无声地", "默默地", "不是…而是…"]
BAN_ABSOLUTE = ["总的来说", "综上所述", "值得注意的是", "不难看出", "众所周知"]

HOOK_BAN = ("别", "不要", "不许", "不准", "禁止", "停下", "关好", "拉上", "删了")
HOOK_NEW = ("新的", "第二次", "另一个", "另一张", "又一张", "下一条", "下一个", "又来", "还有一个人")
HOOK_SUSPEND = ("还没", "没有", "不知", "消失", "空了", "黑着", "看不见", "没再", "一动不动",
                "背后", "门外", "脚步声", "影子", "呼吸", "等待", "灯还亮", "并没有",
                "看着", "注视", "盯着", "停了下来")
HOOK_DECLARE = ("才刚开始", "才刚刚", "刚开始", "一个开始", "永不", "再也", "必须", "一定",
                "正式开始", "无法", "等着", "不会结束", "已经", "还在", "仍在",
                "开始了", "开始", "认定了", "就是")


def cjk_len(text: str) -> int:
    return len(CJK_RE.findall(text))


def percentile(values, q: float) -> float:
    """线性插值分位数（q ∈ [0,1]）。"""
    if not values:
        return 0.0
    s = sorted(values)
    if len(s) == 1:
        return float(s[0])
    pos = (len(s) - 1) * q
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return float(s[lo])
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def classify_hook(tail: str) -> str:
    """章末钩子类型：疑问 / 禁令 / 新钩 / 宣言 / 悬置 / 平收。

    只读最后 200 字的语义标记，不依赖题材；类型集合由分型阈值决定，
    门禁不强制某一种收尾方式。网文单章多以短句/台词收束，短收默认视为「宣言」，
    只有长段平铺、没有落点时才判「平收」。
    """
    raw = re.sub(r"[ \t]+", "", tail)[-200:]
    t = re.sub(r"\s+", "", raw)
    if not t:
        return "平收"
    sentences = [s for s in re.split(r"[。！？!?…]", t) if s.strip()]
    final = sentences[-1] if sentences else t
    if "？" in final or "?" in final:
        return "疑问"
    if any(w in final for w in HOOK_BAN):
        return "禁令"
    if any(w in final for w in HOOK_NEW):
        return "新钩"
    if any(w in final for w in HOOK_DECLARE):
        return "宣言"
    if any(w in final for w in HOOK_SUSPEND):
        return "悬置"
    # 兜底：最后一句是短句（≤45 汉字）视为有落点的收束，长句平铺判平收
    if cjk_len(final) <= 45:
        return "宣言"
    return "平收"


def detect_profile(genre: str | None, dialogue_mean: float | None = None) -> str:
    """题材包默认 + 目标书实测对话均值（实测优先，阈值见 52-style-profile.md）。"""
    default = GENRE_PROFILE_DEFAULTS.get(genre or "", "mixed")
    if dialogue_mean is None:
        return default
    if dialogue_mean < 12.0:
        return "narrative-driven"
    if dialogue_mean >= 18.0:
        return "dialogue-driven"
    return "mixed" if default == "mixed" else default


def derive_thresholds(rows: list[dict], hook_counts: dict | None = None) -> dict:
    """从逐章指标推导阈值。rows 每项需含 ratio/avg_sentence/avg_para/max_para/
    narration_run/metaphor_density/turn_density/ban_per_1k/open_dup_max/end_dup_max。"""
    n = len(rows)
    if n < MIN_SAMPLE:
        raise ValueError(f"样本量 {n} < {MIN_SAMPLE}，不足以推导阈值（至少需要 {MIN_SAMPLE} 章逐章实测）")
    q = lambda key, p: round(percentile([float(r.get(key, 0)) for r in rows], p), 2)

    def ban_p90(term):
        vals = [float(r.get("ban_per_1k", {}).get(term, 0)) for r in rows]
        return round(max(0.0, percentile(vals, 0.9)), 3)

    # 钩子类型/分布：只统计有明确落点的类型（「平收」= 无钩子，不进入目标分布，
    # 否则会把「章末没钩子」当成合法目标）。
    valid = {k: v for k, v in (hook_counts or {}).items() if k != "平收" and v > 0}
    hook_total = sum(valid.values())
    th = {
        "dialogue": [q("ratio", 0.10), q("ratio", 0.90)],
        "sentence_max": max(1.0, q("avg_sentence", 0.90)),
        "para_avg_max": max(1.0, q("avg_para", 0.90)),
        "para_max": max(1.0, round(q("max_para", 0.90) * 1.2, 1)),
        "narration_run_max": max(1, int(round(q("narration_run", 0.90) * 1.2))),
        "metaphor": [q("metaphor_density", 0.10), q("metaphor_density", 0.90)],
        "turn_density": [q("turn_density", 0.10), q("turn_density", 0.90)],
        "open_dup_max": max(3, int(round(q("open_dup_max", 0.90)))),
        "end_dup_max": max(3, int(round(q("end_dup_max", 0.90)))),
        "ban_per_1k": {t: ban_p90(t) for t in BAN_TERMS},
        "hook_types": sorted(valid.keys()),
        "hook_distribution": ({k: round(v / hook_total, 4) for k, v in valid.items()}
                              if hook_total else {}),
    }
    return th


def load_profile(profile: str, path: str | None = None) -> dict:
    """读取分型阈值：显式 JSON > references/style-profiles/<profile>.json > 内置先验。"""
    if profile not in PROFILES:
        raise ValueError(f"未知分型 {profile}，必须是 {'/'.join(PROFILES)} 之一")
    candidates = []
    if path:
        candidates.append(Path(path))
    candidates.append(Path(__file__).resolve().parent.parent / "references" / "style-profiles" / f"{profile}.json")
    for p in candidates:
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
            th = data.get("thresholds", data)
            th["_source"] = str(p)
            th["_profile"] = profile
            deriv = dict(data.get("derivation") or {})
            deriv.setdefault("sample_n", data.get("sample_n"))
            deriv.setdefault("book", data.get("book"))
            deriv.setdefault("platform", data.get("platform"))
            th["_derivation"] = deriv
            th.setdefault("hook_types", PROFILE_PRIORS[profile]["hook_types"])
            th.setdefault("hook_distribution", PROFILE_PRIORS[profile]["hook_distribution"])
            return th
    th = dict(PROFILE_PRIORS[profile])
    th["_source"] = "built-in-prior"
    th["_profile"] = profile
    th["_derivation"] = th.get("derivation", {})
    return th


def legacy_thresholds(cfg: dict) -> dict:
    """旧口径（对话驱动爽文校准），供 measure_prose_metrics 等兼容调用。"""
    th = dict(PROFILE_PRIORS["dialogue-driven"])
    th["dialogue"] = tuple(cfg.get("dialogue", th["dialogue"]))
    th["sentence_max"] = cfg.get("sentence_max", th["sentence_max"])
    th["para_avg_max"] = cfg.get("para_avg_max", th["para_avg_max"])
    th["para_max"] = cfg.get("para_max", th["para_max"])
    th["_source"] = "legacy"
    th["_profile"] = "dialogue-driven"
    th["_derivation"] = {"method": "旧口径"}
    return th


def _row_from_analysis(text: str, res: dict) -> dict:
    """把 analyze() 的结果整理成推导所需的一行（含每千字套路词密度）。"""
    total = res["total"] or 1
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    ban = {}
    for term in BAN_TERMS:
        if term == "不是…而是…":
            n = len(re.findall(r"不是[^。\n]{0,30}?而是", body))
        else:
            n = body.count(term)
        ban[term] = round(n / total * 1000, 3)
    opens = {}
    for p in [x.strip() for x in re.split(r"\n\s*\n|\n", body) if cjk_len(x) >= 1]:
        head = p[:4]
        if cjk_len(head) >= 3:
            opens[head] = opens.get(head, 0) + 1
    ends = {}
    for s in [x for x in SENT_SPLIT.split(body) if cjk_len(x) >= 2]:
        t6 = s.strip()[-6:]
        if len(t6) >= 6:
            ends[t6] = ends.get(t6, 0) + 1
    return {
        "ratio": res["ratio"], "avg_sentence": res["avg_sentence"],
        "avg_para": res["avg_para"], "max_para": res["max_para"],
        "narration_run": res["narration_run"], "metaphor_density": res["metaphor_density"],
        "turn_density": res["turn_density"],
        "ban_per_1k": ban,
        "open_dup_max": max(opens.values()) if opens else 0,
        "end_dup_max": max(ends.values()) if ends else 0,
        "hook_type": classify_hook(text[-220:]),
    }


def measure_corpus(corpus_dir: str, config_path: str | None = None) -> list[dict]:
    """逐章实测（复用 measure_prose_metrics 的同口径指标）。"""
    import measure_prose_metrics as M  # 延迟导入，避免与脚本入口循环
    from check_chapter_quality import read_config
    cfg, _ = read_config(Path(config_path) if config_path else None)
    rows = []
    for f in sorted(Path(corpus_dir).glob("*.md")):
        text = f.read_text(encoding="utf-8", errors="replace")
        if cjk_len(text) < MIN_CHAPTER_CJK:   # 跳过目录页/200 字试读尾巴
            continue
        base = M.metrics_one(f, cfg, None)
        row = _row_from_analysis(text, base)
        row["chapter"] = f.name
        rows.append(row)
    return rows


def hook_counts_from_table(profile_path: str) -> dict:
    """从结构档案的 hook 列统计钩子类型分布（n = 表内章数）。"""
    text = Path(profile_path).read_text(encoding="utf-8", errors="replace")
    counts = {}
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or not re.fullmatch(r"\d+", cells[0]):
            continue
        hook = next((c for c in cells[4:6] if c in ("宣言", "悬置", "疑问", "禁令", "悬念", "新钩", "平收")), None)
        if hook:
            counts[hook] = counts.get(hook, 0) + 1
    return counts


def build(corpus_dir: str, profile: str, book: str, platform: str,
          hook_table: str | None, config_path: str | None) -> dict:
    rows = measure_corpus(corpus_dir, config_path)
    if not rows:
        raise ValueError(f"{corpus_dir} 下没有可用章节（需 >50 汉字）")
    hooks = hook_counts_from_table(hook_table) if hook_table else {}
    if not hooks:
        # 钩子分布同样从目标书实测推导：用与门禁同一套 classify_hook 统计逐章末句，
        # 保证「推导尺子」和「判定尺子」是同一把（见 references/52-style-profile.md）。
        for r in rows:
            h = r.get("hook_type") or "平收"
            hooks[h] = hooks.get(h, 0) + 1
    th = derive_thresholds(rows, hooks)
    if not th.get("hook_distribution"):
        # 目标书全部「平收」或没有可统计钩子时，沿用同分型先验（不把无钩子当目标）
        th["hook_types"] = PROFILE_PRIORS[profile]["hook_types"]
        th["hook_distribution"] = PROFILE_PRIORS[profile]["hook_distribution"]
    dialogue_mean = round(sum(r["ratio"] for r in rows) / len(rows), 2)
    data = {
        "profile": profile,
        "book": book,
        "platform": platform,
        "sample_n": len(rows),
        "dialogue_mean": dialogue_mean,
        "derivation": {
            "method": "逐章实测分位数：双侧 P10-P90；单侧上界 P90；极端值 P90×1.2；"
                      "套路词 P90/千字；重复 max(3,P90)",
            "sample": [r["chapter"] for r in rows],
            "min_sample": MIN_SAMPLE,
            "hook_source": hook_table or "corpus(classify_hook)",
            "hook_counts": hooks,
        },
        "observed": {
            k: {"min": round(min(r[k] for r in rows), 2),
                "p10": round(percentile([r[k] for r in rows], .10), 2),
                "p50": round(percentile([r[k] for r in rows], .50), 2),
                "p90": round(percentile([r[k] for r in rows], .90), 2),
                "max": round(max(r[k] for r in rows), 2),
                "mean": round(sum(r[k] for r in rows) / len(rows), 2)}
            for k in ("ratio", "avg_sentence", "avg_para", "max_para",
                      "narration_run", "metaphor_density", "turn_density")
        },
        "thresholds": th,
    }
    return data


def main() -> int:
    args = sys.argv[1:]
    if "--show" in args:
        i = args.index("--show")
        prof = args[i + 1] if i + 1 < len(args) else "narrative-driven"
        print(json.dumps(load_profile(prof), ensure_ascii=False, indent=2))
        return 0
    if "--build" not in args:
        print(__doc__)
        return 2
    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            return args[i + 1] if i + 1 < len(args) else default
        return default
    corpus = opt("--build")
    profile = opt("--profile", "narrative-driven")
    book = opt("--book", Path(corpus).name)
    platform = opt("--platform", "未知")
    hook_table = opt("--hook-table")
    out = opt("--out")
    cfg = opt("--config")
    data = build(corpus, profile, book, platform, hook_table, cfg)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text + "\n", encoding="utf-8")
        print(f"已写入 {out}（样本 {data['sample_n']} 章，对话均值 {data['dialogue_mean']}%）")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
