#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_money_ledger.py — 结构化金钱账本复算门禁 · 第 15 项

背景（skill-quality-audit B2 / v2 D-O2）：check_numeric_consistency.py 只查
「已登记」数值的字面一致性，没有账本能主动闭合复算。市井/商战文每章都有可核算
数字（余额/营业额/欠款），editor 人肉心算在日更压力下必然漏——本脚本把算术
从生成端挪到检查端。

数据源：novel/settings/money-ledger.json。两类条目：
  anchor —— 正文声明的数值锚点：同 account+key 跨章出现且数值不一致、
            且无 change 说明 → FAIL（数值漂移）。
  flow   —— 收支流水：同一账户按章序排列后，逐条复算
            balance_after[n] == balance_after[n-1] + delta[n] → 断裂即 FAIL。
            （首条 flow 以自身 balance_after 为起点，不强制 opening）

附加：
  身份量级校验（联动 38 号档案）——账户配置 magnitude_ceiling 时，
  |balance_after| 超限 → WARN（防"沈家少爷 17 万赌债"式穿帮，人工终裁）。
  覆盖检查 —— 有已发布章节但账本零条目 → WARN。

用法:
    python scripts/check_money_ledger.py                     # 自动探测 novel/
    python scripts/check_money_ledger.py --book-dir novel

