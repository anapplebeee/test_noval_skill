# -*- coding: utf-8 -*-
"""过一次番茄滑块验证码，保存有效会话 cookie 到 scripts/fanqie_cookie.txt

用法: python scripts/captcha_once.py [chapter_item_id]
窗口弹出后请手动滑动验证码；正文出现即自动保存 cookie 并退出。
"""
import sys
import os
import time
import json

try:
    from playwright.sync_api import sync_playwright
except ModuleNotFoundError as e:  # 缺依赖时给可操作提示，而不是抛裸栈
    sys.exit(
        f"[依赖缺失] 缺少模块 {e.name}\n"
        f"  单次验证码处理为可选能力，依赖 playwright，请先安装：\n"
        f"  pip install playwright && playwright install chromium\n"
        f"  注：该能力仅用于抓取链路，正文创作与门禁校验不依赖它。"
    )

ITEM = sys.argv[1] if len(sys.argv) > 1 else "7587387600470557246"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanqie_cookie.txt")


def decode_pua(text):
    """用 fanqie_charset.json 解码 PUA 码位文本"""
    charset_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanqie_charset.json")
    try:
        with open(charset_path, encoding="utf-8") as f:
            tables = json.load(f)
        mapping = {}
        for tbl in tables:
            for k, v in tbl.items():
                mapping[int(k, 16)] = v
        return text.translate({cp: mapping.get(cp, chr(cp)) for cp in range(0xE000, 0xF900)})
    except Exception:
        return text


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="msedge",
            headless=False,
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            viewport={"width": 1366, "height": 900},
            locale="zh-CN",
        )
        page = ctx.new_page()
        page.goto(f"https://fanqienovel.com/reader/{ITEM}", timeout=60000)
        print("[*] 窗口已弹出，请在浏览器里手动完成滑块验证…", flush=True)

        deadline = time.time() + 300  # 5 分钟超时
        while time.time() < deadline:
            time.sleep(2)
            try:
                html = page.content()
                if "muye-reader-content" in html:
                    txt = page.query_selector(".muye-reader-content").inner_text()
                    if len(txt.strip()) > 200:
                        decoded = decode_pua(txt)
                        cookies = ctx.cookies()
                        cookie_str = "; ".join(f"{ck['name']}={ck['value']}" for ck in cookies)
                        with open(OUT, "w", encoding="utf-8") as f:
                            f.write(cookie_str)
                        print(f"[OK] 验证通过！cookie 已保存到 {OUT}", flush=True)
                        print(f"[OK] 正文长度: {len(decoded)} 字", flush=True)
                        print(f"[OK] 正文前 200: {decoded[:200]!r}", flush=True)
                        print(f"[OK] cookie: {cookie_str[:120]}…", flush=True)
                        browser.close()
                        return 0
            except Exception as e:
                print(f"[!] 检查异常: {e}", flush=True)
        print("[FAIL] 超时未通过验证码", flush=True)
        browser.close()
        return 1


if __name__ == "__main__":
    sys.exit(main())
