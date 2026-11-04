#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""两个相似度脚本的单元测试：构造已知相似/不相似样本，断言分数区间。"""

import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import measure_structure_similarity as mss  # noqa: E402
import measure_text_similarity as mts  # noqa: E402


def profile_md(functions, beats, intensities, gaps, nodes, edges) -> str:
    """生成可被 measure_structure_similarity 解析的最小档案。"""
    lines = ["| 章 | 卷 | 功能 | 节拍 | 钩子 | 强度 | 信息差 |",
             "|----|----|------|------|------|------|--------|"]
    for i, (f, b, s, g) in enumerate(zip(functions, beats, intensities, gaps), 1):
        lines.append(f"| {i} | {(i - 1) // 10 + 1} | {f} | {b} | 宣言 | {s} | {g} |")
    lines += ["", "## 关系网", "",
              "| 角色 | 原型 | 欲望 | 障碍 | 秘密 | 关系 |",
              "|------|------|------|------|------|------|"]
    for n in nodes:
        lines.append(f"| {n['role']} | {n['arch']} | 目标 | 阻碍 | 秘密 | {n['rel']} |")
    return "\n".join(lines)


def write(path: Path, text: str):
    path.write_text(text, encoding="utf-8")
    return str(path)


class TextSimilarityTest(unittest.TestCase):
    def test_identical_text_is_100(self):
        s = "江城广播中心的灯在凌晨亮起，修带子的年轻人听见了呼吸。" * 30
        g = mts.five_gram(s, s)
        lcs = mts.longest_common(s, s)
        self.assertEqual(g["containment"], 100.0)
        self.assertAlmostEqual(lcs["ratio"], 100.0, places=1)

    def test_disjoint_text_is_near_zero(self):
        a = "甲乙丙丁戊己庚辛壬癸" * 60
        b = "子丑寅卯辰巳午未申酉" * 60
        g = mts.five_gram(a, b)
        lcs = mts.longest_common(a, b)
        self.assertLess(g["containment"], 2.0)
        self.assertLess(lcs["ratio"], 2.0)

    def test_half_overlap_is_midrange(self):
        a = "春江潮水连海平海上明月共潮生" * 40
        b = a[: len(a) // 2] + "子丑寅卯辰巳午未申酉" * 40
        g = mts.five_gram(a, b)
        self.assertGreater(g["containment"], 30.0)
        self.assertLess(g["containment"], 60.0)

    def test_threshold_pass_and_fail(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = Path(d) / "a.md"
            p2 = Path(d) / "b.md"
            p3 = Path(d) / "c.md"
            write(p1, "甲" * 400)
            write(p2, "甲" * 400)
            write(p3, "乙" * 400)
            ok = mts.evaluate(str(p1), str(p2))
            bad = mts.evaluate(str(p1), str(p3))
            self.assertTrue(ok["text_similarity"] >= 90)
            self.assertFalse(bad["text_similarity"] > 10)


class StructureSimilarityTest(unittest.TestCase):
    FUN = ["开篇钩子", "重复验证", "反向注视", "知情者警告", "事实反转",
           "信息封锁", "第三方证词", "主动升级", "实体细化", "对峙峰值"]
    BEAT = ["目击>内省>悬置", "计数>规律>等待", "被注视>僵持>逃离",
            "短信>警告>否认", "查证>反转>恐惧", "搜索>删除>封口",
            "走访>证词>时间锚", "购买>工具>主动", "辨认>细节>确认", "对视>僵持>宣言"]
    NODES = [
        {"role": "许砚", "arch": "主角/观察者", "rel": "老聂:被警告、阮青:注视对象"},
        {"role": "老聂", "arch": "知情者/警告者", "rel": "许砚:保护"},
        {"role": "阮青", "arch": "谜面/受害者", "rel": "许砚:注视对象"},
    ]

    def _make(self, d, name, funcs, intensities):
        p = Path(d) / name
        md = profile_md(funcs, self.BEAT, intensities,
                        ["同步"] * len(funcs), self.NODES, None)
        return write(p, md)

    def test_identical_structure_is_100(self):
        with tempfile.TemporaryDirectory() as d:
            a = self._make(d, "a.md", self.FUN, list(range(1, 11)))
            b = self._make(d, "b.md", self.FUN, list(range(1, 11)))
            res = mss.evaluate(a, b)
            self.assertGreaterEqual(res["structure_similarity"], 99.0)
            for item in res["items"].values():
                self.assertAlmostEqual(item["score"], item["max"], places=1)

    def test_reordered_functions_lower_score(self):
        with tempfile.TemporaryDirectory() as d:
            a = self._make(d, "a.md", self.FUN, list(range(1, 11)))
            rev = list(reversed(self.FUN))
            b = Path(d) / "b.md"
            md = profile_md(rev, self.BEAT, list(range(1, 11)),
                            ["同步"] * len(rev), self.NODES, None)
            b = write(b, md)
            res = mss.evaluate(a, b)
            self.assertLess(res["items"]["功能序列"]["score"], 20)
            self.assertLess(res["structure_similarity"], 90)

    def test_flat_curve_lowers_arc_item(self):
        with tempfile.TemporaryDirectory() as d:
            a = self._make(d, "a.md", self.FUN, list(range(1, 11)))
            b = self._make(d, "b.md", self.FUN, [5] * 10)
            res = mss.evaluate(a, b)
            self.assertLess(res["items"]["升级曲线"]["score"], 5)

    def test_missing_relation_is_warned(self):
        with tempfile.TemporaryDirectory() as d:
            a = self._make(d, "a.md", self.FUN, list(range(1, 11)))
            b = write(Path(d) / "b.md", "| 章 | 卷 | 功能 | 节拍 | 钩子 | 强度 | 信息差 |\n"
                                       "|----|----|------|------|------|------|--------|\n"
                                       "| 1 | 1 | 开篇钩子 | 目击>内省>悬置 | 宣言 | 2 | 同步 |\n")
            res = mss.evaluate(a, b)
            self.assertTrue(res["warnings"])
            self.assertLess(res["items"]["关系网"]["score"], 10)


if __name__ == "__main__":
    unittest.main()
