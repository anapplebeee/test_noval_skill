import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import rewrite_sentence_length as R  # noqa: E402


class RewriteSentenceLengthTest(unittest.TestCase):
    def test_merges_short_narration_without_touching_quotes(self):
        text = "他停了一下。窗外很黑。\u201c你还在吗？\u201d他问。"
        out = R.fix_paragraph(text, 22.3, 50.0)
        self.assertIn("\u201c你还在吗？\u201d", out)      # 引号内台词原样
        self.assertNotIn("他停了一下。窗外很黑。", out)   # 短句已合并

    def test_splits_runaway_sentence(self):
        long = "，".join(["他把盒子放回架子，把标签贴正，把磁带倒回起点"] * 6) + "，最后才关掉台灯。"
        out = R.fix_paragraph(long, 22.3, 50.0)
        self.assertTrue(len(out) >= len(long) - 2)        # 标点替换不丢字
        self.assertGreaterEqual(out.count("。"), 2)       # 至少拆成两句

    def test_profile_targets_stay_in_range(self):
        for profile in ("narrative-driven", "dialogue-driven"):
            th = __import__("style_profiles").load_profile(profile)
            self.assertLess(th["sentence_min"], th["sentence_target"])
            self.assertLess(th["sentence_target"], th["sentence_max"])


if __name__ == "__main__":
    unittest.main()
