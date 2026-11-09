#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题材无关的结构规则（第九轮并入正式流程）。

三条规则都不含任何具体书的情节、人名或专有设定：

1. 功能族 -> 三拍节拍模板：只描述“这一族通常怎么推进”，不描述“谁做了什么”。
2. 强度曲线：按章位置线性 2->8，与题材无关。
3. 关系网：只给角色原型（主角/谜面/协助者）与关系类型，不给姓名。

`derive_slots.py` 给每个槽位附 `beat`；`build_derived_outline.py` 用它们生成大纲。
"""
from __future__ import annotations

# 功能族 -> 三拍节拍。节拍词是通用语义类，取自 scripts/beat_ablation.py 的归档词表
#（第十一轮删项后不再参与评分，仅作为分节拍写作的推进提示）。
FAMILY_BEATS: dict[str, tuple[str, str, str]] = {
    "引入": ("察觉", "取证", "揭示"),
    "过渡": ("过渡", "日常", "情绪"),
    "揭示": ("察觉", "反常", "揭示"),
    "升级": ("过渡", "内省", "情绪"),
    "代价": ("侵入", "情绪", "代价"),
    "情绪回报": ("过渡", "情绪", "日常"),
    "回收": ("揭示", "情绪", "过渡"),
    "转折": ("反常", "揭示", "情绪"),
    "对抗": ("察觉", "对抗", "代价"),
    "收束": ("揭示", "情绪", "过渡"),
}

FALLBACK_BEATS = ("过渡", "日常", "情绪")

# 关系网模板：只有原型与关系类型，不含姓名/组织/地名。
RELATION_NODES = (
    ("主角", "主角"),
    ("谜面", "谜面"),
    ("协助者", "协助者"),
)
RELATION_EDGES = (
    ("主角", "谜面", "保护"),
    ("主角", "协助者", "合作"),
    ("谜面", "主角", "保护"),
    ("协助者", "主角", "合作"),
)


def beat_track(family: str) -> str:
    """返回 `察觉>取证>揭示` 形式的三拍；未知族用通用过渡拍。"""
    beats = FAMILY_BEATS.get(family, FALLBACK_BEATS)
    return ">".join(beats)


def intensity_at(index: int, total: int, low: float = 2.0, high: float = 8.0) -> float:
    """按章位置线性强度，与题材无关；单章时取 low。"""
    if total <= 1:
        return float(low)
    step = (high - low) / (total - 1)
    return round(low + step * (index - 1), 1)


def relation_table() -> str:
    """生成 measure_structure_similarity 可解析的通用关系表。"""
    lines = ["| 角色 | 原型 | 关系 |", "|---|---|---|"]
    for role, arch in RELATION_NODES:
        rels = [f"{dst}:{typ}" for src, dst, typ in RELATION_EDGES if src == role]
        lines.append(f"| {role} | {arch} | {'、'.join(rels)} |")
    return "\n".join(lines)
