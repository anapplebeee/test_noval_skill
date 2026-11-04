#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_craft_metrics.py — 文笔量化基线报告器（提示词瘦身的机器承接方）

背景（skill-quality-audit-v2 C-O3 / v3 路线图）：novelist 提示词曾同时压 ~60 条量化
约束（三套句长口径、身体词密度、动作词‰、话轮均长……）。LLM 满足指标的方式恰恰是
写出"为指标而写"的句子——合规腔，现有门禁测不出的第三种 AI 味。

处置：数字离开动笔提示词（agents/novelist.md 已分层瘦身），由本脚本在交稿后统一复算。
定位是**报告器而非门禁**：全部 WARN 级、退出码恒 0，供 novelist 自修与 editor 门参考；
硬红线仍由 check_all 各专项门禁执法。

指标（口径唯一来源 = 本文件；告警阈值经《市井签到》ch1-3 校准——该三章 editor 门
91/93/91 通过、reader 门均分 8.78，是实证意义上的"合格稿基线"。原档案参考值
身体词 ≥4‰ / 话轮 ≥12 字显著高于实际过闸稿水平，照抄会造成天天狼来了）：
  A. 均句长（叙述句，排除对话行）        参考区间 14-26 字（档案口径 16-22）
  B. 句长光谱                            短/中/长三分；长句 <8% = 电报腔倾向
  C. 连续同型句                          >5 句同长度档告警（对白豁免）
  D. 身体词密度                           <1.0‰ 告警（档案愿景值 4‰ 仅作上限追求）
  E. 话轮均长                             <6 字且轮数多时告警（对话破碎化风格下限）
  F. 明喻计数                             默认 ≤3/章（MODEL_PROFILE=HY 时 ≤2）；X像Y/X如Y/跟…似的

用法:
    python scripts/check_craft_metrics.py --all novel/chapters          # 全部章节
    python scripts/check_craft_metrics.py novel/chapters/ch003.md       # 单章
    python scripts/check_craft_metrics.py --all novel/chapters --json   # 供工具消费

