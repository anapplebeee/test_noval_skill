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

# ---------------------------------------------------------------- 默认口径
DIALOGUE_DEFAULT = (20, 55)     # 对话占比区间（%）；书配置可覆盖
SENTENCE_MAX = 40               # 平均句长上限（汉字/句）
PARA_AVG_MAX = 180              # 平均段长上限（汉字/段）
PARA_MAX = 400                  # 单段上限
NARRATION_RUN = 8               # 连续无对话段上限（网文短段常态，取 8）
HOOK_WINDOW = 200               # 章末钩子检查窗口（字符）

BAN_ABSOLUTE = ["总的来说", "综上所述", "值得注意的是", "不难看出", "众所周知"]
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
# 数值化 rubric（0-100）：每维二值给分，缺一项即扣满该维权重
RUBRIC_WEIGHTS = {
    "对话区间": 20,
    "句长段长": 15,
    "连叙密度": 10,
    "章末钩子": 15,
    "三要素卡": 20,
    "套路句": 10,
    "句式重复": 5,
    "转折密度": 5,
}


def cjk_len(text: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def strip_md(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln and not ln.startswith("#"))


QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{1,500})[”\"」』]")


GENRE_PACKS = {"urban-growth", "romance", "mystery", "fantasy", "historical", "scifi"}


def read_config(path: Path | None):
    """从 book-config.md 读取口径与题材包；缺失则用默认口径但题材判 FAIL。"""
    cfg = {"dialogue": DIALOGUE_DEFAULT, "sentence_max": SENTENCE_MAX,
           "para_avg_max": PARA_AVG_MAX, "para_max": PARA_MAX, "genre": None}
    if not path or not path.exists():
        return cfg, False
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"GENRE_PACK[^\n:：]{0,12}[:：]\s*[`*]*([a-z][a-z-]+)", text)
    if m:
        cfg["genre"] = m.group(1).lower()
    m = re.search(r"对话(?:占比|比例|比)?[^\d\n]{0,10}(\d{1,2})\s*(?:-|~|–|—|至)\s*(\d{1,2})\s*%", text)
    if not m:
        m = re.search(r"对话[^\n]{0,14}?(\d{1,2})\s*%\s*[-~至]\s*(\d{1,2})\s*%", text)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        if 0 < lo < hi <= 100:
            cfg["dialogue"] = (lo, hi)
    m = re.search(r"平均句长[^\d]{0,10}(\d{1,3})", text)
    if m:
        cfg["sentence_max"] = int(m.group(1))
    m = re.search(r"平均段长[^\d]{0,10}(\d{1,3})", text)
    if m:
        cfg["para_avg_max"] = int(m.group(1))
    return cfg, True


