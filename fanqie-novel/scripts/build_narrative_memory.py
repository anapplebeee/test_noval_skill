#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_narrative_memory.py — 叙事记忆：抽取细节锚点跨章追踪，防长程细节丢失（P0-1）

对标 show-me-the-story 的 Narrative Memory：大纲/摘要之外的关键细节（随身物、
口头禅、人物、术语、金额）必须跨章存活。本脚本用**确定性规则**抽取锚点并统计
每章出现情况，输出 `novel/narrative-memory.md` 台账：

  一、即将失忆（≥ N 章未复现，context-pack 会回灌提醒 novelist 复用）
  二、活跃（近期出现，保持跟踪）
  三、沉睡/早期（只出现 1-2 次且很久前）

锚点来源（不依赖 LLM，纯规则）：
  - 人物名：characters.md 的「## 角色类型 · 姓名」节标题
  - 术语/势力/地点：book-config §三 术语表 + world.md 节标题与加粗词
  - 随身物/招牌动作：characters.md「随身物/招牌动作」行拆分
  - 口头禅：characters.md 声音卡「样例台词」中的「」引号短语
  - 金额数字：章节正文中 ≥4 位或带 万/亿 的数字（如 86,400 / 1280 万）

用法：
  python scripts/build_narrative_memory.py                    # 写 novel/narrative-memory.md
  python scripts/build_narrative_memory.py --book-dir X:/doc/novel/我的钱会说话
  python scripts/build_narrative_memory.py --stale 5          # 自定义失忆窗口（默认 3 章）
  python scripts/build_narrative_memory.py --check            # 门禁：核心锚点间隔≥8 章 → 退出码 1
  python scripts/build_narrative_memory.py --json             # 机器可读输出

build_context_pack.py 自动导入本脚本的 collect_anchors()，把「即将失忆」锚点
回灌进上下文包（5c 节）；本章写作时 novelist 应主动复用这些锚点（旧物细节优先）。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOOK = ROOT / "novel"
STALE_WINDOW_DEFAULT = 3      # 默认失忆窗口：超过 N 章未复现 → 即将失忆
HARD_STALE = 8                # --check 门禁：核心锚点间隔 ≥8 章 → 硬失败

