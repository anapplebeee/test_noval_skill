# -*- coding: utf-8 -*-
"""
crawl_fanqie.py — 番茄小说热榜爬虫（无乱码）

方案复用 ying-ck/fanqienovel-downloader 的开源思路：
  * 目录：https://fanqienovel.com/page/<bookId> 解析 HTML
  * 正文：抓 reader 页 SSR 渲染的 .muye-reader-content 段落（无需签名）
  * 反爬：curl_cffi impersonate=chrome 模拟 TLS 指纹 + novel_web_id cookie 试探生成
  * 乱码：正文 PUA 码位用 charset.json 两档映射表解码（'?' = 未收录保留原样）

用法：
  python crawl_fanqie.py --rank                # 抓当前阅读榜（默认前 3 本）
  python crawl_fanqie.py --rank --books 10     # 全榜 10 本
  python crawl_fanqie.py --rank --workers 4    # 4 本书并发抓取
  python crawl_fanqie.py --book <bookId> --limit 20   # 指定书前 20 章

输出：--out/<书名>/<书名>.json（chapters 数组）；--md 时另存单章 .md
"""
import argparse, functools, json, os, random, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

# 管道/重定向下 print 实时可见
print = functools.partial(print, flush=True)

try:
    from curl_cffi import requests as creq
    from lxml import etree
except ModuleNotFoundError as e:  # 缺依赖时给可操作提示，而不是抛裸栈
    sys.exit(
        f"[依赖缺失] 缺少模块 {e.name}\n"
        f"  抓取能力依赖 curl_cffi / lxml，请先安装：pip install -r requirements.txt\n"
        f"  注：本机默认 python 3.14 未装该依赖，装了依赖的 3.12 解释器可直接跑本脚本。"
    )

UA_LIST = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/93.0.4577.63 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0",
]

# 两档混淆：U+E3E8-U+E55B / U+E3E9-U+E55C（与 ying-ck charset.json 一致）
CODE = [[58344, 58715], [58345, 58716]]
CHARSET_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanqie_charset.json")


