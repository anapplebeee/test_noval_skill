# -*- coding: utf-8 -*-
"""同类型热书 vs 本书 量化对比基线（能力45 流程复用）"""
import json, io, os, re, glob, sys

SYSTEM_WORDS = re.compile(r'系统|面板|任务|签到|绑定|奖励|属性|等级|进度条|副本|经验|声望|宿主|商城|积分|技能')
ANCHOR_RE = re.compile(r'(周一|周二|周三|周四|周五|周六|周日|星期[一二三四五六日]|上午|下午|晚上|清晨|傍晚|深夜|次日|三天后|一周后|半夜|凌晨)')
APPEAR = re.compile(r'眼角|嘴角|眼神|脸色|脸上|眉头|眉心|嘴唇|下巴|耳后|眼睛|睫毛|鼻尖|发丝|鬓角')
EMO = re.compile(r'冷笑|咬牙|攥紧|握拳|皱眉|眯起|沉声|冷哼|讥讽|阴冷|僵住|颤抖|嗤笑')
PUNCT_SET = set('，。！？；：、“”‘’「」『』（）《》—…·,.!?;:()[]{}<> \t\r\n0123456789\u3000')

def load_book(path):
    data = json.load(io.open(path, encoding='utf-8'))
    return data.get('chapters', [])

def stats(chs, n=None):
    """chs: [{no,title,content}]"""
    n = n or len(chs)
    chs = chs[:n]
    total = 0; dial = 0; paras = 0; sents = 0; short = 0; sysc = 0; anch = 0; app = 0; emo = 0; quotes = 0
    titles = []
    for c in chs:
        t = c.get('content', '')
        # 段落（单换行分）
        ps = [p for p in t.split('\n') if p.strip()]
        paras += len(ps)
        han = sum(1 for ch in t if '\u4e00' <= ch <= '\u9fff')
        total += han
        # 对话行：以引号开头或含引号的行
        dl = sum(1 for p in ps if ('“' in p or '「' in p) and len(p) < 60)
        dial += dl
        # 句子切分
        ss = re.split(r'[。！？…]+', t)
        for s in ss:
            h = sum(1 for ch in s if '\u4e00' <= ch <= '\u9fff')
            if h > 0:
                sents += 1
                if h < 12: short += 1
        sysc += len(SYSTEM_WORDS.findall(t))
        anch += len(ANCHOR_RE.findall(t))
        app += len(APPEAR.findall(t))
        emo += len(EMO.findall(t))
        quotes += t.count('“') + t.count('「') + t.count('”') + t.count('」')
        titles.append(c.get('title', ''))
    return {
        '章数': n, '总汉字': total,
        '对话行/章': round(dial / n, 1), '对话行/千字': round(dial * 1000 / max(total,1), 1),
        '段落/章': round(paras / n, 1), '均句长': round(total / max(sents,1), 1),
        '短句比%': round(short * 100 / max(sents,1), 1),
        '系统词/章': round(sysc / n, 1),
        '时间锚/章': round(anch / n, 1), '外貌词/章': round(app / n, 1),
        '情绪词/章': round(emo / n, 1), '引号对/千字': round(quotes / max(total,1) * 500, 1),
        '首章名': titles[0] if titles else '', '前3章名': titles[:3],
    }

def main():
    import argparse
    from corpus_path import default_hot_dir
    ap = argparse.ArgumentParser(
        description="同类型热书 vs 本书 量化对比基线（能力45 流程复用）")
    ap.add_argument("paths", nargs="*",
                    help="书籍 JSON 路径；留空则用 default_targets")
    ap.add_argument("--hot-dir", dest="hot_dir",
                    default=default_hot_dir(),
                    help="热书样本根目录（默认 $FANQIE_HOT_DIR，否则仓库内 corpus/fanqie-hot）")
    args = ap.parse_args()
    hot_dir = args.hot_dir
    default_targets = [
        "瞎眼赘婿，转身让你高攀不起！",
        "龙隐归途：废婿的逆袭之路",
        "隐居三年，出狱即无敌",
        "入狱五年，归来仍是大佬",
        "股市封神之我的对手是女总裁",
        "赌石：开局天降横财两个亿",
    ]
    targets = args.paths or [os.path.join(hot_dir, n, n + ".json") for n in default_targets]
    print("== 前3章对比 ==")
    print("%-24s %8s %8s %7s %7s %8s %8s %8s %8s %6s" % ("书", "对话/千字", "段落/章", "句长", "短句%", "系统词/章", "时间锚", "外貌词", "情绪词", "引号对"))
    for p in targets:
        name = os.path.basename(os.path.dirname(p)) or os.path.basename(p)
        try:
            chs = load_book(p)
        except (OSError, IOError, ValueError) as e:
            print("  [跳过] %s —— 读取失败：%s" % (p, e))
            continue
        s = stats(chs, 3)
        print("%-24s %8s %8s %7s %7s %8s %8s %8s %8s %6s" % (name[:22], s['对话行/千字'], s['段落/章'], s['均句长'], s['短句比%'], s['系统词/章'], s['时间锚/章'], s['外貌词/章'], s['情绪词/章'], s['引号对/千字']))
        print("    首章: %s" % s['首章名'][:30])
    print()
    print("== 全书50章均值 ==")
    for p in targets:
        name = os.path.basename(os.path.dirname(p)) or os.path.basename(p)
        try:
            chs = load_book(p)
        except (OSError, IOError, ValueError) as e:
            print("  [跳过] %s —— 读取失败：%s" % (p, e))
            continue
        s = stats(chs, 50)
        print("%-24s 对话%6s 段%6s 句长%5s 短句%5s 系统%5s 时间%4s 外貌%5s 情绪%5s" % (name[:22], s['对话行/千字'], s['段落/章'], s['均句长'], s['短句比%'], s['系统词/章'], s['时间锚/章'], s['外貌词/章'], s['情绪词/章']))

if __name__ == '__main__':
    main()
