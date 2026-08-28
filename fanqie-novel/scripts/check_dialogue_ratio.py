# -*- coding: utf-8 -*-
"""对话占比检查（fanqie-novel · 去 AI 味）

用途：番茄文风硬指标——文戏章对话占比 25%-60%（默认），前 3 章 ≥25% 硬线、全书均值参考 30-50%，战斗章下限放宽 15%。
本脚本统计每章正文中「对话文字」占正文总字数的比例，低于 25% 或高于 60% 告警。

统计口径：
  - 对话 = 中文引号（「」『』“ ”‘ ’）包裹的文字 + 引号内换行续写
  - 正文总字数 = 去除空白/章节标题后的有效字符数
  - 面板读数（〔HP：xxx〕）、弹幕、直播评论等「引用块」不计入对话（它们是 UI，不是人物台词）
  - 战斗章豁免：含面板战斗读数/战斗动作词密集的章（HP：/LV/击杀/掉落/暴击/斧/枪/扑/撕/撞/缠/咬/爪 等
    ≥ 8 次命中），对话下限放宽至 15%——战斗以动作推进，低对话是正常节奏变化；纯文戏章
    低于 25% 才告警（叙述过长、对话驱动不足）

用法：
  # 扫描整卷
  python check_dialogue_ratio.py --all X:\\doc\\novel\\chapters

  # 指定阈值（默认 25 / 60，前 3 章可用更严：--min 30）
  python check_dialogue_ratio.py --all novel/chapters/ --min 25 --max 60

  # 机器可读
  python check_dialogue_ratio.py --all novel/chapters/ --json

退出码：发现低于下限或高于上限的章 → 1；无 → 0。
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


def _exempted(name: str, exempt: set) -> bool:
    """文件名是否在豁免集（兼容 ch05 / ch05.md 写法）。"""
    base = name[:-3] if name.lower().endswith(".md") else name
    return name in exempt or base in exempt or base.lower() in {x.lower() for x in exempt}


QUOTE_RE = re.compile(r"[「“『‘]([^」”』’]*)[」”』’]")
CHAPTER_RE = re.compile(r"(?im)^\s*第\s*(\d+)\s*[章回话卷]\s*")
FILE_RE = re.compile(r"(?i)(?:ch|chapter|第)[_\s-]*(\d+)")
BATTLE_MARKERS = ["HP：", "LV", "击杀", "掉落", "暴击", "斧", "枪口", "子弹", "怪物", "诡异·",
                  "血条", "扑过来", "撕开", "撞", "缠", "咬", "爪", "惨叫", "黑水"]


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
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith("#") and ("第" in s and "章" in s or "章" in s):
            kept.append(line)
            continue
        if s.startswith("#"):
            continue
        kept.append(line)
    return "\n".join(kept)


def count_dialogue(text: str) -> int:
    return sum(len(m.group(1)) for m in QUOTE_RE.finditer(text))


def count_total(text: str) -> int:
    t = re.sub(r"\s", "", text)
    return len(t)


def is_battle_chapter(text: str) -> bool:
    hits = sum(1 for m in BATTLE_MARKERS if m in text)
    return hits >= 8


def main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    as_json = "--json" in args
    lo, hi = 25, 60
    directory = None
    pattern = "*.md"
    files = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            pass
        elif a == "--min" and i + 1 < len(args):
            lo = int(args[i + 1]); i += 1
        elif a == "--max" and i + 1 < len(args):
            hi = int(args[i + 1]); i += 1
        elif a == "--all":
            directory = args[i + 1] if i + 1 < len(args) else None
            i += 1
        elif a == "--pattern" and i + 1 < len(args):
            pattern = args[i + 1]; i += 1
        elif a.startswith("--"):
            pass
        else:
            files.append(a)
        i += 1

    if directory:
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 - {directory}")
            return 2
        files = sorted(p.glob(pattern), key=lambda x: x.name)
    if not files:
        print("用法: python check_dialogue_ratio.py <章节文件|--all 目录> [--min 25 --max 60] [--json]")
        return 2

    rows = []
    for f in files:
        if not f.exists():
            continue
        text = extract_content(f)
        total = count_total(text)
        if total == 0:
            continue
        dia = count_dialogue(text)
        ratio = round(dia / total * 100, 1)
        battle = is_battle_chapter(text)
        rows.append({
            "章": find_chapter_no(f, text),
            "file": str(f),
            "总字数": total,
            "对话字数": dia,
            "占比": ratio,
            "战斗章": battle,
        })

    rows.sort(key=lambda r: r["章"])
    exempt = load_exemptions("check_dialogue_ratio")
    bad = [r for r in rows
           if (r["占比"] < (15 if r["战斗章"] else lo) or r["占比"] > hi)
           and not _exempted(Path(r["file"]).name, exempt)]

    if as_json:
        print(json.dumps({"rows": rows, "warnings": bad, "阈值": [lo, hi]},
                         ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print("对话占比检查报告（fanqie-novel · 番茄文风硬指标）")
        print("=" * 72)
        print(f"{'章节':<6}{'总字数':<10}{'对话字数':<10}{'占比':<8}判定")
        print("-" * 72)
        for r in rows:
            floor = 15 if r["战斗章"] else lo
            ok = "✅" if floor <= r["占比"] <= hi else "⚠️"
            tag = "（战斗章）" if r["战斗章"] else ""
            print(f"ch{r['章']:<5}{r['总字数']:<10}{r['对话字数']:<10}{r['占比']}%  {ok}{tag}")
        print("-" * 72)
        print(f"参考区间: 25%-60%（番茄文风 DNA；全书均值参考 30-50%）；文戏章告警线 {lo}%，战斗章放宽至 15%，上限 {hi}%")
        if bad:
            print("⚠️ 对话占比异常章: " + "、".join(f"ch{r['章']}({r['占比']}%)" for r in bad))
            print("   <25%(文戏) 或 <15%(战斗) = 叙述过长、对话驱动不足；>60% = 纯对话灌水、缺场景动作")
        else:
            print("✅ 全部章节对话占比在合理区间。")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
