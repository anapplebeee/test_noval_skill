# SKILL 附录 · 五阶段详细档案调用索引（迁出常驻上下文）

> 本文件承载 SKILL.md 五阶段中「详见 references/X」的详细档案清单、生动化提示词块、
> 连载迭代清单与推荐项目结构树。SKILL.md 只保留红线速查与调用链；详细口径以本文件为准。

---

## 阶段 0 · 立项与调研（详细）

**输入**：题材、目标读者。**产出**：`premise.md`（一句话卖点 + 核心机制 + 差异化 ≥3 条）。

- 赛道判断与卖点压力测试：`references/01-story-design.md`
- 热榜拆解（立项固定产出物）：`references/14-hot-rank-dissection.md`
- 爆款赛道模板库（8 赛道前3章结构/爽点密度/雷点）：`references/26-category-craft.md` 附录 D
- 热书实证档案：`references/22-fanqie-hit-analysis.md`（男频六引擎+标题公式）、`references/23-girls-hit-analysis.md`（女频章名公式/三连拍/简介五件套）、`references/24-voice-craft.md`（语感三模式量化基线）、`references/25-micro-craft.md`（五维微观技法）、`references/26-category-craft.md`（14 分类六维公式卡）、`references/27-context-and-relations.md`（上下文与人物关系工程）、`references/28-timeline-and-pacing.md`（时间线与节奏工程）
- 本书 vs 同类型热书差距审计（七维清单）：`references/31-weak-vs-hit-audit-v2.md`
- 系统流权重校准（词频基线）：`references/32-system-weight-and-plot-core.md`
- **开书前实时调研与热梗（能力 55·开书强制）**：`references/41-pre-book-research.md`——§一 抓当前榜单（禁编造）→ 2-3 本对标（≥1 连载新书）→ 四维学习卡（架构/技巧/节奏/剧情）存 `novel/hot-rank-report.md`；§二 近 5 年热梗采集（`scripts/fetch_hot_memes.py` + 人工）→ 筛选五问 → 入库 book-config §十六 热梗快照（创作策略档位 CREATIVE_STRATEGY 在 §十九，勿混）。换赛道/开新卷时刷新。

---

## 阶段 1 · 书级设计（详细）

**输入**：premise。**产出**：`world.md`、`characters.md`、`outline.md`、`power-system.md`、`foreshadowing.md`、`style-guide.md`、`book-config.md`。

- 五层结构模型（全书→卷→篇章→章→伏笔）+ 卷纲模板：`references/03-plot-structure.md`
- 期待感管理（3-5 条长线谜题 + 章末 8 型钩子三层嵌套）：`references/04-expectation-management.md`
- 世界观与升级体系（八项必登记 + 升级六要素）：`references/08-world-system.md`
- 人物设计（主角七要素/配角六必有/反派六要素/声音卡）：`references/08-character-design.md`
- 市场适配（书名/简介/标签三原则）：`references/11-market-fit.md`
- 女频专项（情感爽点五引擎/CP 张力曲线）：`references/16-girls-channel-craft.md`
- 全流程工作流编排：`references/workflow-stages.md`

---

## 阶段 2 · 章节设计（详细）

每章设计时确定：本章主角想完成什么、谁或什么阻止他、主角必须作出什么选择、失败会失去什么、本章兑现哪个既有期待、局势发生什么变化、章末产生什么新问题。

- 黄金开篇（前三章硬约束 + 前 500 字检测 + 五维评估卡）：`references/37-golden-chain.md` 附录 A
- 开篇留存冷读初筛（启发式：前300字行动/人声、前1000字机制词、章末双悬念、事件题章名）：`scripts/check_opening_retention.py --all novel/chapters --chapters 3 --strict`
- 章节节奏（每章必完成的变化类型 + 水章退回红线）：`references/06-chapter-rhythm.md`
- 爽点与情绪曲线（12 种情绪价值类型）：`references/05-payoff-curve.md`
- 开篇五章黄金链（章名事件题三型 + 每章一兑现点 + 双悬念钩子链 + 打脸三拍）：`references/37-golden-chain.md`
- 剧情联系四铁律（时间锚链/金手指单一性/金钱账本/行为一致）：`references/33-plot-coherence.md`
- 中段与结尾专项（三段骨架/中段四驱动/结尾十手法/四坑红线）：`references/42-mid-end-craft.md`
- 人物塑造（双锚/情感物件/三件套/反派破绽/词库）：`references/08-character-design.md` 附录 B

