#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨章内容衔接初筛（fanqie-novel · 连续内容审查辅助层）

定位：09-continuity-tracking.md「六、连续内容审查」的机器初筛工具。
机器读不懂语义，本脚本只在词汇/结构层做三件事，产出**告警提示**供 editor
「连续内容审计」五链人工裁决——脚本告警是提示，不是结论（铁律见 09 §六）：

  1. 上章钩子 → 本章接应检查：上章末尾的「？」悬念句 / 行动承诺句提取
     信息词，检查本章**全文**是否提及。零命中 → 「钩子疑似零接应」告警
     （零接应在 reader/editor 门中是一票否决，本脚本只提示、由人工定案）。
     注意判据：只看开头 300 字太武断（钩子常在章中接应），故用全文粒度。
  2. 情绪词温差：上章末与本章开头的正/负情绪词分布突变且无过渡 → 「情绪
     断档疑似」提示（如：上章末濒死搏杀，本章开头谈笑风生）。
  3. 接应证据：本章全文中实际命中的上章信息词列表一并输出，供 editor
     快速核对「接住/搁置/零接应」，节省人工查找成本。

不做「章末-章首词汇复现密度」硬告警：网文章末常以抒情/悬念收尾、章首
时间跳跃开新场景，词汇复现率天然极低，该信号误报率过高（2026-08-04 实测
21 章多数相邻对密度为 0%），已移除。

用法：
  python check_chapter_linkage.py --all X:\\doc\\novel\\chapters
  python check_chapter_linkage.py --all novel/chapters --json   # 机器可读
  python check_chapter_linkage.py --all novel/chapters --tail 200

