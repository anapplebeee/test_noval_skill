# fanqie-novel · 网文生产 Skill

一个同时具备**策划、编剧、连载管理和编辑审校**能力的小说生产系统。

## 入口

**`SKILL.md`** — 技能入口。CodeBuddy 加载本 skill 时的默认提示词，五阶段流程（立项调研→书级设计→章节设计→正文创作→审核连载）+ 能力档案索引 + 机器/人工门禁。

## 架构概览

```
SKILL.md         ← 技能入口（精简全流程 + 各环节引用路径）
agents/          ← 7 个角色 Agent（architect / novelist / editor / reader / proofreader / fix-agent / team-lead）
references/      ← 66 个文件（能力模块 01-45 + 题材包/原创示例/风格质量规范 46-48 + 专项规范 + 角色细则 + 模板 + 旧书案例索引；机器索引见 manifest.json）
scripts/         ← 门禁/编排脚本 + 调研工具（check_all 聚合 13 项：1 前置条件 + 1 平台字数 + 11 缺陷闸；另含 orchestrator 状态机 + build_context_pack + check_skill + check_skill_health 等）
novel/           ← 每本书的工作区（推荐分离式结构；也支持集中式 book-config.md）
```

## 7 阶段工作流

见 `references/workflow-stages.md`

```
立项 → 全书规划 → 单卷规划 → 章节规划 → 正文创作 → 质量检查 → 更新资料库
```

## 能力模块

> 能力编号为各文件内声明的编号，与下表分组顺序无关（编号 7 未启用，编号按主题分组呈现）。

### 核心能力

| # | 能力 | 文件 |
|---|------|------|
| 1 | 题材定位与卖点设计 | `01-story-design.md` |
| 3 | 长篇剧情规划 | `03-plot-structure.md` |
| 4 | 期待感管理 | `04-expectation-management.md` |
| 5 | 爽点与情绪曲线设计 | `05-payoff-curve.md` |
| 6 | 章节节奏控制 | `06-chapter-rhythm.md` |

### 人物塑造

| # | 能力 | 文件 |
|---|------|------|
| 8 | 主角驱动力设计 | `08-character-design.md` §一 |
| 9 | 配角功能与独立性 | `08-character-design.md` §二 |
| 10 | 反派设计 | `08-character-design.md` §三 |
| 11 | 对话差异化（声音卡） | `08-character-design.md` §四 |

### 世界观与升级

| # | 能力 | 文件 |
|---|------|------|
| 12 | 世界规则设计 | `08-world-system.md` §一 |
| 13 | 升级体系设计 | `08-world-system.md` §二 |
| 14 | 金手指平衡 | `08-world-system.md` §三 |

### 连载生产

