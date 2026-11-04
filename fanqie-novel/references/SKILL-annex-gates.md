# 门禁明细 · 19 项硬闸 + 建议性检查

> 本文件是 `SKILL.md` 阶段 4 机器门禁表的展开版，只在「门禁失败需定位具体项」「新增或调整门禁」时加载。
> 唯一入口：`python scripts/check_all.py --all <章节目录> [--book-dir <书目录>] [--config <book-config.md>]`，19 项全部退出码 0 才算「全绿」。
> 清单以 `scripts/check_all.py` 的 `CHECKS` / `GAP_CHECKS` 为准；文档与本表不一致时以代码为准。

## 一 · 判据与铁律

- 19 项为**硬闸**，任一非 0 退出码即未通过；`--extended` 才附带建议性检查（不参与判定）。
- **退出码 3 = 未检查**：台账/状态文件缺失时相关脚本不判通过；`check_all` 默认严格（缺台账直接判 FAIL），逃生开关 `--no-strict-ledgers` 降级为 `[SKIP]` 并在结论写明「不能视为全绿」。
- 未初始化角色状态机（`novel/state/characters.json` 不存在）时 `check_character_state.py` 返回 3（未检查），不再计为通过。
- 门禁 [6] 对话占比是**诊断** WARN；门禁 [19] 的对话下限是**阻断** FAIL，口径以 book-config `对话比` 为准（见 `48-style-quality-spec.md`）。
- 人工确认过的设计性告警走 `novel/settings/check-exemptions.md`，按 `## <脚本名>` 分组、条目 `- 名称——理由`。

## 二 · 19 项硬闸（按执行顺序）

| # | 脚本 | 检查内容 | 调用模式 |
|---|------|---------|---------|
| 1 | `check_chapter_wordcount.py` | 章节字数红线（读 book-config） | `--all` |
| 2 | `check_chapter_linkage.py` | 跨章衔接：上章钩子句→本章接应（强/弱命中分层）、情绪温差 | `--all` |
| 3 | `check_continuity_ledger.py` | 跨章 LV / 能力次数 / HP / 跨日 | `--all` |
| 4 | `check_character_state.py` | 角色状态机 JSON schema / 状态来源 / 关系引用 | 自动探测，未建档跳过 |
| 5 | `check_dangling_verb.py` | 动词悬空 / 话题悬空病句 | `--all` |
| 6 | `check_dialogue_ratio.py` | 对话占比诊断（默认 WARN；文戏 25%-60%，战斗 15%） | `--all` |
| 7 | `check_foreshadow_ledger.py` | 伏笔台账超窗 / 失同步 | 自动探测 |
| 8 | `check_injury_ledger.py` | 伤情台账（飘移 / 累积 / 越权） | `--all` |
| 9 | `check_numeric_consistency.py` | 数值一致性（LV / HP / 可复算） | `--all` |
| 10 | `check_sensitive_words.py` | 安全审核词预检（词库 `scripts/sensitive_words.txt`） | `--all` |
| 11 | `check_template_density.py` | AI 模板句密度 + 去 AI 腔四层 + 元文本 | `--all` |
| 12 | `check_context_pack.py` | 上下文包完整性（摘要注入 / 伏笔噪音 / 孤儿表格 / 零内容截断） | 自动探测 |
| 13 | `check_summary_quality.py` | 摘要台账质检（列契约 / 必填 / 章号连续 / 章节对齐） | 自动探测 |
| 14 | `check_timeline_math.py` | 时间线复算（日期算术 / 时序单调 / 周几标注 / bible 对账） | 自动探测 |
| 15 | `check_money_ledger.py` | 金钱账本复算（流水闭合 / 数值漂移 / 身份量级） | 自动探测 |
| 16 | `check_foreshadow_deps.py` | 伏笔依赖图（引用完整 / 无环 / 时序一致） | 自动探测 |
| 17 | `check_knowledge_boundary.py` | 认知边界（knowledge schema / 角色越权时序） | 自动探测 |
| 18 | `check_text_hygiene.py` | 文本卫生（转义残留 / Markdown 残留 / 元符号泄漏） | `--all` |
| 19 | `check_chapter_quality.py` | 正文质量硬闸（对话下限 / 句长 / 段长 / 连叙 / 章末钩子 / 套路句 / 段首句尾重复 / 三要素卡） | `--all` + `--book-dir` |

## 三 · 建议性检查（`--extended` 时运行，不计入 19 项）

| 脚本 | 用途 | 参数形态 |
|------|------|---------|
| `check_ai_disclosure.py` | AI 参与度声明（合规，G5） | `--book-dir` |
| `check_entropy_hotspots.py` | 高熵文本段预警（事中，G6） | `--all` |
| `check_ledger_sync.py` | 台账漏更（启发式，G4） | `--book-dir` |
| `check_quality_trend.py` | 多章质量趋势（CED，G4） | `--history` |
| `check_hook_agenda.py` | 章末钩子议程比对（G3） | `--chapter` + `--book-dir` |

> `check_evidence_citations.py`（评审证据引用）不在 `check_all` 聚合内，需单独运行。

## 四 · 未入聚合的单项门禁

| 脚本 | 何时单独跑 |
|------|-----------|
| `check_opening_retention.py --all --chapters 3 --strict` | 开篇冷读初筛（前300字行动/人声、章末双悬念、事件题章名） |
| `check_hook_chain.py --all --strict` | 章末钩子强度曲线（连续 ≥2 章 ≤1 级退回） |
| `check_tag_alignment.py` | 标签-正文一致性（前 3 章；`check_all --tags` 可追加） |
| `check_outline_vs_ledger.py` | 写前预检，FAIL 时 orchestrator 拒绝进入本章 |
| `check_volume_consistency.py` | 卷边界 A/B/C/D 四类漂移审计 |
| `check_craft_metrics.py` | 文笔量化基线报告（WARN-only） |
| `check_audio_readability.py` / `check_tts_readability.py` | 听书可读性初筛 / 真实 TTS 复听 |

## 五 · 门禁失败后的处理顺序

1. 记录脚本名 + 退出码 + 首条 FAIL 上下文，只重跑该项。
2. `agents/fix-agent.md` 做最小修订，不动经确认的设定。
3. 同项连续 3 轮失败 → 升级作者裁决，附三轮 diff。
4. `check_all.py` 用法错误（exit 2）时先看 `--help`；选项白名单透传格式为 `-- --min 3000 --max 5000`。
