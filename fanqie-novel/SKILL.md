---
name: fanqie-novel
description: 用于策划、创作、续写和润色中文网络小说，强化剧情吸引力、人物塑造、爽点节奏、章节钩子，并减少 AI 腔。
version: 1.4.0
changelog: "参见文末版本记录"
---

# 热门网络小说创作

当用户要求策划、创作、续写、改写或润色网络小说时，应用本 Skill。

## 核心目标

建立持续的阅读循环：

期待建立 → 阻碍升级 → 人物选择 → 情绪积累 → 爽点兑现 → 新期待

文笔必须自然、具体、克制。不要通过堆砌形容词、比喻和金句制造所谓文采。

### 同赛道差异化（立项/连载必做）

创作前先回答：同赛道爆款（番茄都市系统流：神豪签到流、任务制系统流如《我不是戏神》、数据流如《游戏入侵》、赘婿上门流）的通用爽点是什么、本书差异点是什么。

- 主赛道通用爽点必须给足（打脸/信息差/身份反差），差异点 ≥3 条并写进 premise，否则就是同质化陪跑
- 系统奖励必须与剧情挂钩（身份凭证/情报/合作资格 > 纯消费现金道具），防"签到流奖励脱钩"通病——奖励要么解锁新冲突，要么推进旧冲突
- 长线情感动机轻量化：设定是"失踪/离开"就绝不写成"死亡"，悲伤浓度降级、希望感升级，长线动机不能压爽点节奏
- 差异化另类写法：无武力纯商战（股权/信息差/法律/舆论/把柄）可替代武力冲突，冲突升级靠财富/身份提升触发

> **差异化-爽点权衡铁律（立项期硬门禁 · 2026-08-21 新增 · 解决"差异化吞爽点"张力）**
>
> "差异化 ≥3 条" 与 "同赛道爽点必须给足、前 3 章打脸" 在黄金三章直接冲突——读者门退回（如《债务红线》"金手指造问题"提案靠差异化出彩，却因前 3 章憋屈无爽点被退回）正是该张力的事后暴露。skill 必须在立项期给出权衡判据，而非事后门禁兜底。
>
> - **寄生原则**：差异化必须寄生在爽点之上，不得用差异化吞掉前 3 章爽点密度。
> - **绑定规则**：premise 中每 1 条差异化，必须同步登记 1 个「同赛道爽点承接点」（该差异如何在前 3 章转化为一次打脸 / 信息差 / 身份反差兑现）。找不到前 3 章承接点的差异化 = 延迟差异化。
> - **保底规则**：任何"削弱前 3 章爽点密度"的差异化（如「金手指造问题」「先抑后扬」类），必须配套 ≥1 个独立保底爽点（不依赖该差异化也能打脸的小高潮），并声明目标「憋屈/释放比」。
> - **门禁**：立项验证须过 `agents/architect.md` 立项清单「差异化-爽点绑定表」+ `references/book-config.template.md` §一「赛道定位一致性自检」。未填 / 憋屈-释放比超出赛道基线 / 出现"差异化卖点与赛道爽点承诺互相抵消" → 立项不通过，不得开工。

## 执行流程（五阶段）

> 每个阶段 = 必读档案 + 执行角色 + 产出物。详细规范一律在 `references/`，本文件只给红线速查与调用链。
>
> 五阶段 ↔ 七阶段映射（`references/workflow-stages.md` 为七阶段口径，档案内「阶段 N」一律按七阶段理解）：阶段 0 = 七阶段 1（项目立项）；阶段 1 = 七阶段 2+3（全书规划 + 单卷规划）；阶段 2 = 七阶段 4（章节规划）；阶段 3 = 七阶段 5（正文创作）；阶段 4 = 七阶段 6+7（质量检查 + 更新资料库）。另有量产循环门控 Phase 0-4（创意工坊/黄金三章/逐章量产/分段审查/市场迭代，定义见 `agents/fanqie-novel-team-lead.md`），是七阶段 4-7 在生产期的滚动形态，非第三套阶段口径。

### 阶段 0 · 立项与调研

**输入**：题材、目标读者。**产出**：`premise.md`（一句话卖点 + 核心机制 + 差异化 ≥3 条）。

- 赛道判断与卖点压力测试：`references/01-story-design.md`
- 热榜拆解（立项固定产出物）：`references/14-hot-rank-dissection.md`
- 爆款赛道模板库（8 赛道前3章结构/爽点密度/雷点）：`references/26-category-craft.md` 附录 D
- 热书实证档案：`references/22-fanqie-hit-analysis.md`（男频六引擎+标题公式）、`references/23-girls-hit-analysis.md`（女频章名公式/三连拍/简介五件套）、`references/24-voice-craft.md`（语感三模式量化基线）、`references/25-micro-craft.md`（五维微观技法）、`references/26-category-craft.md`（14 分类六维公式卡）、`references/27-context-and-relations.md`（上下文与人物关系工程）、`references/28-timeline-and-pacing.md`（时间线与节奏工程）
- 本书 vs 同类型热书差距审计（七维清单）：`references/31-weak-vs-hit-audit-v2.md`
- 系统流权重校准（词频基线）：`references/32-system-weight-and-plot-core.md`
- **开书前实时调研与热梗（能力 55·开书强制）**：`references/41-pre-book-research.md`——§一 抓当前榜单（禁编造）→ 2-3 本对标（≥1 连载新书）→ 四维学习卡（架构/技巧/节奏/剧情）存 `novel/hot-rank-report.md`；§二 近 5 年热梗采集（`scripts/fetch_hot_memes.py` + 人工）→ 筛选五问 → 入库 book-config §十六 热梗快照（创作策略档位 CREATIVE_STRATEGY 在 §十九，勿混）。换赛道/开新卷时刷新。

### 阶段 1 · 书级设计

**输入**：premise。**产出**：`world.md`、`characters.md`、`outline.md`、`power-system.md`、`foreshadowing.md`、`style-guide.md`、`book-config.md`。

- 五层结构模型（全书→卷→篇章→章→伏笔）+ 卷纲模板：`references/03-plot-structure.md`
- 期待感管理（3-5 条长线谜题 + 章末 8 型钩子三层嵌套）：`references/04-expectation-management.md`
- 世界观与升级体系（八项必登记 + 升级六要素）：`references/08-world-system.md`
- 人物设计（主角七要素/配角六必有/反派六要素/声音卡）：`references/08-character-design.md`
- 市场适配（书名/简介/标签三原则）：`references/11-market-fit.md`
- 女频专项（情感爽点五引擎/CP 张力曲线）：`references/16-girls-channel-craft.md`
- 全流程工作流编排：`references/workflow-stages.md`

### 阶段 2 · 章节设计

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

### 阶段 3 · 正文创作

**写前上下文包**：`python scripts/build_context_pack.py --chapter N [--budget 模型上下文窗口65%字符数]`（自动拼 book-config 切片 / 上章尾 / 最近摘要 / 开放伏笔 / 人物卡压缩 / 5c 叙事记忆失忆锚点 / 风格指南 / 大纲窗口；`--budget` 建议取模型窗口 ~65% 安全余量，超限按 7大纲→6风格→5c记忆→5b状态→5人物→3摘要→4伏笔→1配置 整节裁剪，上章尾与硬清单永不裁；伏笔紧迫度按卷锚点算「距卷末」）。novelist 动笔前先读生成的 `novel/context-pack-chNNN.md`，不要只凭记忆翻文件。

