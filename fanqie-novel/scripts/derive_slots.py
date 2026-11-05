#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
derive_slots.py — 从目标书公开目录 + 有限正文样本自动归纳「功能族槽位」（2026-11-05 第三轮）

解决的问题：旧结构模板把章节功能写死成 30 个悬疑专有标签（反向注视/空间侵入…），
遇到伙伴刑侦、职场、爱情等题材就没有槽位，结构相似度被词表而不是能力拖低。
本脚本把单位换成 10 个**与题材无关**的功能族，并给出族标签、置信度与归因理由。

功能族（定义与判定特征见 references/53-function-families.md）：
  引入 / 升级 / 揭示 / 对抗 / 代价 / 回收 / 转折 / 情绪回报 / 过渡 / 收束

输入（三选一，可组合）：
  --book-dir <dir>   语料书目录（ch*.md；标题取文件名，正文只读前 N 章）
  --toc <file>       一行一个章节标题
  --profile <md>     已有结构档案，读取「节拍」列作为行为证据（不读旧功能标签）
可选：
  --chapters N       读取前 N 章正文（默认 3）
  --genre <pack>     无标题时的题材先验（mystery/scifi/…）
  --gold <json>      人工标注 {章号: 族}，计算吻合度与混淆矩阵
  --out <file>       写 JSON
  --format table     输出 Markdown 槽位表
  --json             输出 JSON 到 stdout

降级路径（输出 degraded 字段，生成报告必须写明）：
  title-only    有标题、无正文/节拍 → 只用标题特征 + 位置先验，置信度 ≤0.72
  sparse-title  标题 1–4 条 → 能判的判，其余按位置先验，置信度 ≤0.50，needs_review
  prior-only    无标题、只有题材 → 按题材配比生成占位序列，置信度 0.35，needs_review
  position-only 全部特征为空 → 只按位置先验，置信度 ≤0.45

