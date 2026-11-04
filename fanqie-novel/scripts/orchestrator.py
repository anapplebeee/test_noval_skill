#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""orchestrator.py — 单章生产流水线确定性状态机（P0-4 轻量版）

背景（skill-fullauto-final-review E-2/E-3）：七阶段流程写在 203 行 Markdown 提示词里，
任何一步可被静默跳过——最危险的是阶段 7 台账步：一章 state diff 忘合入，后续所有章读旧账，
错误跨章滚雪球到段审才暴露。maxTurns 中断后无断点可续。

本脚本把「记得走流程」从 LLM 手里拿回给代码：
  · 每次阶段流转必须调用 advance —— 阶段只能逐步推进，不能跳过；
  · 每步强制校验产物（fail-loud）：包没生成不许动笔、门禁报告不绿不进编辑门、
    台账没合入不许发布；
  · 状态落盘 novel/runs/chNNN-status.json（run manifest），崩溃后 resume 断点续跑。

状态流转（严格串行）:
    new → pack_ready → drafted → language_pass → machine_gates
        → editor_gate → reader_gate → proofread → ledger_committed → published

各阶段产物校验规则:
    pack_ready       novel/context-pack-chNNN.md 存在且非空；台账有数据时不得含「> 无摘要」
    drafted          --artifact 剧情稿文件存在且非空（双稿分离第一稿的落盘证据）
    language_pass    --artifact 正文文件存在且非空（默认自动探测 novel/chapters/）
    machine_gates    --report 门禁汇总 JSON 存在且 "all_ok"=true
                     （check_all.py --json 输出存为 novel/reports/chNNN-gates.json）
    editor_gate      --report 编辑门报告存在且含 PASS 标记
    reader_gate      --report 读者门报告存在且含 PASS 标记
    proofread        --report 校对报告存在且含 PASS 标记
    ledger_committed state-diff 文件存在 + chapter-summaries.md 有本章行
                     + timeline.json 已登记本章事件（金钱账本条目缺失仅告警）
    published        全部前序完成（终态标记）

用法:
    python scripts/orchestrator.py init --chapter 3
    python scripts/orchestrator.py advance --chapter 3 --stage pack_ready
    python scripts/orchestrator.py advance --chapter 3 --stage drafted \
        --artifact novel/reports/ch003-draft-plot.md
    python scripts/orchestrator.py advance --chapter 3 --stage machine_gates \
        --report novel/reports/ch003-gates.json
    python scripts/orchestrator.py status --chapter 3        # 当前阶段 + 下一步命令
    python scripts/orchestrator.py status                    # 全部章节总览
    python scripts/orchestrator.py resume --chapter 3        # 断点续跑指引

退出码：0 成功 / 1 校验失败（拒绝流转）/ 2 参数或路径错误。
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

STAGES = [
    "new", "pack_ready", "drafted", "language_pass", "machine_gates",
    "editor_gate", "reader_gate", "proofread", "ledger_committed", "published",
]
# 精确通过标记：禁止裸词「通过」（会误匹配「未通过/不通过」）
# 合法：独立 PASS / PASS: / verdict PASS / 全绿 / 已通过（且前面没有「未/不」）
_PASS_POS = re.compile(
    r"(?:^|[^\w一-鿿])(?:PASS\b|PASS[\"'\s:：]|verdict[\"'\s:：]*\s*PASS|全绿|已通过)",
    re.I,
)
_PASS_NEG = re.compile(r"(?:未通过|不通过|未过|未全绿|FAIL|失败)", re.I)


def report_has_pass(text: str) -> bool:
    """人审报告是否明确通过。负向词优先——含「未通过/不通过/FAIL」一律不算 PASS。"""
    if _PASS_NEG.search(text):
        return False
    return bool(_PASS_POS.search(text))


CH_NUM_RE = re.compile(r"(?:ch)?0*(\d+)")


