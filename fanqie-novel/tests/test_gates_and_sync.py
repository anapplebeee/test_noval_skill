#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""已批准规则的回归测试：strict 台账默认、题材未指定阻断、镜像保守同步。

第十四轮起，「题材未指定阻断」从已下线的计分闸 check_chapter_quality 迁到
独立的 check_book_config.py（前置条件闸，不输出分数）。
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_all  # noqa: E402
import sync_mirrors  # noqa: E402

CHAPTER = """# 第1章 测试章

他站在窗前，江面黑着。

“灯亮了。”他说。

塔顶那扇窗有一盏灯，边缘发黄。他看了一眼表，记下时间。

“再看一遍。”他退回桌边，把磁带重新放进去。

耳机里只有底噪。窗外的灯还亮着，塔身像一块竖在夜里的石头。

他没有关窗，也没有坐下。
"""

CONFIG_NO_GENRE = """# book-config

- 对话比 5-20%
- 平均句长 ≤26
- 平均段长 ≤90
- 单段 ≤240
"""

CONFIG_MYSTERY = CONFIG_NO_GENRE.replace("# book-config", "# book-config\n\n- GENRE_PACK: `mystery`\n- GENRE_PACK_SOURCE: explicit")


def run_gate(tmp: Path, config_text: str) -> str:
    (tmp / "chapters").mkdir(parents=True, exist_ok=True)
    (tmp / "reports").mkdir(parents=True, exist_ok=True)
    (tmp / "chapters" / "ch001.md").write_text(CHAPTER, encoding="utf-8")
    (tmp / "reports" / "ch001-draft-plot.md").write_text(
        "- 目标：测试\n- 阻碍：测试\n- 代价：测试\n", encoding="utf-8")
    (tmp / "settings").mkdir(parents=True, exist_ok=True)
    (tmp / "settings" / "book-config.md").write_text(config_text, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_book_config.py"),
         "--all", str(tmp / "chapters"), "--book-dir", str(tmp),
         "--config", str(tmp / "settings" / "book-config.md")],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.stdout + proc.stderr


class GateRulesTest(unittest.TestCase):
    def test_strict_ledgers_default_on(self):
        self.assertIs(check_all.DEFAULT_STRICT_LEDGERS, True)

    def test_genre_missing_blocks(self):
        with tempfile.TemporaryDirectory() as d:
            out = run_gate(Path(d), CONFIG_NO_GENRE)
            self.assertIn("未指定", out)

    def test_genre_explicit_not_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            out = run_gate(Path(d), CONFIG_MYSTERY)
            self.assertNotIn("题材包未指定", out)

    def test_mirror_sync_is_conservative(self):
        self.assertFalse(sync_mirrors.should_copy(Path("novel/chapters/ch001.md")))
        self.assertFalse(sync_mirrors.should_copy(Path("tests/test_x.py")))
        self.assertFalse(sync_mirrors.should_copy(Path("scripts/__pycache__/x.pyc")))
        self.assertTrue(sync_mirrors.should_copy(Path("SKILL.md")))
        self.assertTrue(sync_mirrors.should_copy(Path("references/50-structure-template.md")))
        self.assertTrue(sync_mirrors.should_copy(Path("scripts/check_all.py")))


if __name__ == "__main__":
    unittest.main()
