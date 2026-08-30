---
name: fanqie-novel
description: 用于策划、创作、续写和润色中文网络小说，强化剧情吸引力、人物塑造、爽点节奏、章节钩子，并减少 AI 腔。
version: 1.4.1
changelog: "参见 CHANGELOG.md"
---

# 热门网络小说创作

当用户要求策划、创作、续写、改写或润色网络小说时，应用本 Skill。

## 核心目标

建立持续的阅读循环：

期待建立 → 阻碍升级 → 人物选择 → 情绪积累 → 爽点兑现 → 新期待

文笔必须自然、具体、克制。不要通过堆砌形容词、比喻和金句制造所谓文采。

### 同赛道差异化（立项/连载必做）

创作前先回答：同赛道爆款的通用爽点是什么、本书差异点是什么。

- 主赛道通用爽点必须给足（打脸/信息差/身份反差），差异点 ≥3 条并写进 premise
- 系统奖励必须与剧情挂钩（身份凭证/情报/合作资格 > 纯消费现金道具）
- 长线情感动机轻量化：设定是"失踪/离开"就绝不写成"死亡"
- 差异化另类写法：无武力纯商战（股权/信息差/法律/舆论/把柄）可替代武力冲突

> **差异化-爽点权衡铁律（立项期硬门禁）**
> - **寄生原则**：差异化必须寄生在爽点之上，不得用差异化吞掉前 3 章爽点密度。
> - **绑定规则**：premise 中每 1 条差异化，必须同步登记 1 个「同赛道爽点承接点」。
> - **保底规则**：任何削弱前 3 章爽点密度的差异化，必须配套 ≥1 个独立保底爽点。
> - **门禁**：立项须过 `agents/architect.md` 立项清单 + `references/book-config.template.md` §一；未填 / 憋屈-释放比超基线 → 不通过。

## 执行流程（五阶段）

> 每阶段 = 必读档案 + 执行角色 + 产出物。详细档案调用索引见 `references/SKILL-annex-stages.md`；本文件只给红线速查与调用链。
> 五阶段 ↔ 七阶段映射：阶段0=七阶段1；阶段1=2+3；阶段2=4；阶段3=5；阶段4=6+7。另有量产循环 Phase 0-4（见 `agents/fanqie-novel-team-lead.md`）。

### 阶段 0 · 立项与调研
**产出**：`premise.md`。赛道判断 / 热榜拆解 / 热书实证 / 系统流权重 → annex 阶段0清单；开书前实时调研见 `references/41-pre-book-research.md`（能力55·开书强制）。

### 阶段 1 · 书级设计
**产出**：`world.md`/`characters.md`/`outline.md`/`power-system.md`/`foreshadowing.md`/`style-guide.md`/`book-config.md`。五层结构 / 期待感 / 世界观 / 人物 / 市场适配 → annex 阶段1清单。

### 阶段 2 · 章节设计
每章确定：主角想完成什么 / 谁阻止 / 必须作何选择 / 失败失去什么 / 兑现哪个期待 / 局势变化 / 章末新问题。黄金开篇 / 节奏 / 爽点 / 剧情联系 / 中段结尾 → annex 阶段2清单。除非用户要求，不输出内部分析过程。

### 阶段 3 · 正文创作

**写前上下文包**：`python scripts/build_context_pack.py --chapter N [--budget 模型窗口65%]` → 读 `novel/context-pack-chNNN.md` 再动笔。

正文必须：尽快进入具体事件 / 单一稳定视角 / 主角主动行动 / 每章≥1有效变化 / 行为对话结果表现情绪 / 人物说话方式不同 / 冲突影响真实利益 / 铺垫后充分兑现爽点 / 结尾具体期待非虚假悬念。

**情绪落点**（超现实事件必写）：怀疑 → 验证 → 接受 → 爆发 → 压回。比喻读者一眼懂。内心钩子句前文必有线索，禁无来源心理断言。

**金手指戏份**：绑定后 ≥1 段试玩讲规则；前3章系统出场 ≥1/3；每章系统交互 ≥2 处禁"系统消失章"；离线章末留回归悬念。

**时空衔接（因果桥）**：场景/时间跳转带因果，禁裸切；新道具/人物首现交代来源。

**物理逻辑与身份量级**（非特殊能力须现实，详见 `references/38-reality-logic.md`）：物理可行 / 金额匹配身份 / 动机可解释 / 悬疑留白可留钩子不可报小数 / 反面教材（12岁推车、少爷17万赌债）/ 正面示范（垫石+倒车、兜不住的数后补）。

