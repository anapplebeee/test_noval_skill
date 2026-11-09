#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_book_audit.py — 全书优化闭环·工单生成器（P0-2 诊断阶段）

聚合 11 项机器门禁的输出，把散落的告警归一为**按章节组织的工单清单**，
供编辑门定级、novelist 逐章最小修订（配合 scripts/apply_chapter_diff.py），
修订后再跑本脚本回归。

工单模型：每条 = {编号, 章节, 严重度, 门禁, 问题, 证据, 建议动作}。
严重度分级：
  P0 = 安全审核/红线（敏感词等）——立即改，阻塞发布
  P1 = 一致性硬伤（数值/连续性/伏笔/状态机/衔接）——本卷内修
  P2 = 质量项（字数/对话占比/模板密度/病句）——随修订顺手修

用法：
  python scripts/build_book_audit.py --book-dir X:/doc/novel/我的钱会说话
  python scripts/build_book_audit.py --all novel/chapters/            # 默认仓库内书
  python scripts/build_book_audit.py --json                           # 机器可读
  python scripts/build_book_audit.py --p1                             # 只出 P0/P1 工单

退出码：存在 P0/P1 工单 → 1；否则 0。
"""
import argparse
import io
import json
import os
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

# 聚合的门禁清单（脚本名 → (描述, 严重度, 建议动作模板, 调用模式)）
# 调用模式：all=传 --all <章节目录>；auto=不传位置参数（脚本自己按 FANQIE_BOOK_DIR 探测）
GATES = [
    ("check_chapter_wordcount.py",     "章节字数红线",     "P2", "按 book-config §八 红线扩写或压缩；超上限优先删水句", "all"),
    ("check_chapter_linkage.py",       "跨章衔接",         "P1", "补上章钩子接应；情绪温差过大的过渡段重写", "all"),
    ("check_continuity_ledger.py",     "跨章连续性",       "P1", "核对 LV/能力次数/HP/跨日台账与正文一致性", "all"),
    ("check_character_state.py",       "角色状态机",       "P1", "按 43 号档案修正状态机 diff 或正文", "auto"),
    ("check_dangling_verb.py",         "悬空病句",         "P2", "修动词悬空/话题悬空/动宾搭配", "all"),
    ("check_dialogue_ratio.py",        "对话占比诊断",     "P2", "对照 Profile 与章节类型；禁止硬补寒暄；book-config 可升闸", "all"),
    ("check_foreshadow_ledger.py",     "伏笔台账",         "P1", "超窗钩子须推进/回收；卷期钩子按卷锚点收束", "all"),
    ("check_injury_ledger.py",         "伤情台账",         "P1", "同部位反复受伤/累积无恢复需补恢复或说明", "all"),
    ("check_numeric_consistency.py",   "数值一致性",       "P1", "LV/HP/金额等可复算数值前后对齐", "all"),
    ("check_sensitive_words.py",       "安全审核词",       "P0", "命中词必须清零才可提交签约/评估/上架", "all"),
    ("check_template_density.py",      "AI 味指纹",        "P2", "按四层表与节奏指纹最小化重写目标句段", "all"),
]

SEV_ORDER = {"P0": 0, "P1": 1, "P2": 2}


def _extract_findings(data: dict) -> list:
    """兼容各 checker 不同顶层字段：warnings / hits / results / findings / errors。"""
    if not isinstance(data, dict):
        return []
    for key in ("warnings", "hits", "results", "findings", "errors"):
        val = data.get(key)
        if isinstance(val, list) and val:
            out = []
            for item in val:
                if isinstance(item, dict):
                    out.append(item)
                else:
                    out.append({"detail": str(item)})
            return out
    # 汇总型：chapters_with_issues
    cwi = data.get("chapters_with_issues")
    if isinstance(cwi, list) and cwi:
        return [{"chapter": c, "detail": f"chapters_with_issues 含 {c}"} for c in cwi]
    summary = data.get("summary")
    if isinstance(summary, dict) and (summary.get("failed") or summary.get("count")):
        return [{"detail": f"summary={summary}"}]
    return []


def run_gate(script: str, chapters: str, book_dir: str, mode: str) -> dict:
    env = dict(os.environ)
    if book_dir:
        env["FANQIE_BOOK_DIR"] = book_dir
    cmd = [PY, str(ROOT / "scripts" / script)]
    if mode == "all":
        cmd += ["--all", chapters, "--json"]
    else:
        cmd += ["--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)
    except Exception as e:
        return {"exit": -1, "warnings": [{"detail": f"脚本执行失败: {e}"}]}
    stdout = r.stdout or ""
    try:
        data = json.loads(stdout) if stdout.strip() else {}
    except Exception:
        # 非 JSON：跳过类提示不算告警；其余按 ERROR 工单
        if any(k in stdout for k in ("未初始化", "跳过", "自动跳过")):
            return {"exit": 0, "warnings": []}
        return {"exit": r.returncode or -1, "warnings": [{
            "detail": f"输出不可解析（rc={r.returncode}）: {(stdout or r.stderr or '')[:120]}"
        }]}
    warnings = _extract_findings(data)
    # 退出码非 0 却零 findings → 仍生成 ERROR 工单，防止漏报
    if r.returncode != 0 and not warnings:
        warnings = [{"detail": f"{script} 退出码 {r.returncode} 但未解析到 findings（fail-closed）"}]
    return {"exit": r.returncode, "warnings": warnings}


def normalize(w: dict, gate_desc: str) -> dict:
    """把各脚本告警归一为统一字段。"""
    chap = w.get("chapter") or w.get("chapter_label") or w.get("file") or "全书"
    if isinstance(chap, str) and chap.endswith(".md"):
        m = __import__("re").search(r"(\d{3,4})", chap)
        chap = f"ch{m.group(1)}" if m else chap
    return {
        "章节": chap,
        "门禁": gate_desc,
        "type": w.get("type") or w.get("类别") or w.get("level") or "告警",
        "证据": (w.get("detail") or w.get("message") or str(w))[:160],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", default="", help="章节目录（默认 --book-dir 下的 chapters/）")
    ap.add_argument("--book-dir", default="", help="书工作区目录（默认仓库内 novel/）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--p1", action="store_true", help="只输出 P0/P1 工单")
    args = ap.parse_args()

    book_dir = args.book_dir or os.environ.get("FANQIE_BOOK_DIR") or ""
    if not book_dir:
        print("错误: 必须 --book-dir 或设置 FANQIE_BOOK_DIR（禁止静默回落 novel/）")
        return 2
    chapters = args.all or str(Path(book_dir) / "chapters")
    if not Path(chapters).exists():
        print(f"错误: 章节目录不存在 {chapters}")
        return 2

    orders = []  # {编号, 章节, 严重度, 门禁, 问题, 证据, 建议}
    for script, desc, sev, advice, mode in GATES:
        res = run_gate(script, chapters, book_dir, mode)
        for w in res["warnings"]:
            # auto 模式脚本（角色状态机）在未初始化时会报「跳过」，不算工单
            if isinstance(w, dict) and (w.get("跳过") or w.get("note") in ("未初始化", "跳过")):
                continue
            n = normalize(w, desc)
            orders.append({
                "编号": f"WO-{len(orders) + 1:03d}",
                "章节": n["章节"],
                "严重度": sev,
                "门禁": desc,
                "问题": n["type"],
                "证据": n["证据"],
                "建议": advice,
            })

    orders.sort(key=lambda o: (SEV_ORDER.get(o["严重度"], 9), o["章节"]))
    if args.p1:
        orders = [o for o in orders if o["严重度"] in ("P0", "P1")]

    if args.json:
        print(json.dumps({"chapters_dir": chapters, "count": len(orders), "orders": orders},
                         ensure_ascii=False, indent=2))
        return 1 if any(o["严重度"] in ("P0", "P1") for o in orders) else 0

    # 汇总输出
    n_p0 = sum(1 for o in orders if o["严重度"] == "P0")
    n_p1 = sum(1 for o in orders if o["严重度"] == "P1")
    n_p2 = sum(1 for o in orders if o["严重度"] == "P2")
    lines = ["# 全书审计工单（book-audit.md，scripts/build_book_audit.py 生成）", "",
             f"> 聚合 11 项机器门禁，共 {len(orders)} 条工单：P0={n_p0} / P1={n_p1} / P2={n_p2}",
             "> 用法：编辑门定级 → novelist 用 apply_chapter_diff.py 逐章最小修订（先备份）→ 修订后重跑本脚本回归。", ""]
    by_ch = {}
    for o in orders:
        by_ch.setdefault(o["章节"], []).append(o)
    for ch in sorted(by_ch.keys()):
        lines.append(f"## {ch}")
        lines.append("")
        lines.append("| 编号 | 严重度 | 门禁 | 问题 | 证据 | 建议 |")
        lines.append("|------|--------|------|------|------|------|")
        for o in by_ch[ch]:
            lines.append(f"| {o['编号']} | {o['严重度']} | {o['门禁']} | {o['问题']} | {o['证据'][:50]} | {o['建议']} |")
        lines.append("")
    if not orders:
        lines.append("✅ 无工单：通过 11 条缺陷闸（不代表质量合格）。")

    out_path = Path(book_dir) / "book-audit.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"全书审计工单 -> {out_path}（{len(orders)} 条：P0={n_p0} / P1={n_p1} / P2={n_p2}）")
    return 1 if n_p0 or n_p1 else 0


if __name__ == "__main__":
    sys.exit(main())
