#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_director_validation.py — 主理人调度验证（Director Mode）一键编排器

按 fanqie-novel skill 的 team-lead Director Mode，对一本书跑「机器门禁 + 扩展闸门 + 附加门禁」，
产出统一的 validation-report.md，让「每次验证都通过主理人调度」可复现、可追溯。

编排内容（与 team-lead.md Phase 2 / Phase 3 + SKILL.md 阶段4 一致）：
  1. 机器门禁        check_all.py --all <chapters> --book-dir <书>      （11 项聚合；--book-dir 透传给 auto 类闸口）
  2. 卷边界一致性审计 check_volume_consistency.py --book-dir <书>       （跨卷漂移）
  3. 全书审计工单     build_book_audit.py --book-dir <书>                （P0/P1/P2 工单）
  4. 叙事记忆门禁     build_narrative_memory.py --book-dir <书> --check  （失忆锚点预警）
  5. 章末钩子链       check_hook_chain.py --all <chapters> --strict      （0-3 级曲线；连续疲软/前3章不合格）
  6. 开篇留存冷读     check_opening_retention.py --all <chapters> --chapters 3 --strict
  7. 听书可读性初筛   check_audio_readability.py --all <chapters> --strict
  8. skill 效果量化评估 eval_skill.py --book-dir <书>          （门禁通过率/去AI腔/对话密度/叙事记忆量化基线）
  9.（可选）标签-正文一致性 check_tag_alignment.py --all <chapters> --tags <标签> --chapters 3

用法：
  python run_director_validation.py --book-dir X:/doc/novel/我的钱会说话 [--tags "都市,系统流,商战"]
  python run_director_validation.py --book-dir <书> --chapters <章节目录>

