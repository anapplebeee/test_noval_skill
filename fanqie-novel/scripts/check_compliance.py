#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_compliance.py — 违规引流 / 违法交易内容（缺陷：触碰平台审核红线）

判据（窄口径、高精度）：必须同时满足「违法/违规对象」与「交易/引流动作」才判红，
避免像旧版词表那样把「广告」「链接」「活埋」这类泛词当成违规。
  A. 联系方式引流：手机号 / 微信号 / QQ 号 + 加好友/私聊/扫码 等动作；
  B. 毒品交易：毒品名 + 卖/买/货/渠道/走私；
  C. 色情交易：裸聊/招嫖/卖淫/包夜 + 交易语境。
阈值：0 容忍（合规项不允许「偶尔出现」）。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import defect_core as dc  # noqa: E402

GATE = "check_compliance"
DEFECT = "违规引流/违法交易内容"

RE_PHONE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
RE_WX = re.compile(r"(?:微信|V信|薇信|QQ|企鹅)\s*(?:号|ID)?\s*[:：]?\s*[A-Za-z0-9_-]{5,}")
RE_INVITE = re.compile(r"加(?:个)?(?:微信|好友|V|薇)|私聊|扫码|扫一扫|二维码|收款码|联系我")
RE_DRUG = re.compile(r"冰毒|海洛因|摇头丸|K粉|可卡因|大麻")
RE_DEAL = re.compile(r"卖|买|货|渠道|走私|交易|一手交钱")
RE_SEX = re.compile(r"裸聊|招嫖|卖淫|包夜|援交")


def _near(text, start, end, pattern, window=40):
    return bool(pattern.search(text[max(0, start - window):min(len(text), end + window)]))


def scan(chapters, opts):
    out = []
    for ch in chapters:
        t = ch.text
        for m in RE_PHONE.finditer(t):
            if _near(t, m.start(), m.end(), RE_INVITE):
                out.append(dc.finding(GATE, ch, m.start(), "CONTACT", "正文出现手机号 + 引流动作"))
        for m in RE_WX.finditer(t):
            if _near(t, m.start(), m.end(), RE_INVITE, 30):
                out.append(dc.finding(GATE, ch, m.start(), "CONTACT", "正文出现社交账号 + 引流动作"))
        for m in RE_DRUG.finditer(t):
            if _near(t, m.start(), m.end(), RE_DEAL, 30):
                out.append(dc.finding(GATE, ch, m.start(), "DRUG", "正文出现毒品名 + 交易动作"))
        for m in RE_SEX.finditer(t):
            out.append(dc.finding(GATE, ch, m.start(), "SEX", "正文出现色情交易词汇"))
    return out


def main():
    return dc.run(GATE, DEFECT, scan)


if __name__ == "__main__":
    dc.main_guard(main)
