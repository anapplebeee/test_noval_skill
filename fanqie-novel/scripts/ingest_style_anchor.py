#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ingest_style_anchor.py — 把“改前/改后”成对样例写入 book-config §九.6 风格锚点银行

用法:
    python scripts/ingest_style_anchor.py --scene 情绪 --old "他感到愤怒" --new "指节抵着桌面，白下去，又松开" --reason "身体先于情绪名"
    python scripts/ingest_style_anchor.py --scene 对白 --old-file before.txt --new-file after.txt --book-config novel/settings/book-config.md
    python scripts/ingest_style_anchor.py --scene 钩子 --old ... --new ... --dry-run

规则：
  - 去重：old 完全相同的条目不重复写入
  - 上限：默认 20 行，超出删除最旧的数据行
  - 多行文本用 <br> 合并，单格截断 80 字
"""
import argparse
import os
import re
import sys
from pathlib import Path


def default_config():
    if os.environ.get("FANQIE_BOOK_DIR"):
        return Path(os.environ["FANQIE_BOOK_DIR"]) / "settings" / "book-config.md"
    return Path(__file__).resolve().parents[1] / "novel" / "settings" / "book-config.md"


def load_text(value, filepath):
    if filepath:
        return Path(filepath).read_text(encoding="utf-8").strip()
    return (value or "").strip()


def cell(text, limit=80):
    text = re.sub(r"\s*\n\s*", "<br>", text.strip())
    text = text.replace("|", "｜")
    return text[:limit] + ("…" if len(text) > limit else "")


def insert_anchor(text, scene, old, new, reason, max_rows):
    # 定位锚点银行的表格头
    if "### 6. 风格锚点银行" not in text:
        raise SystemExit("book-config 中未找到「### 6. 风格锚点银行」，请先按模板补齐该节")
    header_i = text.find("| 场景类型 |", text.find("### 6. 风格锚点银行"))
    if header_i < 0:
        raise SystemExit("锚点银行表格头未找到")
    sep_i = text.find("\n", header_i) + 1
    sep_e = text.find("\n", sep_i) + 1
    maint_i = text.find("**维护规则**", sep_e)
    if maint_i < 0:
        maint_i = text.find("\n## ", sep_e)
    if maint_i < 0:
        maint_i = len(text)

    table = text[sep_e:maint_i]
    rows = [l for l in table.splitlines() if l.strip().startswith("|") and l.strip() != "|"]
    new_row = f"| {cell(scene, 12)} | {cell(old)} | {cell(new)} | {cell(reason, 30)} |"
    # 去重
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[1] == cell(old):
            print("已存在相同 old 条目，跳过。")
            return text
    if len(rows) >= max_rows:
        rows = rows[-(max_rows - 1):]
    rows.append(new_row)
    new_table = "\n".join(rows) + "\n"
    return text[:sep_e] + new_table + text[maint_i:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, help="场景类型，如 情绪/对白/打脸/钩子")
    ap.add_argument("--old", default="")
    ap.add_argument("--new", default="")
    ap.add_argument("--old-file", default="")
    ap.add_argument("--new-file", default="")
    ap.add_argument("--reason", default="用户/编辑认可改写")
    ap.add_argument("--book-config", default="")
    ap.add_argument("--max-rows", type=int, default=20)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--write", action="store_true", help="兼容参数：默认即写入，保留此参数便于脚本调用")
    args = ap.parse_args()

    old = load_text(args.old, args.old_file)
    new = load_text(args.new, args.new_file)
    if not old or not new:
        print("old 与 new 均不能为空（--old/--old-file，--new/--new-file）")
        return 2

    cfg = Path(args.book_config) if args.book_config else default_config()
    if not cfg.exists():
        print(f"book-config 不存在: {cfg}")
        return 2
    text = cfg.read_text(encoding="utf-8")
    updated = insert_anchor(text, args.scene, old, new, args.reason, args.max_rows)
    if args.dry_run:
        section = updated[updated.find("### 6. 风格锚点银行"):updated.find("**维护规则**")]
        rows = [l for l in section.splitlines() if l.strip().startswith("|") and l.strip() != "|"]
        print(f"dry-run：将写入 {cfg}，1 行新锚点（当前节共 {len(rows)} 个表格行）")
        print(updated[updated.find("### 6. 风格锚点银行"):updated.find("**维护规则**")][:600])
        return 0
    cfg.write_text(updated, encoding="utf-8")
    print(f"已写入风格锚点 -> {cfg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
