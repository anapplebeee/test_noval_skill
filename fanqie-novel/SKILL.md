---
name: fanqie-novel
description: 策划、创作、续写与润色中文商业网文（番茄向连载），含热书拆解、去 AI 腔、章节门禁与连载台账。Use when the user asks to 写小说／续写章节／改稿润色／拆解热书／搭建书稿设定，or mentions 番茄、网文、爽点、追读、AI 腔。Do not use for 非虚构写作、翻译、代码或通用文案任务。
---

# 番茄向网文创作

## 何时用 / 何时不用

**用**：立项选型、书级设计、单章创作与续写、局部润色、只读审稿、热书拆解、去 AI 腔。
**不用**：非虚构/公文/纯翻译/代码/通用文案；与创作无关的目录整理。

写入边界：

| 任务 | 允许改 | 禁止 |
|------|--------|------|
| 局部润色 | 措辞、句式、去 AI 腔 | 改情节/人设/关系/台账 |
| 只读审稿 | 无（只出诊断） | 改正文 |
| 续写 | 本章正文 + 经确认的台账 | 未确认的设定变更 |

## 前置条件

- Python 3.9+；`scripts/check_*.py` 零第三方依赖。`edge-tts` / `mutagen` 仅 `check_tts_readability.py` 需要，缺失时跳过该步。
- 每本书的工作区在 `novel/`（或 `--book-dir` 指定）：`chapters/`、`settings/book-config.md`、`chapter-summaries.md` 等，见「推荐的小说项目结构」。
- 热书语料**不随 skill 目录分发**，外置在 `X:/doc/fanqie-novel-corpus/fanqie-hot`（约 62 MB）；用环境变量 `FANQIE_HOT_DIR` 或 `--hot-dir` 指向该目录。语料缺失时仅影响拆解/范文类脚本，创作与门禁照常（不得凭记忆编造热书数据）。
- 所有脚本以 `python scripts/<name>.py --help` 自查用法；退出码约定：`0` 通过，`1` 未通过/发现问题，`2` 用法或路径错误，`3` 未检查（台账/状态文件缺失，check_all 记为 `[SKIP]`）。

## 意图路由（先识别，再加载）

| 意图 | 加载 | 副作用 |
|------|------|--------|
| 灵感/立项 | 01 + 11 + **46 题材包** + 26 + 41 | 不建全量台账 |
| 新书设计 | 阶段1 + book-config 骨架 | 可建 novel/ |
| 写单章/续写 | context-pack + novelist | 台账更新须确认 |
| 局部润色 | 语言档案 + 风格锚点 | **不改情节/关系/台账** |
| 只读审稿 | editor 诊断 + 对应 check | 不改正文 |
| 连载全流程 | 全角色链 + 门禁 | 受控写入 |
| 结构同构/仿架构 | **50 结构模板 + 51 曲线 + 52 语言参数 + 53 功能族** + `structure_rules` + `derive_slots` + `build_derived_outline` + 两个 measure 脚本 | 新建 `_structure_profile/` 与 `_validation_struct/`，不覆盖既有书 |

细则与 Profile 五维见 `references/45-creative-routing-and-guardrails.md`。简单润色/审稿禁止自动加载立项、全书调研与台账提交。

**加载纪律（防臃肿）**：每章创作只强制读「context-pack + `agents/novelist.md` 工作卡 + book-config 切片」。其余 references **按需**打开（写卡壳/去AI味/中段/装置等触发才读）；禁止一次灌入 20+ 档案。novelist 深度细则在 `references/novelist.md` 附录。

## 规则优先级（冲突时从上到下）

1. 安全 / 法律 / 平台明确禁限
2. 用户本轮明确要求
3. book-config 作品契约与受保护资产
4. 连续性 / 世界规则 / 事实完整
5. 本任务的核心阅读承诺（Profile）
6. 题材/场景启发式
7. 语料统计与通用建议

**HARD**：仅安全、用户指令、作品契约、连续性/事实、元文本/编造数据，以及门禁 [19] 的正文质量项（对话占比低于书配置下限、三要素卡缺失、章末无钩子）。
**WARN**：词频、比喻预算、钩子数、段长句长等诊断信号默认不阻断；但 `check_chapter_quality.py` 已把「对话/句长/段长/连叙/钩子/套路句/重复句式」写成**阻断式**，见 `references/48-style-quality-spec.md`。风格口径冲突时以 48 号文件为准。
正样本反测：纯风格 HARD 对热书误拒必须为 0。

