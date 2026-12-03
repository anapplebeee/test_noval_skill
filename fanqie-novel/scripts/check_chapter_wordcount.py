#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄小说章节字数检查脚本（fanqie-novel 版）

检查指定章节文件的汉字正文字数，低于 min 或高于 max 时提示需要扩充 / 精简。

字数红线来源优先级（以 SKILL.md 机器门禁表和 book-config.template.md §八 为准）：
  1. 命令行 --min / --max 显式指定（最高）
  2. book-config.md 字数红线（自动读取，兼容旧式「§八 章节字数红线」与新式「§二 完读策略与字数红线」，脚本不得写死 3000/5000）
  3. 内置默认值（下限 1000 / 不检查上限）。

依据分类：【外部权威】番茄小说官方帮助中心「章节字数至少 1000 字，至多 50000 字，
否则无法发布」。1000 只是平台可上架下限，**不参与质量判定**——它不说明章节好坏，
只说明能否发布。本项目建议区间（约 2000–4000 汉字/章）写在 book-config 的字数红线里，
是【本项目约定，非质量标准】，不得计入缺陷指标，也不得反过来用于推导阈值。

特性：
  - 自动剥离 Markdown 标记与元信息（# 标题、粗体、链接、scratchpad 等）
  - 仅统计正文中文字符（\u4e00-\u9fff），排除标点
  - 支持单章 / 整目录批量 / 机器可读 JSON 输出
  - 自动探测 novel/settings/book-config.md 读取字数红线
  - Windows 控制台编码自动修复

用法：
  # 检查单章（自动读 book-config，未配置则用平台下限 1000）
  python check_chapter_wordcount.py novel/chapters/volume-1/chapter-01.md

  # 指定 book-config 路径
  python check_chapter_wordcount.py --all novel/chapters/volume-1/ --config novel/settings/book-config.md

  # 显式覆盖上下限（仍可被 book-config 之外的命令行覆盖）
  python check_chapter_wordcount.py novel/chapters/volume-1/chapter-01.md 3000 5000

  # 机器可读输出
  python check_chapter_wordcount.py --all novel/chapters/volume-1/ --json
