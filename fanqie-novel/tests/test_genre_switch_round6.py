#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第六轮换题材验收单元测试：族映射到新题材包、分型误判回退、句长双峰检测。"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import derive_slots as DS  # noqa: E402
import style_profiles as SP  # noqa: E402
import check_sentence_distribution as SD  # noqa: E402


class GenreSwitchTest(unittest.TestCase):
    def test_fantasy_pack_registered(self):
        self.assertIn("fantasy", DS.GENRE_PRIOR)

    def test_prior_rows_map_to_fantasy_not_mystery(self):
        rows = DS._prior_rows(12, "fantasy")
        fams = [r["family_hint"] for r in rows]
        self.assertEqual(len(fams), 12)
        self.assertEqual(fams[0], "引入")
        # 玄幻包的前 12 章以升级为主，这是与悬疑包最关键的区别
        self.assertGreaterEqual(fams.count("升级"), 5)
        mystery = [r["family_hint"] for r in DS._prior_rows(12, "mystery")]
        self.assertNotEqual(fams, mystery)
        valid = {"引入", "升级", "揭示", "对抗", "代价", "回收", "转折", "情绪回报", "过渡", "收束"}
        self.assertTrue(set(fams) <= valid)


class ProfileFallbackTest(unittest.TestCase):
    def test_fantasy_narrative(self):
        self.assertEqual(SP.detect_profile("fantasy", 3.14), "narrative-driven")

    def test_fantasy_dialogue(self):
        self.assertEqual(SP.detect_profile("fantasy", 20.0), "dialogue-driven")

    def test_unknown_genre_mid_dialogue_falls_back(self):
        self.assertEqual(SP.detect_profile("no-such-pack", 15.0), "mixed")

    def test_missing_inputs_fall_back(self):
        self.assertEqual(SP.detect_profile(None, None), "mixed")


class BimodalTest(unittest.TestCase):
    SHORT = "河面很静风也停了"
    LONG = "他站在船头一动不动地看着水底那块被泥沙压了三十年的青石在退水后的第七天傍晚慢慢露出越来越宽的边角来"
    MID = "他把竹篙横在船头，水面上的光一点点收进芦苇丛里，岸上没有人说话"

    def test_short_long_interleave_fails(self):
        text = "".join((self.SHORT + "。") + (self.LONG + "。") for _ in range(10))
        res = SD.analyze_text(text)
        self.assertFalse(res["ok"])
        self.assertLess(res["p25"], SD.MIN_P25)
        self.assertTrue(any("P25" in r for r in res["reasons"]))

    def test_three_long_run_fails(self):
        text = (self.SHORT + "。") * 9 + (self.LONG + "。") * 3
        res = SD.analyze_text(text)
        self.assertFalse(res["ok"])
        self.assertGreater(res["max_run_gt45"], SD.MAX_RUN_GT45)

    def test_uniform_long_passes(self):
        text = (self.MID + "。") * 12
        res = SD.analyze_text(text)
        self.assertTrue(res["ok"])


if __name__ == "__main__":
    unittest.main()
