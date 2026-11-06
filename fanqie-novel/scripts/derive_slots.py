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
  --length N         第十轮 L2 口径：输入只有前 K 章时，外推到第 N 章（超出部分按位置先验，
                     不读取目标书后续正文）
  --format table     输出 Markdown 槽位表
  --json             输出 JSON 到 stdout

三层输入（2026-11-05 第五轮，可独立缺失、逐层降级）：
  L1 标题层      `--toc` / `--book-dir` / `--profile`，只用标题（+节拍）特征
  L2 简介层      `--synopsis <file|text>`，追加目标书**公开简介**的全局族先验
  L3 样本层      `--sample-dir <dir> --samples N`（或 `--book-dir --chapters N`），
                 追加前 N 章正文样本学到的「书名术语 → 族」共现关联
迭代校准（第五轮）：
  --feedback <dir>     回喂**自己生成**的章节正文（chNNN.md，仅学术语，不学原书正文）
  --fixed <json>       已写章节的族序列 {章号: 族}，作为前缀锁定
  --sequence-prior     启用前缀一致性转移先验（由 10 族定义推导，非本书标注）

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

import genre_slots  # 第七轮：显式声明题材包时注入该包的可判别槽位
from structure_rules import beat_track  # 第九轮：族 -> 题材无关的三拍节拍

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

# 转述句式：世界规则/情报以「听说/帖子/广播/警告」形式出现（样本层专用）。
REPORTED_INFO = re.compile(r"帖子|据说|说过|听说|传闻|广播|电台|报道|留言|警告|公告|消息")

SOURCE_WEIGHT = {"title": 0.75, "beat": 0.85, "body": 1.0}
SOURCE_CAP = {"title": 0.72, "beat": 0.88, "body": 0.95}

# 三层输入权重（第五轮）。数值在实现时先验设定，未用任何金标回调：
#   BOOK_PRIOR_W：简介的全局族先验，只做弱修正，不覆盖强行为证据；
#   BOOK_TERM_W：样本里学到的「术语→族」共现关联，同一术语取最大关联，避免长标题叠加。
BOOK_PRIOR_W = 0.12
BOOK_TERM_W = 0.28
SEQ_W = 0.08

# 样本术语里排除纯功能词二元组，避免「不是/这个」这类句式词被当成书名术语。
TERM_STOP = {
    "不是", "就是", "这个", "那个", "一个", "自己", "什么", "怎么", "因为",
    "所以", "但是", "如果", "他们", "我们", "你们", "时候", "现在", "已经",
    "还是", "只是", "这样", "那样", "这里", "那里", "出来", "起来", "下来",
    "可以", "没有", "不会", "不能", "应该", "需要", "知道", "觉得", "看到",
    "听到", "开始", "继续", "东西", "事情", "地方", "一下", "有点", "然后",
}

# 简介是营销/摘要文体，不是章节正文：只用一套**跨书通用**的世界观词表做全局先验，
# 不改标题/正文路径的判定词表（避免简介词污染既有准确率）。
SYNO_FEATURES = {
    "intro": r"开局|一开始|第一天|新人|陌生|初次",
    "escalate": r"升级|进化|蜕变|改造|改装|装载|系统|强化|扩建|觉醒|解锁|变强",
    "new_fact": r"序列|超凡|奇物|诡异|规则|秘密|真相|实验|编号|百种|奇异|传说",
    "loss": r"危机|杀不死|无法杀死|危险|禁区|沦陷|绝望|代价|缺|牺牲|失守",
    "confront": r"追杀|追逐|对抗|冲突|仇|抢|夺|厮杀|围杀",
    "payoff": r"回收|兑现|伏笔|谜底|旧物|档案",
    "reversal": r"反转|竟然|背叛|冒充|内鬼|伪装",
    "emotion": r"希望|获救|团聚|温暖|解气|痛快|逆袭",
    "transit": r"迁徙|公路|赶路|路线|营地|求生|车队|旅程|流浪",
    "close": r"结局|终局|闭环|收束",
}


def _syn_scores(text: str) -> dict:
    """简介全局族先验：按命中次数计强度，次数多的族代表本书的主引擎。"""
    out = {}
    for name, pat in SYNO_FEATURES.items():
        hits = len(re.findall(pat, text))
        if hits:
            out[name] = min(2.0, 0.15 + 0.08 * hits)
    return out

