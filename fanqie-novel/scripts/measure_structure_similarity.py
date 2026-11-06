#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
measure_structure_similarity.py — 两本书/两份结构档案的"结构同构度"评测

四项加权（合计 100）：
  1) 章节功能序列编辑距离（规范化到 7 类功能族）      30 分
  2) 节拍序列 LCS 匹配                                25 分
  3) 关系网图同构（角色原型多重集 + 带标签无向边 + 度分布） 25 分
  4) 冲突升级曲线 Pearson 相关                         20 分
另输出信息差序列一致度（诊断项，不计分）。

输入格式：Markdown 结构档案，需含两张表，表头列名固定——
  章节表：`章 | 卷 | 功能 | 节拍 | 钩子 | 强度 | 信息差`
  关系表：`角色 | 原型 | 欲望 | 障碍 | 秘密 | 关系`

也支持退化输入：书目录/*.json（按章节标题关键词推断功能，强度按章序线性估计；
无关系表时关系项计 0 并给出警告）。

用法:
    python measure_structure_similarity.py --a <原书档案.md> --b <新书大纲.md> [--min 90] [--json] [--verbose]
    python measure_structure_similarity.py A.md B.md

退出码: 0 达标；1 未达标；2 用法/路径错误。
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

# 10 个与题材无关的功能族（定义见 references/53-function-families.md）
FAMILIES = ("引入", "升级", "揭示", "对抗", "代价", "回收",
            "转折", "情绪回报", "过渡", "收束")

# 旧 30 词 → 10 族。只用于历史档案兼容，不参与新书生成。
FAMILY = {
    "开篇钩子": "引入", "重复验证": "过渡", "反向注视": "揭示",
    "知情者警告": "升级", "事实反转": "转折", "信息封锁": "代价",
    "第三方证词": "揭示", "主动升级": "升级", "实体细化": "揭示",
    "对峙峰值": "对抗", "可靠性危机": "代价", "空间侵入": "升级",
    "反向监控": "代价", "物理越界": "升级", "主动取证": "升级",
    "取证悖论": "揭示", "异常扩散": "升级", "空间异常": "揭示",
    "警告升级": "升级", "历史溯源": "揭示", "物证确认": "回收",
    "身份确认": "回收", "心理代价": "代价", "环境侵入": "升级",
    "镜像前任": "转折", "档案取证": "回收", "行为复现": "回收",
    "余韵钩子": "收束",
    # 旧词表缺位标签：新族体系直接吸收（第三轮）
    "盟友引入": "引入", "方法冲突": "过渡",
}

# 节拍原型：把自由书写的三元组归一到可比较的行为桶（顺序即优先级）
BEAT_ARCH = [
    ("察觉", ("目击", "看见", "现场", "窗后", "人影", "影子", "有东西", "看我",
             "盯着", "注视", "对视", "抬头", "回头", "被注视")),
    ("验证", ("校验", "验证", "比对", "核对", "计数", "规律", "三验", "墨龄",
             "纸批", "笔压", "测谎", "回放", "辨认", "复检")),
    ("反常", ("反常", "倒置", "漏洞", "悖论", "空帧", "空无", "空的", "缺失",
             "未寻获", "失踪", "没有", "却", "不符")),
    ("警告", ("警告", "短信", "禁令", "封口", "否认", "别", "禁", "二信")),
    ("取证", ("查", "翻出", "检索", "调阅", "档案", "取证", "布点", "安装",
             "装", "买", "雇", "潜入", "接入", "追", "走访", "询问", "审")),
    ("侵入", ("侵入", "自启", "自动", "越界", "扩散", "逼近", "封锁", "停靠",
             "开窗", "打开", "自己开")),
    ("代价", ("代价", "失眠", "怀疑", "脆弱", "停职", "降权", "受限", "恐惧",
             "心梗", "灭口", "封", "隐私")),
    ("揭示", ("揭示", "确认", "身份", "名单", "证词", "时间锚", "历史", "查到",
             "发现", "得知", "说", "证实", "细节")),
    ("对抗", ("对峙", "逼问", "质问", "摊牌", "冲突", "宣战", "追捕", "逃",
             "交手", "僵持")),
    ("转折", ("反转", "原来", "其实", "伪造", "伪装", "假的", "镜像", "离职",
             "背叛", "倒置")),
    ("回收", ("回收", "复现", "重合", "旧档", "同一", "编号", "签名", "遗体",
             "尸体", "病历", "也值过", "也做过", "缺失")),
    ("收束", ("收束", "交接", "新钩", "余韵", "闭合", "结束", "最后")),
    # 第十轮：日常/内省 原被 过渡/情绪 的键表吞掉，导致三拍坍缩成两拍。
    # 单列成桶（更细粒度，不是放宽匹配）；并显式登记自身的桶名。
    ("日常", ("日常", "起居", "吃饭", "睡觉", "闲聊", "散步", "作息", "例行",
             "平常", "晒太阳")),
    ("过渡", ("过渡", "等待", "守", "巡楼", "走访", "准备", "记录", "熬夜",
             "值夜", "加班", "计数")),
    ("内省", ("内省", "自省", "回想", "回忆", "心里", "念头", "想着", "暗自")),
    ("情绪", ("情绪", "恐惧", "呼吸", "悬置", "冷", "笑", "哭", "松", "释然",
             "温暖", "获救", "团聚", "安心", "悲悯", "压力")),
]

ARCH = {
    "主角": "主角", "观察者": "主角",
    "知情者": "知情者", "警告者": "知情者",
    "情报贩子": "情报中介", "情报中介": "情报中介",
    "镜像前任": "镜像前任",
    "谜面": "谜面", "受害者": "谜面",
    "组织监视者": "组织监视者",
    "反派": "反派", "主谋": "反派",
    "后期盟友": "盟友", "盟友": "盟友",
    "协助者": "协助者",
}

REL_KEYS = ["警告", "交易", "镜像", "注视", "监视", "同谋", "加害", "合作",
            "协助", "保护", "前任", "离职", "封口", "旧识", "旧同事"]


# ---------------------------------------------------------------- 解析

def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _tables(text: str) -> list[tuple[list[str], list[list[str]]]]:
    out, block = [], []
    for line in text.splitlines() + [""]:
        if line.strip().startswith("|"):
            block.append(line)
        elif block:
            rows = [_cells(x) for x in block if not re.match(r"^\|[\s:|-]+\|$", x.strip())]
            if len(rows) >= 2:
                out.append((rows[0], rows[1:]))
            block = []
    return out


def _pick(tables, *need):
    for head, rows in tables:
        if all(any(k in h for h in head) for k in need):
            return head, rows
    return None


def _idx(head, *names):
    for n in names:
        for i, h in enumerate(head):
            if n in h:
                return i
    return None


def parse_profile(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(path)
    if p.suffix.lower() == ".json":
        return derive_from_json(p)
    text = p.read_text(encoding="utf-8", errors="replace")
    tables = _tables(text)
    ct = _pick(tables, "功能", "节拍")
    if ct is None:
        if p.is_dir():
            return derive_from_dir(p)
        raise ValueError(f"{path} 未找到章节功能表（需含『功能』『节拍』列）")
    head, rows = ct
    i_no, i_vol = _idx(head, "章"), _idx(head, "卷")
    i_fun, i_beat = _idx(head, "功能"), _idx(head, "节拍")
    i_fam = _idx(head, "族")
    i_int, i_gap = _idx(head, "强度"), _idx(head, "信息差")
    chapters = []
    for r in rows:
        if i_no is not None and not re.search(r"\d", r[i_no]):
            continue
        chapters.append({
            "no": int(re.search(r"\d+", r[i_no]).group()) if i_no is not None and re.search(r"\d", r[i_no]) else len(chapters) + 1,
            "vol": r[i_vol] if i_vol is not None else "",
            "fun": (r[i_fam].strip() if i_fam is not None else r[i_fun].strip()),
            "beat": r[i_beat],
            "intensity": _num(r[i_int]) if i_int is not None else 5.0,
            "gap": r[i_gap].strip() if i_gap is not None else "",
        })
    rt = _pick(tables, "角色", "原型")
    nodes, edges = [], []
    if rt:
        head, rows = rt
        i_role, i_arch = _idx(head, "角色"), _idx(head, "原型")
        i_rel = _idx(head, "关系")
        for r in rows:
            role = r[i_role]
            arch = _arch(r[i_arch])
            nodes.append({"role": role, "arch": arch})
            if i_rel is not None:
                for item in re.split(r"[、,；;]", r[i_rel]):
                    item = item.strip()
                    if ":" in item or "：" in item:
                        tgt, typ = re.split(r"[:：]", item, maxsplit=1)
                        edges.append({"src": arch, "dst": tgt.strip(), "type": _rel(typ)})
    return {"chapters": chapters, "nodes": nodes, "edges": edges, "source": path}


def _num(s: str) -> float:
    m = re.search(r"\d+(\.\d+)?", s)
    return float(m.group()) if m else 5.0


def _arch(s: str) -> str:
    for part in re.split(r"[/、,，]", s):
        part = part.strip()
        if part in ARCH:
            return ARCH[part]
    for k, v in ARCH.items():
        if k in s:
            return v
    return s.strip() or "未知"


def _rel(s: str) -> str:
    s = s.replace("被", "")
    for k in REL_KEYS:
        if k in s:
            return "旧识" if k == "旧同事" else k
    return s.strip() or "未知"


# 退化输入：从章节标题推断功能（仅供快速对照，精度有限）
TITLE_RULES = [
    ("荒废|废弃|早已|空无", "事实反转"),
    ("删|消失|查不到|封", "信息封锁"),
    ("短信|警告|别再看", "知情者警告"),
    ("中介|证词|说：|说:", "第三方证词"),
    ("望远镜|买|装监控|取证", "主动升级"),
    ("女人|身影|睡衣|白", "实体细化"),
    ("盯|对视|看我|注视", "反向注视"),
    ("电梯|十六楼|楼层", "空间异常"),
    ("火|档案|2008|查到", "历史溯源"),
    ("尸|遗体|未寻获", "物证确认"),
    ("失眠|怀疑|熬夜", "可靠性危机"),
    ("同事|离职|前任", "镜像前任"),
]


def derive_from_titles(titles: list[str]) -> dict:
    chapters, last = [], len(titles) - 1
    for i, t in enumerate(titles):
        fun = "重复验证"
        for pat, name in TITLE_RULES:
            if re.search(pat, t):
                fun = name
                break
        if i == 0:
            fun = "开篇钩子"
        if i == last:
            fun = "余韵钩子"
        chapters.append({"no": i + 1, "vol": str(i // 10 + 1), "fun": fun,
                         "beat": t, "intensity": round(2 + 8 * i / max(1, last), 1), "gap": ""})
    return {"chapters": chapters, "nodes": [], "edges": [], "source": "titles"}


def derive_from_json(p: Path) -> dict:
    data = json.loads(p.read_text(encoding="utf-8", errors="replace"))
    if not isinstance(data, dict) or "chapters" not in data:
        raise ValueError(f"{p} 不是书 JSON（需 chapters 数组）")
    return derive_from_titles([str(c.get("title", "")) for c in data["chapters"]])


def derive_from_dir(p: Path) -> dict:
    files = sorted(x for x in p.glob("*.md") if not x.name.startswith(("context-pack", "chapter-summaries")))
    return derive_from_titles([x.stem for x in files])


# ---------------------------------------------------------------- 指标

def norm_seq(chs: list[dict]) -> list[str]:
    out = []
    for c in chs:
        f = c["fun"]
        # 去掉「（词表缺位）」一类注释后再匹配
        f = re.sub(r"[（(].*?[）)]", "", f).strip()
        if f in FAMILIES:
            out.append(f)
        elif f in FAMILY:
            out.append(FAMILY[f])
        else:
            # 未登记标签：按行为特征粗归入最接近的族（保守回退到过渡）
            out.append("过渡")
    return out


def _beat_arch(token: str) -> str:
    for arch, keys in BEAT_ARCH:
        if any(k in token for k in keys):
            return arch
    return token.strip()


def family_diagnostics(pa: dict, pb: dict) -> dict:
    fa, fb = norm_seq(pa["chapters"]), norm_seq(pb["chapters"])
    from collections import Counter
    ca, cb = Counter(fa), Counter(fb)
    miss_b = [f for f in FAMILIES if ca.get(f, 0) > 0 and cb.get(f, 0) == 0]
    extra_b = [f for f in FAMILIES if cb.get(f, 0) > 0 and ca.get(f, 0) == 0]
    mismatches = [{"no": i + 1, "a": fa[i], "b": fb[i]}
                  for i in range(min(len(fa), len(fb))) if fa[i] != fb[i]]
    vol_gap = {}
    for i in range(min(len(fa), len(fb))):
        vol = pa["chapters"][i].get("vol") or str(i // 10 + 1)
        if fa[i] != fb[i]:
            vol_gap[vol] = vol_gap.get(vol, 0) + 1
    return {
        "a_counts": {f: ca.get(f, 0) for f in FAMILIES},
        "b_counts": {f: cb.get(f, 0) for f in FAMILIES},
        "missing_in_b": miss_b,
        "extra_in_b": extra_b,
        "mismatches": mismatches,
        "mismatch_by_volume": vol_gap,
    }


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i]
        for j in range(1, len(b) + 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1])))
        prev = cur
    return prev[-1]


def lcs_len(a: list[str], b: list[str]) -> int:
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def beats(chs: list[dict]) -> list[str]:
    out = []
    for c in chs:
        out.extend(_beat_arch(x) for x in re.split(r"[>＞、;；]", c["beat"]) if x.strip())
    return out


def edge_set(prof: dict) -> list[tuple[str, str, str]]:
    role2arch = {}
    for n in prof["nodes"]:
        role2arch[n["role"]] = n["arch"]
    out = []
    for e in prof["edges"]:
        dst = role2arch.get(e["dst"], ARCH.get(e["dst"], "未知"))
        pair = tuple(sorted([e["src"], dst]))
        out.append((pair[0], pair[1], e["type"]))
    return out


def multiset_f1(a: list, b: list) -> float:
    from collections import Counter
    ca, cb = Counter(a), Counter(b)
    inter = sum(min(ca[k], cb[k]) for k in ca.keys() & cb.keys())
    total = sum(ca.values()) + sum(cb.values())
    return 2 * inter / total if total else 0.0


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(x * x for x in b)) or 1e-9
    return dot / (na * nb)


def resample(vals: list[float], n: int = 20) -> list[float]:
    if not vals:
        return []
    if len(vals) == 1:
        return vals * n
    out = []
    for i in range(n):
        x = i * (len(vals) - 1) / (n - 1)
        lo, hi = int(math.floor(x)), int(math.ceil(x))
        out.append(vals[lo] + (vals[hi] - vals[lo]) * (x - lo))
    return out


def pearson(a: list[float], b: list[float]) -> float:
    n = min(len(a), len(b))
    if n < 2:
        return 0.0
    ma, mb = sum(a[:n]) / n, sum(b[:n]) / n
    va = sum((x - ma) ** 2 for x in a[:n])
    vb = sum((y - mb) ** 2 for y in b[:n])
    if va == 0 or vb == 0:
        return 1.0 if a[:n] == b[:n] else 0.0
    cov = sum((a[i] - ma) * (b[i] - mb) for i in range(n))
    return cov / math.sqrt(va * vb)


def evaluate(a: str, b: str) -> dict:
    pa, pb = parse_profile(a), parse_profile(b)
    if not pa["chapters"] or not pb["chapters"]:
        raise ValueError("结构档案缺少章节数据")

    # 1) 功能序列（30）
    fa, fb = norm_seq(pa["chapters"]), norm_seq(pb["chapters"])
    dist = edit_distance(fa, fb)
    fun_sim = 1 - dist / max(len(fa), len(fb))
    fun_score = fun_sim * 30

    # 2) 节拍序列（25）
    ba, bb = beats(pa["chapters"]), beats(pb["chapters"])
    lcs = lcs_len(ba, bb)
    beat_sim = 2 * lcs / (len(ba) + len(bb)) if ba and bb else 0.0
    beat_score = beat_sim * 25

    # 3) 关系网（25）
    na = sorted(n["arch"] for n in pa["nodes"])
    nb = sorted(n["arch"] for n in pb["nodes"])
    node_sim = multiset_f1(na, nb)
    ea, eb = edge_set(pa), edge_set(pb)
    edge_sim = multiset_f1(ea, eb)
    da = sorted((sum(1 for e in pa["edges"] if n["role"] in (e["src"], e["dst"]))
                 for n in pa["nodes"]), reverse=True)
    db = sorted((sum(1 for e in pb["edges"] if n["role"] in (e["src"], e["dst"]))
                 for n in pb["nodes"]), reverse=True)
    deg_sim = max(0.0, cosine(da, db)) if da and db else 0.0
    rel_score = node_sim * 10 + edge_sim * 10 + deg_sim * 5

    # 4) 曲线（20）
    ia = resample([c["intensity"] for c in pa["chapters"]])
    ib = resample([c["intensity"] for c in pb["chapters"]])
    r = pearson(ia, ib)
    arc_score = max(0.0, r) * 20

    # 诊断：信息差
    ga = [c["gap"] for c in pa["chapters"] if c["gap"]]
    gb = [c["gap"] for c in pb["chapters"] if c["gap"]]
    gap_sim = (2 * lcs_len(ga, gb) / (len(ga) + len(gb))) if ga and gb else 0.0

    total = fun_score + beat_score + rel_score + arc_score
    return {
        "a": {"path": a, "chapters": len(pa["chapters"]), "nodes": len(pa["nodes"])},
        "b": {"path": b, "chapters": len(pb["chapters"]), "nodes": len(pb["nodes"])},
        "items": {
            "功能序列": {"score": round(fun_score, 2), "max": 30,
                        "edit_distance": dist, "similarity": round(fun_sim * 100, 2)},
            "节拍序列": {"score": round(beat_score, 2), "max": 25,
                        "lcs": lcs, "similarity": round(beat_sim * 100, 2)},
            "关系网": {"score": round(rel_score, 2), "max": 25,
                      "node_sim": round(node_sim, 4), "edge_sim": round(edge_sim, 4),
                      "degree_sim": round(deg_sim, 4)},
            "升级曲线": {"score": round(arc_score, 2), "max": 20, "pearson": round(r, 4)},
        },
        "info_gap_similarity": round(gap_sim * 100, 2),
        "structure_similarity": round(total, 2),
        "family_diagnostics": family_diagnostics(pa, pb),
        "warnings": ([] if ea and eb else ["关系表缺失或为空，关系项按 0 计"]),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="两本书/两份结构档案的结构同构度（0-100）")
    ap.add_argument("pos_a", nargs="?")
    ap.add_argument("pos_b", nargs="?")
    ap.add_argument("--a", dest="opt_a", help="参照结构档案（原书）")
    ap.add_argument("--b", dest="opt_b", help="被测结构档案（新书大纲）")
    ap.add_argument("--min", type=float, default=90.0, help="达标线，默认 90")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verbose", action="store_true", help="打印曲线与功能序列")
    args = ap.parse_args()

    a = args.opt_a or args.pos_a
    b = args.opt_b or args.pos_b
    if not a or not b:
        ap.print_help()
        return 2
    try:
        res = evaluate(a, b)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"错误: {exc}")
        return 2

    res["threshold"] = args.min
    res["passed"] = res["structure_similarity"] >= args.min
    if args.verbose:
        pa, pb = parse_profile(a), parse_profile(b)
        res["sequences"] = {
            "a_functions": norm_seq(pa["chapters"]),
            "b_functions": norm_seq(pb["chapters"]),
            "a_intensity": [c["intensity"] for c in pa["chapters"]],
            "b_intensity": [c["intensity"] for c in pb["chapters"]],
        }
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"参照 A: {a}  （{res['a']['chapters']} 章 / {res['a']['nodes']} 角色）")
        print(f"被测 B: {b}  （{res['b']['chapters']} 章 / {res['b']['nodes']} 角色）")
        for name, it in res["items"].items():
            print(f"  {name:<6} {it['score']:>6.2f} / {it['max']:>2}   {_detail(name, it)}")
        print(f"  信息差   {res['info_gap_similarity']:>6.2f}%  （诊断项，不计分）")
        print(f"结构同构度: {res['structure_similarity']} / 100（达标线 {args.min}）"
              f" -> {'PASS' if res['passed'] else 'FAIL'}")
        for w in res["warnings"]:
            print(f"警告: {w}")
        if args.verbose:
            print("\nA 功能族:", "".join(x[:1] for x in res["sequences"]["a_functions"]))
            print("B 功能族:", "".join(x[:1] for x in res["sequences"]["b_functions"]))
            print("A 强度:", res["sequences"]["a_intensity"])
            print("B 强度:", res["sequences"]["b_intensity"])
    return 0 if res["passed"] else 1


def _detail(name: str, it: dict) -> str:
    if name == "功能序列":
        return f"编辑距离 {it['edit_distance']}，相似 {it['similarity']}%"
    if name == "节拍序列":
        return f"LCS {it['lcs']}，相似 {it['similarity']}%"
    if name == "关系网":
        return (f"节点 {it['node_sim']:.0%} / 边 {it['edge_sim']:.0%} / "
                f"度分布 {it['degree_sim']:.0%}")
    if name == "升级曲线":
        return f"Pearson r={it['pearson']}"
    return ""


if __name__ == "__main__":
    sys.exit(main())
