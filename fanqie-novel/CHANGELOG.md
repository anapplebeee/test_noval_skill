# CHANGELOG · fanqie-novel

> 完整版本记录（原 SKILL.md 文末「版本记录」整段迁移至此，不进常驻上下文）。
> 当前版本：v1.5.3（详见本文件末）。

---

### v1.5.3 · 2026-09-01 · 依《消费返利》实稿校准（手艺自述 / 物件锚题 / punch 语感带）

> 基于 `books/xiaofei-fanli` 前三章点评：18 项机器门禁全绿，但暴露 4 类「门禁测不出、读者会出戏」的问题。

1. **手艺自述泄漏（HARD）**：正文出现「打脸不需要…/观众反应三件套」等门禁术语。  
   - `check_template_density.py` META 新增 3 组 pattern  
   - `agents/novelist.md` 硬红线 + 交稿自检清单  
2. **物件锚题合法化**：「十二块的蒸饺」「交回工牌那天」不再被 opening_retention 误报。  
3. **punch 语感带**：`check_craft_metrics` 无主型时读 `PACING_TONE=punch` → 带 A(11-18)，短句流不再被 14-26 误伤；并从章节目录父级自动解析书根。  
4. **面板数字自洽**：novelist 自检清单增加；实稿 002/003 情报模块 312 vs 累计 218 倒挂已改。  
5. **实稿修正**：ch3 手艺段改纯现场叙述；ch2 情报进度与累计对齐。

---

### v1.5.2 · 2026-09-01 · 门禁可信度 P0（fail-closed / 跨书隔离 / 失败传播）

> 对应审计 P0-2~P0-5 核心项；负向测试 `scripts/_test_fail_closed.py` 12/12 通过。

**orchestrator.py**：
1. PASS 判定重写：禁裸词「通过」；「未通过/不通过/FAIL」优先判失败；人审须精确 PASS/已通过且无负向词。
2. `--force` 必须非空 `--note`（退出 2），禁止无审计强制放行。
3. 写操作（init/advance/run-machine/ledger/cost）强制显式 `--book-dir` 或 `FANQIE_BOOK_DIR`。
4. `run-machine` 区分 need_llm / fail：机器门禁失败返回 1，不再伪装成「停在待办」。
5. timeline.json 缺失 → ledger 校验失败（原静默放行）。

**batch_advance.py**：
6. 默认**首错即停**，有失败返回 1；`--continue` 才续跑。
7. 强制显式书目录；`_adv_force` 拒绝空 note。

**run_director_validation.py**：
8. 硬闸以 check_all/build_book_audit **退出码**为准；失败不再写「本书验证已通过」。

**check_all.py**：
9. 未知 `--*` 参数退出 2（曾静默忽略 `--book-dr` 后用默认路径假成功）。

**build_book_audit.py**：
10. 兼容 warnings/hits/results/findings/errors/chapters_with_issues；rc≠0 且零 findings → ERROR 工单。
11. 要求显式 book-dir。

**build_context_pack.py**：
12. 要求显式 book-dir，禁止静默写入错误的 `novel/`。

**新增**：`scripts/_test_fail_closed.py`（未通过/拼错参数/无 book-dir/force 无 note/all_ok=false 回归）。

---

### v1.5.1 · 2026-09-01 · 主笔瘦身 + 长篇加载纪律

**问题**：`agents/novelist.md` 42KB / 472 行，且列出 28+ 个「须参考」档案——约束过载诱发合规腔，长篇续写时挤占 context-pack 注意力。

**改动**：
1. `agents/novelist.md` 重写为 **工作卡**（~6.7KB / 103 行）：固定顺序、动笔十律、双稿协议、交付自检、HARD、按需加载表、卡文三拍、长篇要点。
2. 对话五类模板、语言/微观细则、模型分支摘要下沉 `references/novelist.md` 附录 A–D。
3. `SKILL.md` 增加**加载纪律**：每章强制仅 context-pack + 工作卡 + book-config 切片；禁止一次灌 20+ 档案。

