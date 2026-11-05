#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三轮单测：通用功能族判定、derive_slots 归纳/降级、盲测产物评分。"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import derive_slots as DS  # noqa: E402
import measure_structure_similarity as MS  # noqa: E402

CORPUS = Path(r"X:\doc\fanqie-novel-corpus\fanqie-hot")
QLD = CORPUS / "七楼的灯"
QLD_GOLD = ROOT / "_structure_profile" / "family-gold-qld.json"
ECHO_OUTLINE = ROOT / "_validation_struct" / "outline.md"
ECHO_GOLD = ROOT / "_structure_profile" / "family-gold-echo.json"
NSTSZ = ROOT / "_structure_profile" / "nstsz.md"
BLIND = ROOT / "_validation_blind"


def run_json(script: str, args: list[str]) -> dict:
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *args],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = p.stdout.strip()
    # 兼容前置 warning：取最后一个 JSON 起始位置
    start = out.find("{")
    if start < 0:
        raise AssertionError(f"{script} 无 JSON 输出\nstdout={out}\nstderr={p.stderr}")
    return json.loads(out[start:])


class FamilyJudgmentTest(unittest.TestCase):
    """每族至少一个可判定的行为样本（标题/证据文本，非族名匹配）。"""

    CASES = [
        ("第一次走进档案馆，他接到一份遗书", 0.0, True, "引入"),
        ("连续三夜，同一扇窗同一道光", 0.05, False, "过渡"),
        ("保安老陈的第一条警告短信", 0.10, False, "升级"),
        ("那栋楼，早就荒废了十年", 0.14, False, "转折"),
        ("全网信息被删除的老楼", 0.18, False, "代价"),
        ("中介说：2008 年后再无活人", 0.21, False, "揭示"),
        ("她一动不动，只看着我这边", 0.32, False, "对抗"),
        ("我翻出公司旧档案", 0.93, False, "回收"),
        ("他笑了一下，把茶推过来", 0.75, False, "情绪回报"),
        ("最后一天，他把钥匙交了回来", 1.0, False, "收束"),
    ]

    def test_each_family(self):
        for text, x, first, want in self.CASES:
            got, conf, ev, _ = DS._score(text, x, first, x >= 0.99)
            self.assertEqual(want, got, f"{text} → {got}，证据 {ev}")
            self.assertGreaterEqual(conf, 0.5)

    def test_priority_cost_over_escalate(self):
        # 同时有"警告"和"删除"时，不可逆损失优先
        got, _, _, _ = DS._score("警告短信之后，全网记录被删除", 0.5, False, False)
        self.assertEqual("代价", got)


class DeriveAccuracyTest(unittest.TestCase):
    """《七楼的灯》《回声塔》人工标注对照，吻合度 ≥85%。"""

    @classmethod
    def setUpClass(cls):
        cls.qld = run_json("derive_slots.py", [
            "--book-dir", str(QLD), "--chapters", "3",
            "--gold", str(QLD_GOLD), "--json"])
        cls.echo = run_json("derive_slots.py", [
            "--profile", str(ECHO_OUTLINE),
            "--gold", str(ECHO_GOLD), "--json"])

    def test_qld_accuracy(self):
        self.assertGreaterEqual(self.qld["evaluation"]["accuracy"], 85.0)

    def test_echo_accuracy(self):
        self.assertGreaterEqual(self.echo["evaluation"]["accuracy"], 85.0)

    def test_confusion_matrix_shape(self):
        for result in (self.qld, self.echo):
            cm = result["evaluation"]["confusion"]
            self.assertEqual(set(DS.FAMILIES), set(cm))
            for row in cm.values():
                self.assertEqual(set(DS.FAMILIES), set(row))

    def test_major_confusions_bounded(self):
        self.assertLessEqual(len(self.qld["evaluation"]["misreads"]), 5)
        self.assertLessEqual(len(self.echo["evaluation"]["misreads"]), 5)


class DegradationTest(unittest.TestCase):
    """资料不足时的三条降级路径必须可运行、可标注、置信度受限。"""

    def test_prior_only(self):
        rows = DS._prior_rows(30, "mystery")
        r = DS.derive(rows, "prior-only")
        self.assertEqual("prior-only", r["degraded"])
        self.assertTrue(r["needs_review"])
        self.assertEqual(30, r["sample_n"])
        self.assertTrue(all(s["confidence"] <= 0.42 for s in r["slots"]))
        self.assertTrue(all(s["source"] == "prior" for s in r["slots"]))

    def test_sparse_title(self):
        rows = [{"no": i + 1, "title": t, "body": "", "beat": ""}
                for i, t in enumerate(["第一次接案", "警告短信", "旧档案"])]
        r = DS.derive(rows, "sparse-title")
        self.assertTrue(r["needs_review"])
        self.assertEqual(3, r["sample_n"])

    def test_position_only(self):
        rows = [{"no": i + 1, "title": "", "body": "", "beat": ""} for i in range(10)]
        r = DS.derive(rows, "position-only")
        self.assertTrue(all(s["source"] == "position-prior" for s in r["slots"]))
        self.assertTrue(all(s["confidence"] <= 0.45 for s in r["slots"]))

    def test_title_only_confidence_cap(self):
        rows = [{"no": 1, "title": "保安老陈的第一条警告短信", "body": "", "beat": ""},
                {"no": 2, "title": "全网信息被删除的老楼", "body": "", "beat": ""},
                {"no": 3, "title": "中介说：2008 年后再无活人", "body": "", "beat": ""},
                {"no": 4, "title": "我翻出公司旧档案", "body": "", "beat": ""},
                {"no": 5, "title": "最后一天，他把钥匙交了回来", "body": "", "beat": ""}]
        r = DS.derive(rows, "title-only")
        self.assertTrue(all(s["confidence"] <= 0.72 for s in r["slots"]))


class BlindArtifactTest(unittest.TestCase):
    """盲测产物：结构 ≥75、文本 ≤10%、族序列 ≥28/30、5 章门禁 ≥90 且 0 FAIL。"""

    @classmethod
    def setUpClass(cls):
        cls.struct = run_json("measure_structure_similarity.py",
                              ["--a", str(NSTSZ), "--b", str(BLIND / "outline.md"), "--json"])
        cls.text = run_json("measure_text_similarity.py",
                            ["--a", str(BLIND / "chapters"), "--b", str(QLD), "--json"])
        cls.gate = run_json("check_chapter_quality.py",
                            ["--all", str(BLIND / "chapters"),
                             "--book-dir", str(BLIND), "--profile", "narrative-driven",
                             "--corpus-mode", "--min-cjk", "800", "--json"])

    def test_structure_score(self):
        self.assertGreaterEqual(self.struct["structure_similarity"], 75.0)

    def test_text_similarity(self):
        self.assertLessEqual(self.text["text_similarity"], 10.0)

    def test_family_sequence_coverage(self):
        diag = self.struct["family_diagnostics"]
        self.assertGreaterEqual(30 - len(diag["mismatches"]), 28)

    def test_chapter_gate(self):
        self.assertGreaterEqual(self.gate["book_rubric"], 90.0)
        self.assertEqual([], self.gate.get("failed_chapters") or [])


if __name__ == "__main__":
    unittest.main()