def resolve_book(args_book: str, *, require_explicit: bool = False) -> Path:
    """解析书目录。写操作建议 require_explicit=True，避免静默写进错误的 novel/。"""
    if args_book:
        p = Path(args_book).resolve()
        if not p.exists():
            print(f"❌ --book-dir 不存在: {p}")
            sys.exit(2)
        return p
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env:
        p = Path(env).resolve()
        if p.exists():
            return p
        print(f"❌ FANQIE_BOOK_DIR 不存在: {p}")
        sys.exit(2)
    if require_explicit:
        print("❌ 写操作必须显式指定 --book-dir 或设置 FANQIE_BOOK_DIR（禁止静默回落仓库 novel/）")
        sys.exit(2)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand.resolve()
    return (ROOT / "novel").resolve()


def runs_dir(book: Path) -> Path:
    d = book / "runs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def manifest_path(book: Path, ch: int) -> Path:
    return runs_dir(book) / f"ch{ch:03d}-status.json"


def load_manifest(book: Path, ch: int):
    p = manifest_path(book, ch)
    if not p.exists():
        return None, p
    try:
        return json.loads(p.read_text(encoding="utf-8")), p
    except json.JSONDecodeError as e:
        print(f"❌ manifest 损坏（{p}）: {e}\n   修复或删除后重试；历史记录见 .bak")
        sys.exit(2)


def save_manifest(book: Path, ch: int, data: dict):
    p = manifest_path(book, ch)
    if p.exists():
        bak = p.with_suffix(".json.bak")
        bak.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    data["updated"] = _now()
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def _now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def non_empty_file(p: Path) -> bool:
    return p.exists() and p.is_file() and p.stat().st_size > 0


def find_chapter_file(book: Path, ch: int):
    for pat in (f"*{ch:03d}*.md", f"*{ch}*.md", f"*-{ch}.md"):
        hits = sorted((book / "chapters").glob(pat)) if (book / "chapters").exists() else []
        if hits:
            return hits[0]
    return None


# ---------------------------------------------------------------- 校验器 ----

