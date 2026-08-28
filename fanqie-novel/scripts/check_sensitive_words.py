#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
安全审核词扫描脚本（fanqie-novel · 审核预检专项）

扫描章节正文中可能触发平台安全审核的违规词/引流词/联系方式，按分类报告位置。
用于提交签约、推荐评估、上架前的「安全审核预检」——安全审核不通过不计评估次数，
但改稿伤节奏，写完全章才发现违规成本最高，因此本脚本作为阶段 6 的强制前置硬闸。

词库来源与维护：
  默认词库 `scripts/sensitive_words.txt`（分类格式，见文件头部说明）。
  这是**种子词库 + 用户自维护**：番茄官方《内容安全规范》动态更新，任何阈值
  以番茄作家助手最新公告为准；本书/平台新增违规形态请直接往词库追加行。
  本书专属补充可用 `--extra` 追加（不修改默认词库）。

白名单（误报豁免）：
  子串匹配会误伤正常词（如「弹药」匹配到军事情景、「口交」命中「路口交通」）。
  默认探测 `novel/settings/sensitive-allow.txt`（每行一个豁免词/短语，`#` 为注释），
  也可用 `--allow <file>` 显式指定。命中词或命中原文在清单中 → 该处豁免，不进入报告。
  豁免仅用于「确认无害的正常用词」，违规词请改正文或改词库，不要无脑白名单。

用法：
  # 扫描单章
  python check_sensitive_words.py novel/chapters/volume-1/chapter-01.md

  # 批量扫描整个目录（默认 *.md）
  python check_sensitive_words.py --all novel/chapters/volume-1/

  # 指定模式 / 追加本书专属词 / 指定词库文件 / 指定豁免清单
  python check_sensitive_words.py --all novel/chapters/ "chapter-*.md" --extra "我的微信号"
  python check_sensitive_words.py --all novel/chapters/volume-1/ --list scripts/sensitive_words.txt
  python check_sensitive_words.py --all novel/chapters/volume-1/ --allow novel/settings/sensitive-allow.txt

  # 机器可读输出
  python check_sensitive_words.py --all novel/chapters/volume-1/ --json