退出码：0 全过 / 1 存在 FAIL / 2 参数或路径错误。
"""
import argparse
import json
import os
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent

fails = []
warns = []


def fail(msg):
    fails.append(msg)
    print(f"❌ {msg}")


def warn(msg):
    warns.append(msg)
    print(f"⚠ {msg}")


def ok(msg):
    print(f"✅ {msg}")


def resolve_book(args_book: str) -> Path:
    if args_book:
        return Path(args_book)
    env = os.environ.get("FANQIE_BOOK_DIR")
    if env and Path(env).exists():
        return Path(env)
    for cand in (ROOT / "novel", Path.cwd() / "novel"):
        if cand.exists():
            return cand
    return ROOT / "novel"


def published_chapters(book: Path):
    ch_dir = book / "chapters"
    nums = set()
    if ch_dir.exists():
        for f in sorted(ch_dir.glob("*.md")):
            m = __import__("re").search(r"(?:ch)?0*(\d+)", f.stem)
            if m:
                nums.add(int(m.group(1)))
    return nums


def main() -> int:
    import re

    ap = argparse.ArgumentParser(description="结构化金钱账本复算门禁")
    ap.add_argument("--book-dir", default=None)
    args = ap.parse_args()

    book = resolve_book(args.book_dir)
    ml_path = book / "settings" / "money-ledger.json"

    print("=" * 60)
    print(f"check_money_ledger · 台账: {ml_path}")
    print("=" * 60)

    if not ml_path.exists():
        print("⏭ money-ledger.json 不存在——金钱闭合复算未执行（本项记为未检查，不计通过；"
              "schema 见脚本头注释）")
        return 3
    try:
        data = json.loads(ml_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        fail(f"money-ledger.json 解析失败: {e}")
        return _exit()

    accounts = data.get("accounts") or {}
    entries = data.get("entries") or []
    if not entries:
        if published_chapters(book):
            warn("账本零条目但已有已发布章节——金额锚点未登记，漂移风险自担")
        else:
            ok("新书未开更，账本为空（放行）")
        return _exit()

    for e in entries:
        e["_ch"] = e.get("chapter")
        if not isinstance(e["_ch"], int) or e["_ch"] < 1:
            fail(f"条目 chapter 非法: {e.get('chapter')!r} → {e.get('item', e.get('key', '?'))}")

    # ---- anchor：跨章同键漂移检测 ----
    anchors = {}
    for e in sorted((x for x in entries if x.get("type") == "anchor"),
                    key=lambda x: (x["_ch"] if isinstance(x["_ch"], int) else 0)):
        acc, key = e.get("account"), e.get("key")
        if not acc or not key:
            fail(f"anchor 条目缺 account/key: {e}")
            continue
        val = e.get("value")
        if not isinstance(val, (int, float)):
            fail(f"ch{e['_ch']} anchor「{acc}/{key}」value 非数值: {val!r}")
            continue
        slot = anchors.setdefault((acc, key), [])
        for ch0, v0 in slot:
            if v0 != val and not e.get("change"):
                fail(f"数值漂移：「{acc}/{key}」ch{ch0}={v0} → ch{e['_ch']}={val}"
                     f"，且本条未带 change 说明（改值必须显式登记变动原因）")
        slot.append((e["_ch"], val))

    # ---- flow：同一账户流水闭合复算 ----
    flows = {}
    for e in sorted((x for x in entries if x.get("type") == "flow"),
                    key=lambda x: (x["_ch"] if isinstance(x["_ch"], int) else 0,
                                   x.get("_seq", 0))):
        acc = e.get("account")
        if not acc:
            fail(f"flow 条目缺 account: {e.get('item')}")
            continue
        flows.setdefault(acc, []).append(e)

    for acc, rows in flows.items():
        acc_cfg = accounts.get(acc) or {}
        # 期初锚点：balance_key 指定的 anchor（如「现金余额」）作为链条起点，
        # 使首条流水也参与复算（否则单条流水的算术错误无法被检出——实测验证过的盲区）。
        start_bal = None
        bk = acc_cfg.get("balance_key")
        if bk:
            for e in sorted((x for x in entries if x.get("type") == "anchor"
                             and x.get("account") == acc and x.get("key") == bk),
                            key=lambda x: x["_ch"] if isinstance(x["_ch"], int) else 0):
                if isinstance(e.get("value"), (int, float)):
                    start_bal = e["value"]
                    break
            if start_bal is None:
                warn(f"账户「{acc}」配置了 balance_key={bk} 但找不到对应 anchor 条目")
        expected = start_bal
        prev_ch = None
        checked = 0
        for r in rows:
            delta, bal = r.get("delta"), r.get("balance_after")
            label = f"ch{r['_ch']}「{r.get('item')}」"
            if not isinstance(delta, (int, float)) or not isinstance(bal, (int, float)):
                fail(f"{label} delta/balance_after 必须为数值")
                continue
            if expected is not None:
                checked += 1
                if abs((expected + delta) - bal) > 0.005:
                    base = f"期初 {start_bal:.2f}" if prev_ch is None else f"上笔 {expected:.2f}"
                    fail(f"{label} 算术断裂：{base} + delta({delta:+.2f}) "
                         f"= {expected + delta:.2f} ≠ balance_after {bal:.2f}"
                         f"{'（注意与 ch' + str(prev_ch) + ' 的衔接）' if prev_ch else ''}")
            # 身份量级校验
            ceiling = acc_cfg.get("magnitude_ceiling")
            if isinstance(ceiling, (int, float)) and abs(bal) > ceiling:
                warn(f"{label} 余额 {bal:.2f} 超出「{acc}」量级上限 {ceiling}"
                     f"（身份量级穿帮嫌疑，联动 38 号档案人工终裁；如剧情允许请上调 ceiling 并注明）")
            expected = bal
            prev_ch = r["_ch"]
        mode = f"自期初锚点全链复算（起点 {start_bal:.2f}）" if start_bal is not None else "相邻流水对链复算"
        ok(f"「{acc}」{checked}/{len(rows)} 条流水通过复算 · {mode}")

    n_anchor = sum(1 for x in entries if x.get("type") == "anchor")
    ok(f"{n_anchor} 条数值锚点完成跨章漂移检测")

    return _exit()


def _exit() -> int:
    print("-" * 60)
    if fails:
        print(f"结果: FAIL —— {len(fails)} 项失败, {len(warns)} 项告警")
        return 1
    if warns:
        print(f"结果: PASS（带告警）—— {len(warns)} 项告警须人工确认")
        return 0
    print("结果: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
