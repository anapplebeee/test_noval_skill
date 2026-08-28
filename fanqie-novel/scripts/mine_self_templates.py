#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mine_self_templates.py — 自创套路句 n-gram 自动挖掘（去 AI 味 · 防复发基建）

背景（skill-quality-audit D1 / v2 B-O2）：禁掉「仿佛/突然」后模型不会变干净，
只会换一批高频替代——「撕开透视×5」「红区收进去×6」「压到底×7」三起事故全部
靠人工 grep 才发现。本脚本把"人工发现"变成"自动挖掘"：

  全书正文 2-6 字汉字滑窗频次统计 → 高频串报告（默认 ≥3 次）→
  --register 一键登记进 novel/settings/self-template-fingerprints.txt →
  check_template_density.py 自动加载该文件作为本书专属指纹（滚动上限 2 次/三章）。

已知词表（FORBIDDEN/HIGH_FREQ/ALERT/PHRASES 默认集）自动排除——只挖"自创新腔"。

用法:
    python scripts/mine_self_templates.py --all novel/chapters          # 报告
    python scripts/mine_self_templates.py --all novel/chapters --min-count 4
    python scripts/mine_self_templates.py --all novel/chapters --register   # 报告并登记新指纹
    python scripts/mine_self_templates.py --book-dir novel              # 自动探测章节目录

退出码：0 正常 / 2 参数错误。
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

FINGERPRINTS_FILE = None  # 运行时按 book-dir 解析

# 与 check_template_density 保持一致的已知集（名称即可，避免重复登记）
KNOWN_NAMES = {
    "不是A是B", "我笑了笑", "我摸了摸", "没接话", "没当回事", "咽了口",
    "声音发颤", "手在抖", "嘴角勾起一抹", "眼中闪过一丝",
    "仿佛", "似乎", "宛如", "宛若", "不禁", "忍不住", "莫名",
    "忽然", "突然", "顿时", "瞬间", "竟然", "居然",
    "内心深处", "他感到", "他意识到",
    "微微", "轻轻", "缓缓", "渐渐", "一丝", "一抹",
}

STOP_GRAMS = {
    "的时候", "自己的", "一声，", "起来", "什么", "没有", "一个", "这个",
    "已经", "就是", "不是", "一下", "知道", "出来", "时候", "这样",
    "他们", "自己", "现在", "这么", "那么", "怎么", "还是", "可以",
}

# 虚字表（仅用于 2 字 gram 的语法噪音过滤；3+ 字 gram 不过滤——
# 否则会误杀「看了一眼」这类含虚字的真套路）
FUNCTION_CHARS = set(
    "的了着是在有不没他她我你您们这那个也很就都还又被把和跟对从向到于上下里外中来说吧吗呢啊嘛哦呀"
    "一二两三四五六七八九十百千万零亿几每第"
    "人来去说出过起看说想走叫让给便才只再又先次"
    "张条块根只台辆间名位种样回趟顿阵圈道声眼手步头家处片份项句"
)

STOP_GRAMS_TIME = {
    "今天", "明天", "昨天", "上午", "下午", "晚上", "中午", "刚才",
    "这时", "那时", "那天", "当天", "当晚", "清晨", "凌晨", "傍晚",
}

CJK_RE = re.compile(r"[\u4e00-\u9fff]+")


def default_book_dir() -> Path:
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand
    return ROOT / "novel"


def extract_narration(path: Path) -> str:
    """抽正文叙述文本：去 markdown 标记；系统面板【】整段剔除（叙事内容非套路）。"""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith(("#", ">", "|", "-", "*", "![")):
            continue
        lines.append(s)
    body = "\n".join(lines)
    body = re.sub(r"【[^】]*】", "", body)   # 系统面板豁免
    return body


def load_entity_names(book: Path) -> set:
    """从 characters.md / timeline.json / chapter-summaries.md 收集人名等剧情关键词——
    刻意重复的实体不是套路腔，从候选中排除。"""
    names = set()
    chars_md = book / "characters.md"
    if chars_md.exists():
        for ln in chars_md.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^#{2,3}\s+(.+?)(?:（|\s*$)", ln.strip())
            if m and 1 < len(m.group(1)) <= 8:
                names.add(m.group(1).strip())
            m2 = re.match(r"^\|\s*([^|（）()·]{2,6}?)\s*\|", ln)
            if m2:
                cand = m2.group(1).strip()
                if 1 < len(cand) <= 6 and not cand.startswith((":", "-", "—")):
                    names.add(cand)
    tl = book / "settings" / "timeline.json"
    if tl.exists():
        try:
            data = json.loads(tl.read_text(encoding="utf-8"))
            for ev in data.get("events", []):
                for c in ev.get("characters", []):
                    names.add(c)
        except (json.JSONDecodeError, OSError):
            pass
    return {n for n in names if CJK_RE.fullmatch(n)}


def is_function_dominant(g: str) -> bool:
    """仅对 2 字 gram 生效：语法性组合（"了一/过来/有人"）不是套路腔。
    3+ 字 gram 一律保留判断权——含虚字的真套路（"看了一眼/撕开透视"）不能被误滤。"""
    if len(g) != 2:
        return False
    fn = sum(1 for ch in g if ch in FUNCTION_CHARS)
    return fn / len(g) >= 0.6