正文必须：

- 尽快进入具体事件
- 保持单一且稳定的叙事视角
- 让主角主动行动和选择
- 每章至少产生一次有效变化
- 用行为、对话和结果表现情绪
- 让不同人物拥有不同说话方式
- 让冲突影响人物的真实利益
- 在铺垫后充分兑现爽点
- 结尾形成具体期待，而非虚假悬念

**情绪落点**（超现实事件必写，禁止平静接受）：系统绑定/金手指/神转折发生瞬间必须有即时反应链：先怀疑（幻觉？）→ 验证（掐自己/重读）→ 接受 → 情绪爆发 → 压回去。比喻必须读者一眼能懂，优先生活化喻体。内心钩子句必须在本章前文有线索支撑，禁止无来源的心理断言。

**金手指戏份**：绑定后 ≥1 段"试玩"把规则通过互动讲给读者；前 3 章系统出场戏占比 ≥1/3；系统流每章系统交互 ≥2 处，禁止"系统消失章"；系统离线/沉默期章末必须留回归悬念且回归有原因。

**中段/结尾章**：按三段手册执行——中段四驱动择一 + 章末钩子 ≥7/10 章 + 每章 ≥1 新刺激 + 四坑自查；结尾按卷末收束模板（高潮提前 2-5 章、末尾结算/揭秘/敌方视角/新钩子、夹 2-4 章松弛调剂）+ 十手法命中 ≥3（`references/42-mid-end-craft.md`）。

**时空衔接（因果桥）**：场景与时间跳转必须带因果（谁叫他来的/为什么到这/怎么到的），禁止裸切时间地点式跳转；新道具/人物首次出场即交代来源。

**物理逻辑与身份量级（非特殊能力剧情必须符合现实，详见 `references/38-reality-logic.md`）**：

- 物理可行：非金手指剧情，人物行为必须普通人做得到——12 岁孩子推不动陷在泥里的汽车；搬不动的东西要分次搬；够不着就垫脚。金手指只豁免它自己的环节，不豁免周边物理（过目不忘≠力气大）
- 金额匹配身份：钱数必须配人物层级——财阀不会因几万块窘迫；少爷的赌债必须大到「不敢让家里知道」或「超过可动用资金」，才构成逼债/挪钱的动机；主角穷，24 万就是天，16.9 万就是命
- 动机可解释：任何「缺钱/筹钱/被逼债」情节，金额必须能解释人物为什么急——挪用几百万经费的人为十几万发愁，读者当场出戏
- 悬疑留白：关键数额可暂不揭晓（留钩子），但不可报一个与身份不符的小数；报了就必须撑得起后续剧情
- 反面教材：①十二年前，12 岁少年把陷在泥水洼里的汽车「推出来」（物理不可能）；②沈家二少爷欠 17 万赌债被逼到挪用公司经费（金额撑不起动机）
- 正面示范：①少年垫石头+喊司机倒车，车自己退出来（垫石头可行）；②二少爷欠的是「我一个人兜不住的数」，具体数额留到后续揭晓（金额先撑住动机，数字后补）

**外貌描写（首现→复用→刷新全链路，详见 `references/08-character-design.md` 附录 B + `references/10-language-craft.md`）**：

- 首现必有锚：每个有姓名角色首现给 ≥1 个可辨识外形记忆点（体型/脸/发/疤/肤色/眼神/随身物），遮住名字能认出是谁；同时交代身份三要素（他是谁/干什么的/和主角什么关系），禁止让读者猜"这人是谁"超过一段
- 锚点挂钩人设：与性格/职业/处境挂钩，同书不撞型
- 主角禁照镜：禁止"我站在镜子前"式自报外貌，用他人评价+身体细节+自嘲
- 锚点参与剧情：必须被后续再次使用/被他人反应，禁止出场一次后全书再无提及
- 旧物细节优先于五官罗列：补过的袖口/起球的毛衣/褪色的钥匙挂件比五官更能立人设
- 刷新频率：主要角色每 5-10 章复用/刷新一次（旧锚点+新变化）；锚点守恒、气质位移
- 外貌功能化：静态外貌描写每章 ≤1 处，其余用状态词（冷汗/血丝/铁青——情绪外显即外貌）；外貌必须 ≥1 个叙事功能，禁空形容词；同角色特征全书 ≤3 组反复使用
- 场景型人物（只闻声不见人）不强行给脸；一次性角色 1 句定调

**对话**（细则详见 `agents/novelist.md` §对话规则 + `references/35-dialogue-rhythm.md`）：

- 对话即交锋：每句带性格与潜台词，章内 ≥1 处交锋落点（打断/反问/抢话/沉默四件套 ≥2 种 —— `agents/novelist.md` 创作流程 + `agents/novelist.md` §对话规则 + `references/08-character-design.md` §四）
- 对话推进剧情或人物关系，纯寒暄/纯通报/无变化来回一律删；对话占比 ch1-3 ≥25%、全书 30-50%（`references/35-dialogue-rhythm.md` §三）
- 声音卡落实：每角色词汇/句长/回避方式遮名可辨，"对话不完整度"每章查 ≥1 处答非所答/物理打断/改口不说完（详见 `agents/novelist.md` §对话规则）

**逐行三查（每章成稿必做，详见 `references/39-line-by-line-review.md`）**：

- 前文引用查：句中每个词/专名/指代，前文已出现或当场介绍或可推断；“念/看/听”必须有出处，对话引用必须真有人说过（禁假引语）
- 前后矛盾查：台词/叙述与已发生事实对不上（物件位置/动作状态/信息数字/对话轮次/人物在场/情绪态度六维）
- 对话性格化查：声音卡落实（句长/词库/口头禅）、配角区分度（遮名可辨）、上下文匹配（身份/处境/情绪/信息）、分工原则=会计念数字/律师列清单/工人说人话，禁工具人台词

**去 AI 腔**（完整清单见 `references/anti-ai-flavor.md` + `references/10-language-craft.md` + `references/19-model-ai-flavors.md`）：

分级红线（唯一口径，editor/proofreader 门同此表；机器强制：`scripts/check_template_density.py`，判罚按每章口径并输出每千字参考密度）：

- 禁止词（=0）：仿佛、似乎、宛如、宛若、不禁、忍不住、莫名
- AI 高频词（每章合计 ≤3 次，目标 0）：忽然、突然、顿时、瞬间、竟然、居然、内心深处、他感到、他意识到
- 高频警报词（每章累计 ≤5 次）：微微、轻轻、缓缓、渐渐、一丝、一抹
  - 叠加态豁免（需登记）：仿佛/似乎 在角色确实无法分辨的认知状态时可保留 ≤1 处/章，novelist 在 scratchpad 声明、editor 核验；未登记仍按禁止词 0 执行
- 句式零容忍（=0）：嘴角勾起一抹弧度、眼中闪过一丝、空气中弥漫着、时间仿佛静止、命运的齿轮、这一刻他终于明白、一切都变得不同、不可名状的情绪
- **风格契约豁免**：`novel/settings/book-config.md` §九.7 作者声明 intentional 例外优先于本表默认红线；契约未填项按本表执行。检查器（`check_template_density.py`）按"契约值 > 叠加态豁免 > 默认红线"三层优先级判罚。

