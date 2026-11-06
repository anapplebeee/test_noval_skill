#!/usr/bin/env python3
"""
check_chapter_quality.py — 正文质量硬闸（check_all 第 19 项 · 2026-11-04 新增）

解决的问题：旧 18 项门禁只拦「连续性/格式/词频」，不拦「写得好不好」，
导致字数达标即可放行（验证批次 5 章对话占比 11.4%-24.5%、章末靠氛围收尾）。

七项可度量检查（口径见 references/48-style-quality-spec.md）：

  1. 对话占比     低于书配置下限 → FAIL（不再是 WARN）
  2. 平均句长     每句汉字均值 > 上限（默认 40）→ FAIL
  3. 平均段长     每段汉字均值 > 上限（默认 180）、单段 > 400 → FAIL
  4. 连续叙述     连续 ≥5 段无对话 → FAIL
  5. 章末钩子     末尾 200 字无「？」且无钩子信号 → FAIL
  6. AI 套路句    黑名单命中超限 → FAIL
  7. 三要素卡     缺 reports/<章>-draft-plot.md 或 目标/阻碍/代价 不全 → FAIL
  8. 句式重复     段首 4 字重复 ≥3 次 / 句尾 6 字重复 ≥3 次 → FAIL

用法:
    python check_chapter_quality.py --all <章节目录> --book-dir <书目录>
    python check_chapter_quality.py --all <章节目录> --book-dir <书目录> --json
    python check_chapter_quality.py --all <章节目录> --book-dir <书目录> --report
        # --report 额外输出逐章指标（供 A/B 对照，不改变判定）

退出码:
    0 全部通过；1 存在 FAIL；2 用法/路径错误

参数来源优先级：命令行 > book-config.md > 内置默认（见 SPEC 常量）。
"""

import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style_profiles as SP  # noqa: E402

# ---------------------------------------------------------------- 默认口径
# 2026-11-05：门禁改为「分型阈值」。以下常量为 dialogue-driven 旧口径的兜底值，
# 实际阈值由 style_profiles 按目标书实测分布推导（见 references/52-style-profile.md）。
DIALOGUE_DEFAULT = (20, 55)     # 对话占比区间（%）；书配置可覆盖
SENTENCE_MAX = 40               # 平均句长上限（汉字/句）
PARA_AVG_MAX = 180              # 平均段长上限（汉字/段）
PARA_MAX = 400                  # 单段上限
NARRATION_RUN = 8               # 连续无对话段上限（旧爽文口径）
HOOK_WINDOW = 200               # 章末钩子检查窗口（字符）

BAN_ABSOLUTE = ["总的来说", "综上所述", "值得注意的是", "不难看出", "众所周知"]
# 旧口径按章上限；分型阈值启用后改用「每千字密度上限」（从目标书 P90 推导）
BAN_LIMIT = {
    "这一刻": 1,
    "不禁": 1,
    "仿佛": 0,
    "似乎": 0,
    "无声地": 1,
    "默默地": 1,
}
HOOK_SIGNALS = [
    "？", "?", "突然", "忽然", "敲门", "电话", "短信", "消息", "门口", "门外",
    "血", "枪", "刀", "声音", "脚步声", "谁", "为什么", "还没", "明天", "三天",
    "账本", "钥匙", "照片", "名字", "名单", "录像", "监控", "背后", "低头看",
]
TURN_WORDS = re.compile(r"(?:但|却|然而|反而|偏偏|结果|不料|没想到|谁知|才|终于)")
RUBRIC_MIN = 75
# 数值化 rubric（0-100）：每维权重；维度内按超出幅度线性扣分（不再是"差 1 分扣满"）
RUBRIC_WEIGHTS = {
    "对话区间": 14,
    "句长": 9,
    "段长": 9,
    "连叙密度": 7,
    "章末钩子": 10,
    "钩子类型": 8,
    "比喻密度": 8,
    "三要素卡": 14,
    "套路句": 10,
    "句式重复": 7,
    "转折密度": 4,
}
HOOK_TYPES = ("宣言", "悬置", "疑问", "禁令", "悬念", "新钩", "平收")



