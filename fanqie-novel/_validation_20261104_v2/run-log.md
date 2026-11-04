# 验证运行日志 · v2（2026-11-04）

同题材同设定 A/B：v2 用新版 `46-genre-packs.md` + `48-style-quality-spec.md` + `[19]` 硬闸重写
v1 的 ch003（问询/五号柜）与 ch004（监控/老周坦白/冷库），保持人物、场景、信息点不变，只重写叙述方式。

## 1. 章节与三要素卡

| 项 | v2 文件 | 字数 | 说明 |
|---|---|---|---|
| ch001 | chapters/ch001.md | 3017 | 重写 v1 ch003：对话密集型（问询室） |
| ch002 | chapters/ch002.md | 3015 | 重写 v1 ch004：推进型（监控室→冷库） |
| 三要素卡 | reports/ch001-draft-plot.md、reports/ch002-draft-plot.md | — | 均含目标/阻碍/代价/兑现/钩子 |

配置：`settings/book-config.md`，`GENRE_PACK: mystery`，对话占比 25-45%、平均句长 ≤35、平均段长 ≤150、单章 3000-4500。

## 2. 命令与退出码

| # | 命令（cwd = X:\doc\fanqie-novel） | 退出码 | 结果 |
|---|---|---|---|
| 1 | `python scripts/check_all.py --all ..._v2\chapters --book-dir ..._v2 --config ..._v2\settings\book-config.md` | 0 | 19 项：14 PASS + 5 SKIP（台账缺失，标注未检查），非全绿 |
| 2 | 同上 + `--strict-ledgers` | 1 | 5 项 SKIP 转 FAIL（符合严格模式预期） |
| 3 | `python scripts/check_all.py --all ..._20261104\chapters --book-dir ..._20261104` | 1 | `[19] check_chapter_quality` FAIL：5/5 章未通过 |
| 4 | `python scripts/check_chapter_quality.py --all ..._20261104\chapters --book-dir ..._20261104` | 1 | 逐章缺陷见第 3 节 |
| 5 | `python scripts/measure_prose_metrics.py <v1章节目录> <v2章节目录> --config ..._v2\settings\book-config.md --json` | 0 | A/B 指标见第 4 节 |
| 6 | `python scripts/check_skill.py --smoke` | 0 | 75 个 md / 38 个校验脚本通过 |
| 7 | `python scripts/check_skill_health.py --skip-install` | 0 | 65 脚本 0 异常、manifest 66 项、门禁项数 19 一致 |
| 8 | 全部 `scripts\*.py --help`（66 个） | 0 | HELP_FAIL=0 |

## 3. v1 五章在 [19] 下的缺陷（同口径 25-45%）

| 章 | 对话 | 句长 | 段均 | 连叙 | 钩子 | 缺陷 |
|---|---|---|---|---|---|---|
| ch001 | 25.0% | 12.2 | 24.8 | 21 | 有 | 连叙 21 ≥ 8；缺「代价」 |
| ch002 | 11.2% | 13.6 | 26.9 | 16 | 有 | 对话 < 下限；连叙 16 |
| ch003 | 47.0% | 9.8 | 14.3 | 4 | 有 | 对话 > 上限；段首重复「林昭没有」×3、「「不知道」×3；缺「代价」 |
| ch004 | 35.2% | 11.5 | 18.9 | 16 | 有 | 连叙 16；段首重复「「你怎么」×3、「苏晴没有」×3；缺「代价」 |
| ch005 | 20.9% | 12.3 | 21.5 | 14 | 有 | 对话 < 下限；连叙 14；缺「代价」 |

## 4. A/B 同口径指标

| 指标 | v1 ch003 | v2 ch001 | v1 ch004 | v2 ch002 | 结论 |
|---|---|---|---|---|---|
| 字数 | 3018 | 3017 | 3043 | 3015 | 持平 |
| 对话占比 | 47.0%（超上限） | 44.5%（区间内） | 35.2% | 42.0% | 两章均落入区间 |
| 平均句长 | 9.8 | 12.1 | 11.5 | 12.2 | 均在 ≤35 内 |
| 平均段长 | 14.3 | 18.7 | 18.9 | 20.5 | 均在 ≤150 内 |
| 单段最长 | 68 | 73 | 74 | 71 | ≤400 |
| 连续无对话段 | 4 | 7 | 16 | 5 | 推进章 16→5（主要改善） |
| 转折密度(/千字) | 0.3 | 1.0 | 1.0 | 1.0 | 对话密集章 0.3→1.0 |
| 章末钩子 | 有（钥匙） | 有 | 有 | 有 | 均保留 |
| 套路句命中 | 0 | 0 | 0 | 0 | 均 0 |
| 段首重复 | 2 组×3 | 0 | 2 组×3 | 0 | 归零 |
| 三要素卡 | 缺「代价」 | 齐全 | 缺「代价」 | 齐全 | 补齐 |
| [19] 判定 | FAIL | PASS | FAIL | PASS | — |

## 5. 本次回归修复

`check_all.py` 汇总逻辑缺陷：`all_ok = all(r["ok"])` 把退出码 3（未检查，`ok=False`）等同于 FAIL，
导致 v2「14 PASS + 5 SKIP、无 FAIL 行」却输出「存在 FAIL 项」并 exit 1。
修复：`all_ok = all(r["ok"] or r["skipped"])`；`--strict-ledgers` 分支同时置 `r["skipped"]=False`，
使严格模式下 SKIP 仍能正确判 FAIL。修复后命令 1 = exit 0，命令 2 = exit 1，行为符合设计。
