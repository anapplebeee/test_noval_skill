#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_context_pack.py — 为 novelist 生成单章上下文包（确定性拼接，无模型加工）

目的：写第 N 章前，用固定规则把“该记得的东西”压缩进一个上下文包：
  1. 书级配置切片（MODEL_PROFILE / 文风基线 / 字数红线 / 叙事指纹 / 热梗 / 豁免）
  2. 上一章末尾原文（章末钩子与情绪的最近证据）
  3. 最近 3 章摘要（事件/兑现/钩子/金钱账）
  4. 开放伏笔与期待（写本章时必须推进/唤醒的债务；长线/卷期钩子按卷锚点标紧迫度）
  5. 人物卡压缩（每节标题 + 前若干行，避免漏掉关键人物）
  5b. 角色当前状态（state/characters.json 运行态）
  5c. 叙事记忆（≥3 章未复现的细节锚点，回灌提醒复用——防长程细节丢失）
  6. 风格指南压缩（写作时按此校准语气）
  7. 大纲切片（本章附近计划）
  8. 创作硬清单（视角/变化/因果/钩子）
  9. 中程记忆检索（BM25：摘要台账+人物卡+卷结算，query=本章大纲——补 RECENT_SUMMARIES=3 的中程记忆缺口）

用法:
    python scripts/build_context_pack.py                 # 自动下一章，写 novel/context-pack-chNNN.md
    python scripts/build_context_pack.py --chapter 11    # 指定章
    python scripts/build_context_pack.py --stdout        # 打印到标准输出
    python scripts/build_context_pack.py --out -         # 同 --stdout
    python scripts/build_context_pack.py --chapter 11 --budget 6000   # 预算裁剪（字符数）

预算与裁剪（--budget）：
    建议取模型上下文窗口可用字符的 ~65%（安全余量）。超限时按信息密度从低到高
    整节移除：7 大纲切片 → 6 风格指南 → 5b 角色状态 → 5 人物卡 → 3 摘要 → 4 伏笔 → 1 配置；
    节 2（上一章末尾原文，衔接证据）与节 8（创作硬清单）永不裁。
