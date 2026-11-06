#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第九轮单元测试：通用族模板并入正式链路 + 防过拟合不变量。

覆盖：
1. 10 个功能族都有三拍模板，未知族回退；
2. 模板只用通用语义词，不含任何具体书的人名/情节/专有设定；
3. derive_slots 给每个槽位附 beat，且 beat 与族模板一致；
4. build_derived_outline 产物能被 measure_structure_similarity 解析；
5. 同一族在不同题材下 beat 完全相同（题材无关性）。
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_derived_outline as BDO  # noqa: E402
import derive_slots as DS  # noqa: E402
import measure_structure_similarity as MSS  # noqa: E402
import structure_rules as SR  # noqa: E402

# 允许出现在模板里的通用语义词（不含书名/人名/地名/专有物）。
GENERIC_TOKENS = {
    "察觉", "取证", "揭示", "过渡", "日常", "情绪",
    "内省", "反常", "侵入", "代价", "对抗",
}


class FamilyBeatTemplateTest(unittest.TestCase):
    def test_all_families_have_three_beats(self):
        self.assertEqual(set(SR.FAMILY_BEATS), set(MSS.FAMILIES))
        for fam in MSS.FAMILIES:
            parts = SR.beat_track(fam).split(">")
            self.assertEqual(len(parts), 3, f"{fam} 不是三拍")
            self.assertTrue(all(p.strip() for p in parts), f"{fam} 有空节拍")

    def test_unknown_family_falls_back(self):
        self.assertEqual(SR.beat_track("不存在的族"),
                         ">".join(SR.FALLBACK_BEATS))

    def test_templates_are_genre_agnostic(self):
        tokens = {t for fam in MSS.FAMILIES for t in SR.beat_track(fam).split(">")}
        tokens |= set(SR.FALLBACK_BEATS)
        stray = tokens - GENERIC_TOKENS
        self.assertFalse(stray, f"模板出现非通用语义词：{stray}")


class FormalChainTest(unittest.TestCase):
    ROWS = [
        {"no": 1, "title": "第一章 旧楼里的灯"},
        {"no": 2, "title": "第二章 多出来的一扇门"},
        {"no": 3, "title": "第三章 名单上的空白"},
        {"no": 4, "title": "第四章 对峙"},
        {"no": 5, "title": "第五章 代价"},
    ]

    def test_derive_slots_attach_beat(self):
        res = DS.derive(list(self.ROWS), "title-only")
        for s in res["slots"]:
            self.assertEqual(s["beat"], SR.beat_track(s["family"]))
            self.assertEqual(len(s["beat"].split(">")), 3)

    def test_build_outline_is_parseable(self):
        res = DS.derive(list(self.ROWS), "title-only")
        text = BDO.build(res["slots"], "链路测试")
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False,
                                         encoding="utf-8") as fh:
            fh.write(text)
            path = fh.name
        prof = MSS.parse_profile(path)
        Path(path).unlink()
        self.assertEqual(len(prof["chapters"]), len(self.ROWS))
        self.assertEqual(len(prof["nodes"]), 3)
        self.assertEqual(len(prof["edges"]), 4)
        self.assertEqual({n["arch"] for n in prof["nodes"]},
                         {"主角", "谜面", "协助者"})

    def test_beat_is_genre_invariant(self):
        # 同样的族在三个题材下产出的 beat 必须逐字相同（模板不随题材变）
        fams = ["引入", "升级", "揭示", "对抗", "收束"]
        rows = [{"no": i + 1, "title": f"第{i + 1}章"} for i in range(len(fams))]
        fixed = {str(i + 1): f for i, f in enumerate(fams)}
        seen = {}
        for genre in ("mystery", "fantasy", "infinite"):
            res = DS.derive([dict(r) for r in rows], "title-only", fixed=fixed,
                            genre=genre)
            beats = {s["family"]: s["beat"] for s in res["slots"]}
            for fam in fams:
                seen.setdefault(fam, set()).add(beats[fam])
        for fam, vals in seen.items():
            self.assertEqual(len(vals), 1, f"{fam} 跨题材 beat 不一致：{vals}")

    def test_intensity_monotonic(self):
        self.assertEqual(SR.intensity_at(1, 10), 2.0)
        self.assertEqual(SR.intensity_at(10, 10), 8.0)
        vals = [SR.intensity_at(i, 10) for i in range(1, 11)]
        self.assertEqual(vals, sorted(vals))


if __name__ == "__main__":
    unittest.main()