def v_pack_ready(book: Path, ch: int, args) -> list:
    errs = []
    # 写前预检前置（P1-1）：章纲×台账矛盾拦截，比写后打回便宜十倍
    import subprocess
    pre = SCRIPTS_DIR / "check_outline_vs_ledger.py"
    if pre.exists():
        proc = subprocess.run(
            [sys.executable, str(pre), "--chapter", str(ch), "--book-dir", str(book)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode == 1:
            errs.append("写前预检拦截：章纲与台账存在硬矛盾（check_outline_vs_ledger FAIL，"
                        "详见其输出；先修章纲或台账再动笔）")
    pack = book / f"context-pack-ch{ch:03d}.md"
    if not non_empty_file(pack):
        errs.append(f"上下文包不存在或为空: {pack}\n"
                    f"   先执行: python scripts/build_context_pack.py --chapter {ch}")
        return errs
    text = pack.read_text(encoding="utf-8", errors="replace")
    ledger = book / "chapter-summaries.md"
    if ledger.exists():
        rows = [ln for ln in ledger.read_text(encoding="utf-8", errors="replace").splitlines()
                if re.match(r"^\|\s*(?:ch)?(\d+)\s*\|", ln.strip())]
        if rows and "> 无摘要" in text:
            errs.append("上下文包摘要节为「无摘要」但台账有数据——管线断裂（fail-loud），禁止动笔")
    return errs


def _require_artifact(book: Path, ch: int, args, what: str) -> list:
    if not getattr(args, "artifact", None):
        return [f"{what}必须落盘并用 --artifact 指明路径（口头完成不算完成）"]
    p = Path(args.artifact)
    if not non_empty_file(p):
        return [f"{what}文件不存在或为空: {p}"]
    return []


def v_drafted(book: Path, ch: int, args) -> list:
    return _require_artifact(book, ch, args, "剧情稿（双稿分离第一稿）")


def v_language_pass(book: Path, ch: int, args) -> list:
    if getattr(args, "artifact", None):
        return _require_artifact(book, ch, args, "语言稿正文")
    cf = find_chapter_file(book, ch)
    if cf and non_empty_file(cf):
        return []
    return [f"未找到本章正文文件（novel/chapters/ 下匹配 {ch:03d}），"
            f"请用 --artifact 显式指明"]


def _require_report(book: Path, ch: int, args, what: str) -> list:
    rp = getattr(args, "report", None)
    if not rp:
        return [f"{what}需要 --report 指明报告文件（如 novel/reports/ch{ch:03d}-gates.json）"]
    p = Path(rp)
    if not non_empty_file(p):
        return [f"{what}报告不存在或为空: {p}"]
    text = p.read_text(encoding="utf-8", errors="replace")
    if what.startswith("机器门禁"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return [f"{what}报告不是合法 JSON——拒绝推进（fail-closed）"]
        if data.get("all_ok") is not True:
            return [f"{what}报告 all_ok 不为 true——门禁未全绿，禁止进入评审"]
    elif not report_has_pass(text):
        return [f"{what}报告无精确 PASS（或含未通过/FAIL）——未过门，禁止推进"]
    return []


def v_machine_gates(book, ch, args): return _require_report(book, ch, args, "机器门禁")
def v_editor_gate(book, ch, args): return _require_report(book, ch, args, "编辑门")
def v_reader_gate(book, ch, args): return _require_report(book, ch, args, "读者门")
def v_proofread(book, ch, args): return _require_report(book, ch, args, "校对")


def v_ledger_committed(book: Path, ch: int, args) -> list:
    errs = []
    # ① state diff 落盘
    diff = book / "state" / f"state-diff-ch{ch:03d}.json"
    if not non_empty_file(diff):
        cand = sorted((book / "state").glob(f"*{ch}*")) if (book / "state").exists() else []
        if cand:
            diff = cand[0]
        else:
            errs.append(f"state diff 未落盘: {diff}（阶段 7 台账步第①件）")
    # ② 摘要入表
    summ = book / "chapter-summaries.md"
    has_row = False
    if summ.exists():
        body = summ.read_text(encoding="utf-8", errors="replace")
        has_row = any(re.match(rf"^\|\s*(?:ch)?0*{ch}\s*\|", ln.strip())
                      for ln in body.splitlines())
    if not has_row:
        errs.append(f"chapter-summaries.md 无第 {ch} 章行（阶段 7 台账步第②件）")
    # ③ 时间线登记（与 check_timeline_math 覆盖规则一致）
    tl = book / "settings" / "timeline.json"
    if not tl.exists():
        errs.append("timeline.json 不存在——台账步须先创建 settings/timeline.json 并登记本章事件")
    else:
        try:
            events = json.loads(tl.read_text(encoding="utf-8")).get("events") or []
            if not any(e.get("chapter") == ch for e in events):
                errs.append(f"timeline.json 未登记第 {ch} 章事件（阶段 7 台账步第③件）")
        except (json.JSONDecodeError, OSError):
            errs.append("timeline.json 解析失败，无法确认时间线登记")
    # ④ 金钱账本（可能整章无金额变动，缺失只告警不拦截）
    ml = book / "settings" / "money-ledger.json"
    if ml.exists():
        try:
            entries = json.loads(ml.read_text(encoding="utf-8")).get("entries") or []
            if not any(e.get("chapter") == ch for e in entries):
                print(f"⚠ 第 {ch} 章无金钱账本条目——若本章确无金额变动可忽略，否则补登记")
        except (json.JSONDecodeError, OSError):
            print(f"⚠ money-ledger.json 解析失败，跳过金钱登记检查")
    return errs


def v_published(book: Path, ch: int, args) -> list:
    cf = find_chapter_file(book, ch)
    if not cf or not non_empty_file(cf):
        return [f"发布终校失败：找不到本章正文"]
    return []


VALIDATORS = {
    "pack_ready": v_pack_ready,
    "drafted": v_drafted,
    "language_pass": v_language_pass,
    "machine_gates": v_machine_gates,
    "editor_gate": v_editor_gate,
    "reader_gate": v_reader_gate,
    "proofread": v_proofread,
    "ledger_committed": v_ledger_committed,
    "published": v_published,
}


# ---------------------------------------------------------------- 命令 ------

def cmd_init(book: Path, args) -> int:
    m, _ = load_manifest(book, args.chapter)
    if m:
        print(f"ch{args.chapter:03d} 已存在（当前阶段 {m['stage']}），无需重复 init")
        return 0
    data = {
        "chapter": args.chapter,
        "book_dir": str(book),
        "created": _now(),
        "stage": "new",
        "history": [],
    }
    p = save_manifest(book, args.chapter, data)
    print(f"✅ 已创建 run manifest: {p}")
    print_next(book, args.chapter, "new")
    return 0


def cmd_advance(book: Path, args) -> int:
    m, _ = load_manifest(book, args.chapter)
    if m is None:
        print(f"❌ ch{args.chapter:03d} 尚未 init——先执行 orchestrator.py init --chapter {args.chapter}")
        return 2
    target = args.stage
    if target not in VALIDATORS:
        print(f"❌ 未知阶段: {target}\n   合法阶段: {' → '.join(STAGES)}")
        return 2
    cur = m.get("stage", "new")
    ci, ti = STAGES.index(cur), STAGES.index(target)
    if ti <= ci:
        print(f"❌ 非法流转: 当前已是 {cur}，不能回退或重复推进到 {target}"
              f"（如需修复用 --force 并在 --note 写明原因）")
        return 1
    if ti > ci + 1:
        skipped = STAGES[ci + 1:ti]
        print(f"❌ 禁止跳阶段: {cur} → {target} 会跳过 {skipped}。\n"
              f"   流程必须逐步推进；被跳过的环节就是未来跨章崩坏的入口。")
        return 1
    note = (getattr(args, "note", None) or "").strip()
    if args.force:
        if not note:
            print("❌ --force 必须附非空 --note（授权原因），禁止无审计强制放行")
            return 2
        if ti == ci + 1:
            pass  # force 只允许正常顺序下覆盖产物校验，不允许跳阶段
        else:
            print("❌ --force 不能跳阶段")
            return 1
    else:
        errs = VALIDATORS[target](book, args.chapter, args)
        if errs:
            print(f"❌ 阶段 [{target}] 产物校验未通过，拒绝流转：")
            for e in errs:
                print(f"   - {e}")
            return 1
    m["stage"] = target
    m.setdefault("history", []).append({
        "stage": target, "at": _now(),
        "artifact": getattr(args, "artifact", None) or getattr(args, "report", None),
        "force": bool(args.force),
        "note": note,
    })
    p = save_manifest(book, args.chapter, m)
    print(f"✅ ch{args.chapter:03d} 流转: {cur} → {target}  （manifest: {p}）")
    if target != "published":
        print_next(book, args.chapter, target)
    else:
        print(f"🎉 ch{args.chapter:03d} 发布完成。")
    return 0


def print_next(book: Path, ch: int, cur: str):
    nxt = STAGES[STAGES.index(cur) + 1] if STAGES.index(cur) + 1 < len(STAGES) else None
    hints = {
        "pack_ready": f"run-machine 可自动完成（预检+上下文包）",
        "drafted": "【LLM·novelist】产出剧情稿并落盘 novel/reports/chNNN-draft-plot.md（禁文笔规则）→ advance --artifact <文件>",
        "language_pass": "【LLM·novelist】喂范文重写语言稿 → 正文落盘 novel/chapters/ → advance",
        "machine_gates": f"run-machine 可自动完成（check_all --json 存报告）",
        "editor_gate": "【LLM·editor】十维评审（3 次采样中位数+对锚）→ 报告落盘 → advance --report <文件>",
        "reader_gate": "【LLM·reader】画像盲评 → 报告落盘 → advance --report <文件>",
        "proofread": "【LLM·proofreader】三校 → 报告落盘 → advance --report <文件>",
        "ledger_committed": "ledger 命令一条龙（state diff 合入/摘要入表/timeline 登记/narrative memory）",
        "published": "",
    }
    if nxt:
        print(f"▶ 下一阶段 [{nxt}]: {hints.get(nxt, '')}")


# ---------------------------------------------------------------------------
# 流水线驱动器（v1.3.6）：机器步骤自执行，LLM 步骤变成待办动作卡
# ---------------------------------------------------------------------------

def _sh(cmd: list, env_book: Path) -> int:
    import subprocess
    env = os.environ.copy()
    env["FANQIE_BOOK_DIR"] = str(env_book)
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    out = (proc.stdout or "") + (("\n[stderr] " + proc.stderr) if proc.stderr else "")
    tail = "\n".join(ln for ln in out.splitlines() if ln.strip())[-1200:]
    print(tail)
    return proc.returncode


def _advance_internal(book: Path, ch: int, target: str, artifact=None, report=None) -> bool:
    """advance 的函数版（供 run-machine 复用）；失败打印原因返回 False。"""

    class _A:
        pass
    a = _A()
    a.chapter, a.stage, a.artifact, a.report, a.note, a.force = ch, target, artifact, report, "", False
    return cmd_advance(book, a) == 0


MACHINE_NEXT = {"pack_ready", "machine_gates"}
# do_machine_stage 返回值：ok=已推进 / need_llm=待角色 / fail=机器失败
ST_OK, ST_NEED_LLM, ST_FAIL = "ok", "need_llm", "fail"


def do_machine_stage(book: Path, ch: int, nxt: str) -> str:
    """执行 nxt 阶段的机器步骤。返回 ST_OK / ST_NEED_LLM / ST_FAIL。"""
    if nxt not in MACHINE_NEXT:
        return ST_NEED_LLM
    if nxt == "pack_ready":
        rc = _sh([sys.executable, str(SCRIPTS_DIR / "build_context_pack.py"),
                  "--chapter", str(ch), "--book-dir", str(book)], book)
        if rc != 0:
            return ST_FAIL
        return ST_OK if _advance_internal(book, ch, "pack_ready") else ST_FAIL
    if nxt == "machine_gates":
        rep = book / "reports" / f"ch{ch:03d}-gates.json"
        rep.parent.mkdir(parents=True, exist_ok=True)
        import subprocess
        env = os.environ.copy()
        env["FANQIE_BOOK_DIR"] = str(book)
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "check_all.py"), "--all", str(book / "chapters"),
             "--book-dir", str(book), "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
        rep.write_text(proc.stdout or "{}", encoding="utf-8")
        ok_json = False
        try:
            ok_json = json.loads(rep.read_text(encoding="utf-8")).get("all_ok") is True
        except json.JSONDecodeError:
            pass
        if proc.returncode != 0 or not ok_json:
            print(f"❌ 门禁未全绿（rc={proc.returncode}, all_ok={ok_json}），报告已存 {rep}——修复后重跑 run-machine")
            return ST_FAIL
        return ST_OK if _advance_internal(book, ch, "machine_gates", report=str(rep)) else ST_FAIL
    return ST_NEED_LLM


def cmd_run_machine(book: Path, args) -> int:
    """从当前阶段起，自动执行所有机器可完成的阶段；停在第一个 LLM 待办前并打动作卡。"""
    for _ in range(len(STAGES)):
        m = load_manifest(book, args.chapter)[0]
        if m is None:
            print(f"❌ ch{args.chapter:03d} 尚未 init")
            return 2
        cur = m["stage"]
        if cur == "published":
            print(f"🎉 ch{args.chapter:03d} 已发布，无机器待办")
            return 0
        nxt = STAGES[STAGES.index(cur) + 1]
        st = do_machine_stage(book, args.chapter, nxt)
        if st == ST_OK:
            continue
        if st == ST_FAIL:
            print(f"❌ ch{args.chapter:03d} 机器阶段 [{nxt}] 失败——不推进、不发布")
            return 1
        print("\n" + "=" * 60)
        print(f"⏸ ch{args.chapter:03d} 停在 [{cur}]：下一步需要角色产出（机器不可代劳）")
        print_next(book, args.chapter, cur)
        return 0
    return 0


def cmd_queue(book: Path, args) -> int:
    """扫描全部 manifest：整块待办总览（每章当前阶段+下一步负责人）。"""
    manifests = sorted(runs_dir(book).glob("ch*-status.json"))
    if not manifests:
        print("（尚无任何 run manifest——用 orchestrator.py init --chapter N 开工）")
        return 0
    llm_owner = {"drafted": "novelist", "language_pass": "novelist",
                 "editor_gate": "editor", "reader_gate": "reader", "proofread": "proofreader"}
    machine_next = {"new": "pack_ready", "language_pass": "machine_gates",
                    "ledger_committed": "published"}
    print(f"{'章':<7}{'当前阶段':<18}{'下一步':<30}负责")
    for mf in manifests:
        try:
            d = json.loads(mf.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        ch, st = d["chapter"], d["stage"]
        if st == "published":
            print(f"ch{ch:03d}  {st:<18}{'—':<30}✓")
            continue
        nxt = STAGES[STAGES.index(st) + 1]
        if st in machine_next or nxt in MACHINE_NEXT:
            owner = "🔧 run-machine"
        else:
            owner = f"🤖 {llm_owner.get(nxt, 'team-lead')}"
        print(f"ch{ch:03d}  {st:<18}{nxt:<30}{owner}")
    return 0


def cmd_ledger(book: Path, args) -> int:
    """台账步一条龙（固化 architect 四件套）：diff 合入→摘要入表→timeline 登记→记忆重建→校验推进。"""
    m, _ = load_manifest(book, args.chapter)
    if m is None:
        print(f"❌ ch{args.chapter:03d} 尚未 init")
        return 2
    ch = args.chapter
    errs = []

    # ① state diff 合入
    diff_path = Path(args.diff) if args.diff else book / "state" / f"state-diff-ch{ch:03d}.json"
    if not non_empty_file(diff_path):
        errs.append(f"state diff 不存在: {diff_path}")
    else:
        rc = _sh([sys.executable, str(SCRIPTS_DIR / "apply_state_diff.py"),
                  "--state", str(book / "state" / "characters.json"),
                  "--diff", str(diff_path), "--write"], book)
        if rc != 0:
            errs.append(f"apply_state_diff 退出码 {rc}——坏 diff 当场退回")

    # ② 摘要入表
    sum_path = book / "chapter-summaries.md"
    row = " | ".join([str(ch), args.chars or "—", args.event or "—",
                      args.payoff or "—", args.hook or "—",
                      dt.date.today().isoformat()])
    if not all([args.chars, args.event, args.payoff, args.hook]):
        warn_ = "摘要四要素存在空值（chars/event/payoff/hook）——敷衍摘要会被 check_summary_quality 打回"
        print(f"⚠ {warn_}")
    if not sum_path.exists():
        errs.append("chapter-summaries.md 不存在")
    else:
        lines = sum_path.read_text(encoding="utf-8", errors="replace").splitlines()
        last_data = -1
        dup = False
        for i, ln in enumerate(lines):
            if re.match(rf"^\|\s*(?:ch)?0*{ch}\s*\|", ln.strip()):
                # 幂等恢复：部分失败的 ledger 重跑属正常路径；内容质量由
                # check_summary_quality（含章号重复检测）把关
                print(f"ℹ 第 {ch} 章摘要行已存在——视为已登记（幂等跳过）")
                dup = True
                break
            if re.match(r"^\|\s*(?:ch)?\d+\s*\|", ln.strip()):
                last_data = i
        if not dup:
            if last_data < 0:
                # 首条摘要：插到表头分隔行之后（表头契约由 check_summary_quality 把关）
                sep = -1
                for i, ln in enumerate(lines):
                    if ln.strip().startswith("| 章") or "出场人物" in ln:
                        sep = i + 1  # 分隔行
                        break
                if sep < 0:
                    errs.append("未找到摘要表头（先建「| 章 | 出场人物 | …」表）")
                else:
                    lines.insert(sep + 1, f"| {row} |")
                    sum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    print(f"✅ 首条摘要行已插入第 {sep + 2} 行")
            else:
                lines.insert(last_data + 1, f"| {row} |")
                sum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
                print(f"✅ 摘要行已插入第 {last_data + 2} 行")

    # ③ timeline 登记
    tl_path = book / "settings" / "timeline.json"
    if args.tl_date or args.tl_offset is not None:
        if not tl_path.exists():
            errs.append("--tl-* 提供了但 timeline.json 不存在")
        else:
            try:
                tl = json.loads(tl_path.read_text(encoding="utf-8"))
                tl.setdefault("events", [])
                existing = next((e for e in tl["events"] if e.get("chapter") == ch), None)
                entry = {
                    "chapter": ch,
                    "day_offset": args.tl_offset,
                    "date": args.tl_date,
                    "time_hint": args.tl_hint or "",
                    "event": args.tl_event or args.event or "",
                    "characters": [c.strip() for c in (args.chars or "").split("、") if c.strip()],
                }
                if existing is not None:
                    existing.update(entry)  # 幂等：同章重跑更新而非重复追加
                    print("✅ timeline.json 已更新本章事件（幂等）")
                else:
                    tl["events"].append(entry)
                    print("✅ timeline.json 已登记本章事件")
                tl_path.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
            except (json.JSONDecodeError, OSError) as e:
                errs.append(f"timeline.json 更新失败: {e}")

    if errs:
        print("❌ 台账步未完成：")
        for e in errs:
            print(f"   - {e}")
        return 1

    # ④ narrative memory（每 5 章块）
    if ch % 5 == 0:
        _sh([sys.executable, str(SCRIPTS_DIR / "build_narrative_memory.py"),
             "--book-dir", str(book)], book)
    else:
        print("（非 5 章边界，跳过 build_narrative_memory）")

    # ⑤ 校验并推进
    rc = _sh([sys.executable, str(SCRIPTS_DIR / "check_timeline_math.py"),
              "--book-dir", str(book)], book)
    if rc != 0:
        print("❌ 时间线复算未过——请核对本次登记后重跑 ledger")
        return 1
    rc = _sh([sys.executable, str(SCRIPTS_DIR / "check_summary_quality.py"),
              "--book-dir", str(book)], book)
    if rc != 0:
        print("❌ 摘要质检未过——请修正后重跑 ledger")
        return 1
    return 0 if _advance_internal(book, ch, "ledger_committed") else 1


def cmd_status(book: Path, args) -> int:
    if args.chapter:
        m, p = load_manifest(book, args.chapter)
        if m is None:
            print(f"ch{args.chapter:03d}: 未初始化")
            return 0
        print(f"ch{m['chapter']:03d} · 阶段={m['stage']} · 更新于 {m.get('updated')}")
        for h in m.get("history", []):
            mark = "⚠(force)" if h.get("force") else ""
            print(f"   {h['at']}  {h['stage']:<16}{mark} {h.get('artifact') or ''}")
        if m["stage"] != "published":
            print_next(book, m["chapter"], m["stage"])
        _ = p
        return 0
    manifests = sorted(runs_dir(book).glob("ch*-status.json"))
    if not manifests:
        print("（尚无任何 run manifest）")
        return 0
    print(f"{'章':<6}{'阶段':<18}更新时间")
    for mf in manifests:
        try:
            d = json.loads(mf.read_text(encoding="utf-8"))
            print(f"ch{d['chapter']:03d}  {d['stage']:<18}{d.get('updated', '')}")
        except (json.JSONDecodeError, KeyError):
            print(f"{mf.name}: manifest 损坏")
    return 0


def cmd_resume(book: Path, args) -> int:
    m, _ = load_manifest(book, args.chapter)
    if m is None:
        print(f"❌ ch{args.chapter:03d} 无 manifest，从 init 开始:")
        print(f"   python scripts/orchestrator.py init --chapter {args.chapter}")
        return 0
    cur = m["stage"]
    nxt = STAGES[STAGES.index(cur) + 1] if STAGES.index(cur) + 1 < len(STAGES) else None
    print(f"ch{m['chapter']:03d} 断点续跑 · 当前阶段: {cur}" +
          ("（已完成）" if not nxt else f" · 待执行: {nxt}"))
    if nxt:
        print_next(book, m["chapter"], cur)
        print("\n恢复命令:")
        print(f"   python scripts/orchestrator.py advance --chapter {m['chapter']} "
              f"--stage {nxt} [--artifact/--report <产物>] ")
    return 0


def cmd_cost(book: Path, args) -> int:
    """记录本章 LLM 消耗并对照预算（断层4 最小落地：让成本可见、可停）。"""
    m, _ = load_manifest(book, args.chapter)
    if m is None:
        print(f"❌ ch{args.chapter:03d} 尚未 init")
        return 2
    m.setdefault("cost_log", []).append({
        "at": _now(), "stage": m["stage"],
        "tokens": args.tokens, "llm_calls": args.calls, "note": args.note or "",
    })
    save_manifest(book, args.chapter, m)
    total_tokens = sum(c.get("tokens") or 0 for c in m["cost_log"])
    total_calls = sum(c.get("llm_calls") or 0 for c in m["cost_log"])
    budget = _read_token_budget(book)
    line = f"ch{args.chapter:03d} 累计: {total_tokens} tokens / {total_calls} 次 LLM 调用"
    if budget:
        pct = total_tokens / budget * 100
        line += f" · 预算 {budget}（已用 {pct:.0f}%）"
        if pct >= 100:
            print(f"❌ {line} —— 超预算，强制停在最近的批量闸口，推送作者裁决")
            return 1
        if pct >= 80:
            print(f"⚠ {line} —— 逼近预算：完成本章后建议停在批量闸口复核成本结构")
            return 0
    print(f"✅ {line}")
    return 0


def _read_token_budget(book: Path):
    bc = book / "settings" / "book-config.md"
    if not bc.exists():
        return None
    m = re.search(r"单章token预算[^\d]{0,8}(\d+)", bc.read_text(encoding="utf-8", errors="replace"))
    return int(m.group(1)) if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description="单章生产流水线确定性状态机", allow_abbrev=False)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--book-dir", default=None)
    sub = ap.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init", parents=[common])
    p_init.add_argument("--chapter", type=int, required=True)

    p_adv = sub.add_parser("advance", parents=[common])
    p_adv.add_argument("--chapter", type=int, required=True)
    p_adv.add_argument("--stage", required=True)
    p_adv.add_argument("--artifact", default=None)
    p_adv.add_argument("--report", default=None)
    p_adv.add_argument("--note", default="")
    p_adv.add_argument("--force", action="store_true",
                       help="跳过产物校验强制流转（仅限同序下一步；须写 --note 说明）")

    p_st = sub.add_parser("status", parents=[common])
    p_st.add_argument("--chapter", type=int, default=None)

    p_rs = sub.add_parser("resume", parents=[common])
    p_rs.add_argument("--chapter", type=int, required=True)

    p_cost = sub.add_parser("cost", parents=[common],
                            help="记录本章 LLM 消耗并对照 book-config「单章token预算」")
    p_cost.add_argument("--chapter", type=int, required=True)
    p_cost.add_argument("--tokens", type=int, default=0)
    p_cost.add_argument("--calls", type=int, default=0)
    p_cost.add_argument("--note", default="")

    p_rm = sub.add_parser("run-machine", parents=[common],
                          help="自动执行当前章所有机器可完成阶段，停在第一个 LLM 待办前")
    p_rm.add_argument("--chapter", type=int, required=True)

    sub.add_parser("queue", parents=[common], help="全部章节待办总览（机器 vs 角色产出）")

    p_led = sub.add_parser("ledger", parents=[common],
                           help="台账步一条龙：diff 合入→摘要入表→timeline 登记→复算→推进")
    p_led.add_argument("--chapter", type=int, required=True)
    p_led.add_argument("--diff", default=None, help="state diff 文件（默认 novel/state/state-diff-chNNN.json）")
    p_led.add_argument("--chars", default="", help="本章出场人物（顿号分隔）")
    p_led.add_argument("--event", default="", help="关键事件摘要")
    p_led.add_argument("--payoff", default="", help="兑现点")
    p_led.add_argument("--hook", default="", help="新钩子")
    p_led.add_argument("--tl-date", default=None, help="timeline 登记日期 YYYY-MM-DD")
    p_led.add_argument("--tl-offset", type=int, default=None, help="相对锚点天数偏移")
    p_led.add_argument("--tl-hint", default="", help="时间提示（如 早七点/当晚）")
    p_led.add_argument("--tl-event", default="", help="时间线事件描述（默认复用 --event）")

    args = ap.parse_args()
    if not args.cmd:
        ap.print_help()
        return 2
    # 写操作必须显式书目录，防止静默写进错误的 novel/
    write_cmds = {"init", "advance", "run-machine", "ledger", "cost"}
    book = resolve_book(args.book_dir, require_explicit=args.cmd in write_cmds)
    if args.cmd == "init":
        return cmd_init(book, args)
    if args.cmd == "advance":
        return cmd_advance(book, args)
    if args.cmd == "status":
        return cmd_status(book, args)
    if args.cmd == "resume":
        return cmd_resume(book, args)
    if args.cmd == "cost":
        return cmd_cost(book, args)
    if args.cmd == "run-machine":
        return cmd_run_machine(book, args)
    if args.cmd == "queue":
        return cmd_queue(book, args)
    if args.cmd == "ledger":
        return cmd_ledger(book, args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
