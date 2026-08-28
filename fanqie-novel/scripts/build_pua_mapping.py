# -*- coding: utf-8 -*-
"""
build_pua_mapping.py — 番茄小说混淆字体精确还原表构建器

背景：番茄小说正文把高频汉字替换为 PUA 码位（U+E3E8~U+E55B），
页面靠全局共用 woff2 混淆字体把 PUA 渲染回汉字。DOM/HTML 里永远是 PUA，
频率对齐法只能还原约 7 成（错配如「一/了」）。

本脚本用「字形匹配」建精确映射表：
  1. 用 fontTools 把混淆字体每个 PUA 字形光栅化为位图
  2. 用系统多个中文字体渲染常用字候选位图
  3. 归一化（重心对齐 + bbox 缩放 + 可选粗细归一化）后向量化 IoU 匹配
  4. 输出 JSON 映射表 + 置信度分级

用法：
  python build_pua_mapping.py <woff2路径> [--out mapping.json] [--extra-cands 附加字]
  python build_pua_mapping.py --fetch   # 自动从番茄 CSS/字体 URL 拉取当前混淆字体

输出 mapping.json: {"e4f3": {"char": "的", "score": 0.62, "alt": ["问", ...], "conf": "high|mid|low"}}
"""
import argparse, json, re, sys, urllib.request
try:
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.boundsPen import BoundsPen
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
except ModuleNotFoundError as e:  # 缺依赖时给可操作提示，而不是抛裸栈
    sys.exit(
        f"[依赖缺失] 缺少模块 {e.name}\n"
        f"  PUA 混淆字体映射依赖 fontTools / Pillow / numpy，请先安装：\n"
        f"  pip install -r requirements.txt"
    )

# ---------- 常用字候选表（现代汉语字频 TOP，按频率降序） ----------
TOP_COMMON = (
    "的了一是在不了有和人这中大为上个国我以要他时来用们生到作地于出就分对成会可主发年动同工也能下过子说产种面而方后多定行学法所民得经十三之进着等部度家电力里如水化高自二理起小物现实加量都两体制机当使点从业本去把性好应开它合还因由其些然前外天政四日那社义事平形相全表间样与关各重新线内数正心反你明看原又么利比或但质气第向道命此变条只没结解问意建月公无系军很情者最立代想已通并提直题党程展五果料象员革位入常文总次品式活设及管特件长求老头基资边流路级少图山统接知较将组见计别她手角期根论运农指几九区强放决西被干做必战先回则任取据处队南给色光门即保治北造百规热领七海口东导器压志世金增争济阶油思术极交受联什认六共权收证改清己美再采转更单风切打白教速花带安场身车例真务具万每目至达走积示议声报斗完类八离华名确才科张信马节话米整空元况今集温传土许步群广石记需段研界拉林律叫且究观越织装影算低持音众书布复容儿须际商非验连断深难近矿千周委素技备半办青省列习响约支般史感劳便团往酸历市克何除消构府称太准精值号率族维划选标写存候毛亲快效斯院查江型眼王按格养易置派层片始却专状育厂京识适属圆包火住调满县局照参红细引听该铁价严龙飞"
)
# 网文/番茄高频补充字
EXTRA_CAND = (
    "系统血条宿主觉醒副本灵气修炼宗门穿越女主男主空间异能末世龙凤神魔妖鬼魂尸骨血拳掌腿剑刀枪弓盾甲符丹炉塔殿城村镇街巷楼房门窗桌椅床灯烛火水风雷电云雨雪霜雾烟尘泥石草木花果枝叶根茎皮肤眉眼鼻耳口舌牙齿须发颈肩胸背腰腹臀腿脚趾指纹脸额颊颌腮唇睫眉毛睫眼泪汗血丝青筋脉骨肉"
    "声语气词哦啊嗯哼哈哟哇呀唉咦啧嘶砰轰隆咔嚓沙沙哗啦啦咚咚扑通扑棱咕噜咕噜啪嗒咻咻嗖嗖嗡嗡滴答咔嚓咔嚓咯吱咯吱"
    "却说且说只见但见忽见闻言笑道喝道冷声道沉声道轻声道低声道缓缓道淡淡道平静道平静地道冷冷地道"
    "张王李赵刘陈杨黄周吴徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹彭曾肖田董袁潘于蒋蔡余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚邵万钱严覃武戴莫孔向汤"
    "番外番外篇上中下全集完本连载更新订阅书架收藏点赞评论弹幕打赏催更追读追更投票推荐票月票"
)
CANDIDATES = TOP_COMMON + EXTRA_CAND

