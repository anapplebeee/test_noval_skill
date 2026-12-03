# -*- coding: utf-8 -*-
"""动词悬空 / 话题悬空病句扫描（fanqie-novel · 去 AI 味）

用途：拦截「宾语前置为话题，句尾及物动词悬空」类病句。
典型案例（ch04:183 原文，已修）：
    ❌ 「这灰雾里的规则，有人在设。」 ——「设」是强及物动词，句尾悬空无宾语，且「规则」与「设」搭配生硬
    ✅ 「这灰雾里的规则，是有人设下的局。」 ——动宾完整，收束短句节奏不变

检测模式（均为高置信特征）：
  模式 1 强及物悬空：句尾「在(设|布|立|埋|设计|布置|安排)」+ 句号/感叹号
          → 「……，有人在设。」「有人在设计。」
          （画/写/做/准备/装/挂/贴/刻/摆 等可作不及物动词，第十六轮已移出强及物表）
  模式 2 话题悬空：段内「名词短语，+（有人|有东西|有什么|它|他|她）+在+强及物动词」+ 句号
          → 「这套规则，它在设。」
  模式 3 动宾搭配硬伤：「规则/规矩/条例」与「设/布置」共现（规则配「立/定/布」，陷阱/局配「设」）
  模式 5 静态+位移时态矛盾：同句「站/立/躺/坐/蹲着」后接「拖着/擦着/挪着/走着」等持续位移
          → 「站着一个轮廓……擦着地面走」❌ → 「有个影子……正贴着地面挪」✅
  模式 6 省略过度（提示级）：原因短句 + 强及物动词（读/写/算/数/记/抄/查/认/辨/译）
          「不/得+补语」结尾且无宾语 → 提示补宾语；固定搭配白名单豁免（看不清/打不动/扛不住…）
          → 「雾太厚，读不全。」⚠ → 「雾太厚，那三行字一个字都读不出来。」✅

豁免机制（--allow 关键词）：刻意断句风格（如秦无夜式台词「灰雾不是天灾。是有东西在挑。」）——
  对白引号内的命中默认降级为「提示」（不阻断），叙述句命中默认「告警」。

用法：
  python check_dangling_verb.py --all X:\\doc\\novel\\chapters        # 扫描整卷
  python check_dangling_verb.py novel/chapters/ch04.md                # 单章
  python check_dangling_verb.py --all novel/chapters/ --allow "是有人设下的"  # 豁免误报片段
  python check_dangling_verb.py --all novel/chapters/ --json

退出码：叙述句命中 → 1（需修复）；仅对白提示 → 0。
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

CHAPTER_RE = re.compile(r"(?im)^\s*#*\s*第\s*(\d+)\s*[章回话卷]")
FILE_RE = re.compile(r"(?i)(?:ch|chapter|第)[_\s-]*(\d+)")
# 强及物动词：句尾无宾语基本必为悬空
# 只保留「不能单独作不及物动词」的动词：画/写/做/准备/装/挂/贴/刻/摆 等在
# 「有人……在画。」里是合法不及物用法，第十六轮从强及物表移除（见报告 §五）。
STRONG_VERBS = "设|布|立|埋|设计|布置|安排"
END_PAT = re.compile(rf"在\s*(?:{STRONG_VERBS})[。！！]")
TOPIC_PAT = re.compile(
    rf"([\u4e00-\u9fa5A-Za-z0-9]{{2,12}})\s*[，,]\s*(?:有人|有东西|有什么|它|他|她)\s*在\s*(?:{STRONG_VERBS})[。！！]"
)
PAIR_PAT = re.compile(r"(?:规则|规矩|条例|禁令)\s*[^。！？]{0,12}(?:设|布置)\s*(?:下|好|了)?")
# 模式 5：静态体「站着/立着…」同句接持续位移「拖着/擦着/挪着…」（中间无转换词「起来/起身」）
STANCE_PAT = re.compile(
    r"(?:站|立|躺|坐|蹲)着(?!起)[^，。！？]{0,8}[，,][^。！？]{0,12}(?:拖|擦|挪|走|跑|爬|移)(?:着|地|过去|过来|上前)"
)
# 模式 6：省略过度——原因短句 + 「强及物动词+不/得+补语」结尾且无宾语。
# 第一人称 POV 省略主语合法（看不懂/扛不住），但强及物动词（读/写/算/数/记/抄/查/认/辨/译）
# 无固定搭配义项，缺宾语即悬空 → 提示级（提示补宾语，不阻断）。
OMIT_PAT = re.compile(
    r"[，,]\s*(?:读|写|算|数|记|抄|查|认|辨|译)[^。！？]{0,3}(?:不|得)[^。！？]{0,2}[。！]"
)
# 合法固定搭配白名单（V+不+补语 已成词，豁免）
OMIT_OK = (
    "看不清", "看不见", "听不清", "听不见", "听不懂", "听不到", "打不过", "打不动",
    "跑不动", "走不动", "撑不住", "扛不住", "追不上", "拦不住", "躲不开", "藏不住",
    "睡不着", "说不清", "想不通", "咽不下", "拿不下", "等不到", "瞒不住", "防不住",
)

QUOTE_RE = re.compile(r"[「“『‘]([^」”』’]*)[」”』’]")
PAIR_OBJ_RE = re.compile(r"^(?:的)?(?:局|计|陷阱|阵|套|法|下)")


def check_pair(pat, line: str, m, allow: set):
    """动宾搭配检测：规则/规矩/条例/禁令 配『设』为硬伤，
    但『设下的局/设计的陷阱』动宾完整则豁免；『X要V，Y要V』排比降级为提示。"""
    seg = m.group(0)
    if any(a in seg for a in allow):
        return None
    if PAIR_OBJ_RE.match(line[m.end():m.end() + 8]):
        return None
    if "要" in seg and re.search(r"要[^，。]{0,6}，[^，。]{0,6}要", line):
        return {
            "类型": "动宾搭配(排比)",
            "原文": seg,
            "行": 0,
            "对白": False,
            "提示": True,
            "行文": line.strip()[:60],
        }
    return {
        "类型": "动宾搭配",
        "原文": seg,
        "行": 0,
        "对白": False,
        "行文": line.strip()[:60],
    }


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


def in_quote(line: str, start: int) -> bool:
    """判断命中位置是否位于对话引号内。"""
    depth = 0
    for m in QUOTE_RE.finditer(line):
        if m.end() <= start:
            depth += 1
        elif m.start() < start < m.end():
            return True
    return False


def scan_line(lineno: int, line: str, allow: set):
    hits = []
    for pat, ptype in ((END_PAT, "强及物悬空"), (TOPIC_PAT, "话题悬空"),
                       (STANCE_PAT, "静态位移矛盾")):
        for m in pat.finditer(line):
            seg = m.group(0)
            if any(a in seg for a in allow):
                continue
            quoted = in_quote(line, m.start())
            hits.append({
                "类型": ptype,
                "原文": seg,
                "行": lineno,
                "对白": quoted,
                "行文": line.strip()[:60],
            })
    # 「不是A。是B。」是合法的否定—肯定对举修辞，属于风格选择而非语法缺陷，
    # 第十四轮把它作为缺陷规则属误分类，第十六轮移除（见报告 §五）。
    for m in OMIT_PAT.finditer(line):
        seg = m.group(0)
        if any(a in seg for a in allow):
            continue
        if any(ok in seg for ok in OMIT_OK):
            continue
        quoted = in_quote(line, m.start())
        hits.append({
            "类型": "省略过度(提示)",
            "原文": seg,
            "行": lineno,
            "对白": quoted,
            "提示": True,
            "行文": line.strip()[:60],
        })
    for m in PAIR_PAT.finditer(line):
        h = check_pair(PAIR_PAT, line, m, allow)
        if h:
            h["行"] = lineno
            hits.append(h)
    return hits


def main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    as_json = "--json" in args
    allow = set()
    files = []
    directory = None
    pattern = "*.md"
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            pass
        elif a == "--allow" and i + 1 < len(args):
            allow.add(args[i + 1]); i += 1
        elif a == "--all":
            directory = args[i + 1] if i + 1 < len(args) else None
            i += 1
        elif a == "--pattern" and i + 1 < len(args):
            pattern = args[i + 1]; i += 1
        elif a.startswith("--"):
            pass
        else:
            files.append(Path(a))
        i += 1

    if directory:
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 - {directory}")
            return 2
        files = sorted(p.glob(pattern), key=lambda x: x.name)
    if not files:
        print("用法: python check_dangling_verb.py <章节文件|--all 目录> [--allow 片段] [--json]")
        return 2

    # 豁免登记文件并入 allow（书稿侧人工确认后登记）
    allow |= load_exemptions("check_dangling_verb")

    all_hits = []
    for f in files:
        if not f.exists():
            continue
        no = find_chapter_no(f, f.name)
        for lineno, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for h in scan_line(lineno, line, allow):
                h["章"] = no
                h["file"] = str(f)
                all_hits.append(h)

    narr = [h for h in all_hits if not h["对白"] and not h.get("提示")]
    if as_json:
        print(json.dumps({"hits": all_hits, "叙述命中": len(narr)}, ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print("动词悬空 / 话题悬空病句扫描报告（fanqie-novel · 去 AI 味）")
        print("=" * 72)
        if not all_hits:
            print("✅ 未检测到悬空病句。")
        for h in all_hits:
            if h["对白"]:
                tag = "对白·提示"
            elif "排比" in h["类型"]:
                tag = "排比·提示"
            elif h.get("提示"):
                tag = "省略·提示"
            else:
                tag = "叙述·告警"
            print(f"  ch{h['章']}:{h['行']} [{h['类型']}] {h['原文']}  （{tag}）")
            print(f"        {h['行文']}")
        print("-" * 72)
        print(f"叙述句命中 {len(narr)} 处（必须修复：补宾语或改『是……的』结构）；提示 "
              f"{len(all_hits) - len(narr)} 处（刻意断句/排比风格可豁免，误报用 --allow 片段）")
    return 1 if narr else 0


if __name__ == "__main__":
    sys.exit(main())
