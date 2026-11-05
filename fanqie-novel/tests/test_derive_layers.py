# -*- coding: utf-8 -*-
"""第五轮新增单测：三层输入降级、迭代校准幂等、族序列最小变更。"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import derive_slots as D  # noqa: E402


SYNO = "公路求生，车队迁徙，路上遇到诡异序列与禁区，杀不死的奇物正在逼近。"
SAMPLE = (
    "贴子上说，城外的序列会自己升级。老麦警告过，别在夜里赶路。"
    "另一个帖子说，序列又变了。禁区的广播每天都念同一份名单。"
    "老麦说，车队不能停。广播里提到序列，车队也听见了。"
    "第三次广播说，序列就在前面。"
)


def _rows(titles):
    return [{"no": i + 1, "title": t, "body": "", "beat": ""}
            for i, t in enumerate(titles)]


class LayerDegradeTest(unittest.TestCase):
    def test_no_synopsis_no_samples_degrades_to_title_only(self):
        ctx = D._book_context("", "")
        self.assertIsNone(ctx["prior"])
        self.assertIsNone(ctx["assoc"])

    def test_synopsis_only_keeps_prior_without_assoc(self):
        ctx = D._book_context(SYNO, "")
        self.assertIsNotNone(ctx["prior"])
        self.assertIsNone(ctx["assoc"])
        self.assertAlmostEqual(sum(ctx["prior"].values()), 1.0, places=3)

    def test_samples_only_keep_assoc_without_prior(self):
        ctx = D._book_context("", SAMPLE)
        self.assertIsNone(ctx["prior"])
        self.assertIsNotNone(ctx["assoc"])

    def test_synopsis_tag_block_is_stripped(self):
        tagged = "【题材标签：非无脑爽文】" + SYNO
        self.assertEqual(D._book_context(tagged, ""), D._book_context(SYNO, ""))

    def test_title_only_result_is_unaffected_by_empty_context(self):
        rows = _rows(["封路", "车队", "物资", "对峙"])
        a = D.derive(rows, "title-only")
        b = D.derive(copy.deepcopy(rows), "title-only", ctx=D._book_context("", ""))
        self.assertEqual(a["slots"], b["slots"])

    def test_layers_shrink_when_inputs_missing(self):
        """端到端：有标题无简介/无样本时 layers 逐层降级，不报不存在的层。"""
        import contextlib
        import io
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "toc.txt").write_text("封路\n车队\n物资\n对峙\n", encoding="utf-8")
            toc = str(root / "toc.txt")
            syn = str(root / "syn.txt")
            (root / "syn.txt").write_text(SYNO, encoding="utf-8")

            def _run(argv):
                buf = io.StringIO()
                old = sys.argv
                sys.argv = ["derive_slots.py"] + argv
                try:
                    with contextlib.redirect_stdout(buf):
                        D.main()
                finally:
                    sys.argv = old
                return json.loads(buf.getvalue())

            title_only = _run(["--toc", toc, "--json"])
            self.assertEqual(title_only["layers"], ["titles"])
            self.assertFalse(title_only["source"].get("synopsis"))

            plus_syn = _run(["--toc", toc, "--synopsis", syn, "--json"])
            self.assertEqual(plus_syn["layers"], ["titles", "synopsis"])

            sample_dir = root / "samples"
            sample_dir.mkdir()
            (sample_dir / "ch001.md").write_text(SAMPLE, encoding="utf-8")
            (sample_dir / "ch002.md").write_text(SAMPLE, encoding="utf-8")
            full = _run(["--toc", toc, "--synopsis", syn,
                         "--sample-dir", str(sample_dir), "--samples", "2", "--json"])
            self.assertEqual(full["layers"], ["titles", "synopsis", "samples"])


class IdempotenceTest(unittest.TestCase):
    def test_same_inputs_give_identical_sequence(self):
        rows = _rows(["封路", "车队", "第一铁律", "清点物资", "对峙", "收束"])
        ctx = D._book_context(SYNO, SAMPLE)
        a = D.derive(copy.deepcopy(rows), "title-only", ctx=ctx)
        b = D.derive(copy.deepcopy(rows), "title-only", ctx=ctx)
        self.assertEqual([s["family"] for s in a["slots"]],
                         [s["family"] for s in b["slots"]])
        self.assertEqual(a["counts"], b["counts"])

    def test_calibration_twice_with_fixed_is_stable(self):
        rows = _rows(["封路", "车队", "第一铁律", "清点物资", "对峙", "收束"])
        ctx = D._book_context(SYNO, SAMPLE)
        kw = dict(ctx=ctx, seq_prior=True, fixed={1: "引入", 3: "过渡"})
        a = D.derive(copy.deepcopy(rows), "title-only", **kw)
        b = D.derive(copy.deepcopy(rows), "title-only", **kw)
        self.assertEqual([s["family"] for s in a["slots"]],
                         [s["family"] for s in b["slots"]])


class MinimalChangeTest(unittest.TestCase):
    def test_fixed_prefix_is_respected(self):
        rows = _rows(["封路", "车队", "第一铁律", "清点物资", "对峙", "收束"])
        out = D.derive(rows, "title-only", fixed={1: "引入", 3: "过渡"})
        self.assertEqual(out["slots"][0]["family"], "引入")
        self.assertEqual(out["slots"][2]["family"], "过渡")
        self.assertEqual(out["slots"][0]["confidence"], 0.95)

    def test_calibration_changes_only_weak_chapters(self):
        """前缀锁定 + 转移先验只应改写少数弱证据章，不得整体重排。"""
        rows = _rows(["封路", "车队", "第一铁律", "清点物资", "对峙", "收束"])
        base = D.derive(copy.deepcopy(rows), "title-only")
        cal = D.derive(copy.deepcopy(rows), "title-only", seq_prior=True,
                       fixed={1: "引入", 3: "过渡"})
        diff = [s["no"] for s, b in zip(cal["slots"], base["slots"])
                if s["family"] != b["family"] and s["no"] not in (1, 3)]
        self.assertLessEqual(len(diff), 2, f"改动过多：{diff}")
        self.assertGreaterEqual(len(cal["slots"]), 6)


if __name__ == "__main__":
    unittest.main()