def cjk_len(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def strip_md(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln and not ln.startswith("#"))


QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{1,500})[”\"」』]")


GENRE_PACKS = {"urban-growth", "romance", "mystery", "fantasy", "historical", "scifi", "infinite"}


def read_config(path: Path | None):
    """从 book-config.md 读取口径与题材包；缺失则用默认口径但题材判 FAIL。"""
    cfg = {"dialogue": DIALOGUE_DEFAULT, "sentence_max": SENTENCE_MAX,
           "para_avg_max": PARA_AVG_MAX, "para_max": PARA_MAX, "genre": None,
           "style_profile": None, "style_profile_file": None, "_explicit": set()}
    if not path or not path.exists():
        return cfg, False
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"GENRE_PACK[^\n:：]{0,12}[:：]\s*[`*]*([a-z][a-z-]+)", text)
    if m:
        cfg["genre"] = m.group(1).lower()
    m = re.search(r"STYLE_PROFILE[^\n:：]{0,12}[:：]\s*[`*]*([a-z][a-z-]+)", text)
    if m and m.group(1).lower() in SP.PROFILES:
        cfg["style_profile"] = m.group(1).lower()
    m = re.search(r"STYLE_PROFILE_FILE[^\n:：]{0,12}[:：]\s*[`*]*([^\s`*]+\.json)", text)
    if m:
        cfg["style_profile_file"] = m.group(1)
    m = re.search(r"对话(?:占比|比例|比)?[^\d\n]{0,10}(\d{1,2})\s*(?:-|~|–|—|至)\s*(\d{1,2})\s*%", text)
    if not m:
        m = re.search(r"对话[^\n]{0,14}?(\d{1,2})\s*%\s*[-~至]\s*(\d{1,2})\s*%", text)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        if 0 < lo < hi <= 100:
            cfg["dialogue"] = (lo, hi)
            cfg["_explicit"].add("dialogue")
    m = re.search(r"平均句长[^\d]{0,10}(\d{1,3})", text)
    if m:
        cfg["sentence_max"] = int(m.group(1))
        cfg["_explicit"].add("sentence_max")
    m = re.search(r"平均段长[^\d]{0,10}(\d{1,3})", text)
    if m:
        cfg["para_avg_max"] = int(m.group(1))
        cfg["_explicit"].add("para_avg_max")
    return cfg, True


def _interval_excess(value: float, lo: float, hi: float) -> float:
    """超出区间的相对幅度（0 = 在区间内）。"""
    if lo <= value <= hi:
        return 0.0
    if value < lo:
        return (lo - value) / max(abs(lo), 1e-6)
    return (value - hi) / max(abs(hi), 1e-6)


def _graded(points: float, ok: bool, excess: float = 0.0) -> float:
    """维度得分：达标给满，超出按幅度线性扣分（避免"差 0.1 扣满"的尺子病）。"""
    if ok:
        return float(points)
    return round(points * max(0.0, 1.0 - min(1.0, excess)), 2)


