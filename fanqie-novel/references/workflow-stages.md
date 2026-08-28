# 7 阶段工作流

> 本文档为 skill 全流程编排说明。各阶段责任人、输入输出、参考文件如下。

## 流程总图

```
阶段 1 ────→ 阶段 2 ────→ 阶段 3 ────→ 阶段 4 ────→ 阶段 5 ────→ 阶段 6 ────→ 阶段 7
项目立项      全书规划      单卷规划      章节规划      正文创作      质量检查      更新资料库
(architect)  (architect)  (architect)  (architect)  (novelist)   (editor/     (architect+
                                                                    reader/      editor+
                                                                    proofreader) novelist)
```

## 阶段 1 · 项目立项

**责任人**：architect（架构师）
**输入**：作者想法/需求描述 + **原创样文 1-2 段**（供小说家学习句长、信息密度和叙事距离）
**输出**：`novel/settings/book-config.md`（初始版本，小节以 `references/book-config.template.md` 为准：§〇 MODEL_PROFILE ~ §十九，含 §二字数红线、§九.7 风格契约、§十九 CREATIVE_STRATEGY 档位）

**执行清单**：
- [ ] 判断读者与赛道（→ 01-story-design + **26-category-craft.md 分类模板卡（附录 D 八赛道）**：选定主赛道+副赛道，按其前 3 章结构/爽点密度/读者雷点对齐）
- [ ] 提炼四要素卖点（→ 01-story-design）
- [ ] 差异化检查（→ 01-story-design）
- [ ] 长篇适配性检查（→ 01-story-design）
- [ ] 输出**热榜拆解报告**（→ 14-hot-rank-dissection.md，存 `novel/hot-rank-report.md`，作为卖点压力测试与开篇基线输入）
- [ ] **开书前热书调研（实时联网·新增·2026-08-12）**：抓目标赛道**当前**榜单前 10（禁编造，失败标注 [未获取]），选 **2-3 本对标**（≥1 本连载新书，可选 1 本缺陷反例）→ 全量章名序列做节奏可视化 + 精读前 10 章产出**四维学习卡**（架构/写作技巧/节奏/剧情推进，每书「可偷 1 条 / 必避 1 条」），存 `novel/hot-rank-report.md` 并落 book-config（语感/节奏/章名规范）；流程见 `41-pre-book-research.md` §一
- [ ] **近 5 年热梗采集（新增·2026-08-12）**：跑 `scripts/fetch_hot_memes.py` + 人工补充 → 候选过**筛选五问**（读者懂吗/场合对吗/时效内吗/人设匹配吗/审核能过吗）→ 入库 book-config §十六 热梗快照；规范见 `41-pre-book-research.md` §二
- [ ] **同类型热书对标审计（新增·2026-08-06）**：选定赛道后，从热书语料/榜单选 **2-3 本同类型代表作**（如都市系统流选战神赘婿+系统流+对应女频情感线），跑量化对比（句长/对话%/面板密度，对照 `26-category-craft.md` 量化基线）+ 精读前 3 章产出**七维差距清单**（对照 `31-weak-vs-hit-audit-v2.md`：转折点位置/任务赌注/打脸观众反应/护短当场化/钩子类型/角色收敛/章名事件题），差距清单随立项书存档；**前 3 章大纲未过对标不得进入阶段 2**
- [ ] **开篇多版 PK（新增·2026-08-03）**：产出 Ch1 开头 **≥2 版**（每版 300-500 字，切入方式不同——直接冲突版/悬念版/人设反差版/金手指首亮版，任选 2-3 种），由 reader 门盲评投票，胜者继续，败者留存备选
- [ ] 输出项目立项书
- [ ] 收集并归档样文（→ `novel/settings/style-sample.md`）

## 阶段 2 · 全书规划

**责任人**：architect
**输入**：项目立项书
**输出**：全书主线目标 + 卷纲目录 + 角色卡 + 升级路线 + 伏笔计划

**执行清单**：
- [ ] 建立五层结构模型（→ 03-plot-structure）
- [ ] 设计主角七要素（→ 08-character-design）
- [ ] 建立全书升级路线（→ 08-world-system）
- [ ] 设计金手指平衡（→ 08-world-system §三）
- [ ] 建立期待管理台账（→ 04-expectation-management）
- [ ] 设计核心反派（→ 08-character-design §三）
- [ ] 建立重要配角（→ 08-character-design §二）
- [ ] 规划主要伏笔（→ 03-plot-structure 隐藏线索规则）

## 阶段 3 · 单卷规划

**责任人**：architect
**输入**：全书规划 + 上一卷结束状态
**输出**：本卷卷纲（填入 03-plot-structure 卷纲模板）

**执行清单**：
- [ ] 填写卷纲模板全部 9 项
- [ ] 更新期待管理台账（→ 04-expectation-management 承诺-阻碍-兑现表）
- [ ] 规划本卷爽点分布（→ 05-payoff-curve 分级表）
- [ ] 去重检查：本卷冲突类型与前卷是否重复 ≥ 3 次
- [ ] 检查本卷是否至少兑现 1 条大期待
- [ ] 确认卷末钩子是具象的、可预期的新问题

