#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""measure_dialogue_calibre.py — 对话占比口径核查（第七轮，只读诊断）

背景：现有门禁/分型统计（`check_chapter_quality.py` / `style_profiles.py`）只把
**中文引号包裹的文字**算作对话。它可能漏掉三类对话性文字：
  1) 无引号直接引语（`他说：……`、`——你走`）；
  2) 无引号的转述/间接引语（`他说过几天就来`）；
  3) 心理独白中的引语（引号内部分其实已被现行口径计入，本脚本单列核对）。

本脚本不替代门禁：它同时输出「现行口径」与「修正口径」，用于判断历史数字是否可信。
修正口径 = 引号内文字 + 无引号直接引语 + 无引号转述（去重、按汉字计）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# 与 check_chapter_quality.QUOTE_RE 同义（含直引号兜底）
QUOTE_RE = re.compile(r"[“\"「『]([^”\"」』]{1,500})[”\"」』]")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# 引语引导：只认「说/问/答/喊…」后面紧跟冒号、逗号或直接接内容的句法。
# 刻意排除 听说/据说/小说/说明/虽说 等非引语词（左边界断言）。
SPEECH_LEAD = re.compile(
    r"(?<!听)(?<!据)(?<!小)(?<!说)(?<!解)(?<!劝)(?<!虽)"
    r"(?:说道|问道|答道|回道|应道|喊道|叫道|吼道|嚷道|笑道|冷声道|低声道|沉声道|"
    r"说|问|答|喊|叫|吼|嚷|嘀咕|嘟囔|念叨|吩咐|嘱咐|告诉|骂道|斥道|开口|插话|接口)"
    r"\s*(?:了一句|了几句|道|着|了|，|：|:|——)?\s*"
    r"([^“”\"「」『』。！？!?…\n]{2,60})"
)
# 无引号直接引语：行首破折号（——台词），或「引语动词＋冒号」后的内容
DASH_LINE = re.compile(r"(?:^|\n)\s*(?:——|—)\s*([^—\n]{2,60})")
COLON_DIRECT = re.compile(r"：\s*([^“”\"「」『』。！？!?…\n]{2,60})")
SPEECH_COLON = re.compile(
    r"(?<!听)(?<!据)(?<!小)(?<!说)(?<!解)(?<!劝)(?<!虽)"
    r"(?:说道|问道|答道|回道|应道|喊道|叫道|吼道|嚷道|笑道|低声说|沉声道|"
    r"说|问|答|喊|叫|吼|嚷|嘀咕|嘟囔|念叨|吩咐|嘱咐|告诉|骂道|斥道)\s*[：:]"
    r"\s*([^“”\"「」『』。！？!?…\n]{2,60})")

# 心理独白引导（引号内部分已被现行口径计入；这里仅用于核对）
MONOLOGUE = re.compile(r"(?:心想|心里想|暗想|心道|自语|默念|想着)\s*[：:，,]?\s*([^。！？!?…\n]{2,60})")


def cjk_len(s: str) -> int:
    return len(CJK_RE.findall(s or ""))


def strip_md(text: str) -> str:
    lines = [ln for ln in text.splitlines() if not ln.strip().startswith("#")]
    return "\n".join(lines)


def _spans(regex: re.compile, text: str) -> list[tuple[int, int]]:
    return [m.span(1) for m in regex.finditer(text) if cjk_len(m.group(1)) >= 2]


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def measure(text: str) -> dict:
    body = strip_md(text)
    total = cjk_len(body)
    quoted = _merge(_spans(QUOTE_RE, body))
    q_len = sum(cjk_len(body[a:b]) for a, b in quoted)

    # 无引号部分：先把引号区间抹掉，避免重复计数
    masked = list(body)
    for a, b in quoted:
        for i in range(a, b):
            masked[i] = "　"
    mask = "".join(masked)

    lead = _spans(SPEECH_LEAD, mask)
    dash = _spans(DASH_LINE, mask)
    colon = _spans(SPEECH_COLON, mask)
    extra = _merge(lead + dash + colon)
    extra_len = sum(cjk_len(mask[a:b]) for a, b in extra)

    # 严格修正：只加「可直接判定为台词」的两类（破折号台词、引语动词＋冒号）
    strict_extra = _merge(dash + colon)
    strict_len = sum(cjk_len(mask[a:b]) for a, b in strict_extra)

    mono = _spans(MONOLOGUE, mask)
    mono_len = sum(cjk_len(mask[a:b]) for a, b in mono)

    cur = q_len / total * 100 if total else 0.0
    strict = (q_len + strict_len) / total * 100 if total else 0.0
    fixed = (q_len + extra_len) / total * 100 if total else 0.0
    return {
        "total": total,
        "quoted": q_len,
        "strict_unquoted": strict_len,
        "unquoted_speech": extra_len,
        "monologue_unquoted": mono_len,
        "current_ratio": round(cur, 2),
        "strict_ratio": round(strict, 2),
        "fixed_ratio": round(fixed, 2),
        "delta": round(fixed - cur, 2),
        "strict_delta": round(strict - cur, 2),
        "quote_share_of_fixed": round(q_len / max(1, q_len + extra_len) * 100, 1),
        "extra_samples": [mask[a:b] for a, b in extra[:12]],
    }


