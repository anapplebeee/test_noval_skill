# SKILL 附录 · 能力档案索引与架构关系（迁出常驻上下文）

> 本文件承载 SKILL.md「技能架构」节的完整能力档案索引表、专项档案、主档案/补充档案关系、
> 角色 Agent 与档案新增规范模板。机器可读索引仍以 `references/manifest.json` 为准
> （修改档案后跑 `build_reference_manifest.py` 重建）。

---

## 能力档案索引（`references/`，文件号 ↔ 能力号 ↔ 调用阶段）

> 机器可读索引：`references/manifest.json`（file/capability/stages/title/行数/字节/是否定性档案/主档案引用）；修改档案或能力表后运行 `python scripts/build_reference_manifest.py` 重建。
> # 输出写入 references/manifest.json，提交前必须跑一次

> 案例口径：档案中的 `chXX`、陆渊、灰雾、苏晚宁等均为历史书稿技术案例（索引见 `references/90-legacy-casebook.md`），不得当作当前书设定。

| 文件 | 能力 | 主题 | 调用阶段 |
|------|------|------|---------|
| `references/01-story-design.md` | 1 | 题材定位与卖点设计 | 0 |
| ~~`references/37-golden-chain.md`~~ | ~~2~~ | ~~黄金开篇~~ | ~~已停用→51~~ |
| `references/03-plot-structure.md` | 3 | 长篇剧情规划（五层结构 + 长系列弧） | 1 |
| `references/04-expectation-management.md` | 4 | 期待感管理（钩子网 + 章末 8 型钩子） | 1/2 |
| `references/05-payoff-curve.md` | 5 | 爽点与情绪曲线（12 种类型） | 2 |
| `references/06-chapter-rhythm.md` | 6 | 章节节奏（变化类型 + 水章红线） | 2/3 |
| `references/08-character-design.md` | 8-11 | 人物塑造系统（主角/配角/反派/群像 + 附录 B 热书五铁律） | 1/3 |
| `references/08-world-system.md` | 12-14 | 世界观与升级体系 | 1 |
| `references/09-continuity-tracking.md` | 15-16 | 设定连续性与章节摘要（台账 + 五链 §六） | 3/4 |
| `references/10-language-craft.md` | 18-20 | 语言/去 AI 味/可读性（病句拦截 + 认知一致性） | 3 |
| `references/11-market-fit.md` | 21-22 | 市场适配（书名/简介/标签 + 反馈诊断） | 1/4 |
| `references/15-card-diagnosis.md` | 17 | 卡文诊断（八种原因） | 4 |
| `references/13-audio-readability.md` | 23 | 配音可读性（八项检查 + 听书专项） | 3/4 |
| `references/14-hot-rank-dissection.md` | 24 | 热榜拆解报告（立项固定产出物） | 0 |
| `references/26-category-craft.md` | ~~29~~ | ~~爆款赛道模板库~~ | ~~已停用→40~~ |
| `references/16-girls-channel-craft.md` | 30 | 女频情感流创作 | 1 |
| `references/45-creative-routing-and-guardrails.md` | 58 | 创作路由与护栏（意图/Profile/HARD·WARN/审美保护/作者终裁） | 0-4 |
| `references/17-audio-first-writing.md` | 31 | 听书优先创作（创作侧五准则） | 3 |
| `references/18-data-ledger.md` | 32 | 运营数据台账 | 4 |
| `references/19-model-ai-flavors.md` | 33 | 模型专属 AI 腔速查 + 换模型流程 | 3/4 |
| `references/20-daily-update-sop.md` | 34 | 连载日更轻量 SOP | 4 |
| `references/21-jiangnan-craft.md` | 35 | 名家文笔学习：江南（五把刀） | 3 |
| `references/22-fanqie-hit-analysis.md` | 36 | 男频热书拆解（六引擎 + 标题公式 + 长系列弧） | 0 |
| `references/23-girls-hit-analysis.md` | 37 | 女频热榜实证（章名公式/三连拍/简介五件套） | 0 |
| `references/24-voice-craft.md` | 38 | 热书语感实证（三模式量化基线） | 0/3 |
| `references/25-micro-craft.md` | 39 | 五维微观技法（语言/外貌/对话/接续/情绪波） | 0/3 |
| `references/26-category-craft.md` | 40 | 分类写作模板卡（14 模块六维 + 附录 D 八赛道模板） | 0 |
| `references/27-context-and-relations.md` | 41 | 上下文与人物关系工程 | 0/3 |
| `references/28-timeline-and-pacing.md` | 42 | 时间线与节奏工程 | 1/3 |
| `references/29-weak-vs-hit-audit.md` | 43 | 不合格稿 vs 热门稿全维审计（40 条规则） | 4 |
| `references/30-iteration-metrics.md` | 44 | 迭代指标档案（11 轮 49 条，33-38 的母档案） | 4 |
| `references/31-weak-vs-hit-audit-v2.md` | 45 | 本书 vs 同类型热书差距审计（七维清单） | 0/4 |
| `references/32-system-weight-and-plot-core.md` | 46 | 系统权重与剧情规划（词频基线） | 0/2 |
| `references/33-plot-coherence.md` | 47 | 剧情联系四铁律（时间锚/金手指单一/账本/行为一致） | 2/3 |
| ~~`references/08-character-design.md`~~ | ~~48~~ | ~~人物塑造五铁律~~ | ~~已停用→8-11~~ |
| `references/35-dialogue-rhythm.md` | 49 | 对话节奏四指标（省略号/破折号/占比/话轮） | 3 |
| `references/36-wordcraft-sensory.md` | 50 | 文笔感官三指标（生理词/AI 词/句长） | 3 |
| `references/37-golden-chain.md` | 51 | 开篇五章黄金链总纲（章名/兑现/双悬念/打脸 + 附录 A 开篇硬约束/五维卡） | 2/3/4 |
| `references/38-reality-logic.md` | 52 | 物理逻辑与身份量级（非特殊能力剧情符合现实/金额匹配身份） | 3/4 |
| `references/39-line-by-line-review.md` | 53 | 逐行三查（前文引用/前后矛盾/对话性格化） | 3/4 |
| `references/40-humor-tone.md` | 54 | 爽文基调与幽默感（四式+红线+热梗化用规则，用户定调） | 3 |
| `references/41-pre-book-research.md` | 55 | 开书前调研与热梗库（实时联网调研 SOP/四维学习卡/热梗采集入库五问，开书强制） | 0 |
| `references/42-mid-end-craft.md` | 56 | 三段结构实证（49 本×前/中/后 25 章：中段四驱动+钩子对冲+信息管理，结尾卷末收束十手法+三段大纲骨架，写中段/结尾必查） | 2/3 |
| `references/43-character-state-machine.md` | 57 | 角色状态机（运行态 JSON/身体/情绪/目标/关系/秘密，与人物卡分离，每章 diff） | 3/4/7 |
| `references/44-book-optimization.md` | 58 | 全书优化闭环（诊断→工单→最小 diff 修订→回归；build_book_audit + apply_chapter_diff） | 4 |