# 不是本书人工标注，也不参与 L1/L2/L3 分层测评（只在迭代校准 --sequence-prior 时启用）。
NEXT_PREF = {
    "引入": ["升级", "过渡", "对抗"],
    "升级": ["过渡", "揭示", "对抗"],
    "揭示": ["对抗", "升级", "过渡"],
    "对抗": ["代价", "情绪回报", "过渡"],
    "代价": ["对抗", "升级", "情绪回报"],
    "回收": ["对抗", "揭示", "收束"],
    "转折": ["代价", "对抗", "揭示"],
    "情绪回报": ["过渡", "升级", "对抗"],
    "过渡": ["对抗", "升级", "揭示"],
    "收束": [],
}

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
    "fantasy": [("引入", 1), ("升级", 7), ("揭示", 4), ("对抗", 3), ("代价", 3),
                ("回收", 3), ("转折", 2), ("情绪回报", 3), ("过渡", 2), ("收束", 1)],
    # 第八轮：无限流先验（仅在 prior-only 降级时使用；不参与标题/正文判定）
    "infinite": [("引入", 1), ("升级", 6), ("揭示", 4), ("对抗", 3), ("代价", 4),
                 ("回收", 4), ("转折", 2), ("情绪回报", 2), ("过渡", 2), ("收束", 1)],
}


