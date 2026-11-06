#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""genre_slots.py — 题材包可判别槽位（第七轮）

背景：第六轮发现 `derive_slots.FEATURES` / `TITLE_FEATURES` 的行为词表以悬疑、
都市爽文为锚，玄幻的「宗门/秘境/突破/师承」没有任何槽位；`GENRE_PRIOR` 只影响
prior-only 降级路径，不参与标题/正文判定。因此「独立发现」在玄幻上只有 46.71，
其中功能序列仅 12/30。

本模块把每个题材包的槽位显式化：每个槽位必须有
  1) 归属功能族（10 族之一）；
  2) **判别特征**（触发词/句法/结构信号，三者齐备才算“可判别”）；
  3) 与其它包的重叠度可计算（基于触发词集合的 Jaccard）。

它不是新的分类器：只提供特征表，由 `derive_slots.py` 注入现有 10 族打分。
只在调用方**显式声明** `--genre` 时启用，避免改变未声明题材的既有准确率。

用法：
  python genre_slots.py --census                 # 七包覆盖普查
  python genre_slots.py --negative <dir> ...     # 负样本：异题材章节应被拒绝
  python genre_slots.py --confuse <dir> ...      # 混淆：近邻题材归属
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CJK = re.compile(r"[\u4e00-\u9fff]")

# 槽位 → derive_slots 的语义桶（不新增族，只增强族内判别）
FAMILY_BUCKET = {
    "引入": "intro", "升级": "escalate", "揭示": "new_fact",
    "对抗": "confront", "代价": "loss", "回收": "payoff",
    "转折": "reversal", "情绪回报": "emotion", "过渡": "transit",
    "收束": "close",
}

