#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模板句密度 + AI 味指纹检查（fanqie-novel · 去 AI 味专项）

检查内容：
  一、模板句手势密度（跨书通用集 + --extra 本书专属指纹）
      - 单章硬上限 / 近三章滚动重复度
  二、去 AI 腔四层词频红线（口径 = SKILL.md「去 AI 腔」四层表，editor/proofreader 门同此表）
      - 禁止词（=0）：仿佛、似乎、宛如、宛若、不禁、忍不住、莫名
      - AI 高频词（每章合计 ≤3）：忽然、突然、顿时、瞬间、竟然、居然、内心深处、他感到、他意识到
      - 高频警报词（每章累计 ≤5）：微微、轻轻、缓缓、渐渐、一丝、一抹
      - 句式零容忍（=0）：嘴角勾起一抹 / 眼中闪过一丝 / 空气中弥漫 / 命运的齿轮 等
      - 报告双口径：判 PASS/FAIL 用「每章」（SKILL.md 唯一口径），同时展示「次/千字」密度
        供跨章对比（章字数 2000-4000 波动时，千字口径更稳）
  三、段落节奏指纹（对标真人写作基准：段落长短交错、开头多样）
      - 连续 ≥3 段以相同两字前缀开头（人名/代词连击）→ 报警
      - 段落长度变异系数过低（< 0.25 且 ≥8 段，过于均匀 = AI 指纹）→ 报警
  四、元文本残留（模型计划/说明文字混入正文，=0）
      - 「本章计划：」「以下是修改后」「（注：」「【大纲】」类残留 → 报警
      - 【】仅命中元文本关键词（【本章计划】【字数：N】等），不误伤系统流正文面板；
        本书使用系统面板文本时，在 book-config.md 任意行登记「系统面板豁免」→ 跳过全部【】类模式

只报警，不直接判死刑——输出供小说家/编辑人工核对；红线命中即退回（非零退出码）。

豁免机制（先确认、后豁免）：书稿侧 `novel/settings/check-exemptions.md` 的
`## check_template_density` 小节，`- 条目——理由` 格式；条目支持裸词（如 `- 仿佛——叠加态豁免`）
或带层级前缀（如 `- 禁止词:仿佛`）。豁免词整词跳过四层表检查。

与 book-config §九「叙事句法指纹」、novelist 反模板硬规则第 9 条、reader 盲评清单第 8 条联动。

用法：
  python check_template_density.py --all novel/chapters/volume-1/
  python check_template_density.py --all novel/chapters/volume-1/ --json
  python check_template_density.py novel/chapters/volume-1/chapter-04.md
  # 追加本书专属指纹（可重复，格式 名称=正则）：
  python check_template_density.py --all novel/chapters/volume-1/ --extra "外部认证收尾=终于把我当回事"
  # 从文件批量加载指纹（每行 名称=正则，# 注释跳过）：
  python check_template_density.py --all novel/chapters/volume-1/ --extra-file novel/settings/self-template-fingerprints.txt
  # 注：settings/self-template-fingerprints.txt 存在时自动加载（mine_self_templates.py 维护），无需手动传。
  # 调整段落均匀度阈值（默认 0.25）：
  python check_template_density.py --all novel/chapters/volume-1/ --cv 0.30
