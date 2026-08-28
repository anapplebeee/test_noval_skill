# -*- coding: utf-8 -*-
"""自动过番茄滑块验证码（字节 rmc.bytedance.com）
v2: 用渲染截图检测缺口（原图无缺口层，必须截 img0+img1 合成结果），失败自动刷新重试

用法: python scripts/auto_captcha.py [chapter_item_id]
成功: 保存 cookies 到 scripts/fanqie_cookie.txt
"""
import sys
import os
import io
import time
import random

try:
    import numpy as np
    from PIL import Image
    from playwright.sync_api import sync_playwright
    from playwright_stealth.stealth import Stealth
except ModuleNotFoundError as e:  # 缺依赖时给可操作提示，而不是抛裸栈
    sys.exit(
        f"[依赖缺失] 缺少模块 {e.name}\n"
        f"  验证码自动绕过为可选能力，依赖 numpy / Pillow / playwright / playwright_stealth，请先安装：\n"
        f"  pip install playwright playwright_stealth numpy Pillow && playwright install chromium\n"
        f"  注：该能力仅用于抓取链路，正文创作与门禁校验不依赖它。"
    )

ITEM = sys.argv[1] if len(sys.argv) > 1 else "7587594881495515673"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanqie_cookie.txt")


def detect_gap_on_shot(shot_bytes):
    """在渲染截图中找缺口中心 x（相对整图左缘）。返回 (x, w)"""
    img = Image.open(io.BytesIO(shot_bytes)).convert("RGB")
    a = np.asarray(img).astype(float)
    gray = a.mean(axis=2)
    h, w = gray.shape
    # 垂直边缘强度
    edge = np.abs(np.diff(gray, axis=1)).sum(axis=0)
    th = edge.mean() + 1.6 * edge.std()
    peaks = np.where(edge > th)[0]
    if len(peaks) < 3:
        return None, w
    # 聚簇（缺口边缘列密集）
    clusters = []
    cur = [peaks[0]]
    for p in peaks[1:]:
        if p - cur[-1] <= 6:
            cur.append(p)
        else:
            clusters.append(cur)
            cur = [p]
    clusters.append(cur)
    clusters = [c for c in clusters if len(c) >= 3]
    if not clusters:
        return None, w
    # 色差辅助：缺口区域列均值偏离整体
    colmean = gray.mean(axis=0)
    gmean = gray.mean()
    d = np.abs(colmean - gmean)
    dth = d.mean() + 1.2 * d.std()
    best, best_score = None, 0
    for c in clusters:
        left, right = c[0], c[-1]
        score = (right - left) + 3 * d[left:right].mean()
        if score > best_score:
            best_score, best = score, (left, right)
    if best is None:
        return None, w
    left, right = best
    center = (left + right) / 2
    return center, w


def gen_track(dist):
    """人类拖拽轨迹：先快后慢 + 抖动 + 尾部回弹微调"""
    track = []
    steps = random.randint(30, 42)
    overshoot = dist * random.uniform(0.005, 0.02)  # 拖过头一点
    for i in range(steps):
        progress = i / steps
        if progress < 0.7:
            target = dist * (0.86 * (progress / 0.7))
        elif progress < 0.92:
            target = dist * (0.86 + 0.16 * (progress - 0.7) / 0.22)
        else:
            target = dist + overshoot - overshoot * ((progress - 0.92) / 0.08)
        target += random.uniform(-1.5, 1.5)
        target = max(0.0, min(dist + overshoot, target))
        track.append(target)
    return track


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            viewport={"width": 1366, "height": 900},
            locale="zh-CN",
        )
        page = ctx.new_page()
        Stealth().apply_stealth_sync(page)
        page.goto(f"https://fanqienovel.com/reader/{ITEM}", timeout=30000, wait_until="domcontentloaded")

        vf = None
        for _ in range(30):
            page.wait_for_timeout(1000)
            for f in page.frames:
                if "verifycenter" in f.url:
                    vf = f
                    break
            if vf:
                break
        if not vf:
            print("[FAIL] 未出现验证码 iframe")
            browser.close()
            return 1

        for attempt in range(6):
            # 背景图显示区域
            img_el = vf.query_selector(".captcha-verify-image")
            if not img_el:
                print(f"[!] 第{attempt+1}次: 验证码元素丢失")
                page.wait_for_timeout(2000)
                continue
            # 等图片加载完
            page.wait_for_timeout(1200)
            ibb = img_el.bounding_box()
            # 截图背景图区域（显示合成效果），白屏则重截
            gap_x = None
            for _try in range(3):
                shot = page.screenshot(clip={"x": ibb["x"] - 2, "y": ibb["y"] - 2,
                                             "width": ibb["width"] + 4, "height": ibb["height"] + 4})
                tmp = Image.open(io.BytesIO(shot)).convert("L")
                if np.asarray(tmp).mean() > 30:
                    gap_x, w = detect_gap_on_shot(shot)
                    break
                page.wait_for_timeout(1000)
            if gap_x is None:
                print(f"[!] 第{attempt+1}次: 缺口检测失败")
                ref = vf.query_selector(".vc-captcha-refresh")
                if ref:
                    ref.click()
                page.wait_for_timeout(2500)
                continue
            # 目标屏幕 x = 截图左缘 + 缺口中心
            target_x = ibb["x"] - 2 + gap_x
            # 滑块按钮中心
            btn = vf.query_selector(".captcha-slider-btn") or vf.query_selector(".dragger-item")
            sbb = btn.bounding_box()
            sx = sbb["x"] + sbb["width"] / 2
            sy = sbb["y"] + sbb["height"] / 2
            dist = target_x - sx
            print(f"[*] 第{attempt+1}次: 缺口显示x={gap_x:.0f} 滑块起点x={sx:.0f} 拖动={dist:.1f}px")

            page.mouse.move(sx, sy)
            page.wait_for_timeout(random.randint(200, 400))
            page.mouse.down()
            page.wait_for_timeout(random.randint(80, 160))
            track = gen_track(dist)
            for t in track:
                page.mouse.move(sx + t, sy + random.uniform(-3.0, 3.0))
                page.wait_for_timeout(random.randint(9, 24))
            page.wait_for_timeout(random.randint(80, 150))
            page.mouse.up()
            print("[*] 拖拽完成，等待结果…")

            passed = False
            for _ in range(15):
                page.wait_for_timeout(1000)
                html = page.content()
                if "muye-reader-content" in html:
                    txt = page.query_selector(".muye-reader-content").inner_text()
                    if len(txt.strip()) > 200:
                        cookies = ctx.cookies()
                        cookie_str = "; ".join(f"{ck['name']}={ck['value']}" for ck in cookies)
                        with open(OUT, "w", encoding="utf-8") as f:
                            f.write(cookie_str)
                        print(f"[OK] 验证通过！cookie 已保存，正文 {len(txt)} 字")
                        print(f"[OK] 前 150: {txt[:150]!r}")
                        passed = True
                        break
                # 验证码刷新了？重新检测
                vf2 = None
                for f in page.frames:
                    if "verifycenter" in f.url:
                        vf2 = f
                if vf2:
                    vf = vf2
            if passed:
                browser.close()
                return 0
            # 失败：点刷新重试
            print("[!] 本次未通过，刷新重试…")
            ref = vf.query_selector(".vc-captcha-refresh")
            if ref:
                ref.click()
            page.wait_for_timeout(1500)

        print("[FAIL] 4 次尝试均未通过")
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