**作者终裁权**：模拟读者 = synthetic 风险面板，禁止伪精确完读率/均订/排名；审美取舍以作者/用户为准；允许「保持原文更好」。

## 核心目标

建立持续的阅读循环（按 CORE_PROMISE 可压缩/变奏）：

期待建立 → 摩擦升级 → 人物选择 → 情绪积累 → 兑现 → 新期待

文笔必须自然、具体、克制。不要通过堆砌形容词、比喻和金句制造所谓文采。

### 题材 Profile（立项必填）

`GENRE_PACK`（必填，七选一：`urban-growth` / `romance` / `mystery` / `fantasy` / `historical` / `scifi` / `infinite`，可加一个副包）
· `CORE_PROMISE`（成长/关系/谜题/氛围/群像）· `RELATION_WEIGHT` · `POV_MODE` · `PACING_TONE` · `DEVICE`

- 题材包定义见 `references/46-genre-packs.md`；**未填 `GENRE_PACK` 视为配置不合格，阶段 1 不得进入章节设计**。
- 用户未指定题材时**直接阻断**（不得默认任何题材）：必须让用户显式选择 `urban-growth` / `romance` / `mystery` / `fantasy` / `historical` / `scifi` / `infinite` 之一，写入 `book-config` 的 `GENRE_PACK`；缺该项时正文质量门禁 [19] 直接 FAIL，立项阶段不得进入章节设计。
- 其余 Profile 未填缺省：`growth + subplot + single + punch + none`（`DEVICE` 不再默认 `system`，避免把无装置题材写成系统流）。
- 钩子型、对话密度、装置戏、章名公式按**主题材包**走；安静独处、无对白、无 CP、无系统均为合法形态。
- 对话占比下限、章末钩子类型、兑现点定义以主包为准（`46-genre-packs.md` 第三、四节）。

### 同赛道差异化（立项/连载必做）

创作前先回答：同赛道爆款的通用爽点是什么、本书差异点是什么。

- 主赛道通用兑现必须给足，差异点 ≥3 条并写进 premise
- 装置（系统/异能等）奖励必须与剧情挂钩（身份凭证/情报/合作资格 > 纯消费现金道具）
- 长线情感动机轻量化：设定是"失踪/离开"就绝不写成"死亡"
- 差异化另类写法：无武力纯商战（股权/信息差/法律/舆论/把柄）可替代武力冲突

> **差异化-兑现权衡铁律（立项期）**
> - **寄生原则**：差异化必须寄生在核心兑现之上，不得吞掉前 3 章满足密度。
> - **绑定规则**：每 1 条差异化，同步登记 1 个「同赛道兑现承接点」。
> - **保底规则**：削弱前 3 章密度的差异化，须配套 ≥1 独立保底兑现。
> - **门禁**：立项过 architect 清单 + book-config §一/§二一；未填按缺省并标注。

## 执行流程（五阶段）

> 每阶段 = 必读档案 + 执行角色 + 产出物。详细档案调用索引见 `references/SKILL-annex-stages.md`；本文件只给红线速查与调用链。
> 五阶段 ↔ 七阶段映射：阶段0=七阶段1；阶段1=2+3；阶段2=4；阶段3=5；阶段4=6+7。另有量产循环 Phase 0-4（见 `agents/fanqie-novel-team-lead.md`）。

### 阶段 0 · 立项与调研
**产出**：`premise.md`。赛道判断 / 热榜拆解 / 热书实证 / 系统流权重 → annex 阶段0清单；开书前实时调研见 `references/41-pre-book-research.md`（能力55·开书强制）。

### 阶段 1 · 书级设计
**产出**：`world.md`/`characters.md`/`outline.md`/`power-system.md`/`foreshadowing.md`/`style-guide.md`/`book-config.md`/`chapter-summaries.md`（6 列表头固定：`章 | 出场人物 | 关键事件 | 兑现点 | 新钩子 | 登记日期`；列名漂移会让门禁 [13] 判 FAIL）。五层结构 / 期待感 / 世界观 / 人物 / 市场适配 → annex 阶段1清单。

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

**对话**（细则 `agents/novelist.md` §对话规则 + `references/35-dialogue-rhythm.md` + 45 号§六）：对话即行动（目标/策略/后果）/ 推进剧情或关系（纯寒暄删）/ 占比数字为 WARN 参照（ch1-3 常见 25%+，全书约 30-50%，**按 Profile 与场景可低**；无对白独处章合法）/ 声音卡落实。禁止为凑占比硬补对白。

