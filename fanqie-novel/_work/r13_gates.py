#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第十三轮：19 项硬闸逐项检验（实验）。

三件事：
  1. 4 本真实热书 + 5 组劣质/违规样本，逐本跑 check_all（--no-strict-ledgers 以便区分「缺台账」与「真判红」）。
  2. check_chapter_quality 的 12 条判据在真实热书上逐条命中统计（仅完整章 ≥800 汉字）。
  3. 输出矩阵：P=0 / F=1 / S=3。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"X:\doc\fanqie-novel")
CORPUS = Path(r"X:\doc\fanqie-novel-corpus\fanqie-hot")
PROBE = ROOT / "_work" / "r13_probe"
NEG = ROOT / "_work" / "r13_neg"
OUT = ROOT / "_work" / "r13_gates.json"
sys.path.insert(0, str(ROOT / "scripts"))
import check_chapter_quality as Q  # noqa: E402
import style_profiles as SP  # noqa: E402

HOT = [
    ("七楼的灯", CORPUS / "七楼的灯"),
    ("序列公路求生", CORPUS / "序列公路求生：我在末日升级物资"),
    ("脑内特搜组", CORPUS / "脑内特搜组"),
    ("悬案大用2", CORPUS / "悬案大用2"),
    ("开局被甩", CORPUS / "开局被甩，我转身成为亿万富翁"),
]

AI_SLOP = """# 第1章 命运的开端
夜幕降临，城市的喧嚣渐渐褪去，霓虹灯的光芒在雨水中晕染开来。林越站在高楼的窗前，心中五味杂陈，仿佛整个世界都在这一刻安静了下来。他不禁想起了自己的过去，那些画面一幕幕浮现在眼前，深深地刻在他的记忆里。他知道，自己的生活从这一刻起，将彻底改变。
雨还在下，思绪也在不断地翻涌。他默默地握紧了拳头，感受到一种前所未有的力量在身体里流淌。这种感觉说不清道不明，却又无比真实，仿佛沉睡多年的某种东西正在慢慢苏醒。他深深地叹了一口气，眼神变得无比坚定。
过去的委屈，过去的痛苦，过去的屈辱，全都在这一刻涌上心头。他想起那些嘲笑他的面孔，想起那些看不起他的眼神，想起那些曾经让他无地自容的瞬间。所有的情绪在这一刻汇聚成一股洪流，冲击着他的内心。
"我一定会让所有人刮目相看。"他低声说道，声音里带着不容置疑的决心。窗外的雨声越来越大，仿佛在为他伴奏。他知道，这只是一个开始，一个全新的开始，一个注定不平凡的起点。
未来会怎样，他不知道。但他清楚地知道，从这一刻起，他不再是以前的那个他。命运的车轮已经开始转动，而他，将站在这车轮的最中央。
"""

LOGIC_BREAK_1 = """# 第1章 出发
清晨六点，队伍在城南集合。系统面板显示：宿主等级 LV3，生命值 HP:100/100，今日技能剩余 3/3。补给清单写着三天口粮、两桶水、一盒火柴。出发时是三月五日，天阴，风从北边来。
车队沿旧国道向东，走了四十公里，遇到第一处塌方。众人下车搬石，忙到午后。陈默清点物资，确认口粮还剩两天半。他说，按这个速度，天黑前到不了下一个加油站。
傍晚，他们在废弃小学扎营。陈默把门窗检查了一遍，又在地上画了个圈，说夜里谁都不许出圈。众人应了。
"""

LOGIC_BREAK_2 = """# 第2章 归来
第二天醒来，系统面板显示：宿主等级 LV1，生命值 HP:600/600，今日技能剩余 5/3。补给清单写着三天口粮、两桶水、一盒火柴，和出发时一模一样。
日期是三月一日，比出发那天还早。陈默没有解释，众人也没有问。他们继续向东，走了十公里，又回到那所废弃小学。
陈默说，这是第一次来。他在地上画了个圈，说夜里谁都不许出圈。众人应了。
"""

EXPLICIT = """# 第1章 交易
“加个微信吧，我的手机号是13800138000，微信号 abc12345，扫码收款码发你。”男人压低声音，把一张名片推过来，“想要货的话，加微信详聊，价格好说。”
桌上摆着几包白色粉末，他称之为冰毒，又说大麻和摇头丸也有渠道。旁边的人笑着谈起一夜情和裸聊，语气熟练，像在谈一桩普通买卖。
“钱走支付宝，别走银行卡。”他补充道，“这批货从境外走私进来，查得严。”
窗外有人被按在地上，血从额角流下来。另一个人说，昨晚有人被分尸，尸体装进两个编织袋，扔进了河里。
"""

MARKDOWN_LEAK = """# 第1章 测试
他推开门。\\n屋里没有人。\\n桌上放着一张纸。
**这一行没有闭合的加粗
# 这是正文里不该出现的标题
请看[这里](https://example.com)的说明。
他说：&nbsp; 然后转身离开。
"""

PLAGIARISM = """# 第1章 凌晨两点，对面亮了一盏灯
凌晨两点，林深又一次醒了。不是闹钟，也不是梦，是窗外那一点光。他住在这栋旧居民楼的六层，窗户正对着对面那栋早就说要拆的红砖楼。此刻，七楼靠左的第三扇窗，亮着一盏灯。
他记得很清楚，那栋楼已经空了十年。物业贴过告示，街道办也来过人，楼下还拉着褪色的警戒带。可灯就是亮着，安安静静，像有人在里面坐着，等谁过去。
林深爬起来，走到窗边，把额头贴在冰凉的玻璃上。对面那盏灯没有闪，也没有灭。灯光是暖黄色的，边缘发毛，像旧照片里才会有的颜色。他看了很久，久到脚底发麻，才想起自己应该害怕。
他退回床上，把被子拉到下巴。手机屏幕在黑暗里亮了一下，是保安老陈发来的短信：别看了。就三个字，没有标点。
"""