**长篇可用性结论（自检）**：
- 写作路径清晰：pack → 剧情稿 → 语言稿 → 台账 → 双门。
- 连续性靠 context-pack（实测 13–21KB/章）+ 状态机/伏笔/时间线，不靠堆 agent 提示词。
- 中段/卷末/人物弧仍可按需读 42/08/45 号，不常驻。

**未改**：architect 22KB / team-lead 25KB 仍偏厚（编排层，非单章写作热路径）；工程 P0（假通过/跨书）另册。

---

### v1.5.0 · 2026-09-01 · 热门创作层校准（题材 Profile / HARD·WARN / 去单书化 / 审美保护）

> 基于 `analysis/skill-ai-novelist-audit-2026-09-01.md` 的创作能力优先项（P0-6/P0-7/P1-1~P1-4 部分落地）。工程门禁可信度（假通过/跨书串写）另册继续。

**新增档案**：
1. `references/45-creative-routing-and-guardrails.md`（能力 58）：意图路由表、核心阅读承诺五轴（成长/关系/谜题/氛围/群像）、Profile 五维、HARD/WARN 唯一口径、证据卡、对话行动审查、人物弧四件+关系多轴、审美保护闸、作者终裁权。

**SKILL.md**：
2. 合规 frontmatter（仅 name/description）；意图路由；规则优先级七级；HARD/WARN 分层；题材 Profile；作者终裁；对话/读者门/钩子链改为 Profile 可裁决。

**novelist 净化**：
3. 移出单书私有规则（怪→怪物、守夜人、灾变掉落、女主护短当场化等）；改通用原则 + Profile 驱动。
4. 章末钩子：punch/mystery 双悬念为缺省，cozy/悲剧/用户点名无钩合法。
5. 对话场景规划与占比：按 CORE_PROMISE，禁止为过线硬补寒暄。
6. 装置（系统）戏：DEVICE=none 合法；词密度按 32 号分档。
7. 创作铁律补「审美保护」；交稿自检标注风格 WARN 不盲修。

**档案校准**：
8. `35-dialogue-rhythm.md`：占比从「ch1-3 硬线」降为诊断 WARN；审查重点改对话行动。
9. `05-payoff-curve.md`：情绪价值两轴；补关系/谜题/氛围子集；钩子按 Profile。
10. `08-character-design.md`：弧光四件 + 关系多轴。
11. `book-config.template.md` §一.2 题材 Profile + 受保护资产。

**角色与脚本**：
12. `fix-agent.md`：审美保护闸（保护清单/允许不改/WARN 不硬补）。
13. `reader.md`：强制 synthetic 标注；无真实数据禁完读率/均订/排名；editor 不得一句覆盖 FAIL。
14. `check_dialogue_ratio.py`：默认 WARN（退出 0），`--strict` 才 HARD；check_all 描述同步。

**验收（本轮）**：
- 对话占比脚本默认不再使 check_all 因低对话硬失败。
- 无 CP / 无系统 / 独处低对白 在档案层不再被写成硬违规。
- 单书人名与「守夜人」类案例从公共 agent 正文移出。

---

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
9. **数值口径收敛到唯一数值源**：对话占比统一为「前 3 章每章 ≥25% 文戏硬线、全书均值参考 30-50%」；字数红线全部改为引用 book-config §八；金手指亮相统一「≤1000 字亮相、1500 字内首轮演示、2500 字外 FAIL」；比喻预算默认 ≤3/章（HY/GPT 明喻 ≤2 走模型契约）；省略号「模式 A 放宽 10-20」落档 35 号 §一；AI 高频词残留的「零容忍」旧表述清除；writing-craft 禁词快查补全 7 词。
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
1. **摘要注入断裂（二次复现的 P0）**：`recent_summaries` 兼容 `| N |` / `| chN |` 双格式；台账存在疑似数据行但解析为 0 行 → **fail-loud 显式报错退出**，拒绝静默降级。
2. 摘要节自带台账表头（新增 `summaries_header`），消除无表头裸行。
3. **人物卡零内容截断**：`summarize_markdown` 升级为 H2/H3 双层独立预算——修复同一 H2 下靠前小节吃光行数配额、后续角色整节丢失（铁蛋叔案例）；截断注记列出被丢弃小节标题清单。
4. **伏笔表噪音行**：新增 `_is_meta_foreshadow_row` 过滤说明行/占位行（"章｜涉及伏笔"、"（待正文后登记）"类不再以伪造紧迫度 🟢 注入任务清单）。
5. **大纲切片孤儿行**：切片起点落在表格中间时向前回溯到表头行。