**逐行三查（每章成稿必做，详见 `references/39-line-by-line-review.md`）**：前文引用查 / 前后矛盾查 / 对话性格化查。

**去 AI 腔（分级红线，唯一口径；机器强制 `scripts/check_template_density.py`）**：

- 禁止词（=0）：仿佛、似乎、宛如、宛若、不禁、忍不住、莫名
- AI 高频词（每章合计 ≤3 次，目标 0）：忽然、突然、顿时、瞬间、竟然、居然、内心深处、他感到、他意识到
- 高频警报词（每章累计 ≤5 次）：微微、轻轻、缓缓、渐渐、一丝、一抹（叠加态豁免需登记）
- 句式零容忍（=0）：嘴角勾起一抹弧度、眼中闪过一丝、空气中弥漫着、时间仿佛静止、命运的齿轮、这一刻他终于明白、一切都变得不同、不可名状的情绪
- **风格契约豁免**：`book-config.md` §九.7 作者声明 intentional 例外优先；契约未填按本表。

以及连续排比 / 形容词堆叠 / 机械罗列五感 / 万能比喻 / 重复解释情绪 / 段末总结 / 章尾升华 / 无功能句子。用准确动作、具体细节、人物选择和行为后果替代抽象说明。

**写作手法硬约束（第十二轮 · 可检查，few-shot 见 `references/47-few-shot-original.md` §第十二轮增量）**：

1. 开场 150 字内出现 1 个「不该出现的具体物件或声音」；环境压进一句，不铺排。
2. 关键解释必须晚于禁令至少 1 章；每章新增可复述硬信息 ≤2 条。
3. 每处痛感/情绪必须写成「对下一个动作的限制」，禁用"热度透进去""心里发紧"式命名。
4. 每段环境描写至少含 1 个数字或可数痕迹（温度、次数、水痕、划痕）。
5. 段末禁用「他想 / 他明白 / 他决定 / 他意识到」；段尾停在未处理的物件状态上。
6. 对白每轮必须改变听者判断（删掉任意一轮剧情要出现缺口）；每章至少 1 处「说错 / 说漏」制造信息位移。
7. 章末钩子必须是「新事实」（不是新计划），并附一个近期时间压力；宣言 ≤20 字且含代价或对手。
8. 每章至少 1 次「具体损失 → 具体补偿」，1 处「动作中断 ≥1 句」的情绪落点。

**文本层评分口径（第十二轮变更）**：`48-style-quality-spec.md` §5.1 的 rubric 已由 11 维缩为 5 维
（段长 / 三要素卡 / 套路句 / 句式重复 / 转折密度）。对话占比、句长、连叙密度、章末钩子、
钩子类型、比喻密度经判别力测试判为无判别力，**退出评分，只保留硬闸**；不得再按旧 11 维口径
给分或解释历史分数。

**元文本残留（=0）**：正文禁混入「本章计划：」「以下是修改后」「（注：」「【大纲】」「字数：」等元文本；【】仅禁元文本用法，系统面板文本（【签到成功】等）属叙事内容，book-config 登记「系统面板豁免」后自动关闭【】检测。proofreader + `check_template_density.py` 机器强制。

**关键诀窍**：给「反面教材 + 正面示范」各一段——模型对"照这个写"遵循率远高于"别那样写"。维护**风格锚点银行**（book-config §九.6：改前/改后成对样例，每章3-5对注入，用户改稿优先）。

**潜台词写作（重读变味）**：关键台词可做双关，第一遍深情、知道真相后全伏笔；双关必须后续兑现。

> 文笔风格高度、语感模式、微观技法、对话节奏、感官三指标见 `references/SKILL-annex-stages.md` 阶段3清单。

### 阶段 4 · 审核与连载