def ngrams(text: str, n_range=(2, 6)) -> Counter:
    counts = Counter()
    for run in CJK_RE.findall(text):          # 按连续汉字段切，杜绝跨标点脏 gram
        L = len(run)
        for n in range(n_range[0], n_range[1] + 1):
            for i in range(L - n + 1):
                g = run[i:i + n]
                counts[g] += 1
    return counts


def is_known(g: str) -> bool:
    if g in KNOWN_NAMES or g in STOP_GRAMS:
        return True
    # 已登记指纹的名称或正则字面子串命中也视为已知
    if FINGERPRINTS_FILE and FINGERPRINTS_FILE.exists():
        content = FINGERPRINTS_FILE.read_text(encoding="utf-8", errors="replace")
        for ln in content.splitlines():
            s = ln.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            name, pat = s.split("=", 1)
            if g == name.strip() or re.escape(g) == pat.strip():
                return True
    return False


def prune_subgrams(cands: list) -> list:
    """同一来源的高频长串会连带刷屏其子串——若子串与长串计数完全一致则只留长串。"""
    out = []
    for (g, c, files) in cands:
        absorbed = False
        for (g2, c2, _f2) in cands:
            if g2 != g and len(g2) > len(g) and g in g2 and c2 == c:
                absorbed = True
                break
        if not absorbed:
            out.append((g, c, files))
    return out


def main() -> int:
    global FINGERPRINTS_FILE

    ap = argparse.ArgumentParser(description="自创套路句 n-gram 自动挖掘")
    ap.add_argument("--all", dest="directory", default=None)
    ap.add_argument("--book-dir", default=None)
    ap.add_argument("--min-count", type=int, default=3)
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--min-len", type=int, default=2)
    ap.add_argument("--max-len", type=int, default=6)
    ap.add_argument("--register", action="store_true", help="把新发现高频串登记为本书专属指纹")
    args = ap.parse_args()

    # 书目录解析：显式 --book-dir > 从 --all 路径推断（多书并存防串台）> 默认 novel/
    if args.book_dir:
        book = Path(args.book_dir)
    elif args.directory:
        p = Path(args.directory).resolve()
        cand = p
        inferred = None
        while cand != cand.parent:
            if (cand / "settings").exists() and (cand / "chapters").exists():
                inferred = cand
                break
            cand = cand.parent
        book = inferred or default_book_dir()
    else:
        book = default_book_dir()
    FINGERPRINTS_FILE = book / "settings" / "self-template-fingerprints.txt"

    directory = args.directory
    if not directory:
        ch = book / "chapters"
        directory = str(ch) if ch.exists() else None
    if not directory or not Path(directory).exists():
        print("用法: python mine_self_templates.py --all <章节目录> [--min-count N] [--register]")
        return 2

    files = sorted(Path(directory).glob("*.md"), key=lambda x: x.name)
    if not files:
        print(f"错误: {directory} 下无 .md 章节")
        return 2

    entities = load_entity_names(book)
    per_file_counts = {}
    total = Counter()
    for f in files:
        text = extract_narration(f)
        c = ngrams(text, (args.min_len, args.max_len))
        per_file_counts[f.name] = c
        total.update(c)

    def is_entity(g: str) -> bool:
        return any(g in e for e in entities)

    candidates = []
    for g, c in total.items():
        if c < args.min_count or g in KNOWN_NAMES or g in STOP_GRAMS or g in STOP_GRAMS_TIME:
            continue
        if is_function_dominant(g) or is_entity(g):
            continue
        if is_known(g):
            continue
        in_files = [fn for fn, cc in per_file_counts.items() if cc.get(g)]
        candidates.append((g, c, in_files))
    candidates.sort(key=lambda x: (-x[1], len(x[0])))
    candidates = prune_subgrams(candidates)[:args.top]

    print("=" * 64)
    print(f"自创套路挖掘 · 语料: {len(files)} 章 · 阈值 ≥{args.min_count} 次 · 已知词表已排除")
    print("=" * 64)
    if not candidates:
        print("✅ 未发现新的高频复用串（或均已登记）——本书暂无自创新腔")
        return 0

    for g, c, fl in candidates:
        print(f"  「{g}」 ×{c}  ← {', '.join(fl[:4])}{' …' if len(fl) > 4 else ''}")

    print("-" * 64)
    print("处置建议：逐条判断——①确属套路腔 → --register 登记为指纹（近三章 ≤2 次硬限）；"
          "②属剧情关键词（人名/招式等刻意重复）→ 忽略或加入文件注释行说明豁免理由。")

    if args.register:
        existing = set()
        if FINGERPRINTS_FILE.exists():
            for ln in FINGERPRINTS_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
                s = ln.strip()
                if s and not s.startswith("#") and "=" in s:
                    existing.add(s.split("=", 1)[0].strip())
        added = []
        for g, c, _fl in candidates:
            if g in existing:
                continue
            added.append(f"{g}={re.escape(g)}")
        if added:
            header = ""
            if not FINGERPRINTS_FILE.exists():
                header = ("# 本书专属套路指纹（mine_self_templates.py --register 自动维护）\n"
                          "# 格式：名称=正则。check_template_density.py 自动加载，近三章累计 ≤2 次。\n")
            with open(FINGERPRINTS_FILE, "a", encoding="utf-8") as fp:
                if header:
                    fp.write(header)
                for item in added:
                    fp.write(item + "\n")
            print(f"✅ 已登记 {len(added)} 条新指纹 → {FINGERPRINTS_FILE}")
        else:
            print("无新增指纹（候选均已在册）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
