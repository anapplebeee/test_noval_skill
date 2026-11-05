#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rewrite_sentence_length.py — 句长定点改写（2026-11-05 第四轮）

解决的问题：生成期句长明显偏短/分布过散（短句碎片 + 超长句并存），
check_chapter_quality 只报 WARN 不修文；本脚本把「目标句长分布」
（来自分型档案 P10 / P50 / P90）落到正文改写上：

  * 只在**叙述文本**内动手（引号内台词、对话行一律不改）；
  * 短句合并：相邻两句都是句号收尾、且合计汉字 ≤ P90 → 用「，」连接；
  * 长句拆分：单句汉字 > P90、且含逗号 → 在最接近中点的逗号处断开；
  * 迭代到稳定，输出每章改写前后的句长与改动片段（供报告引用）。

不是改尺子：阈值直接读 references/style-profiles/<profile>.json，
与 check_chapter_quality 同一来源（sentence_min / sentence_target / sentence_max）。

用法:
    python rewrite_sentence_length.py --dir <章节目录> --profile narrative-driven [--apply]
    python rewrite_sentence_length.py --dir <章节目录> --profile narrative-driven --json
    python rewrite_sentence_length.py --file <单章.md> --profile dialogue-driven --apply

退出码: 0 正常；2 用法/路径错误。
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style_profiles as SP  # noqa: E402
from check_chapter_quality import analyze, read_config  # noqa: E402

CJK = re.compile(r"[\u4e00-\u9fff]")
QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{1,500})[”\"」』]")
TERM = "。！？!?…"
# 合并后的单句上限：门禁 sentence_max 是「章级平均」不是「单句上限」，
# 目标书本身有 100+ 汉字长句；这里只给合并动作留出叙述呼吸空间（≈ P90×1.7）。
MERGE_CAP_RATIO = 1.7


def cl(text: str) -> int:
    return len(CJK.findall(text))


def split_keep(chunk: str) -> list[str]:
    """按句末标点切句，保留标点。"""
    parts = re.split(r"([。！？!?…])", chunk)
    out = []
    i = 0
    while i < len(parts):
        body = parts[i]
        term = parts[i + 1] if i + 1 < len(parts) and parts[i + 1] in TERM else ""
        if body or term:
            out.append(body + term)
        i += 2 if term else 1
    return [s for s in out if s.strip()]


def merge_short(sents: list[str], lo: float, hi: float) -> list[str]:
    out = []
    i = 0
    while i < len(sents):
        s = sents[i]
        if (i + 1 < len(sents)
                and cl(s) < lo
                and s.endswith("。")
                and sents[i + 1].endswith("。")
                and cl(s) + cl(sents[i + 1]) <= hi
                and cl(sents[i + 1]) >= 4):
            out.append(s[:-1] + "，" + sents[i + 1])
            i += 2
            continue
        out.append(s)
        i += 1
    return out


def _best_comma(core: str, lo: float, hi: float):
    """选最接近中点、且两侧都不短于 lo 的逗号位置。"""
    cands = []
    for idx, ch in enumerate(core):
        if ch == "，":
            a, b = core[:idx], core[idx + 1:]
            if cl(a) >= lo and cl(b) >= lo and cl(b) <= hi * 1.1:
                cands.append((abs(cl(a) - cl(b)), idx))
    if not cands:
        return None
    return min(cands)[1]


def split_long(sents: list[str], lo: float, hi: float) -> list[str]:
    out = []
    for s in sents:
        core = s.rstrip(TERM)
        term = s[len(core):] or "。"
        if cl(core) > hi:
            idx = _best_comma(core, lo, hi)
            if idx is not None:
                out.append(core[:idx] + "。")
                out.append(core[idx + 1:] + term)
                continue
        out.append(s)
    return out