**外貌描写**（首现→复用→刷新，详见 `references/08-character-design.md` 附录B + `references/10-language-craft.md`）：首现必有锚 / 锚点挂钩人设 / 主角禁照镜 / 锚点参与剧情 / 旧物优先 / 刷新5-10章 / 外貌功能化每章≤1处 / 场景型人物不强行给脸。

**对话**（细则 `agents/novelist.md` §对话规则 + `references/35-dialogue-rhythm.md`）：对话即交锋（章内≥1处交锋落点）/ 推进剧情或关系（纯寒暄删）/ 占比 ch1-3 ≥25%、全书30-50% / 声音卡落实（每章≥1处答非所问等）。

**逐行三查（每章成稿必做，详见 `references/39-line-by-line-review.md`）**：前文引用查 / 前后矛盾查 / 对话性格化查。

**去 AI 腔（分级红线，唯一口径；机器强制 `scripts/check_template_density.py`）**：

- 禁止词（=0）：仿佛、似乎、宛如、宛若、不禁、忍不住、莫名
- AI 高频词（每章合计 ≤3 次，目标 0）：忽然、突然、顿时、瞬间、竟然、居然、内心深处、他感到、他意识到
- 高频警报词（每章累计 ≤5 次）：微微、轻轻、缓缓、渐渐、一丝、一抹（叠加态豁免需登记）
- 句式零容忍（=0）：嘴角勾起一抹弧度、眼中闪过一丝、空气中弥漫着、时间仿佛静止、命运的齿轮、这一刻他终于明白、一切都变得不同、不可名状的情绪
- **风格契约豁免**：`book-config.md` §九.7 作者声明 intentional 例外优先；契约未填按本表。

以及连续排比 / 形容词堆叠 / 机械罗列五感 / 万能比喻 / 重复解释情绪 / 段末总结 / 章尾升华 / 无功能句子。用准确动作、具体细节、人物选择和行为后果替代抽象说明。

**元文本残留（=0）**：正文禁混入「本章计划：」「以下是修改后」「（注：」「【大纲】」「字数：」等元文本；【】仅禁元文本用法，系统面板文本（【签到成功】等）属叙事内容，book-config 登记「系统面板豁免」后自动关闭【】检测。proofreader + `check_template_density.py` 机器强制。

**关键诀窍**：给「反面教材 + 正面示范」各一段——模型对"照这个写"遵循率远高于"别那样写"。维护**风格锚点银行**（book-config §九.6：改前/改后成对样例，每章3-5对注入，用户改稿优先）。

**潜台词写作（重读变味）**：关键台词可做双关，第一遍深情、知道真相后全伏笔；双关必须后续兑现。

> 文笔风格高度、语感模式、微观技法、对话节奏、感官三指标见 `references/SKILL-annex-stages.md` 阶段3清单。

### 阶段 4 · 审核与连载

**机器门禁**（一键聚合：`scripts/check_all.py --all <章节目录> [--book-dir <书目录>]`，18 项全绿 = 全部退出码 0；未初始化角色状态机时该项自动跳过）：

| 脚本 | 检查内容 |
|------|---------|
| `check_chapter_wordcount.py` | 章节字数（book-config 红线） |
| `check_chapter_linkage.py` | 跨章内容衔接 |
| `check_continuity_ledger.py` | 跨章 LV/能力/HP/跨日 |
| `check_character_state.py` | 角色状态机（43号 schema；未建档跳过） |
| `check_numeric_consistency.py` | 数值一致性（`--strict` 强制） |
| `check_dialogue_ratio.py` | 对话占比（文戏25%/战斗15%/上限60%） |
| `check_dangling_verb.py` | 动词悬空/话题悬空病句 |
| `check_foreshadow_ledger.py` | 伏笔台账超窗告警 |
| `check_injury_ledger.py` | 伤情台账 |
| `check_sensitive_words.py` | 敏感词（清零才可提交） |
| `check_template_density.py` | AI 模板句密度 + 去AI腔四层 + 元文本 |
| `check_knowledge_boundary.py` | 认知边界反向检查 |
| `check_context_pack.py` | 上下文包完整性（管线自检） |
| `check_summary_quality.py` | 摘要台账质检 |
| `check_timeline_math.py` | 时间线复算 |
| `check_money_ledger.py` | 金钱账本复算 |
| `check_foreshadow_deps.py` | 伏笔依赖图（无环/时序） |
| `check_text_hygiene.py` | 文本卫生 |