class FanqieCrawler:
    # 全局共享：同一本书/多本书复用同一成功 cookie，避免每本独立试探触发风控
    shared_cookie = None
    _cookie_lock = threading.Lock()
    COOKIE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fanqie_cookie.txt")

    def __init__(self, delay=(50, 150), cookie=None, charset_path=CHARSET_PATH):
        self.delay = delay
        self.cookie = cookie
        with open(charset_path, "r", encoding="utf-8") as f:
            self.charset = json.load(f)
        self._ua = random.choice(UA_LIST)
        # 启动时从落盘文件恢复共享 cookie
        if FanqieCrawler.shared_cookie is None:
            FanqieCrawler.shared_cookie = self._load_cookie()

    # ---------- 基础请求 ----------
    def _get(self, url, params=None):
        headers = {"User-Agent": self._ua}
        if self.cookie:
            headers["Cookie"] = self.cookie
        r = creq.get(url, params=params, headers=headers, impersonate="chrome", timeout=30)
        return r

    # ---------- 解码 ----------
    def decode(self, content, mode=0):
        out = []
        lo, hi = CODE[mode]
        other = 1 - mode
        lo2, hi2 = CODE[other]
        table = self.charset[mode]
        table2 = self.charset[other]
        for ch in content:
            u = ord(ch)
            if lo <= u <= hi:
                bias = u - lo
                v = None
                if 0 <= bias < len(table) and table[bias] != "?":
                    v = table[bias]
                else:
                    # 主档缺失时跨档补全（两档映射互补，交集外码位单档有映射）
                    bias2 = u - lo2
                    if lo2 <= u <= hi2 and 0 <= bias2 < len(table2) and table2[bias2] != "?":
                        v = table2[bias2]
                out.append(v if v is not None else ch)
            else:
                out.append(ch)
        return "".join(out)

    def try_decode(self, content):
        """自动探测档位：取内容中出现的第一档码位测试，选解码后中文占比高的档"""
        best, best_score = None, -1
        for mode in (0, 1):
            lo, hi = CODE[mode]
            sample = [c for c in content if lo <= ord(c) <= hi][:50]
            if not sample:
                continue
            dec = self.decode(content, mode)
            han = sum(1 for c in dec if "\u4e00" <= c <= "\u9fff")
            score = han / max(len(dec), 1)
            if score > best_score:
                best, best_score = mode, score
        return self.decode(content, best) if best is not None else content

    # ---------- cookie 试探（共享 + 落盘） ----------
    def _load_cookie(self):
        try:
            with open(self.COOKIE_FILE, "r", encoding="utf-8") as f:
                return f.read().strip() or None
        except Exception:
            return None

    def _save_cookie(self):
        try:
            with open(self.COOKIE_FILE, "w", encoding="utf-8") as f:
                f.write(FanqieCrawler.shared_cookie or "")
        except Exception:
            pass

    def _try_cookie(self, probe_item_id):
        """用当前 self.cookie 探测，成功返回 True；正文非空即有效
        （阈值 >=10：验证码页返回空串 0，短章正文也可通过）"""
        try:
            return self._probe(probe_item_id) >= 10
        except Exception:
            return False

    def ensure_cookie(self, probe_item_id, max_tries=0):
        """优先复用落盘会话 cookie；无效时提示手动过验证码（不再盲目试探）。
        2026-08-05：字节风控对高频 IP 弹滑块，随机 novel_web_id 试探已 100% 失败
        （1500 次实测），改走 scripts/captcha_once.py 手动滑块拿真实会话。
        2026-08-14：reader 页 SSR 正文路径无需会话 cookie（仅 api/reader/full 兜底需要），
        故先做一次无 cookie 探测，成功则直接放行，避免误报「cookie 无效」。"""
        # 0) SSR 路径无需 cookie：先直接探测
        try:
            if self._probe(probe_item_id) >= 10:
                return True
        except Exception:
            pass
        # 1) 复用全局共享 cookie（含落盘恢复的）
        if FanqieCrawler.shared_cookie and self.cookie != FanqieCrawler.shared_cookie:
            self.cookie = FanqieCrawler.shared_cookie
            if self._try_cookie(probe_item_id):
                return True
        # 2) 自身已有可用 cookie
        if self.cookie and self._try_cookie(probe_item_id):
            return True
        # 3) 试探兜底（默认关闭；风控环境下徒劳且加剧标记）
        if max_tries > 0:
            with FanqieCrawler._cookie_lock:
                bas = 10**18
                start = random.randint(bas * 6, bas * 8)
                for n_try in range(max_tries):
                    cid = start + n_try
                    if cid >= bas * 9:
                        break
                    self.cookie = f"novel_web_id={cid}"
                    if self._try_cookie(probe_item_id):
                        FanqieCrawler.shared_cookie = self.cookie
                        self._save_cookie()
                        return True
                    time.sleep(random.uniform(*self.delay) / 1000)
                self.cookie = None
        print("[!] 会话 cookie 无效：请运行 `python scripts/captcha_once.py` 手动过滑块后重试")
        return False

    def _probe(self, item_id):
        try:
            return len(self.fetch_chapter(item_id, test_mode=True))
        except Exception:
            return 0

    # ---------- 榜单 ----------
    def fetch_rank(self, category_id=None):
        """返回 book_list（榜单页 INITIAL_STATE 内嵌 JSON）；category_id 按分类模块过滤"""
        url = "https://fanqienovel.com/rank/book_list"
        if category_id:
            url += f"?category_id={category_id}"
        r = self._get(url)
        html = r.text
        i = html.find("__INITIAL_STATE__=")
        if i < 0:
            raise RuntimeError("榜单页未找到 __INITIAL_STATE__")
        s = re.sub(r":undefined", ":null", html[i + len("__INITIAL_STATE__="):])
        obj, _ = json.JSONDecoder().raw_decode(s)
        books = obj["rank"]["book_list"]
        for b in books:
            b["bookName"] = self.try_decode(b.get("bookName", ""))
            b["author"] = self.try_decode(b.get("author", ""))
        return books

    # ---------- 目录 ----------
    def fetch_chapters(self, book_id):
        """返回 (书名, 状态, {章名: chapterItemId})"""
        url = f"https://fanqienovel.com/page/{book_id}"
        r = self._get(url)
        ele = etree.HTML(r.text)
        a_els = ele.xpath('//div[@class="chapter"]/div/a')
        chapters = {}
        for a in a_els:
            href = a.xpath("@href")
            if href:
                chapters[a.text.strip()] = href[0].split("/")[-1]
        title = ele.xpath("//h1/text()")
        status = ele.xpath('//span[@class="info-label-yellow"]/text()')
        if not title or not chapters:
            return None
        return self.try_decode(title[0]), (status[0] if status else ""), chapters

    # ---------- 单章 ----------
    def fetch_chapter(self, item_id, test_mode=False):
        """抓正文：reader 页 SSR -> SSR JSON -> api/reader/full 三层兜底；
        test_mode 返回未解码原文"""
        for attempt in range(3):
            try:
                raw = ""
                r = self._get(f"https://fanqienovel.com/reader/{item_id}")
                r.raise_for_status()
                ps = etree.HTML(r.text).xpath(
                    '//div[contains(@class,"muye-reader-content")]//p/text()')
                raw = "\n".join(p.strip() for p in ps)
                if not raw:
                    # 兜底 1：SSR JSON 里的 content 字段
                    i = r.text.find("__INITIAL_STATE__=")
                    if i >= 0:
                        s = re.sub(r":undefined", ":null", r.text[i + len("__INITIAL_STATE__="):])
                        obj, _ = json.JSONDecoder().raw_decode(s)
                        raw = obj.get("reader", {}).get("chapterData", {}).get("content", "")
                        raw = re.sub(r"</p>", "\n", raw)
                        raw = re.sub(r"<p[^>]*>", "", raw)
                if not raw:
                    # 兜底 2：正文 API（需有效会话 cookie）
                    r2 = self._get(f"https://fanqienovel.com/api/reader/full?itemId={item_id}")
                    if r2.status_code == 200 and r2.text.strip():
                        obj = json.loads(r2.text)
                        raw = obj.get("data", {}).get("chapterData", {}).get("content", "")
                        raw = re.sub(r"</p>", "\n", raw)
                        raw = re.sub(r"<p[^>]*>", "", raw)
                return raw if test_mode else self.try_decode(raw)
            except Exception:
                if attempt == 2:
                    raise
                time.sleep(1)

    # ---------- 整本 ----------
    def crawl_book(self, book_id, limit=0, out_dir=None, start=0, resume=True):
        info = self.fetch_chapters(book_id)
        if not info:
            print(f"[{book_id}] 目录获取失败（可能风控）")
            return None
        name, status, chapters = info
        items = list(chapters.items())[start:]
        if limit > 0:
            items = items[:limit]
        safe = re.sub(r'[<>:"/\\|?*]', "_", name)
        bdir = os.path.join(out_dir, safe)
        os.makedirs(bdir, exist_ok=True)
        jp = os.path.join(bdir, f"{safe}.json")

        # 断点续传：读已有 json，跳过已抓章节
        data = {"book_id": str(book_id), "name": name, "status": status,
                "source": "fanqienovel.com", "chapters": []}
        done_n = 0
        if resume and os.path.exists(jp):
            try:
                old = json.load(open(jp, encoding="utf-8"))
                old_chs = old.get("chapters", [])
                done_n = len(old_chs)
                data = old
                if done_n >= len(items):
                    print(f"[{name}] 已完整（{done_n} 章），跳过")
                    return data
                print(f"[{name}] 续传：已有 {done_n}/{len(items)} 章，从第 {done_n+1} 章继续")
                items = items[done_n:]
            except Exception:
                data = {"book_id": str(book_id), "name": name, "status": status,
                        "source": "fanqienovel.com", "chapters": []}

        # 用全书第 1 章试探 cookie（resume 切片后 items[0] 可能是短章，误判无效）
        probe_id = list(chapters.items())[0][1]
        if not self.ensure_cookie(probe_id):
            print(f"[{name}] cookie 试探失败（请运行 scripts/captcha_once.py 重新过滑块）")
            return None

        ok = fail = 0
        empty_streak = 0
        for idx, (title, item_id) in enumerate(items, done_n + 1):
            try:
                content = self.fetch_chapter(item_id)
                # <p> 标签转空行
                text = re.sub(r"</p>", "\n", content)
                text = re.sub(r"<p[^>]*>", "", text)
                text = re.sub(r"<br\s*/?>", "\n", text)
                text = re.sub(r"\n{3,}", "\n\n", text).strip()
                if len(text) < 10:
                    # 空内容=验证码拦截/会话失效，不落盘；连续 3 章空则中断
                    empty_streak += 1
                    fail += 1
                    print(f"  空内容跳过 {title}（会话可能失效，连续 {empty_streak} 次）")
                    if empty_streak >= 3:
                        print(f"  [{name}] 会话失效，中断（已保存 {len(data['chapters'])} 章，重跑可续传）")
                        break
                    continue
                empty_streak = 0
                data["chapters"].append({"no": idx, "title": title, "content": text})
                if getattr(self, "md_output", False):
                    fn = os.path.join(bdir, f"ch{idx:03d}_{re.sub(r'[<>:\"/\\\\|?*]', '_', title)[:30]}.md")
                    with open(fn, "w", encoding="utf-8") as f:
                        f.write(f"# {title}\n\n{text}\n")
                ok += 1
            except Exception as e:
                fail += 1
                print(f"  失败 {title}: {e}")
            if idx % 10 == 0 or idx == len(items) + done_n:
                print(f"  {name}: {idx}/{len(items) + done_n} 完成")
            time.sleep(random.uniform(*self.delay) / 1000)

        meta_path = os.path.join(bdir, "meta.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in data.items() if k != "chapters"}, f, ensure_ascii=False, indent=2)
        with open(jp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print(f"[{name}] 完成：成功 {ok} / 失败 {fail} -> {jp}")
        return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rank", action="store_true", help="抓当前阅读榜")
    ap.add_argument("--book", help="指定 bookId")
    ap.add_argument("--books", type=int, default=3, help="榜上前 N 本")
    ap.add_argument("--limit", type=int, default=0, help="每本章数，0=全量")
    ap.add_argument("--start", type=int, default=0, help="从第 N 章开始")
    ap.add_argument("--md", action="store_true", help="额外输出单章 .md 文件")
    from corpus_path import default_hot_dir
    default_out = default_hot_dir()
    ap.add_argument("--out", default=default_out,
                    help="输出目录（默认取环境变量 FANQIE_HOT_DIR，否则仓库内 corpus/fanqie-hot 共享语料库；禁止书工作区）")
    ap.add_argument("--delay", default="50,150", help="请求间隔毫秒 下限,上限")
    ap.add_argument("--workers", type=int, default=3, help="并发书本数")
    ap.add_argument("--category", type=int, default=0, help="分类模块 id（榜单页 rankCategoryTypeList，0=默认阅读榜）")
    args = ap.parse_args()

    lo, hi = map(int, args.delay.split(","))
    os.makedirs(args.out, exist_ok=True)

    if args.rank:
        probe = FanqieCrawler(delay=(lo, hi))
        books = probe.fetch_rank(category_id=args.category or None)[: args.books]
        print(f"榜单（分类 {args.category}）{len(books)} 本：")
        for b in books:
            print(f"  {b['bookName']} | {b['author']} | {b['bookId']} | {b.get('wordNumber','')}字")

        def run_book(b):
            c = FanqieCrawler(delay=(lo, hi))
            c.md_output = args.md
            return c.crawl_book(b["bookId"], limit=args.limit, out_dir=args.out, start=args.start)

        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_book, b): b["bookName"] for b in books}
            for fut in as_completed(futs):
                try:
                    fut.result()
                except Exception as e:
                    print(f"[并发任务异常] {futs[fut]}: {e}")
    elif args.book:
        crawler = FanqieCrawler(delay=(lo, hi))
        crawler.md_output = args.md
        crawler.crawl_book(args.book, limit=args.limit, out_dir=args.out, start=args.start)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