**机器门禁**：`python scripts/check_all.py --all <章节目录> --book-dir <书目录> --config <书>/settings/book-config.md`，19 项全部退出码 0 = 全绿。非默认工作区（书目录 ≠ `novel/`）必须同时传 `--book-dir` 与 `--config`；只传 `--config` 时账本类门禁仍会去探 `novel/`，出现「假绿」。
**未检查项**：台账缺失时相关门禁返回退出码 3，check_all 默认按 FAIL 处理（`--strict-ledgers` 已设为默认）；逃生开关 `--no-strict-ledgers` 可降级为 `[SKIP] 未检查`，此时结论会写明「不能视为全绿」。
**正文质量硬闸 [19]**：`check_chapter_quality.py` 阻断对话占比越界、平均句长/段长超限、连续叙述过长、章末无落点（平收）或钩子类型不在目标集合、比喻密度越界、套路句超限、段首/句尾重复、三要素卡缺失；**阈值按 `dialogue-driven` / `narrative-driven` / `mixed` 分型从目标书逐章实测推导**（P10–P90 / P90 / P90×1.2），书配置只能收紧不能放宽；口径见 `references/48-style-quality-spec.md`、`references/52-style-profile.md`。逐项清单与 `--extended` 建议性检查（G3-G6，不计入硬闸）见 `references/SKILL-annex-gates.md`（门禁失败需定位具体项、或新增门禁时才加载该文件）。

**主理人调度验证（Director Mode）**：`python scripts/run_director_validation.py --book-dir <书>` 聚合 check_all + check_volume_consistency + build_book_audit + build_narrative_memory --check → `validation-report.md`。

**人工门禁**：编辑门 `agents/editor.md`（双轨评分：基础五维≥80，关键章十维≥160，唯一口径 `references/editor.md` §评审标准）/ 读者门 `agents/reader.md`（**synthetic 合成对抗面板**，非真实 N；通过线参考 8.5）/ 架构审核 `references/architect.md` / 逐行三查 / 听书可读性 / 章末钩子链（钩子数按 Profile，非全书硬双钩）/ 审美保护闸 + 作者终裁 `references/45-creative-routing-and-guardrails.md`。reader FAIL 不得被 editor 一句覆盖；override 须用户授权。

**连载与迭代**：日更 SOP `references/20-daily-update-sop.md` / 全书优化闭环 `build_book_audit.py` + `apply_chapter_diff.py`（P0/P1 清零才放行）/ 叙事记忆 `build_narrative_memory.py --check` / 卷边界 `check_volume_consistency.py` / 卡文 `references/15-card-diagnosis.md`。

### 批量闸口模式（B5）

**默认每 5 章一审**：novelist 连续产出 5 章 → 跑全量门禁（check_all + editor + reader）。19 项全绿 + editor 基础五维 ≥80（关键章十维 ≥160）→ 直接进入下一 5 章块。异常才升级作者裁决。

**批量节奏档位**（`book-config.md` §十九 CREATIVE_STRATEGY）：`fluent-drafting` 每10章 / `consistency-first` 每3章 / `auto`（默认）每5章。批量闸口 ≠ 跳过审核：每章仍跑门禁，仅作者介入频率改为"每N章+异常"。

## 结构同构模式（Structure Clone）

当用户要求"锁一本热书 → 拆结构 → 写同构新作"时，走以下六步，**不与上面的五阶段混用**：五阶段保证单章质量，本模式保证全书骨架相似。

1. **结构档案**：只锁一本目标书（题材匹配 > 标题功能密度 > 正文可得性），产出 `_structure_profile/<简写>.md`：分卷/分章、每章 `功能|族|节拍|钩子|强度|信息差`、关系网、升级曲线、语言参数。口径见 `references/50-structure-template.md`、`53-function-families.md`、`51-arc-model.md`、`52-style-profile.md`。
   - **先归纳功能族**：跑 `python scripts/derive_slots.py --book-dir <原书目录> --chapters 3 --out <档案目录>/slots.json`，得到族标签 + 置信度 + 归因理由 + 族配比；资料不足时按 `53` 第四节降级并标 `needs_review`。禁止手填 30 个题材专属槽位。可逐层加输入：`--synopsis <公开简介>`（标题+简介）、`--sample-dir <前N章样本>`（三层）；写完首章后 `--feedback <自写章节目录> --fixed <已写章号:族> --sequence-prior` 做迭代校准（回喂只能用自写正文，禁止用原书正文中途校准）。报告须按 `layers` 分列"仅标题 / +简介 / +样本"的分数，不得混算平均。
   - **先定分型**：跑 `python scripts/style_profiles.py --build <原书目录> --profile dialogue-driven|narrative-driven --book <书名> --out references/style-profiles/<profile>.json`，得到逐章实测阈值与钩子分布；分型判定见 `52` 第一节。禁止手填阈值。
   - **语言目标区间进卡**：句长 / 段长 / 比喻密度 / 钩子类型分布四项必须写进 `style-card.md`，作为生成期显式约束。
