#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
eval_skill.py — fanqie-novel skill 效果量化评估台（P1）

用一本书的现有章节作为固定样本，量化 skill 各零件的有效性，支持「接入前 vs 接入后」对比：
  - 机器门禁通过率（check_all --json --book-dir）：11 项逐章/整体 PASS 率
  - 章末钩子曲线（check_hook_chain --json）
  - 开篇留存（check_opening_retention --json --chapters 3）
  - 去 AI 腔词频（自扫章节：禁止词/高频词/警报词，按 SKILL.md 四层表）
  - 对话占比分布（自扫：引号句密度粗估）
  - 叙事记忆回收（build_narrative_memory --check 摘要）

输出：
  <book-dir>/eval-report.md
  <book-dir>/eval-report.json   （便于前后对比）

用法：
  python scripts/eval_skill.py --book-dir X:/doc/novel/我的钱会说话
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent

# SKILL.md 去 AI 腔四层表（与 skill 口径一致）
BANNED = ["仿佛", "似乎", "宛如", "宛若", "不禁", "忍不住", "莫名"]
HIGH_FREQ = ["忽然", "突然", "顿时", "瞬间", "竟然", "居然", "内心深处", "他感到", "他意识到"]  # 每章合计<=3
ALERT = ["微微", "轻轻", "缓缓", "渐渐", "一丝", "一抹"]  # 每章累计<=5


def run_json(script, args):
    r = subprocess.run([sys.executable, str(SKILL_DIR / script)] + args,
                       capture_output=True, text=True, encoding="utf-8")
    try:
        return r.returncode, json.loads(r.stdout)
    except Exception:
        return r.returncode, {"_raw": r.stdout[:500]}


def scan_ai_flavor(chapters):
    banned_total = high_total = alert_total = 0
    per = []
    for p in chapters:
        t = p.read_text(encoding="utf-8")
        b = sum(t.count(w) for w in BANNED)
        h = sum(t.count(w) for w in HIGH_FREQ)
        a = sum(t.count(w) for w in ALERT)
        banned_total += b
        high_total += h
        alert_total += a
        per.append((p.stem, b, h, a))
    return banned_total, high_total, alert_total, per


QUOTE_CHARS = "“\u201d\u2018\u2019\u300c\u300d\u300e\u300f"

def dialogue_density(chapters):
    """对话占比粗估：含引号字符的行数 / 非空行数。覆盖 “”‘’「」『』 等风格，仅作基线分布。"""
    res = []
    for p in chapters:
        t = p.read_text(encoding="utf-8")
        lines = [l for l in t.splitlines() if l.strip()]
        if not lines:
            continue
        dlg = sum(1 for l in lines if any(c in QUOTE_CHARS for c in l))
        ratio = round(dlg / len(lines) * 100, 1)
        res.append((p.stem, ratio))
    return res