PACKS: dict[str, dict] = {
    "fantasy": {
        "label": "玄幻仙侠",
        "slots": [
            {"name": "世界观铺陈", "family": "揭示",
             "cues": ["天地法则", "灵气复苏", "界壁", "修行界", "仙门", "乾坤", "山河", "世俗"],
             "title_cues": ["仙门", "界壁", "乾坤"],
             "syntax": "名词性铺陈/判断句，无行动对手",
             "structure": "开篇或换图之前，交代世界规则与力量来源"},
            {"name": "势力门派角逐", "family": "对抗",
             "cues": ["宗门", "门派", "长老", "掌门", "外门", "内门", "执法", "世家", "城主", "帮派", "围剿"],
             "title_cues": ["宗门", "门派", "长老"],
             "syntax": "两方具名主体＋处置动作（围/逐/夺）",
             "structure": "卷中，双方都有可见反应，不是隔空警告"},
            {"name": "资源功法争夺", "family": "对抗",
             "cues": ["功法", "秘籍", "丹药", "灵石", "灵草", "法器", "宝物", "争抢", "抢夺", "拍卖", "矿脉", "藏经"],
             "title_cues": ["夺宝", "争抢", "拍卖"],
             "syntax": "争夺动词＋同一件物品，多方目标重叠",
             "structure": "同一物件被两方以上同时盯上"},
            {"name": "闭关突破晋级", "family": "升级",
             "cues": ["闭关", "突破", "晋级", "筑基", "结丹", "金丹", "元婴", "炼体", "淬体", "瓶颈", "破境", "修为"],
             "title_cues": ["突破", "闭关", "筑基", "结丹", "晋级"],
             "syntax": "状态变化＋境界/层数，前后能力可对比",
             "structure": "时间跳跃后，主角可选行动空间变大"},
            {"name": "试炼斗法", "family": "对抗",
             "cues": ["试炼", "斗法", "比武", "擂台", "切磋", "考核", "生死斗", "挑战", "对决"],
             "title_cues": ["试炼", "斗法", "擂台", "对决"],
             "syntax": "规则＋具名对手＋胜负判定",
             "structure": "有裁判/规则/围观者，输赢改变资源或地位"},
            {"name": "师承传承", "family": "回收",
             "cues": ["师父", "师尊", "拜师", "传承", "衣钵", "门下", "师门", "遗训", "古卷", "残卷"],
             "title_cues": ["传承", "拜师", "古卷"],
             "syntax": "旧人/旧物交付，内容回指前文师承锚点",
             "structure": "兑现前文埋下的师承或遗物"},
            {"name": "机缘秘境", "family": "回收",
             "cues": ["机缘", "秘境", "洞天", "遗迹", "上古", "奇遇", "禁地", "寻宝", "宝库", "兽皮", "图谱"],
             "title_cues": ["机缘", "秘境", "遗迹", "兽皮", "图谱"],
             "syntax": "发现＋进入＋所得三段式",
             "structure": "新空间开启，所得回指前文缺口"},
            {"name": "反噬代价", "family": "代价",
             "cues": ["反噬", "走火入魔", "经脉", "寿元", "气血", "重伤", "吐血", "根基受损", "废掉"],
             "title_cues": ["反噬", "走火", "重伤"],
             "syntax": "损伤结果＋不可逆（本章内不恢复）",
             "structure": "突破或斗法之后付账，能力/身体受限"},
            {"name": "异界魔法（西幻）", "family": "揭示",
             "cues": ["巫师", "魔法", "法师", "骑士", "精灵", "巨龙", "神殿", "异界", "魔杖", "咒语"],
             "title_cues": ["巫师", "魔法", "骑士", "法师"],
             "syntax": "异界专有名词＋规则说明",
             "structure": "换地图后交代力量体系，与修真体系互斥"},
        ],
        # 标题层专用：对句化标题只有名词/氛围词，只能认「隐藏事实/日常修行/温情」
        "title_extra": {
            "揭示": ["藏心", "藏灵", "暗起", "秘辛", "身世", "真相", "残卷"],
            "情绪回报": ["寻常", "安然", "团聚", "闲话"],
            "过渡": ["市井", "闲行", "采药", "赶路", "日常",
                     "初探", "修心", "灵息", "蕴灵", "晨露", "烟火", "夜修"],
            "升级": ["突破", "闭关", "筑基", "结丹", "晋级"],
        },
    },
    "urban-growth": {
        "label": "都市成长/系统流",
        "slots": [
            {"name": "受压处境", "family": "引入",
             "cues": ["被甩", "退婚", "裁员", "欠债", "房租", "看不起", "嘲笑", "开除"],
             "syntax": "被动句式＋具体损失", "structure": "开篇三章内建立可行动目标"},
            {"name": "金手指到手", "family": "升级",
             "cues": ["系统", "签到", "返利", "透视", "异能", "面板", "奖励", "解锁"],
             "syntax": "获得动词＋可量化能力", "structure": "第一次使用改变处境"},
            {"name": "打脸反击", "family": "对抗",
             "cues": ["打脸", "跪下", "求饶", "认错", "闭嘴", "傻眼", "耳光", "丢脸"],
             "syntax": "当众对峙＋对方失态", "structure": "围观者在场，地位当场翻转"},
            {"name": "身份地位跃迁", "family": "情绪回报",
             "cues": ["总裁", "董事长", "富豪", "身价", "股份", "签约", "收购", "上市"],
             "syntax": "身份名词＋公开场合", "structure": "压力释放，旁人承认"},
            {"name": "新对手与代价", "family": "代价",
             "cues": ["对手", "封杀", "举报", "违约", "破产", "威胁", "撤资"],
             "syntax": "新限制＋可指认损失", "structure": "兑现后立刻付账"},
        ],
    },
    "romance": {
        "label": "言情（现言/古言）",
        "slots": [
            {"name": "关系错位", "family": "引入",
             "cues": ["婚约", "退婚", "和离", "联姻", "替嫁", "误会", "重生",
                      "嫡女", "庶女", "侯府", "王妃", "赐婚"],
             "syntax": "关系名词＋不对等状态", "structure": "开篇即给出关系障碍"},
            {"name": "靠近试探", "family": "过渡",
             "cues": ["同桌", "同住", "护送", "照顾", "送药", "撑伞", "共用"],
             "syntax": "双人同处＋日常动作", "structure": "无状态变化，只拉近距离"},
            {"name": "心动实证", "family": "情绪回报",
             "cues": ["心动", "脸红", "吃醋", "偏爱", "护短", "拥抱", "亲吻"],
             "syntax": "身体反应＋第三方目击", "structure": "读者先于角色确认心意"},
            {"name": "误会升级", "family": "代价",
             "cues": ["冷战", "拒见", "误会加深", "离开", "断联", "退亲"],
             "syntax": "关系动作中断＋不可即解", "structure": "本章内不解除，留到后文"},
            {"name": "第三方介入", "family": "对抗",
             "cues": ["情敌", "白月光", "未婚妻", "前女友", "插足", "赐婚"],
             "syntax": "具名第三人＋关系主张", "structure": "关系天平当场倾斜"},
            {"name": "关系确认", "family": "收束",
             "cues": ["告白", "成亲", "订婚", "在一起", "认定", "团圆"],
             "syntax": "承诺句＋双方回应", "structure": "旧误会闭环，留新阶段入口"},
        ],
    },
    "mystery": {
        "label": "悬疑探案/灵异",
        "slots": [
            {"name": "异常物证", "family": "引入",
             "cues": ["尸体", "失踪", "血迹", "空屋", "监控", "遗物", "旧案", "灭门"],
             "syntax": "异常名词＋现场细节", "structure": "开篇给出可追查的物证"},
            {"name": "求证查档", "family": "升级",
             "cues": ["查档", "走访", "询问", "调阅", "比对", "验尸", "蹲守", "取证"],
             "syntax": "调查动词＋范围扩大", "structure": "调查手段升级，压力上升"},
            {"name": "封锁反制", "family": "代价",
             "cues": ["删帖", "封口", "停职", "威胁", "灭口", "跟踪", "降权"],
             "syntax": "被动受阻＋证据消失", "structure": "本章内不可恢复"},
            {"name": "嫌疑锁定", "family": "揭示",
             "cues": ["嫌疑人", "证词", "时间线", "身份", "名单", "档案", "口供"],
             "syntax": "此前未知的事实＋改变调查方向", "structure": "锁定后行动目标变化"},
            {"name": "对峙摊牌", "family": "对抗",
             "cues": ["对峙", "质问", "摊牌", "逼问", "测谎", "摊开"],
             "syntax": "同场景双主体＋可见反应", "structure": "双方都有得失"},
            {"name": "真相反转", "family": "转折",
             "cues": ["反转", "真凶", "冒充", "伪造", "内鬼", "原来", "镜像"],
             "syntax": "原以为 A 实为 B", "structure": "前后立场可用一句话对立陈述"},
        ],
    },
    "historical": {
        "label": "历史/穿越/种田",
        "slots": [
            {"name": "生存危机", "family": "引入",
             "cues": ["饥荒", "流放", "征税", "逃荒", "断粮", "瘟疫", "旱灾",
                      "县令", "衙役", "里正", "赋税", "徭役"],
             "syntax": "灾害/制度名词＋断供", "structure": "开篇三章内给出第一口饭"},
            {"name": "小经营试错", "family": "过渡",
             "cues": ["摆摊", "开铺", "种地", "织布", "酿酒", "方子", "卤味", "育苗"],
             "syntax": "手艺动作＋试错结果", "structure": "无地位变化，只积累经验"},
            {"name": "第一桶金", "family": "情绪回报",
             "cues": ["赚钱", "卖光", "进账", "赏钱", "签契", "翻倍"],
             "syntax": "收入数字＋旁人反应", "structure": "压力释放，生活改善"},
            {"name": "身份抬升", "family": "升级",
             "cues": ["秀才", "举人", "掌柜", "族长", "入仕", "诰命", "爵位"],
             "syntax": "身份名词升级＋权限变化", "structure": "可行动空间扩大"},
            {"name": "亲族算计", "family": "对抗",
             "cues": ["族老", "妯娌", "算计", "夺产", "诬告", "逼嫁"],
             "syntax": "具名亲属＋夺取动作", "structure": "同场景对撞，利益当场受损"},
            {"name": "家业壮大", "family": "收束",
             "cues": ["分号", "田契", "家业", "作坊", "商会", "开枝"],
             "syntax": "资产名词复数化", "structure": "阶段闭环，留新麻烦"},
        ],
    },
    "scifi": {
        "label": "科幻/末世",
        "slots": [
            {"name": "规则异常", "family": "揭示",
             "cues": ["末世", "丧尸", "辐射", "变异", "病毒", "警报", "系统故障", "天灾"],
             "syntax": "异常源＋可观测现象", "structure": "开篇给出世界新规则"},
            {"name": "观察试解", "family": "升级",
             "cues": ["检测", "样本", "能源", "频率", "解码", "扫描", "实验", "改造"],
             "syntax": "技术动作＋数据变化", "structure": "手段升级，掌握范围扩大"},
            {"name": "资源告急", "family": "代价",
             "cues": ["缺水", "缺粮", "断电", "弹药", "氧气", "配额", "感染"],
             "syntax": "资源缺口＋倒计时", "structure": "本章内不可补足"},
            {"name": "据点建立", "family": "回收",
             "cues": ["基地", "围墙", "发电机", "水井", "哨塔", "仓库"],
             "syntax": "建设动词＋可防守空间", "structure": "旧缺口被填上"},
            {"name": "未知威胁", "family": "对抗",
             "cues": ["尸潮", "异种", "追猎", "围城", "虫群", "哨兵"],
             "syntax": "具名威胁＋正面接触", "structure": "有伤亡或防线变化"},
            {"name": "真相一角", "family": "转折",
             "cues": ["实验", "阴谋", "广播", "真相", "幕后", "样本编号"],
             "syntax": "原以为自然，实为人为", "structure": "认知翻转，改变阵营选择"},
        ],
    },
    # 第八轮：无限流单列（方案 A）。与 urban-growth 的边界：
    #   都市系统流的「系统/奖励/签到/打脸」不进本包；
    #   本包只认「世界切换 + 制度化任务/主神/系统空间」两类证据同时存在。
    # 与 fantasy 的边界：玄幻的「轮回/秘境/传承」不进本包；
    #   本包不要求境界/功法，只要求位面/副本/结算结构。
    "infinite": {
        "label": "无限流（快穿/副本/轮回）",
        "slots": [
            {"name": "多世界切换", "family": "引入",
             "cues": ["快穿", "位面", "小世界", "任务世界", "世界线", "诸天", "时空", "穿成"],
             "title_cues": ["快穿", "位面", "小世界", "诸天"],
             "syntax": "此世界/上一世界/下一个世界＋身份替换",
             "structure": "同一主角在两个以上世界拥有不同身份"},
            {"name": "宿主与主神契约", "family": "升级",
             "cues": ["宿主", "主神", "系统空间", "任务面板", "绑定", "还愿", "任务者"],
             "title_cues": ["主神", "宿主", "任务者"],
             "syntax": "发布任务/绑定/还愿＋可结算奖励",
             "structure": "完成任务即兑换下一次穿越资源"},
            {"name": "副本通关结算", "family": "回收",
             "cues": ["副本", "通关", "结算", "积分", "兑换", "评价"],
             "title_cues": ["副本", "通关"],
             "syntax": "通关条件＋结算面板",
             "structure": "一个副本闭环后才开启下一个"},
            {"name": "死亡重置与循环", "family": "代价",
             "cues": ["死亡", "抹杀", "重置", "回档", "读档", "犯规", "试用期", "循环"],
             "title_cues": ["重置", "回档", "循环"],
             "syntax": "失败/死亡＋回到起点或扣除资源",
             "structure": "本轮损失不可带到下一轮，或清零重来"},
            {"name": "队伍与轮次", "family": "过渡",
             "cues": ["队友", "队伍", "轮次", "组队", "匹配", "同批"],
             "title_cues": ["队友", "轮次", "组队"],
             "syntax": "同批进入者＋轮次编号",
             "structure": "多人竞争同一通关名额，无状态跃迁"},
            {"name": "系统规则与人设约束", "family": "揭示",
             "cues": ["规则", "禁止", "人设", "原主", "违规", "惩罚", "监视"],
             "title_cues": ["规则", "人设", "违规"],
             "syntax": "规则条款＋违规后果",
             "structure": "规则改变主角可选行动，不是氛围描写"},
        ],
    },
}