| # | 能力 | 文件 |
|---|------|------|
| 15 | 设定与连续性管理 | `09-continuity-tracking.md` §一 |
| 16 | 章节摘要生成 | `09-continuity-tracking.md` §二 |
| 17 | 卡文诊断 | `15-card-diagnosis.md` |
| 34 | 连载日更轻量 SOP（时间盒/最小门禁/存稿纪律） | `20-daily-update-sop.md` |
| 35 | 名家文笔学习：江南五把刀 + 少年气 + 密度调节尺（意象比喻/镜头语言/动词质感/长短句节奏/幽默藏刀，五档密度校准，含本书移植对照） | `21-jiangnan-craft.md` |
| 36 | 番茄热书拆解：剧情与写作逻辑（双悬念开篇/章节单位=情绪单位/三种标题公式/长系列弧 20-90 章/双长伏笔环形回收，含本书落地清单 + 跨赛道对比） | `22-fanqie-hit-analysis.md` |
| 37 | 女频热榜实证：章名公式/前3章三连拍/简介五件套/情感距离曲线/编号系列章（笨蛋替嫁 × 惹金枝） | `23-girls-hit-analysis.md` |
| 38 | 番茄热书语感实证：四书正文量化基线（段落/句长/对话/感官词/比喻）+ 悬念短句流/对话机锋流/系统说明流三模式 + 江南混血配方 | `24-voice-craft.md` |
| 39 | 热书五维微观技法：语言特征（一句话段落/感官前置/标点节奏）+ 外貌功能化 + 对话功能纪律 + 三种接续模式 + 情绪波结构（紧→松→更紧） | `25-micro-craft.md` |
| 40 | 分类写作模板：14 模块（男频8+女频6）六维公式卡——一句话公式 + 量化基线（句长/短句%/对话%/标点密度）+ 前3章模板 + 章名规律 + 单章单元模式 + 选型指南 | `26-category-craft.md` |
| 41 | 上下文与人物关系工程：跨章衔接 10 铁律（锚定/状态回显/道具锚/双速钩子/大跳补结果）+ 对话上下文 10 铁律 + 外貌十三字铁律（一次配齐/标签复用/日常清零）+ 感情人物关系 10 铁律（相遇双拍子/前5章三触/升级物证/配角功能表/节拍模板） | `27-context-and-relations.md` |
| 42 | 时间线与节奏工程：时间线 10 铁律（时间戳/回指锚/期限压力/倒计时三段式/日历化节点）+ 剧情节奏 10 铁律（开局三件套/张弛 8 章循环/大高潮 4-6 章间隔/钩子四型轮换）+ 多线同步 10 铁律（顺延优先/里程碑插入/反派视角禁入）+ 金手指时间绑定 10 铁律（三级时间金字塔/倒计时收缩/努力期快进兑现期慢写） | `28-timeline-and-pacing.md` |
| 43 | 不合格稿 vs 热门稿全维审计：量化差异四病（动作清单/无力道/碎句平铺/话轮空转）+ 六维质性对比 + 40 条可执行规则（文字/人物/出场/对话/剧情/连续性）+ 文字能力审计量化线 | `29-weak-vs-hit-audit.md` |
| 44 | 五轮重写 × 热门对比迭代指标（15 组 49 条）：开篇/接续/战斗/人物对话/剧情合理/道具破幻/打脸规则/考核护短/直播信息/情感数据/钩子链/角色节奏/词汇/时间账本/主线密度 | `30-iteration-metrics.md` |
| 45 | 本书 vs 同类型热书差距审计（前 3 章即时爽感七维清单）：转折点提前/任务赌注/观众反应三件套/护短当场化/行动倒计时钩子/角色收敛/事件题章名 + 量化基线对比 + 自查三问 | `31-weak-vs-hit-audit-v2.md` |
| 46 | 系统权重与剧情规划实证：全库 43 本量化——热书 74% 现实流零系统；系统流分两档（混合流 1.9-3.7 词/章、纯系统文 11.6-12.6）；现实流前 10 章四阶段模板/打脸升级链/主线标配（废开局+隐藏身份+打脸循环+感情副线）/章名风格占比 | `32-system-weight-and-plot-core.md` |
| 47 | 剧情联系与合理性四铁律（章间时间表/金手指单一性/金钱账本追踪/标签成因一致，6 本都市热书量化基线） | `33-plot-coherence.md` |
| 49 | 对话节奏器工程（省略号 6-15/章/破折号纪律/对话占比 25% 硬线/话轮配比） | 35-dialogue-rhythm.md |
| 50 | 文笔感官工程（动态生理词 ≥2/章、AI 高频词 ≤3/章（SKILL 四层表）、叙述句长区间） | 36-wordcraft-sensory.md |
| 51 | 开篇五章黄金链总纲（章名事件题/兑现点表/双悬念钩子链/打脸三拍，开篇完工验收 6 条） | 37-golden-chain.md |
| 52 | 物理逻辑与身份量级（非特殊能力剧情符合现实/金额匹配身份，与 03 剧情合理性互补） | 38-reality-logic.md |
| 53 | 逐行三查（前文引用/前后矛盾/对话性格化） | 39-line-by-line-review.md |
| 54 | 爽文基调与幽默感（四式+红线+热梗化用规则） | 40-humor-tone.md |
| 55 | 开书前调研与热梗库（实时联网调研 SOP/四维学习卡/热梗采集入库五问，开书强制） | 41-pre-book-research.md |
| 56 | 三段结构实证（49 本×前/中/后 25 章：中段四驱动+钩子对冲+信息管理，结尾卷末收束十手法+三段大纲骨架） | 42-mid-end-craft.md |
| 57 | 角色状态机（运行态 JSON：身体/情绪/目标/关系/秘密，每章 diff，写前注入上下文包） | 43-character-state-machine.md |