2. **风格提取卡**：动笔前必须先产出 `settings/style-card.md`，从 2–3 部同题材热作提炼 6–8 条结构与语言模式（≥4 条带数字），作为本次写作的显式约束。模板与判定见 `references/49-style-analysis.md`；未产出卡片不得进入第 4 步。
3. **逐章映射表**：新书 `outline.md` 表头固定 `章 | 卷 | 功能 | 族 | 节拍 | 钩子 | 强度 | 信息差`；`族` 列只能取 10 族之一，逐章写"原书章 → 族 → 新壳事件 → 允许偏差"，外壳替换 ≥6 维（职业/地点/异常物/历史事件/反派/组织）。
   - **正式生成链路（第九轮并入）**：`derive_slots` → `build_derived_outline.py` → `measure_structure_similarity.py`。槽位 JSON 已含 `beat`（由 `scripts/structure_rules.py` 的**题材无关**族→三拍规则展开，不含任何具体书的人名/情节/设定）；生成大纲必须走
     `python scripts/build_derived_outline.py --slots <slots.json> --out <outline.md> --title <书名> [--chapters N]`
     （`--chapters` 用于与档案章数对齐），再对产物评分。L2 口径（只有前 5 章样本）下用 `derive_slots --length N` 把样本外推到全章，超出部分标 `prior`，不得读取目标书后续正文。禁止在大纲里手填节拍或另写旁路生成脚本，否则 `check_all` 看到的不是并入后的真实结果。
4. **两阶段写作 + 强制修订环**：
   - 阶段一 · 大纲卡片：每章先写 `reports/<章>-draft-plot.md`，四格齐全：本章目标 / 阻碍 / 代价 / 情绪回报 + 章末钩子；缺一格不得开写正文。
   - 阶段二 · 分节拍生成：按节拍序列一次只写本章，2–4 句一段，不提前消费下一章功能；语言参数按 `49` 卡片 B 段取值。
   - 自评：用 `check_chapter_quality.py --report` + `48-style-quality-spec.md` 评分表逐项打分；任一硬项未达 → 只重写该节拍，最多 3 轮；3 轮仍不达则停下报缺口，不降阈值。
   - 句长分布：门禁 `warns` 报「平均句长 < 分型下限 / P50」时，跑 `python scripts/rewrite_sentence_length.py --dir <章节目录> --profile <分型> --target-mean <目标均值> --apply` 做定点合句 + 归述合并 + 目标分布约束（只改引号外叙述，台词字面不动），再复跑门禁；目标区间取 `references/style-profiles/<profile>.json` 的 `sentence_min / sentence_target / sentence_max`，不写常数。报告须同时给 P25/P50/P75/P90，避免用少数长句撑均值。
5. **一致性校验**：`python scripts/measure_structure_similarity.py --a <档案> --b <新书大纲>` ≥90（盲测验收线另设 ≥75）；`python scripts/measure_text_similarity.py --a <原书目录> --b <新书目录>` ≤10%；再跑 `check_all.py` 过 [19]。
   - **第十一轮口径变更**：节拍序列项已删除（消融无正收益 + 打乱负样本判别力不通过），结构分改为 `(功能 30 + 关系 25 + 曲线 20) × 100/75`，脚本同时输出 `structure_raw`(/75) 与 `normalization`；达标线仍是 ≥90 / 盲测 ≥75，未调整。第三至十轮含节拍的 100 制分数作废，不得与新分直接比较。节拍写作仍按 `structure_rules` 三拍模板执行，但只作生成提示，不再计分。
6. **修订**：结构分不足 → 先看 `family_diagnostics` 的族级缺口（缺哪族、缺在卷几），再补缺失功能章或纠正顺序（≤3 轮）；文本分超标 → 只重写重合片段，不动骨架。每轮在 `run-log.md` 记录分数与改动。

**红线**：不得复制原文段落、人名、地名、专有名词；引用只用于结构分析，报告须注明"分析依据为公开目录与结构统计，未使用全文复制"。

## 校验与失败兜底

**自检**：`python scripts/check_skill.py --smoke`（断链/代码块/frontmatter/能力索引/`--help` 冒烟）；`python scripts/check_skill_health.py`（三副本一致性/脚本可执行/引用完整性/门禁项数漂移，只读）。
**豁免登记**：`novel/settings/check-exemptions.md`，按 `## <脚本名>` 分组、条目格式 `- 名称——理由`；先确认、后豁免。