"""
import argparse
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOOK = ROOT / "novel"

CONFIG_WANTED = ["〇", "二", "三", "五", "六", "八", "九", "十六", "十七", "十八"]
TAIL_CHARS = 1200
SECTION_PREVIEW_LINES = 10
RECENT_SUMMARIES = 3
MAX_FORESHADOW_ROWS = 12
MAX_OUTLINE_WINDOW = 40


def chapter_no(name: str) -> int:
    m = re.search(r"(\d{3,4})", Path(name).stem)
    return int(m.group(1)) if m else 0


def find_chapters(book: Path):
    files = sorted(book.glob("chapters/*.md"))
    return [(chapter_no(p.name), p) for p in files if chapter_no(p.name)]


def read_or_empty(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p and p.exists() else ""


def next_chapter(book: Path) -> int:
    chapters = find_chapters(book)
    return (chapters[-1][0] + 1) if chapters else 1


def extract_sections(text: str, wanted_prefixes):
    """按 `## X、` 标题提取指定小节；wanted_prefixes 为「〇/二/...」等编号。"""
    lines = text.splitlines()
    out, cur, keep = [], None, False
    for line in lines:
        m = re.match(r"^##\s*([〇一二三四五六七八九十0-9]+)、", line)
        if m:
            cur = m.group(1)
            keep = cur in wanted_prefixes
            if keep:
                out.append(line)
            continue
        if keep:
            out.append(line)
    return "\n".join(out)


def summarize_markdown(text: str, preview_lines=SECTION_PREVIEW_LINES, max_sections=40):
    """按 H2/H3 压缩：每个标题保留标题行 + 前 preview_lines 行正文，余下省略。

    - H3（如 characters.md 里「### 铁蛋叔」）独立计预算：防止同属一个 H2 的
      靠前小节吃光行数配额、导致后面的角色整节丢失（零内容截断）。
    - 截断时列出被丢弃的小节标题，保证读者"至少知道有什么存在"，而非静默消失。
    """
    lines = text.splitlines()
    out, cur, count = [], [], 0
    dropped_heads, truncated = [], False

    def flush():
        nonlocal cur, dropped_heads, truncated
        if not cur:
            return
        out.extend(cur)
        if truncated:
            if dropped_heads:
                names = "、".join(dropped_heads[:6]) + ("…" if len(dropped_heads) > 6 else "")
                out.append(f"> （本节余下省略，按需读原文；被截断小节：{names}）")
            else:
                out.append("> （本节余下省略，按需读原文）")
        cur, dropped_heads, truncated = [], [], False

    for line in lines:
        if line.startswith("## ") or line.startswith("### "):
            flush()
            count += 1
            if count > max_sections:
                break
            cur = [line]
            continue
        if not cur:
            continue  # 首个标题之前的前言不入包
        if len(cur) - 1 >= preview_lines:
            truncated = True
            ls = line.strip()
            if ls.startswith("#"):
                dropped_heads.append(ls.lstrip("#").strip())
            continue
        cur.append(line)
    flush()
    out = [o for o in out if o is not None]
    if not out and text.strip():
        # fail-loud：文件有内容但无 H2/H3 结构——全文被判「前言」丢弃，
        # 下游会误报「无 XX 指南」。提示补标题结构而非静默吞掉。
        print(f"⚠ 目标文件无 '## ' 标题结构，内容未能压缩注入（请为该 md 补 H2 小节标题）")
    return "\n".join(out)

def summaries_header(text: str):
    """提取台账表头（含分隔行），供包内摘要节自带表头——避免注入无表头裸行。"""
    lines = text.splitlines()
    for i, l in enumerate(lines):
        s = l.strip()
        if s.startswith("|") and re.search(r"\|\s*(?:章号|章节|章)\s*\|", s):
            sep = next((x.strip() for x in lines[i + 1:]
                        if x.strip().startswith("|") and re.fullmatch(r"\|[\s\-:|]+\|", x.strip())), "")
            return [s] + ([sep] if sep else [])
    return []


def recent_summaries(text: str, n=RECENT_SUMMARIES, latest: int | None = None):
    """解析摘要台账数据行；兼容「| ch1 |」与「| 1 |」双格式（2026-08-24 修复：
    旧实现 startswith("| ch") 对纯数字章号台账永远解析 0 行，静默注入空摘要）。

    latest 给定时只保留章号 <= latest 的行——避免在 ch1 的上下文包里注入 ch3-ch5
    的未来摘要（2026-11-04 验证发现）。"""
    row_re = re.compile(r"^\|\s*(?:ch)?(\d+)\s*\|")
    rows = [l.strip() for l in text.splitlines() if row_re.match(l.strip())]
    if latest is not None:
        rows = [r for r in rows if int(row_re.match(r).group(1)) <= latest]
    return rows[-n:]


_SUMMARY_HEADER_CELLS = {"章", "章节", "chapter", "no", "编号", "序号", "-"}


def summaries_format_broken(text: str) -> bool:
    """fail-loud 判据：台账存在疑似数据行但一行都解析不出（格式契约破坏）。
    表头/分隔行/占位行不触发；纯表头的新书台账返回 False。"""
    if recent_summaries(text):
        return False
    for l in text.splitlines():
        s = l.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if all(re.fullmatch(r"[-:：\s]*", c) for c in cells):
            continue  # 分隔行
        if cells[0].lower().rstrip("*") in _SUMMARY_HEADER_CELLS or "出场人物" in s or "关键事件" in s:
            continue  # 表头行
        if "待" in s and "登记" in s or all(c in ("-", "—", "") for c in cells):
            continue  # 占位模板行
        return True  # 非表头/分隔/占位的表格行却无法解析 → 格式破坏
    return False


def _is_meta_foreshadow_row(r: dict) -> bool:
    """过滤台账里的说明行/占位行——它们不是伏笔条目，注入包内会伪造紧迫度。"""
    rid = (r.get("id") or "").strip()
    content = (r.get("内容") or "").strip()
    if rid in {"章", "—", "-", ""}:
        return True
    if "待" in rid and ("登记" in rid or "补" in rid):
        return True
    if content in {"涉及伏笔", "—", "-", ""}:
        return True
    return False


def build_foreshadow_section(book: Path, latest: int, limit=MAX_FORESHADOW_ROWS):
    import check_foreshadow_ledger as cfl
    ledger = book / "foreshadowing.md"
    if not ledger.exists():
        return ["> 无伏笔台账"]
    text = ledger.read_text(encoding="utf-8")
    rows = cfl.parse_table(ledger) if cfl.HEADER_RE.search(text) else cfl.parse_list(ledger)
    rows = [r for r in rows if not _is_meta_foreshadow_row(r)]
    vol_anchors = cfl.parse_volume_anchors(book)
    open_rows = [r for r in rows if r["状态"] == "开放"]
    planned = []
    for r in open_rows:
        planted = r["埋设章"] or latest
        # 长线钩子（终局揭示/卷末推进规划）与卷级窗口（卷X/卷末/全书）：回收期是卷级，
        # 不套用章级 30 章硬窗口——否则长线谜题与卷内钩子过 30 章被错误标 🔴 超窗。
        if r.get("long_line"):
            planned.append(("🔵 长线", r,
                            "长线钩子·按释放节奏每数章给一条线索，卷末推进/终局揭示前保持跟踪"))
            continue
        if r.get("卷窗口"):
            vol = r.get("卷号")
            end = vol_anchors.get(vol, (None, None))[1] if vol else None
            if end is None:
                planned.append(("🔵 卷期", r, "卷内钩子·按卷节奏推进（卷锚点缺失，暂按卷级跟踪）"))
                continue
            remaining = end - latest
            if remaining < 0:
                label, action = "🔴 卷期超期", "已过该卷卷末（止于 ch%d）仍未回收——本章必须推进或回收" % end
            elif remaining <= 3:
                label, action = "🟠 临卷末", "距卷末仅 %d 章——卷末收束前须有实质推进或回收" % remaining
            elif remaining <= 10:
                label, action = "🟡 卷内唤醒", "距卷末 %d 章，按节奏推进，卷末前给实质进展" % remaining
            else:
                label, action = "🟢 卷期正常", "距卷末 %d 章，保持跟踪" % remaining
            planned.append((label, r, action))
            continue
        window = r["窗口"] if r.get("窗口") is not None else 30
        elapsed = max(0, latest - planted)
        remaining = window - elapsed
        if remaining <= 0:
            level, action = "🔴 超窗", "本章必须推进或回收，至少给一条实质线索"
        elif remaining <= 3:
            level, action = "🟠 临期", "本章至少推进一步或给一条新线索"
        elif elapsed >= 10:
            level, action = "🟡 需唤醒", "先回指旧意象/旧物件，再给新线索"
        else:
            level, action = "🟢 正常", "保持跟踪，可顺带回指一次"
        planned.append((level, r, action))
    planned.sort(key=lambda x: (0 if x[0].startswith("🔴") else 1 if x[0].startswith("🟠") else 2 if x[0].startswith("🟡") else 3, x[1]["行"]))
    lines = ["| 紧迫度 | ID | 伏笔 | 埋设 | 窗口 | 已过 | 本章动作 |"]
    lines.append("|---|---|---|---|---|---|---|")
    for level, r, action in planned[:limit]:
        if r.get("卷窗口"):
            vol = r.get("卷号")
            end = vol_anchors.get(vol, (None, None))[1] if vol else None
            win_disp = f"卷{vol}·ch{end}" if end else "卷级"
        else:
            win_disp = r["窗口"] or 30
        lines.append(f"| {level} | {r['id']} | {r['内容'][:30]} | ch{r['埋设章'] or latest} | {win_disp} | {max(0, latest - (r['埋设章'] or latest))} | {action} |")
    lines.append("")
    lines.append("> L 线长线钩子按台账「释放节奏」列执行（通常每 5-8 章一次线索）；本章至少推进 1 条红色/橙色项。")
    return lines


def build_state_summary(text: str):
    """把 characters.json 运行态压成一张状态表。"""
    import json
    try:
        data = json.loads(text)
    except Exception:
        return "> 状态文件解析失败"
    chars = data.get("characters", {})
    lines = [f"> 最新章 ch{data.get('updated_chapter', '?')} · {len(chars)} 个角色"]
    lines.append("| 角色 | 情绪 | 疲劳 | 伤势 | 当前目标 | 主要阻碍 |")
    lines.append("|---|---|---|---|---|---|")
    for name, c in chars.items():
        emo = c.get("emotional", {})
        phy = c.get("physical", {})
        goal = c.get("goals", {})
        injuries = "、".join(phy.get("injuries", [])) or "无"
        lines.append(
            f"| {name} | {emo.get('current','')} | {phy.get('fatigue','')} | {injuries} | "
            f"{goal.get('active','')} | {goal.get('blocked_by','')} |"
        )
    return chr(10).join(lines)
def outline_window(text: str, ch: int, width=MAX_OUTLINE_WINDOW):
    lines = text.splitlines()
    pat = re.compile(rf"(?:第\s*{ch}\s*章|ch{ch:02d}|ch{ch})(?!\d)")
    hits = [i for i, l in enumerate(lines) if pat.search(l)]
    if not hits:
        # 找不到本章，退化为前 width 行目录结构
        heads = [i for i, l in enumerate(lines) if l.startswith("#")]
        return "\n".join(lines[max(0, heads[0] if heads else 0):width])
    center = hits[0]
    start = max(0, center - 8)
    # 孤儿表格行修复（2026-08-24）：切片起点若落在表格中间，向前回溯到表头，
    # 避免「首行无表头的孤立数据行」注入上下文包。
    if start < len(lines) and lines[start].lstrip().startswith("|"):
        i = start
        while i > 0 and lines[i - 1].lstrip().startswith("|"):
            i -= 1
        start = i
    return "\n".join(lines[start:min(len(lines), center + width)])


def build_memory_section(book: Path, latest: int, stale_window: int = 3) -> str:
    """叙事记忆切片：即将失忆的细节锚点（≥stale_window 章未复现），回灌提醒复用。
    无台账文件时即时抽取（不落盘）；抽取失败/无锚点则给提示行。"""
    import build_narrative_memory as bnm
    try:
        rows, _, stale_rows = bnm.collect_anchors(book, stale_window)
        exempt = bnm.anchor_exemptions(book)
    except Exception as e:  # 防御：抽取失败不阻塞上下文包
        return f"> 叙事记忆抽取失败：{e}"
    stale_rows = [r for r in stale_rows if r["锚点"] not in exempt]
    if not stale_rows:
        return "> 无即将失忆锚点（叙事记忆台账正常）"
    lines = [f"## 5c. 叙事记忆（≥{stale_window} 章未复现的细节锚点，本章可回灌复用）\n",
             "> 这些细节已多章未出场——按「旧物细节优先于五官罗列」红线，本章应至少回灌 1 个："]
    for r in stale_rows:
        ctx = (r["最近语境"] or "-")[:40]
        lines.append(f"- 「{r['锚点']}」（{r['类型']}，间隔 {r['间隔']} 章，最近语境：{ctx}）")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 9. 中程记忆检索（BM25 · P2-1 中程记忆缺口的补丁）
#    RECENT_SUMMARIES=3 意味着第 200 章只能看到最近 3 行摘要，20-100 章前的剧情
#    细节只要没登记成锚点/伏笔就永久不可达。本节对「摘要台账 + 人物卡 + 卷结算」
#    建 CJK 二元组 BM25 索引（纯标准库），query = 本章大纲切片，top-k 注入。
#    近 RECENT_SUMMARIES 章已在上文 §3，自动排除避免冗余。
# ---------------------------------------------------------------------------

def _cjk_grams(text: str):
    grams = []
    for run in re.findall(r"[\u4e00-\u9fff]+", text):
        if len(run) == 1:
            grams.append(run)
        else:
            grams.extend(run[i:i + 2] for i in range(len(run) - 1))
    return grams


class _BM25:
    """极简 BM25（k1=1.5, b=0.75）。docs: [(doc_id, text)]，保留原文用于展示。"""

    def __init__(self, docs):
        self.ids = [d[0] for d in docs]
        self.texts = [re.sub(r"\s+", " ", d[1]).strip() for d in docs]
        self.docs = [_cjk_grams(d[1]) for d in docs]
        self.N = len(self.docs)
        self.avgdl = (sum(len(d) for d in self.docs) / self.N) if self.N else 1.0
        self.df = {}
        for d in self.docs:
            for t in set(d):
                self.df[t] = self.df.get(t, 0) + 1

    def search(self, query: str, k: int = 4):
        if not self.N:
            return []
        q = _cjk_grams(query)
        k1, b = 1.5, 0.75
        scored = []
        for i, doc in enumerate(self.docs):
            tf = {}
            for t in doc:
                tf[t] = tf.get(t, 0) + 1
            dl = len(doc) or 1
            s = 0.0
            for t in q:
                f = tf.get(t)
                if not f:
                    continue
                idf = math.log((self.N - self.df[t] + 0.5) / (self.df[t] + 0.5) + 1)
                s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / self.avgdl))
            if s > 0:
                scored.append((s, i))
        scored.sort(reverse=True)
        return [(round(s, 2), i) for s, i in scored[:k]]


def _split_h2(text: str):
    """按 ## 标题切块 → [(标题, 正文)]。"""
    blocks, cur_t, cur_b = [], None, []
    for ln in text.splitlines():
        if re.match(r"^##\s", ln):
            if cur_t is not None and "".join(cur_b).strip():
                blocks.append((cur_t, "\n".join(cur_b)))
            cur_t, cur_b = ln.lstrip("# ").strip(), []
        elif cur_t is not None:
            cur_b.append(ln)
    if cur_t is not None and "".join(cur_b).strip():
        blocks.append((cur_t, "\n".join(cur_b)))
    return blocks