### 连续性深度台账（均为能力 15 的子台账；文件 25-28 仍在活跃引用中，对应能力 39-42）

| # | 能力 | 文件 |
|---|------|------|
| 15 | 伤情台账（部位×章聚合，伤情飘移拦截） | `09-continuity-tracking.md` §一 + `check_injury_ledger.py` |
| 15 | 金手指机制账本（解锁→兑现 ≤2 章） | `09-continuity-tracking.md` §四 |
| 15 | 人设越位检查（职权/认知/能力/语气/情报五线） | `09-continuity-tracking.md` §三 |
| 15 | 伏笔台账机器审计（超窗/失同步） | `09-continuity-tracking.md` §五 + `check_foreshadow_ledger.py` |

### 语言与去 AI 味

| # | 能力 | 文件 |
|---|------|------|
| 18 | 文风稳定 | `10-language-craft.md` §一 |
| 19 | 具体化表达 | `10-language-craft.md` §二 |
| 20 | 网文可读性编辑 | `10-language-craft.md` §三 |
| 33 | 模型专属 AI 腔档案（速查/切换） | `19-model-ai-flavors.md` |

### 市场适配

| # | 能力 | 文件 |
|---|------|------|
| 21 | 书名、简介和标签 | `11-market-fit.md` §一 |
| 22 | 读者反馈诊断 | `11-market-fit.md` §二 |
| 32 | 运营数据台账（模板 + 基线校准闭环） | `18-data-ledger.md` |

### 平台适配

| # | 能力 | 文件 |
|---|------|------|
| 23 | 配音可读性（听书） | `13-audio-readability.md` |
| 24 | 热榜拆解报告 | `14-hot-rank-dissection.md` |
| 31 | 听书优先创作（创作侧准则） | `17-audio-first-writing.md` |

### 女频专项

| # | 能力 | 文件 |
|---|------|------|
| 30 | 女频情感流创作（情感爽点五引擎/CP 张力曲线/开篇留存五维/雷点清单） | `16-girls-channel-craft.md` |

### 核心配置

| 文件 | 说明 |
|------|------|
| `book-config.template.md` | 每本书工作区配置模板（§一~§十八） |
| `anti-ai-flavor.md` | AI 味红线/禁止词/高频词扫描清单（模型专属分支见 `anti-ai-flavor-models.md`） |

## 自动化脚本

