#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第七轮单元测试：题材槽位判别力、负样本拒绝、近邻题材混淆、回退安全。

对应报告第②③節；所有断言都可用 `python -m unittest discover -s tests` 复跑。
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import derive_slots as DS  # noqa: E402
import genre_slots as GS  # noqa: E402


class SlotCoverageTest(unittest.TestCase):
    def test_every_pack_has_discriminative_slots(self):
        for genre in GS.PACKS:
            c = GS.completeness(genre)
            self.assertGreaterEqual(c["slots"], 5, genre)
            self.assertEqual(c["discriminative"], c["slots"],
                             f"{genre} 有槽位缺判别特征")

    def test_fantasy_requested_slots_present(self):
        names = {s["name"]: s for s in GS.PACKS["fantasy"]["slots"]}
        expected = {
            "世界观铺陈": "揭示", "势力门派角逐": "对抗", "资源功法争夺": "对抗",
            "闭关突破晋级": "升级", "试炼斗法": "对抗", "师承传承": "回收",
            "机缘秘境": "回收", "反噬代价": "代价",
        }
        for name, fam in expected.items():
            self.assertIn(name, names)
            self.assertEqual(names[name]["family"], fam)
            self.assertGreaterEqual(len(names[name]["cues"]), 6)
            self.assertTrue(names[name]["syntax"])
            self.assertTrue(names[name]["structure"])

    def test_packs_are_not_cue_copies(self):
        rows = GS.census()
        self.assertTrue(all(r["max_overlap"] < 0.2 for r in rows), rows)


class NegativeSampleTest(unittest.TestCase):
    """异题材文本冒充 fantasy，必须被拒绝或低置信命中。"""

    SAMPLES = {
        "mystery": "凌晨两点，监控里那具尸体又坐了起来。他查档、走访、比对证词，旧案卷宗里全是失踪者的名单。",
        "urban-growth": "被裁员那天他被当众嘲笑。手机弹出系统面板：签到奖励到账。三天后他在酒会上打脸，对方跪下求饶。",
        "romance": "她和王爷有婚约，却被嫡女替嫁进侯府。冷战半月，他撑着伞来送药，说那只是一场误会。",
        "historical": "饥荒那年，县令带衙役来征赋税，里正把最后半袋粮抬走。族老却在祠堂里算计着夺产。",
        "scifi": "辐射警报响时，基地断电，氧气配额只剩三成。检测样本后，哨塔外出现尸潮。",
    }

    def test_foreign_packs_rejected(self):
        for owned, text in self.SAMPLES.items():
            top = GS.classify(text)[0]
            self.assertNotEqual(top["genre"], "fantasy", owned)
            self.assertLess(GS.affinity(text, "fantasy"), 20, owned)

    def test_noise_is_unknown_not_hit(self):
        top = GS.classify("今天天气很好，我们去河边走走，顺便买点菜。")[0]
        self.assertEqual(top["genre"], "unknown")
        self.assertFalse(top["accepted"])


class ConfusionTest(unittest.TestCase):
    def test_xianxia_and_fantasy_merge_into_one_pack(self):
        text = "少年在宗门大比上斗法，外门弟子围剿，闭关三月终破境。"
        self.assertEqual(GS.classify(text)[0]["genre"], "fantasy")
        # 本轮不新增仙侠包：玄幻/仙侠/西幻合并为 fantasy（报告如实标注）
        self.assertNotIn("xianxia", GS.PACKS)

    def test_infinite_flow_has_own_pack(self):
        text = "快穿任务结算：宿主完成副本，主神发放积分。"
        self.assertEqual(GS.classify(text)[0]["genre"], "infinite")
        names = [s["name"] for s in GS.PACKS["infinite"]["slots"]]
        self.assertIn("副本通关结算", names)
        self.assertNotIn("任务位面（无限流）", [s["name"] for s in GS.PACKS["scifi"]["slots"]])

    def test_infinite_gate_rejects_single_world_system_novel(self):
        # 系统流单世界：有宿主/任务/抹杀，但没有多世界切换证据 → 不得判无限流
        text = "任务共享系统绑定，宿主完成任务，失败就被抹杀。"
        self.assertFalse(GS.infinite_gate(text)["passed"])
        self.assertNotEqual(GS.classify(text)[0]["genre"], "infinite")


class FeatureInjectionFallbackTest(unittest.TestCase):
    def test_genre_on_adds_fantasy_slot_features(self):
        feats, ev = DS._features("宗门大比，外门弟子被围剿", genre="fantasy")
        self.assertIn("confront", feats)
        self.assertTrue(any("题材槽位" in e for e in ev))

    def test_genre_off_keeps_legacy_behaviour(self):
        feats, ev = DS._features("宗门大比，外门弟子被围剿")
        self.assertNotIn("confront", feats)
        self.assertFalse(any("题材槽位" in e for e in ev))

    def test_title_slot_maps_daily_cultivation_to_transition(self):
        on, _ = DS._features("初探灵气", title_only=True, genre="fantasy")
        off, _ = DS._features("初探灵气", title_only=True)
        self.assertIn("transit", on)
        self.assertNotIn("transit", off)

    def test_unknown_genre_does_not_crash(self):
        feats, ev = DS._features("宗门大比", genre="no-such-pack")
        self.assertEqual({}, feats)


if __name__ == "__main__":
    unittest.main()
