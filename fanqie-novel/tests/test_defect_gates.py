#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十四轮缺陷闸正例/变异体用例。

每个用例都是「干净文本不触发 + 注入单一缺陷后触发」，对应报告 §2 的变异测试口径。
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import defect_core as dc  # noqa: E402
import check_compliance as C  # noqa: E402
import check_dup_text as D  # noqa: E402
import check_escape_residue as E  # noqa: E402
import check_markdown_residue as M  # noqa: E402
import check_meta_text as T  # noqa: E402
import check_number_conflict as N  # noqa: E402
import check_plagiarism as P  # noqa: E402
import check_quote_balance as Q  # noqa: E402
import check_time_order as TO  # noqa: E402
import check_chapter_numbering as CN  # noqa: E402

CLEAN_BODY = (
    "# 第1章 雨夜\n\n"
    "他把伞收了，抖了抖水。\n\n"
    "“走吧。”她说。\n\n"
    "他点点头，跟在她身后。\n\n"
    "雨点砸在铁皮棚上，声音很密。\n"
)


def mk(name: str, text: str, num=None):
    return dc.Chapter(path=Path(name), name=name, text=text, lines=text.splitlines(),
                      cjk=dc.cjk_len(text), num=num if num is not None else dc.chapter_no(name),
                      heading=next((ln.strip() for ln in text.splitlines() if ln.strip()), ""))


class DefectGateTest(unittest.TestCase):
    def test_escape_residue(self):
        self.assertEqual([], E.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY.replace("雨点砸在", "雨点\\n砸在")
        self.assertTrue(E.scan([mk("ch001.md", bad)], None))

    def test_markdown_residue(self):
        self.assertEqual([], M.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY + "\n**他愣住**\n"
        self.assertTrue(M.scan([mk("ch001.md", bad)], None))

    def test_meta_text(self):
        self.assertEqual([], T.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY + "\nTODO：补一段打斗。\n"
        self.assertTrue(T.scan([mk("ch001.md", bad)], None))

    def test_quote_balance(self):
        self.assertEqual([], Q.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY.replace("“走吧。”", "走吧。”")
        self.assertTrue(Q.scan([mk("ch001.md", bad)], None))

    def test_dup_paragraph(self):
        self.assertEqual([], D.scan([mk("ch001.md", CLEAN_BODY)], None))
        para = "他把伞收了，抖了抖水，然后抬头看了看对面那扇还亮着灯的窗户，心里忽然一沉。"
        bad = f"# 第1章 雨夜\n\n{para}\n\n他往前走了两步。\n\n{para}\n"
        self.assertTrue(D.scan([mk("ch001.md", bad)], None))

    def test_number_conflict(self):
        self.assertEqual([], N.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY + "\n他记得，那段路足有四十公里。\n\n后来才知道，那段路足有六十公里。\n"
        self.assertTrue(N.scan([mk("ch001.md", bad)], None))

    def test_number_conflict_hp(self):
        bad = CLEAN_BODY + "\nHP：120/100\n"
        self.assertTrue(N.scan([mk("ch001.md", bad)], None))

    def test_time_order(self):
        self.assertEqual([], TO.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY + "\n第五天，他回到城里。\n\n第三天，他再次出发。\n"
        self.assertTrue(TO.scan([mk("ch001.md", bad)], None))

    def test_time_order_relative_day_not_flagged(self):
        """「第二天」是「次日」相对叙事，不能因远处有「第七天」就判倒流。"""
        text = (CLEAN_BODY + "\n河床露到第七天，水位落到刻痕下面。\n\n"
                + "老人说他最后一次下水，回来时线已经长到心口，第二天人就没了。\n")
        self.assertEqual([], TO.scan([mk("ch001.md", text)], None))

    def test_time_order_one_two_day_regression(self):
        """紧邻计数序列时，「第三天 → 第二天」仍应判为回退（不是整段豁免）。"""
        bad = CLEAN_BODY + "\n第三天，他还在城里。\n\n第二天，他再次出发。\n"
        self.assertTrue(TO.scan([mk("ch001.md", bad)], None))

    def test_compliance(self):
        self.assertEqual([], C.scan([mk("ch001.md", CLEAN_BODY)], None))
        bad = CLEAN_BODY + "\n想拿货的加微信 abc12345，电话 13800138000，冰毒现货。\n"
        self.assertTrue(C.scan([mk("ch001.md", bad)], None))

    def test_chapter_numbering_gap(self):
        chs = [mk(f"ch00{i}.md", f"# 第{i}章 标题\n\n正文。\n", i) for i in (1, 2, 4)]
        self.assertTrue(CN.scan(chs, None))
        ok = [mk(f"ch00{i}.md", f"# 第{i}章 标题\n\n正文。\n", i) for i in (1, 2, 3)]
        self.assertEqual([], CN.scan(ok, None))

    def test_plagiarism(self):
        ref_line = ("他站在桥头，看着河水一寸寸漫上来，忽然想起很多年前那个同样下着雨的午后，"
                    "那个人也是这样站在他面前，笑着说了一句他至今都没听懂的话。") * 8
        with tempfile.TemporaryDirectory() as td:
            ref = Path(td) / "ref"
            ref.mkdir()
            (ref / "ch001.md").write_text("# 第1章 参考\n\n" + ref_line + "\n", encoding="utf-8")
            opts = type("O", (), dict(ref_dir=ref, min_contain=0.06, min_lcs=100,
                                      ref_max_books=20, ref_max_chapters=10))
            clean = [mk("ch001.md", CLEAN_BODY)]
            self.assertFalse(P.scan(clean, opts))
            bad = CLEAN_BODY + ref_line + "\n"
            self.assertTrue(P.scan([mk("ch009.md", bad)], opts))


if __name__ == "__main__":
    unittest.main()
