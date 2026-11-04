# run-log · 端到端验证（2026-11-04）

## 0. 环境与前置
- 工作目录：`X:\doc\fanqie-novel`，分支 `skill-optimize`，HEAD 基线 `16e679c`。
- Python 3.14.7，Windows PowerShell；无外部生成模型 API，章节由当前会话模型直接撰写（非独立脚本生成，未跳过任何门禁）。
- 读取入口：`SKILL.md`（202 行，§0-§6）、`agents/novelist.md`（写作工作卡）、`references/book-config.template.md`。
- 验证书目录：`_validation_20261104/`（独立 book-dir，**未写入 `novel/chapters/`**）。
- 书配置：`settings/book-config.md`（层级 B、CORE_PROMISE=mystery+growth、POV=single、对话比 25-45%、单章 3000 字红线）。
- 台账：`premise.md`、`world.md`、`characters.md`、`outline.md`、`foreshadowing.md`、`chapter-summaries.md`、`style-guide.md`。

## 1. 逐章流程与脚本调用

| 章节 | build_context_pack | 剧情稿 | 正文 | fix_dialogue_quotes --dry-run | check_all（18 门禁） | 最终字数 |
|------|--------------------|--------|------|-------------------------------|----------------------|----------|
| ch001 | exit 0（3466 字节 pack） | reports/ch001-draft-plot.md | chapters/ch001.md | exit 0，替换 0 | exit 0（首轮即全绿） | 3003 |
| ch002 | exit 0 | reports/ch002-draft-plot.md | chapters/ch002.md | exit 0，替换 0 | exit 0（与 ch001 合并跑） | 3020 |
| ch003 | exit 0 | reports/ch003-draft-plot.md | chapters/ch003.md | exit 0，替换 0 | 首轮 FAIL（字数 2972 / 伤情误报），修复后 exit 0 | 3022 |
| ch004 | exit 0 | reports/ch004-draft-plot.md | chapters/ch004.md | exit 0，替换 0 | 修复后 exit 0 | 3046 |
| ch005 | exit 0 | reports/ch005-draft-plot.md | chapters/ch005.md | exit 0，替换 0 | 最终 exit 0 | 3034（修订时间线后） |

命令模板：
```powershell
python scripts\build_context_pack.py --book-dir "_validation_20261104" --chapter N --budget 20000
python scripts\fix_dialogue_quotes.py --dry-run "_validation_20261104\chapters"
python scripts\check_chapter_wordcount.py "_validation_20261104\chapters\chNNN.md" --config "_validation_20261104\settings\book-config.md"
python scripts\check_all.py --all "_validation_20261104\chapters" --config "_validation_20261104\settings\book-config.md"
```

## 2. 关键节点
1. **题材/大纲**：先建 `premise.md`（一句话定位 + 3 条差异化）→ `outline.md`（5 章目标/阻力/选择/章末钩子）→ `settings/book-config.md`（1.1 赛道自检、1.2 Profile、9.6 风格锚点）。
2. **上下文包**：每章生成前跑 `build_context_pack.py`，注入 1.2 Profile、风格契约、最近摘要、伏笔台账、上下章钩子。
3. **章节生成**：先写 `reports/chNNN-draft-plot.md`（目标/阻力/应对/意外/新局势/主动选择/章末期待 7 项），再落正文；正文单视角、动作先行。
4. **自检**：`fix_dialogue_quotes.py --dry-run`（统一弯引号，0 处需替换）→ `check_chapter_wordcount.py` → `check_all.py`。
5. **修订**：ch001-005 均因首稿字数不足 3000 做扩写（补职业细节/对话/内心动作），ch003 另因伤情台账把「虎口」改为「左手旧疤」消除误报。

## 3. 验证中记录到的异常（原始证据）
- `check_chapter_wordcount.py` 传目录（`_validation_20261104\chapters`）时抛 `PermissionError: [Errno 13]` 原始 Traceback，退出码 1；传单文件正常。
- `check_injury_ledger.py` 将人物卡固定特征「虎口旧疤」5 次提及判为「同部位反复受伤」，需手工改写或 `--allow` 豁免；其 `--help` 文案写 `--allow-part`，实际参数为 `--allow`。
- `build_context_pack.py` 在 ch001 时「最近 3 章摘要」注入 ch003-ch005，未按当前章号过滤；伏笔表「埋设章」解析成 `ch0`。
- ch003 首稿字数 2972（`check_all` 报 FAIL，退出码 1）。

## 4. 门禁结果
最终 `check_all.py --all` 18/18 PASS，退出码 0：
字数红线、跨章衔接、连续性、角色状态、悬空动词、对话占比（WARN 4）、伏笔台账、伤情台账、数值一致、敏感词、AI 模板密度、上下文包（WARN 1）、摘要质检、时间线（WARN 2）、金钱账本、伏笔依赖（WARN 1）、认知边界、文本卫生。
