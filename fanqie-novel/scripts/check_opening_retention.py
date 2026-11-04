#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_opening_retention.py — 开篇留存冷读初筛（能力 51/45 辅助）

对前 N 章做可计算的弃书风险初筛：
  1. 前 300 字是否有可见行动/选择（动作动词或对话）
  2. 前 300 字是否出现人声（引号对话）
  3. 前 1000 字是否出现核心机制/超常元素（--terms 可注入本书词）
  4. 章末 250 字是否为行动预告/事实疑点型钩子（而非抽象总结）
  5. 章名是否事件题/悬念题（标题长度与问号/动词）

注意：本脚本是启发式，只做“冷读风险提示”，不是事实判定；`--strict`
时任一 WARN 退出码 1（供签约/评估前人工复核使用），默认仅报告退出码 0。

用法:
    python scripts/check_opening_retention.py --all novel/chapters --chapters 3
    python scripts/check_opening_retention.py --all novel/chapters --chapters 3 --strict --json
    python scripts/check_opening_retention.py --all novel/chapters --terms "账本,调度金,血条"
"""
import argparse
import json
import re
import sys
from pathlib import Path

ACTION_WORDS = [
    "走", "跑", "冲", "抓", "推", "拉", "敲", "摸", "翻", "签", "写", "打", "砍", "摔",
    "起身", "站起", "回头", "抬头", "伸手", "拿起", "放下", "递", "接", "按", "拨",
]
DIALOGUE_RE = re.compile(r"[“「『\"'].*?[”」』\"']")
HOOK_ACTION_WORDS = ["明天", "次日", "后天", "今晚", "马上", "现在就去", "下一章", "跟我走", "去", "查", "找", "见", "会", "要"]
HOOK_FACT_WORDS = ["为什么", "谁", "怎么", "哪", "?", "？", "不是", "没有", "居然", "竟然"]
HOOK_TIME_WORDS = ["倒计时", "限期", "只剩", "最后", "天后", "小时后", "分钟", "明早", "明晚", "今晚", "明天", "次日", "后天", "马上"]
HOOK_THREAT_WORDS = ["敢", "名单", "动手", "收拾", "等着", "不会放过", "盯上", "封杀", "要挟"]
ACTION_TITLE_WORDS = ["账", "局", "杀", "战", "死", "逃", "惊", "怒", "绝", "破", "闯", "抢", "夺", "救", "打", "斗", "危", "险", "变", "钱", "对", "翻"]


def han_count(text):
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def first_chars(text, n):
    return text[:n]


CN_NUM = {'零': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5,
          '六': 6, '七': 7, '八': 8, '九': 9}
CN_UNIT = {'十': 10, '百': 100, '千': 1000}


def cn2int(s):
    """中文数字 → int（支持 零一二两三四五六七八九十百千，覆盖百以内章号）。"""
    total, cur = 0, 0
    for ch in s:
        if ch in CN_NUM:
            cur = CN_NUM[ch]
        elif ch in CN_UNIT:
            unit = CN_UNIT[ch]
            if cur == 0:
                cur = 1
            total += cur * unit
            cur = 0
        else:
            return None
    return total + cur


def parse_chapter_heading(text, path=None):
    """从正文首个 H1 取章号，兼容阿拉伯数字（第13章）与中文数字（第十三章）；
    标题无章号时回退到文件名（011.md → 11），保证钩子曲线章号始终正确。"""
    m = re.search(r"^#\s*第?\s*(\d+)\s*章", text, re.I | re.M)
    if m:
        return int(m.group(1))
    m = re.search(r"^#\s*第\s*([零一二两三四五六七八九十百千]+)\s*章", text, re.I | re.M)
    if m:
        v = cn2int(m.group(1))
        if v is not None:
            return v
    if path is not None:
        fm = re.search(r"(\d+)", path.stem)
        if fm:
            return int(fm.group(1))
    return 0


def parse_chapter(path):
    text = path.read_text(encoding="utf-8")
    no = parse_chapter_heading(text, path)
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    return no, text, body


def analyze(path, terms):
    no, text, body = parse_chapter(path)
    head300 = first_chars(body, 300)
    head1000 = first_chars(body, 1000)
    tail = body[-250:]

    action_hits = [w for w in ACTION_WORDS if w in head300]
    has_dialogue = bool(DIALOGUE_RE.search(head300))
    term_hits = [t for t in terms if t and t in head1000]
    has_fact_hook = any(w in tail for w in HOOK_FACT_WORDS)
    has_action_hook = any(w in tail for w in HOOK_ACTION_WORDS)
    has_time_hook = any(w in tail for w in HOOK_TIME_WORDS)
    has_threat_hook = any(w in tail for w in HOOK_THREAT_WORDS)
    # 钩子强度：3=行动倒计时/具体威胁，2=具体行动预告，1=事实疑点，0=无检出
    if has_action_hook and (has_time_hook or has_threat_hook):
        hook_level = 3 if (has_time_hook and has_threat_hook) else 2
        if has_time_hook and has_action_hook:
            hook_level = 3
        elif has_threat_hook:
            hook_level = 3
        else:
            hook_level = 2
    elif has_action_hook:
        hook_level = 2
    elif has_fact_hook:
        hook_level = 1
    else:
        hook_level = 0

    title = re.search(r"^#\s*第?\s*([\d零一二两三四五六七八九十百千]+)\s*章\s*(.+)$", text, re.M)
    title = title.group(2).strip() if title else ""
    # 事件题（含动作词/期限事件式）或悬念题（问句/疑问词式）
    SUSPENSE_TITLE_RE = re.compile(r"(是谁|是谁的|为何|为什么|什么|怎么|怎样|如何|吗[？?]?|呢[？?]?|在哪|多少)")
    DEADLINE_EVENT_RE = re.compile(r"(?:\d+|十|百|[一二两三四五六七八九十]+)\s*[天日周小时][，,：:]?.{0,8}(拆|搬|签|交|撤|关|开|来|到)")
    # 物件/金额锚题（热书合法形）：「十二块的蒸饺」「交回工牌那天」「结算中的那笔钱」
    OBJECT_TITLE_RE = re.compile(
        r"(?:\d+(?:\.\d+)?|[一二两三四五六七八九十百千]+)\s*[块钱元]"
        r"|(?:蒸饺|工牌|门禁|工资|那笔|这笔|那天|小票|发票)"
    )
    has_event_title = (
        any(w in title for w in ACTION_TITLE_WORDS)
        or ("?" in title or "？" in title)
        or bool(SUSPENSE_TITLE_RE.search(title))
        or bool(DEADLINE_EVENT_RE.search(title))
        or bool(OBJECT_TITLE_RE.search(title))
    )

    warnings = []
    if not action_hits:
        warnings.append(f"前 300 字未见可见动作/选择（动作词命中 {len(action_hits)}）")
    if not has_dialogue:
        warnings.append("前 300 字无人声（无引号对话）")
    if not term_hits:
        warnings.append(f"前 1000 字未见核心机制词（词表：{','.join(terms) or '未配置'}）")
    if hook_level == 0:
        warnings.append("章末 250 字未检出事实疑点或行动预告型钩子（等级 0）")
    elif hook_level == 1:
        warnings.append("章末钩子仅为事实疑点（等级 1），建议补具体行动预告或倒计时")
    if title and not has_event_title:
        warnings.append(f"章名可能不是事件题/悬念题：{title}")

    return {
        "chapter": no,
        "file": str(path),
        "title": title,
        "head300_action_hits": action_hits,
        "head300_dialogue": has_dialogue,
        "head1000_term_hits": term_hits,
        "tail_fact_hook": has_fact_hook,
        "tail_action_hook": has_action_hook,
        "tail_time_hook": has_time_hook,
        "tail_threat_hook": has_threat_hook,
        "hook_level": hook_level,
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", required=True, help="章节目录")
    ap.add_argument("--chapters", type=int, default=3, help="检查前 N 章，默认 3")
    ap.add_argument("--terms", default="账本,查账,算账,对账,调度金,系统,面板,任务,金手指,能力,觉醒,血条,看见,浮现", help="前 1000 字核心机制词，逗号分隔")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    d = Path(args.all)
    if not d.exists():
        print(f"错误: 目录不存在 - {d}")
        return 2
    files = sorted([p for p in d.glob("*.md") if re.search(r"\d{3,4}", p.name)])[: args.chapters]
    terms = [t.strip() for t in args.terms.split(",") if t.strip()]
    rows = [analyze(p, terms) for p in files]
    all_warnings = [w for r in rows for w in r["warnings"]]

    if args.json:
        print(json.dumps({"rows": rows, "warning_count": len(all_warnings), "strict": args.strict}, ensure_ascii=False, indent=2))
    else:
        print("=" * 64)
        print(f"开篇留存冷读初筛（前 {len(rows)} 章 · 启发式，不替代 editor 人工判读）")
        print("=" * 64)
        for r in rows:
            print(f"\nch{r['chapter']} · {r['title']}")
            print(f"  前300字动作词：{'、'.join(r['head300_action_hits']) or '无'}")
            print(f"  前300字人声：{'有' if r['head300_dialogue'] else '无'}")
            print(f"  前1000字机制词：{'、'.join(r['head1000_term_hits']) or '无'}")
            print(f"  章末钩子：事实疑点={'有' if r['tail_fact_hook'] else '无'} / 行动预告={'有' if r['tail_action_hook'] else '无'} / 强度等级={r['hook_level']}（3=倒计时威胁 2=行动预告 1=事实疑点 0=无）")
            for w in r["warnings"]:
                print(f"  ⚠️  {w}")
            if not r["warnings"]:
                print("  ✅ 冷读初筛通过")
        print("\n" + "=" * 64)
        print(f"WARN {len(all_warnings)} 项（--strict 下任一 WARN 即退出码 1；所有判定均须 editor 用原文复核）")

    return 1 if (args.strict and all_warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