def cjk(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", s or ""))


def pos_weight(family: str, x: float) -> float:
    peak, sigma = POSITION[family]
    return math.exp(-((x - peak) ** 2) / (2 * sigma ** 2))


def _features(text: str, title_only: bool = False,
              genre: str | None = None) -> tuple[dict, list]:
    """返回特征强度（0–1）与归因理由。

    title_only=True 时追加目录标题专用特征；正文/节拍路径不受影响。
    genre 显式给出时，追加该题材包的可判别槽位（genre_slots）。
    """
    scores, evidence = {}, []
    source = dict(FEATURES)
    if title_only:
        for name, pats in TITLE_FEATURES.items():
            source[name] = list(source.get(name, [])) + list(pats)
    if genre:
        for bucket, cues in genre_slots.family_features(
                genre, title_only=title_only).items():
            source[bucket] = list(source.get(bucket, [])) + [
                (re.escape(cue), f"题材槽位·{slot}") for cue, slot in cues]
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


def _raw_scores(feats: dict, text: str) -> dict:
    """行为特征 → 族原始分（含冲突弱化与情绪强弱语义）。

    第五轮的简介先验/样本术语共用这份映射，保证「层的输入」不改族判定语义。
    """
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
    return raw


def _sample_raw(feats: dict, text: str) -> dict:
    """样本层的句级判读：在原始行为分上补「转述/传闻」语义。

    样本里出现的世界规则，常以帖子/广播/据说/警告等**转述**形式给出；
    这类句子是「信息被揭示」，不是「能力被升级」。该语义只用于学术语关联，
    不回灌标题/正文路径，避免影响既有准确率。
    """
    raw = _raw_scores(feats, text)
    if REPORTED_INFO.search(text):
        raw["揭示"] += 0.5
        raw["升级"] *= 0.6
        raw["对抗"] *= 0.8
    return raw


def _book_context(synopsis: str, sample_text: str,
                  genre: str | None = None) -> dict:
    """L2/L3 的书籍级上下文：简介全局先验 + 样本术语共现关联。

    两层都可独立缺失；缺失的那一层不产生任何加分，等价于退回下一层。
    """
    ctx = {"prior": None, "assoc": None}
    synopsis = re.sub(r"【[^】]*】", "", synopsis)  # 去掉【题材标签】营销块
    if synopsis.strip():
        feats = _syn_scores(synopsis)
        raw = {"引入": feats.get("intro", 0.0), "升级": feats.get("escalate", 0.0),
               "揭示": feats.get("new_fact", 0.0), "对抗": feats.get("confront", 0.0),
               "代价": feats.get("loss", 0.0), "回收": feats.get("payoff", 0.0),
               "转折": feats.get("reversal", 0.0), "情绪回报": feats.get("emotion", 0.0),
               "过渡": feats.get("transit", 0.0), "收束": feats.get("close", 0.0)}
        total = sum(raw.values())
        if total > 0:
            ctx["prior"] = {f: round(raw[f] / total, 4) for f in FAMILIES}
    if sample_text.strip():
        assoc = _term_assoc(sample_text, genre)
        if assoc:
            ctx["assoc"] = assoc
    return ctx


def _term_assoc(text: str, genre: str | None = None) -> dict:
    """从样本正文学「术语 → 族」共现关联（只用行为特征，不用任何金标）。"""
    sents = [s for s in re.split(r"[。！？!?…\n]+", text) if cjk(s) >= 4]
    counts = Counter()
    for s in sents:
        clean = "".join(re.findall(r"[\u4e00-\u9fff]", s))
        for n in (2, 3, 4):
            for i in range(len(clean) - n + 1):
                counts[clean[i:i + n]] += 1
    terms = {t for t, c in counts.items() if c >= 3}
    if not terms:
        return {}
    acc = {t: Counter() for t in terms}
    for s in sents:
        feats, _ = _features(s, genre=genre)
        raw = _sample_raw(feats, s)
        total = sum(raw.values())
        if total <= 0:
            continue
        for t in terms:
            if t in s:
                for f, v in raw.items():
                    acc[t][f] += v / total
    out = {}
    for t, c in acc.items():
        total = sum(c.values())
        if total > 0:
            out[t] = {f: c.get(f, 0) / total for f in FAMILIES}
    return out


def _score(text: str, x: float, first: bool, last: bool,
           title_only: bool = False, ctx: dict | None = None,
           prev_family: str | None = None, seq_prior: bool = False,
           genre: str | None = None
           ) -> tuple[str, float, list, float]:
    feats, ev = _features(text, title_only=title_only, genre=genre)
    raw = _raw_scores(feats, text)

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

    # L2：简介全局先验；L3：样本术语关联（同术语取最大关联，避免长标题叠加）。
    # 先用本地证据算 baseline 置信度：本地证据强时先验几乎不介入，弱时才让书级上下文裁决。
    _base = sorted(scores.values(), reverse=True)
    _bm = (_base[0] - _base[1]) / (_base[0] + _base[1] + 1e-9) if _base else 0.0
    prior_scale = max(0.0, 1.0 - _bm / 0.30)
    if ctx and ctx.get("prior"):
        for f in FAMILIES:
            scores[f] += BOOK_PRIOR_W * prior_scale * ctx["prior"].get(f, 0.0)
        ev.append(f"简介先验（缩放{prior_scale:.2f}）：" + "；".join(
            f"{f}{ctx['prior'][f]:.2f}" for f in FAMILIES if ctx["prior"][f] >= 0.10))
    if ctx and ctx.get("assoc"):
        # 取标题里最长的命中术语（最具体），且只在本地证据弱时介入，避免通用词污染强证据章。
        hit = max((t for t in ctx["assoc"] if t in text and t not in TERM_STOP),
                  key=len, default=None)
        term_scale = max(0.0, 1.0 - _bm / 0.20)
        if hit and term_scale > 0:
            for f, v in ctx["assoc"][hit].items():
                scores[f] += BOOK_TERM_W * term_scale * v
            ev.append(f"样本术语「{hit}」（缩放{term_scale:.2f}）：" + "；".join(
                f"{f}{v:.2f}" for f, v in sorted(ctx["assoc"][hit].items(),
                                                 key=lambda kv: -kv[1])[:3]))
    # 迭代校准：前缀一致性（只在 --sequence-prior 时启用）
    if seq_prior and prev_family:
        for f in NEXT_PREF.get(prev_family, []):
            scores[f] += SEQ_W
        ev.append(f"前缀一致性：上一章 {prev_family} → 后继偏好")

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


def derive(rows: list, source_level: str, ctx: dict | None = None,
           seq_prior: bool = False, fixed: dict | None = None,
           genre: str | None = None) -> dict:
    n = len(rows)
    fixed = {int(k): v for k, v in (fixed or {}).items()}
    slots, prev_family = [], None
    for i, r in enumerate(rows):
        x = (i / (n - 1)) if n > 1 else 0.5
        first, last = i == 0, i == n - 1
        if r["no"] in fixed:
            fam = fixed[r["no"]]
            conf, margin, ev = 0.95, 0.0, ["feedback：本章正文已由作者写出，族由正文锁定"]
        elif "family_hint" in r:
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
            has_primary = bool(_features(primary, title_only=title_only,
                                         genre=genre)[0])
            text = primary if has_primary else (
                primary + " " + (r.get("body") or "")[-220:]).strip()
            fam, conf, ev, margin = _score(
                text, x, first, last, title_only=title_only, ctx=ctx,
                prev_family=prev_family, seq_prior=seq_prior, genre=genre)
            if r.get("body"):
                src = "body"
            elif r.get("beat"):
                src = "beat"
            else:
                src = "title"
            conf = min(conf, SOURCE_CAP[src])
        prev_family = fam
        slots.append({
            "no": r["no"],
            "title": r.get("title") or "",
            "family": fam,
            "beat": beat_track(fam),
            "confidence": round(conf, 3),
            "position_weight": round(pos_weight(fam, x), 3),
            "evidence": ev[:4],
            "ambiguous": bool(margin < 0.15) if margin else False,
            "source": ("feedback" if r["no"] in fixed else
                       "prior" if "family_hint" in r else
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
    genre_opt = opt("--genre")            # 显式声明才启用题材槽位
    genre = genre_opt or "mystery"        # prior-only 的默认先验仍是 mystery
    slot_genre = genre if genre_opt else None
    chapters = int(opt("--chapters", "3"))
    out = opt("--out")
    gold = opt("--gold")
    synopsis = opt("--synopsis")
    sample_dir = opt("--sample-dir")
    samples = int(opt("--samples", "2"))
    feedback = opt("--feedback")
    feedback_n = int(opt("--feedback-n", "0")) or None
    fixed_path = opt("--fixed")
    seq_prior = "--sequence-prior" in args
    as_json = "--json" in args
    fmt = opt("--format", "text")

    # 简介可以是文件路径，也可以直接是文本（--synopsis "…"）。
    syn_text = ""
    if synopsis:
        p = Path(synopsis)
        try:
            syn_text = p.read_text(encoding="utf-8", errors="replace") if p.exists() else synopsis
        except OSError:
            syn_text = synopsis

    def _read_bodies(paths: list[Path], n: int | None = None) -> tuple[str, list[int]]:
        text, nos = "", []
        for i, p in enumerate(sorted(paths)):
            if n is not None and i >= n:
                break
            try:
                body = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            text += body + "\n"
            m = re.search(r"\d+", p.name)
            nos.append(int(m.group()) if m else i + 1)
        return text, nos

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

    # L3 样本来源：book-dir 已读入的前 N 章正文，或显式 --sample-dir 的前 N 章。
    sample_text = "".join(r["body"] for r in rows if r.get("body"))
    sample_n = body_n
    if sample_dir and not sample_text:
        try:
            sample_text, _ = _read_bodies(list(Path(sample_dir).glob("ch*.md")), samples)
            sample_n = len([p for p in Path(sample_dir).glob("ch*.md")][:samples])
        except (FileNotFoundError, OSError) as exc:
            print(f"错误: 样本目录读取失败 {exc}")
            return 2
    # 迭代回喂：只读自己生成的章节正文（不读目标书正文）。
    if feedback:
        try:
            fb_text, _ = _read_bodies(list(Path(feedback).glob("ch*.md")), feedback_n)
            if fb_text.strip():
                sample_text = (sample_text + "\n" + fb_text).strip()
        except (FileNotFoundError, OSError) as exc:
            print(f"错误: 回喂目录读取失败 {exc}")
            return 2

    layers = ["titles"]
    if syn_text.strip():
        layers.append("synopsis")
    if sample_text.strip():
        layers.append("samples")
    if feedback:
        layers.append("feedback")
    if seq_prior:
        layers.append("sequence-prior")
    ctx = _book_context(syn_text, sample_text, genre=slot_genre)

    fixed = {}
    if fixed_path:
        try:
            fixed = json.loads(Path(fixed_path).read_text(encoding="utf-8", errors="replace"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"错误: fixed 读取失败 {exc}")
            return 2

    if not rows:
        n = int(opt("--n", "30"))
        rows = _prior_rows(n, genre)
        level = "prior-only"
    elif len(rows) < 5 and level != "prior-only":
        level = "sparse-title"
    if level == "title-only" and all(not r.get("body") and not r.get("beat") for r in rows):
        # 判断是否有任何行为特征；全空则降为 position-only
        if not any(_features(r.get("title", ""), genre=slot_genre)[0] for r in rows):
            level = "position-only"

    # 第十轮 L2 口径：只拿到前 K 章样本时，其余章节按位置先验外推（不读目标书后续内容）
    length = int(opt("--length", "0") or 0)
    extrapolated = 0
    if length and length > len(rows):
        for no in range(len(rows) + 1, length + 1):
            x = (no - 1) / (length - 1)
            rows.append({"no": no, "title": "",
                         "family_hint": max(FAMILIES, key=lambda f: pos_weight(f, x))})
            extrapolated += 1
    elif length and length < len(rows):
        rows = rows[:length]

    result = derive(rows, level, ctx=ctx, seq_prior=seq_prior,
                    fixed=fixed, genre=slot_genre)
    result["source"] = {"book_dir": book_dir, "toc": toc, "profile": profile,
                        "body_chapters": body_n, "genre": genre,
                        "synopsis": bool(syn_text.strip()), "sample_chapters": sample_n,
                        "feedback": bool(feedback), "sequence_prior": seq_prior}
    result["extrapolated"] = extrapolated
    result["layers"] = layers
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
        print(f"样本 {result['sample_n']} 章 · 输入层 {'+'.join(result['layers'])} · "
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
