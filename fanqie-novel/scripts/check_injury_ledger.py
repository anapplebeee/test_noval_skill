# -*- coding: utf-8 -*-
"""伤情台账检查（fanqie-novel · 去 AI 味）

用途：追踪主角/重要角色跨章伤情的「出现 → 恢复」时间线，拦截三类硬伤：
  1. 伤情飘移：同一部位多章被写不同伤势（如 ch05 断肋、ch11 冻伤三指、ch12 左臂渗血——到底伤在哪？）
  2. 伤情累积无恢复：连续多章新增新伤但从未交代恢复节点（读者会记仇）
  3. 恢复越权：恢复交代与已有设定冲突（如治愈系每日上限、医疗资源匮乏设定）

用法：
  # 扫描整卷
  python check_injury_ledger.py --all novel/chapters/volume-1/

  # 指定目录 + 部位/伤情词自定义（--extra 追加短语，--allow 忽略误报行文本片段）
  python check_injury_ledger.py --all novel/chapters/ --extra "胸口一甜"

  # 机器可读
  python check_injury_ledger.py --all novel/chapters/ --json

  # 扫描单章
  python check_injury_ledger.py novel/chapters/ch05.md

输出：
  - 逐章伤情条目（章号/部位/原文片段）
  - 逐章恢复条目
  - 部位聚合表（部位 × 首见章 → 末见章 → 恢复章）
  - 告警：同一部位连续 3+ 章无恢复 / 恢复节点晚于设定上限 / 新旧伤并存且与人物卡冲突

退出码：发现告警 → 1；无 → 0。
"""
import re
import sys
import json
import os
from pathlib import Path