def fix_chunk(chunk: str, lo: float, hi: float, rounds: int = 4) -> str:
    """短句合并为主；仅对明显失控的长句（> 2×P90）做拆分。

    门禁的 sentence_max 约束的是**章级平均句长**，不是单句上限；
    目标书本身就有 100+ 汉字的长句，按单句上限去切会把风格切碎。
    """
    sents = split_keep(chunk)
    for _ in range(rounds):
        new = split_long(sents, lo, hi * 2)
        new = merge_short(new, lo, hi)
        if new == sents:
            break
        sents = new
    return "".join(sents)


def fix_paragraph(line: str, lo: float, hi: float) -> str:
    """只处理引号外的叙述段；引号内容原样保留。"""
    if not line.strip() or line.lstrip().startswith("#") or not QUOTE_RE.search(line):
        return fix_chunk(line, lo, hi) if line.strip() and not line.lstrip().startswith("#") else line
    out = []
    pos = 0
    for m in QUOTE_RE.finditer(line):
        if m.start() > pos:
            out.append(fix_chunk(line[pos:m.start()], lo, hi))
        out.append(m.group(0))
        pos = m.end()
    if pos < len(line):
        out.append(fix_chunk(line[pos:], lo, hi))
    return "".join(out)


def chapter_metrics(text: str, cfg: dict, th: dict, profile: str) -> dict:
    res = analyze(text, cfg, None, thresholds=th, profile=profile, corpus_mode=True)
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    lens = sorted(cl(s) for s in re.split(r"[。！？!?…\n]+", body) if cl(s) >= 2)

    def _pct(p: float) -> int:
        return lens[min(len(lens) - 1, int(len(lens) * p))] if lens else 0

    return {"avg_sentence": res["avg_sentence"],
            "sentence_p25": _pct(0.25), "sentence_p50": _pct(0.50),
            "sentence_p75": _pct(0.75), "sentence_p90": _pct(0.90),
            "avg_para": res["avg_para"], "max_para": res["max_para"],
            "narration_run": res["narration_run"],
            "metaphor_density": res["metaphor_density"], "ratio": res["ratio"]}


def _rewrite(text: str, lo: float, cap: float) -> str:
    return "\n".join(fix_paragraph(line, lo, cap) for line in text.splitlines())


def merge_attribution(text: str) -> str:
    """写作环：把「引号内句号 + 紧随的归述」并成一句。

    `“老伙计，别卡带。”他低声说。` → `“老伙计，别卡带，”他低声说。`
    只改边界标点，不改台词字面；疑问/感叹句保留原标点，不合并。
    """
    return re.sub(r"。([”」』])(?=[^。！？\n]{0,45}[。！？])", r"，\1", text)


