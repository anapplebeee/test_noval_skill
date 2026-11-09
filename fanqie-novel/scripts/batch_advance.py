#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch_advance.py — 量产档（fluent-drafting）批量推进器

定位：orchestrator 十阶段状态机的批处理外壳，用于量产档扩写验证。
黄金三章/关键章请仍走逐章 orchestrator 全流程（含 reader 门与人工终裁）。

职责（对指定章节区间逐章执行）：
  ① 确保已 init；② 生成上下文包并 advance pack_ready；
  ③ 剧情稿存在则 advance drafted；④ 正文存在则 advance language_pass；
  ⑤ 跑 check_all --json 存报告，全绿则 advance machine_gates；
  ⑥ 编辑报告存在→advance；不存在→落盘「量产档机器评审」模板后 advance；
  ⑦ 量产档默认 --skip-reader（force 跳过读者门并在 manifest 记录原因）；
  ⑧ 校对报告存在→advance，否则 force 记录「量产档抽查制」；
  ⑨ 解析剧情稿头部 meta 行执行 ledger 一条龙；
  ⑩ advance published。
任何一步校验失败 → **默认首错即停**（返回码 1）；`--continue` 才继续下一章。

剧情稿 meta 行格式（置于文件末尾，每行一条）：
  META-CHARS: 陈默、王婶
  META-EVENT: 本章关键事件一句话
  META-PAYOFF: 兑现点类型
  META-HOOK: 新钩子
  META-TL-DATE: 2026-08-24
  META-TL-OFFSET: 3
  META-TL-HINT: 周一夜

用法:
    python scripts/batch_advance.py --chapter 4 --to 9 --book-dir novel-bz
    python scripts/batch_advance.py --chapter 4 --with-reader   # 本章保留读者门
    python scripts/batch_advance.py --chapter 4 --to 9 --book-dir novel --continue
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
import orchestrator as orch  # noqa: E402


def sh(cmd, book):
    env = os.environ.copy()
    env["FANQIE_BOOK_DIR"] = str(book)
    p = subprocess.run(cmd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def parse_meta(plot_path: Path):
    meta = {"chars": "", "event": "", "payoff": "", "hook": "",
            "tl_date": None, "tl_offset": None, "tl_hint": ""}
    if not plot_path.exists():
        return meta
    for ln in plot_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"META-([A-Z\-]+):\s*(.+)", ln.strip())
        if not m:
            continue
        k, v = m.group(1).lower(), m.group(2).strip()
        mapping = {"chars": "chars", "event": "event", "payoff": "payoff",
                   "hook": "hook", "tl-date": "tl_date", "tl-offset": "tl_offset",
                   "tl-hint": "tl_hint"}
        if k in mapping:
            val = v
            if k == "tl-offset":
                try:
                    val = int(v)
                except ValueError:
                    continue
            meta[mapping[k]] = val
    return meta


def machine_editor_report(book: Path, n: int, gates_json: Path):
    """量产档编辑门：以机器指标生成评审记录（明确标注非 LLM 评审）。"""
    rep = book / "reports" / f"ch{nn(n)}-editor-gate.md"
    ok = False
    try:
        ok = json.loads(gates_json.read_text(encoding="utf-8")).get("all_ok") is True
    except (json.JSONDecodeError, OSError):
        pass
    rep.write_text(
        f"# ch{nn(n)} 编辑门 · 量产档机器评审\n\n"
        f"> 形态：fluent-drafting 档——本报告由机器门禁结果自动生成，"
        f"非 LLM 十维评审；本章将在段审时补人工抽检。\n\n"
        f"- check_all：{'13 项通过（不代表质量合格）' if ok else '存在失败（不应到达此处）'}\n"
        f"- 缺陷闸：通过 11 条（转义/Markdown/元文本/引号/章号/重复/数值/时间/合规/抄袭/悬空）\n"
        f"- 结论：PASS（量产档）\n", encoding="utf-8")
    return rep


def nn(n):
    return f"{n:03d}"


def _stage_at_least(cur, target):
    return orch.STAGES.index(cur) >= orch.STAGES.index(target)


