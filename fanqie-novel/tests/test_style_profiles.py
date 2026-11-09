#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""分型基线（第二轮）单元测试：分型判定、分位数阈值推导、两本热书 ≥85 回归、盲测产物评分。

全部用例均可在 `python -m unittest discover -s tests` 下运行；
依赖外部语料/盲测产物的用例在路径缺失时自动 skip，不伪造结论。
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import style_profiles as SP  # noqa: E402

CORPUS = Path(r"X:\doc\fanqie-novel-corpus\fanqie-hot")
NARRATIVE_BOOK = CORPUS / "七楼的灯"
DIALOGUE_BOOK = CORPUS / "开局被甩，我转身成为亿万富翁"
BLIND_OUTLINE = ROOT / "_validation_blind" / "outline.md"
BLIND_PROFILE = ROOT / "_structure_profile" / "nstsz.md"
BLIND_CHAPTERS = ROOT / "_validation_blind" / "chapters"
BLIND_BOOK_DIR = ROOT / "_validation_blind"


def run_json(script: str, args: list[str]) -> dict:
    """跑脚本并解析 stdout 的 JSON；脚本以非零码退出时 JSON 仍应可解析。"""
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script)] + args,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out = proc.stdout.strip()
    start = out.find("{")
    if start < 0:
        raise AssertionError(f"{script} 无 JSON 输出，stderr={proc.stderr[:200]}")
    return json.loads(out[start:])


def gate_book(book: Path, profile: str, book_dir: Path | None = None) -> dict:
    return run_json("check_chapter_quality.py", [
        "--all", str(book), "--book-dir", str(book_dir or book),
        "--profile", profile, "--corpus-mode", "--min-cjk", "800", "--json",
    ])


class DetectProfileTest(unittest.TestCase):
    def test_narrative_below_12(self):
        self.assertEqual(SP.detect_profile("mystery", 8.99), "narrative-driven")
        self.assertEqual(SP.detect_profile("mystery", 11.99), "narrative-driven")

    def test_dialogue_at_18_and_above(self):
        self.assertEqual(SP.detect_profile("mystery", 18.0), "dialogue-driven")
        self.assertEqual(SP.detect_profile("mystery", 34.79), "dialogue-driven")

    def test_middle_keeps_genre_default(self):
        # 12–18 之间：题材默认是 narrative-driven 就保持，不因中间值强行翻型
        self.assertEqual(SP.detect_profile("mystery", 15.0), "narrative-driven")
        self.assertEqual(SP.detect_profile(None, 15.0), "mixed")

    def test_no_measurement_uses_genre_default(self):
        self.assertEqual(SP.detect_profile("scifi"), "narrative-driven")
        self.assertEqual(SP.detect_profile("romance"), "dialogue-driven")
        self.assertEqual(SP.detect_profile("unknown-genre"), "mixed")

    def test_invalid_profile_rejected(self):
        with self.assertRaises(ValueError):
            SP.load_profile("no-such-profile")


class DeriveThresholdsTest(unittest.TestCase):
    def _row(self, ratio, sent, para, max_para, run, meta, turn):
        return {
            "ratio": ratio, "avg_sentence": sent, "avg_para": para,
            "max_para": max_para, "narration_run": run,
            "metaphor_density": meta, "turn_density": turn,
            "ban_per_1k": {}, "open_dup_max": 2, "end_dup_max": 2,
        }

    def test_requires_at_least_five_chapters(self):
        with self.assertRaises(ValueError):
            SP.derive_thresholds([self._row(5, 20, 30, 100, 5, 4, 3)] * 4)

    def test_percentile_rules(self):
        rows = [
            self._row(5, 18, 20, 80, 3, 2, 2),
            self._row(8, 20, 25, 90, 4, 3, 3),
            self._row(10, 22, 30, 100, 5, 4, 4),
            self._row(12, 24, 35, 110, 6, 5, 5),
            self._row(15, 26, 40, 120, 7, 6, 6),
        ]
        th = SP.derive_thresholds(rows, {"宣言": 3, "悬置": 2, "平收": 1})
        self.assertAlmostEqual(th["dialogue"][0], 6.2, places=2)   # P10 线性插值
        self.assertAlmostEqual(th["dialogue"][1], 13.8, places=2)  # P90
        self.assertAlmostEqual(th["sentence_max"], 25.2, places=2)  # P90
        self.assertAlmostEqual(th["para_avg_max"], 38.0, places=2)
        self.assertAlmostEqual(th["para_max"], 139.2, places=1)    # P90 × 1.2
        self.assertEqual(th["narration_run_max"], 8)               # round(6.6×1.2)
        self.assertEqual(th["open_dup_max"], 3)                    # max(3, P90)
        # 平收不计入目标分布
        self.assertEqual(th["hook_types"], ["宣言", "悬置"])
        self.assertAlmostEqual(th["hook_distribution"]["宣言"], 0.6, places=4)