# 章节提取（与 check_template_density 同约定：跳过首个章标题行）
def chapter_text(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("#") and ("章" in ln or "Chapter" in ln or "chapter" in ln):
            return "\n".join(lines[i + 1:])
    return "\n".join(lines)


def chapters_of(book: Path) -> list:
    d = book / "chapters"
    if not d.exists():
        return []
    return sorted(d.glob("*.md"), key=lambda p: p.name)


# ---------------------------------------------------------------------------
# 锚点抽取（characters.md / world.md / book-config）
# ---------------------------------------------------------------------------

def _section_names(text: str) -> list:
    """节标题中的角色名：'## 一、主角 · 钱有余' → 钱有余；'### 钱有余' → 钱有余"""
    names = []
    for ln in text.splitlines():
        m = re.search(r"^#{2,3}\s+[\u4e00-\u9fa5·、（）()]+?\s*[··]\s*([\u4e00-\u9fa5]{2,4})$", ln.strip())
        if m:
            names.append(m.group(1))
        else:
            m2 = re.search(r"^###\s+([\u4e00-\u9fa5]{2,4})$", ln.strip())
            if m2:
                names.append(m2.group(1))
    # 去重保序
    return list(dict.fromkeys(n for n in names if n and n != "基本盘"))


def _bold_terms(text: str) -> list:
    """加粗术语：**因果账本** / **澜城三建**"""
    return list(dict.fromkeys(re.findall(r"\*\*([\u4e00-\u9fa5A-Za-z0-9]{2,14}?)\*\*", text)))


def _term_table(text: str) -> list:
    """book-config §三 术语表：'- 因果账本：系统本体…' → 因果账本"""
    terms = []
    for ln in text.splitlines():
        m = re.match(r"\s*[-*]\s*([\u4e00-\u9fa5A-Za-z0-9]{2,14})\s*[:：]", ln.strip())
        if m:
            terms.append(m.group(1))
    return list(dict.fromkeys(terms))


def _objects(text: str) -> list:
    """characters.md 随身物/招牌动作/旧物 行 → 具体物件短语"""
    objs = []
    for ln in text.splitlines():
        s = ln.strip()
        if not re.search(r"随身物[:：]|招牌动作[:：]|旧物[:：]|物件[:：]", s):
            continue
        # 去解释性括号与引导语
        s = re.sub(r"（[^）]*）", "", s)
        parts = re.split(r"[、；。，]", s)
        for p in parts:
            p = p.strip()
            if "随身物" in p or "招牌" in p or "旧物" in p or "物件" in p:
                p = p.split("：")[-1].split(":")[-1].strip()
            if not p or len(p) > 16 or re.search(r"锚点|禁照镜|刷新|每\s*\d", p):
                continue
            objs.append(p)
    return list(dict.fromkeys(o for o in objs if re.search(r"[\u4e00-\u9fa5]", o)))


def _catchphrases(text: str) -> list:
    """声音卡 样例台词/词汇习惯 中的「」引号短语（口头禅/招牌句）"""
    return list(dict.fromkeys(re.findall(r"「([^」]{2,20})」", text)))


def _money_numbers(text: str) -> list:
    """正文金额数字：≥4 位或带 万/亿 的量词数字"""
    found = []
    for m in re.finditer(r"\d[\d,，]{2,}(?:\.\d+)?(?:万|亿)?(?:块|元|%|％)?|\d{4,}(?:万|亿)?(?:块|元|%|％)?", text):
        v = m.group(0).replace(",", "").replace("，", "")
        # 去掉纯年份（19xx/20xx）避免噪声；保留金额类
        if re.fullmatch(r"(19|20)\d{2}", v):
            continue
        found.append(m.group(0))
    return found


def anchor_exemptions(book: Path) -> set:
    """从 check-exemptions.md 的 `## build_narrative_memory` 小节读取豁免锚点名。

    登记格式（先确认、后豁免）：`- 锚点名——理由`。豁免锚点不再触发 --check 硬失败，
    台账中仍显示并标注（豁免）。"""
    p = book / "settings" / "check-exemptions.md"
    if not p.exists():
        return set()
    out = set()
    cur = None
    for ln in p.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith("## "):
            cur = s[3:].strip()
            continue
        if s.startswith("#"):
            continue
        if cur == "build_narrative_memory" and (s.startswith("-") or s.startswith("*")):
            item = s.lstrip("-* ").strip().split("——")[0].strip()
            if item:
                out.add(item)
    return out


def collect_anchors(book: Path, stale_window: int = STALE_WINDOW_DEFAULT):
    """返回 (rows, latest, stale_rows)。rows 每项：{锚点,类型,首现章,最近章,间隔,次数,状态,最近语境}"""
    chars = (book / "characters.md").read_text(encoding="utf-8") if (book / "characters.md").exists() else ""
    world = (book / "world.md").read_text(encoding="utf-8") if (book / "world.md").exists() else ""
    cfg = (book / "settings" / "book-config.md").read_text(encoding="utf-8") if (book / "settings" / "book-config.md").exists() else ""

    anchors = []  # (锚点, 类型)
    for n in _section_names(chars):
        anchors.append((n, "人物"))
    for t in _term_table(cfg):
        anchors.append((t, "术语"))
    for t in _bold_terms(world):
        if len(t) >= 2:
            anchors.append((t, "地名/势力"))
    for o in _objects(chars):
        anchors.append((o, "随身物"))
    for p in _catchphrases(chars):
        anchors.append((p, "口头禅"))
    # 去重（类型不同保留第一个）
    seen, anchors_u = set(), []
    for a, t in anchors:
        if a not in seen:
            seen.add(a)
            anchors_u.append((a, t))
    anchors = anchors_u

    ch_files = chapters_of(book)
    latest = len(ch_files)
    body_cache = [(f, chapter_text(f)) for f in ch_files]

    rows = []
    for anchor, atype in anchors:
        hits = []  # 出现章序号（1-based）
        for i, (_, body) in enumerate(body_cache, start=1):
            if anchor in body:
                hits.append(i)
        if not hits:
            continue
        first, last = hits[0], hits[-1]
        interval = latest - last
        if interval >= stale_window and len(hits) >= 1:
            status = "即将失忆"
        elif interval == 0:
            status = "活跃"
        elif interval < stale_window:
            status = "活跃"
        else:
            status = "沉睡"
        if len(hits) <= 1 and interval >= stale_window:
            status = "沉睡"
        # 最近语境：最后出现章中含锚点的句子
        context = ""
        for i in reversed(range(len(body_cache))):
            if anchor in body_cache[i][1]:
                for sent in re.split(r"[。！？\n]", body_cache[i][1]):
                    if anchor in sent:
                        context = sent.strip()[:50]
                        break
                break
        rows.append({
            "锚点": anchor, "类型": atype,
            "首现章": first, "最近章": last, "间隔": interval,
            "次数": len(hits), "状态": status, "最近语境": context,
        })

    # 排序：即将失忆最前（间隔大在前），同状态按最近章升序
    order = {"即将失忆": 0, "活跃": 1, "沉睡": 2}
    rows.sort(key=lambda r: (order.get(r["状态"], 9), -r["间隔"]))
    stale_rows = [r for r in rows if r["状态"] == "即将失忆"]
    return rows, latest, stale_rows


def render_ledger(rows, latest, stale_window, exempt=None) -> str:
    exempt = exempt or set()
    out = ["# 叙事记忆台账（narrative-memory.md，由 scripts/build_narrative_memory.py 生成）",
           "",
           f"> 细节锚点跨章追踪：大纲/摘要之外的关键细节（人物/术语/随身物/口头禅/金额）必须在后文存活。",
           f"> 失忆窗口 = {stale_window} 章未复现即标「即将失忆」，build_context_pack 会回灌提醒复用；门禁 --check 对间隔 ≥{HARD_STALE} 章硬失败。",
           "> 覆盖最近章节数：%d。台账为机器生成+人工补充，人工可在表格后追加说明。" % latest,
           ""]
    if not rows:
        out.append("（无锚点，先写满前几章再建台账）")
        return "\n".join(out)
    groups = [("一、即将失忆（本章写作应回灌复用）", [r for r in rows if r["状态"] == "即将失忆"]),
              ("二、活跃（近期出现，保持跟踪）", [r for r in rows if r["状态"] == "活跃"]),
              ("三、沉睡/早期（出现稀疏，暂不追）", [r for r in rows if r["状态"] == "沉睡"])]
    for title, items in groups:
        if not items:
            continue
        out.append(f"## {title}")
        out.append("")
        out.append("| 锚点 | 类型 | 首现 | 最近 | 间隔 | 次数 | 最近语境 |")
        out.append("|------|------|------|------|------|------|---------|")
        for r in items:
            mark = "（豁免）" if r["锚点"] in exempt else ""
            out.append(f"| {r['锚点']}{mark} | {r['类型']} | ch{r['首现章']} | ch{r['最近章']} | {r['间隔']} | {r['次数']} | {r['最近语境'] or '-'} |")
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default=str(DEFAULT_BOOK))
    ap.add_argument("--stale", type=int, default=STALE_WINDOW_DEFAULT, help="失忆窗口（默认 3 章）")
    ap.add_argument("--check", action="store_true", help="门禁模式：核心锚点间隔≥%d 章 → 退出码 1" % HARD_STALE)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    book = Path(args.book_dir)
    if not book.exists():
        print(f"错误: 书目录不存在 - {book}")
        return 2
    rows, latest, stale_rows = collect_anchors(book, args.stale)
    exempt = anchor_exemptions(book)

    if args.json:
        print(json.dumps({"latest": latest, "stale_window": args.stale,
                          "anchors": rows, "stale": stale_rows, "exempt": sorted(exempt)},
                         ensure_ascii=False, indent=2))
        return 0

    # 写台账文件
    out_path = book / "narrative-memory.md"
    out_path.write_text(render_ledger(rows, latest, args.stale, exempt), encoding="utf-8")
    n_stale = len(stale_rows)
    print(f"叙事记忆 -> {out_path}（{len(rows)} 锚点：即将失忆 {n_stale} / 活跃 "
          f"{sum(1 for r in rows if r['状态'] == '活跃')} / 沉睡 {sum(1 for r in rows if r['状态'] == '沉睡')}）")

    if args.check:
        hard = [r for r in stale_rows if r["间隔"] >= HARD_STALE and r["锚点"] not in exempt]
        if exempt:
            print(f"（已豁免 {len(exempt)} 个锚点：{'、'.join(sorted(exempt))}）")
        if hard:
            print(f"\n⚠️ 核心锚点失忆过久（间隔 ≥{HARD_STALE} 章），需回灌复用：")
            for r in hard:
                print(f"  ch{r['最近章']} 后未见「{r['锚点']}」（{r['类型']}，间隔 {r['间隔']} 章）")
            return 1
        print("\n✅ 无失忆过久的核心锚点。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