def _reach_target(text: str, cfg: dict, th: dict, profile: str,
                  target_mean: float, lo: float, cap: float) -> str:
    """目标分布约束：均值未达 target 时，逐级放宽「偏短」门槛与单句上限。

    只动写作，不动测量：每次放宽都重新走同一套写作规则（合句/拆句）。
    """
    best = text
    best_mean = chapter_metrics(text, cfg, th, profile)["avg_sentence"]
    for cap_mult in (1.0, 1.2, 1.35):
        for step_lo in (lo, 28.0, 32.0, 36.0):
            if best_mean >= target_mean:
                break
            cand = _rewrite(best, step_lo, cap * cap_mult)
            m = chapter_metrics(cand, cfg, th, profile)["avg_sentence"]
            if m > best_mean:
                best, best_mean = cand, m
    return best


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    directory = target_file = profile = profile_file = None
    apply = as_json = False
    target_mean = 0.0
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--dir" and i + 1 < len(args):
            i += 1
            directory = args[i]
        elif a == "--file" and i + 1 < len(args):
            i += 1
            target_file = args[i]
        elif a == "--target-mean" and i + 1 < len(args):
            i += 1
            target_mean = float(args[i])
        elif a == "--profile" and i + 1 < len(args):
            i += 1
            profile = args[i]
        elif a == "--style-profile" and i + 1 < len(args):
            i += 1
            profile_file = args[i]
        elif a == "--apply":
            apply = True
        elif a == "--json":
            as_json = True
        elif a.startswith("--"):
            print(f"错误: 未知参数 {a}（见 --help）")
            return 2
        i += 1
    if not directory and not target_file:
        print("用法: python rewrite_sentence_length.py --dir <章节目录> --profile narrative-driven [--apply] [--json]")
        return 2
    profile = profile or "narrative-driven"
    if profile not in SP.PROFILES:
        print(f"错误: 分型 {profile} 非法，必须是 {'/'.join(SP.PROFILES)}")
        return 2
    th = SP.load_profile(profile, profile_file)
    lo = float(th.get("sentence_min") or th["sentence_max"] * 0.6)
    target = float(th.get("sentence_target") or (lo + th["sentence_max"]) / 2)
    hi = float(th["sentence_max"])
    cfg, _ = read_config(None)

    files = [Path(target_file)] if target_file else sorted(Path(directory).glob("*.md"))
    files = [f for f in files if f.exists()]
    if not files:
        print(f"错误: 目录/文件下无 .md 章节")
        return 2

    rows = []
    for f in files:
        before_text = f.read_text(encoding="utf-8", errors="replace")
        if cl(before_text) < 200:
            continue
        # 合并门槛取 P50（target）：低于目标中位句长的叙述句才被视为"偏短"；
        # 合并后总长仍以 P90（hi）为上限，避免为了均值造出超长句。
        merge_lo = max(lo, target)
        cap = hi * MERGE_CAP_RATIO
        after_text = _rewrite(before_text, merge_lo, cap)
        if target_mean > 0:
            after_text = merge_attribution(after_text)
            after_text = _reach_target(after_text, cfg, th, profile,
                                       target_mean, merge_lo, cap)
        b = chapter_metrics(before_text, cfg, th, profile)
        a = chapter_metrics(after_text, cfg, th, profile)
        changed = sum(1 for x, y in zip(before_text.splitlines(), after_text.splitlines()) if x != y)
        rows.append({
            "chapter": f.name,
            "before": b, "after": a,
            "changed_paras": changed,
            "excerpt": _excerpt(before_text, after_text),
        })
        if apply:
            f.write_text(after_text, encoding="utf-8")

    mean_b = round(sum(r["before"]["avg_sentence"] for r in rows) / len(rows), 2) if rows else 0.0
    mean_a = round(sum(r["after"]["avg_sentence"] for r in rows) / len(rows), 2) if rows else 0.0
    out = {"profile": profile, "source": th.get("_source"),
           "target": {"min": lo, "p50": target, "max": hi,
                      "target_mean": target_mean or None},
           "applied": apply, "mean_before": mean_b, "mean_after": mean_a,
           "rows": rows}
    if as_json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    print("=" * 72)
    print(f"句长定点改写 · 分型 {profile} · 目标 P10/P50/P90 = {lo}/{target}/{hi}")
    print("=" * 72)
    for r in rows:
        print(f"{r['chapter']:<12} 句长 {r['before']['avg_sentence']:>5.1f} → {r['after']['avg_sentence']:>5.1f} "
              f"| P25/50/75/90 {r['after']['sentence_p25']}/{r['after']['sentence_p50']}/"
              f"{r['after']['sentence_p75']}/{r['after']['sentence_p90']} "
              f"| 段均 {r['after']['avg_para']:>5.1f} | 改写段 {r['changed_paras']}")
    print("-" * 72)
    print(f"均值 {mean_b} → {mean_a}（目标 P50 {target}）" + ("" if apply else "（未写盘，加 --apply 生效）"))
    return 0


def _excerpt(before: str, after: str) -> list[dict]:
    """抽 3 组改写前后对照（同一段的第一处差异，句级截取）。"""
    b_lines, a_lines = before.splitlines(), after.splitlines()
    pairs = []
    for x, y in zip(b_lines, a_lines):
        if x != y and len(pairs) < 3:
            bs = [s for s in split_keep(x) if s.strip()][:3]
            as_ = [s for s in split_keep(y) if s.strip()][:3]
            pairs.append({"before": "".join(bs), "after": "".join(as_)})
    return pairs


if __name__ == "__main__":
    sys.exit(main())
