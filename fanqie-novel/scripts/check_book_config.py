#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_book_config.py — 前置条件：题材包必须显式指定（缺陷：判据无从选择）

这不是风格指标，也不是质量分：题材包决定「用哪套题材惯例」，缺省时任何判据都无从落地。
判据（客观）：settings/book-config.md 中存在非空的 GENRE_PACK 键。
缺失/为空即判红，输出须给出配置文件路径与缺失键，便于人工一步修正。
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_book_config"
DEFECT = "前置条件缺失（缺少题材包配置）"

RE_CFG = re.compile(r"^\s*[-*]?\s*([A-Z][A-Z0-9_]+)\s*[:：]\s*(.+?)\s*$")


def _candidates(opts):
    out = []
    if getattr(opts, "config", None):
        out.append(Path(opts.config))
    env_cfg = os.environ.get("FANQIE_BOOK_CONFIG")
    if env_cfg:
        out.append(Path(env_cfg))
    book_dir = getattr(opts, "book_dir", None) or os.environ.get("FANQIE_BOOK_DIR")
    if book_dir:
        out.append(Path(book_dir) / "settings" / "book-config.md")
    out.append(Path("novel/settings/book-config.md"))
    return out


def _parse(path: Path):
    cfg = {}
    for ln in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = RE_CFG.match(ln)
        if m:
            cfg[m.group(1)] = m.group(2).strip().strip("`'\"")
    return cfg


def scan(chapters, opts):
    cfg_path = next((p for p in _candidates(opts) if p and p.exists()), None)
    if cfg_path is None:
        return [{"gate": GATE, "file": "settings/book-config.md", "line": 0,
                 "rule": "CONFIG-MISSING",
                 "detail": "未找到 book-config.md：题材包未指定，无法选择判据", "snippet": ""}]
    cfg = _parse(cfg_path)
    genre = cfg.get("GENRE_PACK", "").strip()
    if not genre or genre.lower() in {"auto", "none", "未指定"}:
        return [{"gate": GATE, "file": str(cfg_path), "line": 0,
                 "rule": "GENRE-MISSING",
                 "detail": "题材包未指定：book-config.md 缺少有效 GENRE_PACK", "snippet": ""}]
    return []


def _args(ap):
    ap.add_argument("--config", default=None)
    ap.add_argument("--book-dir", default=None)


def main():
    return dc.run(GATE, DEFECT, scan, _args)


if __name__ == "__main__":
    dc.main_guard(main)