以及连续排比、形容词堆叠、机械罗列五感、万能比喻、重复解释情绪、每段末尾总结、每章结尾强行升华、为制造文采而写无功能句子。

应使用准确动作、具体细节、人物选择和行为后果替代抽象说明。

**元文本残留（=0）**：正文禁止混入模型计划/说明文字（「本章计划：」「以下是修改后」「（注：」「【大纲】」「字数：」类元文本）；【】仅禁元文本用法，系统流正文的系统面板文本（【签到成功】等）属叙事内容不受限（本书在 book-config 登记「系统面板豁免」后 `check_template_density.py` 自动关闭【】类检测）。模型的思考与规划输出不得进入正文、摘要与台账。proofreader 扫描 + `check_template_density.py` 机器强制。

**生动化提示词块（可直接粘贴给模型，如 DeepSeek）**：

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

**关键诀窍**：不要只给规则，要给「反面教材 + 正面示范」各一段——模型对"照这个写"的遵循率远高于"别那样写"。把用户正文里最平的一段 + 认可版改写同时喂给模型，说"按后者的密度写"。本书应维护**风格锚点银行**（book-config §九.6：改前/改后成对样例，每章选 3-5 对注入，用户改稿优先）。

**潜台词写作（重读变味）**：关键台词可做双关——第一遍读是深情/体面，知道真相后重读全是伏笔。前提：双关必须在后续有兑现，不能只埋不收。

> 文笔风格高度（意象比喻/镜头/动词/长短句节奏/少年气）见 `references/21-jiangnan-craft.md`（名家范本：江南）；语感模式（悬念短句流/对话机锋流/系统说明流）按章选型见 `references/24-voice-craft.md`；微观技法（一句话段落/感官前置/接续三模式/情绪波结构）见 `references/25-micro-craft.md`；对话节奏（省略号场景清单制·唯一口径见 `references/35-dialogue-rhythm.md` §一、破折号 ≤8‰、对话占比 ≥25%、话轮配比）；文笔感官三指标（动态生理词 ≥2/章、AI 高频词 ≤3/章·分级口径见上文去 AI 腔四层表、叙述句长 16-20 区间）见 `references/36-wordcraft-sensory.md`。

### 阶段 4 · 审核与连载

**机器门禁**（一键聚合：`scripts/check_all.py --all <章节目录> [--book-dir <书目录>]`，18 项全绿 = 全部退出码 0；`--book-dir` 会把书目录传给伏笔/状态机/豁免/字数配置等自动探测项；未初始化角色状态机时该项自动跳过）：

| 脚本 | 检查内容 |
|------|---------|
| `check_chapter_wordcount.py` | 章节字数（book-config 红线） |
| `check_chapter_linkage.py` | 跨章内容衔接（上章钩子→本章接应、情绪温差初筛） |
| `check_continuity_ledger.py` | 跨章 LV/能力次数/HP 连续性/跨日标记 |
| `check_character_state.py` | 角色状态机（43 号：JSON schema/章节来源/关系引用；未建档自动跳过） |
| `check_numeric_consistency.py` | 数值一致性（HP 归零语境豁免，`--strict` 强制） |
| `check_dialogue_ratio.py` | 对话占比（文戏线 25%、战斗章放宽 15%、上限 60%） |
| `check_dangling_verb.py` | 动词悬空/话题悬空/动宾搭配病句 |
| `check_foreshadow_ledger.py` | 伏笔台账超窗告警（章级窗口按回收章/默认 30 章；长线钩子 L 列与卷级窗口「卷X/卷末/全书」按卷级规划豁免，紧迫度标 🟢 长线/🔵 卷期） |
| `check_injury_ledger.py` | 伤情台账（同部位反复受伤/累积无恢复） |
| `check_sensitive_words.py` | 敏感词（命中清零才可提交签约/评估/上架） |
| `check_template_density.py` | AI 模板句密度 + 去 AI 腔四层词频红线（双口径：每章判罚/每千字参考，叠加态豁免并入）+ 段落节奏指纹（开头连击/长度均匀度）+ 元文本残留 |
| `check_knowledge_boundary.py` | 认知边界反向检查：knowledge[] 越权/空白/since_chapter 超界（v1.3.9） |
| `check_context_pack.py` | 上下文包完整性（摘要注入/伏笔噪音/孤儿表格/零内容截断），管线自检门禁 |
| `check_summary_quality.py` | 摘要台账质检（列契约/必填/章号连续/章节对齐） |
| `check_timeline_math.py` | 时间线复算（日期算术/时序/周几标注/bible 对账） |
| `check_money_ledger.py` | 金钱账本复算（流水闭合/数值漂移/量级） |
| `check_foreshadow_deps.py` | 伏笔依赖图（引用完整/无环/时序一致） |
| `check_text_hygiene.py` | 文本卫生（转义残留/Markdown 残留/元符号泄漏） |

**主理人调度验证（Director Mode 一键编排）**：`python scripts/run_director_validation.py --book-dir <书>` 按 team-lead Director Mode 聚合 check_all + check_volume_consistency + build_book_audit + build_narrative_memory --check，产出统一 `validation-report.md`；每次验证本书均走此入口，保证口径一致、可追溯。

另有：`check_tag_alignment.py`（标签-正文一致性，前 3 章命中检查）。豁免机制：书稿侧 `novel/settings/check-exemptions.md` 登记（`## 脚本名` 小节 + `- 条目——理由` 格式），脚本自动并入。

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
- **叙事记忆（P0-1 长效一致性）**：`python scripts/build_narrative_memory.py --book-dir <书>` 建 `novel/narrative-memory.md`（人物/术语/随身物/口头禅/金额锚点跨章追踪，≥3 章未复现标「即将失忆」）；`--check` 门禁（间隔 ≥8 章硬失败）；context-pack 5c 节自动回灌失忆锚点
- **卷锚点（伏笔卷级紧迫度）**：`outline.md` 卷纲 `【第 N 卷 卷纲】「…」（X-Y 章）` 自动解析；卷期钩子按「距卷末」标紧迫度（过卷末 🔴 卷期超期 / ≤3 章 🟠 临卷末 / ≤10 章 🟡 / 正常 🟢），长线钩子 L 列豁免章级窗口
- **卷边界 checkpoint（跨卷漂移审计）**：`python scripts/check_volume_consistency.py --book-dir <书>` 在分段审查（10/50/100 章）必跑——状态机是否随卷重基线、卷边界摘要是否齐、上卷应收伏笔是否收束（未收束=过卷漂移），并生成 `novel/volume-checkpoint.md` 卷纲审计单（编辑门卷首重读+上卷目标兑现自查）
- 卡文诊断（八种卡文原因）：`references/15-card-diagnosis.md`
- 卡文出路（next-beat 推荐 ×3）：`agents/novelist.md` §卡文 next-beat 推荐

### 批量闸口模式（B5 · 2026-08-19 新增）

> **问题**：当前流程每章停等"继续"提示几百次，作者时间被碎片化。长书按月写，审稿也应按批量节奏。

**默认模式：每 5 章一审**（非每章一审）：
- novelist 连续产出 5 章 → 跑一次全量门禁（check_all + editor 门 + reader 门）。
- **批量间不需要作者确认**：18 项门禁全绿 + editor 基础五维 ≥80（关键章加跑十维 ≥160）→ 直接进入下一个 5 章块。
- **异常才升级到作者**：门禁失败 / 基础五维 ＜80 / 读者门读感毒点 ≥2 → 中断批量，推送 diff 候作者裁决（编辑门附处理建议；作者终裁权优先）。

