#!/usr/bin/env python3
"""
measure_prose_metrics.py — 正文指标导出（A/B 对照专用 · 不参与门禁判定）

同口径输出：字数 / 对话占比 / 平均句长 / 平均段长 / 单段最长 / 连续无对话段 /
转折密度（每千字「但/却/然而/反而/偏偏/结果」）/ 章末 200 字钩子信号 /
套路句命中 / 段首与句尾重复率。

用法:
    python measure_prose_metrics.py <章节文件或目录> [--config <book-config.md>] [--json]
    python measure_prose_metrics.py A目录 B目录 --json      # 同时导出两组，便于 A/B 表

退出码: 0 正常；2 路径/用法错误。
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_chapter_quality import analyze, read_config, find_card  # noqa: E402

TURN_WORDS = r"(?:但|却|然而|反而|偏偏|结果|不料|没想到|谁知|才|终于)"


def extra_metrics(text: str, res: dict) -> dict:
    """补充 A/B 维度：句长分布 / 对话轮次 / 比喻与修饰密度。"""
    body = re.sub(r"^#.*$", "", text, flags=re.M)
    sentences = [s for s in re.split(r"[。！？!?…\n]+", body) if len(re.findall(r"[\u4e00-\u9fff]", s)) >= 2]
    lens = sorted(len(re.findall(r"[\u4e00-\u9fff]", s)) for s in sentences)
    p90 = lens[min(len(lens) - 1, int(len(lens) * 0.9))] if lens else 0
    quotes = re.findall(r"[“\"「『]([^”\"」』]{1,500})[”\"」』]", body)
    total = res["total"] or 1
    return {
        "sentence_p90": p90,
        "dialogue_turns": len(quotes),
        "avg_turn_len": round(sum(len(re.findall(r"[\u4e00-\u9fff]", q)) for q in quotes) / len(quotes), 1) if quotes else 0.0,
        "metaphor_density": round(len(re.findall(r"像|仿佛|如同|宛如|好似", body)) / total * 1000, 2),
        "modifier_density": round(len(re.findall(r"[\u4e00-\u9fff]的", body)) / total * 1000, 2),
    }


def metrics_one(f: Path, cfg: dict, book_dir: Path | None) -> dict:
    text = f.read_text(encoding="utf-8", errors="replace")
    res = analyze(text, cfg, find_card(book_dir, f.stem) if book_dir else None)
    turns = len(re.findall(TURN_WORDS, re.sub(r"[“\"「][^”\"」]*[”\"」]", "", text)))
    res["turn_density"] = round(turns / (res["total"] / 1000), 1) if res["total"] else 0.0
    res.update(extra_metrics(text, res))
    res["chapter"] = f.name
    return res


def collect(target: str, cfg: dict):
    p = Path(target)
    if not p.exists():
        print(f"错误: 路径不存在 {target}")
        return None
    book = p if p.is_dir() and (p / "chapters").exists() else p.parent
    if (book / "chapters").exists():
        book_dir = book
    else:
        book_dir = p.parent if p.is_dir() else p.parent.parent
    files = sorted(p.glob("*.md")) if p.is_dir() else [p]
    out = []
    for f in files:
        if f.name.startswith(("context-pack", "chapter-summaries")):
            continue
        out.append(metrics_one(f, cfg, book_dir))
    return out


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    as_json = "--json" in args
    cfg_path = None
    targets = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--config" and i + 1 < len(args):
            i += 1
            cfg_path = args[i]
        elif a == "--json":
            pass
        elif a.startswith("--"):
            print(f"错误: 未知参数 {a}（见 --help）")
            return 2
        else:
            targets.append(a)
        i += 1
    if not targets:
        print("用法: python measure_prose_metrics.py <目录A> [目录B] [--config book-config.md] [--json]")
        return 2
    cfg, ok = read_config(Path(cfg_path) if cfg_path else None)
    if not ok:
        print("⚠ 未读到 --config，按内置默认口径")

    groups = {}
    for t in targets:
        res = collect(t, cfg)
        if res is None:
            return 2
        groups[t] = res

    if as_json:
        print(json.dumps({"config": cfg_path or "", "groups": groups}, ensure_ascii=False, indent=2))
        return 0

    keys = ("chapter", "total", "ratio", "avg_sentence", "avg_para", "max_para",
            "narration_run", "turn_density", "hook", "ban_hits", "open_dup", "end_dup")
    for t, res in groups.items():
        print("=" * 72)
        print(f"指标组：{t}")
        print("=" * 72)
        for r in res:
            print(f"{r['chapter']:<12} 字数 {r['total']:>5} | 对话 {r['ratio']:>5.1f}% | "
                  f"句长 {r['avg_sentence']:>5.1f} | 段均 {r['avg_para']:>5.1f} | "
                  f"转折/千字 {r['turn_density']:>4.1f} | 钩子 {'有' if r['hook'] else '无'} | "
                  f"套路 {sum(r['ban_hits'].values())} | 段首重复 {len(r['open_dup'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