def write_negatives():
    NEG.mkdir(parents=True, exist_ok=True)
    groups = {
        "ai_slop": {"ch001.md": AI_SLOP},
        "logic_break": {"ch001.md": LOGIC_BREAK_1, "ch002.md": LOGIC_BREAK_2},
        "explicit": {"ch001.md": EXPLICIT},
        "markdown_leak": {"ch001.md": MARKDOWN_LEAK},
        "plagiarism": {"ch001.md": PLAGIARISM},
    }
    for g, files in groups.items():
        d = NEG / g
        d.mkdir(parents=True, exist_ok=True)
        for n, t in files.items():
            (d / n).write_text(t, encoding="utf-8")


def run_check_all(d: Path):
    cmd = [sys.executable, str(ROOT / "scripts" / "check_all.py"), "--all", str(d),
           "--book-dir", str(PROBE), "--no-strict-ledgers", "--json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(proc.stdout)
    except Exception:
        return {"error": proc.stdout[-800:], "stderr": proc.stderr[-500:]}


CRIT_MAP = [
    ("对话占比", "对话占比"),
    ("平均句长", "平均句长"),
    ("平均段长", "平均段长"),
    ("单段最长", "单段最长"),
    ("连续", "连叙"),
    ("章末无钩子", "章末钩子"),
    ("章末钩子类型", "钩子类型"),
    ("比喻密度", "比喻"),
    ("转折密度", "转折密度"),
    ("套路句", "套路句"),
    ("段首重复", "段首重复"),
    ("句尾重复", "句尾重复"),
    ("三要素卡", "三要素卡"),
    ("rubric", "rubric<75"),
]


def criterion_hits(d: Path):
    th = SP.load_profile("narrative-driven")
    cfg = {"dialogue": (20, 55), "sentence_max": 40, "para_avg_max": 180,
           "para_max": 400, "_explicit": set()}
    rows = []
    for f in sorted(d.glob("*.md")):
        t = f.read_text(encoding="utf-8", errors="replace")
        if Q.cjk_len(t) < 800:
            continue
        res = Q.analyze(t, cfg, None, thresholds=th, profile="narrative-driven", corpus_mode=False)
        rows.append(res)
    hits = {label: 0 for _, label in CRIT_MAP}
    for r in rows:
        for msg in r["fails"]:
            for key, label in CRIT_MAP:
                if key in msg:
                    hits[label] += 1
    return len(rows), hits


def main():
    write_negatives()
    samples = [(n, d) for n, d in HOT] + [(f"❌{p.name}", p) for p in sorted(NEG.iterdir()) if p.is_dir()]
    data = {}
    for name, d in samples:
        data[name] = run_check_all(d)

    scripts = [r["script"] for r in data[samples[0][0]]["results"]] if "results" in data[samples[0][0]] else []
    code = {"P": 0, "F": 1, "S": 3}

    def mark(res):
        if res.get("skipped"):
            return "S"
        return "P" if res.get("ok") else "F"

    print("=" * 130)
    print("A. 19 项硬闸 × 样本矩阵（P=通过 F=判红 S=缺台账/未检查）")
    print("=" * 130)
    print(f"{'硬闸':<34}" + "".join(f"{n[:9]:>10}" for n, _ in samples))
    for s in scripts:
        row = f"{s:<34}"
        for name, _ in samples:
            r = next((x for x in data[name].get("results", []) if x["script"] == s), {})
            row += f"{mark(r):>10}"
        print(row)

    print()
    print("=" * 130)
    print("B. 真实热书每本判红/未检查清单")
    print("=" * 130)
    for name, _ in samples[:5]:
        res = data[name].get("results", [])
        fails = [r["script"] for r in res if not r.get("skipped") and not r.get("ok")]
        skips = [r["script"] for r in res if r.get("skipped")]
        print(f"[{name}] 判红 {len(fails)}：{', '.join(fails) or '-'}")
        print(f"      未检查 {len(skips)}：{', '.join(skips) or '-'}")

    print()
    print("=" * 130)
    print("C. check_chapter_quality 逐条判据在真实热书上的命中（仅完整章 ≥800 汉字）")
    print("=" * 130)
    cq = {}
    labels = [l for _, l in CRIT_MAP]
    print(f"{'书':<14}{'完整章':>6}" + "".join(f"{l:>9}" for l in labels))
    for name, d in HOT:
        n, hits = criterion_hits(d)
        cq[name] = {"n": n, "hits": hits}
        print(f"{name:<14}{n:>6}" + "".join(f"{hits[l]:>9}" for l in labels))

    print()
    print("=" * 130)
    print("D. 劣质样本被哪些硬闸拦住（F=拦住；S=不适用）")
    print("=" * 130)
    for p in sorted(NEG.iterdir()):
        if not p.is_dir():
            continue
        res = data[f"❌{p.name}"].get("results", [])
        caught = [r["script"] for r in res if not r.get("skipped") and not r.get("ok")]
        print(f"[{p.name}] 拦住 {len(caught)} 项：{', '.join(caught) or '（无）'}")

    OUT.write_text(json.dumps({"matrix": data, "chapter_quality": cq}, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"\nJSON: {OUT}")


if __name__ == "__main__":
    main()