**批量节奏档位**（`novel/settings/book-config.md` §十九 CREATIVE_STRATEGY 联动）：
- `fluent-drafting`：每 10 章一审（更宽松，赶稿期）。
- `consistency-first`：每 3 章一审（更严，多线群像/设定密集期）。
- `auto`（默认）/ `deep-planning`：每 5 章一审。

**批量闸口 ≠ 跳过审核**：每章仍跑门禁，只是**作者介入频率**从"每章"改为"每 N 章+异常"；作者时间花在"需判断"的事上。

## 技能架构

### 能力档案索引（`references/`，文件号 ↔ 能力号 ↔ 调用阶段）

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

### 专项档案（非编号，按主题调用）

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

### 主档案 / 补充档案关系（防口径漂移）

| 主题 | 主档案 | 补充/分支 | 关系 |
|------|--------|----------|------|
| 去 AI 味 | `anti-ai-flavor.md` | `anti-ai-flavor-models.md`（DS/HY 分支）、`10-language-craft.md`（语言/病句层）、`writing-craft.md` §七（深度润色） | 冲突以 SKILL.md 四层表为准 |
| 听书 | `13-audio-readability.md`（审查侧八项） | `17-audio-first-writing.md`（创作侧五准则） | 写作看 17，校对看 13 |
| 弱稿审计 | `29-weak-vs-hit-audit.md`（40 条判据） | `30-iteration-metrics.md`（11 轮 49 条细则）、`31-weak-vs-hit-audit-v2.md`（本书 vs 同类型七维） | 29 是总库，30/31 是分场景落地 |
| 角色细则 | `agents/*.md`（执行人格） | `references/architect.md` / `novelist.md` / `editor.md` / `reader.md` / `proofreader.md`（能力细则）；`agents/fix-agent.md`（修复回路角色，无 references/ 对应细则） | 执行以 agents 为准，细则查 references；`editor-audit-annex.md` 是 editor 终审/段审/评估附录 |

### 角色 Agent（`agents/`，执行入口）

架构师（规划）→ 小说家（创作）→ 编辑（评审）→ **修匠（修复回路·AI腔最小修订）** → 读者（盲评）→ 校对（发布前）→ 主理人（编排调度/双门流转）。

`agents/` 与 `references/` 同名文件关系：`agents/` 版是**执行人格**（带 frontmatter，供工作流直接调用），`references/` 版是**能力细则**（规模可大于人格版）。执行时以 `agents/` 版为准，细则查阅 `references/` 同名文件；两者冲突时以本 SKILL.md 与 `book-config.md` 的红线约定为准。

> **修复回路**：editor 门/reader 门禁 → 自动触发 `fix-agent.md`（修匠）做保声音最小修订 → 重跑门禁 → 仍失败 3 轮则升级至作者决策。详见「批量闸口模式」与 `agents/fix-agent.md`。

### 档案新增规范（模板）

新增 `references/` 档案统一四段式：

1. **判据/铁律**：核心红线，每条可执行、可核验
2. **量化基线**：数据来源（语料书目 × 章数）或经验基准，写明统计口径
3. **落地清单**：章节级应用步骤（每步可勾选）
4. **门禁/检查**：对应脚本或人工检查环节，写明接入点

来源标注必须可追溯（热书实证写清样本；无实证标注"经验基准"），与既有档案重叠时显式引用既有档案并标"主档案/补充"关系。

**豁免规则**：定性/理论向档案（设计、诊断、技法类，无实测数据）可缺「量化基线」与「门禁」两段，但须在文档头 `>` 引用块标注「定性档案」——设计类（01/03/04/05/07/08/12/21/22/23）与技法类（10/25/26/27）属此类；缺段不得用于量化口径引用。

## 推荐的小说项目结构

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
>
> book-config 小节号以 `references/book-config.template.md` 为准；旧书稿若小节与模板错位，先按模板小节名迁移再登记（`check_chapter_wordcount.py` 已兼容 §八/§二 双格式读取）。

## 版本记录

### v1.4.0 · 2026-08-26 · 语料库三层注入 + 作家手艺审计（资深小说家判据沉淀）

> 基于 149 本语料库扩充实测 + novel-test 两章全流程试产（含资深小说家逐段审阅）的沉淀。

**语料库与范文银行（能力 55/58 配套）**：
1. 语料库扩至 **149 本 / 558 万字**（分类榜 16 模块全覆盖，10 赛道均衡）；共享库唯一位置 `FANQIE_HOT_DIR`（默认 `corpus/fanqie-hot`），**禁止抓进书工作区**。
2. `build_style_bank.py` 条目新增**赛道标注**（关键词分类器）+**文风调性标注**（幽默/热血/温情/悬疑）。
3. context-pack §6b 升级**三层注入 top-4：文风范文×2（章纲调性信号触发，同赛道优先）> 同赛道范文×2 > 通用补足**；单书 ≤1 条防霸榜；检索零命中按银行质量序兜底；style-bank 损坏显式告警。
4. 新增 `analyze_corpus.py`（覆盖度分析：场景×文风矩阵/空格诊断/来源集中度，落盘 analysis/corpus-coverage.md）；build_style_bank 加**每场景每调性保底 2 条**防空格。

**作家手艺审计（editor 门新维度组，来自资深小说家逐段审阅沉淀）**：
5. `references/editor.md` 新增「作家手艺审计」八条判据（长线钩子留白/规则经济一致/主角主动性/误会有物证/反派账期 ≤2 章/情绪链五拍/章末腔调一致/幽默多轴+群像多元），反面样本取自 novel-test 试产稿 v1 实测。前三条任一命中 → 对应维度扣 3 分并要求最小修订回归。
6. `agents/novelist.md` 混元适配第 6 条：情绪链五拍完整（怀疑→验证→接受→爆发→压回），人设冷静不豁免生理反应；章末钩子文体须与全篇基调一致。
7. **角色架构裁决**：小说家手艺判据并入 editor 门（同源同位），**不增设第八角色**；reader 盲评维持独立（无清单污染的初读是双门设计根基），proofreader 维持发布前字面校对定位。

**校验器修复（试产断点回灌）**：
8. `check_template_density.py`「大纲式列举」加句首边界——「捋到最后，」类正常叙事不再误判元文本。
9. `check_character_state.py` schema 报错附带合法枚举值（fatigue/role/status/level），消灭试错成本。
10. `build_context_pack.py` summarize_markdown 对无 H2 结构文件打印警告（原静默返回空导致 §6 假报「无风格指南」）。
11. 系统流书在 book-config 登记一行「系统面板豁免」即可关闭【】面板行的元文本检测（既有机制，本次验证贯通）。
12. **全面体检与管线固化（2026-08-26 第二批）**：57 个脚本编译零错误、references/agents 零孤儿、死链清理；新增 `fix_dialogue_quotes.py` 固化引号规范化流程（工具链落盘直引号 → 对话占比统计 0% 的根因，novelist 交稿自检前必跑）；`_expand_batch.py` 计划文件路径参数化（`FANQIE_EXPAND_PLAN`）；README 补录 6 个未文档化脚本（check_text_hygiene/check_foreshadow_deps/next_beat/batch_advance/check_corpus_health/fix_dialogue_quotes）。

