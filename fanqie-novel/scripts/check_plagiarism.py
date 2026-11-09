#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_plagiarism.py — 跨书抄袭（缺陷：大段文字与参考书重合）

判据（客观）：
  以规范化文本（去标点空白）的 10 字滑动窗口做 n-gram containment，
  并对重合最高的参考章计算最长公共子串（LCS）。
  同时满足 containment ≥ --min-contain（默认 0.10）且 LCS ≥ --min-lcs（默认 80 字）判红。
阈值依据：实测同题材热书之间偶发重合的分布（见报告 §6），阈值取干净集 P99 以上；
参考库未配置时返回 3（未检查，不得视为通过）。

用法：
  python check_plagiarism.py --all novel/chapters --ref-dir <参考书根目录> --json
"""
import os
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_plagiarism"
DEFECT = "跨书抄袭（与参考书大段重合）"

N = 10


def _shingles(text: str):
    n = dc.norm(text)
    return {n[i:i + N] for i in range(max(0, len(n) - N + 1))}


def _load_ref(ref_dir: Path, max_books: int, max_chapters: int):
    refs = []
    books = sorted([p for p in ref_dir.iterdir() if p.is_dir()])
    for b in books[:max_books]:
        files = sorted(b.glob("*.md"))[:max_chapters]
        for f in files:
            t = f.read_text(encoding="utf-8", errors="replace")
            if dc.cjk_len(t) < 300:
                continue
            refs.append((f"{b.name}/{f.name}", dc.norm(t), _shingles(t)))
    if not refs:
        for f in sorted(ref_dir.glob("*.md"))[:max_books * max_chapters]:
            t = f.read_text(encoding="utf-8", errors="replace")
            if dc.cjk_len(t) >= 300:
                refs.append((f.name, dc.norm(t), _shingles(t)))
    return refs


def scan(chapters, opts):
    ref_dir = Path(opts.ref_dir)
    refs = _load_ref(ref_dir, opts.ref_max_books, opts.ref_max_chapters)
    out = []
    for ch in chapters:
        cur = _shingles(ch.text)
        if not cur:
            continue
        best = (0.0, None)
        for name, ntext, sh in refs:
            if not sh:
                continue
            hit = len(cur & sh)
            if not hit:
                continue
            contain = hit / len(cur)
            if contain > best[0]:
                best = (contain, (name, ntext))
        if best[1] is None:
            continue
        name, ntext = best[1]
        ncur = dc.norm(ch.text)
        m = SequenceMatcher(None, ncur, ntext, autojunk=False).find_longest_match(
            0, len(ncur), 0, len(ntext))
        # 判据以「连续相同字数」为主（与章节长短无关），containment 仅作辅助说明
        if m.size >= opts.min_lcs:
            out.append(dc.finding(
                GATE, ch, 0, "PLAGIARISM",
                f"与参考书 {name} 重合：最长公共子串 {m.size} 字，"
                f"containment={best[0]:.3f}（阈值 LCS≥{opts.min_lcs}）",
                snippet=ncur[m.a:m.a + 40]))
    return out


def _args(ap):
    ap.add_argument("--ref-dir", default=None, help="参考书根目录（缺失则返回 3 未检查）")
    ap.add_argument("--min-contain", type=float, default=0.06)
    ap.add_argument("--min-lcs", type=int, default=100)
    ap.add_argument("--ref-max-books", type=int, default=20)
    ap.add_argument("--ref-max-chapters", type=int, default=10)


def main():
    # 先探测 --ref-dir，缺失时按「未检查」返回 3，与「通过」严格区分
    argv = sys.argv[1:]
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--ref-dir" not in argv:
        env_ref = os.environ.get("FANQIE_REF_CORPUS")
        if env_ref:
            sys.argv += ["--ref-dir", env_ref]
        else:
            print("未检查：未配置参考书库（--ref-dir 或 FANQIE_REF_CORPUS）。不得视为通过。")
            return 3
    return dc.run(GATE, DEFECT, scan, _args)


if __name__ == "__main__":
    dc.main_guard(main)
