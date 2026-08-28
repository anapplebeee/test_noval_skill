#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
标签-正文一致性检查（fanqie-novel · 市场适配专项）

联动 11-market-fit.md「标签策略」：标签必须与前 3 章正文内容一致（算法会提取
高频词比对）。本脚本对前 N 章（默认 3）做两件事：
  1. 标签命中检查：每个标签（及其同义词）在正文中的出现次数与分布；
  2. 高频词统计：提取 2-3 字高频词（字符 n-gram，无需分词库），供人工比对。

用法：
  python check_tag_alignment.py --all novel/chapters/volume-1/ --tags "规则怪谈,智斗,系统流"
  python check_tag_alignment.py --all <dir> --tags "a,b,c" --json
  python check_tag_alignment.py --all <dir> --tags "甜宠" --extra "甜宠=发糖,宠溺,护短"
  # --extra 可重复，格式 标签=同义词1,同义词2（增强弱命中判断）

判定：
  - 命中  ：标签或同义词在前 N 章合计出现 >= 2 次
  - 警告  ：合计出现 1 次，或仅靠同义词命中 1 次
  - 未命中：0 次 → 退出码 1（提交推荐评估/签约前必跑，未命中须确认标签或补正文）
"""

import io
import json
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# 高频词统计用的停用词（过滤 2-3 字 n-gram 中的虚词/人称/常见助词）
STOP_WORDS = set(
    "的了是在有我他她它你您们这那和与就都也把被让给为对从向于而或用并说过看他她一"
    "着过地得吗呢吧啊呀哦不没很真太还再又也都能会要想去"
)
PUNCT = set("，。！？；：、「」『』〖〗【】〔〕（）《》〈〉—…·～→←↑↓、,.!?;:()[]{}<>'\" \t\r\n0123456789/\u201c\u201d\u2018\u2019\u3000")


def extract_content(file_path: Path) -> str:
    """提取正文：跳过以 # 开头的标题行（与 check_template_density 同口径）。"""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")
    start = 0
    for i, line in enumerate(lines):
        if line.startswith("#"):
            start = i + 1
        else:
            break
    return "\n".join(lines[start:])


def count_ngrams(text: str, n: int) -> dict:
    """字符级 n-gram 统计：过滤含标点/数字/停用词的组合。"""
    chars = [c for c in text if c not in PUNCT]
    counts = {}
    for i in range(len(chars) - n + 1):
        gram = "".join(chars[i:i + n])
        if any(c in STOP_WORDS for c in gram):
            continue
        counts[gram] = counts.get(gram, 0) + 1
    return counts


