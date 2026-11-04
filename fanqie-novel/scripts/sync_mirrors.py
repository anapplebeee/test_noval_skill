#!/usr/bin/env python3
"""
sync_mirrors.py — 把 work 区 skill 同步到 install-top / .dsh 运行时副本（2026-11-04 新增）

只同步四类内容：SKILL.md、agents/、references/、scripts/。
**绝不同步** novel/ 与运行时目录（.dsh、.workbuddy、analysis、avatars、novel、tests 等），
避免把用户书稿与状态覆盖到安装副本。

用法:
    python sync_mirrors.py --dry-run            # 只打印计划，不写盘
    python sync_mirrors.py --target all         # 同步 install-top 与 .dsh（默认）
    python sync_mirrors.py --target install-top
    python sync_mirrors.py --no-backup           # 跳过备份（不建议）

备份位置: X:/doc/_work/backup/install-copies-<YYYYmmdd-HHMMSS>/<install-top|dsh>/

退出码: 0 成功；2 用法错误；3 目标不存在（未安装）。
"""

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALL_TOP = Path.home() / ".workbuddy" / "skills" / "fanqie-novel"
DSH = INSTALL_TOP / ".dsh" / "skills" / "fanqie-novel"
BACKUP_ROOT = Path(r"X:\doc\_work\backup")

SYNC_ITEMS = ["SKILL.md", "agents", "references", "scripts"]
EXCLUDE_PARTS = {"__pycache__", "novel", "tests", "analysis", "avatars", "archive"}
EXCLUDE_SUFFIX = {".pyc", ".pyo"}


def should_copy(rel: Path) -> bool:
    if any(p in EXCLUDE_PARTS for p in rel.parts):
        return False
    if rel.suffix in EXCLUDE_SUFFIX:
        return False
    return True


def plan(src: Path, dst: Path):
    ops = []
    for item in SYNC_ITEMS:
        s = src / item
        if not s.exists():
            continue
        if s.is_file():
            ops.append((s, dst / item))
            continue
        for f in s.rglob("*"):
            if not f.is_file() or not should_copy(f.relative_to(src)):
                continue
            ops.append((f, dst / f.relative_to(src)))
    return ops


def backup(dst: Path, label: str, stamp: str, dry: bool):
    if not dst.exists():
        return None
    b = BACKUP_ROOT / f"install-copies-{stamp}" / label
    if dry:
        print(f"  [dry] 备份 {dst} -> {b}")
        return b
    b.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dst, b / dst.name, dirs_exist_ok=True)
    print(f"  备份: {b / dst.name}")
    return b


def sync_one(label: str, dst: Path, dry: bool, do_backup: bool, stamp: str) -> int:
    print(f"\n== {label}: {dst}")
    if not dst.exists():
        print(f"  ⏭ 目标不存在（未安装）：{dst}")
        return 3
    if do_backup:
        backup(dst, label, stamp, dry)
    ops = plan(ROOT, dst)
    copied = 0
    for s, d in ops:
        rel = s.relative_to(ROOT)
        if dry:
            print(f"  [dry] {rel}")
            copied += 1
            continue
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, d)
        copied += 1
    prune(dst, dry)
    print(f"  同步 {copied} 个文件（仅 SKILL.md / agents / references / scripts）")
    return 0


def prune(dst: Path, dry: bool) -> int:
    """删除目标端多出来的旧文件（仅限同步范围），避免孤儿脚本让副本数漂移。"""
    keep = {d for _, d in plan(ROOT, dst)}
    removed = 0
    for item in SYNC_ITEMS:
        s = dst / item
        if s.is_file():
            continue
        if not s.exists():
            continue
        for f in s.rglob("*"):
            if f.is_file() and f not in keep:
                rel = f.relative_to(dst)
                if dry:
                    print(f"  [dry] 删除孤儿: {rel}")
                else:
                    f.unlink()
                removed += 1
    if removed:
        print(f"  {'[dry] ' if dry else ''}清理孤儿文件 {removed} 个")
    return removed


def main() -> int:
    ap = argparse.ArgumentParser(description="同步 skill 到安装副本（排除 novel 与运行时目录）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--target", choices=["all", "install-top", "dsh"], default="all")
    ap.add_argument("--no-backup", action="store_true")
    args = ap.parse_args()

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    codes = []
    if args.target in ("all", "install-top"):
        codes.append(sync_one("install-top", INSTALL_TOP, args.dry_run, not args.no_backup, stamp))
    if args.target in ("all", "dsh"):
        codes.append(sync_one("dsh", DSH, args.dry_run, not args.no_backup, stamp))
    if codes and all(c == 3 for c in codes):
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
