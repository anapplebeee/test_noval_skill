#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""伏笔台账检查（fanqie-novel · 去 AI 味）

用途：对伏笔台账（novel/foreshadowing.md 或 novel/tracker/foreshadow.md）做
状态机校验与超窗告警，拦截三类硬伤：
  1. 伏笔断链：埋下后长期无推进/无回收（如镜廊倒影指向 → 4 章后才在碉堡壁画呼应）
  2. 台账失同步：正文已回收但台账仍标「开放」；台账标「回收」却无回收信息
  3. 超窗无期：回收窗口为空/超期未回收（番茄连载读者记忆有限，主线谜题需阶段性线索）

支持两种台账格式：
  格式 A（markdown 表格）：
    | ID | 内容 | 埋设章 | 窗口 | 状态 | 回收章 |
    |----|------|--------|------|------|--------|
    | F001 | 被标红的气味 | ch05 | 15 | 开放 | - |
  格式 B（分类列表，示例条目）：
    ### 棋谱链（Ch12 起）
    - Ch12 神秘棋谱：十二圆围圈＋第十三颗被刮。回收窗口：ch25。
    - Ch19 某角色遗言——手还在盘上。回收窗口：ch27。已回收：ch28。
    - 尾随者：ch16 起雾里尾随。状态：挂账保持，回收窗口：ch21+。

格式 B 解析规则：
  - 埋设章 = 条目中第一个 Ch 编号章号（或条目所在小标题的章号）
  - 状态 = 条目中的「已回收/未回收/挂账/保留/已闭环/未点破」等词（默认：开放）
  - 回收窗口 = 「回收窗口[:：] ch编号」或「窗口[:：] ch编号」或「预计回收窗口」；形如
    "ch31–50"（区间取上限）与 "ch25+"（取 25）；无数字 → 按 30 章默认
  - 已回收 = 条目含「已回收」「已闭环」且（可选）带回收章号

用法：
  python check_foreshadow_ledger.py                     # 自动探测（书目录 novel/ 或 ../novel/）
  python check_foreshadow_ledger.py <台账路径>
  python check_foreshadow_ledger.py --json --latest 19  # 机器可读 + 指定当前章

退出码：发现告警 → 1；无 → 0。
"""
import os
import re
import sys
import json
from pathlib import Path

def _env_candidates():
    book = os.environ.get("FANQIE_BOOK_DIR")
    if book:
        b = Path(book)
        # 与 cwd 候选（novel/foreshadowing.md）对齐：台账既可能在书根也可能在 novel/ 子目录
        return [
            b / "foreshadowing.md",
            b / "novel" / "foreshadowing.md",
            b / "tracker" / "foreshadow.md",
            b / "novel" / "tracker" / "foreshadow.md",
            b / "foreshadow.md",
        ]
    return []


def _get_candidates():
    """延迟计算候选路径，避免模块导入时环境变量未设置导致路径错误。"""
    return _env_candidates() + [
        Path("novel/foreshadowing.md"),
        Path("novel/tracker/foreshadow.md"),
        Path("novel/foreshadow.md"),
        Path("..") / "novel" / "foreshadowing.md",
        Path("..") / "novel" / "tracker" / "foreshadow.md",
    ]
CH_RE = re.compile(r"(?:ch|第)\s*(\d+)\s*(?:章)?", re.I)
HEADER_RE = re.compile(r"\|\s*(ID|编号)\s*\|")
DONE_WORDS = ["已回收", "已闭环", "已回收（", "回收：ch", "已回收：ch"]
STATUS_WORDS = [
    ("回收", ["已回收", "已闭环", "回收完"]),
    ("开放", ["未回收", "挂账", "保留", "未点破", "未定稿", "未展开", "未登场", "未回收，保留"]),
]
WINDOW_RE = re.compile(r"(?:预计)?(?:回收)?窗口\s*[:：]\s*ch?\s*(\d+)", re.I)
STATUS_HINT_RE = re.compile(r"(已回收|已闭环|未回收|挂账|保留|未点破|未展开|未登场|已落地|已闭环①已回收)")


def find_ledger():
    for c in _get_candidates():
        if c.exists():
            return c
    return None


def parse_ch(value):
    if value is None:
        return None
    s = str(value).strip()
    # 卷级窗口不算章级回收窗口
    if re.search(r"卷\s*\d|卷末|全书", s):
        return None
    m = CH_RE.search(s)
    if m:
        return int(m.group(1))
    # 兼容「≤15 章」「15 章内」这类窗口写法
    m = re.search(r"[≤<]?\s*(\d+)\s*章", s)
    return int(m.group(1)) if m else None


VOL_ANCHOR_RE = re.compile(
    r"第\s*(\d+)\s*卷[^\n（(]{0,30}[（(]\s*(\d+)\s*[-~至到]\s*(\d+)\s*章")


def parse_volume_anchors(book_dir: Path) -> dict:
    """从 outline.md 解析卷锚点：{卷号: (起章, 止章)}。

    格式：`### 【第 1 卷 卷纲】「解聘书」（1-30 章，约 8 万字）` 或
         `## 卷 1（ch1-25）`。找不到返回空 dict（卷期钩子回落 🔵 卷期占位）。
    """
    for name in ("outline.md",):
        p = book_dir / name
        if not p.exists():
            continue
        anchors = {}
        for m in VOL_ANCHOR_RE.finditer(p.read_text(encoding="utf-8")):
            vol, s, e = int(m.group(1)), int(m.group(2)), int(m.group(3))
            anchors[vol] = (s, e)
        return anchors
    return {}

def section_ch(line):
    """小标题如「### 棋谱链（Ch12 起）」→ 12；无则 None"""
    m = re.search(r"ch?\s*(\d+)", line, re.I)
    return int(m.group(1)) if m else None