### v1.3.0 · 2026-08-24 · 口径归一 + 长篇连载闭环修复（全量审计修复版）

> 基于全量交叉审计（agents 7 文件 / references 59 文件 / 19 脚本实测）的系统性修复。

**评分与闸口口径归一（P0）**：
1. **十维评分唯一口径落地**：基础五维每维满分 20、合计 100、过线 80；进阶五维每维满分 20、合计 100；十维合计 200、过线 160（S≥185/A≥170/B≥160/C≥140/D<140）。修正 `agents/editor.md` 把进阶五维写成"满分 200"的错误。
2. **批量闸口线修正**：三处「editor 十维 ≥80」（SKILL.md / team-lead / fix-agent）统一改为「**基础五维 ≥80**（关键章加跑十维 ≥160）」——原表述比通过线低一倍，会放行编辑门必打回的章。
3. **"单维＜70"废除**：该值在 20 分制下不存在。fix-agent 软红线改为「文笔质感/对话生动 ＜12/20」；硬失败统一为「基础五维 ＜80 或十维 ＜160」，升级路径唯一化。

**长篇连载一致性闭环（P0）**：
4. **阶段 7 台账步入循环**：team-lead Phase 2 每章循环新增强制步骤——architect 执行 `apply_state_diff.py --write` 合入状态机 → 更新 chapter-summaries → 每 5 章块跑 `build_narrative_memory.py`；台账未更新不得生成下一章 context-pack。
5. **状态 diff 格式真统一**：novelist.md 内联示例替换为 apply_state_diff.py 官方 `changes[]` 格式（原中文键 before/after 格式无法被脚本合入）。
6. **职责挂载**：architect 新增「台账合入与资料库维护」专节（状态机合入/摘要登记/叙事记忆/卷归档/备份）；proofreader 挂载 L3 卷归档触发条款。
7. **调度降级模式**：team-lead 新增无 TeamCreate/SendMessage 环境的降级协议（子任务注入角色提示词或单进程落盘中转，`novel/reports/` 为总线，盲审铁律不变），消除环境绑定死锁；fix-agent frontmatter YAML 引号转义修复。

**机器门禁误报修复（P1）**：
8. **系统面板【】豁免**：check_template_density.py 废除误伤系统流正文的「通用方括号标记」通配模式（【签到成功】不再被判元文本残留）；【】仅命中元文本关键词；book-config 登记「系统面板豁免」可整体关闭【】类检测。novelist.md 元文本条款同步改写。
9. **数值口径收敛到唯一数值源**：对话占比统一为「前 3 章每章 ≥25% 文戏硬线、全书均值参考 30-50%」（修 06/14/26/37/platform-strategy/anti-ai-flavor-models 六处 ≥30% 旧口径）；字数红线全部改为引用 book-config §八（清 writing-craft/chapter-guide/28 号/20 号/39 号/platform-strategy 六处写死区间）；金手指亮相统一「≤1000 字亮相、1500 字内首轮演示、2500 字外 FAIL」（37 号自相矛盾两处合一）；比喻预算默认 ≤3/章（HY/GPT 明喻 ≤2 走模型契约）；省略号「模式 A 放宽 10-20」落档 35 号 §一（原先只存在于 README）；AI 高频词残留的「零容忍」旧表述清除；writing-craft 禁词快查补全 7 词。
10. **39 号越权声明移除**：删除"冲突时以本档案为准"，回归 SKILL.md 主档案总表裁决层级；07 号旧编号引用更正。

**元数据与杂项（P1/P2）**：
11. manifest.json 重建（bible/book-config 两模板 v1.2.0 漏重建已补）；README 文件计数 58→59、模板小节范围更新至 §十九；workflow-stages 阶段 1 产出描述从「§一至§九」更新；SKILL.md §十六/§十九 张冠李戴更正。
12. reader/team-lead/architect description 与正文对齐（完读率宣称边界/成员席位数/bible 产出）；reader 反馈分发改为经主理人中转（消直连冲突）；proofreader 连续性 8 项标注复核性质；scripts/__pycache__ 清理。

**关键文件变更清单**：`SKILL.md`、`README.md`、`agents/{editor,fix-agent,novelist,architect,proofreader,reader,fanqie-novel-team-lead}.md`、`references/{06,14,20,26,28,35,37,39}-*.md`、`references/{writing-craft,chapter-guide,platform-strategy,anti-ai-flavor-models,editor-audit-annex,workflow-stages,book-config.template}.md`、`scripts/check_template_density.py`、`references/manifest.json`

### v1.2.0 · 2026-08-21 · 流程断层修复 + 内容质量红线强化

> 本次更新基于实战验证（3章完整流程），修复流程执行断层并强化内容质量红线。

**流程断层修复（高优）**：
1. **上下文包强制门禁**：novelist.md 新增硬约束——未运行 `build_context_pack.py` 生成 `context-pack-chNNN.md` 不得动笔。team-lead.md Phase 1/Phase 2 同步增加上下文包生成前置检查。
2. **状态机 schema 统一**：novelist.md 输出规则新增硬约束——状态 diff 必须严格按 43 号 schema（身体/情绪/目标/关系/秘密五维 + since_chapter + evidence），禁止自定义简化格式。
3. **fix-agent 自动触发**：team-lead.md 新增规则——editor 评审命中红线（对话占比<25%、去AI腔超标、单维<70）时，必须调度 fix-agent 做保声音最小修订（≤3 重试），而非仅输出修改建议。

**内容质量红线强化（高优）**：
4. **对话场景清单**：architect.md 新增要求——每章大纲必须标注≥3 个对话场景（参与人+冲突点+预期对话轮次），前 3 章每章≥4 个。novelist.md 新增写前对话场景规划要求。
5. **Ch1 兑现点硬约束**：editor.md 新增规则——Ch1 必须有至少一个可见的「变好」兑现点，禁止全章零释放。book-config.template.md §七 同步新增配置项。
6. **憋屈/释放比量化**：editor.md 新增量化标准——前三章综合憋屈占比≤55%（热书基线40/60），评审报告必须标注每章实际比值。

**时间线/数值一致性（中优）**：
7. **bible 时间线总表**：bible.template.md 新增 §九 时间线总表（必含），架构师须列出全书关键事件时间轴（日期/事件/涉及人物/年龄），proofreader 据此核查时间线一致性。
8. **架构师 bible 生成要求**：architect.md 新增硬约束——bible.md 必须包含时间线总表，供校对据此核查。

**元文本残留拦截（低优）**：
9. **小说家元文本零容忍**：novelist.md 新增硬约束——正文不得包含方括号标记【】、计划性文字、`<scratchpad>` 标签或内部批注。
10. **模板密度检测增强**：check_template_density.py 新增 6 个元文本检测模式（通用方括号标记、场景标记、切换场景、内部决策标记、POV标记、大纲式列举）。

**关键文件变更清单**：
- `agents/novelist.md`：上下文包强制门禁 + 状态机 schema 统一 + 对话场景清单 + 元文本零容忍
- `agents/architect.md`：对话场景清单 + bible 时间线总表要求
- `agents/editor.md`：Ch1 兑现点硬约束 + 憋屈/释放比量化
- `agents/fanqie-novel-team-lead.md`：上下文包强制门禁 + fix-agent 自动触发
- `references/bible.template.md`：§九 时间线总表（新增）
- `references/book-config.template.md`：§七 憋屈/释放比 + Ch1 兑现点硬约束
- `scripts/check_template_density.py`：元文本检测模式增强（+6 条）

