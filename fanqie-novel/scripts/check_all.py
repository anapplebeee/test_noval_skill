#!/usr/bin/env python3
"""
check_all.py — 番茄小说质量检查聚合脚本（fanqie-novel）

一键顺序运行 scripts/ 下全部 18 个检查脚本（加 --tags 可追加标签一致性检查），汇总每项 PASS/FAIL 与退出码；
全部通过才输出「check_all 全绿」。作为提交签约 / 推荐评估 / 上架前的
最终硬闸预检入口（此前文档多处引用 `check_all` 但脚本缺失，本文件补齐）。
第 12 项 check_context_pack.py 为管线自检门禁：校验上下文包自身完整性
（摘要注入/伏笔噪音/孤儿表格/零内容截断），补上「门禁只盯正文、不查管线产出物」的盲区。
第 13-15 项（2026-08-24 v1.3.2）：摘要台账质检 / 结构化时间线复算 /
金钱账本复算——把原本人肉心算的逻辑防线变成机器门禁。

用法:
    python check_all.py --all <章节目录>                  # 检查整个章节目录
    python check_all.py --all <章节目录> --json           # JSON 汇总（供工具消费）
    python check_all.py --all <章节目录> --tags 标签1,标签2  # 追加 check_tag_alignment.py
    python check_all.py --all <章节目录> --dialogue-min 25 --dialogue-max 60
    python check_all.py --all <章节目录> --config novel/settings/book-config.md
    python check_all.py --all <章节目录> -- <extra args>  # 按“脚本-选项白名单”过滤透传

透传示例:
    python check_all.py --all novel/chapters -- --min 3000 --max 5000
    # --min/--max 只传给 check_chapter_wordcount.py（历史口径）；
    # 想调对话占比请用 --dialogue-min / --dialogue-max。

说明:
    - 子脚本退出码约定统一为「有告警/失败 → 非零」，聚合脚本据此判 PASS/FAIL。
    - 原始透传参数不会再“全量丢给所有子脚本”，而是按 SCRIPT_OPTIONS 白名单过滤：
      每个子脚本只收到自己认识的参数，不认识的一律忽略。
    - 仅汇总不代跑检查逻辑：子脚本的输出即权威，本脚本只聚合与呈现。
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent

# 子脚本清单（名称 / 说明 / 调用模式）。
#   模式 "dir" ：传 `--all <章节目录>`（检查章节目录类脚本）。
#   模式 "auto"：不传目录参数，子脚本自行探测输入（如伏笔台账自动探测
#                novel/foreshadowing.md 等位置）。顺序即执行顺序。
CHECKS = [
    ("check_chapter_wordcount.py", "章节字数红线", "dir"),
    ("check_chapter_linkage.py", "跨章内容衔接（钩子接应/情绪温差初筛）", "dir"),
    ("check_continuity_ledger.py", "跨章连续性（LV/次数/HP/跨日）", "dir"),
    ("check_character_state.py", "角色状态机（JSON schema/状态来源）", "auto"),
    ("check_dangling_verb.py", "动词悬空/话题悬空病句", "dir"),
    ("check_dialogue_ratio.py", "对话占比诊断（默认 WARN；参考 25%-60%/战斗 15%）", "dir"),
    ("check_foreshadow_ledger.py", "伏笔台账（超窗/失同步）", "auto"),
    ("check_injury_ledger.py", "伤情台账（飘移/累积/越权）", "dir"),
    ("check_numeric_consistency.py", "数值一致性（LV/HP/可复算）", "dir"),
    ("check_sensitive_words.py", "安全审核词预检", "dir"),
    ("check_template_density.py", "AI 模板句密度", "dir"),
    ("check_context_pack.py", "上下文包完整性（摘要/噪音/孤儿行/零内容截断）", "auto"),
    ("check_summary_quality.py", "摘要台账质检（列契约/必填/章号连续/章节对齐）", "auto"),
    ("check_timeline_math.py", "时间线复算（日期算术/时序/周几标注/bible对账）", "auto"),
    ("check_money_ledger.py", "金钱账本复算（流水闭合/数值漂移/量级）", "auto"),
    ("check_foreshadow_deps.py", "伏笔依赖图（引用完整/无环/时序一致）", "auto"),
    ("check_knowledge_boundary.py", "认知边界（knowledge schema/越权时序）", "auto"),
    ("check_text_hygiene.py", "文本卫生（转义残留/Markdown残留/元符号泄漏）", "dir"),
    ("check_chapter_quality.py", "正文质量硬闸（对话下限/句长/段长/连叙/章末钩子/套路句/三要素卡）", "dir"),
]

MODE = {name: mode for name, _, mode in CHECKS}
NAME_DESC = {name: desc for name, desc, _ in CHECKS}

# gap 门禁（G1-G6，建议性，不计入 19 项硬闸）；`--extended` 时运行。
# 第三列是「参数形态」，决定 check_all 给子脚本传什么：
#   "disclosure"：吃 --book-dir（指向 novel/）
#   "entropy"   ：吃 --all <章节目录>（扫描正文熵，不吃 --book-dir）
#   "ledger"    ：吃 --book-dir（指向 novel/）
#   "trend"     ：吃 --history <audit-history 目录>
#   "hook"      ：吃 --chapter <最新章>（+--book-dir 指向 novel/）
GAP_CHECKS = [
    ("check_ai_disclosure.py", "AI 参与度声明（G5·合规）", "disclosure"),
    ("check_entropy_hotspots.py", "熵信号预警（G6·事中）", "entropy"),
    ("check_ledger_sync.py", "台账漏更（G4·启发式）", "ledger"),
    ("check_quality_trend.py", "质量趋势（G4·CED）", "trend"),
    ("check_hook_agenda.py", "钩子议程比对（G3）", "hook"),
]

# 每个子脚本可接收的选项白名单；值选项会连同下一 token 一起透传。
# 注意：--min/--max 在历史上是“字数红线”的透传参数，只路由给
# check_chapter_wordcount.py，避免 check_dialogue_ratio.py 误把 3000 当百分比。
SCRIPT_OPTIONS = {
    "check_chapter_wordcount.py": {"--min", "--max", "--config", "--pattern", "--json"},
    "check_chapter_linkage.py": {"--tail", "--json"},
    "check_continuity_ledger.py": {"--ignore", "--json"},
    "check_dangling_verb.py": {"--allow", "--json"},
    "check_dialogue_ratio.py": {"--min", "--max", "--json"},
    "check_foreshadow_ledger.py": {"--latest", "--json"},
    "check_injury_ledger.py": {"--extra", "--extra-heal", "--allow", "--allow-part", "--pattern", "--json"},
    "check_numeric_consistency.py": {"--strict", "--json"},
    "check_sensitive_words.py": {"--extra", "--allow", "--list", "--json"},
    "check_template_density.py": {"--extra", "--extra-file", "--json"},
    "check_context_pack.py": {"--chapter", "--all-packs", "--json"},
    "check_tag_alignment.py": {"--tags", "--extra", "--top", "--chapters", "--json"},
}

VALUE_OPTIONS = {
    "--min", "--max", "--config", "--pattern", "--tail", "--ignore", "--allow",
    "--extra", "--extra-heal", "--allow-part", "--latest", "--list", "--top",
    "--chapters", "--tags",
}


def split_raw_options(raw: list) -> list:
    """把原始透传参数切成 [flag, value...] 片段，位置参数丢弃。"""
    chunks = []
    i = 0
    while i < len(raw):
        a = raw[i]
        if not a.startswith("--"):
            i += 1
            continue
        flag = a
        value = None
        if "=" in a:
            flag, value = a.split("=", 1)
        if flag in VALUE_OPTIONS and value is None and i + 1 < len(raw):
            i += 1
            value = raw[i]
        if value is None:
            chunks.append([flag])
        else:
            chunks.append([flag, value])
        i += 1
    return chunks


def filter_extra_for(script: str, raw: list) -> list:
    """按白名单把透传参数分发给子脚本；--min/--max 历史口径只给字数脚本。"""
    allowed = SCRIPT_OPTIONS.get(script, set())
    out = []
    for chunk in split_raw_options(raw):
        flag = chunk[0]
        if flag in ("--min", "--max") and script != "check_chapter_wordcount.py":
            continue
        if flag not in allowed:
            continue
        out.extend(chunk)
    return out


def run_check(script: str, directory: str, extra: list, verbose: bool, book_dir: str = None) -> dict:
    script_path = SCRIPTS_DIR / script
    # auto 模式：不传目录，子脚本自行探测输入（如伏笔台账）；extra 仍透传。
    # 未登记脚本（如 --tags 追加的 check_tag_alignment）默认按 "dir" 模式传目录。
    cmd = [sys.executable, str(script_path)]
    if MODE.get(script, "dir") == "dir":
        cmd += ["--all", directory]
    cmd += extra
    env = None
    if book_dir:
        env = os.environ.copy()
        env["FANQIE_BOOK_DIR"] = str(book_dir)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        output = proc.stdout or ""
        if proc.stderr:
            output += "\n[stderr]\n" + proc.stderr
        lines = [ln for ln in output.splitlines() if ln.strip()]
        # 粗略告警计数（子脚本输出多为「⚠」标记；计数仅供参考，判定以退出码为准）
        warn_count = sum(1 for ln in lines if "⚠" in ln or "告警" in ln)
        tail = "\n".join(lines[-3:]) if lines else "(无输出)"
        return {
            "script": script,
            "desc": NAME_DESC.get(script, "追加检查"),
            "exit_code": proc.returncode,
            "ok": proc.returncode == 0,
            "skipped": proc.returncode == 3,
            "warnings": warn_count,
            "tail": tail,
        }
    except OSError as e:
        return {
            "script": script,
            "desc": NAME_DESC.get(script, "追加检查"),
            "exit_code": -1,
            "ok": False,
            "skipped": False,
            "warnings": 0,
            "tail": f"无法运行子脚本: {e}",
        }


def run_gap(script: str, extra_args: list, book_dir: str | None, verbose: bool) -> dict:
    """运行 gap 门禁（G1-G6）。与 run_check 不同：不传 --all，按脚本自身约定传参。"""
    script_path = SCRIPTS_DIR / script
    cmd = [sys.executable, str(script_path)] + extra_args
    env = None
    if book_dir:
        env = os.environ.copy()
        env["FANQIE_BOOK_DIR"] = str(book_dir)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=env)
        output = proc.stdout or ""
        if proc.stderr:
            output += "\n[stderr]\n" + proc.stderr
        lines = [ln for ln in output.splitlines() if ln.strip()]
        warn_count = sum(1 for ln in lines if "⚠" in ln or "告警" in ln)
        tail = "\n".join(lines[-3:]) if lines else "(无输出)"
        return {"script": script, "exit_code": proc.returncode,
                "ok": proc.returncode == 0, "warnings": warn_count, "tail": tail}
    except OSError as e:
        return {"script": script, "exit_code": -1, "ok": False,
                "warnings": 0, "tail": f"无法运行子脚本: {e}"}


DEFAULT_STRICT_LEDGERS = True  # 模块级默认值，供测试断言（CLI 默认严格）


def main() -> int:
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print(__doc__)
        return 0
    directory = None
    as_json = False
    verbose = False
    tags = None
    book_dir = None
    extended = False
    strict_ledgers = DEFAULT_STRICT_LEDGERS  # 默认严格：台账缺失即 FAIL（逃生开关 --no-strict-ledgers）
    raw_extra = []
    dialogue_extra = []
    wordcount_extra = []

    i = 0
    unknown = []
    while i < len(args):
        a = args[i]
        if a == "--all":
            i += 1
            if i < len(args):
                directory = args[i]
            else:
                print("错误: --all 需要章节目录参数")
                return 2
        elif a == "--json":
            as_json = True
        elif a == "--tags":
            i += 1
            if i < len(args):
                tags = args[i]
            else:
                print("错误: --tags 需要标签参数")
                return 2
        elif a == "--verbose":
            verbose = True
        elif a == "--dialogue-min":
            i += 1
            if i < len(args):
                dialogue_extra += ["--min", args[i]]
        elif a == "--dialogue-max":
            i += 1
            if i < len(args):
                dialogue_extra += ["--max", args[i]]
        elif a == "--wordcount-min":
            i += 1
            if i < len(args):
                wordcount_extra += ["--min", args[i]]
        elif a == "--wordcount-max":
            i += 1
            if i < len(args):
                wordcount_extra += ["--max", args[i]]
        elif a == "--config":
            i += 1
            if i < len(args):
                wordcount_extra += ["--config", args[i]]
        elif a == "--book-dir":
            i += 1
            if i < len(args):
                book_dir = args[i]
            else:
                print("错误: --book-dir 需要目录参数")
                return 2
        elif a == "--extended":
            extended = True
        elif a == "--strict-ledgers":
            strict_ledgers = True
        elif a == "--no-strict-ledgers":
            strict_ledgers = False
        elif a == "--":
            raw_extra = args[i + 1:]
            break
        elif a.startswith("--"):
            # 严格模式：未知长选项直接失败，禁止静默忽略后用默认路径“假成功”
            unknown.append(a)
            # 若看起来是 --flag value 形式，把下一 token 也吃掉以免误当目录
            if i + 1 < len(args) and not args[i + 1].startswith("-"):
                unknown.append(args[i + 1])
                i += 1
        i += 1

    if unknown:
        print(f"错误: 未知参数 {' '.join(unknown)}")
        print("       用法见 --help；拼写错误曾导致静默使用默认 novel/ 并假成功。")
        return 2

    if not directory:
        print("用法: python check_all.py --all <章节目录> [--json] [--verbose] [--tags 标签1,标签2]")
        print("            [--dialogue-min 25] [--dialogue-max 60] [--config book-config.md]")
        print("            [--book-dir 书目录]  # 传递给自动探测型子脚本（伏笔/状态机/豁免/字数配置）")
        print("            [--extended]       # 额外运行 G1-G6 gap 建议性门禁（不计入 19 项硬闸）")
        print("            [--no-strict-ledgers]  # 逃生开关：台账缺失降级为「未检查」而非 FAIL（默认严格）")
        print("            [-- <extra args>]  # 按脚本选项白名单过滤后透传")
        return 2

    p = Path(directory)
    if not p.exists():
        print(f"错误: 目录不存在 {directory}")
        return 2

    def build_extra(script: str) -> list:
        out = filter_extra_for(script, raw_extra)
        if script == "check_chapter_wordcount.py":
            out += wordcount_extra
        if script == "check_dialogue_ratio.py":
            out += dialogue_extra
        return out

    results = [run_check(name, directory, build_extra(name), verbose, book_dir) for name, _, _ in CHECKS]
    if tags:
        tag_extra = filter_extra_for("check_tag_alignment.py", raw_extra) + ["--tags", tags]
        results.append(run_check("check_tag_alignment.py", directory, tag_extra, verbose, book_dir))
    skipped = [r for r in results if r["skipped"]]
    if strict_ledgers:
        # 严格台账模式：缺台账（退出码 3）按 FAIL 处理
        for r in skipped:
            r["ok"] = False
            r["skipped"] = False
        skipped = []
    # 退出码 3（未检查）在非严格模式下不计为 FAIL，但也不等于 PASS（见结尾提示）
    all_ok = all(r["ok"] or r["skipped"] for r in results)

    gap_results = []
    if extended:
        # book_dir 指向 novel/ 工作区；历史目录即其下的 audit-history
        hist_dir = Path(book_dir) / "audit-history" if book_dir else Path("novel/audit-history")
        # 自动取目录最新章（供钩子议程比对）；directory 已是章节目录，直接 glob
        latest_ch = 0
        ch_dir = Path(directory) if directory else None
        if ch_dir and ch_dir.exists():
            for f in ch_dir.glob("*.md"):
                m = re.search(r"(?:ch)?0*(\d+)", f.stem)
                if m:
                    latest_ch = max(latest_ch, int(m.group(1)))
        for gname, gdesc, gkind in GAP_CHECKS:
            if gkind == "entropy":
                # 熵扫描吃章节目录（--all），而非 --book-dir
                gap_results.append(run_gap(gname, ["--all", directory], book_dir, verbose))
            elif gkind in ("disclosure", "ledger"):
                # 这两类吃 --book-dir（指向 novel/）；无参时退环境探测
                gx = ["--book-dir", book_dir] if book_dir else []
                gap_results.append(run_gap(gname, gx, book_dir, verbose))
            elif gkind == "trend":
                if not hist_dir.exists():
                    gap_results.append({"script": gname, "desc": gdesc, "skipped": True,
                                         "tail": f"跳过：历史目录不存在 {hist_dir}（build_book_audit 落盘后可用）"})
                    continue
                gap_results.append(run_gap(gname, ["--history", str(hist_dir)], book_dir, verbose))
            elif gkind == "hook":
                if latest_ch == 0:
                    gap_results.append({"script": gname, "desc": gdesc, "skipped": True,
                                         "tail": "跳过：无已发布章节，无法推断最新章"})
                    continue
                gx = ["--chapter", str(latest_ch)]
                if book_dir:
                    gx += ["--book-dir", book_dir]
                gap_results.append(run_gap(gname, gx, book_dir, verbose))
            else:
                gap_results.append(run_gap(gname, [], book_dir, verbose))

    if as_json:
        print(json.dumps(
            {
                "directory": directory,
                "all_ok": all_ok,
                "results": [
                    {"script": r["script"], "ok": r["ok"], "exit_code": r["exit_code"],
                     "skipped": r["skipped"], "warnings": r["warnings"]}
                    for r in results
                ],
                "extended": [
                    {"script": g["script"], "ok": g.get("ok"), "skipped": g.get("skipped", False),
                     "exit_code": g.get("exit_code"), "warnings": g.get("warnings")}
                    for g in gap_results
                ],
            },
            ensure_ascii=False, indent=2,
        ))
        return 0 if all_ok else 1

    print("=" * 64)
    print(f"check_all 聚合预检 · 目录: {directory}")
    print("=" * 64)
    for r in results:
        if r["skipped"]:
            mark = "SKIP"
        else:
            mark = "PASS" if r["ok"] else "FAIL"
        print(f"[{mark}] {r['script']:<34} {r['desc']}  (退出码 {r['exit_code']}"
              + (f", 告警计数~{r['warnings']}" if r["warnings"] else "") + ")")
        if r["skipped"]:
            print("       ⏭ 未检查：台账/状态文件缺失，本项未真正执行，不计为通过")
        if verbose or not r["ok"]:
            print("-" * 64)
            print(r["tail"])

    if extended:
        print("=" * 64)
        print(f"GAP 建议性门禁（G1-G6·不计入 19 项硬闸）· {len(gap_results)} 项")
        print("=" * 64)
        for g in gap_results:
            if g.get("skipped"):
                print(f"[SKIP] {g['script']:<34} {g.get('desc','')}")
                print(f"       {g['tail']}")
                continue
            mark = "PASS" if g["ok"] else "WARN"
            print(f"[{mark}] {g['script']:<34} {g.get('desc','')}  (退出码 {g['exit_code']}"
                  + (f", 告警~{g['warnings']}" if g.get('warnings') else "") + ")")
            if verbose or not g["ok"]:
                print("-" * 64)
                print(g["tail"])
    print("=" * 64)
    n_skip = sum(1 for r in results if r.get("skipped"))
    if all_ok and n_skip:
        print(f"结果: {len(results)} 项中 {len(results) - n_skip} 项 PASS、{n_skip} 项未检查（台账缺失）"
              f"—— 不能视为全绿；补齐台账后复跑（默认严格模式已把缺台账判 FAIL，可用 --no-strict-ledgers 降级）。")
    elif all_ok:
        print(f"结果: check_all 全绿 —— {len(results)} 项核心检查全部通过。")
    else:
        print("结果: 存在 FAIL 项 —— 按上方退出码非零项修复后重跑；"
              "告警项须人工确认或修复后才能放行。")
    if extended:
        n_warn = sum(1 for g in gap_results if not g.get("skipped") and not g.get("ok"))
        print(f"（注：GAP 建议性门禁 {n_warn} 项有告警，仅作提示，不影响 19 项硬闸结论与退出码。）")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
