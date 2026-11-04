# -*- coding: utf-8 -*-
"""门禁可信度负向测试（fail-closed）· 临时脚本，跑完可删

用法: python scripts/_test_fail_closed.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
S = str(ROOT / "scripts")


def sh(cmd, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=e, cwd=str(ROOT))
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def expect(cond, name, detail=""):
    tag = "PASS" if cond else "FAIL"
    print(f"[{tag}] {name}" + (f" — {detail}" if detail and not cond else ""))
    return cond


def main():
    ok = True
    # 1. 未通过 不算 PASS
    sys.path.insert(0, S)
    import orchestrator as orch
    ok &= expect(not orch.report_has_pass("评审结论：未通过"), "report_has_pass('未通过')=False")
    ok &= expect(not orch.report_has_pass("不通过"), "report_has_pass('不通过')=False")
    ok &= expect(orch.report_has_pass("verdict: PASS"), "report_has_pass('verdict: PASS')=True")
    ok &= expect(orch.report_has_pass("综合判定：已通过"), "report_has_pass('已通过')=True")
    ok &= expect(not orch.report_has_pass("全绿\n未通过"), "负向词优先")

    # 2. check_all 未知参数 → 2
    rc, out = sh([PY, f"{S}/check_all.py", "--all", "novel-bz/chapters", "--book-dr", "novel-bz"])
    ok &= expect(rc == 2 and "未知参数" in out, "check_all 拒绝拼错 --book-dr", f"rc={rc}")

    # 3. build_context_pack 无 book-dir → 2
    env = {k: v for k, v in os.environ.items() if k != "FANQIE_BOOK_DIR"}
    rc, out = sh([PY, f"{S}/build_context_pack.py", "--chapter", "99"], env=env)
    ok &= expect(rc == 2 and "FANQIE_BOOK_DIR" in out, "context_pack 要求显式 book-dir", f"rc={rc} {out[:80]}")

    # 4. batch_advance 无 book-dir → 2
    rc, out = sh([PY, f"{S}/batch_advance.py", "--chapter", "1"], env=env)
    ok &= expect(rc == 2 and "book-dir" in out, "batch_advance 要求显式 book-dir", f"rc={rc}")

    # 5. orchestrator advance force 无 note → 2（用临时书）
    with tempfile.TemporaryDirectory() as td:
        book = Path(td) / "book"
        (book / "runs").mkdir(parents=True)
        (book / "chapters").mkdir()
        (book / "settings").mkdir()
        (book / "reports").mkdir()
        (book / "state").mkdir()
        rc, out = sh([PY, f"{S}/orchestrator.py", "init", "--chapter", "1", "--book-dir", str(book)])
        ok &= expect(rc == 0, "orchestrator init", f"rc={rc} {out[-120:]}")
        (book / "context-pack-ch001.md").write_text("pack\n", encoding="utf-8")
        # force 同序下一步但无 note → 必须 2
        rc, out = sh([PY, f"{S}/orchestrator.py", "advance", "--chapter", "1",
                      "--stage", "pack_ready", "--book-dir", str(book), "--force"])
        ok &= expect(rc == 2 and ("note" in out.lower() or "授权" in out),
                     "force 必须带 note", f"rc={rc} {out[-200:]}")
        # 无 force 的 pack_ready（台账可能不全，允许 0/1，只记录）
        rc, out = sh([PY, f"{S}/orchestrator.py", "advance", "--chapter", "1",
                      "--stage", "pack_ready", "--book-dir", str(book)])
        print(f"  info: pack_ready rc={rc}")

        # 6. 人审「未通过」不得过 editor_gate
        rep = book / "reports" / "ch001-editor.md"
        rep.write_text("# 编辑门\n综合判定：未通过\n基础五维: 60\n", encoding="utf-8")
        mpath = book / "runs" / "ch001-status.json"
        m = json.loads(mpath.read_text(encoding="utf-8"))
        m["stage"] = "machine_gates"
        mpath.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        rc, out = sh([PY, f"{S}/orchestrator.py", "advance", "--chapter", "1",
                      "--stage", "editor_gate", "--book-dir", str(book),
                      "--report", str(rep)])
        ok &= expect(rc != 0 and ("PASS" in out or "未过门" in out or "禁止" in out),
                     "editor_gate 拒绝「未通过」报告", f"rc={rc} {out[-200:]}")

        # 7. all_ok=false 拒绝 machine_gates
        (book / "chapters" / "001.md").write_text("# 第1章\n测试\n", encoding="utf-8")
        m = json.loads(mpath.read_text(encoding="utf-8"))
        m["stage"] = "language_pass"
        mpath.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        gates = book / "reports" / "ch001-gates.json"
        gates.write_text(json.dumps({"all_ok": False, "results": []}), encoding="utf-8")
        rc, out = sh([PY, f"{S}/orchestrator.py", "advance", "--chapter", "1",
                      "--stage", "machine_gates", "--book-dir", str(book),
                      "--report", str(gates)])
        ok &= expect(rc != 0, "machine_gates 拒绝 all_ok=false", f"rc={rc}")

    print("\n" + ("全部负向测试通过" if ok else "存在失败项"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