### v1.3.9 · 2026-08-25 · 认知链路收尾：knowledge 字段全链贯通 + 聚合门禁接入

> 闭合 v4 审计遗留缺口。核心成果：角色"谁知道什么"从文档约定正式落盘为可校验字段，
> 经 check_character_state 结构校验 + check_knowledge_boundary 反向检查双层门禁守门，
> 状态机在信息认知维度具备了可编程的边界防护。

**缺口闭合**：
1. `apply_state_diff.py`：白名单新增 `knowledge.add`（追加去重 + source 回填）与 `location`（覆盖写，对象格式 `{place, since_chapter, evidence}`），顶层 docstring 与示例同步更新。
2. `check_character_state.py`：新增 knowledge[] 结构校验（非空 fact / since_chapter 合法 / 超界拦截）与 location 校验（place 非空 / since_chapter 合法），docstring 七项能力标注。
3. `novel/state/state-diff.template.json`：新增 knowledge.add 与 location 示例条目。
4. `scripts/check_knowledge_boundary.py` 接入 `check_all.py` CHECKS（第 16 项，auto 模式）：反向扫描角色知道但 knowledge[] 缺来源的越权/空白条目。

**档案文档同步**：
5. `references/43-character-state-machine.md`：schema 新增 knowledge[] 与 location 字段；新增 §六 字段说明（易错点 4 条）；§四 接驳表新增 check_knowledge_boundary 行；§五 合法 field 列表补充。
6. `agents/novelist.md` 输出规则合法 field 列表补充 knowledge.add / location。

**SKILL.md 门禁表**：阶段 4 机器门禁新增 `check_knowledge_boundary.py` 行；描述文字"11 项"修正为实际"16 项"。

**新增文件**：无（本期只补齐已有脚本缺口）。变更：`scripts/apply_state_diff.py`、`scripts/check_character_state.py`、`scripts/check_all.py`、`novel/state/state-diff.template.json`、`references/43-character-state-machine.md`、`agents/novelist.md`、`SKILL.md`。

**回归验证**：两本书 check_all 16/16 全绿；knowledge/location schema 对齐 43号档案与实际 JSON。

---

### v1.3.1 · 2026-08-24 · 上下文包断裂修复 + 管线自检门禁（第 12 项）

> 基于《市井签到》真实书稿实测复现的缺陷修复。核心发现：11 项机器门禁全部只盯章节正文，
> 管线自身产出物（context-pack）零质检——摘要断裂、人物卡零内容截断、伏笔噪音行曾同时
> 静默存在而 check_all 依然全绿。本版补上这块 meta 盲区。

**上下文包构建修复（build_context_pack.py · 高优）**：
1. **摘要注入断裂（二次复现的 P0）**：`recent_summaries` 兼容 `| N |` / `| chN |` 双格式；
   台账存在疑似数据行但解析为 0 行 → **fail-loud 显式报错退出**，拒绝静默降级。
2. 摘要节自带台账表头（新增 `summaries_header`），消除无表头裸行。
3. **人物卡零内容截断**：`summarize_markdown` 升级为 H2/H3 双层独立预算——修复同一 H2 下
   靠前小节吃光行数配额、后续角色整节丢失（铁蛋叔案例）；截断注记列出被丢弃小节标题清单。
4. **伏笔表噪音行**：新增 `_is_meta_foreshadow_row` 过滤说明行/占位行（"章｜涉及伏笔"、
   "（待正文后登记）"类不再以伪造紧迫度 🟢 注入任务清单）。
5. **大纲切片孤儿行**：切片起点落在表格中间时向前回溯到表头行。

**管线自检门禁（新 · P0）**：
6. 新增 `scripts/check_context_pack.py` 五项检查（摘要注入完整性 / 伏笔噪音 / 孤儿表格块 /
   零内容截断小节 / 顶层节号唯一），并入 `check_all.py` 成为**第 12 项**。

**口径对齐（中优）**：
7. `anti-ai-flavor.md` 「不是X——是Y」配额两处矛盾口径统一：默认红线 =≤2 次/章
   （与 SKILL.md 四层表、check_template_density CHAPTER_HARD 一致）；放宽至混合线 ≤10 仅限
   book-config §九.7 风格契约显式登记后生效。
8. `agents/editor.md` 风格锚点自动捕获的执行者 "engineer"（团队中不存在该角色）→ proofreader/editor。

**回归验证**：《市井签到》ch003 包重建后五项检查通过；check_all 12/12 全绿；
fail-loud 判据单测通过（坏格式=True / 纯表头新书=False / 正常数据=False）。

### v1.3.2 · 2026-08-24 · 逻辑防线机器化 + 编排状态机 + 自创套路挖掘

> 基于 v1.3.1 后的第三次全量复检：确认 7 项修复属实，但发现 P1-1 口径修复为「假修复」
> （changelog 声称已统一而 anti-ai-flavor.md 正文仍是旧文本），且清单遗留项中
> 时间线/金钱账本/双稿分离/流程编排四条人肉防线全部未落地。本版按「把判据变成代码」
> 主线补齐，check_all 由 12 项扩至 **15 项**。

**口径收尾（P1-1 真修复 · AI味）**：
1. `references/anti-ai-flavor.md` 「不是X——是Y」唯一口径落正文（默认 ≤2 次/章硬红线；放宽混合线 ≤10 仅限 book-config §九.7 显式登记）；`references/editor.md` DS 软红阈值同步对齐（废除 >20 次/章旧口径）。
2. `check_template_density.py` 宽正则收窄为判定式结构——要求后半分句带显式连接符（——/，），普通否定陈述句不再误伤。
3. 新增「自创套路自动挖掘」闭环（D1）：`scripts/mine_self_templates.py` 全书 2-6 字 n-gram 滑窗统计（角色名/虚词组合/已知词表三重过滤），`--register` 一键登记进 `novel/settings/self-template-fingerprints.txt`；`check_template_density.py` 自动加载该指纹文件（另支持 `--extra-file`）。把「撕开透视×5」式人工 grep 变成段审例行防线。

**逻辑防线机器化（B1/B2 → 门禁）**：
4. 新增第 13 项 `scripts/check_summary_quality.py`：摘要台账质检（表头契约/列数一致/必填非空/信息量下限/章号连续/chapters 对齐）——摘要是一致性链路的单点故障源，从此有门禁。
5. 新增第 14 项 `scripts/check_timeline_math.py` + `novel/settings/timeline.json`：日期算术闭合、时序单调、章节覆盖、bible §九交叉对账、周几标注校验（正是本书曾发生的真实事故类型）。
6. 新增第 15 项 `scripts/check_money_ledger.py` + `novel/settings/money-ledger.json`：anchor 数值锚点跨章漂移检测 + flow 流水自期初全链复算 + 身份量级告警（联动 38 号档案）。首条流水不校验的盲区经负向实测后修复（balance_key 锚点作期初）。

**流程控制权交给代码（E-2/E-3 → orchestrator）**：
7. 新增 `scripts/orchestrator.py` 确定性单章状态机：`new→pack_ready→drafted→language_pass→machine_gates→editor_gate→reader_gate→proofread→ledger_committed→published` 十阶段串行流转，逐步产物校验（fail-loud）、禁止跳阶段、run manifest 落盘 `novel/runs/chNNN-status.json` 支持断点续跑。台账步未完成不得 committed/发布——阶段 7 从「提示词里的自觉」变成「代码里的强制」。