| 脚本 | 校验目标 |
|------|---------|
| `check_chapter_wordcount.py` | 平台规则：单章字数达到可上架下限（默认 1000，`--min` 可调；book-config §八 可自定更高写作目标，但不作平台硬闸） |
| `check_book_config.py` | 前置条件：书目录必须显式指定 `GENRE_PACK`（题材包缺失即 FAIL，阻断后续依赖题材的检查） |
| `check_escape_residue.py` | 缺陷闸：转义/HTML 实体残留（字面量 `\n`/`\t`/`\uXXXX`/`%0A`/`&nbsp;`/`<br>`/`&#N;`），零容忍 |
| `check_markdown_residue.py` | 缺陷闸：Markdown 语法残留（`**粗体**`/`## 标题`/列表/引用/表格/链接） |
| `check_meta_text.py` | 缺陷闸：占位符/元文本残留（`{{}}`/TODO/「作为AI」/作者注/HTML 标签；`本章完` 只允许出现在末尾 3 个非空行） |
| `check_quote_balance.py` | 缺陷闸：引号结构断裂（无主右引号、跨段引文未续写、章末引号仍开；兼容中文网文合法的跨段引文） |
| `check_chapter_numbering.py` | 缺陷闸：章号跳号/重复/回退/标题缺失/标题章号与文件名不一致 |
| `check_dup_text.py` | 缺陷闸：本书内重复段落/句子（段落 ≥50 字且相似度 ≥0.95；句子 ≥20 字同章重复） |
| `check_number_conflict.py` | 缺陷闸：数值矛盾（同一度量键前后不一致、HP/剩余数 a>b） |
| `check_time_order.py` | 缺陷闸：时间线倒流（跨章/章内日期回退、`第N天` 序列下降） |
| `check_compliance.py` | 缺陷闸：违规引流/违法交易（手机号/微信/QQ + 引流动作、毒品 + 交易动作、招嫖类） |
| `check_plagiarism.py` | 缺陷闸：跨书抄袭（10 字滑窗 n-gram containment + difflib 最长公共子串，主判据 LCS ≥100 字）；需 `--ref-dir`，未配置返回「未检查」，不得视为通过 |
| `check_dangling_verb.py` | 缺陷闸：动词悬空病句（强及物动词悬空/话题悬空；对白内命中降级提示） |
| `check_all.py` | 一键聚合 13 项门禁（1 前置条件 + 1 平台字数 + 11 缺陷闸，完整清单见 `references/SKILL-annex-gates.md`）：`python check_all.py --all <章节目录> [--book-dir <书目录>] [--config <book-config.md>] [-- --ref-dir <参考书目录>]`；全部退出码 0 仅表示通过 11 条缺陷闸（不代表质量合格）；抄袭闸未配置参考书时标记为「未检查」并提示不可视为通过；支持 `--json`、`--tags`、`--config`，以及 `--` 按脚本白名单过滤透传 |
| `check_tag_alignment.py` | 标签-正文一致性：标签（含 `--extra` 同义词）在前 3 章命中检查（命中/警告/未命中）+ 2-3 字高频词统计（无分词库依赖）；合成标签（如「游戏异能」）整词未命中时按 2 字片段弱命中降为警告级；未命中退出码 1（联动 11-market-fit 标签策略） |
| `check_context_pack.py` | 管线自检门禁：上下文包自身完整性（摘要注入/伏笔噪音/孤儿表格/零内容截断/节号唯一）——管线产出物享受与正文同等的门禁待遇 |
| `check_summary_quality.py` | 摘要台账质检：表头契约/列数一致/必填字段/信息量下限/章号连续/chapters 对齐——一致性链路单点故障源的门禁 |
| `check_timeline_math.py` | 结构化时间线复算（`novel/settings/timeline.json`）：日期算术闭合/时序单调/章节覆盖/bible §九交叉对账/周几标注校验 |
| `check_money_ledger.py` | 金钱账本复算（`novel/settings/money-ledger.json`）：anchor 数值锚点跨章漂移检测 + flow 流水自期初全链闭合复算 + 身份量级告警 |
| `check_outline_vs_ledger.py` | 写前预检：本章章纲行 × 状态机/伏笔紧迫度/时间线矛盾检测（人物在场性/临期伏笔安排/关系跳变/护栏泄露/时间回归），FAIL 时 orchestrator 拒绝进入本章生产 |
| `check_craft_metrics.py` | 文笔量化基线报告器（WARN-only）：均句长/句长光谱/连续同型句/身体词密度/话轮均长/明喻计数；提示词瘦身后数字口径的机器承接方 |
| `mine_self_templates.py` | 自创套路句 n-gram 自动挖掘：全书 2-6 字滑窗频次统计（人名/虚词/已知词表三重过滤），`--register` 登记进本书指纹文件供 check_template_density 自动加载 |
| `orchestrator.py` | 单章生产确定性状态机：十阶段串行流转（init / advance / **run-machine** 机器步骤自动推进 / **queue** 整块待办总览 / **ledger** 台账步一条龙 / status / resume / cost），逐步产物校验、禁止跳阶段、run manifest 断点续跑、写前预检联动、token 预算对照 |
| cost_estimate.py | 单章成本基线估算器：扫描书目录实际产物体积（包/稿/正文/三门报告/diff）还原各角色调用字符量，按可配单价输出单章/月度成本，对比全量双门 vs 量产档 |
| `build_style_bank.py` | 热门范文银行提炼：从共享热书语料库（外置 `X:/doc/fanqie-novel-corpus/fanqie-hot`，可用 `FANQIE_HOT_DIR` 切换，或自备授权文本）按文笔信号（对话占比/身体词/短句节奏/禁词惩罚）筛高分段、按场景归类并自动标注赛道与文风调性（幽默/热血/温情/悬疑），产出 style-bank.json；context-pack §6b 每章三层注入 top-4：文风范文×2（章纲信号触发，同赛道优先）> 同赛道范文 > 通用范文补足，单书 ≤1 条；每场景每调性保底 2 条防空格 |
| `analyze_corpus.py` | 语料库覆盖度分析：规模口径（书/章/有效章/字数）、赛道与文风分布、场景×文风矩阵、空格/薄格诊断、来源集中度告警，落盘 `analysis/corpus-coverage.md`——扩充语料前后各跑一次对照 |
| `check_corpus_health.py` | 语料内容体检：空壳章/短章统计、PUA 未解码残留、章长分布、style-bank 段落洁净度（元文本/超长）——扩充语料后跑一次 |
| `fix_dialogue_quotes.py` | 章节对话引号规范化：成对半角直引号还原为全角弯引号（奇数悬空告警）——novelist 交稿自检前必跑，否则 check_dialogue_ratio 统计为 0% |
| `batch_advance.py` | 量产档（fluent-drafting）批量推进器：orchestrator 十阶段状态机的批处理外壳，逐章推进 pack→draft→language_pass→machine_gates；黄金三章仍走逐章全流程 |
| `next_beat.py` | 卡文 next-beat 推演：读状态机快照+开放伏笔紧迫度+卷锚点倒计时+近章兑现分布，推荐 ×3 下一步走向（novelist 卡文时调用） |
| ~~`check_text_hygiene.py`~~ | 已于第 14 轮下线：拆分为 `check_escape_residue.py` / `check_markdown_residue.py` / `check_meta_text.py` 三条单一缺陷闸；文件保留，不再登记入 `check_all` |
| `check_foreshadow_deps.py` | 伏笔依赖图校验（check_all 追加项）：settings/foreshadow-deps.json 的前置依赖完整性/无环/时序一致 |
| ~~`check_chapter_quality.py`~~ | 已于第 14 轮下线：对话占比/平均句长/段长/钩子/套路句等维度经第十三轮消融证明无判别力（rubric 归零），正文质量改由缺陷闸保证；文件保留，不再登记入 `check_all` |
| `measure_prose_metrics.py` | 正文指标导出（A/B 对照专用，不参与门禁）：字数/对话比/句长/段长/连叙/转折密度/钩子/套路句/重复率，支持目录或单文件、`--json` |