退出码：发现任何命中 → 1（阻断提交/评估）；未命中 → 0。
"""

import io
import os
import json
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

DEFAULT_LIST = Path(__file__).resolve().parent / "sensitive_words.txt"


def extract_content(file_path: Path) -> str:
    """提取正文（跳过章节标题行与 scratchpad/变更记录等元信息）。"""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    content = re.sub(r"<scratchpad>.*?</scratchpad>", "", content, flags=re.DOTALL)
    lines = content.split("\n")
    start = 0
    for i, line in enumerate(lines):
        if line.startswith("#") and ("章" in line or "Chapter" in line or "chapter" in line):
            start = i + 1
            break
    return "\n".join(lines[start:])


def load_wordlist(path: Path):
    """解析分类词库文件。

    格式（行）：空行跳过；`#` 开头为注释；`[分类名]` 开始新分类；
    其余每行一个词；以 `r:` 开头的行按正则处理（用于模糊匹配），
    其余按纯文本子串匹配（大小写不敏感）。
    返回 {分类: [(词, 是否正则), ...]}
    """
    categories = {}
    current = "未分类"
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\[(.+)\]$", line)
        if m:
            current = m.group(1)
            categories.setdefault(current, [])
            continue
        if line.startswith("r:"):
            categories.setdefault(current, []).append((line[2:].strip(), True))
        else:
            categories.setdefault(current, []).append((line, False))
    if "未分类" not in categories:
        categories["未分类"] = []
    return categories


def load_allowlist(path: Path) -> set:
    """解析豁免清单：每行一个豁免词/短语，`#` 注释，空行跳过。"""
    allow = set()
    if not path.exists():
        return allow
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            allow.add(line)
    return allow


def find_default_allowlist():
    """按常见相对路径探测本书豁免清单。"""
    candidates = []
    if os.environ.get("FANQIE_BOOK_DIR"):
        candidates.append(Path(os.environ["FANQIE_BOOK_DIR"]) / "settings" / "sensitive-allow.txt")
    candidates += [
        Path("novel/settings/sensitive-allow.txt"),
        Path("sensitive-allow.txt"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def scan_text(text: str, categories: dict, allow: set = None) -> list:
    """返回 [{分类, 词, 正则, 次数, 行号}...]；命中词或命中原文在豁免清单中则跳过。"""
    allow = allow or set()
    hits = []
    lines = text.split("\n")
    for cat, items in categories.items():
        for word, is_regex in items:
            if not word:
                continue
            if word in allow:
                continue
            if is_regex:
                try:
                    pat = re.compile(word, re.IGNORECASE)
                except re.error:
                    continue
                for lineno, line in enumerate(lines, 1):
                    for m in pat.finditer(line):
                        matched = m.group(0)
                        if matched in allow:
                            continue
                        hits.append({
                            "分类": cat, "词": word, "正则": True,
                            "原文": matched, "行": lineno, "行文": line.strip()[:60],
                        })
            else:
                low = word.lower()
                for lineno, line in enumerate(lines, 1):
                    idx = line.lower().find(low)
                    while idx != -1:
                        matched = line[idx:idx + len(word)]
                        if matched in allow:
                            idx = line.lower().find(low, idx + len(word))
                            continue
                        hits.append({
                            "分类": cat, "词": word, "正则": False,
                            "原文": matched, "行": lineno,
                            "行文": line.strip()[:60],
                        })
                        idx = line.lower().find(low, idx + len(word))
    return hits


def main():
    as_json = False
    all_mode = False
    directory = None
    pattern = "*.md"
    list_path = DEFAULT_LIST
    allow_path = None
    extras = []
    positional = []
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
        elif a == "--pattern":
            i += 1
            if i < len(args):
                pattern = args[i]
        elif a == "--list":
            i += 1
            if i < len(args):
                list_path = Path(args[i])
        elif a == "--extra":
            i += 1
            if i < len(args):
                extras.append(args[i])
        elif a == "--allow":
            i += 1
            if i < len(args):
                allow_path = Path(args[i])
        else:
            positional.append(a)
        i += 1

    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0

    if all_mode and directory is None:
        print("错误: --all 需要目录路径")
        return 2
    if not all_mode and not positional:
        print("用法:")
        print("  扫描单章:      python check_sensitive_words.py <章节文件> [--json]")
        print("  批量扫描目录:  python check_sensitive_words.py --all <目录> [pattern] [--json]")
        print("  指定词库:      --list scripts/sensitive_words.txt")
        print("  追加本书词:    --extra \"词\"（可重复）")
        print("  豁免清单:      --allow novel/settings/sensitive-allow.txt（默认自动探测该书文件）")
        return 2

    if not list_path.exists():
        print(f"错误: 词库文件不存在 - {list_path}")
        return 2
    categories = load_wordlist(list_path)
    for extra in extras:
        if extra.strip():
            categories.setdefault("本书专属", []).append((extra.strip(), False))

    # 豁免清单：显式 --allow > 自动探测 novel/settings/sensitive-allow.txt
    if allow_path is None:
        allow_path = find_default_allowlist()
    allow = load_allowlist(allow_path) if allow_path is not None else set()

    files = []
    if all_mode:
        p = Path(directory)
        if not p.exists():
            print(f"错误: 目录不存在 - {directory}")
            return 2
        files = sorted(p.glob(pattern), key=lambda x: x.name)
    else:
        files = [Path(positional[0])]

    report = {"scanned": [], "hits": [], "summary": {}}
    for f in files:
        if not f.exists():
            report["scanned"].append({"file": str(f), "exists": False})
            continue
        text = extract_content(f)
        hits = scan_text(text, categories, allow)
        report["scanned"].append({"file": str(f), "exists": True, "hits": len(hits)})
        for h in hits:
            h["file"] = str(f)
            report["hits"].append(h)

    total = len(report["hits"])
    by_cat = {}
    for h in report["hits"]:
        by_cat[h["分类"]] = by_cat.get(h["分类"], 0) + 1
    report["summary"] = {"files": len(files), "total_hits": total, "by_category": by_cat}

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("\n" + "=" * 64)
        print("安全审核预检报告（fanqie-novel）")
        print("=" * 64)
        if not report["hits"]:
            print(f"\n✅ 扫描 {len(files)} 个文件，未命中违规词。")
            print(f"   词库：{list_path.name}（{sum(len(v) for v in categories.values())} 条）")
        else:
            print(f"\n⚠️  共 {total} 处命中，分布在 {len(by_cat)} 个分类：")
            for cat, n in by_cat.items():
                print(f"   - [{cat}] {n} 处")
            print()
            for h in report["hits"]:
                mark = f"[正则] {h['词']}" if h["正则"] else f"「{h['词']}」"
                print(f"  {h['file'].split(chr(92))[-1].split('/')[-1]}:{h['行']}  {h['分类']} · {mark} → {h['行文']}")
        print("-" * 64)
        if total:
            print("处理建议：")
            print("  1. 属于剧情必需（如反派台词引用）→ 用谐音/省略/语境处理并人工确认")
            print("  2. 无法确认的 → 修改表达后重扫，直到 0 命中再提交")
            print("  3. 词库本身过时 → 按番茄作家助手最新《内容安全规范》补充 scripts/sensitive_words.txt")
            print("  ⚠️ 注意：本脚本是预检工具，最终以平台人工/系统审核为准。")

    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