## 阶段 4 · 章节规划

**责任人**：architect
**输入**：卷纲
**输出**：章节卡（每章的目标/冲突/信息/情绪变化/钩子）+ **场景约束卡**

**执行清单**：
- [ ] 本章目标与卷目标的关系是否清晰？
- [ ] 前 3 章专项检查（→ 37-golden-chain.md 附录 A）
- [ ] 每章是否满足"至少一种变化"（→ 06-chapter-rhythm）
- [ ] 章末钩子类型是否符合强度要求（前 10 章必须强钩）
- [ ] 与上章钩子是否衔接（→ 06-chapter-rhythm 承接规则）
- [ ] 是否为"质疑→证明→认可"的同构打脸？（→ 05-payoff-curve 去重）
- [ ] 本章是否有至少一个新信息或一个主动选择？

### 场景约束卡（每次写作前提供给小说家）

```
任务：（续写/重写/润色）
视角：（第几人称，跟谁）
场景目标：（本次要达成什么）
冲突：（什么力量阻碍）
人物声音：（关键人物的说话方式关键点）
风格：（关键词，如 克制/写实/冷幽默）
禁用：（心理独白/抒情比喻/结尾升华 等）
长度：（目标字数范围）
结尾变化：（场景结束时发生了什么不可逆的改变）
```

## 阶段 5 · 正文创作

**责任人**：novelist（小说家）— 调用 LLM 生成本章正文
**输入**：章节卡 + 上章正文 + `novel/context-pack-chNNN.md`（由 `scripts/build_context_pack.py` 生成：book-config 切片 / 上章尾 / 最近摘要 / 开放伏笔紧迫度 / 人物卡压缩 / 风格指南 / 大纲窗口）+ 本章需要承接的三件事
**输出**：本章正文（`.md` 文件）

**执行清单**：
- [ ] **第一遍·初稿**：保证剧情成立——场景设计六问 → 从事件进入 → 对话与动作交替 → 落点在变化上
- [ ] **第二遍·去 AI 味复核**：专门删空泛解释、套路动作、段尾升华（→ references/novelist.md 第三步 10 项复核清单）
- [ ] **第三遍·编辑自检**：视角稳定 / 动机可推断 / 场景有变化 / 事实一致 / 文风匹配（→ references/novelist.md 第四步）
- [ ] 保持文风一致（→ 10-language-craft §一）
- [ ] 执行具体化表达（→ 10-language-craft §二）
- [ ] 执行网文可读性检查（→ 10-language-craft §三）
- [ ] 战斗场景专项（→ 08-character-design 战斗节奏规则）
- [ ] 对话破碎化（→ 08-character-design §四）
- [ ] 配音可读性留意（→ 13-audio-readability.md；初稿时只需规避同音歧义/超长句，全项检查由阶段 6 校对执行）
- [ ] 确认章末钩子是有效钩子（→ 05-payoff-curve 断章 8 类型）

## 阶段 6 · 质量检查

**责任人**：
- editor（编辑）：红线扫描 + 十维评分 + 反模板审计
- reader（读者）：盲评 + 完读率预估
- proofreader（校对）：三校（逐字对校/本校互证/他校审订）

**工具**：
- 机器门禁脚本（check_all.py 聚合 11 项 + check_tag_alignment，清单见 SKILL.md 机器门禁表）
- editor 算法预审模式（推荐评估前必跑）

**执行清单（editor）**：
- [ ] 先跑 check_all.py 全量脚本（强制前置，未运行不进十维评分）
- [ ] 章首 100 字时间锚检查（跨日标记在场；无时间推进则跳过）
- [ ] 灾难/突发事件首日制度性台词检查（"连夜/临时"感 vs "上礼拜/惯例"成熟腔；具体小时阈值按 book-config 时间线配置，未配置则人工判断）
- [ ] 七类反模板专项审计（→ references/editor.md）
- [ ] 红线扫描（通用 + 模型专属双通道）
- [ ] 期待兑现检查（→ 04-expectation-management）（每卷评审时）
- [ ] 章节结构查重（→ editor.md §反模板专项审计·章节结构查重）
- [ ] 数值与算术审计（→ editor.md + 脚本输出）
- [ ] 场景空间审计
- [ ] 常识审查
- [ ] 配角降智审查
- [ ] 节奏健康度检测（→ 06-chapter-rhythm）
- [ ] 十维评分

**执行清单（reader）**：
- [ ] 22 条反模板盲评清单（→ references/reader.md）
- [ ] 完读率预估
- [ ] 拉新与传播评估（关键章追加）

