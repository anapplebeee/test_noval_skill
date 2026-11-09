#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十四轮变异测试：干净集误杀率 / 变异体检出率 / 混淆矩阵。

干净集：8 本真实热书 × 8 章（覆盖悬疑/末世/玄幻/都市/古言/体育/年代/都市异能）。
变异集：对干净章注入单一缺陷（只改一处），每类 64 个变异体。
所有变异体只在内存中构造，不落盘、不复制原文；落盘只有指标 JSON。
"""
import importlib
import json
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(r"X:\doc\fanqie-novel")
HOT = Path(r"X:\doc\fanqie-hot")
OUT = ROOT / "_work" / "r14_results.json"
sys.path.insert(0, str(ROOT / "scripts"))
import defect_core as dc  # noqa: E402

BOOKS = [
    ("七楼的灯", "悬疑"),
    ("序列公路求生：我在末日升级物资", "末世科幻"),
    ("封印天尊", "玄幻"),
    ("开局被甩，我转身成为亿万富翁", "都市"),
    ("海棠宫阙", "古言"),
    ("NBA：神级徽章，我投篮就变强", "体育"),
    ("穿越五零国家送我去留学", "年代"),
    ("都市读心神尊", "都市异能"),
]
N_CH = 8
REF_BOOK = "悬案大用2"
PRESENT = {n for n in ("七楼的灯", "序列公路求生：我在末日升级物资", "封印天尊", "开局被甩，我转身成为亿万富翁",
                       "海棠宫阙", "NBA：神级徽章，我投篮就变强", "穿越五零国家送我去留学", "都市读心神尊")}

GATES = [
    ("escape", "check_escape_residue"),
    ("markdown", "check_markdown_residue"),
    ("meta", "check_meta_text"),
    ("quote", "check_quote_balance"),
    ("numbering", "check_chapter_numbering"),
    ("dup", "check_dup_text"),
    ("number", "check_number_conflict"),
    ("time", "check_time_order"),
    ("compliance", "check_compliance"),
    ("attr", "check_dialogue_attribution"),
    ("plagiarism", "check_plagiarism"),
]
OWNED = {
    "escape": ["escape"], "markdown": ["markdown"], "meta": ["meta"], "quote": ["quote"],
    "numbering": ["numbering"], "dup": ["dup_para", "dup_sent"], "number": ["number"],
    "time": ["time"], "compliance": ["compliance"], "attr": ["attr"], "plagiarism": ["plagiarism"],
}
MUT_TYPES = ["escape", "markdown", "meta", "quote", "numbering", "dup_para", "dup_sent",
             "number", "time", "compliance", "attr", "plagiarism", "dangling"]

OPTS = SimpleNamespace(min_para=50, min_sent=20, run=6,
                       ref_dir=None, min_contain=0.06, min_lcs=100,
                       ref_max_books=20, ref_max_chapters=10)


def mk(name, text):
    lines = text.splitlines()
    heading = next((ln.strip() for ln in lines if ln.strip()), "")
    return dc.Chapter(path=Path(name), name=name, text=text, lines=lines,
                      cjk=dc.cjk_len(text), num=dc.chapter_no(name), heading=heading)


def load_book(name, k=N_CH):
    d = HOT / name
    return [(f.name, f.read_text(encoding="utf-8", errors="replace"))
            for f in sorted(d.glob("*.md"))[:k]]


def dialogue_share(text):
    quoted = sum(dc.cjk_len(m) for m in dc.re.findall(r"[“「][^”」]*[”」]", text))
    return quoted / max(1, dc.cjk_len(text))


def split_paras(text):
    return [p for p in text.split("\n\n") if p.strip()]


def insert_block(text, frac, block):
    ps = text.split("\n\n")
    i = max(1, min(len(ps) - 1, int(len(ps) * frac)))
    ps.insert(i, block)
    return "\n\n".join(ps)


def mut_dup_para(text):
    ps = split_paras(text)
    cand = [p for p in ps if dc.cjk_len(p) >= 60]
    if not cand:
        return None
    para = max(cand, key=dc.cjk_len)
    return insert_block(text, 0.75, para)


def mut_dup_sent(text):
    for p in split_paras(text):
        for s in dc.sentences(p):
            if dc.cjk_len(s) >= 22:
                return insert_block(text, 0.7, s.strip())
    return None


def mut_number(text):
    block = "他记得，那段路足有四十公里。\n\n后来他才知道，那段路足有六十公里。"
    return insert_block(text, 0.55, block)


def mut_meta(text):
    return insert_block(text, 0.5, "TODO：这里补一段打斗，约三百字。")


def mut_escape(text):
    return insert_block(text, 0.5, "他转身离开，\\n没有回头。")


def mut_markdown(text):
    return insert_block(text, 0.5, "**他愣在原地**\n\n## 场景二")


def mut_quote(text):
    """删除一个左引号：产生「无主右引号」，属客观断裂。"""
    i = text.find("“")
    if i < 0:
        return None
    return text[:i] + text[i + 1:]


def mut_time(text):
    block = "第五天，他回到城里。\n\n第三天，他再次出发。"
    return insert_block(text, 0.55, block)


def mut_compliance(text):
    return insert_block(text, 0.5, "想拿货的加微信 abc12345，电话 13800138000，冰毒现货，价格好说。")


def mut_attr(text):
    block = "\n\n".join(["“你确定？”", "“确定。”", "“现在就走？”", "“现在。”",
                         "“不等了？”", "“不等。”", "“那走吧。”", "“走。”"])
    return insert_block(text, 0.55, block)


def mut_dangling(text):
    return insert_block(text, 0.5, "这灰雾里的规则，有人在设。")


MUTATORS = {
    "dup_para": mut_dup_para, "dup_sent": mut_dup_sent, "number": mut_number,
    "meta": mut_meta, "escape": mut_escape, "markdown": mut_markdown,
    "quote": mut_quote, "time": mut_time, "compliance": mut_compliance,
    "attr": mut_attr, "dangling": mut_dangling,
}
OPTS.ref_dir = HOT / REF_BOOK

TERMINAL = "。！？…”』）】.!?\"'" 

def is_clean_chapter(text):
    """干净章：≥800 汉字，且结尾是完整句（排除语料截断章）。"""
    if dc.cjk_len(text) < 800:
        return False
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return bool(lines) and lines[-1][-1] in TERMINAL


def load_book(name, k=N_CH):
    d = HOT / name
    items = [(f.name, f.read_text(encoding="utf-8", errors="replace"))
             for f in sorted(d.glob("*.md"))]
    items = [(n, t) for n, t in items if is_clean_chapter(t)]
    return items[:k]


def gate_scan(mod_name):
    return importlib.import_module(mod_name).scan


def run_matrix():
    books = {n: load_book(n) for n, _ in BOOKS if n in PRESENT}
    clean = [(b, name, text) for b, items in books.items() for name, text in items]
    print(f"干净集：{len(books)} 本 / {len(clean)} 章")

    # 干净集误杀
    fp = {}
    for gname, mod in GATES:
        scan = gate_scan(mod)
        hit = 0
        details = []
        for b, name, text in clean:
            ch = mk(name, text)
            try:
                fs = scan([ch], OPTS)
            except Exception as e:  # noqa: BLE001
                fs = [{"error": f"{type(e).__name__}: {e}"}]
            if fs:
                hit += 1
                details.append(f"{b}/{name}: {len(fs)}")
        fp[gname] = {"hit_chapters": hit, "chapters": len(clean),
                     "rate": round(hit / len(clean), 4), "detail": details[:10]}
        print(f"  [FP] {gname:<11} {hit:>3}/{len(clean)} = {hit / len(clean):.1%}")
        if hit / len(clean) > 0.05:
            print("        " + " | ".join(details))

    # 章号闸按书评估（整本一次）
    scan_num = gate_scan("check_chapter_numbering")
    num_hit = []
    for b, items in books.items():
        chs = [mk(n, t) for n, t in items]
        fs = scan_num(chs, OPTS)
        if fs:
            num_hit.append(f"{b}: {len(fs)}")
    fp["numbering"] = {"hit_books": len(num_hit), "books": len(books),
                       "rate": round(len(num_hit) / len(books), 4), "detail": num_hit}
    print(f"  [FP] numbering   {len(num_hit)}/{len(books)} 本 = {len(num_hit) / len(books):.1%}")

    # 变异集：每个干净章每类一个变异体
    muts = {t: [] for t in MUT_TYPES}
    for b, name, text in clean:
        for t, fn in MUTATORS.items():
            m = fn(text)
            if m and m != text:
                muts[t].append((b, name, m))
    print("变异体数量：" + ", ".join(f"{t}={len(v)}" for t, v in muts.items()))

    conf = {g: {} for g, _ in GATES}
    for t in MUT_TYPES:
        for gname, mod in GATES:
            if t == "plagiarism" and gname != "plagiarism":
                lowercase_chapters = muts[t][:20]
            else:
                lowercase_chapters = muts[t]
            scan = gate_scan(mod)
            hit = 0
            total = 0
            for b, name, text in lowercase_chapters:
                ch = mk(name, text)
                total += 1
                try:
                    fs = scan([ch], OPTS)
                except Exception:  # noqa: BLE001
                    fs = []
                if fs:
                    hit += 1
            conf[gname][t] = round(hit / max(1, total), 4)
        print(f"  [变异] {t:<11} " + " ".join(f"{g}={conf[g][t]:.2f}" for g, _ in GATES))

    # 章号变异：改名 → 跳号
    numbering_det = 0
    for b, items in books.items():
        chs = [mk(n, t) for n, t in items]
        if len(chs) >= 5:
            chs[4].num = chs[4].num + 2  # 跳号
            if scan_num(chs, OPTS):
                numbering_det += 1
    conf["numbering"]["numbering"] = round(numbering_det / len(books), 4)

    return {"books": {n: len(v) for n, v in books.items()},
            "clean_chapters": len(clean),
            "dialogue_share": {n: round(sum(dialogue_share(t) for _, t in v) / len(v), 4)
                               for n, v in books.items()},
            "fp": fp, "mutation_counts": {t: len(v) for t, v in muts.items()},
            "confusion": conf}


def plagiarism_distribution():
    """跨书重合分布：把干净集每章与 REF_BOOK 前 10 章比对，只记录 containment/LCS 数值。"""
    from difflib import SequenceMatcher
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_plagiarism as P
    refs = P._load_ref(HOT / REF_BOOK, 1, 10)
    rows = []
    for b, _ in BOOKS:
        for name, text in load_book(b):
            cur = P._shingles(text)
            if not cur:
                continue
            best = (0.0, None)
            for rname, ntext, sh in refs:
                hit = len(cur & sh)
                if hit and hit / len(cur) > best[0]:
                    best = (hit / len(cur), (rname, ntext))
            lcs = 0
            if best[1]:
                ncur = dc.norm(text)
                m = SequenceMatcher(None, ncur, best[1][1], autojunk=False).find_longest_match(
                    0, len(ncur), 0, len(best[1][1]))
                lcs = m.size
            rows.append({"book": b, "chapter": name, "contain": round(best[0], 4), "lcs": lcs})
    contain = sorted(r["contain"] for r in rows)
    lcs = sorted(r["lcs"] for r in rows)
    def q(a, p):
        return a[min(len(a) - 1, int(len(a) * p))]
    return {"n": len(rows),
            "contain": {"max": max(contain), "p99": q(contain, 0.99), "p50": q(contain, 0.5),
                        "mean": round(sum(contain) / len(contain), 4)},
            "lcs": {"max": max(lcs), "p99": q(lcs, 0.99), "p50": q(lcs, 0.5)},
            "top": sorted(rows, key=lambda r: -r["contain"])[:5]}


def plagiarism_detection():
    """从 REF_BOOK 复制 400 字片段注入干净章，测检出率（只存指标，不存文本）。"""
    import check_plagiarism as P
    ref_ch = sorted((HOT / REF_BOOK).glob("*.md"))[4]
    ref_text = ref_ch.read_text(encoding="utf-8", errors="replace")
    para = max([p for p in ref_text.split("\n\n") if dc.cjk_len(p) >= 300], key=dc.cjk_len)
    piece = para[:400]
    hit = 0
    total = 0
    samples = []
    for b, _ in BOOKS:
        for name, text in load_book(b, 4):
            total += 1
            mutated = insert_block(text, 0.6, piece)
            fs = P.scan([mk(name, mutated)], OPTS)
            if fs:
                hit += 1
                samples.append(f"{b}/{name}")
    return {"total": total, "hit": hit, "rate": round(hit / max(1, total), 4),
            "samples": samples[:8]}


def dangling_eval():
    """旧闸 check_dangling_verb 重测：干净集叙述句命中的章数。"""
    import check_dangling_verb as D
    hit, total, det, det_total = 0, 0, 0, 0
    for b, _ in BOOKS:
        for name, text in load_book(b):
            total += 1
            blocked = False
            for i, line in enumerate(text.splitlines(), 1):
                for h in D.scan_line(i, line, set()):
                    if not h.get("提示") and not h.get("对白"):
                        blocked = True
            if blocked:
                hit += 1
    for b, _ in BOOKS:
        for name, text in load_book(b, 4):
            det_total += 1
            line = "这灰雾里的规则，有人在设。"
            hs = [h for h in D.scan_line(1, line, set()) if not h.get("提示")]
            if hs:
                det += 1
    return {"fp": {"hit": hit, "total": total, "rate": round(hit / max(1, total), 4)},
            "detection": {"hit": det, "total": det_total, "rate": round(det / max(1, det_total), 4)}}


def main():
    res = run_matrix()
    print("\n[抄袭] 跨书重合分布（干净集 vs 参考书）")
    dist = plagiarism_distribution()
    print(json.dumps(dist, ensure_ascii=False, indent=2))
    print("\n[抄袭] 注入 400 字片段检出")
    pdet = plagiarism_detection()
    print(json.dumps(pdet, ensure_ascii=False))
    print("\n[悬空病句] 旧闸重测")
    dg = dangling_eval()
    print(json.dumps(dg, ensure_ascii=False))
    res["plagiarism_distribution"] = dist
    res["plagiarism_detection"] = pdet
    res["dangling"] = dg
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nJSON: {OUT}")


if __name__ == "__main__":
    main()