def analyze(text: str, cfg: dict, report_path: Path | None, thresholds: dict | None = None,
            profile: str | None = None, corpus_mode: bool = False):
    th = thresholds or SP.legacy_thresholds(cfg)
    profile = profile or th.get("_profile", "dialogue-driven")
    body = strip_md(text)
    total = cjk_len(body)
    quotes = QUOTE_RE.findall(body)
    dialogue = sum(cjk_len(q) for q in quotes)
    ratio = (dialogue / total * 100) if total else 0.0

    sentences = [s for s in re.split(r"[。！？!?…\n]+", body) if cjk_len(s) >= 2]
    avg_sentence = (sum(cjk_len(s) for s in sentences) / len(sentences)) if sentences else 0.0

    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", body) if cjk_len(p) >= 1]
    para_lens = [cjk_len(p) for p in paras]
    avg_para = (sum(para_lens) / len(para_lens)) if para_lens else 0.0
    max_para = max(para_lens) if para_lens else 0

    run = best_run = 0
    for p in paras:
        if QUOTE_RE.search(p):
            run = 0
        else:
            run += 1
            best_run = max(best_run, run)

    hook_type = SP.classify_hook(body[-220:])
    hook = hook_type != "平收"
    hook_word = hook_type

    # 转折密度只统计叙述段（对话内的"却/才"是口语，不计入叙述转折）
    narration_only = QUOTE_RE.sub("", body)
    turn_density = round(len(TURN_WORDS.findall(narration_only)) / total * 1000, 2) if total else 0.0
    metaphor_density = round(len(re.findall(r"像|仿佛|如同|宛如|好似", body)) / total * 1000, 2) if total else 0.0

    # 套路句：总结腔绝对禁用；其余按「每千字密度上限」判定（分型阈值）
    ban_hits = {}
    for w in BAN_ABSOLUTE:
        n = body.count(w)
        if n:
            ban_hits[w] = n
    _fan_er = len(re.findall(r"不是[^。\n]{0,30}?而是", body))
    if "ban_per_1k" in th:
        for term, cap in (th.get("ban_per_1k") or {}).items():
            n = _fan_er if term == "不是…而是…" else body.count(term)
            allowed_n = cap * total / 1000.0
            if n > allowed_n + 0.5:
                ban_hits[term] = n
    else:
        for w, lim in BAN_LIMIT.items():
            n = body.count(w)
            if n > lim:
                ban_hits[w] = n
        if _fan_er > BAN_LIMIT.get("不是…而是…", 2):
            ban_hits["不是…而是…"] = _fan_er

    # 段首/句尾重复（阈值分型化：叙述驱动热书本身有重复，不能按爽文 3 次判死）
    open_repeat = {}
    for p in paras:
        head = p[:4]
        if cjk_len(head) >= 3:
            open_repeat[head] = open_repeat.get(head, 0) + 1
    open_dup = {k: v for k, v in open_repeat.items() if v >= th.get("open_dup_max", 3)}
    end_repeat = {}
    for s in sentences:
        tail6 = s.strip()[-6:] if len(s.strip()) >= 6 else ""
        if tail6:
            end_repeat[tail6] = end_repeat.get(tail6, 0) + 1
    end_dup = {k: v for k, v in end_repeat.items() if v >= th.get("end_dup_max", 3)}

    # 三要素卡（语料回归模式下不适用：出版书没有本 skill 的过程卡）
    card = report_path if (report_path and report_path.exists()) else None
    card_text = card.read_text(encoding="utf-8", errors="replace") if card else ""
    has_goal = bool(re.search(r"目标", card_text))
    has_block = bool(re.search(r"阻碍|阻力", card_text))
    has_cost = bool(re.search(r"代价", card_text))
    card_ok = bool(card) and has_goal and has_block and has_cost

    lo, hi = th["dialogue"]
    m_lo, m_hi = th.get("metaphor", (0.0, 999.0))
    t_lo, t_hi = th.get("turn_density", (0.0, 999.0))
    allowed_hooks = set(th.get("hook_types") or HOOK_TYPES) - {"平收"}

    dims = {
        "对话区间": _graded(RUBRIC_WEIGHTS["对话区间"], lo <= ratio <= hi,
                            _interval_excess(ratio, lo, hi)),
        "句长": _graded(RUBRIC_WEIGHTS["句长"], avg_sentence <= th["sentence_max"],
                        max(0.0, avg_sentence - th["sentence_max"]) / max(th["sentence_max"], 1e-6)),
        "段长": _graded(RUBRIC_WEIGHTS["段长"], avg_para <= th["para_avg_max"],
                        max(0.0, avg_para - th["para_avg_max"]) / max(th["para_avg_max"], 1e-6)),
        "连叙密度": _graded(RUBRIC_WEIGHTS["连叙密度"], best_run <= th["narration_run_max"],
                           max(0.0, best_run - th["narration_run_max"]) / max(th["narration_run_max"], 1)),
        "章末钩子": _graded(RUBRIC_WEIGHTS["章末钩子"], hook),
        "钩子类型": _graded(RUBRIC_WEIGHTS["钩子类型"], hook_type in allowed_hooks and hook_type != "平收"),
        "比喻密度": _graded(RUBRIC_WEIGHTS["比喻密度"], m_lo <= metaphor_density <= m_hi,
                           _interval_excess(metaphor_density, m_lo, m_hi)),
        "三要素卡": _graded(RUBRIC_WEIGHTS["三要素卡"], card_ok),
        "套路句": _graded(RUBRIC_WEIGHTS["套路句"], not ban_hits),
        "句式重复": _graded(RUBRIC_WEIGHTS["句式重复"], not open_dup and not end_dup),
        "转折密度": _graded(RUBRIC_WEIGHTS["转折密度"], turn_density >= t_lo,
                           max(0.0, t_lo - turn_density) / max(t_lo, 1e-6)),
    }
    if corpus_mode:
        # 语料回归：剔除过程类维度（三要素卡）后按剩余权重归一化到 100
        applicable = sum(w for k, w in RUBRIC_WEIGHTS.items() if k != "三要素卡")
        rubric = round(sum(v for k, v in dims.items() if k != "三要素卡") / applicable * 100, 2)
    else:
        rubric = round(sum(dims.values()), 2)
    rubric_lost = [k for k, v in dims.items() if v < RUBRIC_WEIGHTS[k] - 0.01]

    fails = []
    if not corpus_mode:
        if ratio < lo:
            fails.append(f"对话占比 {ratio:.1f}% < 下限 {lo}%")
        elif ratio > hi:
            fails.append(f"对话占比 {ratio:.1f}% > 上限 {hi}%")
        if avg_sentence > th["sentence_max"]:
            fails.append(f"平均句长 {avg_sentence:.1f} > 上限 {th['sentence_max']}")
        if avg_para > th["para_avg_max"]:
            fails.append(f"平均段长 {avg_para:.1f} > 上限 {th['para_avg_max']}")
        if max_para > th["para_max"]:
            fails.append(f"单段最长 {max_para} > 上限 {th['para_max']}")
        if best_run > th["narration_run_max"]:
            fails.append(f"连续 {best_run} 段无对话 > 上限 {th['narration_run_max']}")
        if not hook:
            fails.append("章末无钩子（类型判定为「平收」）")
        elif hook_type not in allowed_hooks:
            fails.append(f"章末钩子类型「{hook_type}」不在分型目标集合 {'/'.join(sorted(allowed_hooks))}")
        if not (m_lo <= metaphor_density <= m_hi):
            fails.append(f"比喻密度 {metaphor_density}/千字 不在目标区间 {m_lo}-{m_hi}")
        if turn_density < t_lo:
            fails.append(f"转折密度 {turn_density}/千字 < 下限 {t_lo}")
        for w, n in ban_hits.items():
            fails.append(f"套路句「{w}」命中 {n} 次超限")
        if open_dup:
            fails.append("段首重复：" + "；".join(f"「{k}」×{v}" for k, v in list(open_dup.items())[:3]))
        if end_dup:
            fails.append("句尾重复：" + "；".join(f"「{k}」×{v}" for k, v in list(end_dup.items())[:3]))
        if not card:
            fails.append(f"三要素卡缺失（应存在 reports/{report_path.name if report_path else '<ch>-draft-plot.md'}）")
        else:
            miss = [n for n, ok in (("目标", has_goal), ("阻碍", has_block), ("代价", has_cost)) if not ok]
            if miss:
                fails.append(f"三要素卡缺少：{'/'.join(miss)}")
        if rubric < RUBRIC_MIN:
            fails.append(f"rubric {rubric}/100 < 阈值 {RUBRIC_MIN}（失分维度：{'/'.join(rubric_lost)}）")

    # 句长分布约束：按分型基线（P10/P50），不是常数；只提示不判 FAIL，
    # 避免把短句风格直接判死，同时让改写环能定位越界章。
    warns = []
    if not corpus_mode:
        s_min = th.get("sentence_min")
        s_tgt = th.get("sentence_target")
        if s_min and avg_sentence < s_min:
            warns.append(f"平均句长 {avg_sentence:.1f} < 分型下限 {s_min}（建议合并短句）")
        elif s_tgt and avg_sentence < s_tgt:
            warns.append(f"平均句长 {avg_sentence:.1f} < 分型 P50 {s_tgt}（建议合并短句）")

    return {
        "total": total, "dialogue": dialogue, "ratio": round(ratio, 1),
        "avg_sentence": round(avg_sentence, 1), "avg_para": round(avg_para, 1),
        "max_para": max_para, "narration_run": best_run, "hook": hook, "hook_word": hook_word,
        "hook_type": hook_type, "ban_hits": ban_hits, "open_dup": open_dup, "end_dup": end_dup,
        "card": bool(card), "card_ok": card_ok, "fails": fails, "warns": warns, "rubric": rubric,
        "rubric_lost": rubric_lost, "turn_density": turn_density,
        "metaphor_density": metaphor_density, "profile": profile,
        "corpus_mode": corpus_mode,
    }