def _cjk(s: str) -> int:
    return len(CJK.findall(s or ""))


def cue_set(genre: str) -> set[str]:
    return {c for s in PACKS.get(genre, {}).get("slots", []) for c in s["cues"]}


def overlap(a: str, b: str) -> float:
    ca, cb = cue_set(a), cue_set(b)
    if not ca or not cb:
        return 0.0
    return len(ca & cb) / len(ca | cb)


def completeness(genre: str) -> dict:
    slots = PACKS.get(genre, {}).get("slots", [])
    full = [s["name"] for s in slots
            if s.get("cues") and s.get("syntax") and s.get("structure")]
    return {
        "slots": len(slots),
        "discriminative": len(full),
        "cues_per_slot": round(sum(len(s["cues"]) for s in slots) / max(1, len(slots)), 1),
        "missing": [s["name"] for s in slots if s["name"] not in full],
    }


def family_features(genre: str, title_only: bool = False) -> dict[str, list[tuple[str, str]]]:
    """把槽位触发词编成 derive_slots 可用的语义桶特征。

    返回 {bucket: [(cue, slot_name), ...]}；标题路径优先用 `title_cues`
    （对句化标题只出现名词/氛围词），并追加 `title_extra`。
    """
    out: dict[str, list[tuple[str, str]]] = {}
    for slot in PACKS.get(genre, {}).get("slots", []):
        bucket = FAMILY_BUCKET[slot["family"]]
        cues = list(slot["cues"])
        if title_only and slot.get("title_cues"):
            cues = list(slot["title_cues"])
        out.setdefault(bucket, []).extend((c, slot["name"]) for c in cues)
    if title_only:
        for fam, cues in PACKS.get(genre, {}).get("title_extra", {}).items():
            out.setdefault(FAMILY_BUCKET[fam], []).extend(
                (c, "标题专用") for c in cues)
    return out


