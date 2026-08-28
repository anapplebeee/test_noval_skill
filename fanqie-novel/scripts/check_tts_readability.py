#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_tts_readability.py — 真实 TTS 听读验证（edge-tts）

不是启发式：把“最该听”的片段合成 mp3，供人/agent 听读复核。
片段选择：
  1. 每章开头 300 字（第一听感）
  2. check_audio_readability 标出的风险段落（括号/超长句/同音代词）
  3. 每章末尾 250 字（钩子听感）

输出：<out_dir>/tts-listening-notes.md + 每片段 mp3（duration 来自 mutagen）。

用法:
    python scripts/check_tts_readability.py --all novel/chapters --chapters 3
    python scripts/check_tts_readability.py --all 'X:/doc/novel/我的钱会说话/chapters' --chapters 3 --out 'X:/doc/novel/我的钱会说话/tts-review'

依赖：pip install edge-tts mutagen（网络不可用时自动降级为 [未合成]）。
"""
import argparse
import asyncio
import re
import sys
from pathlib import Path

try:
    import edge_tts
    HAS_TTS = True
except Exception:
    HAS_TTS = False
try:
    from mutagen.mp3 import MP3
    HAS_MUTAGEN = True
except Exception:
    HAS_MUTAGEN = False

VOICE = "zh-CN-XiaoxiaoNeural"


def safe_name(s):
    return re.sub(r'[\/:*?"<>|]', "_", s)[:40]


def paragraphs(text):
    return [p.strip() for p in text.split("\n") if len(p.strip()) >= 20]


def risk_paragraphs(text):
    from collections import OrderedDict
    groups = OrderedDict()
    for p in paragraphs(text):
        tags = []
        cjk = len(re.findall(r'[一-鿿]', p))
        if cjk > 60:
            tags.append('超长句')
        if re.search(r'[（(].*?[)）]', p):
            tags.append('括号')
        if len(re.findall(r'[他她它]', p)) >= 2 and ('他' in p and ('她' in p or '它' in p)):
            tags.append('同音代词')
        if re.search(r'[A-Za-z0-9][A-Za-z0-9\s+./%\-]{2,}', p):
            tags.append('数字英文')
        if tags:
            groups[p] = tags
    return [('+'.join(tags), p) for p, tags in groups.items()]
def extract_body(text):
    return re.sub(r"^#.*$", "", text, flags=re.M)


def collect_snippets(path):
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^#\s*第?\s*(\d+)\s*章", text, re.I | re.M)
    no = int(m.group(1)) if m else 0
    body = extract_body(text)
    snippets = []
    if len(body) >= 60:
        snippets.append(("开头300字", body[:300]))
    for tag, p in risk_paragraphs(body)[:5]:
        snippets.append((tag, p[:220]))
    if len(body) >= 80:
        snippets.append(("末尾250字", body[-250:]))
    return no, snippets


async def synth(edge_dir, no, idx, tag, text):
    name = f"ch{no:03d}_{idx:02d}_{safe_name(tag)}.mp3"
    out = edge_dir / name
    try:
        c = edge_tts.Communicate(text, VOICE, rate="-4%")
        await c.save(str(out))
        dur = round(MP3(out).info.length, 1) if HAS_MUTAGEN and out.exists() else 0
        return {"file": name, "tag": tag, "chars": len(text), "duration": dur, "ok": True}
    except Exception as e:
        return {"file": name, "tag": tag, "chars": len(text), "duration": 0, "ok": False, "error": str(e)[:80]}


async def run(chapters, out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    notes = []
    for path, no, snippets in chapters:
        notes.append({"chapter": no, "file": str(path), "items": []})
        if not HAS_TTS:
            notes[-1]["items"].append({"tag": "未合成", "ok": False, "error": "edge-tts 未安装"})
            continue
        for idx, (tag, text) in enumerate(snippets, 1):
            item = await synth(out_dir, no, idx, tag, text)
            notes[-1]["items"].append(item)
    return notes


def write_notes(notes, out_dir, chapters_dir):
    lines = [
        "# TTS 听读复核清单（edge-tts）",
        "",
        f"- 章节目录：{chapters_dir}",
        f"- 音频目录：{out_dir}",
        f"- 音色：{VOICE}（rate -4%）",
        "- 使用：逐个播放 mp3；出现“怪读/歧义/喘不过气/指代不明”即标记，13 号档案人工复核。",
        "",
    ]
    for ch in notes:
        lines.append(f"## ch{ch['chapter']}")
        lines.append("")
        for it in ch["items"]:
            if it["ok"]:
                lines.append(f"- [{it['tag']}] {it['file']} · {it['chars']}字 / {it['duration']}s")
            else:
                lines.append(f"- [{it['tag']}] 未合成：{it.get('error','')}")
        lines.append("")
    (Path(out_dir) / "tts-listening-notes.md").write_text("\n".join(lines), encoding="utf-8")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", required=True)
    ap.add_argument("--chapters", type=int, default=3)
    ap.add_argument("--out", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = Path(args.all)
    if not d.exists():
        print(f"错误: 目录不存在 - {d}")
        return 2
    files = sorted([p for p in d.glob("*.md") if re.search(r"\d{3,4}", p.name)])[: args.chapters]
    chapters = [(p, *collect_snippets(p)) for p in files]
    out = Path(args.out) if args.out else (Path(args.all).parent / "tts-review")
    notes = asyncio.run(run(chapters, out))
    ok = sum(1 for ch in notes for it in ch["items"] if it["ok"])
    if args.json:
        import json
        print(json.dumps({"out": str(out), "notes": notes, "synthesized": ok}, ensure_ascii=False, indent=2))
    else:
        write_notes(notes, out, args.all)
        print(f"TTS 听读复核完成：{ok} 段合成成功 -> {out / 'tts-listening-notes.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