def find_card(book_dir, stem):
    if not book_dir:
        return None
    rpt = Path(book_dir) / "reports"
    if not rpt.exists():
        return None
    for name in (f"{stem}-draft-plot.md", f"{stem}-plot.md"):
        p = rpt / name
        if p.exists():
            return p
    m = re.search(r"(\d{1,3})", stem)
    if m:
        p = rpt / f"ch{int(m.group(1)):03d}-draft-plot.md"
        if p.exists():
            return p
    return None


def hook_distribution_score(results, th):
    """钩子类型分布匹配度：1 - 总变差距离（100 = 与目标分布完全一致）。"""
    target = th.get("hook_distribution") or {}
    if not target or not results:
        return None
    n = len(results)
    counts = {}
    for r in results:
        counts[r["hook_type"]] = counts.get(r["hook_type"], 0) + 1
    actual = {k: v / n for k, v in counts.items()}
    keys = set(target) | set(actual)
    tvd = 0.5 * sum(abs(actual.get(k, 0) - target.get(k, 0)) for k in keys)
    return round(max(0.0, (1 - tvd)) * 100, 2)


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    directory = None
    book_dir = None
    as_json = False
    want_report = False
    config = None
    profile_arg = None
    profile_file = None
    corpus_mode = False
    min_cjk = 0
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--all" and i + 1 < len(args):
            i += 1
            directory = args[i]
        elif a == "--book-dir" and i + 1 < len(args):
            i += 1
            book_dir = args[i]
        elif a == "--config" and i + 1 < len(args):
            i += 1
            config = args[i]
        elif a == "--profile" and i + 1 < len(args):
            i += 1
            profile_arg = args[i]
        elif a == "--style-profile" and i + 1 < len(args):
            i += 1
            profile_file = args[i]
        elif a == "--corpus-mode":
            corpus_mode = True
        elif a == "--min-cjk" and i + 1 < len(args):
            i += 1
            min_cjk = int(args[i])
        elif a == "--json":
            as_json = True
        elif a == "--report":
            want_report = True
        elif a.startswith("--"):
            print(f"错误: 未知参数 {a}（见 --help）")
            return 2
        i += 1
    if not directory:
        print("用法: python check_chapter_quality.py --all <章节目录> --book-dir <书目录> "
              "[--profile dialogue-driven|narrative-driven|mixed] [--style-profile <json>] "
              "[--corpus-mode] [--json] [--report]")
        return 2
    book_dir = book_dir or os.environ.get("FANQIE_BOOK_DIR")
    ch_dir = Path(directory)
    if not ch_dir.exists():
        print(f"错误: 章节目录不存在: {directory}")
        return 2
    cfg_path = Path(config) if config else (Path(book_dir) / "settings" / "book-config.md" if book_dir else None)
    cfg, cfg_ok = read_config(cfg_path)
    if not cfg_ok:
        print(f"⚠ 未读到书配置（{cfg_path}）——按内置默认口径判定", file=sys.stderr)
    genre = cfg.get("genre")
    genre_msg = None
    if not genre and not corpus_mode:
        genre_msg = ("未指定题材：book-config 缺少 GENRE_PACK（必填）。必须显式选择 "
                     + " / ".join(sorted(GENRE_PACKS))
                     + " 之一，本 skill 不再提供默认题材。")
    elif genre and genre not in GENRE_PACKS:
        genre_msg = f"GENRE_PACK「{genre}」非法，必须是 " + " / ".join(sorted(GENRE_PACKS)) + " 之一"

    texts = [(f, f.read_text(encoding="utf-8", errors="replace")) for f in sorted(ch_dir.glob("*.md"))]
    texts = [(f, t) for f, t in texts if t.strip() and cjk_len(t) >= min_cjk]
    if not texts:
        print(f"错误: {ch_dir} 下无 .md 章节")
        return 2

    # 第一遍：用旧口径只取对话占比，用于「题材包 + 实测参数」分型
    base_th = SP.legacy_thresholds(cfg)
    ratios = [analyze(t, cfg, None, thresholds=base_th, corpus_mode=True)["ratio"] for _, t in texts]
    dialogue_mean = round(sum(ratios) / len(ratios), 2)

    profile, profile_src = None, ""
    if profile_arg:
        profile, profile_src = profile_arg, "--profile"
    elif cfg.get("style_profile"):
        profile, profile_src = cfg["style_profile"], "book-config STYLE_PROFILE"
    else:
        profile = SP.detect_profile(genre, dialogue_mean)
        profile_src = f"题材包 {genre or '?'} + 实测对话均值 {dialogue_mean}%"
    if profile not in SP.PROFILES:
        print(f"错误: 分型 {profile} 非法，必须是 {'/'.join(SP.PROFILES)}")
        return 2
    th = SP.load_profile(profile, profile_file or cfg.get("style_profile_file"))
    # 书配置里显式写的口径只能「收紧」推导阈值，不能放宽——
    # 阈值本体必须来自目标书实测分布（见 references/52-style-profile.md）。
    tightened = []
    for key in ("dialogue", "sentence_max", "para_avg_max", "para_max"):
        if key not in (cfg.get("_explicit") or set()):
            continue
        cur, conf = th.get(key), cfg[key]
        if key == "dialogue":
            lo, hi = max(cur[0], conf[0]), min(cur[1], conf[1])
            if lo < hi and [lo, hi] != list(cur):
                th[key] = [lo, hi]
                tightened.append(key)
        elif conf < cur:
            th[key] = conf
            tightened.append(key)
    th["_tightened_by_config"] = tightened
    derivation = th.get("_derivation") or {}

    results = []
    for f, text in texts:
        res = analyze(text, cfg, find_card(book_dir, f.stem),
                      thresholds=th, profile=profile, corpus_mode=corpus_mode)
        res["chapter"] = f.name
        res["genre"] = genre
        if genre_msg:
            res["fails"].insert(0, genre_msg)
        results.append(res)

    failed = [r for r in results if r["fails"]]
    mean_rubric = round(sum(r["rubric"] for r in results) / len(results), 2)
    hook_actual = {}
    for r in results:
        hook_actual[r["hook_type"]] = hook_actual.get(r["hook_type"], 0) + 1
    hook_score = hook_distribution_score(results, th)
    book_rubric = (round(mean_rubric * 0.9 + (hook_score or 0) * 0.1, 2)
                   if hook_score is not None else mean_rubric)

    if as_json:
        print(json.dumps({
            "config": str(cfg_path) if cfg_path else "",
            "genre": genre,
            "profile": profile,
            "profile_source": profile_src,
            "thresholds_source": th.get("_source"),
            "tightened_by_config": th.get("_tightened_by_config") or [],
            "derivation": derivation,
            "sample_n": derivation.get("sample_n") or 0,
            "dialogue_mean": dialogue_mean,
            "thresholds": {k: v for k, v in th.items() if not k.startswith("_")},
            "hook": {"target": th.get("hook_distribution"), "actual": hook_actual,
                     "score": hook_score},
            "mean_rubric": mean_rubric,
            "book_rubric": book_rubric,
            "results": results,
            "failed": len(failed),
        }, ensure_ascii=False, indent=2))
        if corpus_mode:
            return 0
        return 1 if failed else 0

    print("=" * 70)
    print("正文质量硬闸 · 分型阈值（对话/句长/段长/连叙/钩子类型/比喻/套路/三要素）")
    print("=" * 70)
    print(f"分型：{profile}（{profile_src}） · 阈值源：{th.get('_source')}")
    print(f"推导：{derivation.get('method', '-')} · 样本 {derivation.get('sample_n') or '-'} 章 · "
          f"实测对话均值 {dialogue_mean}%")
    print(f"口径：对话 {th['dialogue'][0]}-{th['dialogue'][1]}% · 句长 ≤{th['sentence_max']} · "
          f"段均 ≤{th['para_avg_max']} · 单段 ≤{th['para_max']} · 连叙 ≤{th['narration_run_max']} 段 · "
          f"比喻 {th.get('metaphor', ['-', '-'])[0]}-{th.get('metaphor', ['-', '-'])[1]}/千字 · "
          f"钩子类型 {'/'.join(th.get('hook_types') or [])} · rubric ≥{RUBRIC_MIN}")
    if corpus_mode:
        print("模式：语料回归（仅评分，不判硬闸；三要素卡维度不适用并剔除归一见 references/52）")
    print(f"题材包：{genre or '未指定（FAIL）'}")
    for r in results:
        mark = "✅" if not r["fails"] else ("⚠" if corpus_mode else "❌")
        print(f"{mark} {r['chapter']:<14} 对话 {r['ratio']:>5.1f}% | 句长 {r['avg_sentence']:>5.1f} | "
              f"段均 {r['avg_para']:>5.1f} | 连叙 {r['narration_run']:>4} | 钩子 {r['hook_type']:<2} | "
              f"比喻 {r['metaphor_density']:>4.2f} | 转折 {r['turn_density']:>4.2f} | rubric {r['rubric']}")
        for msg in r["fails"]:
            print(f"     - {msg}")
    print("-" * 70)
    print(f"钩子类型分布 目标 {th.get('hook_distribution') or '-'}")
    print(f"钩子类型分布 实际 {hook_actual} · 匹配度 {hook_score if hook_score is not None else '-'}/100")
    print(f"平均 rubric {mean_rubric} · 计入钩子分布后的书级分 {book_rubric}")
    if want_report:
        print("逐章指标（A/B 对照用）：")
        print(json.dumps([{k: r[k] for k in ("chapter", "total", "dialogue", "ratio", "avg_sentence",
                                             "avg_para", "max_para", "narration_run", "hook_type",
                                             "metaphor_density", "turn_density", "ban_hits", "rubric")}
                          for r in results], ensure_ascii=False, indent=2))
    print("-" * 70)
    if corpus_mode:
        print(f"结果：语料回归评分完成（{len(results)} 章，书级分 {book_rubric}）")
        return 0
    if failed:
        print(f"结果: {len(failed)}/{len(results)} 章未通过（硬闸，必须修）")
        return 1
    print(f"结果: {len(results)} 章全部通过正文质量硬闸")
    return 0


if __name__ == "__main__":
    sys.exit(main())
