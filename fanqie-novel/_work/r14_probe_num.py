#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.path.insert(0, str(Path(r"X:\doc\fanqie-novel\scripts")))
import defect_core as dc
import check_number_conflict as N

text = "# 第1章 测试\n\n" + "他走进屋子。" * 30 + "\n\n他记得，那段路足有四十公里。\n\n" + "他坐下。" * 20 + "\n\n后来他才知道，那段路足有六十公里。\n"
ch = dc.Chapter(path=Path("ch001_x.md"), name="ch001_x.md", text=text, lines=text.splitlines(),
                cjk=dc.cjk_len(text), num=1, heading="# 第1章 测试")
print("to_num 四十 =", dc.to_num("四十"))
print("matches:", [(m.group(1), m.group(2), m.group(3)) for m in N.RE_MEASURE.finditer(text)])
print("findings:", N.scan([ch], None))
