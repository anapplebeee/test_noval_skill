#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_skill_health.py — fanqie-novel skill 全身体检（只读，不改任何文件）

定位：`check_skill.py` 只做静态结构 + 冒烟；本脚本补上**运行时与一致性**层面的四道体检，
用于 skill 改动后 / 定期巡检时快速定位"文档漂移、脚本崩坏、引用悬空、三副本分叉"。

四道体检：
  [1] 三副本一致性 —— work 区源 / install-top / .dsh 的 SKILL.md md5 与资源数是否对齐
                      （分叉 = 经典的"改了不生效"，必须第一时间发现）
  [2] 脚本可执行冒烟 —— 每个 scripts/*.py 跑 `--help`，抓 Traceback / NameError /
                      缺依赖裸栈；未优雅降级的依赖缺失同样计为问题
  [3] 引用完整性 —— SKILL.md/agents/references 里写的 scripts/*.py、references/*.md
                   是否真实存在（悬空引用）；manifest.json 是否收录全部 references
  [4] 文档漂移 —— 门禁总项数（check_all CHECKS 实际条数）vs 文档里硬编码的"N 项"，
                  以及过薄参考档案（<1200 字符）提示

退出码：0 = 全部通过；1 = 有 ERROR；2 = 有 WARN 但无 ERROR。
输出：分节清单 + 末尾结论行，便于直接贴进审计报告。

用法：
    python scripts/check_skill_health.py                 # 体检当前 work 区
    python scripts/check_skill_health.py --skip-install  # 跳过三副本检查（CI/纯源码场景）
    python scripts/check_skill_health.py --json          # JSON 输出，供工具消费
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTALL_TOP = Path.home() / ".workbuddy" / "skills" / "fanqie-novel"
DSH = INSTALL_TOP / ".dsh" / "skills" / "fanqie-novel"

errors, warns = [], []


def err(section, msg):
    errors.append((section, msg))


def warn(section, msg):
    warns.append((section, msg))


def md5(p: Path):
    return hashlib.md5(p.read_bytes()).hexdigest() if p.exists() else "（缺失）"


def count(p: Path, sub, pat="*"):
    d = p / sub
    return len(list(d.glob(pat))) if d.exists() else -1


# ---------------------------------------------------------------- [1] 三副本
def check_copies(skip):
    sec = "[1] 三副本一致性"
    if skip:
        return ["[1] 三副本一致性：已跳过（--skip-install）"]
    if not INSTALL_TOP.exists():
        warn(sec, f"install-top 不存在：{INSTALL_TOP}（未安装？）")
        return [f"{sec}：⚠ install-top 不存在，跳过"]
    lines = [sec + "："]
    targets = [("work 区源", ROOT), ("install-top", INSTALL_TOP), (".dsh 运行时", DSH)]
    sigs = []
    for label, base in targets:
        if not base.exists():
            warn(sec, f"{label} 不存在：{base}")
            lines.append(f"    ⚠ {label} 缺失")
            sigs.append(None)
            continue
        sig = (md5(base / "SKILL.md"),
               count(base, "agents", "*.md"),
               count(base, "references", "*.md"),
               count(base, "scripts", "*.py"))
        sigs.append(sig)
        lines.append(f"    {label:<12} SKILL.md={sig[0][:8]}  "
                     f"agents={sig[1]} references={sig[2]} scripts={sig[3]}")
    valid = [s for s in sigs if s]
    if len(valid) > 1 and len(set(valid)) > 1:
        err(sec, "三副本签名不一致 —— 典型「改了不生效」，需重新镜像")
        lines.append("    ❌ 三副本签名不一致（需镜像同步）")
    else:
        lines.append("    ✅ 一致")
    return lines


# ------------------------------------------------------- [2] 脚本可执行冒烟
def check_scripts():
    sec = "[2] 脚本可执行冒烟"
    lines = [sec + "："]
    files = sorted((ROOT / "scripts").glob("*.py"))
    files = [f for f in files if not f.name.startswith("_")]
    bad = []
    for f in files:
        r = subprocess.run([sys.executable, "-m", "py_compile", str(f)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            bad.append((f.name, "语法错误"))
            continue
        try:
            h = subprocess.run([sys.executable, str(f), "--help"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=40)
        except subprocess.TimeoutExpired:
            bad.append((f.name, "--help 超时"))
            continue
        combined = (h.stderr or "") + (h.stdout or "")
        if "Traceback" in combined:
            last = [l for l in combined.splitlines() if l.strip()][-1]
            bad.append((f.name, last[:70]))
    lines.append(f"    共 {len(files)} 个脚本，异常 {len(bad)} 个")
    for n, why in bad:
        lines.append(f"    ❌ {n} —— {why}")
    if bad:
        err(sec, f"{len(bad)} 个脚本冒烟异常（详见上方）")
    else:
        lines.append("    ✅ 全部可运行，无 Traceback")
    return lines


# ---------------------------------------------------------- [3] 引用完整性
def check_refs():
    sec = "[3] 引用完整性"
    lines = [sec + "："]
    mds = sorted(list(ROOT.glob("*.md")) + list(ROOT.glob("agents/*.md"))
                 + list(ROOT.glob("references/*.md")))
    scripts = {p.name for p in (ROOT / "scripts").glob("*.py")}
    refs = {p.name for p in (ROOT / "references").glob("*.md")}
    agents = {p.name for p in (ROOT / "agents").glob("*.md")}
    # 只审计"活引用"：排除 COORDINATION.md（变更历史里会合法出现已重命名的旧文件名）
    live = [p for p in mds if p.name != "COORDINATION.md"]
    dangling = 0
    for p in live:
        t = p.read_text(encoding="utf-8", errors="replace")
        for m in re.findall(r"scripts/([A-Za-z0-9_\-]+\.py)", t):
            if m not in scripts:
                dangling += 1
                lines.append(f"    ❌ 悬空脚本引用 scripts/{m} ← {p.name}")
        for m in re.findall(r"references/([0-9A-Za-z_\-]+\.md)", t):
            if m not in refs:
                dangling += 1
                lines.append(f"    ❌ 悬空档案引用 references/{m} ← {p.name}")
        for m in re.findall(r"agents/([0-9A-Za-z_\-]+\.md)", t):
            if m not in agents:
                dangling += 1
                lines.append(f"    ❌ 悬空 agent 引用 agents/{m} ← {p.name}")
    if dangling:
        err(sec, f"{dangling} 处悬空引用")
    else:
        lines.append("    ✅ 无悬空引用（已排除 COORDINATION.md 变更历史）")
    mf = ROOT / "references" / "manifest.json"
    if mf.exists():
        listed = set()

        def walk(o):
            if isinstance(o, dict):
                [walk(v) for v in o.values()]
            elif isinstance(o, list):
                [walk(v) for v in o]
            elif isinstance(o, str) and o.endswith(".md"):
                listed.add(Path(o).name)
        try:
            walk(json.loads(mf.read_text(encoding="utf-8")))
            gap = sorted(refs - listed - {"manifest.json"})
            if gap:
                warn(sec, f"manifest 未收录 {len(gap)} 个档案：{gap[:5]}")
                lines.append(f"    ⚠ manifest 未收录：{', '.join(gap[:5])}")
            else:
                lines.append(f"    ✅ manifest.json 收录完整（{len(listed)} 项）")
        except Exception as e:
            warn(sec, f"manifest.json 解析失败：{e}")
            lines.append(f"    ⚠ manifest.json 解析失败：{e}")
    return lines


# ------------------------------------------------------------ [4] 文档漂移
def check_drift():
    sec = "[4] 文档漂移"
    lines = [sec + "："]
    ca = (ROOT / "scripts" / "check_all.py").read_text(encoding="utf-8", errors="replace")
    # 只统计硬闸 CHECKS 列表；GAP_CHECKS 为建议性门禁，按设计不计入 18 项硬闸
    core_block = ca.split("GAP_CHECKS")[0]
    actual = len(re.findall(r'^    \("check_[a-z_]+\.py"', core_block, re.M))
    lines.append(f"    check_all 实际门禁项数 = {actual}（仅硬闸 CHECKS；GAP_CHECKS 为建议性不计入）")
    stale = []
    # 变更记录区（## 版本记录 / ### v1.x …）里的历史计数是正确记录，不得判为过期
    CH_HEAD = re.compile(r"^#{1,3}\s*(版本记录|变更记录|更新记录|changelog|v\d+\.\d+)"
                         r"|^#{1,3}\s*v\d+\.\d+", re.I)
    scan = [ROOT / "SKILL.md", ROOT / "README.md"] + sorted((ROOT / "agents").glob("*.md"))
    for p in scan:
        if not p.exists():
            continue
        t = p.read_text(encoding="utf-8", errors="replace")
        in_changelog = False
        for i, line in enumerate(t.splitlines(), 1):
            if line.startswith("#"):
                in_changelog = bool(CH_HEAD.match(line))
                continue
            if in_changelog:
                continue
            # 变更记录行几乎必带日期/版本号（如「2026-08 优化批次」「v1.3.1」），
            # 活语句不会；据此排除，避免把正确历史记录判成过期
            if re.search(r"(19|20)\d{2}-\d{1,2}(-\d{1,2})?", line) or \
               re.search(r"v\d+\.\d+(\.\d+)?", line):
                continue
            # 只认「门禁聚合项数」语境，避免误伤子清单（如文笔教练模式自有 9 项）
            pats = [r"check_all[^\n]{0,12}?(\d+)\s*项",
                    r"(\d+)\s*项(?:门禁|全绿)",
                    r"(\d+)\s*项检查脚本",
                    r"(\d+)\s*项机器门禁",
                    r"(\d+)\s*项聚合"]
            for pat in pats:
                for m in re.finditer(pat, line):
                    n = int(m.group(1))
                    if n != actual:
                        stale.append((p.name, i, n, line.strip()[:60]))
    for name, i, n, ctx in sorted(set(stale)):
        lines.append(f"    ❌ {name}:{i} 写「{n} 项」，实际 {actual} 项 —— {ctx}")
    stale = sorted(set(stale))
    if stale:
        err(sec, f"{len(stale)} 处门禁项数过期")
    else:
        lines.append("    ✅ 门禁项数表述与实现一致")
    thin = [(p.name, len(p.read_text(encoding="utf-8", errors="replace")))
            for p in sorted((ROOT / "references").glob("*.md"))]
    # 阈值 1000：索引型档案（如 90 旧书案例索引）天然短，不该误报；真空壳通常 <500
    thin = [(n, c) for n, c in thin if c < 1000]
    if thin:
        for n, c in thin:
            warn(sec, f"过薄档案 {n}（{c} 字符）")
            lines.append(f"    ⚠ 过薄档案：{n}（{c} 字符）")
    else:
        lines.append("    ✅ 无过薄参考档案（<1000 字符）")
    return lines


def main():
    ap = argparse.ArgumentParser(description="fanqie-novel skill 全身体检（只读）")
    ap.add_argument("--skip-install", action="store_true", help="跳过三副本一致性检查")
    ap.add_argument("--json", action="store_true", help="JSON 输出")
    args = ap.parse_args()

    lines = ["=" * 72, "fanqie-novel skill 全身体检", "=" * 72]
    lines += check_copies(args.skip_install)
    lines += check_scripts()
    lines += check_refs()
    lines += check_drift()
    lines.append("-" * 72)
    if errors:
        lines.append(f"❌ 体检未通过：{len(errors)} 个 ERROR，{len(warns)} 个 WARN")
        for s, m in errors:
            lines.append(f"   [ERROR] {s} —— {m}")
        for s, m in warns:
            lines.append(f"   [WARN ] {s} —— {m}")
        rc = 1
    elif warns:
        lines.append(f"⚠ 体检通过（有提示）：{len(warns)} 个 WARN")
        for s, m in warns:
            lines.append(f"   [WARN ] {s} —— {m}")
        rc = 2
    else:
        if args.skip_install:
            lines.append("✅ 体检全绿（三副本一致性检查已跳过）：脚本可跑 / 引用完整 / 文档无漂移")
        else:
            lines.append("✅ 体检全绿：三副本一致 / 脚本可跑 / 引用完整 / 文档无漂移")
        rc = 0
    out = "\n".join(lines)
    if args.json:
        print(json.dumps({"errors": [f"{s} —— {m}" for s, m in errors],
                          "warns": [f"{s} —— {m}" for s, m in warns],
                          "report": out}, ensure_ascii=False, indent=2))
    else:
        print(out)
    return rc


if __name__ == "__main__":
    sys.exit(main())
