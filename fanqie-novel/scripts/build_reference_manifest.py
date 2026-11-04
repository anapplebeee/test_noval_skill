#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_reference_manifest.py — 从 SKILL.md 能力表生成 references/manifest.json

输出字段：
  file, capability, stages, title, lines, bytes, cjk_chars, headings,
  qualitative（文档头是否标注定性档案）, primary_refs（档案引用的主档案）

用法:
    python scripts/build_reference_manifest.py [--out references/manifest.json]
    python scripts/build_reference_manifest.py --check-drift [--skill-dir <skill根目录>]
        # 检测能力表「文件号 ↔ 能力号」漂移：已知不变式
        #   文件号 >= 16 时，能力号 == 文件号 + 14（严格 1:1）
        #   文件号 < 16 为历史自定义映射（07→8-11 / 08→12-14 / 09→15-16 / 10→18-20 / 11→21-22 / 12→17），
        #   跳过严格校验但列出，防止 07/12 错位类问题再漂。
        # 发现漂移 → 退出码 1（可作 CI/定时任务守护）。
"""
import argparse
import json
import re
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def locate_skill(root_hint):
    """定位 skill 根目录（含 SKILL.md 与 references/）。"""
    if root_hint:
        p = Path(root_hint).resolve()
        if (p / "SKILL.md").exists():
            return p
    # 默认：scripts/ 的上一级（脚本置于 skill 包内时）
    if (SCRIPT_DIR.parent / "SKILL.md").exists():
        return SCRIPT_DIR.parent
    # 工作区镜像：scripts/ 在 X:/doc/fanqie-novel，SKILL.md 也在该根
    if (SCRIPT_DIR.parent / "SKILL.md").exists():
        return SCRIPT_DIR.parent
    return SCRIPT_DIR.parent  # 退而求其次，由调用方判断


PATH_LINE_RE = re.compile(r"^\|\s*`references/([\w.\-]+\.md)`\s*\|\s*([0-9,\- ]+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$")
REF_RE = re.compile(r"`(references/[\w.\-]+\.md)`")
# annex 能力表：`| `references/01-story-design.md` | 1 | 主题 | 0 |`（文件列在前，4 列）
ANNEX_ROW_RE = re.compile(r"^\|\s*`references/([\w.\-]+\.md)`\s*\|\s*([0-9][0-9,\- ]*)\s*\|([^|]*)\|([^|]*)\|?\s*$")
# README / annex 能力表：`| 能力号 | 说明 | `文件.md` §小节 |`（文件列通常在第 3 列）
TABLE_ROW_RE = re.compile(r"^\|\s*([0-9][0-9,\- ]*)\s*\|(.*)$")
CELL_FILE_RE = re.compile(r"`([\w.\-]+\.md)`")


def parse_caps_and_stages(skill_dir):
    """能力号优先取 SKILL.md 四列能力表；否则回退 README.md 的能力表。

    SKILL.md 不再内联能力表后，capability 仍可从 README 的 `| 号 | 名称 | 文件 |` 表还原；
    stages 目前无机器可读来源，保持空串。
    """
    caps, stages = {}, {}
    skill_md = skill_dir / "SKILL.md"
    sources = [p for p in (skill_md, skill_dir / "README.md") if p.exists()]
    annex = skill_dir / "references" / "SKILL-annex-capabilities.md"
    if annex.exists():
        sources.append(annex)
        for line in annex.read_text(encoding="utf-8").splitlines():
            if "~~" in line:
                continue  # 跳过已停用的删除线行
            am = ANNEX_ROW_RE.match(line)
            if am:
                caps.setdefault(am.group(1), am.group(2).strip())
                stages.setdefault(am.group(1), am.group(4).strip())
    if not sources:
        return caps, stages, False
    for src in sources:
        for line in src.read_text(encoding="utf-8").splitlines():
            m = PATH_LINE_RE.match(line)
            if m:
                caps.setdefault(m.group(1), m.group(2).strip())
                stages.setdefault(m.group(1), m.group(4).strip())
                continue
            tm = TABLE_ROW_RE.match(line)
            if not tm:
                continue
            fm = CELL_FILE_RE.search(tm.group(2))
            if not fm:
                continue
            name = fm.group(1)
            cap = tm.group(1).strip()
            prev = caps.get(name)
            if prev and cap not in prev.split(","):
                caps[name] = f"{prev},{cap}"
            elif not prev:
                caps[name] = cap
    return caps, stages, True


def first_heading(text):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return ""


def check_drift(skill_dir):
    """检测能力表『文件号↔能力号』漂移。返回 (drifts, custom_low, ok)。"""
    caps, _, ok = parse_caps_and_stages(skill_dir)
    if not ok:
        return [], [], False
    drifts = []
    custom_low = []
    for name, cap in caps.items():
        m = re.match(r"(\d+)", name)
        if not m:
            continue
        filenum = int(m.group(1))
        # 去掉括号注释，如 "29（已停用→40）"
        cap_clean = re.sub(r"[（(].*?[)）]", "", cap).strip()
        if filenum < 16:
            custom_low.append(f"{name} -> 能力 {cap_clean}（自定义映射，跳过严格校验）")
            continue
        # 文件号 >= 16 应为单值 文件号+14
        if "-" in cap_clean or "," in cap_clean:
            drifts.append(f"{name} -> 能力 {cap_clean}：文件号>=16 应为单值 {filenum + 14}")
            continue
        try:
            c = int(cap_clean)
        except ValueError:
            drifts.append(f"{name} -> 能力 {cap_clean}：无法解析为数字")
            continue
        if c != filenum + 14:
            drifts.append(f"{name} -> 能力 {c}：期望 {filenum + 14}（文件号>=16 不变式）")
    return drifts, custom_low, True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(SCRIPT_DIR.parent / "references" / "manifest.json"))
    ap.add_argument("--check-drift", action="store_true", help="仅检测能力表文件号/能力号漂移")
    ap.add_argument("--skill-dir", default=None, help="skill 根目录（含 SKILL.md/references），默认脚本同级上级")
    args = ap.parse_args()

    skill_dir = locate_skill(args.skill_dir)

    if args.check_drift:
        drifts, custom_low, ok = check_drift(skill_dir)
        print(f"# 能力表漂移检查（skill-dir={skill_dir}）")
        if not ok:
            print(f"⚠️ 未找到 SKILL.md：{skill_dir}/SKILL.md（用 --skill-dir 指定）")
            return 1
        for c in custom_low:
            print(f"  · {c}")
        if drifts:
            print(f"⚠️ 发现 {len(drifts)} 处漂移：")
            for d in drifts:
                print(f"  - {d}")
            return 1
        print(f"✅ 能力表 1:1 不变式（文件号>=16 → 能力号=文件号+14）通过；{len(custom_low)} 条自定义映射已列出。")
        return 0

    caps, stages, ok = parse_caps_and_stages(skill_dir)
    references = skill_dir / "references"
    if not references.exists():
        print(f"⚠️ 未找到 references/：{references}（用 --skill-dir 指定）")
        return 1
    files = sorted(p.name for p in references.glob("*.md"))
    entries = []
    for name in files:
        p = references / name
        text = p.read_text(encoding="utf-8")
        lines = text.splitlines()
        cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
        refs = sorted(set(REF_RE.findall(text)))
        entries.append({
            "file": name,
            "capability": caps.get(name, ""),
            "stages": stages.get(name, ""),
            "title": first_heading(text),
            "lines": len(lines),
            "bytes": p.stat().st_size,
            "cjk_chars": cjk,
            "headings": sum(1 for l in lines if l.startswith("#")),
            "qualitative": "定性档案" in "\n".join(lines[:10]),
            "primary_refs": refs,
        })

    manifest = {
        "format_version": 1,
        "skill": "fanqie-novel",
        "count": len(entries),
        "references": entries,
    }
    out = Path(args.out)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest -> {out} ({len(entries)} files)")
    return 0


if __name__ == "__main__":
    main()