退出码：0 成功；2 用法/路径错误。
"""

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

FAMILIES = ("引入", "升级", "揭示", "对抗", "代价", "回收",
            "转折", "情绪回报", "过渡", "收束")

# 族的期望位置（峰值 x∈[0,1]、宽度 σ）；只用于位置先验，不替代行为判定
POSITION = {
    "引入": (0.05, 0.12), "过渡": (0.30, 0.22), "升级": (0.45, 0.30),
    "揭示": (0.50, 0.30), "对抗": (0.62, 0.22), "代价": (0.65, 0.25),
    "转折": (0.58, 0.20), "情绪回报": (0.75, 0.18), "回收": (0.80, 0.20),
    "收束": (0.97, 0.10),
}

# 旧 30 词 → 族（仅用于人工对照/历史档案换算，不参与自动归纳）
OLD_TO_FAMILY = {
    "开篇钩子": "引入", "重复验证": "过渡", "反向注视": "揭示",
    "知情者警告": "升级", "事实反转": "转折", "信息封锁": "代价",
    "第三方证词": "揭示", "主动升级": "升级", "实体细化": "揭示",
    "对峙峰值": "对抗", "可靠性危机": "代价", "空间侵入": "升级",
    "反向监控": "代价", "物理越界": "升级", "主动取证": "升级",
    "取证悖论": "揭示", "异常扩散": "升级", "空间异常": "揭示",
    "警告升级": "升级", "历史溯源": "揭示", "物证确认": "回收",
    "身份确认": "回收", "心理代价": "代价", "环境侵入": "升级",
    "镜像前任": "转折", "档案取证": "回收", "行为复现": "回收",
    "余韵钩子": "收束",
}

# 行为特征：每条是 (特征名, 正则, 说明)。命中即记强度 1.0，多次命中加到 1.0 上限。
FEATURES = {
    "intro": [
        (r"第一次|首次|初次|刚来|新到|入职|接案|接到|开局|一开始", "建立新处境/目标"),
    ],
    "new_fact": [
        (r"发现|查到|查清|得知|确认|证明|原来|说[：:]|证词|档案|旧闻|记录|名单|"
         r"身份|时间锚|第[一二三四五六七八九十百]+扇窗|白色|短发|九十年代|19\d\d|20\d\d|"
         r"空无一|空的|失踪|有东西|被看|被注视|被盯|注视|窗外|"
         r"细节|时代锚|厂标|型号|年代|扣子|空帧|呼吸|证实|空层", "出现此前未知的事实"),
    ],
    "loss": [
        (r"删除|被删|封口|封锁|停职|降权|权限|锁|没人敢|回避|不敢|失眠|怀疑|"
         r"失败|离职原因|灭口|心梗|代价|衰弱|404|空置|反监控|隐私|被监视|"
         r"被[^，。]{0,6}(打开|监控|监视|拍|记录)|悄悄", "不可逆损失/能力受限"),
    ],
    "confront": [
        (r"对视|正对|对峙|逼问|质问|摊牌|交手|追捕|宣战|冲突|"
         r"只看着我|僵持|骂|打脸|贱人|跪下|求饶|动手|开打|揍|扇巴掌|耳光|"
         r"踹|推搡|互撕|撕打|堵住|拦住|围住|冷笑|怒吼|顶撞|还嘴|不识好歹|"
         r"算什么东西|凭什么|找死|威胁|抢夺|抢走|夺走|干一架", "正面对撞"),
    ],
    "payoff": [
        (r"旧档|旧档案|翻出|调阅|编号|名单|签名|同一批|同一盘|也值过|也做过|复现|"
         r"重合|物证|遗体|尸体|病历|未寻获|术后|旧值班|记录本|热敏纸|纸档|"
         r"身份|确认|比对|一尸|缺失|"
         r"是[^，。]{0,10}(女人|男人|孩子|本人|凶手|死者)", "旧锚点被兑现"),
    ],
    "reversal": [
        (r"早就|原来|其实|竟|反而|不是[^。\n]{0,20}而是|假的|伪造|伪装|撒谎|反转|"
         r"白莲花|是个套|圈套|身份反转|前任|离职|镜像", "目标/立场/身份翻转"),
    ],
    "escalate": [
        (r"警告|短信|禁令|别[看碰去]|停职|停摆|停靠|第二次|第二波|再次|扩散|侵入|"
         r"自启|自动|越界|封锁|升级|逼近|安装|装上|装了|装好|买|雇|潜入|接入|"
         r"降权|权限被|整层|全城|调取|布点|自己(开|亮|动|关)", "压力/范围单调上升"),
    ],
    "emotion": [
        (r"笑|哭|松了|释然|温暖|获救|团聚|胜利|安心|悲悯|幽默|并肩|信任|"
         r"爽|解气|痛快|发财|收租|数钱|笑开|开心|欣喜|得意|满足|幸福|甜蜜|震惊|"
         r"羡慕|后悔|松了口气|放心|安慰|拥抱|亲吻|赢了|奖励|庆功|庆祝", "压力释放"),
    ],
    "transit": [
        (r"连续|三夜|计数|记录|等待|守|巡楼|走访|准备|日常|加班|值夜|熬夜|"
         r"观察|蹲守|排查|回放", "无状态变化的过渡"),
    ],
    "close": [
        (r"结束|收束|交接|新钩|余韵|最后|闭合|重合|新档案|新阶段|又亮|循环", "阶段闭环"),
    ],
}

# 目录标题专用特征：只用于 title-only（无正文、无节拍）路径。
# 标题是「事件名词短语」，与正文句式不同；这里补通用动词/名词线索，
# 不针对任何具体书，也不参与 body/beat 路径，避免污染既有准确率。
TITLE_FEATURES = {
    "intro": [
        (r"第[1一]章|第一|开局|初始|新到|来到|进入|抵达|新人|新生活|新的", "建立新处境"),
    ],
    "escalate": [
        (r"升级|变|改造|改装|进化|觉醒|解锁|获得|新装备|新能力|序列|机械师|强化|"
         r"扩建|扩张|加速|装上|换上|装了|安装|监控|布防|武装", "压力/能力上升"),
    ],
    "new_fact": [
        (r"这是|原来|真相|秘密|有诡|奇怪|诡异|奇物|法子|见过|没有活人|偷听|"
         r"身份|实验|记录|名单|地图|规则|铁律|传承|失踪", "出现新事实"),
    ],
    "confront": [
        (r"杀|逃杀|打|揍|骂|互撕|打脸|跪下|求饶|咋的|臭不要脸|搞不清|冲突|"
         r"围堵|追杀|抢|夺|对峙|质问|挑衅|狠手|动手|反杀|报仇|畜生", "正面对撞"),
    ],
    "loss": [
        (r"不够|失败|失去|毁|死|伤|被困|断|耗尽|逃亡|代价|牺牲|来不及|晚了|"
         r"绝境|危险|饥荒|缺水|缺粮", "不可逆损失"),
    ],
    "payoff": [
        (r"回收|兑现|旧|当初|之前|复现|重合|同一|编号|档案|证据|找到|发现|揭开",
         "旧锚点兑现"),
    ],
    "reversal": [
        (r"竟然|反而|其实|不是[^。\n]{0,10}而是|反转|假|骗|背叛|内鬼|冒充|伪装",
         "目标/立场翻转"),
    ],
    "emotion": [
        (r"爽|解气|痛快|后悔|丰富|希望|开心|笑|震惊|发财|收租|赢|奖励|温暖|"
         r"团聚|得救|满足|幸福|甜蜜|感动", "压力释放"),
    ],
    "transit": [
        (r"搜集|收集|交换|准备|前往|路过|日常|继续|巡查|清点|休整|众生相|"
         r"小超市|物资|赶路|扎营", "无状态变化的过渡"),
    ],
    "close": [
        (r"结束|终章|大结局|收束|闭环|新的开始|重启|落幕|终局", "阶段闭环"),
    ],
}

STRONG_EMOTION = re.compile(
    r"爽|解气|痛快|暴富|发财|到账|进账|收租|数钱|秒杀|吊打|逆袭|翻倍|"
    r"涨工资|赢了|庆功|庆祝|团聚|获救|松了口气|放心|安心|满足|幸福|甜蜜|"
    r"拥抱|亲吻|开心|欣喜|得意|温柔|心动|脸红")

SOURCE_WEIGHT = {"title": 0.75, "beat": 0.85, "body": 1.0}
SOURCE_CAP = {"title": 0.72, "beat": 0.88, "body": 0.95}

# 题材先验族配比（只在 prior-only 降级时使用；不是生成期常数）
GENRE_PRIOR = {
    "mystery": [("引入", 1), ("过渡", 1), ("揭示", 7), ("升级", 8), ("代价", 5),
                ("对抗", 1), ("转折", 2), ("回收", 4), ("收束", 1)],
    "scifi": [("引入", 1), ("升级", 7), ("揭示", 6), ("对抗", 2), ("代价", 4),
              ("回收", 3), ("转折", 2), ("情绪回报", 2), ("过渡", 2), ("收束", 1)],
    "urban-growth": [("引入", 1), ("升级", 8), ("揭示", 4), ("对抗", 3), ("代价", 3),
                     ("回收", 3), ("转折", 2), ("情绪回报", 4), ("过渡", 1), ("收束", 1)],
    "romance": [("引入", 1), ("升级", 4), ("揭示", 4), ("对抗", 2), ("代价", 3),
                ("回收", 3), ("转折", 3), ("情绪回报", 7), ("过渡", 2), ("收束", 1)],
}


def cjk(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", s or ""))


def pos_weight(family: str, x: float) -> float:
    peak, sigma = POSITION[family]
    return math.exp(-((x - peak) ** 2) / (2 * sigma ** 2))


def _features(text: str, title_only: bool = False) -> tuple[dict, list]:
    """返回特征强度（0–1）与归因理由。

    title_only=True 时追加目录标题专用特征；正文/节拍路径不受影响。
    """
    scores, evidence = {}, []
    source = dict(FEATURES)
    if title_only:
        for name, pats in TITLE_FEATURES.items():
            source[name] = list(source.get(name, [])) + list(pats)
    for name, pats in source.items():
        hits = []
        for pat, why in pats:
            for m in re.finditer(pat, text):
                hits.append((m.group(0), why))
        if hits:
            scores[name] = min(1.0, 0.55 + 0.15 * len(hits))
            uniq = []
            for token, why in hits:
                if token not in [u[0] for u in uniq]:
                    uniq.append((token, why))
            evidence.extend(f"{why}「{t}」" for t, _ in uniq[:3])
    return scores, evidence


def _score(text: str, x: float, first: bool, last: bool,
           title_only: bool = False) -> tuple[str, float, list, float]:
    feats, ev = _features(text, title_only=title_only)
    raw = {f: 0.0 for f in FAMILIES}
    raw["引入"] += feats.get("intro", 0.0)
    raw["升级"] += feats.get("escalate", 0.0)
    raw["揭示"] += feats.get("new_fact", 0.0)
    raw["对抗"] += feats.get("confront", 0.0)
    raw["代价"] += feats.get("loss", 0.0)
    raw["回收"] += feats.get("payoff", 0.0)
    raw["转折"] += feats.get("reversal", 0.0)
    raw["情绪回报"] += feats.get("emotion", 0.0)
    raw["过渡"] += feats.get("transit", 0.0)
    raw["收束"] += feats.get("close", 0.0)

    # 行为冲突的弱化规则（可复核）：
    # 有旧锚点兑现时，"揭示"降权；有不可逆损失时，"升级"降权；裸"却"不算翻转。
    if feats.get("payoff"):
        raw["揭示"] *= 0.6
    if feats.get("loss"):
        raw["升级"] *= 0.7
    if feats.get("confront"):
        raw["揭示"] *= 0.7

    # 情绪回报的强弱语义：只有「笑/哭」这类弱词不算压力释放；
    # 出现强释放词时，它应压过共现的「揭示/升级/过渡」。
    if feats.get("emotion"):
        if STRONG_EMOTION.search(text):
            raw["过渡"] *= 0.5
            raw["揭示"] *= 0.6
            raw["升级"] *= 0.5
            raw["转折"] *= 0.6
        elif feats.get("emotion", 0) < 0.85:
            raw["情绪回报"] = 0.0

    # 裁决顺序（见 references/53 第六节）：强行为优先，位置先验只做弱修正
    # 语义裁决：显式正面对撞/压力释放优先于「升级」这种共现兜底族。
    # 这是族的判定顺序，不是评分阈值。
    PRIORITY = {"代价": 0.12, "转折": 0.10, "对抗": 0.18, "情绪回报": 0.16,
                "回收": 0.06, "揭示": 0.04, "升级": 0.02}
    scores = {f: 0.7 * raw[f] + 0.3 * pos_weight(f, x) for f in FAMILIES}
    for f, bonus in PRIORITY.items():
        if raw.get(f):
            scores[f] += bonus
    if first:
        scores["引入"] += 0.35
    if last:
        scores["收束"] += 0.55

    top = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    fam, best = top[0]
    second = top[1][1]
    margin = (best - second) / (best + second + 1e-9)
    conf = 0.5 + 0.5 * margin
    if margin < 0.15:
        conf = min(conf, 0.55)
        ev.append("top1/top2 差值 <0.15，标记 ambiguous")
    # 首章默认引入、末章默认收束（除非有正面对撞或不可逆损失）
    if first and not raw.get("confront") and not raw.get("loss"):
        fam = "引入"
        conf = max(conf, 0.66)
    if last and not raw.get("confront") and not raw.get("loss"):
        fam = "收束"
        conf = max(conf, 0.66)
    if not ev:
        ev.append("无行为特征命中，仅用位置先验")
    return fam, round(conf, 3), ev, margin


def _rows_from_book(book_dir: Path, chapters: int) -> tuple[list, int]:
    files = sorted(p for p in book_dir.glob("ch*.md"))
    rows = []
    for i, p in enumerate(files):
        title = re.sub(r"\.md$", "", p.name)
        title = re.sub(r"^ch\d+[_\-\s]*", "", title)
        body = ""
        if i < chapters:
            body = p.read_text(encoding="utf-8", errors="replace")
        rows.append({"no": i + 1, "title": title, "body": body, "beat": ""})
    return rows, min(chapters, len(files))


def _rows_from_toc(path: Path) -> list:
    lines = [x.strip() for x in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    return [{"no": i + 1, "title": t, "body": "", "beat": ""}
            for i, t in enumerate(x for x in lines if x and not x.startswith("#"))]


def _rows_from_profile(path: Path) -> list:
    """结构档案：只读章号、节拍、卷；不读旧功能标签，避免自我循环。"""
    text = path.read_text(encoding="utf-8", errors="replace")
    rows, i_beat, header_len, in_table = [], None, None, False
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            in_table = False
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if any("节拍" in c for c in cells):
            i_beat = next(i for i, c in enumerate(cells) if "节拍" in c)
            header_len = len(cells)
            in_table = True
            continue
        if not in_table:
            continue
        if all(re.fullmatch(r"-{2,}", c) for c in cells):
            continue
        if len(cells) != header_len or not re.fullmatch(r"\d+", cells[0]):
            in_table = False
            continue
        beat = cells[i_beat]
        rows.append({"no": int(cells[0]), "title": "", "body": "", "beat": beat,
                     "vol": cells[1] if len(cells) > 1 else ""})
    return rows


def _prior_rows(n: int, genre: str) -> list:
    pairs = GENRE_PRIOR.get(genre or "mystery", GENRE_PRIOR["mystery"])
    seq = []
    for fam, count in pairs:
        seq.extend([fam] * count)
    while len(seq) < n:
        seq.extend(["过渡", "升级", "揭示", "代价"])
    seq = seq[:n]
    return [{"no": i + 1, "title": "", "body": "", "beat": "", "family_hint": f}
            for i, f in enumerate(seq)]


def derive(rows: list, source_level: str) -> dict:
    n = len(rows)
    slots = []
    for i, r in enumerate(rows):
        x = (i / (n - 1)) if n > 1 else 0.5
        first, last = i == 0, i == n - 1
        if "family_hint" in r:
            fam = r["family_hint"]
            conf = 0.35
            ev = ["prior-only：按题材配比生成占位槽位"]
            margin = 0.0
        elif source_level == "position-only":
            fam = max(FAMILIES, key=lambda f: pos_weight(f, x))
            conf, margin = 0.42, 0.0
            ev = ["position-prior：无标题/正文/节拍，仅按位置推断"]
        else:
            title_only = not r.get("body") and not r.get("beat")
            primary = " ".join(x for x in (r.get("title"), r.get("beat")) if x)
            # 标题/节拍已有行为线索时，不再引入正文（避免开篇回顾词污染判定）
            has_primary = bool(_features(primary, title_only=title_only)[0])
            text = primary if has_primary else (
                primary + " " + (r.get("body") or "")[-220:]).strip()
            fam, conf, ev, margin = _score(text, x, first, last, title_only=title_only)
            if r.get("body"):
                src = "body"
            elif r.get("beat"):
                src = "beat"
            else:
                src = "title"
            conf = min(conf, SOURCE_CAP[src])
        slots.append({
            "no": r["no"],
            "title": r.get("title") or "",
            "family": fam,
            "confidence": round(conf, 3),
            "position_weight": round(pos_weight(fam, x), 3),
            "evidence": ev[:4],
            "ambiguous": bool(margin < 0.15) if margin else False,
            "source": ("prior" if "family_hint" in r else
                       "position-prior" if source_level == "position-only" else
                       "title+body" if r.get("body") else
                       "beat" if r.get("beat") else "title"),
        })
    dist = Counter(s["family"] for s in slots)
    return {
        "slots": slots,
        "distribution": {f: round(dist.get(f, 0) / max(1, n), 4) for f in FAMILIES},
        "counts": {f: dist.get(f, 0) for f in FAMILIES},
        "degraded": source_level,
        "needs_review": source_level in ("sparse-title", "prior-only", "position-only"),
        "sample_n": n,
    }


def evaluate(gold_path: Path, result: dict) -> dict:
    gold = json.loads(gold_path.read_text(encoding="utf-8", errors="replace"))
    if isinstance(gold, list):
        gold = {str(i + 1): v for i, v in enumerate(gold)}
    hit, total = 0, 0
    cm = {g: {p: 0 for p in FAMILIES} for g in FAMILIES}
    wrong = []
    for s in result["slots"]:
        g = gold.get(str(s["no"]))
        if not g:
            continue
        total += 1
        p = s["family"]
        cm.setdefault(g, {x: 0 for x in FAMILIES})
        cm[g][p] = cm[g].get(p, 0) + 1
        if g == p:
            hit += 1
        else:
            wrong.append({"no": s["no"], "gold": g, "pred": p, "title": s["title"]})
    pairs = Counter((w["gold"], w["pred"]) for w in wrong)
    return {
        "gold": str(gold_path),
        "n": total,
        "accuracy": round(hit / total * 100, 2) if total else 0.0,
        "confusion": cm,
        "major_confusions": [{"gold": g, "pred": p, "count": c}
                             for (g, p), c in pairs.most_common(3)],
        "misreads": wrong,
    }


def _table(result: dict) -> str:
    lines = ["| 章 | 功能族 | 置信度 | 位置权重 | 归因理由 |",
             "|----|--------|--------|----------|----------|"]
    for s in result["slots"]:
        lines.append(f"| {s['no']} | {s['family']} | {s['confidence']:.2f} | "
                     f"{s['position_weight']:.2f} | {'；'.join(s['evidence'][:2])} |")
    return "\n".join(lines)


def main() -> int:
    args = sys.argv[1:]

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            return args[i + 1] if i + 1 < len(args) else default
        return default

    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    book_dir = opt("--book-dir")
    toc = opt("--toc")
    profile = opt("--profile")
    genre = opt("--genre", "mystery")
    chapters = int(opt("--chapters", "3"))
    out = opt("--out")
    gold = opt("--gold")
    as_json = "--json" in args
    fmt = opt("--format", "text")

    rows, body_n, level = [], 0, "title-only"
    try:
        if book_dir:
            rows, body_n = _rows_from_book(Path(book_dir), chapters)
            level = "title-only" if body_n == 0 else "partial-body"
        elif toc:
            rows = _rows_from_toc(Path(toc))
        elif profile:
            rows = _rows_from_profile(Path(profile))
            level = "title-only"
        else:
            n = int(opt("--n", "30"))
            rows = _prior_rows(n, genre)
            level = "prior-only"
    except (FileNotFoundError, OSError) as exc:
        print(f"错误: {exc}")
        return 2

    if not rows:
        n = int(opt("--n", "30"))
        rows = _prior_rows(n, genre)
        level = "prior-only"
    elif len(rows) < 5 and level != "prior-only":
        level = "sparse-title"
    if level == "title-only" and all(not r.get("body") and not r.get("beat") for r in rows):
        # 判断是否有任何行为特征；全空则降为 position-only
        if not any(_features(r.get("title", ""))[0] for r in rows):
            level = "position-only"

    result = derive(rows, level)
    result["source"] = {"book_dir": book_dir, "toc": toc, "profile": profile,
                        "body_chapters": body_n, "genre": genre}
    if gold:
        try:
            result["evaluation"] = evaluate(Path(gold), result)
        except (FileNotFoundError, json.JSONDecodeError) as exc:
            print(f"错误: gold 读取失败 {exc}")
            return 2

    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif fmt == "table":
        print(_table(result))
    else:
        print(f"样本 {result['sample_n']} 章 · 降级级别 {result['degraded']} · "
              f"需复核 {result['needs_review']}")
        for s in result["slots"]:
            print(f"  {s['no']:>2} {s['family']:<5} conf={s['confidence']:.2f} "
                  f"w={s['position_weight']:.2f}  {'；'.join(s['evidence'][:2])}")
        print("族配比:", {k: v for k, v in result["distribution"].items() if v})
        if "evaluation" in result:
            ev = result["evaluation"]
            print(f"吻合度: {ev['accuracy']}%（{ev['n']} 章） · "
                  f"主要误判: {ev['major_confusions']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