输出：<book-dir>/validation-report.md（覆盖式，带时间戳与编排依据）
"""
import argparse
import datetime
import pathlib
import re
import subprocess
import sys

SKILL_DIR = pathlib.Path(__file__).resolve().parent


def run(cmd):
    """运行子脚本，返回 (returncode, stdout, stderr)。"""
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout, r.stderr


def collect(lines, text, pat, fmt):
    """从 text 中按正则抽取并追加到 lines。"""
    for m in re.finditer(pat, text):
        lines.append(fmt(m))


def run_section(title, cmd, parse_fn=None):
    """运行一个附加门禁，返回 (rc, formatted_lines)。"""
    rc, o, e = run(cmd)
    out = [f"## {title}"]
    if parse_fn:
        out.extend(parse_fn(o, e, rc))
    else:
        for line in o.splitlines():
            s = line.strip()
            if s:
                out.append(f"  - {s}")
        if e.strip():
            out.append(f"  - [stderr] {e.strip()}")
    out.append("")
    return rc, out


def main():
    ap = argparse.ArgumentParser(description="主理人调度验证（Director Mode）")
    ap.add_argument("--book-dir", required=True, help="书目录（含 settings/ 与 chapters/）")
    ap.add_argument("--chapters", default=None, help="章节目录，默认 <book-dir>/chapters")
    ap.add_argument("--tags", default=None, help="标签列表（逗号分隔），提供则追加 check_tag_alignment")
    args = ap.parse_args()

    book = pathlib.Path(args.book_dir).resolve()
    chapters = pathlib.Path(args.chapters).resolve() if args.chapters else (book / "chapters")
    if not chapters.exists():
        print(f"[错误] 章节目录不存在：{chapters}", file=sys.stderr)
        return 2

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = []
    out.append("# 主理人调度验证报告（Director Mode）")
    out.append("")
    out.append(f"> **生成时间**：{now}")
    out.append(f"> **书目录**：{book}")
    out.append("> **编排依据**：fanqie-novel skill · team-lead Director Mode（机器门禁 + 卷边界审计 + 全书审计 + 叙事记忆门禁"
               + (" + 章末钩子链 + 开篇留存 + 听书可读性 + 标签一致性" if args.tags else
                  " + 章末钩子链 + 开篇留存 + 听书可读性")
               + "）")
    out.append("> 本验证由主理人（殷策）调度执行；提示级告警交 editor 连续内容审计人工裁决。")
    out.append("")

    # 1. 机器门禁（修复 G1：透传 --book-dir 给 auto 类闸口）
    out.append("## 一、机器门禁（check_all 11 项聚合）")
    rc1, o1, e1 = run([
        sys.executable, str(SKILL_DIR / "check_all.py"), "--all",
        str(chapters), "--book-dir", str(book),
    ])
    collect(out, o1, r"\[(PASS|FAIL)\]\s+(\S+\.py)\s+(.+?)\s+\(退出码",
            lambda m: f"- [{m.group(1)}] `{m.group(2)}` — {m.group(3)}")
    # 提示级告警摘录（仅保留计数摘要行，跳过 check_all 的 [PASS]/[FAIL] 汇总与"结果"行）
    for line in o1.splitlines():
        s = line.strip()
        if s.startswith("[PASS]") or s.startswith("[FAIL]") or s.startswith("结果"):
            continue
        if ("条告警" in s and "共" in s) or s.startswith("~") or s.startswith("⚠"):
            out.append(f"  - {s}")
    out.append("")

    # 2. 卷边界一致性审计
    out.append("## 二、卷边界一致性审计（check_volume_consistency）")
    rc2, o2, e2 = run([
        sys.executable, str(SKILL_DIR / "check_volume_consistency.py"), "--book-dir", str(book),
    ])
    m = re.search(r"->\s*(\S*volume-checkpoint\.md)", o2)
    if m:
        out.append(f"- 卷纲审计单：`{m.group(1)}`（人工核对项见该文件）")
    else:
        for line in o2.splitlines():
            if line.strip():
                out.append(f"  - {line.strip()}")
    out.append("")

    # 3. 全书审计工单
    out.append("## 三、全书审计工单（build_book_audit）")
    rc3, o3, e3 = run([
        sys.executable, str(SKILL_DIR / "build_book_audit.py"), "--book-dir", str(book),
    ])
    m = re.search(r"(\d+)\s*条[：:]\s*P0=(\d+)\s*/\s*P1=(\d+)\s*/\s*P2=(\d+)", o3)
    if m:
        out.append(f"- 工单 {m.group(1)} 条：P0={m.group(2)} / P1={m.group(3)} / P2={m.group(4)}")
    ba = book / "book-audit.md"
    if ba.exists():
        for line in ba.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("| WO-"):
                out.append(f"  - {line.strip()}")
    out.append("")

    # 4. 叙事记忆门禁
    out.append("## 四、叙事记忆门禁（build_narrative_memory --check）")
    rc4, o4, e4 = run([
        sys.executable, str(SKILL_DIR / "build_narrative_memory.py"),
        "--book-dir", str(book), "--check",
    ])
    for line in o4.splitlines():
        s = line.strip()
        if s and ("锚点" in s or "失忆" in s or "豁免" in s or s.startswith("✅") or s.startswith("⚠")):
            out.append(f"- {s}")
    out.append("")

    # 5. 章末钩子链（G2 新增）
    def hook_parse(o, e, rc):
        lines = []
        for line in o.splitlines():
            s = line.strip()
            if s and not s.startswith("="):
                lines.append(f"  - {s}")
        lines.append(f"  - 退出码 {rc}（--strict 下非零=有疲软/前3章警告，提示级交 editor 裁决）")
        return lines

    rc5, sec5 = run_section("五、章末钩子链（check_hook_chain --strict）", [
        sys.executable, str(SKILL_DIR / "check_hook_chain.py"), "--all", str(chapters), "--strict",
    ], hook_parse)
    out.extend(sec5)

    # 6. 开篇留存冷读（G2 新增）
    def open_parse(o, e, rc):
        lines = []
        for line in o.splitlines():
            s = line.strip()
            if s and not s.startswith("="):
                lines.append(f"  - {s}")
        lines.append(f"  - 退出码 {rc}（--strict 下非零=有留存警告，提示级交 editor 裁决）")
        return lines

    rc6, sec6 = run_section("六、开篇留存冷读（check_opening_retention --chapters 3 --strict）", [
        sys.executable, str(SKILL_DIR / "check_opening_retention.py"), "--all", str(chapters),
        "--chapters", "3", "--strict",
    ], open_parse)
    out.extend(sec6)

    # 7. 听书可读性初筛（G2 新增）
    def audio_parse(o, e, rc):
        lines = []
        for line in o.splitlines():
            s = line.strip()
            if s and not s.startswith("="):
                lines.append(f"  - {s}")
        lines.append(f"  - 退出码 {rc}（--strict 下非零=有 WARN，提示级；最终以 13 号人工朗读为准）")
        return lines

    rc7, sec7 = run_section("七、听书可读性初筛（check_audio_readability --strict）", [
        sys.executable, str(SKILL_DIR / "check_audio_readability.py"), "--all", str(chapters), "--strict",
    ], audio_parse)
    out.extend(sec7)

    # 8. 标签-正文一致性（可选，需显式 --tags）
    if args.tags:
        rc8, sec8 = run_section("八、标签-正文一致性（check_tag_alignment --chapters 3）", [
            sys.executable, str(SKILL_DIR / "check_tag_alignment.py"), "--all", str(chapters),
            "--tags", args.tags, "--chapters", "3",
        ])
        out.extend(sec8)

    # skill 效果量化评估（P1 eval harness）
    _eval_section_num = "九" if args.tags else "八"
    out.append(f"## {_eval_section_num}、skill 效果量化评估（eval_skill.py）")
    rc8e, o8e, e8e = run([
        sys.executable, str(SKILL_DIR / "eval_skill.py"), "--book-dir", str(book),
    ])
    eval_report = book / "eval-report.md"
    if eval_report.exists():
        out.append(f"- eval 报告：`eval-report.md`（{eval_report.stat().st_size} bytes）")
        for line in eval_report.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s.startswith("- **整体**") or s.startswith("- 禁止词合计") or s.startswith("- 高频词合计") or s.startswith("- 警报词合计") or s.startswith("- 综合参考分") or s.startswith("[eval 完成]"):
                out.append(f"  {s}")
    elif o8e.strip():
        out.append(f"- {o8e.strip()}")
    out.append("")

    # 主理人裁决建议（fail-closed：以退出码为准，不靠输出文案猜结果）
    _verdict_section_num = "十" if args.tags else "九"
    out.append(f"## {_verdict_section_num}、主理人裁决建议")
    check_all_fail = (rc1 != 0) or bool(re.findall(r"\[FAIL\]", o1))
    p0_m = re.search(r"P0=(\d+)", o3)
    p0_count = int(p0_m.group(1)) if p0_m else 0
    if rc3 != 0 and p0_count == 0:
        # 子进程失败但未解析出 P0 计数 → 视为审计器 ERROR
        p0_count = 1
        out.append("- ⚠️ build_book_audit 退出码非 0 且无法解析工单计数——按 ERROR 阻断。")
    hard_block = check_all_fail or p0_count > 0
    if check_all_fail:
        out.append(f"- ⚠️ 机器门禁未通过（check_all rc={rc1}，FAIL 明细见上）；须修复后回归，硬阻断提交签约/评估。")
    else:
        out.append("- 机器门禁退出码 0；提示级告警交 editor 连续内容审计人工裁决。")
    if p0_count > 0:
        out.append(f"- ⚠️ 全书审计 P0/ERROR 工单 = {p0_count}，须清零后方可提交签约/评估。")
    else:
        out.append("- 全书审计 P0 工单 = 0；P1 一致性工单由 novelist 经 apply_chapter_diff.py 最小修订后回归。")
    out.append("- 附加门禁（钩子链/开篇留存/听书可读性）非零退出码为提示级，交 editor 连续内容审计裁决，不硬阻断。")
    out.append("- 叙事记忆「即将失忆」锚点须在未来 1-3 章回灌复用（build_context_pack 已自动提醒）。")
    if hard_block:
        out.append("- **本书验证未通过**：存在硬阻断项，禁止宣称「主理人调度验证已通过」。")
    else:
        out.append("- 本书通过『主理人调度验证』硬闸；后续每次验证复用本脚本，保证口径一致、可追溯。")
    out.append("")

    report = book / "validation-report.md"
    report.write_text("\n".join(out), encoding="utf-8")
    print(f"[主理人调度验证完成] -> {report}")

    if hard_block:
        print(f"[硬阻断] check_all rc={rc1} FAIL={len(re.findall(r'\\[FAIL\\]', o1))} / 审计 P0/ERROR={p0_count}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
