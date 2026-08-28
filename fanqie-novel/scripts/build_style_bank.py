#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_style_bank.py — 从热门小说语料提炼「场景范文银行」喂养风格锚点（RAG 供给侧）

定位：风格锚点银行（book-config §九.6）存的是「改前/改后」修正对；本脚本建的是
**正向范文库**——从热门小说正文里按文笔信号自动筛选高质量段落，按场景类型归类，
供 build_context_pack §6b 按本章大纲检索注入（few-shot 对文笔的提升远大于加规则）。

语料来源（二选一，可混用）：
  1. 共享热书语料库（推荐）：FANQIE_HOT_DIR（默认仓库内 corpus/fanqie-hot）下的
     <书名>/<书名>.json 与切片 json，或 <书名>/*.md|*.txt
     —— 补充语料：`python scripts/crawl_fanqie.py --rank --books 8 --md`
     （默认即落 FANQIE_HOT_DIR；禁止抓进 novel/ 等书工作区）
  2. 作者自行放置授权/自购文本到上述目录。

筛选信号（对齐 SKILL 文笔基准）：对话占比、动作/身体词密度、短句节奏、具体数字、
禁词/AI 高频词惩罚。段落块按分计分，每场景取 Top-N（默认 10），单段 ≤220 字。

场景分类启发式：对峙冲突 / 打脸兑现 / 交易谈判 / 情绪高光 / 日常烟火 / 战斗动作 / 悬念钩子(章末段)。

用法:
    python scripts/build_style_bank.py --out novel/style-bank.json
    python scripts/build_style_bank.py --per-scene 12 --min-score 5

版权约束：仅提取 ≤220 字短段做风格参照（few-shot 用途），保留来源书名/章文件溯源；
请优先使用自有权利或允许采析的文本。
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

FORBIDDEN = ["仿佛", "似乎", "宛如", "宛若", "不禁", "忍不住", "莫名",
             "嘴角勾起", "眼中闪过", "眸中闪过", "空气中弥漫", "时间仿佛静止"]
HIGHFREQ = ["忽然", "突然", "顿时", "瞬间", "竟然", "居然"]
BODY_WORDS = ["冷汗", "手心", "指尖", "指节", "喉结", "牙关", "拳头", "呼吸", "心跳",
              "后背", "后颈", "太阳穴", "额头", "膝盖", "嗓子", "眼眶", "手抖", "发紧", "攥紧"]

SCENE_RULES = [
    ("战斗动作", ["刀", "拳", "血", "冲", "砍", "砸", "踹", "枪", "挡", "躲"]),
    ("交易谈判", ["价", "条件", "成交", "合同", "签字", "分成", "买卖", "谈"]),
    ("打脸兑现", ["全场", "倒吸", "脸色", "认出", "身份", "愣住", "哑口", "看走眼"]),
    ("情绪高光", ["眼泪", "哭", "吼", "颤抖", "哽咽", "红着眼", "攥", "憋"]),
    ("日常烟火", ["吃", "摊", "灶", "菜", "茶", "街坊", "吆喝", "烟囱", "锅"]),
    ("悬念钩子", ["到底", "是谁", "为什么", "下一秒", "突然出现", "门开了", "手机响了"]),
    ("对峙冲突", ["你敢", "凭什么", "少来", "闭嘴", "冷笑", "盯着", "威胁", "警告"]),
]
DIALOGUE_MARK = re.compile(r"[「\"“]")

# 赛道规则（双层注入供给侧）：按书名+正文样本关键词计分归类；
# 与 build_context_pack.detect_book_track 共用（本书赛道取 book-config「类型：」行同函数判定）
TRACK_RULES = [
    ("系统流", ["系统", "面板", "签到", "任务", "奖励", "绑定", "属性", "经验", "提示音", "解锁"]),
    ("西幻奇幻", ["魔法", "巨龙", "精灵", "骑士", "帝国", "魔王", "法师", "异世界", "公爵", "教会", "炼金"]),
    ("仙侠修真", ["修仙", "灵气", "金丹", "元婴", "筑基", "宗门", "道友", "法宝", "灵石", "飞升", "真人"]),
    ("网游电竞", ["网游", "玩家", "副本", "公会", "电竞", "直播", "游戏", "BOSS", "装备栏"]),
    ("都市商战", ["公司", "总裁", "股市", "集团", "合同", "资本", "商战", "创业", "股权", "楼盘"]),
    ("官途职场", ["局长", "处长", "书记", "体制", "科室", "提拔", "组织部门", "省委", "官途"]),
    ("历史军事", ["皇帝", "朝廷", "将军", "大军", "陛下", "江山", "兵马", "王爷", "世子"]),
    ("灵异悬疑", ["诡异", "灵异", "恐怖", "诅咒", "怪谈", "侦探", "案件", "尸", "阴司", "闹鬼"]),
    ("女频言情", ["嫁", "夫君", "宠爱", "成婚", "闺房", "小姐", "嫡女", "庶女", "恋爱"]),
]
TRACK_MIN_HITS = 5

# 文风规则（调性维度，与场景 scene/赛道 track 正交）：
# 块级标注 min_hits=1；章纲窗口判定本章文风需求 min_hits=2
TONE_RULES = [
    ("幽默风", ["搞笑", "吐槽", "逗", "损", "贫嘴", "乐呵", "段子", "戏精", "离谱",
               "绝了", "无语", "尴尬", "嘿嘿", "哈哈", "笑喷", "整活", "沙雕",
               "欠揍", "插科打诨", "一本正经地胡说"]),
    ("热血风", ["热血", "燃", "怒吼", "咆哮", "沸腾", "血性", "拼杀", "战意",
               "嘶吼", "战意盎然", "宁死不退"]),
    ("温情风", ["温暖", "温柔", "轻声", "心疼", "守护", "陪伴", "柔软", "鼻酸",
               "眼眶热", "妥帖", "熨帖"]),
    ("悬疑风", ["不对劲", "阴冷", "窥视", "悄无声息", "寒意", "毛骨悚然", "蹊跷",
               "诡异", "暗处", "盯上", "细思极恐"]),
]
TONE_BLOCK_MIN_HITS = 1
TONE_QUOTA_PER_SCENE = 2  # 每场景每调性保底条数（文风格子防空机制）


def classify_tone(text: str, min_hits: int | None = None) -> str:
    """关键词计分判文风调性；无明确命中返回「通用」。"""
    if min_hits is None:
        min_hits = TONE_BLOCK_MIN_HITS
    best, hits = "通用", 0
    for name, kws in TONE_RULES:
        c = sum(text.count(kw) for kw in kws)
        if c > hits:
            best, hits = name, c
    return best if hits >= min_hits else "通用"


def classify_track(text: str, min_hits: int | None = None) -> str:
    """关键词计分判赛道；无明确命中返回「通用」。
    正文长样本用默认阈值 TRACK_MIN_HITS；book-config「类型：」等浓缩标签
    传 min_hits=1（单次命中即可信）。"""
    if min_hits is None:
        min_hits = TRACK_MIN_HITS
    best, hits = "通用", 0
    for name, kws in TRACK_RULES:
        c = sum(text.count(kw) for kw in kws)
        if c > hits:
            best, hits = name, c
    return best if hits >= min_hits else "通用"


def default_book() -> Path:
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand
    return ROOT / "novel"


def iter_corpus_files(corpus: Path):
    for p in sorted(corpus.rglob("*")):
        if p.suffix.lower() in (".md", ".txt"):
            yield p


def iter_json_chapters(corpus: Path):
    for p in sorted(corpus.rglob("*.json")):
        if p.name == "style-bank.json":
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        chs = data.get("chapters") or []
        title = data.get("book_name") or p.parent.name
        for i, ch in enumerate(chs):
            body = ch.get("content") or ch.get("body") or ""
            # 剥离章节标题行（防泄漏进范文段落）
            body = "\n".join(ln for ln in body.splitlines() if not ln.strip().startswith("#"))
            if body.strip():
                yield f"{title}·{ch.get('title', i + 1)}", body


def paragraphs(text: str):
    return [ln.strip() for ln in text.splitlines() if ln.strip()]


def blocks(text: str, size=(3, 8)):
    """段落聚成 3-8 段的块；空行多时提前断块。"""
    ps = paragraphs(text)
    out, cur = [], []
    for p in ps:
        cur.append(p)
        if len(cur) >= size[1] or (len(cur) >= size[0] and len("".join(cur)) > 260):
            out.append(cur)
            cur = []
    if len(cur) >= size[0]:
        out.append(cur)
    return out


def classify(blk_text: str, is_tail: bool) -> str:
    if is_tail:
        return "悬念钩子"
    best, hits = "日常烟火", -1
    for name, kws in SCENE_RULES:
        c = sum(1 for kw in kws if kw in blk_text)
        if c > hits:
            best, hits = name, c
    return best if hits > 0 else "日常烟火"


def score_block(blk_paras):
    text = "\n".join(blk_paras)
    han = max(len(re.findall(r"[\u4e00-\u9fff]", text)), 1)
    dlg_lines = sum(1 for p in blk_paras if DIALOGUE_MARK.search(p))
    dlg_ratio = dlg_lines / len(blk_paras)

    s = 0.0
    # 对话占比（目标带 25%-60%）
    s += 3 * (1 - min(abs(dlg_ratio - 0.42) / 0.42, 1))
    # 身体词密度
    body = sum(text.count(w) for w in BODY_WORDS)
    s += min(body / han * 1000, 6)          # 每‰记 1 分封顶 6
    # 具体数字（市井质感）
    s += min(len(re.findall(r"\d+(?:\.\d+)?[元万块个天点成]", text)), 4)
    # 短句节奏：≤9 字句占比
    sents = [x for x in re.split(r"[。！？]", re.sub(r"\n", "", text)) if x.strip()]
    if sents:
        short = sum(1 for x in sents if len(re.sub(r"[^\u4e00-\u9fff]", "", x)) <= 9)
        ratio = short / len(sents)
        s += 2 * (1 - min(abs(ratio - 0.35) / 0.35, 1))
    # 惩罚
    s -= 4 * sum(text.count(w) for w in FORBIDDEN)
    s -= 1.5 * sum(text.count(w) for w in HIGHFREQ)
    # 长度适中性
    if not (80 <= han <= 420):
        s -= 2
    return round(s, 2), {"dlg": round(dlg_ratio, 2), "body_permille": round(body / han * 1000, 1)}


def excerpt_of(blk_paras, limit=220):
    text = "\n".join(blk_paras).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def main() -> int:
    ap = argparse.ArgumentParser(description="从热门语料提炼场景范文银行")
    ap.add_argument("--corpus", default=None,
                    help="语料目录（默认 FANQIE_HOT_DIR，否则仓库内 corpus/fanqie-hot；书工作区不放语料）")
    ap.add_argument("--out", default=None, help="输出 JSON（默认 novel/style-bank.json）")
    ap.add_argument("--per-scene", type=int, default=10, help="每场景保留条数")
    ap.add_argument("--min-score", type=float, default=4.0, help="入池最低分")
    args = ap.parse_args()

    book = default_book()
    from corpus_path import default_hot_dir
    corpus = Path(args.corpus) if args.corpus else Path(default_hot_dir())
    out_path = Path(args.out) if args.out else book / "style-bank.json"

    if not corpus.exists():
        print(f"语料目录不存在: {corpus}")
        print("先抓取: python scripts/crawl_fanqie.py --rank --books 8 --md"
              + "（默认落 FANQIE_HOT_DIR / corpus/fanqie-hot）")
        return 2

    pool = defaultdict(list)
    n_files = 0
    seen_hash = set()
    book_samples = defaultdict(str)

    def sample_book(name: str, text: str):
        if len(book_samples[name]) < 12000:
            book_samples[name] += text[:2000]

    for src, text in list(iter_json_chapters(corpus)):
        n_files += 1
        sample_book(src.split("·")[0], text)
        blks = blocks(text)
        for bi, blk in enumerate(blks):
            is_tail = bi == len(blks) - 1
            sc, signals = score_block(blk)
            if sc < args.min_score:
                continue
            key = hash("".join(blk)[:120])
            if key in seen_hash:
                continue
            seen_hash.add(key)
            scene = classify("\n".join(blk), is_tail and len(blks) >= 2)
            pool[scene].append({
                "source": src, "score": sc,
                "excerpt": excerpt_of(blk),
                "tone": classify_tone("\n".join(blk)), **signals,
            })
    for p in iter_corpus_files(corpus):
        n_files += 1
        rel_book = p.parent.name
        raw = p.read_text(encoding="utf-8", errors="replace")
        raw = "\n".join(ln for ln in raw.splitlines() if not ln.strip().startswith("#"))
        sample_book(rel_book, raw)
        blks = blocks(raw)
        for bi, blk in enumerate(blks):
            is_tail = bi == len(blks) - 1
            sc, signals = score_block(blk)
            if sc < args.min_score:
                continue
            key = hash("".join(blk)[:120])
            if key in seen_hash:
                continue
            seen_hash.add(key)
            scene = classify("\n".join(blk), is_tail and len(blks) >= 2)
            pool[scene].append({
                "source": f"{rel_book}/{p.stem}", "score": sc,
                "excerpt": excerpt_of(blk),
                "tone": classify_tone("\n".join(blk)), **signals,
            })

    book_tracks = {name: classify_track(f"{name}\n{sample}")
                   for name, sample in book_samples.items()}

    bank = {"_comment": "场景范文银行（build_style_bank.py 产出）；context-pack §6b 分层注入："
                        "文风范文（本章调性，如幽默风）> 同赛道范文（相似类型语法）> 通用范文（跨赛道高分段）。",
            "generated_by": "scripts/build_style_bank.py",
            "corpus_dir": str(corpus),
            "book_tracks": book_tracks,
            "scenes": {}}
    total = 0
    tone_stat = defaultdict(int)
    TONE_NAMES = [name for name, _ in TONE_RULES]
    for scene in sorted(pool):
        rows_all = sorted(pool[scene], key=lambda r: (-r["score"], r["source"]))
        picked = rows_all[:args.per_scene]

        # 文风保底配额：每个调性在每场景 ≥2 条——防「按分取 Top」把调性段
        # 全部挤出银行（语料越大通用段越多，幽默/悬疑等格子反而越薄）。
        # 补位方式：用 picked 中分数最低的通用段换入该调性最高分候补。
        for tone in TONE_NAMES:
            have = sum(1 for r in picked if r.get("tone") == tone)
            need = TONE_QUOTA_PER_SCENE - have
            if need <= 0:
                continue
            cand = [r for r in rows_all[args.per_scene:] if r.get("tone") == tone][:need]
            for c in cand:
                swap_idx = next((i for i, r in enumerate(picked)
                                 if r.get("tone", "通用") == "通用"), None)
                if swap_idx is None:
                    break
                picked[swap_idx] = c

        for r in picked:
            r["track"] = book_tracks.get(r["source"].split("·")[0].split("/")[0], "通用")
            tone_stat[r.get("tone", "通用")] += 1
        bank["scenes"][scene] = picked
        total += len(picked)

    out_path.write_text(json.dumps(bank, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 64)
    print(f"风格范文银行 · 语料 {n_files} 个文件 → {total} 条范文 → {out_path}")
    track_stat = defaultdict(int)
    for t in book_tracks.values():
        track_stat[t] += 1
    print("赛道分布: " + "、".join(f"{k}×{v}" for k, v in
                                   sorted(track_stat.items(), key=lambda x: -x[1])))
    print("文风分布: " + "、".join(f"{k}×{v}" for k, v in
                                   sorted(tone_stat.items(), key=lambda x: -x[1])))
    print("=" * 64)
    if total == 0:
        print("⚠ 未筛出范文：语料为空或分数不足（--min-score 调低试试）")
        return 0
    for scene in bank["scenes"]:
        rows = bank["scenes"][scene]
        top = rows[0]
        print(f"  {scene:<8} ×{len(rows):<3} 最高分 {top['score']}  ← {top['source']}")
    print("-" * 64)
    print("注入方式：build_context_pack §6b 分层检索注入（文风>同赛道>通用）；novelist 写前读包即得范文。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