_SUMMARY_ROW_RE = re.compile(r"^\|\s*(?:ch)?(\d+)\s*\|(.+)$")
_META_ROW_MARKS = ("章 |", "涉及伏笔", "待正文后登记", "|----")


def build_midterm_index(book: Path):
    docs = []
    rows_text = read_or_empty(book / "chapter-summaries.md")
    for ln in rows_text.splitlines():
        s = ln.strip()
        m = _SUMMARY_ROW_RE.match(s)
        if m and not any(mk in s[:24] for mk in _META_ROW_MARKS) and not s.startswith("|--"):
            docs.append((("摘要", int(m.group(1))), m.group(2)))
    for kind, path in (("人物卡", book / "characters.md"),
                       ("卷结算", book / "volume-checkpoint.md")):
        for title, body in _split_h2(read_or_empty(path)):
            docs.append(((kind, title), f"{title} {body}"))
    return _BM25(docs)


def retrieve_midterm_section(book: Path, ch: int, query: str, top_k: int = 4) -> str:
    index = build_midterm_index(book)
    hits = index.search(query or "", k=top_k + 6)  # 多取便于过滤近期章与截断
    lines = ["## 9. 中程记忆检索（BM25 · 本章大纲相关历史）\n",
             "> 检索自摘要台账/人物卡/卷结算；近 3 章已在上文 §3 不重复召回；"
             "命中为相关历史细节，写本章时可回指复用。\n"]
    used = 0
    for score, i in hits:
        kind, key = index.ids[i]
        if kind == "摘要":
            if key >= ch - RECENT_SUMMARIES:
                continue
            label = f"ch{key} 摘要"
        else:
            label = f"{kind}·{key}"
        snippet = index.texts[i][:150]
        lines.append(f"- 【{label}】{snippet}")
        used += 1
        if used >= top_k:
            break
    if not used:
        lines.append("> 暂无中程命中（前期章节少属正常；随章节增长自动变厚）")
    return "\n".join(lines)