> **已退出 check_all 的旧闸（文件保留，供工作区自检或历史复现）**：`check_chapter_linkage.py`（4/5 热书误判红）、`check_dialogue_ratio.py`（恒 WARN、无阻断力）、`check_template_density.py`（绝对计数误杀）、`check_chapter_quality.py`（rubric 无判别力）；以及依赖台账、无台账即空转的 `check_continuity_ledger.py` / `check_character_state.py` / `check_numeric_consistency.py` / `check_injury_ledger.py` / `check_foreshadow_ledger.py` / `check_money_ledger.py` / `check_timeline_math.py` / `check_foreshadow_deps.py` / `check_summary_quality.py` / `check_context_pack.py`。逐条处置见 `references/SKILL-annex-gates.md`。

> **开篇冷读初筛**：`python scripts/check_opening_retention.py --all novel/chapters --chapters 3 --strict`（前300字行动/人声、前1000字机制词、章末双悬念、事件题章名）。
>
> **风格锚点入库**：`python scripts/ingest_style_anchor.py --scene 情绪 --old <原稿> --new <认可改写> --reason <原因>`（写入 book-config §九.6，自动去重、上限 20 行）。
>
> **听书可读性初筛**：`python scripts/check_audio_readability.py --all novel/chapters --strict`（超长句/括号/同音词/数字串，最终以 13 号人工朗读为准）。
>
> **真实 TTS 听读**：`python scripts/check_tts_readability.py --all novel/chapters --chapters 3 --out novel/tts-review`（edge-tts 合成开头/风险段/章末，输出 tts-listening-notes.md）。
>
> **章末钩子链**：`python scripts/check_hook_chain.py --all novel/chapters --strict`（0-3 级强度曲线；连续 ≥2 章 ≤1 级退回）。

