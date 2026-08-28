#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
corpus_path.py — 热书语料库路径统一解析（单一事实源）

背景：语料库原为仓库外绝对路径 `X:/doc/fanqie-hot`，2026-08-28 随仓库迁移至
`<skill 根目录>/corpus/fanqie-hot`；原路径保留为目录联结（junction）做向后兼容，
使已安装的 skill 副本与外部项目不受影响。此前 7 个脚本各自硬编码盘符，
换机器/换盘即失效，故收敛为本模块。

解析顺序（先命中先用）：
  1. 环境变量 FANQIE_HOT_DIR —— 显式指定优先
  2. <skill 根目录>/corpus/fanqie-hot —— 语料已随仓库迁移，优先仓库内
  3. 历史绝对路径 X:/doc/fanqie-hot —— 向后兼容（迁移后该处为目录联结，仍可用）
  4. 兜底返回仓库内路径（便于报错信息指向预期位置）

用法（脚本内）：
    from corpus_path import default_hot_dir
    ap.add_argument("--hot-dir", default=default_hot_dir())

命令行诊断：
    python scripts/corpus_path.py            # 打印解析出的路径
    python scripts/corpus_path.py --check    # 检查是否存在，退出码 0/1
"""
import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN_REPO = ROOT / "corpus" / "fanqie-hot"
LEGACY = ("X:/doc/fanqie-hot",)


def default_hot_dir() -> str:
    """返回热书语料库默认路径（不保证存在）。"""
    env = os.environ.get("FANQIE_HOT_DIR", "").strip()
    if env:
        return env
    if IN_REPO.is_dir():
        return str(IN_REPO)
    for p in LEGACY:
        if os.path.isdir(p):
            return p
    return str(IN_REPO)


def main() -> int:
    ap = argparse.ArgumentParser(description="解析热书语料库默认路径（单一事实源）")
    ap.add_argument("--check", action="store_true",
                    help="仅检查语料目录是否存在，退出码 0=存在 1=不存在")
    args = ap.parse_args()
    d = default_hot_dir()
    if args.check:
        ok = os.path.isdir(d)
        extra = f"（{len(list(Path(d).iterdir()))} 个条目）" if ok else "（不存在）"
        print(f"{'✅' if ok else '❌'} 语料目录：{d}{extra}")
        return 0 if ok else 1
    print(d)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