除非用户要求，不输出内部分析过程。

---

## 阶段 3 · 正文创作（详细档案清单）

SKILL.md 阶段3 保留硬红线（情绪落点/金手指/时空衔接/物理逻辑/外貌/对话/逐行三查/去AI腔/元文本/关键诀窍/潜台词）。以下为对应的详细档案入口：

- **写前上下文包**：`python scripts/build_context_pack.py --chapter N [--budget 模型上下文窗口65%字符数]`（自动拼 book-config 切片 / 上章尾 / 最近摘要 / 开放伏笔 / 人物卡压缩 / 5c 叙事记忆失忆锚点 / 风格指南 / 大纲窗口；`--budget` 建议取模型窗口 ~65% 安全余量，超限按 7大纲→6风格→5c记忆→5b状态→5人物→3摘要→4伏笔→1配置 整节裁剪，上章尾与硬清单永不裁；伏笔紧迫度按卷锚点算「距卷末」）。novelist 动笔前先读生成的 `novel/context-pack-chNNN.md`，不要只凭记忆翻文件。
- **情绪落点**：超现实事件必写，禁止平静接受；系统绑定/金手指/神转折发生瞬间必须有即时反应链。比喻必须读者一眼能懂，优先生活化喻体。内心钩子句必须在本章前文有线索支撑，禁止无来源的心理断言。
- **金手指戏份**：绑定后 ≥1 段"试玩"把规则通过互动讲给读者；前 3 章系统出场戏占比 ≥1/3；系统流每章系统交互 ≥2 处，禁止"系统消失章"；系统离线/沉默期章末必须留回归悬念且回归有原因。
- **时空衔接（因果桥）**：场景与时间跳转必须带因果（谁叫他来的/为什么到这/怎么到的），禁止裸切时间地点式跳转；新道具/人物首次出场即交代来源。
- **物理逻辑与身份量级**（详见 `references/38-reality-logic.md`）：物理可行 / 金额匹配身份 / 动机可解释 / 悬疑留白 / 反面教材 / 正面示范（SKILL.md 已列要点）。
- **外貌描写**（首现→复用→刷新全链路，详见 `references/08-character-design.md` 附录 B + `references/10-language-craft.md`）。
- **对话**（细则详见 `agents/novelist.md` §对话规则 + `references/35-dialogue-rhythm.md`）。
- **逐行三查**（详见 `references/39-line-by-line-review.md`）：前文引用查 / 前后矛盾查 / 对话性格化查。
- **去 AI 腔**（完整清单见 `references/anti-ai-flavor.md` + `references/10-language-craft.md` + `references/19-model-ai-flavors.md`；SKILL.md 四层表为唯一口径）。
- **生动化提示词块（可直接粘贴给模型，如 DeepSeek）**：