def main() -> int:
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__)
        return 0
    as_json = False
    all_mode = False
    directory = None
    top_n = 20
    max_chapters = 3
    tags = []
    synonyms = {}  # 标签 -> [同义词...]
    positional = []
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
        elif a == "--all":
            all_mode = True
            i += 1
            if i < len(args):
                directory = args[i]
        elif a == "--tags":
            i += 1
            if i < len(args):
                tags = [t.strip() for t in args[i].split(",") if t.strip()]
        elif a == "--extra":
            i += 1
            if i < len(args):
                item = args[i]
                if "=" in item:
                    tag, syns = item.split("=", 1)
                    tag = tag.strip()
                    if tag:
                        synonyms[tag] = [s.strip() for s in syns.split(",") if s.strip()]
        elif a == "--top":
            i += 1
            if i < len(args):
                top_n = int(args[i])
        elif a == "--chapters":
            i += 1
            if i < len(args):
                max_chapters = int(args[i])
        else:
            positional.append(a)
        i += 1

    if not all_mode:
        print("用法: python check_tag_alignment.py --all <目录> --tags \"标签1,标签2\" [--json] [--extra \"标签=同义词1,同义词2\"] [--top N] [--chapters N]")
        return 2
    if not tags:
        print("错误: --tags 必填（逗号分隔）")
        return 2

    # 自动加载同义词文件：<书目录>/settings/tag-synonyms.txt（每行「标签=同义词1,同义词2」，# 注释）
    # 用途：把题材标签映射到正文实际词（如 商战=并购,审计），频道标签无需配置（自动豁免）
    syn_file = Path(directory).parent / "settings" / "tag-synonyms.txt"
    if syn_file.exists():
        for raw in syn_file.read_text(encoding="utf-8").splitlines():
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if "=" in s:
                tag, syns = s.split("=", 1)
            elif ":" in s:
                tag, syns = s.split(":", 1)
            else:
                continue
            tag = tag.strip()
            if tag and tag not in synonyms:
                synonyms[tag] = [x.strip() for x in syns.split(",") if x.strip()]

    p = Path(directory)
    if not p.exists():
        print(f"错误: 目录不存在 {directory}")
        return 2

    files = sorted(p.glob("*.md"), key=lambda x: x.name)[:max_chapters]
    if not files:
        print(f"错误: 目录内无 .md 文件 {directory}")
        return 2
    taken = [f.name for f in files]

    chapters_text = [extract_content(f) for f in files]
    joined = "\n".join(chapters_text)

    # 1. 标签命中检查
    # 频道级标签（男频/女频等）是平台频道概念，不会以字面出现在正文，跳过关键词验证（人工确认）
    CHANNEL_TAGS = {"男频", "女频", "纯爱", "耽美", "百合", "频道"}
    tag_results = []
    for tag in tags:
        if tag in CHANNEL_TAGS:
            tag_results.append({
                "tag": tag, "total": None, "per_chapter": [None] * len(chapters_text),
                "terms": [tag], "verdict": "通道（人工确认，不参与词频验证）",
            })
            continue
        syns = synonyms.get(tag, [])
        terms = [tag] + syns
        per_chapter = []
        total = 0
        for ct in chapters_text:
            n = sum(len(re.findall(re.escape(t), ct)) for t in terms)
            per_chapter.append(n)
            total += n
        if total >= 2:
            verdict = "命中"
        elif total == 1:
            verdict = "警告"
        else:
            # 合成标签（如「游戏异能」）整词几乎不会出现：拆分 2 字片段，
            # 任一片段在正文出现 >= 2 次即视为弱命中（警告级，语义契合但字面松散）
            frags = [tag[i:i + 2] for i in range(len(tag) - 1)] or [tag]
            max_frag = max((sum(len(re.findall(re.escape(f), ct)) for ct in chapters_text) for f in frags),
                           default=0)
            verdict = "警告" if max_frag >= 2 else "未命中"
        tag_results.append({
            "tag": tag, "total": total, "per_chapter": per_chapter,
            "terms": terms, "verdict": verdict,
        })

    # 2. 高频词统计
    bigrams = count_ngrams(joined, 2)
    trigrams = count_ngrams(joined, 3)
    top_bigrams = sorted(bigrams.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]
    top_trigrams = sorted(trigrams.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]

    # 3. 高频词与标签的关联提示（高频词是否包含标签或其同义词片段，用全表词不截断）
    top_terms = [w for w, _ in bigrams.items() if w] + [w for w, _ in trigrams.items() if w]
    tag_hits_in_top = []
    for r in tag_results:
        if r["verdict"] == "命中":
            continue
        related = sorted({w for w in top_terms if any(t in w or w in t for t in r["terms"])},
                         key=lambda w: -bigrams.get(w, 0) - trigrams.get(w, 0))
        if related:
            tag_hits_in_top.append((r["tag"], related[:6]))

    if as_json:
        print(json.dumps({
            "directory": directory,
            "chapters": taken,
            "tags": [{"tag": r["tag"], "verdict": r["verdict"], "total": r["total"],
                      "per_chapter": r["per_chapter"], "synonyms": r["terms"][1:]}
                     for r in tag_results],
            "top_ngrams": {"bigrams": top_bigrams, "trigrams": top_trigrams},
            "ok": all(r["verdict"] != "未命中" for r in tag_results),
        }, ensure_ascii=False, indent=2))
        return 0 if all(r["verdict"] != "未命中" for r in tag_results) else 1

    print("=" * 60)
    print(f"标签-正文一致性检查 · 目录: {directory}")
    print(f"取样章节（前 {len(taken)} 章）: {', '.join(taken)}")
    print("=" * 60)
    print("[标签命中检查]")
    for r in tag_results:
        if r["verdict"].startswith("通道"):
            print(f"[{r['verdict']}] {r['tag']}：频道级标签不参与词频验证，人工确认即可")
            continue
        mark = {"命中": "命中", "警告": "警告", "未命中": "FAIL"}[r["verdict"]]
        detail = ", ".join(f"{t}×{c}" for t, c in zip(taken, r["per_chapter"]) if c)
        syn = f"（同义词: {', '.join(r['terms'][1:])}）" if len(r["terms"]) > 1 else ""
        print(f"[{mark}] {r['tag']}: 合计 {r['total']} 次 {detail} {syn}")
    print("-" * 60)
    print(f"[正文高频词 Top {top_n} · 2字]")
    print("  " + " ".join(f"{w}({c})" for w, c in top_bigrams))
    print(f"[正文高频词 Top {top_n} · 3字]")
    print("  " + " ".join(f"{w}({c})" for w, c in top_trigrams))
    if tag_hits_in_top:
        print("-" * 60)
        print("[提示] 以下弱命中标签与正文高频词相关（可人工确认语义契合）:")
        for tag, words in tag_hits_in_top:
            print(f"  {tag} ←→ {', '.join(words[:5])}")
    print("=" * 60)
    missing = [r["tag"] for r in tag_results if r["verdict"] == "未命中"]
    if not missing:
        print("结果: 全部标签命中（或警告级弱命中，建议人工确认）。")
        return 0
    print(f"结果: 未命中标签 {missing} —— 按 11-market-fit 标签策略，"
          f"标签必须与前 3 章正文一致；请确认标签或补正文，或用 --extra 补充同义词。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
