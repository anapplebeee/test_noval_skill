#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十轮单元测试：节拍坍缩修复 + L2 样本外推。

覆盖：
1. 10 族的三拍经归一化后仍是 3 个不同桶（不再坍缩成 2 拍）；
2. `日常` / `内省` 不再被 `过渡` / `情绪` 吞掉；
3. 节拍数按原样展开（不补拍、不丢拍）；
4. `derive_slots --length N` 在样本只有 K 章时补到 N 章，超出部分标 prior。
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import beat_ablation as BA  # noqa: E402
import measure_structure_similarity as MSS  # noqa: E402
import structure_rules as SR  # noqa: E402


class BeatArchFixTest(unittest.TestCase):
    def test_all_families_keep_three_distinct_archs(self):
        for fam in MSS.FAMILIES:
            parts = SR.beat_track(fam).split(">")
            archs = [BA._beat_arch(x) for x in parts]
            self.assertEqual(len(archs), 3, f"{fam} 三拍数量变了")
            self.assertEqual(len(set(archs)), 3,
                             f"{fam} 归一化后坍缩为 {archs}")

    def test_fallback_keeps_three_distinct_archs(self):
        archs = [BA._beat_arch(x) for x in SR.FALLBACK_BEATS]
        self.assertEqual(len(set(archs)), 3)

    def test_daily_and_introspection_are_own_buckets(self):
        for token in ("日常", "内省", "过渡", "情绪"):
            self.assertEqual(BA._beat_arch(token), token,
                             f"{token} 被别的桶吞掉了")

    def test_beat_count_is_expanded_not_padded(self):
        # 5 章 × 3 拍 = 15 个节拍，不多不少
        import build_derived_outline as BDO
        slots = [{"no": i + 1, "family": fam, "beat": SR.beat_track(fam)}
                 for i, fam in enumerate(MSS.FAMILIES[:5])]
        text = BDO.build(slots, "t")
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False,
                                         encoding="utf-8") as fh:
            fh.write(text)
            path = fh.name
        prof = MSS.parse_profile(Path(path))
        Path(path).unlink()
        self.assertEqual(len(BA.beats(prof["chapters"])), 15)


class LengthExtrapolationTest(unittest.TestCase):
    def test_length_fills_remaining_with_prior(self):
        with tempfile.TemporaryDirectory() as td:
            toc = Path(td) / "toc.txt"
            toc.write_text("\n".join(f"第{i}章 标题{i}" for i in range(1, 6)) + "\n",
                           encoding="utf-8")
            out = Path(td) / "slots.json"
            cmd = [sys.executable, str(ROOT / "scripts" / "derive_slots.py"),
                   "--toc", str(toc), "--length", "30", "--out", str(out)]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(len(data["slots"]), 30)
            self.assertEqual(data["extrapolated"], 25)
            tail = data["slots"][5:]
            self.assertTrue(all(s["source"] == "prior" for s in tail))
            head = data["slots"][:5]
            self.assertTrue(all(s["source"] != "prior" for s in head))


if __name__ == "__main__":
    unittest.main()