def _namespace_slice(text: str, tag: str = "配置") -> str:
    """P2-9 节号命名空间：切片内容的标题整体降一级并加前缀，
    避免与上下文包自身的「## N.」顶层结构撞号（下游按节解析会错位）。"""
    out = []
    for ln in text.splitlines():
        m = re.match(r"^(#{2,4})\s+(.*)$", ln)
        if m:
            level = len(m.group(1))
            out.append("#" * min(level + 1, 6) + f" 【{tag}】{m.group(2)}")
        else:
            out.append(ln)
    return "\n".join(out)


def detect_book_track(book: Path) -> str | None:
    """本书赛道：book-config「类型：」行 → 与语料侧同一关键词分类器判定；
    解析不出返回 None（§6b 退化为纯通用层，行为与旧版一致）。"""
    cfg = read_or_empty(book / "settings" / "book-config.md")
    if not cfg:
        return None
    m = re.search(r"类型：(.+)", cfg)
    if not m:
        return None
    try:
        from build_style_bank import classify_track
        t = classify_track(m.group(1), min_hits=1)
        return None if t == "通用" else t
    except ImportError as e:
        print(f"⚠ 无法导入 build_style_bank.classify_track（{e}）——本书赛道未识别，"
              f"§6b 退化为纯通用层")
        return None