def main():
    ap = argparse.ArgumentParser(description="fanqie-novel skill 效果量化评估台")
    ap.add_argument("--book-dir", required=True, help="书目录（含 chapters/）")
    args = ap.parse_args()

    book = Path(args.book_dir).resolve()
    chapters_dir = book / "chapters"
    if not chapters_dir.exists():
        print(f"[错误] 章节目录不存在：{chapters_dir}", file=sys.stderr)
        return 2
    chapters = sorted(chapters_dir.glob("*.md"),
                      key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    out = []
    out.append("# skill 效果量化评估台（eval harness · P1）")
    out.append(f"> 生成时间：{now}　书：{book}　样本章数：{len(chapters)}")
    out.append("> 固定样本量化基线；skill 改动前后各跑一次即可对比『接入前 vs 接入后』收益。")
    out.append("")

    # 1. 门禁通过率
    rc, data = run_json("check_all.py", ["--all", str(chapters_dir), "--book-dir", str(book), "--json"])
    out.append("## 一、机器门禁通过率（check_all --json）")
    if isinstance(data, dict) and "results" in data:
        for r in data["results"]:
            mark = "PASS" if r["ok"] else "FAIL"
            out.append(f"- [{mark}] `{r['script']}`（退出码 {r['exit_code']}，告警~{r['warnings']}）")
        out.append(f"- **整体**：{'全绿 ✅' if data.get('all_ok') else '存在 FAIL ⚠️'}（{len(data['results'])} 项）")
        gate_all_ok = bool(data.get("all_ok"))
    else:
        out.append(f"- (check_all 未返回 JSON，退出码 {rc})")
        gate_all_ok = False
    out.append("")

    # 2. 钩子曲线
    rc, hdata = run_json("check_hook_chain.py", ["--all", str(chapters_dir), "--json"])
    out.append("## 二、章末钩子强度曲线（check_hook_chain --json）")
    if isinstance(hdata, dict) and "levels" in hdata:
        curve = " ".join(f"ch{l['chapter']}:{l['level']}" for l in hdata["levels"])
        out.append(f"- 曲线：{curve}")
        out.append(f"- 警告：{hdata.get('warnings') or '无'}")
    else:
        out.append(f"- (退出码 {rc}，未返回 levels)")
    out.append("")

    # 3. 开篇留存
    rc, odata = run_json("check_opening_retention.py",
                         ["--all", str(chapters_dir), "--chapters", "3", "--json"])
    out.append("## 三、开篇留存冷读（前 3 章 · check_opening_retention --json）")
    if isinstance(odata, dict):
        out.append(f"- 摘要：{json.dumps(odata, ensure_ascii=False)[:800]}")
    else:
        out.append(f"- (退出码 {rc})")
    out.append("")

    # 4. 去 AI 腔词频
    bt, ht, at, per = scan_ai_flavor(chapters)
    out.append("## 四、去 AI 腔词频（自扫 · SKILL.md 四层表）")
    out.append(f"- 禁止词合计：**{bt}**（目标 0）")
    out.append(f"- 高频词合计：**{ht}**（每章≤3 → 总上限 {len(chapters) * 3}）")
    out.append(f"- 警报词合计：**{at}**（每章≤5 → 总上限 {len(chapters) * 5}）")
    out.append("- 逐章：")
    for stem, b, h, a in per:
        flag = " ⚠️" if (b > 0 or h > 3 or a > 5) else ""
        out.append(f"  - {stem}: 禁{b}/高{h}/警{a}{flag}")
    out.append("")

    # 5. 对话占比
    dr = dialogue_density(chapters)
    out.append("## 五、对话占比分布（引号句密度粗估）")
    for stem, ratio in dr:
        flag = " ⚠️<25%" if ratio < 25 else (" ⚠️>60%" if ratio > 60 else "")
        out.append(f"  - {stem}: ~{ratio}%{flag}")
    out.append("")

    # 6. 叙事记忆
    rcn = subprocess.run([sys.executable, str(SKILL_DIR / "build_narrative_memory.py"),
                          "--book-dir", str(book), "--check"],
                         capture_output=True, text=True, encoding="utf-8")
    out.append("## 六、叙事记忆回收（build_narrative_memory --check）")
    any_line = False
    for line in rcn.stdout.splitlines():
        s = line.strip()
        if s and ("锚点" in s or "失忆" in s or "豁免" in s or s.startswith("✅") or s.startswith("⚠")):
            out.append(f"- {s}")
            any_line = True
    if not any_line:
        out.append("- (无摘要行)")
    out.append("")

    # 7. 健康分（示例口径）
    health = 100 if (gate_all_ok and bt == 0) else (80 if gate_all_ok else 50)
    out.append("## 七、skill 健康分（示例口径）")
    out.append(f"- 门禁全绿={gate_all_ok}；禁止词=0→{bt == 0}；综合参考分≈**{health}/100**")
    out.append("")

    report = book / "eval-report.md"
    report.write_text("\n".join(out), encoding="utf-8")
    with open(book / "eval-report.json", "w", encoding="utf-8") as _jf:
        json.dump({
            "book": str(book), "chapters": len(chapters), "gate_all_ok": gate_all_ok,
            "banned_total": bt, "high_total": ht, "alert_total": at,
            "hook_levels": hdata.get("levels") if isinstance(hdata, dict) else None,
            "time": now,
        }, _jf, ensure_ascii=False, indent=2)
    print(f"[eval 完成] -> {report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