# 无限流的边界门：词表命中不等于题材归属。
# 只有「世界切换证据」+「制度化任务证据（≥2 条，或 1 条+副本/结算）」同时成立，
# 才允许 infinite 夺冠；否则退回次优包。该门是**归属门**，不是评分阈值。
INFINITE_WORLD = {"快穿", "位面", "小世界", "任务世界", "世界线", "诸天", "系统空间"}
INFINITE_INSTITUTION = {"快穿", "主神", "系统空间", "任务世界", "轮回空间",
                        "任务面板", "任务者", "还愿"}
INFINITE_SETTLE = {"副本", "通关", "结算", "积分"}


def infinite_gate(text: str) -> dict:
    world = {c for c in INFINITE_WORLD if c in (text or "")}
    inst = {c for c in INFINITE_INSTITUTION if c in (text or "")}
    settle = {c for c in INFINITE_SETTLE if c in (text or "")}
    passed = bool(world) and (len(inst) >= 2 or bool(len(inst) >= 1 and settle))
    return {"passed": passed, "world": sorted(world), "institution": sorted(inst),
            "settle": sorted(settle)}


def affinity(text: str, genre: str) -> float:
    """题材归属分：命中触发词去重后按字数加权，按本包 cue 总量归一（0–100）。"""
    cs = cue_set(genre)
    if not cs:
        return 0.0
    hit = {c for c in cs if c in (text or "")}
    weight = sum(len(c) for c in hit)
    total = sum(len(c) for c in cs)
    return round(weight / total * 100, 2)