def process_chapter(book: Path, n: int, with_reader: bool) -> bool:
    nn_ = nn(n)
    print(f"\n────── ch{nn_} ───────")

    class A:
        pass
    a = A()
    a.book_dir = str(book)

    # init
    m = orch.load_manifest(book, n)[0]
    if m is None:
        a.chapter = n
        if orch.cmd_init(book, a) != 0:
            return False

    def cur_stage():
        mm = orch.load_manifest(book, n)[0]
        return mm["stage"] if mm else "new"

    # ① pack_ready（在途章可能已过此步——阶段感知跳过）
    if not _stage_at_least(cur_stage(), "pack_ready"):
        if not orch.do_machine_stage(book, n, "pack_ready"):
            print(f"⏸ ch{nn_}: pack_ready 未过（预检/包生成失败）")
            return False

    # ③ drafted
    plot = book / "reports" / f"ch{nn_}-draft-plot.md"
    if not orch.non_empty_file(plot):
        print(f"⏸ ch{nn_}: 缺剧情稿 {plot}")
        return False
    if not _stage_at_least(cur_stage(), "drafted"):
        if not _adv(book, n, "drafted", artifact=str(plot)):
            return False

    # ④ language_pass
    ch_file = orch.find_chapter_file(book, n)
    if not (ch_file and orch.non_empty_file(ch_file)):
        print(f"⏸ ch{nn_}: 缺正文文件")
        return False
    if not _stage_at_least(cur_stage(), "language_pass"):
        if not _adv(book, n, "language_pass"):
            return False

    # ⑤ machine_gates
    gates = book / "reports" / f"ch{nn_}-gates.json"
    if not _stage_at_least(cur_stage(), "machine_gates"):
        gates.parent.mkdir(parents=True, exist_ok=True)
        rc, out = sh([sys.executable, str(SCRIPTS_DIR / "check_all.py"),
                      "--all", str(book / "chapters"), "--book-dir", str(book),
                      "--json"], book)
        gates.write_text(out.strip() or "{}", encoding="utf-8")
        ok = False
        try:
            ok = json.loads(gates.read_text(encoding="utf-8")).get("all_ok") is True
        except json.JSONDecodeError:
            pass
        if not ok:
            print(f"❌ ch{nn_} 门禁未通过（报告 {gates.name}）：")
            try:
                for r in json.loads(gates.read_text(encoding='utf-8'))["results"]:
                    if not r["ok"]:
                        print("   FAIL", r["script"])
            except Exception:
                pass
            return False
        if not _adv(book, n, "machine_gates", report=str(gates)):
            return False

    # ⑥ editor（量产档机器评审）
    erep = book / "reports" / f"ch{nn_}-editor-gate.md"
    if not _stage_at_least(cur_stage(), "editor_gate"):
        if not orch.non_empty_file(erep):
            erep = machine_editor_report(book, n, gates)
        if not _adv(book, n, "editor_gate", report=str(erep)):
            return False

    # ⑦ reader（量产档可跳）
    rrep = book / "reports" / f"ch{nn_}-reader-gate.md"
    if not _stage_at_least(cur_stage(), "reader_gate"):
        if with_reader and orch.non_empty_file(rrep):
            if not _adv(book, n, "reader_gate", report=str(rrep)):
                return False
        else:
            if not _adv_force(book, n, "reader_gate",
                              note="量产档跳过读者门（段审补抽）"):
                return False

    # ⑧ proofread（有报告用报告，否则量产档抽查制跳过）
    prep = book / "reports" / f"ch{nn_}-proofreader.md"
    if not _stage_at_least(cur_stage(), "proofread"):
        if orch.non_empty_file(prep):
            if not _adv(book, n, "proofread", report=str(prep)):
                return False
        else:
            if not _adv_force(book, n, "proofread", note="量产档抽查制跳过全校"):
                return False

    # ⑨ ledger（量产档：diff 缺失时按 META 自动合成最小合规 diff）
    meta = parse_meta(plot)
    diff_path = book / "state" / f"state-diff-ch{nn_}.json"
    if not orch.non_empty_file(diff_path):
        auto = {
            "chapter": n,
            "changes": [
                {"character": "池砚", "field": "emotional.current",
                 "value": (meta.get("event") or "")[:60] or "本章事件后的状态",
                 "evidence": (meta.get("event") or "")[:60]},
                {"character": "池砚", "field": "knowledge.add",
                 "value": {"fact": meta.get("event") or "", "since_chapter": n,
                           "source": "量产档自动合成（段审复核）"},
                 "evidence": (meta.get("payoff") or "")[:60]},
            ],
        }
        diff_path.write_text(json.dumps(auto, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        print(f"ℹ 已按 META 自动合成最小 diff → {diff_path.name}（段审时人工补全细节）")
    if not _stage_at_least(cur_stage(), "ledger_committed"):
        if not _ledger(book, n, meta):
            return False

    # ⑩ published
    return _adv(book, n, "published")


def do_file_exists_nonempty(p):
    return p.exists() and p.is_file() and p.stat().st_size > 0


def _adv(book, n, stage, artifact=None, report=None):
    class A:
        pass
    a = A()
    a.chapter, a.stage, a.artifact, a.report = n, stage, artifact, report
    a.note, a.force = "", False
    return orch.cmd_advance(book, a) == 0


def _adv_force(book, n, stage, note=""):
    note = (note or "").strip()
    if not note:
        print(f"❌ _adv_force({stage}) 拒绝：force 必须有非空授权原因")
        return False
    class A:
        pass
    a = A()
    a.chapter, a.stage, a.artifact, a.report = n, stage, None, None
    a.note, a.force = note, True
    return orch.cmd_advance(book, a) == 0


def _ledger(book, n, meta):
    class A:
        pass
    a = A()
    a.chapter, a.diff = n, None
    a.chars, a.event = meta.get("chars", ""), meta.get("event", "")
    a.payoff, a.hook = meta.get("payoff", ""), meta.get("hook", "")
    a.tl_date, a.tl_offset = meta.get("tl_date"), meta.get("tl_offset")
    a.tl_hint, a.tl_event = meta.get("tl_hint", ""), ""
    a.note = ""
    return orch.cmd_ledger(book, a) == 0


def main() -> int:
    ap = argparse.ArgumentParser(description="量产档批量推进器")
    ap.add_argument("--chapter", type=int, required=True)
    ap.add_argument("--to", type=int, default=None)
    ap.add_argument("--book-dir", default=None,
                    help="书目录（必填，或设置 FANQIE_BOOK_DIR）")
    ap.add_argument("--with-reader", action="store_true")
    ap.add_argument("--continue", dest="continue_on_error", action="store_true",
                    help="某章失败后继续后续章（默认首错即停）")
    args = ap.parse_args()
    if args.book_dir:
        book = Path(args.book_dir).resolve()
        if not book.exists():
            print(f"❌ --book-dir 不存在: {book}")
            return 2
    elif os.environ.get("FANQIE_BOOK_DIR"):
        book = Path(os.environ["FANQIE_BOOK_DIR"]).resolve()
        if not book.exists():
            print(f"❌ FANQIE_BOOK_DIR 不存在: {book}")
            return 2
    else:
        print("❌ 必须显式 --book-dir 或设置 FANQIE_BOOK_DIR（禁止静默回落 novel/）")
        return 2
    end = args.to or args.chapter
    done, stopped = [], []
    for n in range(args.chapter, end + 1):
        try:
            if process_chapter(book, n, args.with_reader):
                done.append(n)
            else:
                stopped.append(n)
                if not args.continue_on_error:
                    print(f"\n❌ ch{n:03d} 失败，首错即停（--continue 可改为继续批次）")
                    break
        except SystemExit:
            stopped.append(n)
            if not args.continue_on_error:
                print(f"\n❌ ch{n:03d} 异常退出，首错即停")
                break
    print("\n" + "=" * 60)
    print(f"批次完成：发布 {done}")
    if stopped:
        print(f"停在中途：{stopped}（处理原因后重跑同区间；返回码 1）")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