```
【文笔指令·生动化】
1. 动词优先：句子主干必须是"动作/变化"，禁以"他感到/他意识到/他想到"开头；写想法必须先写动作再写想法
2. 细节唯一：每个场景至少 1 个"只有这里才有的细节"（旧羽绒服袖口的油渍、钥匙上褪色的挂件、电梯按钮被摸得发亮的数字9）
3. 数字说话：用具体数字代替程度词（不用"欠了很多债"，用具体金额；不用"等了很久"，用"等了四十分钟，手机电量从87掉到31"）
4. 情绪不写名字：禁止"他很愤怒/她十分失望"，只写身体反应和行为（指节发白/话到嘴边咽回去/笑了一下没接话）
5. 对话带潜台词：每句要么推进、要么试探、要么堵人；禁寒暄和复述已知信息；允许说半句、答非所问、用动作代替回答
6. 比喻限量：全章 ≤3 个，必须生活化读者一眼懂（editor 门截图级比喻不占配额、总量放宽至 4；HY/GPT 模型章明喻 ≤2，见 19 号档案）；禁"仿佛/宛如/像一幅画卷"
7. 节奏：一段≤3行；紧张处用短句+句号断；重要瞬间留一行白
8. 句尾去总结：禁"这说明……""这一刻他终于明白"
9. 禁词分级：零容忍词=仿佛/似乎/宛如/宛若/不禁/忍不住/莫名；句式零容忍=眼神中闪过一丝/嘴角勾起一抹/空气中弥漫着/命运的齿轮/这一刻他终于明白；额度词=忽然/突然/顿时/瞬间/竟然/内心深处/他感到/他意识到 每章合计 ≤3 次
```

- **潜台词写作（重读变味）**：关键台词可做双关——第一遍读是深情/体面，知道真相后重读全是伏笔。前提：双关必须在后续有兑现，不能只埋不收。
- **文笔风格高度**（意象比喻/镜头/动词/长短句节奏/少年气）见 `references/21-jiangnan-craft.md`（名家范本：江南）；语感模式（悬念短句流/对话机锋流/系统说明流）按章选型见 `references/24-voice-craft.md`；微观技法（一句话段落/感官前置/接续三模式/情绪波结构）见 `references/25-micro-craft.md`；对话节奏（省略号场景清单制·唯一口径见 `references/35-dialogue-rhythm.md` §一、破折号 ≤8‰、对话占比 ≥25%、话轮配比）；文笔感官三指标（动态生理词 ≥2/章、AI 高频词 ≤3/章·分级口径见上文去 AI 腔四层表、叙述句长 16-20 区间）见 `references/36-wordcraft-sensory.md`。

---

## 阶段 4 · 审核与连载（详细）

**人工门禁**：

- 编辑门：`agents/editor.md`（细则 `references/editor.md`）——红线扫描、双轨评分（基础五维满分 100/过线 80；关键章十维满分 200/过线 160，唯一口径 `references/editor.md` §评审标准）、反模板专项审计、连续内容审计（五链：钩子-接应/目标-行动/情绪-状态/信息-认知/伏笔-记忆，见 `references/09-continuity-tracking.md` §六）、合理性审查（对话/文字/剧情/乱入四类，乱入判定纯人工）、显微镜级五层审计（终审/上架强制）、第一遍快读体验（人性化视角·硬性）、算法预审（完读率三层漏斗）；终审/段审/评估类细则（合理性审查、显微镜五层、算法预审、分段审查、外部点评）与报告模板见 `references/editor-audit-annex.md`
- 读者门：`agents/reader.md`（细则 `references/reader.md`）——28 人画像盲评（`references/100读者画像.md`，以画像库实际编号 001-028 为准）、通过线 8.5 + ≥2 位画像 ≥9 分、读感三问/读感毒点（≥2 处退回）、情绪时间线、最佳一刻、连续内容盲评、合理性乱入条目
- 架构审核：`references/architect.md`「剧情合理性设计规范」（五查：因果律/动机律/代价律/心理律/一致律）+ 开篇留存五维评估卡（`references/37-golden-chain.md` 附录 A）
- 逐行三查（`references/39-line-by-line-review.md`）：前文引用/前后矛盾/对话性格化，三角色（小说家/编辑/读者）并行逐行执行
- 听书可读性初筛（启发式，非人工朗读替代）：`scripts/check_audio_readability.py --all novel/chapters --strict`
- 真实 TTS 听读（edge-tts 合成开头/风险段/章末）：`scripts/check_tts_readability.py --all novel/chapters --chapters 3 --out novel/tts-review`
- 章末钩子链（0-3 级强度曲线，连续 ≥2 章 ≤1 级退回）：`scripts/check_hook_chain.py --all novel/chapters --strict`
- 爽文基调与幽默感（`references/40-humor-tone.md`）：每章 1-3 处幽默点（账房冷幽默/系统吐槽/市井嘴替/数字反差），悬疑情感锚零笑点，幽默不伤逻辑不吞钩子；热梗只化用不直引（梗核化用/时代错位/角色嘴替三方向，见 40 号档案第七节）