> **写前上下文包**：`python scripts/build_context_pack.py --chapter N` 自动生成 `novel/context-pack-chNNN.md`（book-config 切片/上章尾/最近摘要/开放伏笔/人物卡/风格指南/大纲窗口），novelist 动笔前先读。

> **Skill 自检**：`python scripts/check_skill.py --smoke` 做断链/代码块/frontmatter/能力索引/脚本 `--help` 冒烟检查（静态结构层）；`python scripts/check_skill_health.py` 做**全身体检**（运行时层：三副本一致性 / 脚本可执行冒烟 / 引用完整性 / 门禁项数与文档漂移，只读不改文件，退出码 0=全绿 1=ERROR 2=WARN）；`python scripts/build_reference_manifest.py` 生成 `references/manifest.json` 机器索引（`--check-drift` 校验能力号不变式）。

> **豁免登记**：`novel/settings/check-exemptions.md` —— 已人工确认的设计/设定告警（如持续旧伤部位、超长章「3000 左右」口径）可在此登记，`check_chapter_wordcount`/`check_dangling_verb` 等仍支持读取并豁免。规则：先确认、后豁免；条目格式 `- 名称——理由`，按 `## <脚本名>` 小节分组。

> **调研工具（非校验脚本）**：爬取链路（`crawl_fanqie.py`/`crawl_mid_end.py`/`captcha_once.py` 等）已于 2026-08-31 退役，语料以本地外置快照 `X:/doc/fanqie-novel-corpus/fanqie-hot`（`FANQIE_HOT_DIR`）为准；`fetch_plan.py`（生成 `scripts/plan-mid-end.json` 全书目录计划，读本地语料）、`analyze_mid_end.py`/`analyze_compare.py`（中段/结尾热书三段分析，读 `scripts/plan-mid-end.json`，产出 `analysis/`）、`fetch_hot_memes.py`（近 5 年热梗采集，能力 55 配套）保留。
>
> **运行环境**：热书语料外置于 skill 目录（默认 `X:/doc/fanqie-novel-corpus/fanqie-hot`，约 62 MB），统一用环境变量 `FANQIE_HOT_DIR` 指定，支持 `--hot-dir`/`--out` 覆盖，不再写死本机路径；语料缺失时拆解类脚本跳过、创作与门禁照常。校验脚本零第三方依赖；爬取链路退役后无必需第三方依赖（`playwright`/`curl_cffi` 等仅历史爬取脚本需要，已移除）。

## 角色 Agent

| Agent | 职责 | 主要阶段 |
|-------|------|---------|
| `architect` | 项目立项、全书/卷/章节规划（含每章语感模式分配、情绪波与接续设计、前3章即时爽感对标）、资料库维护 | 1-4,7,38,39,43,45 |
| `novelist` | 正文创作、文风保持（语感三模式执行）、反模板执行、前3章即时爽感铁律执行 | 5,38,39,43,45 |
| `editor` | 红线扫描、十维评分、反模板审计、连续内容审计、合理性审查（对话/文字/剧情/乱入）、文字能力审计（量化）、算法预审、即时爽感审计（前3章四问） | 6,43,45 |
| `reader` | 盲评（读感三问/毒点/合理性/前3章爽感）、完读率预估、拉新评估 | 6,45 |
| `proofreader` | 三校（逐字对校/本校互证/他校审订） | 6 |
| `fanqie-novel-team-lead` | 工作流编排、角色调度、争议仲裁 | 全流程 |