**执行清单（proofreader）**：
- [ ] 一校·逐字对校：人名/术语/数字统一 + 病句/错别字/标点/格式
- [ ] 二校·本校互证：伤情台账（`check_injury_ledger.py`：部位×章聚合，3+ 章无恢复→飘移）+ 伏笔台账（`check_foreshadow_ledger.py`：超窗/失同步）+ 机制进度（解锁 ≤2 章兑现）+ 人设越位（职权/认知/能力/语气/情报五线）
- [ ] 病句扫描（`check_dangling_verb.py`：强及物动词悬空 / 话题悬空 / 动宾搭配；叙述句命中退回，对白内命中人工确认）
- [ ] 对话占比（`check_dialogue_ratio.py`：文戏章 25%-60%，战斗章豁免 15%）
- [ ] **安全审核预检**（跑 `scripts/check_sensitive_words.py`，命中必须清零；提交签约/评估/上架前必跑，安全审核不通过不计评估次数）
- [ ] 三校·他校审订（文本+配音：朗读测试 + 微调文字质感 → 13-audio-readability.md 八项检查；前 3 章与首秀期章节全项过检）

## 阶段 7 · 更新资料库

**责任人**：architect + editor + novelist
**输入**：通过质量检查的本章正文
**输出**：更新后的各台账文件

**执行清单**：
- [ ] 生成本章摘要（→ 09-continuity-tracking §二 章节摘要模板）
- [ ] 更新人物卡状态（→ 人物状态变更）
- [ ] 更新时间线（是否有跨日/时跳）
- [ ] 更新道具与技能表（获得/消耗/升级）
- [ ] 更新伏笔台账（新埋 + 回收；主线谜题每 5–10 章给阶段性线索）
- [ ] 更新伤情台账/人物卡伤情字段（新伤 + 恢复节点，匹配治愈系上限设定）
- [ ] 更新金手指机制账本（进度/解锁条件/兑现章）
- [ ] 更新角色状态机（`novel/state/characters.json`：novelist 提交本章 state diff，editor 核验后 architect 合入；身体/情绪/目标/关系/秘密逐项更新，无变化也要在章节摘要登记）
- [ ] 更新期待管理台账（新承诺 + 已兑现）
- [ ] 更新未解决问题清单
- [ ] 检查是否有超过 30 章未回收的伏笔或超过 5 章未推进的期待（`check_foreshadow_ledger.py`）
- [ ] 如触发卡文，运行 15-card-diagnosis.md

---

## 各阶段与能力模块的对应关系

| 阶段 | 参考文件（编号=能力编号） |
|------|--------------------------|
| 1 | 01-story-design / **14-hot-rank-dissection** |
| 2 | 03-plot-structure / 04-expectation-management / 08-character-design / 08-world-system |
| 3 | 03-plot-structure / 04-expectation-management / 05-payoff-curve |
| 4 | 37-golden-chain / 06-chapter-rhythm / 05-payoff-curve / 42-mid-end-craft（中段/结尾章大纲） |
| 5 | 08-character-design / 10-language-craft / anti-ai-flavor / 13-audio-readability（留意）/ 42-mid-end-craft（中段/结尾章写作） |
| 6 | editor / reader / proofreader / 脚本 / 05-payoff-curve / 06-chapter-rhythm / 13-audio-readability（配音校审）/ check_sensitive_words.py（安全审核预检） |
| 7 | 09-continuity-tracking / 15-card-diagnosis |

## 必备 vs 进阶 能力对照

| 优先级 | 能力编号 | 实现状态 |
|--------|---------|---------|
| **必备** | 01 卖点设计 | ✅ 01-story-design.md |
| **必备** | 37 开篇黄金链（含原 02 开篇设计） | ✅ 37-golden-chain.md |
| **必备** | 03 卷纲章纲 | ✅ 03-plot-structure.md |
| **必备** | 04 期待管理 | ✅ 04-expectation-management.md |
| **必备** | 05 爽点兑现 | ✅ 05-payoff-curve.md |
| **必备** | 06 节奏断章 | ✅ 06-chapter-rhythm.md |
| **必备** | 08-11 人物塑造 | ✅ 08-character-design.md |
| **必备** | 15 连续性检查 | ✅ 09-continuity-tracking.md + check_all 脚本门禁 |
| **必备** | 18 文风保持 | ✅ 10-language-craft.md |
| **必备** | 19 具体化表达 + 去 AI 味 | ✅ 10-language-craft.md §二 + anti-ai-flavor.md |
| **进阶** | 12 世界规则 | ✅ 08-world-system.md |
| **进阶** | 13 升级体系 | ✅ 08-world-system.md |
| **进阶** | 14 金手指 | ✅ 08-world-system.md |
| **进阶** | 16 章节摘要 | ✅ 09-continuity-tracking.md |
| **进阶** | 17 卡文诊断 | ✅ 15-card-diagnosis.md |
| **进阶** | 21 书名/简介 | ✅ 11-market-fit.md |
| **进阶** | 22 读者反馈 | ✅ 11-market-fit.md |
| **进阶** | 23 配音可读性 | ✅ 13-audio-readability.md |
| **进阶** | 24 热榜拆解 | ✅ 14-hot-rank-dissection.md |