**连载与迭代**：

- 日更轻量 SOP（单章 1.5-2h、最小/全量门禁分级、存稿断更保护）：`references/20-daily-update-sop.md`
- 运营数据台账（证伪优先校准闭环）：`references/18-data-ledger.md`
- 读者反馈响应协议：`references/11-market-fit.md`；签约后运营：`references/platform-strategy.md`
- 周期审计：不合格稿 vs 热门稿全维审计（`references/29-weak-vs-hit-audit.md`）、迭代指标 11 轮 49 条（`references/30-iteration-metrics.md`）、本书对标审计（`references/31-weak-vs-hit-audit-v2.md`）
- **全书优化闭环（能力 58）**：分段审查/签约评估前跑 `python scripts/build_book_audit.py --book-dir <书>` → 工单分级（P0 安全红线/P1 一致性/P2 质量）→ novelist 用 `scripts/apply_chapter_diff.py <章> <修订稿>` 逐章最小修订（自动备份+diff 证据）→ 重跑审计回归，P0/P1 清零才放行（总纲 `references/44-book-optimization.md`）
- **叙事记忆（P0-1 长效一致性）**：`python scripts/build_narrative_memory.py --book-dir <书>` 建 `novel/narrative-memory.md`；`--check` 门禁（间隔 ≥8 章硬失败）；context-pack 5c 节自动回灌失忆锚点
- **卷锚点（伏笔卷级紧迫度）**：`outline.md` 卷纲 `【第 N 卷 卷纲】「…」（X-Y 章）` 自动解析；卷期钩子按「距卷末」标紧迫度
- **卷边界 checkpoint（跨卷漂移审计）**：`python scripts/check_volume_consistency.py --book-dir <书>` 在分段审查（10/50/100 章）必跑
- 卡文诊断（八种卡文原因）：`references/15-card-diagnosis.md`
- 卡文出路（next-beat 推荐 ×3）：`agents/novelist.md` §卡文 next-beat 推荐

---

## 推荐的小说项目结构（完整）

Skill 只保存通用方法。每本书的资料单独管理在 `novel/` 目录：

```text
novel/
├── premise.md              ← 一句话卖点 + 核心机制
├── world.md                ← 世界规则 + 势力关系
├── characters.md           ← 人物卡（全员）
├── outline.md              ← 卷纲
├── power-system.md         ← 力量体系 + 升级路线
├── foreshadowing.md        ← 伏笔台账
├── narrative-memory.md     ← 叙事记忆台账（自动生成）（build_narrative_memory.py 生成：细节锚点跨章追踪）
├── book-audit.md           ← 全书审计工单（build_book_audit.py 生成：优化闭环用）
├── style-guide.md          ← 文风参数 + 样文 + 禁用表达
├── chapter-summaries.md    ← 每章摘要（出场合集）
├── settings/
│   ├── book-config.md      ← 集中式书级配置（红线/参数/豁免）
│   └── check-exemptions.md ← 检查豁免登记
└── chapters/
    ├── 001.md
    └── 002.md
```

**对照**：
- `SKILL.md`：怎么写
- `characters.md`：人物是谁
- `outline.md`：故事写什么
- `style-guide.md`：这本书怎么表达
- `chapter-summaries.md`：前文发生了什么
- `foreshadowing.md`：哪些伏笔尚未回收

> 对比集中式 `book-config.md`，分离式更适合几十万字的连载：每份文件更短、更聚焦，减少单次上下文压力。可根据项目规模选择。
> book-config 小节号以 `references/book-config.template.md` 为准；旧书稿若小节与模板错位，先按模板小节名迁移再登记（`check_chapter_wordcount.py` 已兼容 §八/§二 双格式读取）。