**管线自检门禁（新 · P0）**：
6. 新增 `scripts/check_context_pack.py` 五项检查（摘要注入完整性 / 伏笔噪音 / 孤儿表格块 / 零内容截断小节 / 顶层节号唯一），并入 `check_all.py` 成为**第 12 项**。

**口径对齐（中优）**：
7. `anti-ai-flavor.md` 「不是X——是Y」配额两处矛盾口径统一：默认红线 =≤2 次/章（与 SKILL.md 四层表、check_template_density CHAPTER_HARD 一致）；放宽至混合线 ≤10 仅限 book-config §九.7 风格契约显式登记后生效。
8. `agents/editor.md` 风格锚点自动捕获的执行者 "engineer"（团队中不存在该角色）→ proofreader/editor。

**回归验证**：《市井签到》ch003 包重建后五项检查通过；check_all 12/12 全绿；fail-loud 判据单测通过（坏格式=True / 纯表头新书=False / 正常数据=False）。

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
4. 新增第 13 项 `scripts/check_summary_quality.py`：摘要台账质检（表头契约/列数一致/必填非空/信息量下限/章号连续/chapters 对齐）。
5. 新增第 14 项 `scripts/check_timeline_math.py` + `novel/settings/timeline.json`：日期算术闭合、时序单调、章节覆盖、bible §九交叉对账、周几标注校验。
6. 新增第 15 项 `scripts/check_money_ledger.py` + `novel/settings/money-ledger.json`：anchor 数值锚点跨章漂移检测 + flow 流水自期初全链复算 + 身份量级告警（联动 38 号档案）。首条流水不校验的盲区经负向实测后修复（balance_key 锚点作期初）。

**流程控制权交给代码（E-2/E-3 → orchestrator）**：
7. 新增 `scripts/orchestrator.py` 确定性单章状态机：`new→pack_ready→drafted→language_pass→machine_gates→editor_gate→reader_gate→proofread→ledger_committed→published` 十阶段串行流转，逐步产物校验（fail-loud）、禁止跳阶段、run manifest 落盘 `novel/runs/chNNN-status.json` 支持断点续跑。台账步未完成不得 committed/发布。

**双稿分离落地（P1-4 → 两次真实调用）**：
8. `agents/novelist.md` 双稿硬化：Pass 1 剧情稿（禁文笔规则）落盘 `novel/reports/chNNN-draft-plot.md`；Pass 2 语言稿（喂范文重写）落盘正文；语言稿 diff 即执行证据。新增交稿前自跑 check_all 条款。
9. `agents/fanqie-novel-team-lead.md` 每章循环接入 orchestrator 流转点；台账三件套扩为四件套（+timeline.json 登记）；段审新增套路挖掘例行步骤。

**回归验证**：《市井签到》check_all **15/15 全绿**；三个新门禁正负双向实测通过；orchestrator 全生命周期实测通过；挖掘工具实测 3 章输出均为剧情实体或真候选。

### v1.3.3 · 2026-08-25 · 文笔供给侧切换 + 中程检索 + 评审异源化

> 按 skill-quality-audit-v3 路线图执行：上一轮修好「记住」与「不算错账」，本轮动「写得更好」。