"""

import io
import json
import math
import os
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 豁免登记（与 check_dialogue_ratio / check_chapter_linkage 同一约定）
# ---------------------------------------------------------------------------

def _default_book_dir():
    """优先读环境变量 FANQIE_BOOK_DIR，否则回落到仓库内的 novel/。"""
    env = os.environ.get("FANQIE_BOOK_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[1] / "novel"

EXEMPTIONS_FILE = _default_book_dir() / "settings" / "check-exemptions.md"
SELF_FINGERPRINTS_FILE = _default_book_dir() / "settings" / "self-template-fingerprints.txt"


def load_self_fingerprints() -> dict:
    """自动加载本书专属套路指纹（mine_self_templates.py --register 维护）。

    文件不存在 → 返回空 dict（零打扰）；存在则逐行解析「名称=正则」，
    # 注释与空行跳过。与 --extra / --extra-file 手工注入合并使用。
    """
    result = {}
    if not SELF_FINGERPRINTS_FILE.exists():
        return result
    for line in SELF_FINGERPRINTS_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        name, pat = s.split("=", 1)
        name = name.strip()
        if name and pat.strip():
            result[name] = pat.strip()
    return result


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

# ---------------------------------------------------------------------------
# 一、模板句手势（原有检查，保持不变）
# ---------------------------------------------------------------------------

# 跨书通用的「AI 生成手势」默认集（近三章重复度报警；"不是A是B"另有单章硬上限）。
PHRASES = {
    # 「不是A是B」判定式结构：要求后半分句有显式连接符（——/，）+ 可选副词 + 「是」。
    # 普通否定陈述句（"他不是本地人"/"这不是我想要的"）无第二分句，不再命中。
    "不是A是B": r"不是[^。！？\n]{1,20}(?:——|[—–─]|，)\s*(?:而|更|偏偏|恰恰)?是",
    "我笑了笑": r"我笑了笑",
    "我摸了摸": r"我摸了摸",
    "没接话": r"没接话",
    "没当回事": r"没当回事",
    "咽了口": r"咽了口",
    "声音发颤": r"声音发颤",
    "手在抖": r"手在抖",
}

CHAPTER_HARD = {
    "不是A是B": 2,
}
ROLLING_MAX = 2

# ---------------------------------------------------------------------------
# 二、去 AI 腔四层词频红线（SKILL.md 唯一口径）
# ---------------------------------------------------------------------------

FORBIDDEN_WORDS = ["仿佛", "似乎", "宛如", "宛若", "不禁", "忍不住", "莫名"]
HIGH_FREQ_WORDS = ["忽然", "突然", "顿时", "瞬间", "竟然", "居然",
                   "内心深处", "他感到", "他意识到"]
ALERT_WORDS = ["微微", "轻轻", "缓缓", "渐渐", "一丝", "一抹"]
HIGH_FREQ_CAP = 3    # 高频词每章合计上限
ALERT_CAP = 5        # 警报词每章累计上限

# 句式零容忍（正则）
ZERO_TOLERANCE_PATTERNS = {
    "嘴角勾起一抹": r"嘴角勾起一抹",
    "眼中闪过一丝": r"(?:眼[中底]|眸[中底])(?:之)?闪过一?[丝缕]",
    "空气中弥漫": r"空气(?:中|里)弥漫",
    "时间仿佛静止": r"时间(?:仿佛|似乎)?静止",
    "命运的齿轮": r"命运的齿轮",
    "这一刻终于明白": r"这一刻.{0,8}终于明白",
    "一切都变得不同": r"一切都?变得?不同",
    "不可名状": r"不可名状",
}

# ---------------------------------------------------------------------------
# 三、段落节奏指纹
# ---------------------------------------------------------------------------

OPEN_RUN_MAX = 2       # 连续相同开头前缀允许的最大段数（≥3 连击报警）
CV_FLOOR_DEFAULT = 0.25  # 段落长度变异系数下限（过低 = 过于均匀）
CV_MIN_PARAS = 8        # 段落数不足时不判均匀度（样本太小）
QUOTE_PREFIXES = ("「", "『", "“", "\"", "《")

# ---------------------------------------------------------------------------
# 四、元文本残留
# ---------------------------------------------------------------------------

META_RESIDUE_PATTERNS = {
    "本章计划": r"本章计划",
    "本章大纲": r"本章大纲",
    "以下是修改/重写": r"以下是[^。\n]{0,6}(?:修改|重写|续写|第)",
    "接下来我会": r"接下来我[会要]",
    "作为一名AI": r"作为一名",
    "括号注释": r"（注[:：]",
    # 方括号标记：仅命中元文本关键词，不误伤系统流正文面板（如【签到成功】【任务完成】）
    "方括号标记": r"【(?:写作|大纲|场景|计划|本章|字数|注|待补|待写|待修|占位|草稿|修订|跳过|删|POV|视角)",
    "字数统计": r"字数(?:统计)?[:：]\s*\d",
    "场景标记": r"^场景\s*[\d一二三四五六七八九十：:]",  # "场景1：" "场景二："
    "切换场景": r"(?:切换|转场|跳转到?)(?:到)?[^。，\n]{0,10}(?:场景|章节)",
    "内部决策标记": r"(?:我选择|我决定|让我想想|内部决策)",
    "POV标记": r"(?:POV|视角|第三人称|第一人称)(?:切换|转到)",
    "大纲式列举": r"(?:[。！？\n]|^)(?:首先|其次|最后|第一步|第二步|第三步)[，,]",
    # 手艺自述泄漏：把写作技法/门禁术语写进叙述（xiaofei-fanli ch3 实测）
    "手艺自述-打脸": r"打脸不需要|打脸三拍|观众反应三件套",
    "手艺自述-钩子爽点": r"(?:章末)?钩子(?:是|用|已经|不需要)|兑现点(?:已经|是)|爽点(?:已经|不需要)",
    "手艺自述-门禁术语": r"(?:权威者|围观者|挑衅者)的(?:问题|反应|脸色)",
}

# 含方括号的 pattern 名——book-config 登记系统面板豁免后整体跳过
BRACKET_PATTERN_NAMES = {"方括号标记", "通用方括号标记"}


def _system_panel_exempt() -> bool:
    """book-config.md 中登记「系统面板豁免」→ 跳过全部【】类元文本模式。

    系统流正文的系统面板（【签到成功】等）是叙事内容而非模型残留；
    本书若使用面板文本，在 book-config 任意行写「系统面板豁免」即可关闭【】类检测。
    """
    env = os.environ.get("FANQIE_BOOK_DIR")
    candidates = []
    if env:
        candidates.append(Path(env) / "settings" / "book-config.md")
    try:
        root = Path(__file__).resolve().parents[1]
    except NameError:
        return False
    candidates.append(root / "novel" / "settings" / "book-config.md")
    for p in candidates:
        try:
            if p.exists() and re.search(r"系统面板[^\n]*豁免|面板豁免", p.read_text(encoding="utf-8")):
                return True
        except OSError:
            continue
    return False


def extract_content(file_path: Path) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")
    start = 0
    for i, line in enumerate(lines):
        if line.startswith("#") and ("章" in line or "Chapter" in line or "chapter" in line):
            start = i + 1
            break
    return "\n".join(lines[start:])


def count_phrases(text: str, phrases: dict) -> dict:
    return {name: len(re.findall(pat, text)) for name, pat in phrases.items()}


# ---------------------------------------------------------------------------
# 二、四层词频检查
# ---------------------------------------------------------------------------

def check_ai_flavor(text: str, exempt: set) -> dict:
    """四层表词频统计与违例判定。豁免词整词跳过。"""
    total_chars = len(re.sub(r"\s", "", text))
    k_units = total_chars / 1000 if total_chars else 1.0

    def _count(words):
        return {w: text.count(w) for w in words if w not in exempt}

    forbidden = _count(FORBIDDEN_WORDS)
    high_freq = _count(HIGH_FREQ_WORDS)
    alert = _count(ALERT_WORDS)

    zero_pat_hits = {}
    for name, pat in ZERO_TOLERANCE_PATTERNS.items():
        n = len(re.findall(pat, text))
        if n:
            zero_pat_hits[name] = n

    violations = []
    for w, n in forbidden.items():
        if n > 0:
            violations.append({"level": "禁止词", "word": w, "count": n, "cap": 0})
    hf_total = sum(high_freq.values())
    if hf_total > HIGH_FREQ_CAP:
        detail = "、".join(f"{w}×{n}" for w, n in high_freq.items() if n)
        violations.append({"level": "AI高频词", "word": detail, "count": hf_total, "cap": HIGH_FREQ_CAP})
    al_total = sum(alert.values())
    if al_total > ALERT_CAP:
        detail = "、".join(f"{w}×{n}" for w, n in alert.items() if n)
        violations.append({"level": "高频警报词", "word": detail, "count": al_total, "cap": ALERT_CAP})
    for name, n in zero_pat_hits.items():
        violations.append({"level": "句式零容忍", "word": name, "count": n, "cap": 0})

    density = {
        "forbidden_per_k": round(sum(forbidden.values()) / k_units, 2),
        "high_freq_per_k": round(hf_total / k_units, 2),
        "alert_per_k": round(al_total / k_units, 2),
        "total_chars": total_chars,
    }
    return {
        "forbidden": forbidden,
        "high_freq": high_freq,
        "high_freq_total": hf_total,
        "alert": alert,
        "alert_total": al_total,
        "zero_patterns": zero_pat_hits,
        "density_per_k": density,
        "violations": violations,
    }


# ---------------------------------------------------------------------------
# 三、段落节奏指纹
# ---------------------------------------------------------------------------

def _body_paragraphs(text: str) -> list:
    paras = []
    for raw in text.split("\n"):
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith(">"):
            continue
        if set(s) <= {"*", "-", "=", "—", " "}:  # 场景分隔线
            continue
        paras.append(s)
    return paras


def _opening_prefix(para: str) -> str:
    """取段落开头前缀：前两个汉字；引号开头的对话段不参与人名连击判断。"""
    if para.startswith(QUOTE_PREFIXES):
        return ""
    m = re.match(r"[\u4e00-\u9fa5]{2}", para)
    return m.group(0) if m else ""


def check_rhythm(text: str, cv_floor: float, brackets_exempt: bool = False) -> dict:
    paras = _body_paragraphs(text)
    issues = []

    # B4 用的元文本模式集（系统面板豁免时跳过【】类模式）
    meta_patterns = {k: v for k, v in META_RESIDUE_PATTERNS.items()
                     if not (brackets_exempt and k in BRACKET_PATTERN_NAMES)}

    # A2 连续相同开头前缀（人名/代词连击）
    open_runs = []
    run_prefix, run_len, run_start = "", 0, 0
    for idx, p in enumerate(paras):
        pref = _opening_prefix(p)
        if pref and pref == run_prefix:
            run_len += 1
        else:
            if run_len > OPEN_RUN_MAX:
                open_runs.append({"prefix": run_prefix, "len": run_len, "from_para": run_start + 1})
            run_prefix, run_len, run_start = pref, 1, idx
    if run_len > OPEN_RUN_MAX:
        open_runs.append({"prefix": run_prefix, "len": run_len, "from_para": run_start + 1})
    for r in open_runs:
        issues.append({
            "type": "段落开头连击",
            "detail": f"「{r['prefix']}…」开头连续 {r['len']} 段（第 {r['from_para']}-"
                      f"{r['from_para'] + r['len'] - 1} 段，上限 {OPEN_RUN_MAX}），人名/代词连击是 AI 指纹，建议换开头方式",
        })

    # A3 段落长度变异系数
    lengths = [len(re.sub(r"\s", "", p)) for p in paras]
    cv = None
    if len(lengths) >= CV_MIN_PARAS:
        mean = sum(lengths) / len(lengths)
        if mean > 0:
            std = math.sqrt(sum((x - mean) ** 2 for x in lengths) / len(lengths))
            cv = round(std / mean, 3)
            if cv < cv_floor:
                issues.append({
                    "type": "段落长度过于均匀",
                    "detail": f"段落长度变异系数 CV={cv}（下限 {cv_floor}，共 {len(lengths)} 段）——"
                              f"真人写作段落长短交错有呼吸感，过于均匀是 AI 指纹",
                })

    # B4 元文本残留（排除引号内角色台词，防止"我选择不追究"类误判）
    meta_hits = []
    text_no_quotes = re.sub(r'[\u201c\u201d\u300c\u300d][^\u201c\u201d\u300c\u300d]*[\u201c\u201d\u300c\u300d]', '', text)
    for name, pat in meta_patterns.items():
        n = len(re.findall(pat, text_no_quotes))
        if n:
            meta_hits.append({"name": name, "count": n})
    for m in meta_hits:
        issues.append({
            "type": "元文本残留",
            "detail": f"检测到「{m['name']}」×{m['count']}——模型计划/说明文字混入正文，必须删除",
        })

    return {"para_count": len(paras), "cv": cv, "open_runs": open_runs,
            "meta_residue": meta_hits, "issues": issues}


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main():
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]:
        print(__doc__)
        return 0
    as_json = False
    all_mode = False
    directory = None
    positional = []
    extras = []
    cv_floor = CV_FLOOR_DEFAULT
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
        elif a == "--extra":
            i += 1
            if i < len(args):
                extras.append(args[i])
        elif a == "--extra-file":
            i += 1
            if i < len(args):
                fp = Path(args[i])
                if not fp.exists():
                    print(f"错误: --extra-file 不存在: {fp}")
                    return 2
                for ln in fp.read_text(encoding="utf-8").splitlines():
                    s = ln.strip()
                    if s and not s.startswith("#") and "=" in s:
                        extras.append(s)
        elif a == "--cv":
            i += 1
            if i < len(args):
                try:
                    cv_floor = float(args[i])
                except ValueError:
                    print(f"错误: --cv 需要数值，收到 {args[i]}")
                    return 2
        else:
            positional.append(a)
        i += 1

    # 默认集 + 本书指纹文件自动加载 + --extra/--extra-file 手工注入
    phrases = dict(PHRASES)
    for name, pat in load_self_fingerprints().items():
        phrases.setdefault(name, pat)
    for item in extras:
        if "=" in item:
            nm, pat = item.split("=", 1)
            nm = nm.strip()
            if nm:
                phrases[nm] = pat

    # 豁免条目（支持裸词或「层级:词」前缀）
    raw_exempt = load_exemptions("check_template_density")
    exempt = set()
    for item in raw_exempt:
        exempt.add(item.split(":", 1)[-1].strip() if ":" in item else item)

    files = []
    if all_mode:
        if not directory:
            print("错误: --all 需要目录")
            return 2
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 {directory}")
            return 2
        pattern = positional[0] if positional else "*.md"
        files = sorted(p.glob(pattern), key=lambda x: x.name)
    else:
        if not positional:
            print("用法: python check_template_density.py --all <dir> [--json] | <file.md>")
            return 2
        files = [Path(positional[0])]

    per_chapter = []
    ai_flavor = {}
    rhythm = {}
    for f in files:
        text = extract_content(f)
        per_chapter.append({"chapter": f.name, "counts": count_phrases(text, phrases)})
        ai_flavor[f.name] = check_ai_flavor(text, exempt)
        rhythm[f.name] = check_rhythm(text, cv_floor, brackets_exempt=_system_panel_exempt())

    warnings = []
    for idx, row in enumerate(per_chapter):
        c = row["counts"]
        # 单章硬上限
        for name, cap in CHAPTER_HARD.items():
            if c[name] > cap:
                warnings.append({
                    "chapter": row["chapter"],
                    "type": "单章超配额",
                    "phrase": name,
                    "detail": f"「{name}」出现 {c[name]} 次（单章上限 {cap}）",
                })
        # 近三章滚动累计
        window = per_chapter[max(0, idx - 2):idx + 1]
        for name in phrases:
            if name in CHAPTER_HARD:
                continue
            total = sum(w["counts"][name] for w in window)
            if total > ROLLING_MAX:
                warnings.append({
                    "chapter": row["chapter"],
                    "type": "近三章重复",
                    "phrase": name,
                    "detail": f"「{name}」近三章累计 {total} 次（上限 {ROLLING_MAX}），窗口：{', '.join(w['chapter'] for w in window)}",
                })
        # 四层词频红线
        for v in ai_flavor[row["chapter"]]["violations"]:
            warnings.append({
                "chapter": row["chapter"],
                "type": f"去AI腔·{v['level']}",
                "phrase": v["word"],
                "detail": f"{v['level']}「{v['word']}」共 {v['count']} 次（上限 {v['cap']}）",
            })
        # 段落节奏指纹
        for issue in rhythm[row["chapter"]]["issues"]:
            warnings.append({
                "chapter": row["chapter"],
                "type": f"节奏指纹·{issue['type']}",
                "phrase": issue["type"],
                "detail": issue["detail"],
            })

    if as_json:
        print(json.dumps({
            "per_chapter": per_chapter,
            "ai_flavor": ai_flavor,
            "rhythm": rhythm,
            "warnings": warnings,
        }, ensure_ascii=False, indent=2))
    else:
        print("\n" + "=" * 64)
        print("模板句密度 + AI 味指纹检查报告（fanqie-novel · 去 AI 味）")
        print("=" * 64)
        header = "章节".ljust(26) + "".join(name[:6].ljust(9) for name in phrases)
        print(header)
        print("-" * 64)
        for row in per_chapter:
            line = row["chapter"][:24].ljust(26)
            line += "".join(str(row["counts"][name]).ljust(9) for name in phrases)
            print(line)
        print("-" * 64)

        # 四层词频双口径
        print("\n【去 AI 腔四层词频（每章判罚 + 每千字参考）】")
        for name, af in ai_flavor.items():
            d = af["density_per_k"]
            print(f"  {name[:24]}")
            print(f"    禁止词 {sum(af['forbidden'].values())} 次（{d['forbidden_per_k']}/千字） | "
                  f"高频词 {af['high_freq_total']} 次（{d['high_freq_per_k']}/千字，上限 {HIGH_FREQ_CAP}） | "
                  f"警报词 {af['alert_total']} 次（{d['alert_per_k']}/千字，上限 {ALERT_CAP}） | "
                  f"正文 {d['total_chars']} 字")
            hits = {**af["forbidden"], **{k: v for k, v in af["zero_patterns"].items()}}
            hit_detail = "、".join(f"{w}×{n}" for w, n in hits.items() if n)
            if hit_detail:
                print(f"    命中明细：{hit_detail}")

        # 段落节奏指纹
        print("\n【段落节奏指纹（真人基准：开头多样、长短交错）】")
        for name, rh in rhythm.items():
            cv_str = str(rh["cv"]) if rh["cv"] is not None else "样本不足"
            print(f"  {name[:24]}  段落数 {rh['para_count']}  长度CV {cv_str}（下限 {cv_floor}）  "
                  f"开头连击 {len(rh['open_runs'])} 处  元文本残留 {len(rh['meta_residue'])} 处")

        if warnings:
            print(f"\n⚠️ 发现 {len(warnings)} 处报警：")
            for w in warnings:
                print(f"  [{w['type']}] {w['chapter']} · {w['detail']}")
        else:
            print("\n✅ 未检测到模板句密度 / AI 味指纹越界。")

    # 超阈值即退回，使用非零退出码作为自动硬闸。
    return 1 if warnings else 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    sys.exit(main())