## 每本书适配流程

1. 在 `novel/` 下建立本书目录（推荐分离式结构；也支持集中式 `book-config.md`）
2. 走 7 阶段工作流（见 `workflow-stages.md`）
3. 每个阶段使用对应的能力模块文件 + Agent 角色
4. 脚本在阶段 6 质量检查前强制运行（`check_all` 13 项缺陷闸，全部退出码 0 才算通过）

### 推荐项目结构（长篇连载）

```text
novel/
├── premise.md              ← 一句话卖点 + 核心机制
├── world.md                ← 世界规则 + 势力关系
├── characters.md           ← 人物卡（全员）
├── outline.md              ← 卷纲
├── power-system.md         ← 力量体系 + 升级路线
├── foreshadowing.md        ← 伏笔台账
├── style-guide.md          ← 文风参数 + 样文 + 禁用表达
├── chapter-summaries.md    ← 每章摘要
└── chapters/
    ├── 001.md
    └── 002.md
```

> 对照：SKILL.md = 怎么写 / characters.md = 人物是谁 / outline.md = 写什么 / style-guide.md = 怎么表达 / chapter-summaries.md = 前文发生了什么。分离式比集中式（book-config.md）更适合几十万字的连载——每份文件更短、更聚焦，减少单次上下文压力。

---

> **演进说明**：早期版本以 `writing-craft.md` / `depth-engines.md` / `workshop-SKILL.md` / `chapter-guide.md` / `platform-strategy.md` / `preferences.md` / `proofreader.md` / `100读者画像.md` / `bible.template.md` 承载能力，现已由 `01-` ~ `42-` 编号模块 + `workflow-stages.md` 为主要参考。上述文件**仍被各模块与 Agent 引用为补充参考**（如 `platform-strategy.md` 为平台规则与签约后运营依据、`100读者画像.md` 为 reader 的 28 人画像库、`writing-craft.md` / `proofreader.md` 为编辑/校对细则）；`workshop-SKILL.md` 已删除（旧 workshop 体系存档；「模型分派协议」已迁入 `references/book-config.template.md` §〇，其余被引节均改指现代档案）；`team-lead.md`（references 版 15 行）已删除，主理人角色以 `agents/fanqie-novel-team-lead.md` 为准。引用时以新版编号模块优先；内容冲突以 `SKILL.md` 红线约定与 `book-config.md` 为准。
>
> **2026-08 优化批次**：① 量化红线口径收敛为唯一标准——省略号 6-15/章（模式 A 放宽 10-20）、比喻通用 ≤3（截图级放宽 4、HY/GPT ≤2）、对话占比硬线 25%-60%（前 3 章 ≥25%、全书均值参考 30-50%）、AI 腔四层分级（禁词=0 / 高频词 ≤3 / 警报词 ≤5 / 句式零容忍），以 SKILL.md 去 AI 腔表为唯一口径；② 门禁统一——check_all 11 项聚合（新增 `--tags` 追加标签一致性）、各档案「N 个脚本」硬编码计数全部改为引用 check_all；③ 五↔七阶段映射表入 SKILL.md，能力号错位（README 25-28、workflow-stages 08/19）与三校命名（逐字对校/本校互证/他校审订）统一；④ `novel/settings/book-config.md` 小节迁移对齐模板 §〇~§十九（v1.3.0 起），novelist 语感基线改为读 book-config §二（去书稿专属化）；⑤ 大文件拆分——`editor.md` 拆出 `editor-audit-annex.md`（终审/段审/评估），`anti-ai-flavor.md` 拆出 `anti-ai-flavor-models.md`（DS/HY 分支），日常路径上下文开销下降；⑥ 仓库卫生——新增 `.gitignore`，清理会话 cookie / `__pycache__` / 空目录，通用脚本示例中性化。
