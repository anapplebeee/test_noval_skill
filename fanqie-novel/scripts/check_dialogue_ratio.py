# -*- coding: utf-8 -*-
"""对话占比检查（fanqie-novel · 诊断 WARN）

用途：统计每章「对话文字」占比。默认 **WARN 诊断**（退出码 0），不作跨题材 HARD。
内置热书正样本反测：约 57% 真热章低于 25%——禁止用本指标逼模型硬补对白。

参考区间（成长/商战向常见，非硬闸）：文戏 25%-60%，战斗/追逐可低至 15%，全书均值约 30-50%。
升 HARD：本脚本 `--strict`，或 book-config 显式升闸 + 证据卡（见 references/45）。

统计口径：
  - 对话 = 中文引号（「」『』“ ”‘ ’）包裹的文字 + 引号内换行续写
  - 正文总字数 = 去除空白/章节标题后的有效字符数
  - 面板读数（〔HP：xxx〕）、弹幕、直播评论等「引用块」不计入对话（它们是 UI，不是人物台词）

用法：
  python check_dialogue_ratio.py --all novel/chapters --book-dir novel
  python check_dialogue_ratio.py --all novel/chapters --min 25 --max 60 --json
  python check_dialogue_ratio.py --all novel/chapters --strict   # 升 HARD，异常退出 1

退出码：默认无异常 → 0（告警仍打印）；--strict 且存在超区间章 → 1；参数/路径错误 → 2。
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
    strict = "--strict" in args
    lo, hi = 25, 60
    directory = None
    pattern = "*.md"
    files = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--json", "--strict"):
            pass
        elif a == "--min" and i + 1 < len(args):
            lo = int(args[i + 1]); i += 1
        elif a == "--max" and i + 1 < len(args):
            hi = int(args[i + 1]); i += 1
        elif a == "--all":
            directory = args[i + 1] if i + 1 < len(args) else None
            i += 1
        elif a == "--book-dir" and i + 1 < len(args):
            # 仅用于解析豁免路径语义；本脚本不写书稿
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
        print("用法: python check_dialogue_ratio.py <章节文件|--all 目录> [--min 25 --max 60] [--strict] [--json]")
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

    mode = "HARD(--strict)" if strict else "WARN(默认)"
    if as_json:
        print(json.dumps({"rows": rows, "warnings": bad, "阈值": [lo, hi],
                          "mode": mode, "strict": strict},
                         ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print(f"对话占比检查报告（fanqie-novel · {mode} · 按 Profile 裁决）")
        print("=" * 72)
        print(f"{'章节':<6}{'总字数':<10}{'对话字数':<10}{'占比':<8}判定")
        print("-" * 72)
        for r in rows:
            floor = 15 if r["战斗章"] else lo
            ok = "✅" if floor <= r["占比"] <= hi else "⚠️"
            tag = "（战斗章）" if r["战斗章"] else ""
            print(f"ch{r['章']:<5}{r['总字数']:<10}{r['对话字数']:<10}{r['占比']}%  {ok}{tag}")
        print("-" * 72)
        print(f"参考区间: {lo}%-{hi}%（成长向常见，非跨题材硬闸）；战斗/动作可低至 15%")
        if bad:
            print("⚠️ 对话占比异常（诊断，禁止硬补对白）: " + "、".join(
                f"ch{r['章']}({r['占比']}%)" for r in bad))
            print("   先判断章节类型（独处/动作/疗愈可低）；再查对话行动是否缺失。升闸须 book-config 证据卡。")
        else:
            print("✅ 全部章节对话占比在参考区间内。")
    if strict and bad:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
