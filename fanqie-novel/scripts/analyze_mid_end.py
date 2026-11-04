# -*- coding: utf-8 -*-
"""三段对比分析：前段（已有前 50 章） vs 中段（mid-25） vs 结尾（end-25）。

输出 analysis/mid-end-report.md：
  - 每本书三段：平均章长、对话占比、章名模式、时间标记、钩子词、省略号密度
  - 全库聚合：三段差异显著性
"""
import argparse, io, json, os, re, sys, collections
from corpus_path import default_hot_dir

HOT_DIR = default_hot_dir()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "analysis")

# 章名模式分类
EVENT_WORDS = ["杀", "战", "死", "逃", "惊", "怒", "绝", "破", "闯", "抢", "夺",
               "救", "打", "斗", "争", "危", "险", "变", "局", "账", "仇"]
SETTLE_WORDS = ["回来", "回家", "新", "日常", "平静", "幸福", "团圆", "婚", "宴",
                "逛街", "买菜", "做饭", "带孩子"]
HOOK_WORDS = ["?", "？", "到底", "究竟", "没想到", "竟然", "突然", "谁知", "次日",
              "明天", "三天后", "一周后"]
TIME_MARKS = ["次日", "第二天", "第三天", "三天后", "一周后", "半个月", "一个月",
              "两个月", "三个月", "半年", "一年", "两年", "三年", "五年", "十年",
              "多年后", "数日后", "第二天早上", "第二天晚上", "当晚", "当天"]
SYS_WORDS = ["系统", "任务", "奖励", "积分", "等级", "升级", "面板", "副本", "签到"]


def load_json(p):
    try:
        return json.load(io.open(p, encoding="utf-8"))
    except Exception:
        return None


def stats(chapters):
    """对一章列表做统计。"""
    if not chapters:
        return None
    lens = [len(c.get("content", "")) for c in chapters]
    dial = []
    ellipsis = []
    hooks = []
    time_marks = []
    sys_words = []
    for c in chapters:
        t = c.get("content", "")
        title = c.get("title", "")
        # 对话占比：统计引号内的字符
        dq = len(re.findall(r"[“”\"'「」『』]", t))
        dial.append(dq)
        ellipsis.append(t.count("……") + t.count("..."))
        # 章名模式
        if any(w in title for w in HOOK_WORDS):
            hooks.append(1)
        else:
            hooks.append(0)
        tm = sum(t.count(m) for m in TIME_MARKS)
        time_marks.append(tm)
        sw = sum(t.count(w) for w in SYS_WORDS)
        sys_words.append(sw)
    total_chars = sum(lens)
    han_total = 0
    dial_chars = 0
    for c in chapters:
        t = c.get("content", "")
        in_q = False
        for ch in t:
            if ch in "“”「」":
                in_q = not in_q
                continue
            if "\u4e00" <= ch <= "\u9fff":
                han_total += 1
                if in_q:
                    dial_chars += 1
    return {
        "章数": len(chapters),
        "平均章长": round(sum(lens) / len(lens)),
        "最短章": min(lens),
        "最长章": max(lens),
        "对话占比%": round(dial_chars / han_total * 100, 1) if han_total else 0,
        "对话标点/章": round(sum(dial) / len(dial), 1),
        "省略号/章": round(sum(ellipsis) / len(ellipsis), 1),
        "章名钩子率": round(sum(hooks) / len(hooks), 2),
        "时间标记/章": round(sum(time_marks) / len(time_marks), 2),
        "系统词/章": round(sum(sys_words) / len(sys_words), 2),
        "总字数": total_chars,
    }


def main():
    global HOT_DIR, OUT
    ap = argparse.ArgumentParser(description="三段对比分析（前 25 / 中 25 / 后 25 章）")
    ap.add_argument("--hot-dir", default=HOT_DIR, help="热书语料目录（默认取 FANQIE_HOT_DIR，回退 corpus/fanqie-hot）")
    ap.add_argument("--out", default=OUT, help="报告输出目录（默认 analysis/）")
    args = ap.parse_args()
    HOT_DIR, OUT = args.hot_dir, args.out
    if not os.path.isdir(HOT_DIR):
        print(f"错误: 语料目录不存在 {HOT_DIR}（用 --hot-dir 指定或设置 FANQIE_HOT_DIR）", file=sys.stderr)
        return 2
    os.makedirs(OUT, exist_ok=True)
    rows = []
    agg = collections.defaultdict(list)
    books = sorted([b for b in os.listdir(HOT_DIR) if os.path.isdir(os.path.join(HOT_DIR, b))])
    for b in books:
        bd = os.path.join(HOT_DIR, b)
        main_json = os.path.join(bd, b + ".json")
        seg = {"front": None, "mid": None, "end": None}
        # 前段：front-25.json（新通道全量数据）
        seg["front"] = stats((load_json(os.path.join(bd, "front-25.json")) or {}).get("chapters", [])[:25])
        for name, key in (("mid-25.json", "mid"), ("end-25.json", "end")):
            seg[key] = stats((load_json(os.path.join(bd, name)) or {}).get("chapters", [])[:25])
        row = {"书": b[:20]}
        ok = True
        for k in ("front", "mid", "end"):
            s = seg[k]
            if s is None:
                row[k] = "缺失"
                ok = False
            else:
                row[k] = s
                for mk, mv in s.items():
                    if isinstance(mv, (int, float)):
                        agg[(k, mk)].append(mv)
        rows.append((b, seg, ok))
        if ok:
            print(f"{b[:18]:<20} 前:{seg['front']['平均章长']:>5} 中:{seg['mid']['平均章长']:>5} 尾:{seg['end']['平均章长']:>5} | 钩子率 前{seg['front']['章名钩子率']} 中{seg['mid']['章名钩子率']} 尾{seg['end']['章名钩子率']}")

    # 聚合
    lines = ["# 三段对比报告（前 25 / 中 25 / 后 25）\n",
             f"样本：{len(rows)} 本热书 × 3 段 × 25 章\n",
             "## 全库聚合\n",
             "| 指标 | 前段 | 中段 | 结尾 |\n|---|---|---|---|"]
    for mk in ["平均章长", "最短章", "最长章", "对话占比%", "对话标点/章", "省略号/章",
               "章名钩子率", "时间标记/章", "系统词/章"]:
        vals = {}
        for k in ("front", "mid", "end"):
            v = agg.get((k, mk))
            vals[k] = round(sum(v) / len(v), 2) if v else "-"
        lines.append(f"| {mk} | {vals['front']} | {vals['mid']} | {vals['end']} |")
    lines.append("")
    lines.append("## 分本书明细\n")
    for b, seg, ok in rows:
        lines.append(f"### {b}")
        for k in ("front", "mid", "end"):
            s = seg[k]
            if s is None:
                lines.append(f"- {k}: 缺失")
            else:
                lines.append(f"- {k}: 均长{s['平均章长']} 钩子率{s['章名钩子率']} 时间标记{s['时间标记/章']}/章 系统词{s['系统词/章']}/章")
    path = os.path.join(OUT, "mid-end-report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n报告:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