> 说明：
> - 未启用：能力 7
> - 已停用：能力 2→51、29→40、48→8-11、15→26附录D
> - 活跃：能力 1-6、8-14、17-58（文件 25-28 仍在活跃引用中，非停用）
> 原 07/12 两处错位（07=能力 8-11+48，12=能力 17）已于 2026-08-20 归一：文件 07→08、12→17，文件号与能力号一致（文件 08 ↔ 能力 8-11+48、文件 17 ↔ 能力 17）。文件 16-38 ↔ 能力 30-52、文件 39-41 ↔ 能力 53-55、文件 42 ↔ 能力 56 严格一一对应。能力 47-52（文件 33-38）是能力 44（30 号）之后按维度拆分的细化档案：30 号=总判据库，33-38=分维度工程化，判据重叠属继承关系（各档案已显式引用 30 号口径）；唯一注意「打脸三拍」双口径——30 号=打脸事件内部三拍（质疑→证明→认可），37 号=章内节奏三拍（铺垫→反转→打脸），按场景取用。

---

## 专项档案（非编号，按主题调用）

| 档案 | 用途 |
|------|------|
| `references/anti-ai-flavor.md` | 去 AI 味**红线主档案**（通用层最全）；模型专属分支（DS/HY）见 `references/anti-ai-flavor-models.md`；`references/writing-craft.md` §七为其深度润色补充，`references/10-language-craft.md` 负责语言/病句层 |
| `references/writing-craft.md` | 写作技法总库（对话/人物/结构/句式库/章首引子/悬念编排） |
| `references/platform-strategy.md` | 平台规则与签约后运营（提交评估自检/四层漏斗） |
| `references/100读者画像.md` | reader 的 28 人画像库（001-028，以实际编号为准）+ 模拟指令 |
| `references/workflow-stages.md` | 7 阶段全流程编排（与本文五阶段对应） |
| `references/book-config.template.md` / `references/bible.template.md` | 全书配置模板 / 已生效设定唯一来源模板 |
| `references/depth-engines.md` / `references/chapter-guide.md` / `references/preferences.md` | 深度写作引擎 / 章节指南 / 偏好（补充参考） |
| `references/architect.md` / `references/novelist.md` / `references/editor.md` / `references/reader.md` / `references/proofreader.md` | 同名角色的**能力细则**（执行人格在 `agents/`；编辑门终审/预审附录见 `references/editor-audit-annex.md`） |
| `references/90-legacy-casebook.md` | 旧书案例总索引：档案中的 chXX/陆渊/灰雾等均为历史技术案例，新书状态只以 `novel/` 与 book-config 为准 |