def classify(text: str) -> list[dict]:
    scores = {g: affinity(text, g) for g in PACKS}
    ranked = sorted(({"genre": g, "label": PACKS[g]["label"], "score": s}
                     for g, s in scores.items()), key=lambda d: -d["score"])
    # 无限流单列后最容易被「宿主/系统空间」这类单点词误触发：
    # 未过边界门就整包退出本轮归属，而不是把分数改小。
    gate = infinite_gate(text)
    for d in ranked:
        if d["genre"] == "infinite":
            d["gate"] = "pass" if (gate["passed"] and d["score"] > 0) else "reject"
            d["gate_evidence"] = gate
    if not gate["passed"]:
        ranked = [d for d in ranked if d["genre"] != "infinite"]
    if not ranked or ranked[0]["score"] <= 0:
        # 零命中 = 无法归属，显式拒绝而不是按字典序“命中”某个包
        return [{"genre": "unknown", "label": "无法归属", "score": 0.0,
                 "accepted": False}] + ranked
    top, second = ranked[0], ranked[1]
    top["accepted"] = True
    top["confidence"] = round((top["score"] - second["score"]) / top["score"], 3)
    return ranked


def census() -> list[dict]:
    rows = []
    for g in PACKS:
        c = completeness(g)
        c["genre"] = g
        c["label"] = PACKS[g]["label"]
        c["max_overlap"] = round(max(overlap(g, o) for o in PACKS if o != g), 3)
        c["max_overlap_with"] = max((o for o in PACKS if o != g),
                                    key=lambda o: overlap(g, o))
        rows.append(c)
    return rows