退出码：有任一告警/提示 → 1；全部干净 → 0。
"""
import argparse
import json
import re
import sys
import os
from pathlib import Path

def _default_book_dir():
    """优先级：CLI --book-dir > 环境变量 FANQIE_BOOK_DIR > 仓库内 novel/。"""
    for i, a in enumerate(sys.argv):
        if a == "--book-dir" and i + 1 < len(sys.argv):
            return Path(sys.argv[i + 1])
        if a.startswith("--book-dir="):
            return Path(a.split("=", 1)[1])
    env = os.environ.get("FANQIE_BOOK_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[1] / "novel"

EXEMPTIONS_FILE = _default_book_dir() / "settings" / "check-exemptions.md"


def load_exemptions(section: str) -> set:
    """从豁免登记文件读取指定小节的条目（# 注释与空行跳过）。
    条目格式 `- ch02→ch03——理由`，取「——」前部分为匹配键。"""
    result = set()
    if not EXEMPTIONS_FILE.exists():
        return result
    cur = None
    for line in EXEMPTIONS_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("## "):
            cur = s[3:].strip()
            continue
        if s.startswith("#"):
            continue
        if cur == section and (s.startswith("-") or s.startswith("*")):
            item = s.lstrip("-* ").strip().split("——")[0].strip()
            if item:
                result.add(item)
    return result

CHAPTER_RE = re.compile(r"(?im)^\s*#*\s*第\s*(\d+)\s*[章回话卷]")
FILE_RE = re.compile(r"(?i)(?:ch|chapter|第)[_\s-]*(\d+)")
HANZI_RUN = re.compile(r"[\u4e00-\u9fff]{2,8}")

# 停用词（虚词/高频连接词/人称代词/心理动词——无信息量，不参与衔接统计）
STOPWORDS = set("""的 了 是 在 他 她 它 我 你 我们 你们 他们 她们 它们 自己 这个 那个 这 那
和 与 就 都 也 又 还 很 地 得 着 过 吧 吗 呢 啊 呀 哦 嗯 不 没 有 上 下 里 外 去 来 到
从 向 往 把 被 让 给 对 说 道 问 看 想 要 会 能 可 以 一个 什么 怎么 为什么 现在 然后
但是 可是 所以 因为 如果 虽然 其实 终于 突然 似乎 仿佛 好像 已经 正在 刚刚 顿时 立刻
马上 只是 不过 还是 就是 真的 有点 有些 一下 起来 出来 过来 下去 出来 之后 之前 时候
地方 东西 样子 感觉 知道 觉得 应该 可能 一定 必须 还要 一边 一面 一点 一些 一样
完全 彻底 直接 继续 开始 结束 没有 不是 不会 不能 不要 别的 其他 这么 那么 这样 那样""".split())

# 行动钩子词：章末出现 → 上章在向读者承诺「下一步」
HOOK_ACTION = ["明天", "接下来", "下一步", "得去", "必须", "一定要", "查清楚",
               "查一查", "去看看", "搞清楚", "等我", "等着", "这笔账", "走着瞧", "有账",
               "追上去", "追查", "找人", "复仇", "救人", "得想办法"]
HOOK_QUESTION_WORDS = ["为什么", "到底", "是谁", "什么", "怎么", "还是", "会不会", "去哪",
                       "在哪儿", "究竟是什么", "真的吗", "算不算", "凭什么"]
NEG_EMO = ["怒", "吼", "绝望", "哭", "痛", "死", "拼", "逃", "恨", "恐惧", "颤抖", "咬牙",
           "狰狞", "惨叫", "崩溃", "嘶吼", "红眼", "疯", "杀", "毒", "冷", "沉", "压"]
POS_EMO = ["笑", "放松", "松口气", "松了口气", "平静", "温暖", "幸福", "得意", "安心",
           "悠闲", "轻松", "满足", "激动", "庆幸", "爽", "暖", "安心"]


def find_chapter_no(path: Path, text: str) -> int:
    m = CHAPTER_RE.search(text)
    if m:
        return int(m.group(1))
    m = FILE_RE.search(path.name)
    if m:
        return int(m.group(1))
    m = re.match(r"(\d+)", path.stem)  # 兜底：零填充纯数字文件名（001.md → 1）
    if m:
        return int(m.group(1))
    return 0


def extract_content(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith("#") and "章" in s:
            kept.append(line)
            continue
        if s.startswith("#"):
            continue
        kept.append(line)
    return "\n".join(kept)


def info_words(text: str):
    """从文本提取信息词（去停用词的汉字片段）。"""
    words = []
    for frag in HANZI_RUN.findall(text):
        if frag not in STOPWORDS and not frag.isdigit():
            words.append(frag)
    return words


def find_hook_sentences(tail: str):
    """识别章末钩子句：问号悬念句 + 行动承诺句。返回 (句子, 信息词集)。"""
    hooks = []
    sentences = re.split(r"[。！？!?\n]", tail)
    for sent in sentences:
        s = sent.strip()
        if len(s) < 4:
            continue
        is_q = "？" in s or "?" in s
        has_qword = any(w in s for w in HOOK_QUESTION_WORDS)
        has_action = any(w in s for w in HOOK_ACTION)
        if (is_q and has_qword) or has_action:
            words = info_words(s)
            if words:
                hooks.append((s, set(words)))
    return hooks


def emo_profile(text: str):
    neg = sum(1 for w in NEG_EMO if w in text)
    pos = sum(1 for w in POS_EMO if w in text)
    return neg, pos


def run_variants(word: str):
    """长信息词的 3-4 字变体（正文常以不同粒度书写同一概念）。
    如「明天评级单下来」→ 评级单/明天评/单下来…，供弱接应判定。"""
    if len(word) <= 4:
        return {word}
    out = set()
    for i in range(len(word) - 2):
        out.add(word[i:i + 3])
    for i in range(len(word) - 3):
        out.add(word[i:i + 4])
    return out


def main():
    ap = argparse.ArgumentParser(description="跨章内容衔接初筛（钩子接应/情绪温差）")
    ap.add_argument("--all", metavar="DIR", help="章节目录（按章号排序检查相邻对）")
    ap.add_argument("--book-dir", default=None, help="书工作区目录（豁免文件定位）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--tail", type=int, default=200, help="上章末取尾字符数（默认 200）")
    args = ap.parse_args()

    if not args.all:
        print("用法：python check_chapter_linkage.py --all <章节目录> [--json]", file=sys.stderr)
        sys.exit(2)

    files = sorted(
        Path(args.all).glob("*.md"),
        key=lambda p: find_chapter_no(p, p.read_text(encoding="utf-8")),
    )
    if not files:
        print("未找到章节文件。", file=sys.stderr)
        sys.exit(2)

    warnings = []  # 每条: {type, prev, curr, msg, prev_quote, curr_quote, hits}
    evid = []      # 正向证据（钩子已接应/已豁免）
    exempts = load_exemptions("check_chapter_linkage")
    for prev_path, curr_path in zip(files, files[1:]):
        prev_text = extract_content(prev_path)
        curr_text = extract_content(curr_path)
        prev_no = find_chapter_no(prev_path, prev_text)
        curr_no = find_chapter_no(curr_path, curr_text)

        tail = prev_text[-args.tail:]
        prev_label = f"ch{prev_no:02d}"
        curr_label = f"ch{curr_no:02d}"
        pair_key = f"{prev_label}→{curr_label}"
        pair_exempt = pair_key in exempts

        # 1) 上章钩子 → 本章全文接应检查（强命中=完整词；弱命中=3-4 字变体）
        for sent, hook_words in find_hook_sentences(tail):
            strong = sorted(w for w in hook_words if w in curr_text)
            weak = sorted(w for w in hook_words
                          if w not in curr_text
                          and any(v in curr_text for v in run_variants(w)))
            if strong:
                evid.append({"type": "钩子已接应", "prev": prev_label, "curr": curr_label,
                             "hook": sent[:50], "hits": strong[:8]})
            elif weak:
                evid.append({"type": "钩子弱接应", "prev": prev_label, "curr": curr_label,
                             "hook": sent[:50], "hits": weak[:8],
                             "note": "仅变体命中，editor 需人工确认语义接应"})
            elif pair_exempt:
                evid.append({"type": "钩子豁免登记", "prev": prev_label, "curr": curr_label,
                             "hook": sent[:50], "note": f"已在 check-exemptions.md 登记（{pair_key}）"})
            else:
                warnings.append({
                    "type": "钩子疑似零接应",
                    "prev": prev_label, "curr": curr_label,
                    "msg": f"上章钩子句的信息词在本章全文零命中：『{sent[:40]}』",
                    "prev_quote": sent[:60],
                    "curr_quote": curr_text.strip()[:80],
                })

        # 2) 情绪词温差（提示级，需人工确认过渡）
        head = curr_text[:300]
        p_neg, p_pos = emo_profile(tail)
        c_neg, c_pos = emo_profile(head)
        if p_neg >= 2 and c_pos >= 2 and c_neg == 0:
            warnings.append({
                "type": "情绪断档疑似",
                "prev": prev_label, "curr": curr_label,
                "msg": f"上章末负面情绪词 ×{p_neg} → 本章首正面 ×{c_pos} 且零负面，请人工确认有无过渡",
                "prev_quote": tail.strip()[-60:], "curr_quote": head.strip()[:60],
            })

    if args.json:
        print(json.dumps({
            "script": "check_chapter_linkage.py",
            "ok": not warnings,
            "warnings": warnings,
            "evidence": evid,
        }, ensure_ascii=False, indent=2))
    else:
        for e in evid:
            tag = "✓" if e["type"] == "钩子已接应" else "~"
            hits = e.get("hits") or []
            line = f"{tag} {e['type']}  {e['prev']}→{e['curr']}: 『{e.get('hook', '')}』 命中 {len(hits)} 词 {hits}"
            if e.get("note"):
                line += f"  （{e['note']}）"
            print(line)
        if not warnings:
            print("✅ 跨章衔接初筛通过：无钩子零接应 / 情绪断档告警")
        else:
            for w in warnings:
                print(f"⚠ {w['type']}  {w['prev']}→{w['curr']}: {w['msg']}")
                print(f"    上章: …{w['prev_quote']}…")
                print(f"    本章: {w['curr_quote']}…")
            print(f"\n共 {len(warnings)} 条告警（均为提示级，须由 editor 连续内容审计人工裁决）")

    sys.exit(1 if warnings else 0)


if __name__ == "__main__":
    main()