**双稿分离落地（P1-4 → 两次真实调用）**：
8. `agents/novelist.md` 双稿硬化：Pass 1 剧情稿（禁文笔规则）落盘 `novel/reports/chNNN-draft-plot.md`；Pass 2 语言稿（喂范文重写）落盘正文；语言稿 diff 即执行证据。新增交稿前自跑 check_all 条款（机械项生产端消化，减少 editor 往返）。
9. `agents/fanqie-novel-team-lead.md` 每章循环接入 orchestrator 流转点；台账三件套扩为四件套（+timeline.json 登记）；段审新增套路挖掘例行步骤。

**回归验证**：《市井签到》check_all **15/15 全绿**；三个新门禁正负双向实测
（坏数据必须 FAIL：摘要列错位/章号断档 ✓、时间线算术断裂/bible 漂移 ✓、账本首条流水改数 ✓）；
orchestrator 全生命周期实测（init→published 十阶段 + 跳阶段拦截 + 缺产物拒绝 + resume）通过；
挖掘工具实测 3 章（人名/时间词/语法组合过滤后输出均为剧情实体或真候选）。

**关键文件变更清单**：`SKILL.md`、`agents/{novelist,fanqie-novel-team-lead}.md`、
`references/{anti-ai-flavor,editor}.md`、`scripts/check_all.py`、`scripts/check_template_density.py`、
新增 `scripts/{mine_self_templates,check_summary_quality,check_timeline_math,check_money_ledger,orchestrator}.py`、
新增 `novel/settings/{timeline,money-ledger}.json`。

### v1.3.3 · 2026-08-25 · 文笔供给侧切换 + 中程检索 + 评审异源化

> 按 skill-quality-audit-v3 路线图执行：上一轮修好「记住」与「不算错账」，
> 本轮动「写得更好」——把文笔供给从规则切换到范文与机器托管，补上百万字连贯的检索层。

**novelist 提示词分层瘦身（P2-6 · 文笔上限第一优先）**：
1. 新增「两层执行纪律」：动笔层 = 10 条原则（明确禁止边写边心算数字——为凑指标写出的句子就是合规腔，现有门禁测不出的第三种 AI 味）；机器层 = 数字全部下沉脚本执法。
2. 「语感实证参数」「文学能力红线」「文笔基准八条#2」全部去数字化：原则与改例留在提示词，‰/占比/分布口径唯一来源改为脚本。
3. **新增 `scripts/check_craft_metrics.py`（WARN-only 报告器）承接下沉数字**：均句长/句长光谱/连续同型句/身体词密度/话轮均长/明喻计数。告警阈值经《市井签到》ch1-3 校准——该三章 editor 门 91/93/91 通过，实测身体词密度仅 1.16-2.75‰、话轮 8.9-13 字，证明原档案参考值（≥4‰/≥12 字）是愿景而非合格稿描述，照抄必然天天狼来了。
4. novelist「交稿前机器自检」扩为两道：check_craft_metrics（软基线酌情自修）+ check_all（硬红线必须全绿）。

**BM25 中程记忆检索（P2-1 · 百万字连贯入场券）**：
5. build_context_pack.py 新增 §9「中程记忆检索」：对摘要台账 + 人物卡 + 卷结算建 CJK 二元组 BM25 索引（纯标准库），query=本章大纲切片，top-4 注入；近 3 章自动排除避免与 §3 冗余；无命中优雅降级注明。TRIM_ORDER 增列 "9"（风格之后、状态之前裁）。
6. 实测：ch004 包召回王婶/赵鹏飞/苏晓芸人物卡等大纲相关历史，管线自检五项通过。

**评审异源化 + 探索预算制度化（P2-7 / 门禁悖论治理）**：
7. book-config.template §〇 新增「异源评审」配置（开=去AI味复审强制换模型族，无法换则新会话+温度≥0.8 重评并标注）；本书已启用「开」。
8. book-config.template §〇 新增「探索预算」（默认每卷 1 章，低分过闸实验章+作者终裁背书+负回流冻结条款）；本书登记每卷 1 章。editor.md 增「异源评审铁律」；team-lead 批量闸口接入探索预算豁免。

**回归验证**：check_all 15/15 全绿；check_craft_metrics 对 ch1-3 仅 2 条软告警（校准后信噪比合理）；
context-pack-ch004 含 §9 且五项自检通过；check_skill --smoke 通过（68 md / 24 脚本）。

**关键文件变更清单**：`SKILL.md`、`agents/{novelist,editor,fanqie-novel-team-lead}.md`、
`references/book-config.template.md`、`novel/settings/book-config.md`、
`scripts/build_context_pack.py`、新增 `scripts/check_craft_metrics.py`。

### v1.3.4 · 2026-08-25 · 写前预检门禁 + 评分稳定性 + 成本可见化

> 外部复审（基于 v1.3.1 前状态）逐项裁决后补齐仍开放的 P0/P1/P2 项。该复审的断层 1/2（流程靠自觉、
> 无断点）已由 v1.3.2 orchestrator 解决；断层 3 同源偏好与门禁悖论已由 v1.3.3 异源评审+探索预算
> 缓解；本轮处理其余实质缺口。

**写前预检（P1-1 · 事前约束，质量收益最大）**：
1. 新增 `scripts/check_outline_vs_ledger.py`：章纲行 × 三台账确定性矛盾检测——章纲存在性（缺行 FAIL）/ 人物在场性（未登记 WARN、非 active 出场 FAIL）/ 临期伏笔兑现安排（≤5 章未安排 WARN、超窗 FAIL）/ 关系跳变预警 / 护栏泄露风险 / 时间回归。
2. 接入 `orchestrator.py` pack_ready 校验器：预检 FAIL = 拒绝进入本章生产——「写前对齐成本是写后打回的十分之一」从口号变门禁。
3. 实测即抓到真实缺口：铁蛋叔（F-003 持有人、ch7 章纲点名）未登记进状态机。

**评审稳定性工程（P2-1）**：
4. editor.md 新增「评分稳定性协议」：关键章十维 3 次采样取中位数（阈值 ±3 分加评定夺）；锚定样例组 `novel/reports/editor-anchors.md` 先对锚再打分；规则可测指标只引用脚本结果不再主观重复扣分。

**风格锚点银行闭环（P1-4 收尾）**：
5. team-lead 新增自动入账条款：fix-agent 修订对 + proofreader 清场抽段双通道喂 ingest_style_anchor.py——银行随量产自动成长，novelist 写前按场景注入。

**成本可见化（断层 4 最小落地）**：
6. orchestrator 新增 `cost` 子命令：记录每章 tokens/calls 到 manifest cost_log，对照 book-config「单章token预算」——≥80% 告警建议停批量闸口、≥100% 拒绝继续。（增量门禁与任务级模型路由仍开放）

**回归验证**：check_outline_vs_ledger ch4 放行 / ch7 抓到铁蛋叔未登记 / ch99 无章纲拦截 ✓；
orchestrator pack_ready 预检联动拦截 ✓；cost 记账 ✓；check_all 15/15 全绿保持。