def summarize(files: list[Path]) -> dict:
    rows = []
    for f in files:
        r = measure(f.read_text(encoding="utf-8", errors="replace"))
        r["file"] = f.name
        rows.append(r)
    n = len(rows)
    if not n:
        return {"chapters": 0}
    mean_cur = sum(r["current_ratio"] for r in rows) / n
    mean_strict = sum(r["strict_ratio"] for r in rows) / n
    mean_fix = sum(r["fixed_ratio"] for r in rows) / n
    return {
        "chapters": n,
        "mean_current": round(mean_cur, 2),
        "mean_strict": round(mean_strict, 2),
        "mean_fixed": round(mean_fix, 2),
        "mean_strict_delta": round(mean_strict - mean_cur, 2),
        "mean_delta": round(mean_fix - mean_cur, 2),
        "max_strict_delta": max(r["strict_delta"] for r in rows),
        "max_delta": max(r["delta"] for r in rows),
        "min_current": min(r["current_ratio"] for r in rows),
        "max_current": max(r["current_ratio"] for r in rows),
        "min_fixed": min(r["fixed_ratio"] for r in rows),
        "max_fixed": max(r["fixed_ratio"] for r in rows),
        "quote_share_mean": round(
            sum(r["quote_share_of_fixed"] for r in rows) / n, 1),
        "rows": rows,
    }


def calibre_arg(value: str) -> str:
    """门禁/分型口径防呆：只接受 current|strict。

    宽松口径（把无引号转述也算对话）在第七轮实测中把《七楼的灯》从 3.14%
    抬到 12.77%、把《开局被甩》抬到 40.65%，属系统性假阳性。任何脚本参数
    传入 loose/fixed/宽松/转述 一律直接报错，避免有人改回宽松口径来“过门禁”。
    """
    v = (value or "").strip().lower()
    if v in {"current", "strict"}:
        return v
    raise argparse.ArgumentTypeError(
        f"--calibre「{value}」被禁止：门禁/分型只接受 current|strict。"
        "宽松口径（+无引号转述）会造成假阳性（七楼 3.14→12.77、开局→40.65），"
        "如需诊断请单独跑，不得用于判定或门禁。")


def main() -> int:
    ap = argparse.ArgumentParser(description="对话占比口径核查（现行 vs 修正）")
    ap.add_argument("--calibre", type=calibre_arg, default="current",
                    help="只接受 current|strict；loose/fixed/宽松 直接报错（防呆）")
    ap.add_argument("--all", help="章节目录（ch*.md）")
    ap.add_argument("--book", action="append", default=[],
                    help="书目录，可重复；输出每本汇总")
    ap.add_argument("--chapters", type=int, default=10, help="每本取前 N 章（默认 10）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--show", type=int, default=0, help="每本展示前 N 个被补回的片段（抽查用）")
    args = ap.parse_args()

    targets = []
    if args.all:
        targets.append(("dir", Path(args.all)))
    targets += [(Path(b).name, Path(b)) for b in args.book]
    if not targets:
        ap.print_help()
        return 2

    out = {}
    for name, d in targets:
        files = sorted(d.glob("ch*.md"))[:args.chapters]
        if not files:
            print(f"错误: {d} 无 ch*.md")
            return 2
        out[name] = summarize(files)

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    print("=" * 92)
    print("对话占比口径核查（现行=仅引号；严格修正=+破折号台词/引语动词冒号；宽松=+转述）")
    print(f"口径策略：{args.calibre}（宽松口径已禁用：loose/fixed/宽松 参数会直接报错）")
    print("=" * 92)
    print(f"{'书':<26}{'章':>3}{'现行':>8}{'严格修正':>10}{'严格差':>8}{'宽松':>8}{'宽松差':>8}{'引号占比':>9}")
    print("-" * 92)
    for name, s in out.items():
        print(f"{name[:24]:<26}{s['chapters']:>3}{s['mean_current']:>7.2f}%"
              f"{s['mean_strict']:>9.2f}%{s['mean_strict_delta']:>+8.2f}"
              f"{s['mean_fixed']:>7.2f}%{s['mean_delta']:>+8.2f}"
              f"{s['quote_share_mean']:>8.1f}%")
    print("-" * 92)
    for name, s in out.items():
        print(f"\n[{name}] 逐章（现行 → 严格 → 宽松）")
        for r in s["rows"]:
            print(f"  {r['file'][:24]:<26}{r['current_ratio']:>5.2f}% → "
                  f"{r['strict_ratio']:>5.2f}% → {r['fixed_ratio']:>5.2f}%")
        if args.show:
            print(f"  抽查：宽松口径补回的前 {args.show} 段")
            for x in s["rows"][0]["extra_samples"][:args.show]:
                print("   >", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