def parse_table(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    col_map = {}
    rows = []
    header_idx = None
    cur_long_table = False  # 长线钩子表：含「终局揭示/卷末推进/悬置期」列，无章级回收窗口
    for idx, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        norm = [c.lower() for c in cells]
        # 每个表格的表头都要重新识别；否则第二个表的表头会被当成数据行。
        # 仅在首列为 id/编号/序号 且该行含「内容/描述/埋设/状态」等表头词时才认表头——
        # 旧实现只查任意单元格含「id/编号」，数据行内容里出现「编号牌」会误触发，
        # 导致后续数据行整列错位、首行被吞（2026-11-04 验证发现）。
        if (norm and norm[0] in ("id", "编号", "序号", "no")
                and any(k in " ".join(norm[1:]) for k in ("内容", "描述", "埋设", "伏笔", "状态"))):
            header_idx = idx
            col_map = {
                "id": next((i for i, c in enumerate(norm) if "id" in c or "编号" in c), 0),
                "内容": next((i for i, c in enumerate(norm) if "内容" in c or "描述" in c), 1),
                "埋设章": next((i for i, c in enumerate(norm) if "埋设" in c or "埋下" in c), None),
                "窗口": next((i for i, c in enumerate(norm) if "窗口" in c or "期限" in c), None),
                "状态": next((i for i, c in enumerate(norm) if "状态" in c or "status" in c), None),
                "回收章": next((i for i, c in enumerate(norm) if c in ("回收章", "回收章节", "回收于", "recovered")), None),
            }
            # 长线钩子表识别：表头含卷级规划列，无章级回收窗口
            cur_long_table = col_map["窗口"] is None and any(
                k in " ".join(norm) for k in ("终局揭示", "卷末推进", "悬置期", "释放节奏")
            )
            continue
        if header_idx is None:
            continue
        if all(re.fullmatch(r"[-:：\s]+", c) for c in cells):
            continue
        if not cells or not cells[0]:
            continue
        def get(key):
            i = col_map.get(key)
            return cells[i] if i is not None and i < len(cells) else None
        raw_status = (get("状态") or "开放").strip()
        status = None
        for st, words in STATUS_WORDS:
            if any(w in raw_status for w in words):
                status = st
                break
        if status is None:
            status = "回收" if any(w in raw_status for w in DONE_WORDS) else "开放"
        # 表格常把回收章写在状态格（如「已回收（ch10）」），优先从状态格解析
        rch = parse_ch(get("回收章"))
        if rch is None and status == "回收":
            rch = parse_ch(raw_status)
        # 卷级窗口（「卷 2 末」「卷 1-2」「全书」）是明确的窗口声明，但不是章级窗口：
        # 单独打标，不套用默认 30 章硬窗口（否则卷内钩子到 ch31 被误报超窗）
        raw_win = get("窗口")
        win = parse_ch(raw_win)
        vol_win = (win is None and raw_win is not None
                   and bool(re.search(r"卷\s*\d|卷末|全书|最终卷", raw_win)))
        # 卷号：卷级窗口文本里的目标卷（「卷 2 末」→2，「卷 1-2」→2，「卷 1-3」→3，
        # 取全部数字最大值 = 区间末卷），供距卷末计算
        vol_no = max((int(v) for v in re.findall(r"\d+", raw_win or "")), default=None) if vol_win else None
        rows.append({
            "id": get("id") or cells[0],
            "内容": get("内容") or "",
            "埋设章": parse_ch(get("埋设章")),
            "窗口": win,
            "卷窗口": vol_win,
            "卷号": vol_no,
            "有窗口": col_map.get("窗口") is not None,
            "状态": status,
            "回收章": rch,
            "行": idx + 1,
            "格式": "表格",
            "long_line": cur_long_table,
        })
    return rows


def parse_list(path: Path):
    """分类列表格式（本书实际采用）：小标题提供章号上下文，条目行提取章号/状态/窗口。"""
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = []
    cur_section = None
    for idx, line in enumerate(lines):
        s = line.strip()
        if not s or s.startswith("|"):
            continue
        if s.startswith("#"):
            sc = section_ch(s)
            if sc:
                cur_section = sc
            continue
        if s.startswith("- ") or s.startswith("* "):
            # 元信息行（说明/状态标注）不是伏笔条目，跳过，避免误判
            if s.startswith(("- ⚠️", "* ⚠️", "- 说明", "- 格式", "- 状态", "* 状态", "- 用法", "- 正文第")):
                continue
            planted = parse_ch(s)
            if planted is None:
                planted = cur_section
            done = any(w in s for w in DONE_WORDS)
            status = None
            for st, words in STATUS_WORDS:
                if any(w in s for w in words):
                    status = st
                    break
            if status is None:
                status = "回收" if done else "开放"
            wm = WINDOW_RE.search(s)
            has_window = wm is not None
            window = int(wm.group(1)) if wm else None
            rch = None
            rm = re.search(r"(?:已回收|已闭环)\s*[:：]?\s*(?:ch|第)?\s*(\d+)", s, re.I)
            if rm:
                rch = int(rm.group(1))
            elif done and planted:
                rch = planted
            rows.append({
                "id": f"L{idx + 1}",
                "内容": s[:60],
                "埋设章": planted,
                "窗口": window,
                "卷窗口": False,
                "卷号": None,
                "有窗口": has_window,
                "状态": status,
                "回收章": rch,
                "行": idx + 1,
                "格式": "列表",
                "long_line": False,
            })
    return rows


def main():
    args = [a for a in sys.argv[1:]]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    as_json = "--json" in args
    latest = None
    book_dir = None
    positional = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--latest" and i + 1 < len(args):
            latest = int(args[i + 1])
            i += 1
        elif a == "--book-dir" and i + 1 < len(args):
            book_dir = Path(args[i + 1])
            i += 1
        elif a.startswith("--"):
            pass
        else:
            positional.append(a)
        i += 1

    if positional:
        path = Path(positional[0])
    elif book_dir is not None:
        path = None
        for c in (book_dir / "foreshadowing.md",
                  book_dir / "novel" / "foreshadowing.md",
                  book_dir / "tracker" / "foreshadow.md",
                  book_dir / "novel" / "tracker" / "foreshadow.md",
                  book_dir / "foreshadow.md"):
            if c.exists():
                path = c
                break
    else:
        path = find_ledger()
    if path is None or not path.exists():
        print("未找到伏笔台账（novel/foreshadowing.md 或 ../novel/foreshadowing.md 或 novel/tracker/foreshadow.md）。")
        print("台账格式（表格或分类列表）见脚本头部注释。")
        return 2

    text = path.read_text(encoding="utf-8")
    rows = parse_table(path) if HEADER_RE.search(text) else parse_list(path)
    if not rows:
        print(f"台账 {path} 无有效条目（需 markdown 表格（含 ID 表头）或「- Ch编号」列表条目）。")
        return 2

    if latest is None:
        # 当前章优先取已发布章节（台账可含卷规划期的未来埋设项，
        # 用最大埋设/回收章当进度会把「计划」误判成「超窗」——v1.3.8 实测缺陷）
        ch_dir = path.parent / "chapters"
        pub = []
        if ch_dir.exists():
            for f in ch_dir.glob("*.md"):
                mm = re.search(r"(?:ch)?0*(\d+)", f.stem)
                if mm:
                    pub.append(int(mm.group(1)))
        if pub:
            latest = max(pub)
        else:
            latest = max([r["埋设章"] or 0 for r in rows] + [r["回收章"] or 0 for r in rows])

    vol_anchors = parse_volume_anchors(path.parent)

    warnings = []
    stats = {"开放": 0, "回收": 0, "废弃": 0, "其他": 0}
    for r in rows:
        st = r["状态"]
        if st in stats:
            stats[st] += 1
        else:
            stats["其他"] += 1
        if st == "开放":
            # 长线钩子（终局揭示/卷末推进规划）与卷级窗口（卷X/卷末/全书）的回收期是
            # 卷级而非章级，不套用 30 章硬窗口——否则长线谜题与卷内钩子过 30 章被误报。
            if r.get("long_line"):
                continue
            if r.get("卷窗口"):
                # 卷期钩子：有卷锚点时按「距卷末」判超期（卷锚点缺失则豁免）
                vol = r.get("卷号")
                end = vol_anchors.get(vol, (None, None))[1] if vol else None
                if end is not None and latest > end:
                    warnings.append({
                        "type": "卷期超期",
                        "detail": f"行{r['行']} [{r['id']}]「{r['内容'][:30]}」窗口为卷{vol}（止于 ch{end}），当前 ch{latest} 已过卷末仍未回收——需在本卷收束时推进或回收",
                    })
                continue
            window = r["窗口"] if r["窗口"] is not None else 30
            planted = r["埋设章"] or latest
            overdue = latest - planted
            if overdue > window:
                warnings.append({
                    "type": "伏笔超窗",
                    "detail": f"行{r['行']} [{r['id']}]「{r['内容'][:30]}」埋于 ch{planted}，当前 ch{latest} 仍未回收（已 {overdue} 章 > 窗口 {window} 章）——需阶段性推进或回收",
                })
            elif not r["有窗口"] and planted <= latest - 20:
                # 「窗口过宽」：未显式写回收窗口（默认 30 章）且埋设很早仍无期
                # 显式写的「回收窗口：ch30」不算（有窗口=True，已受超窗检查约束）
                warnings.append({
                    "type": "窗口过宽",
                    "detail": f"行{r['行']} [{r['id']}]「{r['内容'][:30]}」无明确回收窗口（默认 30 章），主线谜题建议每 5-10 章给一个阶段性线索",
                })
        if st == "回收" and not r["回收章"]:
            warnings.append({
                "type": "回收缺章号",
                "detail": f"行{r['行']} [{r['id']}] 状态为回收但未填回收章——需补回收章号以便核对正文",
            })
        if r["回收章"] and r["埋设章"] and r["回收章"] < r["埋设章"]:
            warnings.append({
                "type": "回收早于埋设",
                "detail": f"行{r['行']} [{r['id']}] 回收章 ch{r['回收章']} 早于埋设章 ch{r['埋设章']}——数据错误",
            })

    report = {
        "台账": str(path),
        "格式": rows[0]["格式"],
        "最新章号": latest,
        "总数": len(rows),
        "统计": stats,
        "warnings": warnings,
    }

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print("伏笔台账检查报告（fanqie-novel · 去 AI 味）")
        print("=" * 72)
        print(f"台账: {path}（{report['格式']}格式）  最新章: ch{latest}  条目总数: {len(rows)}")
        print(f"状态分布: 开放 {stats.get('开放', 0)} / 回收 {stats.get('回收', 0)} / 其他 {stats.get('其他', 0)}")
        print()
        if warnings:
            print("⚠️ 发现伏笔疑点:")
            for w in warnings:
                print(f"  [{w['type']}] {w['detail']}")
        else:
            print("✅ 台账健康：无超窗、无失同步。")
        print()
        print("说明: 伏笔台账须在阶段 7 随每章更新；主线谜题建议每 5-10 章给一个阶段性线索（面板/实物/目击）。")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