class HotBookRegressionTest(unittest.TestCase):
    """《七楼的灯》按 narrative、《开局被甩》按 dialogue 都必须 ≥85。"""

    @unittest.skipUnless(NARRATIVE_BOOK.exists(), "缺少语料《七楼的灯》")
    def test_narrative_hot_book_at_least_85(self):
        d = gate_book(NARRATIVE_BOOK, "narrative-driven")
        self.assertGreaterEqual(d["book_rubric"], 85.0)
        self.assertEqual(d["failed"], 0)

    @unittest.skipUnless(DIALOGUE_BOOK.exists(), "缺少语料《开局被甩，我转身成为亿万富翁》")
    def test_dialogue_hot_book_at_least_85(self):
        d = gate_book(DIALOGUE_BOOK, "dialogue-driven")
        self.assertGreaterEqual(d["book_rubric"], 85.0)
        self.assertEqual(d["failed"], 0)

    @unittest.skipUnless(NARRATIVE_BOOK.exists(), "缺少语料《七楼的灯》")
    def test_wrong_profile_would_fail_narrative_book(self):
        # 反向验证：用对话驱动分型量叙述驱动的书，对话占比必须落在该分型下限之外。
        # 第十二轮起 rubric 不再计对话区间/句长等文本风格维度（判别力测试判其无判别力），
        # 分型错配改由硬闸 H1（对话占比低于下限）拦住；语料模式不产出 fails，
        # 因此直接比对实测对话占比与分型区间。
        d = gate_book(NARRATIVE_BOOK, "dialogue-driven")
        lo = d["thresholds"]["dialogue"][0]
        self.assertLess(sum(r["ratio"] for r in d["results"]) / len(d["results"]), lo)


class BlindTestScoringTest(unittest.TestCase):
    """盲测产物：结构分如实低于 100，文本相似度 ≤10%，盲测正文过门禁。"""

    @unittest.skipUnless(BLIND_PROFILE.exists() and BLIND_OUTLINE.exists(), "缺少盲测档案/大纲")
    def test_structure_similarity_is_honest(self):
        d = run_json("measure_structure_similarity.py", [
            "--a", str(BLIND_PROFILE), "--b", str(BLIND_OUTLINE), "--json"])
        score = d["structure_similarity"]
        self.assertGreater(score, 0)
        self.assertLess(score, 100.0)

    @unittest.skipUnless(BLIND_CHAPTERS.exists() and NARRATIVE_BOOK.exists(), "缺少盲测正文")
    def test_text_similarity_within_10_percent(self):
        d = run_json("measure_text_similarity.py", [
            "--a", str(CORPUS / "脑内特搜组"), "--b", str(BLIND_CHAPTERS),
            "--window", "5", "--json"])
        self.assertLessEqual(d["text_similarity"], 10.0)

    @unittest.skipUnless(BLIND_CHAPTERS.exists() and BLIND_BOOK_DIR.exists(), "缺少盲测正文")
    def test_blind_chapters_pass_gate(self):
        d = gate_book(BLIND_CHAPTERS.resolve(), "narrative-driven", BLIND_BOOK_DIR.resolve())
        self.assertGreaterEqual(d["book_rubric"], 75.0)
        self.assertEqual(d["failed"], 0)

    @unittest.skipUnless(BLIND_CHAPTERS.exists(), "缺少盲测正文")
    def test_hook_types_are_not_monotone(self):
        d = gate_book(BLIND_CHAPTERS.resolve(), "narrative-driven", BLIND_BOOK_DIR.resolve())
        types = {r["hook_type"] for r in d["results"]}
        self.assertGreaterEqual(len(types), 2, f"钩子单一：{types}")


if __name__ == "__main__":
    unittest.main()