def detect_chapter_tone(query: str) -> str | None:
    """本章文风需求：章纲窗口跑文风关键词分类（min_hits=2 防短文本误判）；
    无信号返回 None——§6b 维持 同赛道+通用 双层。"""
    if not query:
        return None
    try:
        from build_style_bank import classify_tone
        t = classify_tone(query, min_hits=2)
        return None if t == "通用" else t
    except ImportError:
        return None


def retrieve_style_bank_section(book: Path, query: str, top_k: int = 3) -> str:
    """§6b 范文银行分层注入：novel/style-bank.json（build_style_bank.py 产出）
    优先级：文风层（本章调性范文，如幽默风，同赛道优先）×2 → 同赛道范文 ×2
    → 通用层补足至 4；各层内部按本章大纲 BM25 检索、单书 ≤1 条。"""
    bank_path = book / "style-bank.json"
    if not bank_path.exists():
        return ""
    try:
        bank = json.loads(bank_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        print(f"⚠ style-bank.json 解析失败（{e}）——本章无范文注入；"
              f"重跑 python scripts/build_style_bank.py 重建后再生包")
        return ""
    my_track = detect_book_track(book)
    my_tone = detect_chapter_tone(query)

    def entry_track(scene_key: str, row: dict) -> str:
        if row.get("track"):
            return row["track"]
        bt = bank.get("book_tracks") or {}
        src_book = row.get("source", "?").split("·")[0].split("/")[0]
        return bt.get(src_book, "通用")

    docs = []  # (doc_id, bm25文本, track, tone)
    for scene, rows in (bank.get("scenes") or {}).items():
        for i, r in enumerate(rows):
            docs.append(((scene, i), f"{scene} {r.get('excerpt', '')}",
                         entry_track(scene, r), r.get("tone", "通用")))
    if not docs:
        return ""

    picked, seen_ids = [], set()
    book_count = defaultdict(int)

    def book_of(i: int) -> str:
        scene, idx = docs[i][0]
        return bank["scenes"][scene][idx].get("source", "?").split("·")[0].split("/")[0]

    def take(cand_ids, n, per_book: int = 1):
        # per_book：单本书最多贡献条数——防单一热书霸榜压掉 few-shot 多样性
        for _, i in cand_ids:
            if len(picked) >= n:
                break
            if i in seen_ids:
                continue
            b = book_of(i)
            if book_count[b] >= per_book:
                continue
            seen_ids.add(i)
            picked.append(i)
            book_count[b] += 1

    def search_subset(sub_idx, k):
        """子集 BM25 检索，返回 (子集内下标 → 全局 docs 下标) 映射后的命中；
        词面零命中时按子集原序兜底（bank 内已是质量降序）——文风/赛道匹配
        本身是强需求信号，不得因措辞差异空手而归。"""
        hits = _BM25([docs[j][:2] for j in sub_idx]).search(query or "", k=k)
        if not hits:
            hits = [(0.0, si) for si in range(min(k, len(sub_idx)))]
        return [(s, sub_idx[si]) for s, si in hits]

    TOTAL = 4
    tone_picked = 0
    if my_tone:
        tone_idx = [j for j, d in enumerate(docs) if d[3] == my_tone]
        if tone_idx:
            # 文风层内同赛道优先：先取 tone+track 双匹配，再补跨赛道 tone
            order = sorted(search_subset(tone_idx, k=len(tone_idx)),
                           key=lambda h: 0 if docs[h[1]][2] == my_track else 1)
            for _, gi in order:
                if tone_picked >= 2:
                    break
                if gi in seen_ids or book_count[book_of(gi)] >= 1:
                    continue
                seen_ids.add(gi)
                picked.append(gi)
                book_count[book_of(gi)] += 1
                tone_picked += 1

    if my_track and len(picked) < TOTAL - 2:
        same_idx = [j for j, d in enumerate(docs) if d[2] == my_track]
        if same_idx:
            take(search_subset(same_idx, k=8), min(2, TOTAL - 2) + len(picked))

    ghits = _BM25([d[:2] for d in docs]).search(query or "", k=top_k + 8)
    if not ghits:
        ghits = [(0.0, j) for j in range(min(top_k + 8, len(docs)))]
    take(ghits, TOTAL)

    lines = ["## 6b. 范文注入（文风 > 同赛道 > 通用 三层）\n",
             "> 分层学法：文风范文=本章调性写法（如幽默风，最优先学）；"
             "同赛道范文=相似类型热书语法；通用范文=跨赛道镜头/呼吸/对话处理。均禁止抄袭词句。\n"]
    if my_tone and not any(docs[i][3] == my_tone for i in picked):
        lines.append(f"> 注：语料库中暂无「{my_tone}」高分段，文风层缺位；"
                     f"可补抓该文风热书后重跑 build_style_bank.py。\n")
    elif my_track and not any(docs[i][2] == my_track for i in picked):
        lines.append(f"> 注：语料库中暂无「{my_track}」同赛道书，本层缺位；"
                     f"可补抓该赛道热书后重跑 build_style_bank.py。\n")
    for i in picked:
        scene, idx = docs[i][0]
        src = bank["scenes"][scene][idx]
        if my_tone and docs[i][3] == my_tone:
            layer = f"{my_tone}·同赛道" if docs[i][2] == my_track else f"{my_tone}范文"
        elif my_track and docs[i][2] == my_track:
            layer = "同赛道"
        else:
            layer = "通用"
        lines.append(f"【{layer}·{docs[i][2]}｜{scene}｜{src.get('source', '?')}】\n"
                     f"{src.get('excerpt', '')}\n")
    return "\n".join(lines)


def build_pack(book: Path, ch: int):
    chapters = find_chapters(book)
    prev = chapters[-1][1] if ch > 1 and chapters else None
    config_text = read_or_empty(book / "settings" / "book-config.md")
    summaries = read_or_empty(book / "chapter-summaries.md")
    characters = read_or_empty(book / "characters.md")
    style = read_or_empty(book / "style-guide.md")
    outline = read_or_empty(book / "outline.md")

    sections = []  # (节号, 正文)——顺序即装配顺序

    sections.append(("1", "## 1. 书级配置切片（book-config 关键节）\n"
                         + (_namespace_slice(
                             extract_sections(config_text, set(CONFIG_WANTED)) or "> 未找到 novel/settings/book-config.md")
                             if config_text else "> 未找到 novel/settings/book-config.md")))

    prev_text = read_or_empty(prev) if prev else ""
    sections.append(("2", f"## 2. 上一章末尾原文（最近 {TAIL_CHARS} 字）\n"
                        + (prev_text[-TAIL_CHARS:] if prev_text else "> 无上一章")))

    rows = recent_summaries(summaries, latest=ch - 1)
    if not rows and summaries_format_broken(summaries):
        print(
            "错误: chapter-summaries.md 存在表格数据但解析出 0 行摘要（fail-loud，拒绝静默降级）。\n"
            "  期望行格式「| 1 | 人物 | …」或「| ch1 | …」；请修正台账表头/行格式后重跑。",
            file=sys.stderr,
        )
        sys.exit(2)
    head = summaries_header(summaries) if rows else []
    body = "\n".join(head + rows) if rows else "> 无前情摘要（本章为首章或台账尚未登记）"
    sections.append(("3", f"## 3. 最近 {RECENT_SUMMARIES} 章摘要\n" + body))

    sections.append(("4", "## 4. 开放伏笔 / 期待（本章必须推进、唤醒或回收的债务）\n"
                        + "\n".join(build_foreshadow_section(book, ch - 1))))

    sections.append(("5", "## 5. 人物卡压缩（每节标题 + 首部要点）\n"
                        + (summarize_markdown(characters) or "> 无人物卡")))

    state_text = read_or_empty(book / "state" / "characters.json")
    sections.append(("5b", "## 5b. 角色当前状态（state/characters.json 运行态）\n"
                        + (build_state_summary(state_text) if state_text else "> 未初始化角色状态机")))

    sections.append(("5c", build_memory_section(book, ch - 1)))

    sections.append(("6", "## 6. 风格指南压缩\n"
                         + (_namespace_slice(summarize_markdown(style), tag="风格") or "> 无风格指南")))

    # 6b. 热门范文注入（style-bank.json 存在时才有此节）
    query6 = outline_window(outline, ch)
    sb = retrieve_style_bank_section(book, query6)
    if sb:
        sections.append(("6b", sb))

    sections.append(("7", "## 7. 大纲切片（本章附近）\n" + outline_window(outline, ch)))

    sections.append(("8", """## 8. 创作硬清单（每章必过）

- [ ] 尽快进入具体事件；章首 5 段内完成与上章接续
- [ ] 单一且稳定 POV；主角主动行动和选择
- [ ] 本章至少一次有效变化；章末状态 ≠ 章首状态
- [ ] 情绪用身体写（冷汗/指尖/喉结/动作），不写情绪名
- [ ] 冲突影响人物真实利益；打脸有前置靶子与观众反应
- [ ] 至少推进 1 条第 4 节待兑现项，并埋 1 条新的具体期待
- [ ] 新人物/道具/信息首次出场带来源；时空跳转带因果桥
- [ ] 章末双悬念：事实疑点 + 行动预告
- [ ] 去 AI 腔四层表：禁词=0；高频词 ≤3；警报词 ≤5；句式零容忍
"""))

    # 9. 中程记忆检索：query = 本章大纲切片（回退：上一章摘要行）
    query = outline_window(outline, ch)
    if not query.strip():
        rows_for_q = recent_summaries(summaries, n=1)
        query = rows_for_q[-1] if rows_for_q else ""
    sections.append(("9", retrieve_midterm_section(book, ch, query)))
    return sections


# ---------------------------------------------------------------------------
# 预算与裁剪（对标工程实践：上下文预算取模型窗口的 ~65% 安全余量）
#   超预算时按 TRIM_ORDER 顺序整节移除（先裁信息密度最低的节）；
#   节 2（上章末尾原文·衔接证据）与节 8（硬清单）**永不裁**。
# ---------------------------------------------------------------------------

SECTION_NAMES = {
    "1": "书级配置切片", "2": "上一章末尾原文", "3": "最近摘要",
    "4": "开放伏笔/期待", "5": "人物卡压缩", "5b": "角色当前状态",
    "5c": "叙事记忆（失忆锚点）", "6": "风格指南压缩", "6b": "热门范文注入",
    "7": "大纲切片", "8": "创作硬清单",
    "9": "中程记忆检索（BM25）",
}
TRIM_ORDER = ["7", "6b", "6", "9", "5c", "5b", "5", "3", "4", "1"]
NEVER_TRIM = {"2", "8"}


def assemble(sections, ch: int, budget: int = 0):
    """装配上下文包；budget>0 且超预算时按 TRIM_ORDER 整节裁剪并注明。"""
    dropped = []
    if budget and sum(len(t) for _, t in sections) > budget:
        for key in TRIM_ORDER:
            if sum(len(t) for _, t in sections) <= budget:
                break
            sections = [(k, t) for k, t in sections if k != key]
            dropped.append(key)

    parts = [f"# 第 {ch} 章上下文包（generated by scripts/build_context_pack.py）\n"]
    if dropped:
        names = "、".join(f"{k}({SECTION_NAMES[k]})" for k in dropped)
        parts.append(f"> ⚠️ 预算裁剪：--budget {budget} 超限，已移除 {names}；"
                     f"写作时如需被裁信息，novelist 自行查 novel/ 对应文件。\n")
        # v4 问题#5：裁剪回传——把损失显式写进永不裁的 §8 硬清单，确保 novelist 必然看见
        for i, (k, t) in enumerate(sections):
            if k == "8":
                extra = "".join(
                    f"- [ ] ⚠ 本包已裁剪节 {dk}（{SECTION_NAMES[dk]}）——"
                    f"涉及该节信息时先回读文件再写。\n"
                    for dk in dropped)
                sections[i] = ("8", t + "\n### 本次预算裁剪提醒\n" + extra)
                break
    parts.extend(t for _, t in sections)
    return "\n".join(parts), dropped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", default=None,
                    help="书工作区目录（必填，或设置 FANQIE_BOOK_DIR）；禁止静默写入错误书")
    ap.add_argument("--chapter", type=int, default=0, help="目标章号；默认取当前最大章 + 1")
    ap.add_argument("--out", default="", help="输出文件；默认 <book-dir>/context-pack-chNNN.md，- 表示 stdout")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--budget", type=int, default=0,
                    help="上下文包字符数预算（0=不裁剪）。建议取模型窗口可用字符的 ~65%%；"
                         "超限时按 7大纲→6风格→5b状态→5人物→3摘要→4伏笔→1配置 整节裁剪，上章尾与硬清单永不裁")
    args = ap.parse_args()

    if args.book_dir:
        book = Path(args.book_dir).resolve()
    elif os.environ.get("FANQIE_BOOK_DIR"):
        book = Path(os.environ["FANQIE_BOOK_DIR"]).resolve()
    else:
        print("错误: 必须 --book-dir 或设置 FANQIE_BOOK_DIR（禁止静默回落 novel/）")
        return 2
    if not book.exists():
        print(f"错误: 书目录不存在 - {book}")
        return 2
    ch = args.chapter or next_chapter(book)
    sections = build_pack(book, ch)
    pack, dropped = assemble(sections, ch, args.budget)

    if args.stdout or args.out == "-":
        sys.stdout.write(pack + "\n")
        return 0

    out = Path(args.out) if args.out else book / f"context-pack-ch{ch:03d}.md"
    out.write_text(pack, encoding="utf-8")
    note = f"；预算裁剪移除节：{','.join(dropped)}" if dropped else ""
    print(f"context pack -> {out}（第 {ch} 章，约 {len(pack)} 字符 / {sum(1 for c in pack if chr(0x4e00) <= c <= chr(0x9fff))} 汉字{note}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