"""

import io
import json
import re
import sys
import os
from pathlib import Path

# 豁免登记文件：书稿侧 novel/settings/check-exemptions.md（人工确认后登记；先确认、后豁免）
def _cli_book_dir():
    """CLI 显式 --book-dir 优先（多书并存防串台；v1.3.6 实测缺陷修复）。"""
    for i, a in enumerate(sys.argv):
        if a == "--book-dir" and i + 1 < len(sys.argv):
            return Path(sys.argv[i + 1])
        if a.startswith("--book-dir="):
            return Path(a.split("=", 1)[1])
    return None


def _default_book_dir():
    """优先级：--book-dir > 环境变量 FANQIE_BOOK_DIR > 仓库内 novel/。"""
    cli = _cli_book_dir()
    if cli:
        return cli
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
    """文件名是否在豁免集（兼容 ch05 / ch05.md / 001-裁员通知.md 写法）。"""
    base = name[:-3] if name.lower().endswith(".md") else name
    return name in exempt or base in exempt or base.lower() in {x.lower() for x in exempt}


# 修复 Windows 控制台编码问题
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

DEFAULT_MIN = 1000
DEFAULT_MAX = None  # None 表示不检查上限；fanqie 红线建议传 5000


def count_chinese_words(text: str) -> int:
    """统计中文字数（排除标点符号和 Markdown / 元信息标记）。"""
    # 移除写作过程残留的元信息块（scratchpad / 变更记录 / 批注）
    text = re.sub(r"<scratchpad>.*?</scratchpad>", "", text, flags=re.DOTALL)
    text = re.sub(r">\s*作品层级：.*?(\n|$)", "", text)
    text = re.sub(r">\s*变更记录.*?(\n|$)", "", text)

    # 移除 Markdown 标记
    text = re.sub(r"#{1,6}\s*", "", text)            # 标题
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)      # 粗体
    text = re.sub(r"\*(.*?)\*", r"\1", text)          # 斜体
    text = re.sub(r"~~(.*?)~~", r"\1", text)          # 删除线
    text = re.sub(r"`(.*?)`", r"\1", text)            # 行内代码
    text = re.sub(r"\[(.*?)\]\(.*?\)", r"\1", text)   # 链接

    # 统计中文字符（汉字）
    chinese_chars = re.findall(r"[\u4e00-\u9fff]", text)
    return len(chinese_chars)


def extract_content_from_chapter(file_path: Path) -> str:
    """从章节文件中提取正文（跳过开头的章节标题行）。"""
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    content_start = 0
    for i, line in enumerate(lines):
        # 跳过 chapter-NN.md 一级标题或「第XX章」形式的章节标题行
        if line.startswith("#") and ("章" in line or "Chapter" in line or "chapter" in line):
            content_start = i + 1
            break

    return "\n".join(lines[content_start:])


def parse_wordcount_config(text: str):
    """从 book-config.md 文本解析字数红线的下限 / 上限。

    小节定位兼容两种结构：
      - 旧式集中式：`## 八、章节字数红线`（含「章节字数红线」字样）
      - 新式分离式：`## 二、完读策略与字数红线`（含「字数红线」字样，正文形如
        「每章 1500–2400 字（文戏轻章 ≥1400；战斗高潮章可至 2500 须标注特例）」）

    返回 (min, max)，解析不到的维度为 None。
    匹配策略（按优先级）：
      1. 显式「下限：3500」/「上限：5500」
      2. 「默认 3000 / 5000」形式
      3. 区间写法「1500–2400」「3000-5000」「3500~5500」（含全角短横 –）
      4. 小节内所有 3-5 位整数兜底（第一个 = 下限，第二个 = 上限）
    """
    lines = text.split("\n")
    # 定位「字数红线」小节（兼容「章节字数红线」与「完读策略与字数红线」两种标题）；
    # 注意：含「字数红线」的正文行（如「每章字数红线：硬下限 1500 / 上限 2400」）
    # 必须纳入 section，否则真实红线丢失，兜底会把年份（如 2026）当上限。
    section_lines = []
    capture = False
    for line in lines:
        if "字数红线" in line:
            capture = True
            # 标题行本身不入 section，但携带红线的正文行（以 -/*/纯文本开头）入
            stripped = line.strip()
            if stripped.startswith(("-", "*")) or (not stripped.startswith("## ") and not stripped.startswith("# ")):
                section_lines.append(line)
            continue
        if capture and line.startswith("## ") and "字数" not in line:
            break
        if capture:
            section_lines.append(line)
    if not section_lines:
        return None, None
    section = "\n".join(section_lines)
    # 预处理：去除 Markdown 粗体标记，避免 ** 干扰数字捕获（如 **2000 / 3000**）
    section = section.replace("**", "")

    lo = hi = None

    # 写法1a：合并格式「下限/上限：2000 / 3000」「下限上限 2000/3000」
    m_comb = re.search(r"下限\s*/\s*上限[：:=]?\s*(\d{3,5})\s*/\s*(\d{3,5})", section)
    if m_comb:
        lo = int(m_comb.group(1))
        hi = int(m_comb.group(2))

    # 写法1b：分离格式「下限：3500」「上限：5500」（下限、上限可分别出现）
    if lo is None:
        m_lo = re.search(r"下限[：:=]?\s*(\d{3,5})", section)
        if m_lo:
            lo = int(m_lo.group(1))
    if hi is None:
        m_hi = re.search(r"上限[：:=]?\s*(\d{3,5})", section)
        if m_hi:
            hi = int(m_hi.group(1))

    # 写法2：模板默认写法「（本skill默认 3000 / 5000）」
    if lo is None or hi is None:
        m_def = re.search(r"默认\s*(\d{3,5})\s*/\s*(\d{3,5})", section)
        if m_def:
            if lo is None:
                lo = int(m_def.group(1))
            if hi is None:
                hi = int(m_def.group(2))

    # 写法3：区间写法「1500–2400」「3000-5000」（全角短横 – 亦覆盖；仅兜底）
    # 先剥离括号注释（如「（番茄常态，日更 4000-6000 即可）」），避免把注释里的
    # 字数区间误当红线（P2 修复：此前会误读注释导致阈值错乱）。
    if lo is None or hi is None:
        section_nocomment = re.sub(r"[（(][^）)]*[）)]", "", section)
        m_range = re.search(r"(\d{3,5})\s*[-~–—]\s*(\d{3,5})", section_nocomment)
        if m_range:
            if lo is None:
                lo = int(m_range.group(1))
            if hi is None:
                hi = int(m_range.group(2))

    # 最终兜底：本小节内所有 3-5 位整数（第一个=下限，第二个=上限）
    # 排除年份/日期类数字（如「2026-08-03」「2026 年」），避免把日期当字数
    if lo is None or hi is None:
        nums = [int(n) for n in re.findall(r"\b(\d{3,5})\b(?!\s*年|\s*月|\s*日|[-–—~]\s*\d{1,2})", section)
                if 1000 <= int(n) <= 20000]
        if len(nums) >= 2:
            if lo is None:
                lo = nums[0]
            if hi is None:
                hi = nums[1]
    return lo, hi


def find_default_book_config():
    """按常见相对路径探测 book-config.md；--book-dir > FANQIE_BOOK_DIR 优先。"""
    candidates = []
    cli = _cli_book_dir()
    if cli:
        candidates.append(cli / "settings" / "book-config.md")
    if os.environ.get("FANQIE_BOOK_DIR"):
        candidates.append(Path(os.environ["FANQIE_BOOK_DIR"]) / "settings" / "book-config.md")
    candidates += [
        Path("novel/settings/book-config.md"),
        Path("book-config.md"),
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def check_chapter(file_path: str, min_words: int = DEFAULT_MIN, max_words=None,
                  exempt: set = None) -> dict:
    """检查单个章节的字数。exempt 为豁免文件名集合（超限但人工确认可放行）。"""
    path = Path(file_path)

    if not path.exists():
        return {
            "file": str(path),
            "exists": False,
            "word_count": 0,
            "status": "error",
            "message": f"文件不存在: {file_path}",
        }

    main_content = extract_content_from_chapter(path)
    word_count = count_chinese_words(main_content)

    exempted = bool(exempt) and _exempted(path.name, exempt)

    if word_count < min_words:
        status = "fail"
        message = f"字数: {word_count} (✗ 不足，需 ≥ {min_words})"
    elif max_words is not None and word_count > max_words:
        if exempted:
            status = "pass"
            message = f"字数: {word_count} (✓ 超限豁免，需 ≤ {max_words}；登记于 check-exemptions.md)"
        else:
            status = "fail"
            message = f"字数: {word_count} (✗ 超限，需 ≤ {max_words})"
    else:
        upper = f" ≤ {max_words}" if max_words is not None else ""
        status = "pass"
        message = f"字数: {word_count} (✓ 达标，{min_words}{upper})"

    return {
        "file": str(path),
        "name": path.name,
        "exists": True,
        "word_count": word_count,
        "status": status,
        "message": message,
    }


def check_all_chapters(directory: str, pattern: str = "*.md",
                       min_words: int = DEFAULT_MIN, max_words=None,
                       exempt: set = None) -> list:
    """检查目录下所有符合模式的章节文件（按文件名排序）。"""
    dir_path = Path(directory)
    if not dir_path.exists():
        print(f"错误: 目录不存在 - {directory}", file=sys.stderr)
        return []

    chapter_files = sorted(dir_path.glob(pattern), key=lambda p: p.name)
    return [check_chapter(str(f), min_words, max_words, exempt) for f in chapter_files]


def print_results(results: list, min_words: int = DEFAULT_MIN, max_words=None):
    """打印人类可读的检查结果。"""
    if not results:
        print("没有找到章节文件")
        return

    total_words = 0
    passed = 0
    failed = 0

    print("\n" + "=" * 60)
    print("章节字数检查报告（fanqie-novel）")
    print("=" * 60)

    for result in results:
        if not result["exists"]:
            print(f"\n❌ {result['file']}")
            print(f"   {result['message']}")
            continue

        total_words += result["word_count"]
        if result["status"] == "pass":
            passed += 1
            icon = "✅"
        else:
            failed += 1
            icon = "⚠️ "

        print(f"\n{icon} {result['name']}")
        print(f"   {result['message']}")

    upper = f" ≤ {max_words}" if max_words is not None else ""
    print("\n" + "-" * 60)
    print(f"总计: {len(results)} 章 | {passed} 章达标 | {failed} 章异常 | 总字数: {total_words:,}")
    print(f"红线: ≥ {min_words}{upper} 字")
    print("-" * 60)

    if failed > 0:
        print("\n⚠️  有章节字数不达标，建议：")
        print("   - 不足：添加细节描写（环境/心理/动作）、增加对话、扩展内心活动、补充背景")
        print("   - 超限：精简冗余铺陈、合并重复信息、删除与主线无关的支线")
        print("   参考：references/writing-craft.md §八内容扩写技巧")


def main():
    min_words = None
    max_words = None
    config_path = None

    args = sys.argv[1:]

    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0

    # 解析 --json / --all / --min / --max / --config
    as_json = False
    all_mode = False
    directory = None
    pattern = "*.md"

    positional = []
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
        elif a == "--min":
            i += 1
            if i < len(args):
                min_words = int(args[i])
        elif a == "--max":
            i += 1
            if i < len(args):
                max_words = int(args[i])
        elif a == "--config":
            i += 1
            if i < len(args):
                config_path = args[i]
        elif a == "--book-dir":
            i += 1  # 多书目录参数：跳过其值，不影响字数检查本身
        else:
            positional.append(a)
        i += 1

    # 先解析 positional 里可能剩余的 [pattern] [min] [max]，并校验路径
    if all_mode:
        if not directory:
            print("错误: 使用 --all 时需要指定目录路径")
            return 2
        if not Path(directory).is_dir():
            print(f"错误: 章节目录不存在或不是目录: {directory}")
            return 2
        if len(positional) >= 1:
            pattern = positional[0]
        if len(positional) >= 2:
            min_words = int(positional[1])
        if len(positional) >= 3:
            max_words = int(positional[2])
    else:
        if len(positional) < 1:
            print("用法:")
            print("  检查单章:      python check_chapter_wordcount.py <章节文件> [min] [max]")
            print("  批量检查目录:  python check_chapter_wordcount.py --all <目录> [pattern] [min] [max]")
            print("  机器可读:      ... --json")
            print("  指定配置:      --config novel/settings/book-config.md")
            print("  上下限:        --min 3000 --max 5000")
            print("")
            print("示例:")
            print("  python check_chapter_wordcount.py novel/chapters/volume-1/chapter-01.md")
            print('  python check_chapter_wordcount.py --all novel/chapters/volume-1/ "chapter-*.md"')
            print("  python check_chapter_wordcount.py --all novel/chapters/volume-1/ --config novel/settings/book-config.md --json")
            return 2
        file_path = positional[0]
        if not Path(file_path).exists():
            print(f"错误: 章节文件不存在: {file_path}")
            return 2
        if Path(file_path).is_dir():
            print(f"错误: {file_path} 是目录；单章模式需要一个 .md 文件，批量请用 --all <目录>")
            return 2
        if len(positional) >= 2:
            min_words = int(positional[1])
        if len(positional) >= 3:
            max_words = int(positional[2])

    # 决定最终阈值：命令行显式 --min/--max > book-config §八 > 默认值
    source = "命令行显式指定"
    if min_words is None or max_words is None:
        cfg = Path(config_path) if config_path else find_default_book_config()
        if cfg and cfg.exists():
            clo, chi = parse_wordcount_config(cfg.read_text(encoding="utf-8"))
            if min_words is None and clo is not None:
                min_words = clo
            if max_words is None and chi is not None:
                max_words = chi
            if clo is not None or chi is not None:
                source = f"book-config.md 字数红线（{cfg}）"

    if min_words is None:
        min_words = DEFAULT_MIN
    if max_words is None:
        max_words = DEFAULT_MAX  # None

    # 豁免集：书稿侧人工确认后登记（先确认、后豁免）
    exempt = load_exemptions("check_chapter_wordcount")

    # 阈值已最终确定，仅跑一次检测
    if all_mode:
        results = check_all_chapters(directory, pattern, min_words, max_words, exempt)
    else:
        results = [check_chapter(file_path, min_words, max_words, exempt)]

    if as_json:
        print(json.dumps({"results": results, "min": min_words, "max": max_words,
                          "source": source}, ensure_ascii=False, indent=2))
    else:
        print_results(results, min_words, max_words)
        upper = f" / 上限 {max_words}" if max_words is not None else ""
        print(f"\n字数红线来源：{source}（下限 {min_words}{upper}）")

    # 字数越界即退回；读取失败同样阻断自动流程。
    has_failure = any(row.get("status") != "pass" for row in results)
    return 1 if has_failure else 0


if __name__ == "__main__":
    sys.exit(main())