---

## 主档案 / 补充档案关系（防口径漂移）

| 主题 | 主档案 | 补充/分支 | 关系 |
|------|--------|----------|------|
| 去 AI 味 | `anti-ai-flavor.md` | `anti-ai-flavor-models.md`（DS/HY 分支）、`10-language-craft.md`（语言/病句层）、`writing-craft.md` §七（深度润色） | 冲突以 SKILL.md 四层表为准 |
| 听书 | `13-audio-readability.md`（审查侧八项） | `17-audio-first-writing.md`（创作侧五准则） | 写作看 17，校对看 13 |
| 弱稿审计 | `29-weak-vs-hit-audit.md`（40 条判据） | `30-iteration-metrics.md`（11 轮 49 条细则）、`31-weak-vs-hit-audit-v2.md`（本书 vs 同类型七维） | 29 是总库，30/31 是分场景落地 |
| 角色细则 | `agents/*.md`（执行人格） | `references/architect.md` / `novelist.md` / `editor.md` / `reader.md` / `proofreader.md`（能力细则）；`agents/fix-agent.md`（修复回路角色，无 references/ 对应细则） | 执行以 agents 为准，细则查 references；`editor-audit-annex.md` 是 editor 终审/段审/评估附录 |

---

## 角色 Agent（`agents/`，执行入口）

架构师（规划）→ 小说家（创作）→ 编辑（评审）→ **修匠（修复回路·AI腔最小修订）** → 读者（盲评）→ 校对（发布前）→ 主理人（编排调度/双门流转）。

`agents/` 与 `references/` 同名文件关系：`agents/` 版是**执行人格**（带 frontmatter，供工作流直接调用），`references/` 版是**能力细则**（规模可大于人格版）。执行时以 `agents/` 版为准，细则查阅 `references/` 同名文件；两者冲突时以本 SKILL.md 与 `book-config.md` 的红线约定为准。

> **修复回路**：editor 门/reader 门禁 → 自动触发 `fix-agent.md`（修匠）做保声音最小修订 → 重跑门禁 → 仍失败 3 轮则升级至作者决策。详见「批量闸口模式」与 `agents/fix-agent.md`。

---

## 档案新增规范（模板）

新增 `references/` 档案统一四段式：

1. **判据/铁律**：核心红线，每条可执行、可核验
2. **量化基线**：数据来源（语料书目 × 章数）或经验基准，写明统计口径
3. **落地清单**：章节级应用步骤（每步可勾选）
4. **门禁/检查**：对应脚本或人工检查环节，写明接入点

来源标注必须可追溯（热书实证写清样本；无实证标注"经验基准"），与既有档案重叠时显式引用既有档案并标"主档案/补充"关系。

**豁免规则**：定性/理论向档案（设计、诊断、技法类，无实测数据）可缺「量化基线」与「门禁」两段，但须在文档头 `>` 引用块标注「定性档案」——设计类（01/03/04/05/07/08/12/21/22/23）与技法类（10/25/26/27）属此类；缺段不得用于量化口径引用。
