#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_skill.py — fanqie-novel skill 静态自检

检查项：
  1. SKILL.md / README.md / agents / references 中的显式路径引用是否存在
  2. Markdown 代码块是否闭合
  3. plugin.json 的 agent 路径与 frontmatter name 是否匹配
  4. SKILL.md 能力档案索引中的 references 文件是否存在
  5. 已知陈旧别名是否仍被误引用（15-tropes / workshop-SKILL）
  6. 校验脚本 --help 是否可用（可选 --smoke 时同时跑单章/无参退出码冒烟）

用法:
    python scripts/check_skill.py            # 静态检查
    python scripts/check_skill.py --smoke    # 静态检查 + 校验脚本冒烟
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD_FILES = [ROOT / "SKILL.md", ROOT / "README.md"]
MD_FILES += sorted((ROOT / "agents").glob("*.md"))
MD_FILES += sorted((ROOT / "references").glob("*.md"))
CHECK_SCRIPTS = sorted((ROOT / "scripts").glob("check_*.py"))

PATH_RE = re.compile(r"`?(references/[\w.\-]+\.md|agents/[\w.\-]+\.md|scripts/[\w.\-]+\.py)`?")
STALE_RE = re.compile(r"(?<![\w-])(15-tropes|workshop-SKILL)(?![\w-])")


def read(p):
    return p.read_text(encoding="utf-8", errors="replace")


def collect_issues():
    issues = []

    # 1. path refs（plugin.json 为可选文件；缺失时跳过，不阻断自检）
    for p in MD_FILES + [ROOT / ".codebuddy-plugin" / "plugin.json"]:
        if not p.exists():
            continue
        text = read(p)
        for m in PATH_RE.finditer(text):
            raw = m.group(1)
            if not (ROOT / raw).exists():
                issues.append(f"[断链] {p.relative_to(ROOT)} -> {raw}")

    # 2. fences
    for p in MD_FILES:
        fence = None
        for i, line in enumerate(read(p).splitlines(), 1):
            if line.startswith("```"):
                if fence is None:
                    fence = i
                else:
                    fence = None
        if fence:
            issues.append(f"[未闭合代码块] {p.relative_to(ROOT)}:{fence}")

    # 2.5 SKILL 与 plugin 命名一致
    skill_fm = re.search(r"^name:\s*(\S+)", read(ROOT / "SKILL.md"))
    if skill_fm:
        skill_name = skill_fm.group(1).strip().strip('"')
        plugin_path = ROOT / ".codebuddy-plugin" / "plugin.json"
        if plugin_path.exists():
            plugin_name = json.loads(read(plugin_path)).get("name", "")
            if skill_name != plugin_name:
                issues.append(f"[命名不一致] SKILL.name={skill_name} vs plugin.name={plugin_name}")

    # 3. plugin manifest
    plugin = ROOT / ".codebuddy-plugin" / "plugin.json"
    if plugin.exists():
        data = json.loads(read(plugin))
        for agent_path in data.get("agents", []):
            ap = ROOT / agent_path.lstrip("./")
            if not ap.exists():
                issues.append(f"[plugin agent 不存在] {agent_path}")
                continue
            m = re.search(r"^---\nname:\s*(\S+)", read(ap))
            expect = ap.stem
            if not m or m.group(1) != expect:
                issues.append(f"[plugin agent name 不匹配] {agent_path}")

    # 4. capability table
    skill = read(ROOT / "SKILL.md")
    for m in re.finditer(r"^\|\s*`references/([\w.\-]+\.md)`\s*\|", skill, re.M):
        ref = ROOT / "references" / m.group(1)
        if not ref.exists():
            issues.append(f"[能力索引缺文件] references/{m.group(1)}")

    # 5. manifest 与实际档案同步
    manifest = ROOT / "references" / "manifest.json"
    if manifest.exists():
        data = json.loads(read(manifest))
        manifest_files = {e["file"] for e in data.get("references", [])}
        actual_files = {p.name for p in (ROOT / "references").glob("*.md")}
        for f in sorted(manifest_files - actual_files):
            issues.append(f"[manifest 多余文件] references/{f}")
        for f in sorted(actual_files - manifest_files):
            issues.append(f"[manifest 缺文件] references/{f}")
    else:
        issues.append("[缺 manifest] references/manifest.json 不存在，运行 scripts/build_reference_manifest.py")

    # 6. stale aliases（历史说明里的保留引用除外）
    for p in MD_FILES:
        if p.name in {"README.md", "08-character-design.md", "26-category-craft.md", "37-golden-chain.md"}:
            continue
        if STALE_RE.search(read(p)):
            issues.append(f"[陈旧别名] {p.relative_to(ROOT)} 仍引用 15-tropes/workshop-SKILL")

    return issues


def smoke_issues():
    issues = []
    for script in CHECK_SCRIPTS:
        proc = subprocess.run(
            [sys.executable, str(script), "--help"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            issues.append(f"[--help 失败] {script.name} (exit {proc.returncode})")
    injury = ROOT / "scripts" / "check_injury_ledger.py"
    sample = ROOT / "novel" / "chapters" / "001.md"
    if sample.exists():
        proc = subprocess.run(
            [sys.executable, str(injury), str(sample)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode not in (0, 1):
            issues.append(f"[单章冒烟失败] check_injury_ledger.py (exit {proc.returncode}, stderr={proc.stderr[:120]})")
    # 上下文包生成冒烟（存在书工作区时）
    if (ROOT / "novel" / "settings" / "book-config.md").exists():
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_context_pack.py"), "--chapter", "1", "--stdout",
             "--book-dir", str(ROOT / "novel")],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            issues.append(f"[上下文包冒烟失败] build_context_pack.py (exit {proc.returncode}, stderr={proc.stderr[:120]})")
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="同时冒烟校验脚本 --help/单章模式")
    args = ap.parse_args()
    issues = collect_issues()
    if args.smoke:
        issues += smoke_issues()

    if issues:
        print(f"check_skill: {len(issues)} 个问题")
        for issue in issues:
            print(" -", issue)
        return 1
    scope = "静态 + 冒烟" if args.smoke else "静态"
    print(f"check_skill: {scope}检查通过（{len(MD_FILES)} 个 md / {len(CHECK_SCRIPTS)} 个校验脚本）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