def _read_dir(d: str) -> list[Path]:
    return sorted(Path(d).glob("ch*.md"))


def main() -> int:
    ap = argparse.ArgumentParser(description="题材槽位普查 / 负样本 / 混淆测试")
    ap.add_argument("--census", action="store_true")
    ap.add_argument("--negative", action="append", default=[],
                    help="负样本目录，可重复；默认期望归属 ≠ fantasy")
    ap.add_argument("--confuse", action="append", default=[],
                    help="混淆样本目录，可重复；打印前二归属")
    ap.add_argument("--claim", default="fantasy", help="负样本被冒充的题材（默认 fantasy）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.census:
        rows = census()
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
            return 0
        print(f"{'包':<16}{'槽位':>4}{'可判别':>6}{'词/槽':>7}{'最大重叠':>9}  重叠对象")
        for r in rows:
            print(f"{r['genre']:<16}{r['slots']:>4}{r['discriminative']:>6}"
                  f"{r['cues_per_slot']:>7}{r['max_overlap']:>9.3f}  {r['max_overlap_with']}")
        return 0

    if args.negative:
        ok = True
        for d in args.negative:
            text = "\n".join(f.read_text(encoding="utf-8", errors="replace")
                             for f in _read_dir(d)[:5])
            top = classify(text)[0]
            claim = affinity(text, args.claim)
            good = top["genre"] != args.claim and claim < 20
            ok = ok and good
            print(f"[{'PASS' if good else 'FAIL'}] {Path(d).name[:24]:<26} "
                  f"归属={top['genre']}({top['score']:.1f}) 冒充{args.claim}={claim:.1f}")
        return 0 if ok else 1

    if args.confuse:
        for d in args.confuse:
            text = "\n".join(f.read_text(encoding="utf-8", errors="replace")
                             for f in _read_dir(d)[:5])
            top2 = classify(text)[:2]
            print(f"{Path(d).name[:24]:<26} " +
                  " | ".join(f"{t['genre']}({t['score']:.1f})" for t in top2))
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