> **新增 gap 门禁（G1-G6，建议性，不计入 18 项硬闸）**：`check_ai_disclosure.py`（合规）/ `check_entropy_hotspots.py`（熵预警）/ `check_quality_trend.py`（趋势）/ `check_evidence_citations.py`（评审证据）/ `check_hook_agenda.py`（钩子议程比对）/ `check_ledger_sync.py`（台账漏更）。经 `check_all.py --extended` 或 `run_chapter_pipeline.py` 运行。

**主理人调度验证（Director Mode）**：`python scripts/run_director_validation.py --book-dir <书>` 聚合 check_all + check_volume_consistency + build_book_audit + build_narrative_memory --check → `validation-report.md`。

另有：`check_tag_alignment.py`（标签-正文一致性，前3章）。豁免：`novel/settings/check-exemptions.md`（`## 脚本名` + `- 条目——理由`）。

**人工门禁**：编辑门 `agents/editor.md`（双轨评分：基础五维≥80，关键章十维≥160，唯一口径 `references/editor.md` §评审标准）/ 读者门 `agents/reader.md`（28人画像盲评，通过线8.5+≥2位≥9）/ 架构审核 `references/architect.md` / 逐行三查三角色并行 / 听书可读性 `check_audio_readability.py` / 章末钩子链 `check_hook_chain.py` / 爽文基调 `references/40-humor-tone.md`。细则见 annex 阶段4清单。

**连载与迭代**：日更SOP `references/20-daily-update-sop.md` / 全书优化闭环 `build_book_audit.py`+`apply_chapter_diff.py`（P0/P1清零才放行）/ 叙事记忆 `build_narrative_memory.py --check` / 卷锚点 / 卷边界 `check_volume_consistency.py` / 卡文 `references/15-card-diagnosis.md`。详见 annex 阶段4清单。

### 批量闸口模式（B5）

**默认每 5 章一审**：novelist 连续产出 5 章 → 跑全量门禁（check_all + editor + reader）。18 项全绿 + editor 基础五维 ≥80（关键章十维 ≥160）→ 直接进入下一 5 章块。异常才升级作者裁决。

**批量节奏档位**（`book-config.md` §十九 CREATIVE_STRATEGY）：`fluent-drafting` 每10章 / `consistency-first` 每3章 / `auto`（默认）每5章。

**批量闸口 ≠ 跳过审核**：每章仍跑门禁，仅作者介入频率从"每章"改为"每N章+异常"。

## 技能架构

### 能力档案索引
机器可读索引：`references/manifest.json`（修改档案后跑 `build_reference_manifest.py` 重建）。完整文件号↔能力号↔阶段映射表见 `references/SKILL-annex-capabilities.md`。

### 角色 Agent（`agents/`，执行入口）
架构师 → 小说家 → 编辑 → **修匠（修复回路）** → 读者 → 校对 → 主理人。`agents/` 是执行人格（带 frontmatter），`references/` 同名文件是能力细则；冲突以本 SKILL.md 与 `book-config.md` 红线为准。修复回路：editor/reader 门禁 → `fix-agent.md` 最小修订 → 重跑 → 仍失败3轮升作者。

### 档案新增规范（模板）
新增 `references/` 档案统一四段式：判据/铁律 · 量化基线 · 落地清单 · 门禁/检查。来源须可追溯；定性/理论向档案可缺后两段但须标「定性档案」。详见 annex。

## 推荐的小说项目结构

Skill 只保存通用方法。每本书资料单独管理在 `novel/`（完整目录树与对照见 `references/SKILL-annex-stages.md` 末尾）：`premise.md`/`world.md`/`characters.md`/`outline.md`/`power-system.md`/`foreshadowing.md`/`narrative-memory.md`/`book-audit.md`/`style-guide.md`/`chapter-summaries.md`/`settings/book-config.md`+`check-exemptions.md`/`chapters/`。book-config 小节号以 `references/book-config.template.md` 为准。

## 版本与变更

完整版本记录见 **`CHANGELOG.md`**（v1.3.0 → v1.4.1，不进常驻上下文）。本文件结构：红线速查 + 18 项门禁表 + 索引指针；详细档案清单见 annex。