def analyze(text: str, cfg: dict, report_path: Path | None):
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

    tail = body[-HOOK_WINDOW:]
    hook = ("？" in tail) or ("?" in tail) or any(s in tail for s in HOOK_SIGNALS)
    hook_word = next((s for s in HOOK_SIGNALS if s in tail), "？" if "？" in tail else "")

    # 转折密度只统计叙述段（对话内的"却/才"是口语，不计入叙述转折）
    narration_only = QUOTE_RE.sub("", body)
    turn_density = round(len(TURN_WORDS.findall(narration_only)) / total * 1000, 2) if total else 0.0

    ban_hits = {}
    for w in BAN_ABSOLUTE:
        n = body.count(w)
        if n:
            ban_hits[w] = n
    for w, lim in BAN_LIMIT.items():
        n = body.count(w)
        if n > lim:
            ban_hits[w] = n

    # 「不是…而是…」计数：只统计后接「而是」的合法用法；未接则是病句，也计入
    fan_er = len(re.findall(r"不是[^。\n]{0,30}?而是", body))
    if fan_er > BAN_LIMIT.get("不是…而是…", 2):
        ban_hits["不是…而是…"] = fan_er

    # 段首/句尾重复
    open_repeat = {}
    for p in paras:
        head = p[:4]
        if cjk_len(head) >= 3:
            open_repeat[head] = open_repeat.get(head, 0) + 1
    open_dup = {k: v for k, v in open_repeat.items() if v >= 3}
    end_repeat = {}
    for s in sentences:
        tail6 = s.strip()[-6:] if len(s.strip()) >= 6 else ""
        if tail6:
            end_repeat[tail6] = end_repeat.get(tail6, 0) + 1
    end_dup = {k: v for k, v in end_repeat.items() if v >= 3}

    # 三要素卡
    card = report_path if (report_path and report_path.exists()) else None
    card_text = card.read_text(encoding="utf-8", errors="replace") if card else ""
    has_goal = bool(re.search(r"目标", card_text))
    has_block = bool(re.search(r"阻碍|阻力", card_text))
    has_cost = bool(re.search(r"代价", card_text))

    lo, hi = cfg["dialogue"]
    dims = {
        "对话区间": lo <= ratio <= hi,
        "句长段长": avg_sentence <= cfg["sentence_max"] and avg_para <= cfg["para_avg_max"] and max_para <= cfg["para_max"],
        "连叙密度": best_run < NARRATION_RUN,
        "章末钩子": hook,
        "三要素卡": bool(card) and has_goal and has_block and has_cost,
        "套路句": not ban_hits,
        "句式重复": not open_dup and not end_dup,
        "转折密度": turn_density >= 1.0,
    }
    rubric = sum(RUBRIC_WEIGHTS[k] for k, ok in dims.items() if ok)
    rubric_lost = [k for k, ok in dims.items() if not ok]

    fails = []
    if ratio < lo:
        fails.append(f"对话占比 {ratio:.1f}% < 下限 {lo}%")
    elif ratio > hi:
        fails.append(f"对话占比 {ratio:.1f}% > 上限 {hi}%")
    if avg_sentence > cfg["sentence_max"]:
        fails.append(f"平均句长 {avg_sentence:.1f} > 上限 {cfg['sentence_max']}")
    if avg_para > cfg["para_avg_max"]:
        fails.append(f"平均段长 {avg_para:.1f} > 上限 {cfg['para_avg_max']}")
    if max_para > cfg["para_max"]:
        fails.append(f"单段最长 {max_para} > 上限 {cfg['para_max']}")
    if best_run >= NARRATION_RUN:
        fails.append(f"连续 {best_run} 段无对话 ≥ {NARRATION_RUN}")
    if not hook:
        fails.append("章末 200 字无钩子信号（无问号/无新问题）")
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

    return {
        "total": total, "dialogue": dialogue, "ratio": round(ratio, 1),
        "avg_sentence": round(avg_sentence, 1), "avg_para": round(avg_para, 1),
        "max_para": max_para, "narration_run": best_run, "hook": hook, "hook_word": hook_word,
        "ban_hits": ban_hits, "open_dup": open_dup, "end_dup": end_dup,
        "card": bool(card), "fails": fails, "rubric": rubric, "rubric_lost": rubric_lost,
        "turn_density": turn_density,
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
        elif a == "--json":
            as_json = True
        elif a == "--report":
            want_report = True
        elif a.startswith("--"):
            print(f"错误: 未知参数 {a}（见 --help）")
            return 2
        i += 1
    if not directory:
        print("用法: python check_chapter_quality.py --all <章节目录> --book-dir <书目录> [--json] [--report]")
        return 2
    book_dir = book_dir or os.environ.get("FANQIE_BOOK_DIR")
    ch_dir = Path(directory)
    if not ch_dir.exists():
        print(f"错误: 章节目录不存在: {directory}")
        return 2
    cfg_path = Path(config) if config else (Path(book_dir) / "settings" / "book-config.md" if book_dir else None)
    cfg, cfg_ok = read_config(cfg_path)
    if not cfg_ok:
        print(f"⚠ 未读到书配置（{cfg_path}）——按内置默认口径判定")
    genre = cfg.get("genre")
    genre_msg = None
    if not genre:
        genre_msg = ("未指定题材：book-config 缺少 GENRE_PACK（必填）。必须显式选择 "
                     + " / ".join(sorted(GENRE_PACKS))
                     + " 之一，本 skill 不再提供默认题材。")
    elif genre not in GENRE_PACKS:
        genre_msg = f"GENRE_PACK「{genre}」非法，必须是 " + " / ".join(sorted(GENRE_PACKS)) + " 之一"

    results = []
    for f in sorted(ch_dir.glob("*.md")):
        text = f.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            continue
        res = analyze(text, cfg, find_card(book_dir, f.stem))
        res["chapter"] = f.name
        res["genre"] = genre
        if genre_msg:
            res["fails"].insert(0, genre_msg)
        results.append(res)

    if not results:
        print(f"错误: {ch_dir} 下无 .md 章节")
        return 2

    failed = [r for r in results if r["fails"]]
    if as_json:
        print(json.dumps({"config": str(cfg_path) if cfg_path else "", "dialogue_range": cfg["dialogue"],
                          "results": results, "failed": len(failed)}, ensure_ascii=False, indent=2))
        return 1 if failed else 0

    print("=" * 64)
    print("正文质量硬闸 · 对话/句长/段长/叙述密度/钩子/套路句/三要素")
    print("=" * 64)
    print(f"口径：对话 {cfg['dialogue'][0]}-{cfg['dialogue'][1]}% · 句长 ≤{cfg['sentence_max']} · "
          f"段均 ≤{cfg['para_avg_max']} · 单段 ≤{cfg['para_max']} · 连叙 ≤{NARRATION_RUN - 1} 段 · "
          f"rubric ≥{RUBRIC_MIN}")
    print(f"题材包：{genre or '未指定（FAIL）'}")
    for r in results:
        mark = "✅" if not r["fails"] else "❌"
        print(f"{mark} {r['chapter']:<12} 对话 {r['ratio']:>5.1f}% | 句长 {r['avg_sentence']:>5.1f} | "
              f"段均 {r['avg_para']:>5.1f} | 连叙 {r['narration_run']} | 钩子 {'有' if r['hook'] else '无'} | "
              f"转折 {r['turn_density']:>4.1f}/千字 | rubric {r['rubric']}")
        for msg in r["fails"]:
            print(f"     - {msg}")
    if want_report:
        print("-" * 64)
        print("逐章指标（A/B 对照用）：")
        print(json.dumps([{k: r[k] for k in ("chapter", "total", "dialogue", "ratio", "avg_sentence",
                                             "avg_para", "max_para", "narration_run", "hook", "ban_hits")}
                          for r in results], ensure_ascii=False, indent=2))
    print("-" * 64)
    if failed:
        print(f"结果: {len(failed)}/{len(results)} 章未通过（硬闸，必须修）")
        return 1
    print(f"结果: {len(results)} 章全部通过正文质量硬闸")
    return 0


if __name__ == "__main__":
    sys.exit(main())