退出码：0（即使有告警——本工具只报告不拦截）/ 2 参数错误。
"""
import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

QUOTE_OPEN = "「『\"“"
QUOTE_CLOSE = "」』\"”"

BODY_WORDS = [
    "冷汗", "手心", "手背", "指尖", "指节", "喉结", "牙关", "拳头", "呼吸", "心跳",
    "后背", "后颈", "太阳穴", "额头", "鬓角", "膝盖", "小腿", "肩膀", "胃里", "嗓子",
    "眼眶", "鼻尖", "耳根", "头皮", "骨头", "肌肉", "手抖", "发麻", "发紧", "发凉",
    "沁出", "浸出", "攥紧", "绷紧", "僵住", "起鸡皮",
]

SIMILE_PATTERNS = [
    r"(?<![遗图录摄偶像])像(?![样貌是来头])[^，。！？\n]{1,12}",
    r"[^，。！？\n]{1,8}好似[^，。！？\n]{1,12}",
    r"[^，。！？\n]{1,10}跟[^，。！？\n]{1,10}似的",
]


def default_book_dir() -> Path:
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env:
        return Path(env)
    # 章节目录的父目录若含 settings/ 或 premise.md，视为书根
    return Path(__file__).resolve().parents[1] / "novel"


def resolve_book_from_chapters(directory: Path, explicit: str = "") -> Path:
    """从章节目录推断书根（父目录含 settings/book-config 或 premise）。"""
    if explicit:
        return Path(explicit)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    parent = directory.resolve().parent
    if (parent / "settings" / "book-config.md").exists() or (parent / "premise.md").exists():
        return parent
    return default_book_dir()


def model_profile(book: Path) -> str:
    bc = book / "settings" / "book-config.md"
    if bc.exists():
        m = re.search(r"MODEL_PROFILE[^\n]*?[:：]\s*`?([A-Za-z]+)", bc.read_text(encoding="utf-8", errors="replace"))
        if m:
            return m.group(1).upper()
    return ""


# 语感基线 → 参考带覆盖（v4 问题#3：短句流书籍不该被通用区间天天狼来了）
VOICE_BANDS = {
    "A": {"avg": (11, 18), "short_lo": 0.30, "body_lo": 1.0, "max_run": 7},   # 悬念短句流
    "B": {"avg": (12, 20), "short_lo": 0.25, "body_lo": 0.8, "max_run": 8},   # 对话机锋流（话轮多→身体描写空间少）
    "C": {"avg": (14, 24), "short_lo": 0.20, "body_lo": 1.2, "max_run": 6},   # 系统说明流
}


def body_floor(book: Path):
    """身体词密度下限：book-config『身体词密度参考: X‰』显式覆盖 > 主型带 > 默认 1.0。"""
    for p in (book / "settings" / "book-config.md", book / "style-guide.md"):
        if not p.exists():
            continue
        m = re.search(r"身体词密度参考[：:]\s*([\d.]+)", p.read_text(encoding="utf-8", errors="replace"))
        if m:
            return float(m.group(1))
    return None


def voice_mode(book: Path) -> str:
    for p in (book / "style-guide.md", book / "settings" / "book-config.md"):
        if not p.exists():
            continue
        m = re.search(r"主型[：:]\s*([ABC])", p.read_text(encoding="utf-8", errors="replace"))
        if m:
            return m.group(1)
    # 未标主型时：PACING_TONE=punch / 节奏 punch → 按 A 短句流带，避免误报均句长
    for p in (book / "settings" / "book-config.md", book / "premise.md"):
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        if re.search(r"PACING_TONE[^\n]*`?punch", t, re.I) or re.search(r"节奏[：:]\s*punch", t, re.I):
            return "A"
    return ""


def metaphor_domain(book: Path):
    """OX 式文笔契约「比喻 ≤N 且出自 XX 域」→ 返回域词表（无则空）。"""
    bc = book / "settings" / "book-config.md"
    if not bc.exists():
        return []
    m = re.search(r"比喻域[：:]\s*([\u4e00-\u9fffa-zA-Z、|/]+)",
                  bc.read_text(encoding="utf-8", errors="replace"))
    if not m:
        return []
    words = re.split(r"[、|/]", m.group(1))
    return [w.strip() for w in words if len(w.strip()) >= 1]


def split_dialogue(text: str):
    """切成 [(类型, 片段)]：type ∈ narration / dialogue。成对引号内为对话。"""
    parts, buf, i, n = [], [], 0, len(text)
    in_q, q_char = False, ""
    for i, ch in enumerate(text):
        if not in_q and ch in QUOTE_OPEN:
            in_q, q_char = True, {"「": "」", "『": "』", '"': '"', "“": "”"}[ch]
            if buf:
                parts.append(("narration", "".join(buf)))
                buf = []
            buf.append(ch)
        elif in_q and ch == q_char:
            parts.append(("dialogue", "".join(buf) + ch))
            buf, in_q = [], False
        else:
            buf.append(ch)
    if buf:
        parts.append(("dialogue" if in_q else "narration", "".join(buf)))
    _ = n
    return parts


def narr_sentences(narration: str):
    sents = []
    for s in re.split(r"[。！？\n]", narration):
        s = s.strip("，、；：…—- ")
        if s:
            sents.append(s)
    return sents


def analyze(path: Path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in raw.splitlines() if ln.strip() and not ln.strip().startswith(("#", ">"))]
    text = "\n".join(lines)
    parts = split_dialogue(text)
    narration = "".join(p for t, p in parts if t == "narration")
    dialogues = [p for t, p in parts if t == "dialogue"]

    out = {}
    # A/B/C. 句长
    sents = narr_sentences(narration)
    lens = [len(re.sub(r"[^\u4e00-\u9fff]", "", s)) for s in sents]
    lens = [x for x in lens if x > 0]
    out["narr_sent_count"] = len(lens)
    if lens:
        out["avg_sent_len"] = round(sum(lens) / len(lens), 1)
        short = sum(1 for x in lens if x <= 9)
        mid = sum(1 for x in lens if 10 <= x <= 19)
        long_ = sum(1 for x in lens if x >= 20)
        total = len(lens)
        out["spectrum"] = {"short": round(short / total, 2), "mid": round(mid / total, 2),
                           "long": round(long_ / total, 2)}
        # C. 连续同型
        max_run, run = 1, 1

        def band(x):
            return 0 if x <= 9 else (1 if x <= 19 else 2)
        for a, b in zip(lens, lens[1:]):
            run = run + 1 if band(a) == band(b) else 1
            max_run = max(max_run, run)
        out["max_same_band_run"] = max_run

    # D. 身体词密度（全文计，含对话外叙述为主）
    han = len(re.findall(r"[\u4e00-\u9fff]", text)) or 1
    body_hits = sum(text.count(w) for w in BODY_WORDS)
    out["body_density_permille"] = round(body_hits / han * 1000, 2)

    # E. 话轮均长
    turns = [len(re.sub(r"[^\u4e00-\u9fff]", "", d)) for d in dialogues]
    turns = [x for x in turns if x > 0]
    out["turn_count"] = len(turns)
    if turns:
        out["avg_turn_len"] = round(sum(turns) / len(turns), 1)

    # F. 明喻
    sim = []
    for pat in SIMILE_PATTERNS:
        sim += re.findall(pat, text)
    out["simile_count"] = len(sim)
    out["similes"] = sim[:8]

    return out


def judge(m: dict, profile: str, chapter: str, band=None, domain=None, similes=None, book=None):
    warns = []
    lo, hi = (band or {}).get("avg", (14, 26))
    if m.get("avg_sent_len") and not (lo - 2 <= m["avg_sent_len"] <= hi + 4):
        warns.append(f"均句长 {m['avg_sent_len']}（本书语感带 {lo}-{hi}）")
    sp = m.get("spectrum")
    short_floor = (band or {}).get("short_lo", 0.20)
    if sp:
        if sp["long"] < 0.08:
            warns.append(f"长句占比 {sp['long']:.0%}（<8% = 电报腔倾向）")
        if sp["mid"] < 0.15:
            warns.append(f"中句占比 {sp['mid']:.0%}——长短两极分化")
    max_run_cap = (band or {}).get("max_run", 5)
    if m.get("max_same_band_run", 0) > max_run_cap:
        warns.append(f"最长连续同型句 {m['max_same_band_run']} 个（>{max_run_cap}：节奏单调）")
    body_floor_v = body_floor(book) if book else None
    if body_floor_v is None:
        body_floor_v = (band or {}).get("body_lo", 1.0)
    if m.get("body_density_permille", 99) < body_floor_v:
        warns.append(f"身体词密度 {m['body_density_permille']}‰（<1.0‰ 情绪悬空）")
    if m.get("turn_count", 0) >= 8 and m.get("avg_turn_len", 99) < 6:
        warns.append(f"话轮均长 {m['avg_turn_len']} 字（<6 且对话密集 = 空转闲聊）")
    cap = 2 if profile.startswith("HY") else 3
    if m.get("simile_count", 0) > cap * 2:
        warns.append(f"明喻疑似 {m['simile_count']} 处（宽匹配含误报；配额 ≤{cap}/章，超一倍须人工复核）")
    # 比喻域契约：明喻句不含任何域词 → 提示
    if domain and similes:
        off = [s for s in similes if not any(d in s for d in domain)]
        if len(off) >= 2:
            warns.append(f"{len(off)} 处明喻疑似超出约定域（域词：{'、'.join(domain[:6])}）——例：{off[0][:30]}")
    return warns


def main() -> int:
    ap = argparse.ArgumentParser(description="文笔量化基线报告器（WARN-only）")
    ap.add_argument("--all", dest="directory", default=None)
    ap.add_argument("positional", nargs="*", help="单章文件路径（与 --all 二选一）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    book = default_book_dir()
    directory = args.directory
    if not directory and args.positional and Path(args.positional[0]).is_dir():
        directory = args.positional[0]
    files = []
    if directory:
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 {p}")
            return 2
        book = resolve_book_from_chapters(p, getattr(args, "book_dir", "") or "")
        files = sorted(p.glob("*.md"), key=lambda x: x.name)
    elif args.positional:
        files = [Path(args.positional[0])]
        book = resolve_book_from_chapters(files[0].parent, getattr(args, "book_dir", "") or "")
    else:
        print("用法: python check_craft_metrics.py --all <章节目录> | <单章.md> [--json] [--book-dir 书根]")
        return 2
    if not files:
        print(f"错误: 未找到 .md 章节")
        return 2

    profile = model_profile(book)
    mode = voice_mode(book)
    band = VOICE_BANDS.get(mode)
    domain = metaphor_domain(book)
    results = {}
    print("=" * 64)
    print(f"文笔量化基线报告 · WARN-only · MODEL_PROFILE={profile or '未配置'}"
          f" · 语感主型={mode or '默认'}"
          + (f"·参考带{band['avg']}" if band else "")
          + (f"·比喻域{'/'.join(domain[:4])}" if domain else ""))
    print("=" * 64)
    for f in files:
        m = analyze(f)
        warns = judge(m, profile, f.name, band=band, domain=domain,
                      similes=m.get("similes"), book=book)
        results[f.name] = {"metrics": m, "warnings": warns}
        if args.json:
            continue
        sp = m.get("spectrum", {})
        print(f"\n【{f.name}】均句长={m.get('avg_sent_len')} "
              f"光谱 短{sp.get('short', 0):.0%}/中{sp.get('mid', 0):.0%}/长{sp.get('long', 0):.0%} "
              f"最长同型连跑={m.get('max_same_band_run')} "
              f"身体词={m['body_density_permille']}‰ "
              f"话轮均长={m.get('avg_turn_len', '—')}({m.get('turn_count', 0)}轮) "
              f"明喻≈{m['simile_count']}")
        for w in warns:
            print(f"  ⚠ {w}")

    if not args.json:
        total = sum(len(r["warnings"]) for r in results.values())
        print("\n结果: 报告完毕" + (f"，共 {total} 条告警（供自修与 editor 门参考，不拦截）" if total else "，各章基线均在参考区间"))
    else:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