失败处理（按序）：

1. 门禁未通过 → 记录具体脚本 + 退出码 + 首条 FAIL → `agents/fix-agent.md` 最小修订 → 重跑该脚本（不重跑全量）。
2. 同一问题连续 3 轮仍失败 → 停止自动修订，升级作者/用户裁决，附三轮 diff 与失败证据。
3. 脚本报错（Traceback / exit 2）→ 先 `--help` 核对参数；路径含空格或盘符时用引号包裹；缺输入文件按「缺产物」处理，不静默建默认文件。
4. 上下文包缺失或截断 → 重跑 `build_context_pack.py`；仍失败则手动读「上章尾 + 最近摘要 + 开放伏笔」三件套再动笔。
5. 语料缺失（`FANQIE_HOT_DIR` 未设）→ 跳过拆解/范文类脚本，只做创作与门禁；禁止凭记忆编造热书数据。
6. 用户否决审美调整 → 保留原文，登记为风格契约例外，不再重复触发。

## 示例

```bash
# 写第 12 章：先出上下文包，再写，最后过门禁
python scripts/build_context_pack.py --chapter 12
python scripts/fix_dialogue_quotes.py novel/chapters/012.md --dry-run
python scripts/check_all.py --all novel/chapters --book-dir novel
```

```bash
# 只读审稿：诊断不改稿
python scripts/check_template_density.py novel/chapters/012.md
python scripts/check_opening_retention.py --all novel/chapters --chapters 3 --strict
```

```bash
# 卡文：读状态机与伏笔紧迫度，推下一步走向
python scripts/next_beat.py --book-dir novel
```

## 技能架构与索引

- `agents/`：执行人格（architect → novelist → editor → fix-agent → reader → proofreader → team-lead），带 frontmatter；`references/` 同名文件是能力细则，冲突以本 SKILL.md 与 `book-config.md` 红线为准。修复回路：editor/reader 门禁 → `fix-agent.md` 最小修订 → 重跑 → 3 轮仍失败升作者。
- `references/`：能力档案 01-45 + 专项规范 + 模板；**题材无关内核 + 题材包**：`46-genre-packs.md`（七题材包与选择规则）、`47-few-shot-original.md`（原创正例 10 组 + 反例对照）、`48-style-quality-spec.md`（正文质量口径，门禁 [19] 的唯一来源）、`49-style-analysis.md`（风格提取卡，动笔前置件）、`50-structure-template.md`/`51-arc-model.md`/`52-style-profile.md`（结构同构三件套）。机器索引 `references/manifest.json`（改动档案后跑 `python scripts/build_reference_manifest.py`）。文件号↔能力号↔阶段映射见 `references/SKILL-annex-capabilities.md`；阶段清单见 `references/SKILL-annex-stages.md`；门禁明细见 `references/SKILL-annex-gates.md`。
- `scripts/`：门禁 `check_*.py`、编排 `orchestrator.py` / `batch_advance.py`、构建 `build_*.py`、调研 `analyze_*.py` / `fetch_*.py`。新增档案统一四段式：判据/铁律 · 量化基线 · 落地清单 · 门禁/检查；定性/理论向档案可缺后两段但须标「定性档案」。
- `archive/`：已退役的历史协作台账（`archive/2026-11/COORDINATION.md`、`COLLABORATION-AGREEMENT.md`、`COLLABORATION-WORKFLOW.md`），仅供溯源，不参与运行；现行规则以本 SKILL.md 与 `references/` 为准。

## 推荐的小说项目结构

Skill 只保存通用方法。每本书资料单独管理在 `novel/`（完整目录树见 `references/SKILL-annex-stages.md` 末尾）：`premise.md`/`world.md`/`characters.md`/`outline.md`/`power-system.md`/`foreshadowing.md`/`narrative-memory.md`/`book-audit.md`/`style-guide.md`/`chapter-summaries.md`/`settings/book-config.md`+`check-exemptions.md`/`chapters/`。book-config 小节号以 `references/book-config.template.md` 为准。

## 版本与变更

完整版本记录见 `CHANGELOG.md`（v1.3.0 → v1.4.1，不进常驻上下文）。本文件结构：意图路由 + 五阶段红线速查 + 引用索引；门禁明细、阶段清单、能力映射均在 `references/` 按需加载。