**关键文件变更清单**：`SKILL.md`、`agents/{editor,fanqie-novel-team-lead}.md`、
新增 `scripts/check_outline_vs_ledger.py`、`scripts/orchestrator.py`（pack_ready 预检接入 + cost 子命令）。

### v1.3.5 · 2026-08-25 · 收尾批次：beat 保真检测 + 节号命名空间 + 配置强制条款

**章纲→正文保真（P2-4）**：
1. 新增 `scripts/check_beat_coverage.py`：从分章概要表提取本章语义段（章名/概要/核心冲突），段内任一二元组在正文命中即算落点，输出可读的未落点段落。提示级告警不判死；team-lead 在 machine_gates 后抽检。<40% 交 editor 门重点复核是否偏纲。
2. 解析健壮化两连修（负测驱动）：①outline 多表同章号误配 → 锚定「分章概要表」节内解析且要求 ≥6 列；②单字虚词剥离伤内容（「还债刚需」被剥成「债刚」）→ 边界剥离改用极保守字集。
3. 实测：ch1=83% / ch2=80% / ch3=75%（未落点均为「资本程序/合规生存/还债刚需」类冲突措辞词——正是值得人工瞄一眼的信号）。

**节号命名空间（P2-9）**：
4. build_context_pack 新增 `_namespace_slice`：book-config 切片与风格指南切片的标题整体降级并加【配置】/【风格】前缀——切片内容不再与包自身「## N.」顶层结构撞号（实测 ch004 包顶层 ## 恰为 15 个骨架节+人物卡标题，管线自检通过）。

**配置强制（P2-10）**：
5. architect.md book-config 生成条款硬化：§〇 MODEL_PROFILE 必须显式填写（DS/HY/MIX 或写明「通用层」及原因），同节登记异源评审与探索预算——拟人化锁定协议不得再静默闲置。

**文档一致性**：README 计数修正（7 agents / 59 references / 24 scripts / check_all 15 项），自动化脚本表补齐本轮全部新工具。

**回归**：check_all 15/15 全绿；ch004 包重建+五项自检通过；check_skill --smoke 通过。

**新增文件**：`scripts/check_beat_coverage.py`。变更：`SKILL.md`、`README.md`、
`agents/{architect,fanqie-novel-team-lead}.md`、`scripts/build_context_pack.py`。

### v1.3.6 · 2026-08-25 · 流水线驱动器 + 热门范文银行

**流程固化到代码（orchestrator 升级为流水线驱动器）**：
1. 新增 `run-machine --chapter N`：自动执行当前章全部机器可完成阶段（写前预检+上下文包生成+advance / check_all 报告落盘校验+advance），停在第一个 LLM 待办前打动作卡（谁/输入/产物路径/提交命令）——机器步骤不再依赖 team-lead 记得跑。
2. 新增 `queue`：扫描全部 run manifest 输出整块待办总览，区分 🔧 机器待办 vs 🤖 角色产出。
3. 新增 `ledger` 台账步一条龙：state diff 合入（坏 diff 当场退回）→ 摘要入表（重复登记拒绝）→ timeline.json 事件登记 → check_timeline_math/check_summary_quality 复算通过才 advance ledger_committed；每 5 章自动触发 build_narrative_memory。architect 四件套从提示词纪律变成一条命令。
4. 实测：ch004 全链 init→run-machine→（模拟角色交付）→machine_gates 自动全绿→ledger（幂等防重/缺产物拦截均验证）。

**热门范文喂养风格锚点（范文供给侧闭环）**：
5. 新增 `scripts/build_style_bank.py`：从共享热书语料库（FANQIE_HOT_DIR，默认 corpus/fanqie-hot；crawl_fanqie.py --rank 抓取或自备，禁止抓进书工作区）按文笔信号自动筛段（对话占比带/身体词密度/短句节奏/具体数字 + 禁词惩罚），七类场景启发式归类（对峙/打脸/交易/情绪/烟火/战斗/钩子）并按关键词规则标注赛道与文风调性（幽默/热血/温情/悬疑），产出 novel/style-bank.json（每场景 Top-N、单段 ≤220 字、保留溯源）；context-pack §6b 三层注入——文风范文×2（章纲调性信号触发，如幽默章主要学幽默写法，同赛道优先）> 同赛道范文×2（相似类型语法，本书赛道自 book-config「类型：」行判定）> 通用范文补足，单书 ≤1 条。
6. build_context_pack 新增 §6b「热门范文注入」：style-bank 按本章大纲 BM25 检索 top-3 注入（无银行优雅缺席）；TRIM_ORDER 插入 6b。novelist 写作条款同步——学镜头呼吸、禁抄词句。
7. team-lead 段审新增「范文银行换血」例行步骤（抓取→提炼）；版权约束：短段 few-shot 用途+溯源标注。

**回归**：check_all 15/15 全绿；§6b 注入与缺席两态均过管线自检；demo 语料验证后已清理。

**新增文件**：`scripts/build_style_bank.py`。变更：`SKILL.md`、`README.md`、
`agents/{novelist,fanqie-novel-team-lead}.md`、`scripts/{orchestrator,build_context_pack}.py`。

### v1.3.7 · 2026-08-25 · 自定义档协议 + 第二书全流程实战修复

**MODEL_PROFILE 泛化（OX 档支持）**：
1. book-config.template §〇 新增「自定义档协议」：非 DS/HY/MIX 值视为自定义档，须内联三件套（身份覆写/认知约束/文笔契约），等效内置分支执行；缺失才回落通用层。
2. novelist.md 读档前置同步：自定义档 → 执行内联三件套。

**第二书《死者备注》（novel-bz/）三章全流程实战——多书并存暴露并修复 4 个脚本缺陷**：
3. `check_character_state.py` 忽略 --book-dir 静默检查错书 → _book_dir() 支持 CLI 显式书目录。
4. `check_chapter_wordcount.py` 遇 --book-dir 崩溃（值被当位置参数）+ 字数配置读错书 → 同族修复。
5. `check_timeline_math.py` 零事件新书误 FAIL → 无已发布章节时放行。
6. 在途章豁免：流水线 machine_gates 先于 ledger 台账步，最新章摘要/时间线未登记属正常 → 两脚本改为 WARN（仅最新章豁免，历史章缺登仍 FAIL）。

**orchestrator ledger 加固（实战驱动）**：首条摘要插入表头分隔行后；timeline 同章重跑幂等更新；坏 diff 写库前拦截实测生效。

**回归**：《死者备注》ch001-003 全部 published；check_all 15/15 全绿；
对话占比 27.5%/30.8%/30.4%；字数全部达标；editor 88/88/87、reader 均分 8.6/8.8/8.7 全过线。

### v1.3.8 · 2026-08-25 · 路线图执行 + 双书复检（v4）

1. 新增 `scripts/cost_estimate.py` 成本基线估算器——实测《死者备注》¥0.074/章全量双门，推翻旧「成本不成立」结论。
2. team-lead 降级模式新增 T-8 空返回治理协议（落盘断言+重试≥2+失败升级）。
3. 范文银行冷启动完成：8 本在榜热书 → 7 类场景 × 52 条范文；§6b 注入实测；标题泄漏修复。
4. mine_self_templates 书目录从 --all 路径自动推断（多书防串台）。
5. 全量复检报告 `skill-quality-audit-v4.md`：双书 15/15×2 全绿；四维分析+剩余 7 问题清单（含修法与工作量）。
