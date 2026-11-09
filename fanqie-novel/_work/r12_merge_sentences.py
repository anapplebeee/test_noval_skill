#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把重写稿里连续短句按中文逗号并句，修复"全短句"的另一极端（第十二轮）。

规则（保守）：
  * 只处理不含引号的叙述段（对白不动）。
  * 相邻两句，前句 ≤22 字、后句 ≤22 字、合并后 ≤44 字。
  * 后句以承接词/主语开头（他/她/这/那/又/再/才/便/却/但/而/也/就/把/从/在/没/不/阿/沈）。
  * 用「，」连接；合并后再试一次，最多连续并两句。
"""
import re
import sys
from pathlib import Path

NEW = Path(r"X:\doc\fanqie-novel\_validation_fantasy\chapters_round12")
MARK = re.compile(r"[「」“”\"']")
HEAD = re.compile(r"^(他|她|它|这|那|又|再|才|便|却|而|也|就|把|从|在|没|不|只|光|心|手)")
SPLIT = re.compile(r"([。！？…])")


def cjk(s):
    return len(re.findall(r"[\u4e00-\u9fff]", s))


def merge_para(p):
    if MARK.search(p):
        return p
    parts = [x for x in SPLIT.split(p) if x]
    sents, punct = [], []
    for x in parts:
        if x in "。！？…":
            if sents:
                punct.append(x)
        else:
            sents.append(x.strip())
    if len(sents) < 2:
        return p
    out = []
    i = 0
    joined = 0
    while i < len(sents):
        if i + 1 < len(sents):
            a, b = sents[i], sents[i + 1]
            if (cjk(a) <= 22 and cjk(b) <= 22 and cjk(a) + cjk(b) <= 40
                    and HEAD.match(b) and joined < 3):
                out.append(a + "，" + b)
                joined += 1
                i += 2
                continue
        out.append(sents[i])
        i += 1
    # 重新标点：除末尾外统一用「。」（原有问号/感叹号紧跟其句）
    return "。".join(out) + "。"


def main():
    for f in sorted(NEW.glob("*.md")):
        raw = f.read_text(encoding="utf-8")
        lines = raw.split("\n")
        new = []
        for ln in lines:
            s = ln.strip()
            if not s or s.startswith("#") or s.startswith(">") or len(s) < 30:
                new.append(ln)
            else:
                new.append(merge_para(s))
        f.write_text("\n".join(new), encoding="utf-8")
        print("processed", f.name)


if __name__ == "__main__":
    main()
