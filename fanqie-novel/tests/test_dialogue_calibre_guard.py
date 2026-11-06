#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""门禁口径防呆：宽松对话口径必须被脚本直接拒绝（第八轮）。"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "measure_dialogue_calibre.py"


class CalibreGuardTest(unittest.TestCase):
    def _run(self, calibre: str):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--calibre", calibre,
             "--all", str(ROOT / "_validation_fantasy" / "chapters")],
            capture_output=True, text=True, encoding="utf-8", errors="replace")

    def test_loose_is_rejected(self):
        r = self._run("loose")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("被禁止", r.stderr)
        self.assertIn("current|strict", r.stderr)

    def test_fixed_and_chinese_alias_are_rejected(self):
        for name in ("fixed", "宽松", "转述"):
            r = self._run(name)
            self.assertEqual(r.returncode, 2, name)

    def test_strict_is_allowed(self):
        r = self._run("strict")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("口径策略：strict", r.stdout)


if __name__ == "__main__":
    unittest.main()