**novelist 提示词分层瘦身（P2-6）**：
1. 新增「两层执行纪律」：动笔层 = 10 条原则（明确禁止边写边心算数字）；机器层 = 数字全部下沉脚本执法。
2. 「语感实证参数」「文学能力红线」「文笔基准八条#2」全部去数字化：原则与改例留在提示词，‰/占比/分布口径唯一来源改为脚本。
3. **新增 `scripts/check_craft_metrics.py`（WARN-only 报告器）**承接下沉数字：均句长/句长光谱/连续同型句/身体词密度/话轮均长/明喻计数。
4. novelist「交稿前机器自检」扩为两道：check_craft_metrics（软基线酌情自修）+ check_all（硬红线必须全绿）。

**BM25 中程记忆检索（P2-1）**：
5. build_context_pack.py 新增 §9「中程记忆检索」：对摘要台账 + 人物卡 + 卷结算建 CJK 二元组 BM25 索引（纯标准库），query=本章大纲切片，top-4 注入。
6. 实测：ch004 包召回王婶/赵鹏飞/苏晓芸人物卡等大纲相关历史，管线自检五项通过。

**评审异源化 + 探索预算制度化（P2-7）**：
7. book-config.template §〇 新增「异源评审」配置（开=去AI味复审强制换模型族，无法换则新会话+温度≥0.8 重评并标注）。
8. book-config.template §〇 新增「探索预算」（默认每卷 1 章，低分过闸实验章+作者终裁背书+负回流冻结条款）；team-lead 批量闸口接入探索预算豁免。

**回归验证**：check_all 15/15 全绿；context-pack-ch004 含 §9 且五项自检通过。

### v1.3.4 · 2026-08-25 · 写前预检门禁 + 评分稳定性 + 成本可见化

**写前预检（P1-1）**：
1. 新增 `scripts/check_outline_vs_ledger.py`：章纲行 × 三台账确定性矛盾检测。
2. 接入 `orchestrator.py` pack_ready 校验器：预检 FAIL = 拒绝进入本章生产。
3. 实测即抓到真实缺口：铁蛋叔（F-003 持有人、ch7 章纲点名）未登记进状态机。

**评审稳定性工程（P2-1）**：
4. editor.md 新增「评分稳定性协议」：关键章十维 3 次采样取中位数。

**风格锚点银行闭环（P1-4 收尾）**：
5. team-lead 新增自动入账条款：fix-agent 修订对 + proofreader 清场抽段双通道喂 ingest_style_anchor.py。

**成本可见化（断层 4 最小落地）**：
6. orchestrator 新增 `cost` 子命令：记录每章 tokens/calls，≥80% 告警、≥100% 拒绝继续。

### v1.3.5 · 2026-08-25 · 收尾批次：beat 保真检测 + 节号命名空间 + 配置强制条款

**章纲→正文保真（P2-4）**：
1. 新增 `scripts/check_beat_coverage.py`：从分章概要表提取本章语义段，段内任一二元组在正文命中即算落点，输出未落点段落。
2. 解析健壮化两连修（负测驱动）。
3. 实测：ch1=83% / ch2=80% / ch3=75%。

**节号命名空间（P2-9）**：
4. build_context_pack 新增 `_namespace_slice`：book-config/风格指南切片标题降级加【配置】/【风格】前缀。

**配置强制（P2-10）**：
5. architect.md book-config 生成条款硬化：§〇 MODEL_PROFILE 必须显式填写。

### v1.3.6 · 2026-08-25 · 流水线驱动器 + 热门范文银行

**流程固化到代码（orchestrator 升级为流水线驱动器）**：
1. 新增 `run-machine --chapter N`：自动执行当前章全部机器可完成阶段，停在第一个 LLM 待办前打动作卡。
2. 新增 `queue`：扫描全部 run manifest 输出整块待办总览。
3. 新增 `ledger` 台账步一条龙：state diff 合入 → 摘要入表 → timeline.json 事件登记 → check 复算通过才 advance。
4. 实测：ch004 全链 init→run-machine→machine_gates 自动全绿→ledger（幂等防重/缺产物拦截均验证）。

**热门范文喂养风格锚点**：
5. 新增 `scripts/build_style_bank.py`：从共享热书语料库按文笔信号自动筛段。
6. build_context_pack 新增 §6b「热门范文注入」。
7. team-lead 段审新增「范文银行换血」例行步骤。

