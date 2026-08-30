#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_hook_agenda.py — 钩子议程生成（G3·钩子治理从事后改事前）

InkOS 用 hookAgenda 在每章「事先」规划推进/回收哪些钩子；原 skill 只有超窗告警
（事后罚款）。本脚本从伏笔台账（novel/foreshadowing.md）解析「开放且在窗口内」的
钩子，生成 `novel/hook-agenda-chNNN.md` 模板，让写章前就排好本章的钩子计划。

支持的台账格式（同 check_foreshadow_ledger.py）：
  格式 A 表格：| ID | 内容 | 埋设章 | 窗口 | 状态 | 回收章 |
  格式 B 列表：### 链名（Ch12 起） / - Ch12 内容。回收窗口：ch25。

约定：`--book-dir`（或 FANQIE_BOOK_DIR）指向 **novel/ 目录本身**（与
check_money_ledger.py 等一致）；未指定时自动探测 cwd/novel/。

用法：
  python build_hook_agenda.py --chapter 42
  python build_hook_agenda.py --chapter 42 --book-dir <书目录>/novel

输出：novel/hook-agenda-ch042.md（本章钩子计划模板，供 novelist 勾选执行）
退出码：0 正常生成；2 用法/无台账。
"""
import argparse
import os
import re
import sys
from pathlib import Path

CH_RE = re.compile(r"(?:ch|第)\s*(\d+)\s*(?:章)?", re.I)
WINDOW_RE = re.compile(r"(?:预计)?(?:回收)?窗口\s*[:：]\s*ch?\s*(\d+)", re.I)


def resolve_book(book_dir: str | None) -> Path:
    """--book-dir / FANQIE_BOOK_DIR 指向 novel/ 目录本身。"""
    if book_dir:
        return Path(book_dir)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (Path.cwd() / "novel", Path.cwd()):
        if cand.exists():
            return cand
    return Path.cwd() / "novel"


def find_ledger(book: Path) -> Path | None:
    cands = [
        book / "foreshadowing.md",
        book / "tracker" / "foreshadow.md",
        book.parent / "foreshadowing.md" if book.name != "novel" else None,
        Path("novel/foreshadowing.md"),
        Path("foreshadowing.md"),
    ]
    if os.environ.get("FANQIE_BOOK_DIR"):
        b = Path(os.environ["FANQIE_BOOK_DIR"])
        cands += [b / "foreshadowing.md", b / "tracker" / "foreshadow.md"]
    cands = [c for c in cands if c]
    for c in cands:
        if c.exists():
            return c
    return None


def _parse_int(cell: str):
    cell = (cell or "").strip()
    m = CH_RE.search(cell)
    if m:
        return int(m.group(1))
    m = re.search(r"\d+", cell)
    return int(m.group(0)) if m else None


def parse_ledger(text: str):
    """返回钩子列表 [{id, content, plant_ch, window, status}]。表格按列解析窗口/状态。"""
    hooks = []
    lines = text.splitlines()
    # 格式 A：列感知表格解析
    header_idx = None
    col = {}
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        norm = [c.lower() for c in cells]
        if any("id" in c or "编号" in c for c in norm):
            header_idx = True
            col = {
                "id": next((i for i, c in enumerate(norm) if "id" in c or "编号" in c), 0),
                "内容": next((i for i, c in enumerate(norm) if "内容" in c or "描述" in c), 1),
                "埋设章": next((i for i, c in enumerate(norm) if "埋设" in c or "埋下" in c), 2),
                "窗口": next((i for i, c in enumerate(norm) if "窗口" in c or "期限" in c), 3),
                "状态": next((i for i, c in enumerate(norm) if "状态" in c or "status" in c), 4),
            }
            continue
        if not header_idx:
            continue
        if all(re.fullmatch(r"[-:：\s]+", c) for c in cells):
            continue
        if not cells or not cells[0]:
            continue
        hid = cells[col["id"]]
        if not re.match(r"[A-Za-z]?\d+", hid):
            continue
        raw_status = cells[col["状态"]] if col["状态"] < len(cells) else "开放"
        status = "回收" if any(w in raw_status for w in ("已回收", "已闭环", "回收完")) else "开放"
        win_cell = cells[col["窗口"]] if col["窗口"] < len(cells) else ""
        window = _parse_int(win_cell) or 30
        plant = _parse_int(cells[col["埋设章"]]) if col["埋设章"] < len(cells) else 0
        hooks.append({"id": hid,
                      "content": cells[col["内容"]][:40] if col["内容"] < len(cells) else "",
                      "plant_ch": plant or 0, "window": window, "status": status})
    if hooks:
        return hooks
    # 格式 B：列表（- 开头，带 Ch 编号）
    cur_sec = 0
    for line in lines:
        sec = CH_RE.search(line) if line.startswith("#") else None
        if line.startswith("#") and sec:
            cur_sec = int(sec.group(1))
        if line.strip().startswith("-") or line.strip().startswith("·"):
            mch = CH_RE.search(line)
            mw = WINDOW_RE.search(line)
            plant = int(mch.group(1)) if mch else cur_sec
            window = int(mw.group(1)) if mw else 30
            status = "回收" if ("已回收" in line or "已闭环" in line) else "开放"
            content = line.strip().lstrip("-·").strip()
            hid = f"F{cur_sec:03d}{plant:03d}" if plant else "Fx"
            hooks.append({"id": hid, "content": content[:40], "plant_ch": plant,
                          "window": window, "status": status})
    return hooks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", type=int, required=True, help="目标章号")
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()

    book = resolve_book(args.book_dir)
    ledger = find_ledger(book)
    if not ledger:
        print(f"错误: 未找到伏笔台账（{book}/foreshadowing.md 或 novel/foreshadowing.md）")
        return 2
    hooks = parse_ledger(ledger.read_text(encoding="utf-8", errors="replace"))
    ch = args.chapter
    # 开放且在窗口内（窗口 >= 本章）：本章可推进/回收
    candidates = [h for h in hooks if h["status"] == "开放" and h["window"] >= ch]

    out_dir = book
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"hook-agenda-ch{ch:03d}.md"
    lines = [f"# 钩子议程 · ch{ch:03d}（G3·写前排程）", "",
             f"> 来源：{ledger.name} · 共 {len(hooks)} 钩子，本章候选 {len(candidates)} 条",
             "> novelist 写章前勾选本章计划「推进/回收」的钩子；写后由 check_hook_agenda.py 比对实际。", ""]
    if not candidates:
        lines += ["（本章无窗口内开放钩子，可专注新钩子埋设或情节推进。）"]
    else:
        lines += ["| 钩子ID | 内容 | 埋设章 | 回收窗口 | 本章计划 |",
                  "|--------|------|--------|----------|----------|"]
        for h in candidates:
            lines.append(f"| {h['id']} | {h['content']} | {h['plant_ch'] or '-'} | "
                         f"ch{h['window']} | □推进 / □回收 |")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"✅ 已生成 {out}（{len(candidates)} 条窗口内开放钩子待排程）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