# ---------- 字体光栅化 ----------
FONTS = [
    "C:/Windows/Fonts/simsun.ttc",   # 宋体
    "C:/Windows/Fonts/msyh.ttc",     # 雅黑
    "C:/Windows/Fonts/simhei.ttf",   # 黑体
    "C:/Windows/Fonts/simkai.ttf",   # 楷体
    "C:/Windows/Fonts/STKAITI.TTF",
    "C:/Windows/Fonts/STZHONGS.TTF",
]
_font_cache = {}

def _get_font(size):
    for fp in FONTS:
        try:
            if fp not in _font_cache:
                _font_cache[fp] = ImageFont.truetype(fp, size)
            return _font_cache[fp]
        except Exception:
            continue
    return None

def glyph_path_points(pen_value):
    """RecordingPen 采样成折线点列（含线段与曲线）"""
    lines = []
    cur = None
    for op, args in pen_value:
        if op == "moveTo":
            cur = args[0]
        elif op == "lineTo":
            lines.append((cur, args[0]))
            cur = args[0]
        elif op == "curveTo":
            p0 = cur
            for i in range(1, 25):
                t = i / 24; mt = 1 - t
                p = (mt**3*cur[0]+3*mt**2*t*args[0][0]+3*mt*t**2*args[1][0]+t**3*args[2][0],
                     mt**3*cur[1]+3*mt**2*t*args[0][1]+3*mt*t**2*args[1][1]+t**3*args[2][1])
                lines.append((p0, p)); p0 = p
            cur = args[2]
        elif op == "qCurveTo":
            p0 = cur
            for i in range(1, 25):
                t = i / 24; mt = 1 - t
                p = (mt**2*cur[0]+2*mt*t*args[0][0]+t**2*args[1][0],
                     mt**2*cur[1]+2*mt*t*args[0][1]+t**2*args[1][1])
                lines.append((p0, p)); p0 = p
            cur = args[1]
        elif op == "closePath":
            cur = None
    return lines

def rasterize_pua(font, cp, size=64):
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    glyf = gs[cmap[cp]]
    pen = RecordingPen(); glyf.draw(pen)
    bp = BoundsPen(gs); glyf.draw(bp)
    x0, y0, x1, y1 = bp.bounds
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return None
    scale = size * 0.8 / max(w, h)
    img = Image.new("L", (size, size), 255)
    d = ImageDraw.Draw(img)
    def T(p):
        return (p[0]*scale + (size - w*scale)/2 - x0*scale,
                size - (p[1]*scale + (size - h*scale)/2 - y0*scale))
    for a, b in glyph_path_points(pen.value):
        d.line([T(a), T(b)], fill=0, width=1)
    return np.array(img) < 128

def rasterize_han(ch, size=64):
    """多字体渲染，取墨迹最多（覆盖风格差异）"""
    best = None
    for fp in FONTS:
        try:
            font = _get_font(int(size * 0.8))
            if font is None:
                continue
        except Exception:
            continue
        img = Image.new("L", (size, size), 255)
        d = ImageDraw.Draw(img)
        bbox = d.textbbox((0, 0), ch, font=font)
        w, h = bbox[2]-bbox[0], bbox[3]-bbox[1]
        d.text(((size-w)/2-bbox[0], (size-h)/2-bbox[1]), ch, font=font, fill=0)
        a = np.array(img) < 128
        if best is None or a.sum() > best.sum():
            best = a
    return best