### v1.3.7 · 2026-08-25 · 自定义档协议 + 第二书全流程实战修复

**MODEL_PROFILE 泛化（OX 档支持）**：
1. book-config.template §〇 新增「自定义档协议」。
2. novelist.md 读档前置同步。

**第二书《死者备注》（novel-bz/）三章全流程实战——多书并存暴露并修复 4 个脚本缺陷**：
3-6. check_character_state / check_chapter_wordcount / check_timeline_math 多书 --book-dir 修复；在途章豁免。

### v1.3.8 · 2026-08-25 · 路线图执行 + 双书复检（v4）

1. 新增 `scripts/cost_estimate.py` 成本基线估算器。
2. team-lead 降级模式新增 T-8 空返回治理协议。
3. 范文银行冷启动完成：8 本在榜热书 → 7 类场景 × 52 条范文。
4. mine_self_templates 书目录从 --all 路径自动推断。
5. 全量复检报告 `skill-quality-audit-v4.md`：双书 15/15×2 全绿。

---

### v1.4.1 · 2026-08-30 · 商业化差距补齐（G1-G6）+ SKILL.md 拆分

> 基于 `analysis/skill-gap-audit-2026-08-30.md` 的 13 项路线图执行。

**评审执行者隔离（G1）**：
1. `agents/editor.md` / `agents/reader.md` 新增「独立评审会话铁律」：独立子会话、不传 novelist scratchpad、引用须 `check_evidence_citations.py` 核验、异源优先。
2. 新增 `scripts/check_evidence_citations.py`：解析评审报告引用片段回正文精确匹配，编造即 FAIL。

**分层记忆（G2）**：
3. 新增 `scripts/build_memory_tiers.py`：L2 卷级主干合成 + L3 全书主干滚动合并封顶 8K，book-config「锁定」情节点永不压缩；供 build_context_pack §5d 中程主干注入。

**钩子治理从事后改事前（G3）**：
4. 新增 `scripts/build_hook_agenda.py`：写前从伏笔台账生成 `novel/hook-agenda-chNNN.md` 推进/回收排程。
5. 新增 `scripts/check_hook_agenda.py`：写后比对议程 vs 实际执行，到期未处理告警（--strict FAIL）。

**质量趋势（G4）**：
6. 新增 `scripts/check_quality_trend.py`：借 CED 口径输出滚动趋势 + 中段专项。
7. 新增 `scripts/check_ledger_sync.py`（启发式）：正文金额表述但金钱账本无对应章条目 → 漏更告警。

**合规产出物（G5）**：
8. `book-config.template.md` 新增 §二十 AI 参与度声明；`apply_chapter_diff.py` 自动记 `novel/ai-involvement.md`（可举证人工参与度）。
9. 新增 `scripts/check_ai_disclosure.py`：提交前必跑，声明缺失 → 阻断。

**熵信号预警（G6）**：
10. 新增 `scripts/check_entropy_hotspots.py`：字符级 n-gram 熵扫描高熵段落，唯一事中预警。

**一键化 + 体检修复**：
11. 新增 `scripts/run_chapter_pipeline.py`：build_context_pack → 写作 → check_all → gap 门禁 一键串联。
12. `check_skill_health.py` 扩扫描范围（references/*.md / COLLABORATION-*.md / COORDINATION.md 活语句），消除门禁计数假阴性；修 COORDINATION.md:95 五维/十维口径。
13. 删 `auto_captcha.py` / `build_pua_mapping.py` / `fanqie_charset.json`（反爬/PUA 字体映射，合规风险）。

**结构瘦身（D3）**：
14. `SKILL.md` 由 671 行拆至 147 行常驻（红线速查 + 18 项门禁表 + 索引指针）；版本记录迁出独立 `CHANGELOG.md`；能力索引 / 阶段详细档案清单迁出 `references/SKILL-annex-capabilities.md` 与 `references/SKILL-annex-stages.md`。常驻上下文约降 70%。