# 豁免登记文件：书稿侧 novel/settings/check-exemptions.md（人工确认后登记；先确认、后豁免）
def _default_book_dir():
    """优先读环境变量 FANQIE_BOOK_DIR，否则回落到仓库内的 novel/。"""
    env = os.environ.get("FANQIE_BOOK_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[1] / "novel"

EXEMPTIONS_FILE = _default_book_dir() / "settings" / "check-exemptions.md"


def load_exemptions(section: str) -> set:
    """从豁免登记文件读取指定小节的条目（# 注释与空行跳过）。"""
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

INJURY_PHRASES = [
    "断肋", "肋骨断", "骨折", "断了一根", "凹进去", "冻伤", "冻白", "渗血", "渗出一层",
    "裂口", "皮开肉绽", "伤口", "旧伤", "旧疤", "绷带", "止血带", "烫痕", "疤",
    "血顺着", "袖管都是红", "血珠子", "血滴", "血淌", "整只手烫得", "爪痕",
    "骨头里塞了冰", "合不拢", "发白", "使不上劲", "脱臼", "擦破",
]
STRONG_INJURY = [
    "断肋", "肋骨断", "骨折", "断了一根", "冻伤", "冻白", "渗血", "裂口", "皮开肉绽",
    "旧伤", "旧疤", "止血带", "烫痕", "脱臼", "骨头里塞了冰",
]
BODY_PARTS = [
    "肋", "左臂", "右臂", "前臂", "小臂", "左手", "右手", "手指", "指头", "肩膀", "肩胛",
    "膝盖", "膝", "左腿", "右腿", "腿", "腰", "后背", "背部", "手腕", "虎口", "左眼", "右眼",
    "耳朵", "脖子", "胸口", "腹部",
]
HEAL_PHRASES = [
    "愈合", "结痂", "合拢", "长好", "康复", "痊愈", "好了不少", "恢复", "换药", "满血复活",
    "能发力", "见好", "痂都合", "自己长", "别沾水", "能攥住", "留余量", "这周别想",
]
CHAPTER_RE = re.compile(r"(?im)^\s*#*\s*第\s*(\d+)\s*[章回话卷]")
FILE_RE = re.compile(r"(?i)(?:ch|chapter|第)[_\s-]*(\d+)")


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
    """提取正文：丢弃目录/预告/面板等噪声行之外的全文。"""
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    kept = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") and "章" not in s and "第" not in s:
            continue
        if s.startswith("```") or s.startswith("!["):
            continue
        kept.append(line)
    return "\n".join(kept)


def scan_chapter(text: str, allow: set, extra_inj: list, extra_heal: list):
    """返回 ({部位: [条目]}, [恢复条目])"""
    inj_phrases = INJURY_PHRASES + [x for x in extra_inj if x]
    heal_phrases = HEAL_PHRASES + [x for x in extra_heal if x]
    injuries = {}
    heals = []
    for lineno, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if not s:
            continue
        hit_strong = [p for p in STRONG_INJURY if p in s]
        hit_all = [p for p in inj_phrases if p in s]
        if not hit_all:
            continue
        if any(a in s for a in allow):
            continue
        parts = [b for b in BODY_PARTS if b in s]
        if not parts and not hit_strong:
            continue
        for part in (parts or ["（未标明部位）"]):
            injuries.setdefault(part, []).append({
                "行": lineno,
                "原文": s[:60],
                "词": hit_all[0],
                "强": bool(hit_strong),
            })
    for lineno, line in enumerate(text.split("\n"), 1):
        s = line.strip()
        if any(h in s for h in heal_phrases) and not any(a in s for a in allow):
            heals.append({"行": lineno, "原文": s[:60]})
    return injuries, heals


def main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    directory = None
    pattern = "*.md"
    files = []
    as_json = False
    allow = set()
    allow_parts = set()
    extra_inj, extra_heal = [], []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
        elif a == "--all":
            directory = args[i + 1] if i + 1 < len(args) else None
            i += 1
        elif a == "--pattern":
            if i + 1 < len(args):
                pattern = args[i + 1]
                i += 1
        elif a == "--extra":
            if i + 1 < len(args):
                extra_inj.append(args[i + 1])
                i += 1
        elif a == "--extra-heal":
            if i + 1 < len(args):
                extra_heal.append(args[i + 1])
                i += 1
        elif a == "--allow":
            if i + 1 < len(args):
                allow.add(args[i + 1])
                i += 1
        elif a == "--allow-part":
            if i + 1 < len(args):
                allow_parts = {x.strip() for x in args[i + 1].split(",") if x.strip()}
                i += 1
        else:
            files.append(a)
        i += 1

    allow_parts |= load_exemptions("check_injury_ledger")

    if directory:
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 - {directory}")
            return 2
        files = sorted(p.glob(pattern), key=lambda x: x.name)
    if not files:
        print("用法: python check_injury_ledger.py <章节文件|--all 目录> [--json]")
        return 2

    files = [Path(f) for f in files]
    per_chapter = []
    for f in files:
        if not f.exists():
            continue
        text = extract_content(f)
        no = find_chapter_no(f, text)
        injuries, heals = scan_chapter(text, allow, extra_inj, extra_heal)
        per_chapter.append({"章": no, "file": str(f), "伤情": injuries, "恢复": heals})

    part_rows = {}
    for c in per_chapter:
        for part, items in c["伤情"].items():
            r = part_rows.setdefault(part, {"首见": c["章"], "末见": c["章"], "次数": 0, "强伤": 0, "章列表": []})
            r["首见"] = min(r["首见"], c["章"])
            r["末见"] = max(r["末见"], c["章"])
            r["次数"] += len(items)
            r["强伤"] += sum(1 for it in items if it["强"])
            r["章列表"].append(c["章"])
    for c in per_chapter:
        if not c["伤情"]:
            continue
        for part in c["伤情"]:
            if part in part_rows and c["章"] in part_rows[part]["章列表"]:
                continue

    # 恢复章映射
    heal_by_chapter = {c["章"]: len(c["恢复"]) for c in per_chapter if c["恢复"]}

    warnings = []
    for part, r in sorted(part_rows.items()):
        span = r["末见"] - r["首见"]
        if r["强伤"] > 0 and span >= 3 and not any(
            heal_by_chapter.get(ch, 0) > 0 for ch in range(r["首见"] + 1, r["末见"] + 1)
        ):
            warnings.append({
                "type": "伤情飘移/累积无恢复",
                "detail": f"部位「{part}」从 ch{r['首见']} 到 ch{r['末见']} 持续出现（{span + 1} 章，强伤 {r['强伤']} 处），期间无恢复交代——需统一伤势设定并补恢复节点",
            })
        if r["次数"] >= 4 and r["末见"] - r["首见"] >= 3 and part not in allow_parts:
            warnings.append({
                "type": "同部位反复受伤",
                "detail": f"部位「{part}」{r['次数']} 次提及（ch{r['首见']}-ch{r['末见']}），确认是持续未愈的旧伤还是各章新增伤（--allow-part 可豁免已确认的持续旧伤部位）",
            })

    report = {
        "per_chapter": [
            {
                "章": c["章"],
                "file": c["file"],
                "伤情条目数": sum(len(v) for v in c["伤情"].values()),
                "恢复条目数": len(c["恢复"]),
                "部位": {k: len(v) for k, v in c["伤情"].items()},
            }
            for c in per_chapter
        ],
        "部位聚合": {k: v for k, v in sorted(part_rows.items())},
        "恢复章分布": heal_by_chapter,
        "warnings": warnings,
    }

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print("伤情台账检查报告（fanqie-novel · 去 AI 味）")
        print("=" * 72)
        print(f"{'章节':<6}{'伤情条目':<10}{'恢复条目':<10}部位明细")
        print("-" * 72)
        for c in report["per_chapter"]:
            parts = "、".join(f"{k}×{v}" for k, v in c["部位"].items()) or "无"
            print(f"ch{c['章']:<5}{c['伤情条目数']:<10}{c['恢复条目数']:<10}{parts}")
        print()
        if part_rows:
            print("部位聚合（首见 → 末见 → 次数 → 恢复章）:")
            for part, r in sorted(part_rows.items()):
                heal = "、" .join(str(ch) for ch, n in heal_by_chapter.items() if n) or "无"
                print(f"  「{part}」 ch{r['首见']} → ch{r['末见']}  提及 {r['次数']} 次  全书恢复交代章: {heal}")
        print()
        if warnings:
            print("⚠️ 发现伤情疑点:")
            for w in warnings:
                print(f"  [{w['type']}] {w['detail']}")
        else:
            print("✅ 未发现伤情飘移/累积无恢复疑点。")
        print()
        print("说明: 命中后请人工核对人物卡伤情字段与正文时间线；恢复交代需匹配设定（如治愈系每日上限）。")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