def normalize(a, out=44, thin=False):
    """重心对齐 + bbox 裁剪缩放；thin=True 时用 numpy 腐蚀做粗细归一化"""
    ys, xs = np.nonzero(a)
    if len(ys) == 0:
        return np.zeros((out, out), dtype=bool)
    a = np.roll(np.roll(a, a.shape[0]//2 - int(ys.mean()), 0),
                a.shape[1]//2 - int(xs.mean()), 1)
    ys, xs = np.nonzero(a)
    h = ys.max()-ys.min()+1; w = xs.max()-xs.min()+1
    if h <= 0 or w <= 0:
        return np.zeros((out, out), dtype=bool)
    crop = a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    img = Image.fromarray((crop*255).astype(np.uint8)).resize((out, out), Image.LANCZOS)
    a2 = np.array(img) > 127
    if thin:
        # 腐蚀到墨迹密度接近目标值（笔画粗细无关化）
        target = 0.16
        se = np.ones((3, 3))
        steps = 0
        while a2.mean() > target + 0.04 and steps < 10:
            # 3x3 腐蚀（手动）
            padded = np.pad(a2, 1)
            eroded = np.zeros_like(a2)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    eroded |= padded[1+dy:1+dy+out, 1+dx:1+dx+out]
            a2 = eroded
            steps += 1
    return a2

def build_mapping(woff_path, out_path, thin=False, topk=3, verbose=True):
    font = TTFont(woff_path)
    cmap = font.getBestCmap()
    pua_cps = sorted(c for c in cmap if 0xE000 <= c <= 0xF8FF)
    if verbose:
        print(f"混淆字体: {woff_path}  PUA 码位: {len(pua_cps)}")

    # 预计算候选字位图
    cand_chars = []
    seen = set()
    for ch in CANDIDATES:
        if ch not in seen:
            seen.add(ch); cand_chars.append(ch)
    cand_maps = np.stack([normalize(rasterize_han(c)) for c in cand_chars])
    if verbose:
        print(f"候选字: {len(cand_chars)}  位图: {cand_maps.shape}")

    mapping = {}
    for cp in pua_cps:
        pua = normalize(rasterize_pua(font, cp), thin=thin)
        if pua is None:
            mapping[hex(cp)[2:]] = {"char": None, "score": 0, "alt": [], "conf": "none"}
            continue
        inter = (pua[None] & cand_maps).sum(axis=(1, 2)).astype(float)
        union = (pua[None] | cand_maps).sum(axis=(1, 2)).astype(float)
        iou = np.where(union > 0, inter / np.maximum(union, 1), 0)
        order = np.argsort(-iou)
        top = [(cand_chars[i], float(iou[i])) for i in order[:topk]]
        s1 = top[0][1]
        s2 = top[1][1] if len(top) > 1 else 0
        gap = s1 - s2
        conf = "high" if (s1 >= 0.55 and gap >= 0.08) else ("mid" if s1 >= 0.45 else "low")
        mapping[hex(cp)[2:]] = {"char": top[0][0], "score": s1, "gap": gap,
                                "alt": [c for c, _ in top[1:]], "conf": conf}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=1)
    if verbose:
        from collections import Counter
        cnt = Counter(v["conf"] for v in mapping.values())
        print(f"置信度分布: {dict(cnt)}")
        print(f"已写: {out_path}")
    return mapping

def fetch_font():
    """从番茄 reader 页 CSS 找混淆字体 URL 并下载"""
    UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0"}
    html = urllib.request.urlopen(urllib.request.Request(
        "https://fanqienovel.com/reader/7665153885920576024", headers=UA), timeout=30
    ).read().decode("utf-8", "ignore")
    # 页面里的 CSS 文件链接
    css_urls = re.findall(r'<link[^>]+href="([^"]+\.css[^"]*)"', html)
    css_urls += re.findall(r'"(//[^"]+\.css[^"]*)"', html)
    font_url = None
    for cu in css_urls:
        if cu.startswith("//"):
            cu = "https:" + cu
        try:
            css = urllib.request.urlopen(urllib.request.Request(cu, headers=UA), timeout=30).read().decode("utf-8", "ignore")
        except Exception:
            continue
        m = re.search(r"@font-face\s*\{[^}]*src\s*:\s*url\(([^)]+\.woff2?)\)", css)
        if m:
            font_url = m.group(1)
            break
    if not font_url:
        print("未找到字体 URL", file=sys.stderr)
        return None
    if font_url.startswith("//"):
        font_url = "https:" + font_url
    elif font_url.startswith("/"):
        font_url = "https://fanqienovel.com" + font_url
    data = urllib.request.urlopen(urllib.request.Request(font_url, headers=UA), timeout=60).read()
    path = "/tmp/fanqie_obf.woff2"
    open(path, "wb").write(data)
    print(f"字体已下载: {font_url} ({len(data)} B) -> {path}")
    return path

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("woff", nargs="?", help="woff2 字体路径；--fetch 时忽略")
    ap.add_argument("--out", default="/tmp/pua_mapping.json")
    ap.add_argument("--fetch", action="store_true", help="自动下载当前混淆字体")
    ap.add_argument("--thin", action="store_true", help="粗细归一化（更慢更准）")
    ap.add_argument("--cands", default="", help="附加候选字")
    args = ap.parse_args()
    if args.cands:
        CANDIDATES = CANDIDATES + args.cands
    woff = args.woff or (fetch_font() if args.fetch else None)
    if not woff:
        print("需要字体路径或 --fetch", file=sys.stderr)
        sys.exit(1)
    build_mapping(woff, args.out, thin=args.thin)
