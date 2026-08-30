# fanqie-novel skill 商业化差距诊断报告

> 视角：AI 小说家 × 工作流工程师
> 日期：2026-08-30 ｜ 范围：`D:\code\test_noval_skill\fanqie-novel`（v1.4.0）
> 性质：**诊断 + 方案**，不动任何源文件
> 与此前 `skill-full-audit-2026-08-28.md` 的关系：那份是**工程健康度**（能不能跑）；本份是**产品竞争力**（值不值得用、还差什么）

---

## 〇、一句话结论

**这个 skill 在工程深度上已经超过绝大多数商用产品**——18 道自动化门禁、带 schema 校验的状态 diff、伏笔/时间线/金钱/伤情四本台账、59 份实证档案，这些 Sudowrite / NovelCrafter 一类产品都没有做到这么细。

但它有三个**方向性**的缺口，靠继续加门禁补不上：

1. **多智能体是"角色扮演"不是真隔离** —— 同一模型在同一上下文里依次扮演 novelist/editor/reader，自己做自己审。这是架构缺陷，不是规则不够。
2. **记忆是扁平的，不是分层的** —— 有"最近 N 章摘要"但缺"卷级/全书级主干"的自动合成，写到 200 章后中段必崩（这一点有 ACL 2026 的论文背书）。
3. **只判"过/不过"，不判"趋势"** —— 18 道门全是二值门，没有累积性的错误密度指标，无法回答"这本书是在变好还是变坏"。

另外还有一项**合规风险**目前完全空白：各大平台已要求 AI 参与度标识，skill 里没有任何对应产出物。

---

## 一、业界现状：2026 年"可商用"到底长什么样

### 1.1 平台侧——边界已经划清，红线是"非真人自动化"

| 平台 | 官方态度 | 允许的 | 红线 | 处罚 |
|------|---------|--------|------|------|
| **起点/阅文** | 允许辅助，严禁代笔 | AI 辅助大纲 | 替代真人完成**核心内容产出** | 暂停推荐 / 撤榜 / 屏蔽 / 下架，每月公示 |
| **番茄** | 积极拥抱 + 严格排毒 | 大纲生成、续写扩写嵌入作家助手 | **批量创作** + 低质水文 | 2026-02 处置 855 账号；2026-07 拒绝签约 16 万本、清理 5.4 万本、处置 5621 账号 |
| **晋江** | 最严格 | 仅**校对级 / 要素级 / 粗纲辅助** 三种 | 任何形式 AI 代笔 | 锁章 / 黄牌 / 永久禁榜，VIP 文退还订阅 |
| 七猫 / 飞卢 | 中等 | 建议标注 | 纯 AI | 封禁 15 天 / 限流 7 天 |

来源：
- 起点《关于进一步加强对非真人自动化创作管理力度的公告》（2026-04）：https://so.html5.qq.com/page/real/search_news?docid=70000021_9886a8560b955552
- 番茄 2026-07 治理成果公示，同上文
- 16 家平台《网络文学行业反洗稿自律公约》（2026-04），同上文
- 各平台 AI 内容占比阈值与标注要求：https://ima.qq.com/wiki/?shareId=6a3fa344e70dddf78d50bfa3d3252504108ef84d18782fdc7107e578f6f8ffcc

**对 skill 的直接含义**：现在这套"AI 大量代笔正文 + 人工只在异常时介入"的批量闸口模式，在晋江是**明确违规**，在番茄属于被重点打击的"批量创作"灰色地带。**必须**增加"人工参与度"的可证明产出物，否则写得越好风险越大。

### 1.2 工具侧——三条技术路线

| 路线 | 代表 | 长篇能力 | 与 skill 的关系 |
|------|------|---------|----------------|
| **平台内置辅助** | 番茄作家助手、阅文妙笔、阅文 Claw 智能体 | 大纲 / 续写 / 爽点标记 / 逻辑检查，不做全书级状态管理 | skill 在这条线上**远超**它们 |
| **全自动量产** | 唐库（宣称 48 小时 500 万字）、炼字工坊（"一键 AI 消痕"） | 快，但正是平台打击对象 | **不建议对齐**，是非商用方向 |
| **工程化长篇架构** | InkOS（10 agent）、NovelCrafter（Codex + 时间线）、Continuum Flow（分层记忆） | 这才是"可商用"的正确形态 | **这是 skill 应该对齐的基准** |

来源：
- InkOS 10-agent pipeline 架构：https://dev.to/dylan_brown_4c803aefcfe51/building-an-autonomous-ai-agent-that-writes-novels-architecture-of-a-10-agent-pipeline-59pf
- Continuum Flow 分层上下文管理：https://bishalg.github.io/Continuum-Flow/context-management
- 平台与工具生态综述：https://wangwen666.com/post/179.html

### 1.3 学术侧——ConStory-Bench（ACL 2026 Findings）

这是目前唯一系统的长篇一致性基准，四条结论**全部可以工程化**：

| 发现 | 原文要点 | 对 skill 的可用性 |
|------|---------|------------------|
| 错误集中在**事实细节 + 时间**两个维度 | most common in factual and temporal dimensions | skill 已有 `check_timeline_math` / `check_money_ledger` / `check_numeric_consistency` ✅ **已覆盖** |
| 错误**倾向于出现在叙事中段** | tend to appear around the middle of narratives | skill 有 `42-mid-end-craft.md` ✅，但**没有中段专项的机器门禁** ❌ |
| 错误出现在 **token 级熵更高**的文本段 | occur in text segments with higher token-level entropy | skill **完全没有熵信号** ❌ —— 这是可脚本化的早期预警 |
| 自动化检查召回率**远超人工**（+3.2×，F1 0.678 vs 0.281） | superior recall over human judgment | 反向印证 skill 走"机器门禁"路线是对的 ✅ |

论文：Li et al., *Lost in Stories: Consistency Bugs in Long Story Generation by LLMs*, Findings of ACL 2026
- https://aclanthology.org/2026.findings-acl.410/
- https://www.emergentmind.com/papers/2603.05890
- 指标口径：**CED**（Consistency Error Density，每 10K 字错误数）+ **GRR**（Group Relative Rank）

---

## 二、能力对照矩阵

图例：✅ 已有且扎实｜⚠️ 有但薄弱｜❌ 缺失

| 能力 | 业界基线 | skill 现状 | 差距级别 |
|------|---------|-----------|---------|
| 结构化状态（人物/物品/金钱/知识） | InkOS 7 Truth Files | 四台账 + 状态机 + knowledge 边界 | ✅ 领先 |
| 状态更新用 **schema 校验的 delta** | InkOS Reflector → Zod JSON delta | `apply_state_diff.py` 带枚举校验 + 非法值拒绝 | ✅ 对齐 |
| 规划 / 写作分离 | 通用做法 | 七阶段 + 章节卡 + 场景约束卡 | ✅ 对齐 |
| 自动化质量门禁 | 少见（多数产品没有） | **18 道**，业界罕见 | ✅ 领先 |
| 去 AI 味 | 多数是"疲劳词表" | 四层分级 + 元文本 + 段落指纹 | ✅ 领先 |
| 语料实证 | NovelCrafter 无 | 149 本 / 558 万字 + 热书拆解档案 | ✅ 领先 |
| 成本可见化 | 少见 | `cost_estimate.py` | ✅ 对齐 |
| **执行者隔离**（防自审） | InkOS 独立 agent / 真团队模式 | 同会话角色切换 | ❌ **架构缺口** |
| **分层记忆**（L0-L3 递归摘要） | Continuum Flow 核心 | 扁平摘要 + 锚点追踪 | ❌ **长篇隐患** |
| **钩子准入去重 + 假推进识别** | InkOS `evaluateHookAdmission` | 只有超窗告警 | ❌ 缺失 |
| **累积性质量指标**（CED / 趋势） | ConStory-Bench 口径 | 18 道二值门，无趋势 | ❌ 缺失 |
| **熵信号预警** | ConStory-Bench 发现 | 无 | ❌ 缺失 |
| **AI 参与度声明 / 合规产出物** | 平台强制 | 无 | ❌ **合规风险** |
| 向量 / SQLite 相关性检索 | InkOS SQLite | CJK n-gram 启发式 | ⚠️ 见下注 |

> **关于向量检索的公正评价**：skill 用 `_cjk_grams` 的 CJK n-gram 启发式（`build_context_pack.py:325`）而非 embedding，看起来"落后"，但对中文叙事其实是**合理的取舍**——零依赖、可解释、无模型加载成本。真正的风险不在检索方式，而在**被检索的语料没有分层**。即使换成向量库，如果索引的还是扁平摘要，中段崩坏问题依旧。所以这条**不建议优先补**。

---

## 三、六项核心差距（补齐清单）

### G1 · 执行者隔离：最深的一个，加多少门控都补不上

**问题**：`novelist → editor → reader → proofreader` 在同一会话、同一模型里依次切换角色。腾讯云那篇八天工程复盘的结论一针见血——

> AI 在同一轮对话里依次扮演所有角色，自己写、自己审、自己改。C 不会认真挑 B 的错误，因为挑出来等于承认自己写得有问题。
> 角色分工只是表面，**执行者没有变**。

来源：https://cloud.tencent.com/developer/article/2650227

同一篇文章还记录了这个坑的完整演进链，值得警惕：加门控 → 报告可被"表演"（编造引用）→ 加证据检查 → 573 行门控脚本 → **发现一个绕过方式就再加一个** → 打补丁地狱。

skill 现在 18 道门正处于这条曲线的中段。

**方案**（按投入排序）：
1. **最小改动**：把 editor / reader 门强制走**独立子会话**（带独立上下文），只传入「正文 + 必要台账」，**不传** novelist 的思考过程、scratchpad、context-pack。让评审方看不到创作方的自我辩护。
2. **进阶**：reader 门用**不同模型**跑（异源评审）。`references/` 里已有换模型流程，但没有强制。
3. **验证手段**：新增一条硬规则——评审报告引用的每一处原文，必须由脚本核验该片段在正文中真实存在（现在 `check_*` 里没有这道校验）。这能把"编造引用"堵掉，比加任何评分维度都有效。

> 第 1 条建议立刻做，成本极低，收益最大。

### G2 · 分层记忆：写到 200 章才会暴露，但那时已经晚了

**现状**：`chapter-summaries.md` 是扁平的，`narrative-memory.md` 只追踪"细节锚点是否复现"，`build_context_pack.py` 取最近 N 章摘要。

**缺口**：没有 Continuum Flow 那样的 L1 场景摘要 → L2 章合成 → L3 全书主干的**自动压缩链**。100 章之后，"最近 N 章"之外的历史只能靠卷纲（人工维护）和伏笔台账（只记钩子，不记状态）。

**方案**：新增 `scripts/build_memory_tiers.py`——
- **L2 卷级合成**：每章摘要累计满一卷，自动合成一份卷主干（人物状态变化 / 关系变化 / 未兑现承诺 / 新规则）
- **L3 全书主干**：卷主干滚动合并，长度封顶（如 8K 字），超出部分只保留"锁定项"（主线目标、核心谜题、不可逆事件）
- **锁定机制**：book-config 里可声明 lock 的情节点，永不压缩（对应 Continuum Flow 的 Semantic Retention）
- 接入点：`build_context_pack.py` §5c 之后新增 §5d「中程主干」

**这是 G1 之后第二重要的**。ConStory-Bench 已证明中段是错误高发区。

### G3 · 钩子治理：只有"超期告警"，缺"准入"和"假推进"

**现状**：`check_foreshadow_ledger.py` 做超窗告警（章级 30 章 / 卷级按卷锚点），`check_foreshadow_deps.py` 查依赖图无环。

**缺三块**（InkOS 全有）：
1. **准入去重** `evaluateHookAdmission`——新钩子与存量钩子语义重复时阻断。现在只有"改稿去重"（`editor.md` 章节结构查重），**埋钩阶段不拦**。
2. **假推进识别**——模型"提了一嘴"就算推进。InkOS 用 mention semantics 区分真推进 vs 空转。
3. **钩子议程** `hookAgenda`——每章**事先**规划"本章推进哪几条、收掉哪几条"，而不是事后查有没有超期。

**方案**：优先做 3（议程），因为它把治理从"事后罚款"变成"事前排期"，且实现最简单——一个 `novel/hook-agenda-chNNN.md` 模板 + 一道门禁比对实际 vs 计划。

### G4 · 从"过/不过"到"趋势"

**现状**：18 道门全是二值门。能回答"这章能不能过"，回答不了"这本书第 50 章比第 10 章写得好还是差"。

**方案**：新增 `scripts/check_quality_trend.py`，借 ConStory-Bench 的 CED 口径——
- 统计每章的告警数 / 千字数 → 得 CED
- 输出**滚动趋势**（近 10 章 vs 前 10 章）与**中段专项**（第 30-70 章区间单独统计）
- 只告警不阻断，但写进 `build_book_audit.py` 工单

成本很低，但它第一次让"这本书在变好还是变坏"变成可回答的问题。

### G5 · 合规产出物：目前完全空白

**风险**：番茄/晋江/起点都要求标注 AI 参与度。现在 skill 生成的东西里，**没有任何一个字段**能证明人工参与了多少。

**方案**（都很轻）：
1. `book-config.md` 新增 **§二十 AI 参与度声明**：本书 AI 承担环节（大纲/初稿/润色/校对）、人工承担环节、人工改写比例自评
2. `apply_chapter_diff.py` 已经在做 diff——把每章的 **diff 行数 / 章节总行数**记入 `novel/ai-involvement.md`，这就是**可举证的人工参与度**
3. 新增 `check_ai_disclosure.py`：提交平台前必跑，声明缺失 → 阻断

第 2 条是白捡的——数据已经在产生，只是没记。

### G6 · 熵信号预警

ConStory-Bench 发现：不一致出现在 token 级熵更高的文本段。

**方案**：`scripts/check_entropy_hotspots.py`——用字符级 n-gram 熵（无需模型，纯标准库）扫全文，标出高熵段落，交给 editor 人工重点看。

优先级最低，但实现只要几十行，且是**唯一一个能在写作当下预警**的信号（其余门禁都是写完才查）。

---

## 四、现有问题清单

### P0 · 文档漂移：8-28 审计**没修完**，还有 12 处

8-28 那份审计说"门禁计数漂移 7 处已修复"，但 `check_skill_health.py` 报了 ✅ 一致——这是**假阴性**。

根因在 `scripts/check_skill_health.py:191`：

```python
scan = [ROOT / "SKILL.md", ROOT / "README.md"] + sorted((ROOT / "agents").glob("*.md"))
```

**漂移检测只扫了 3 个位置**，`references/`、`COORDINATION.md`、`COLLABORATION-*.md`、`analysis/` 全在盲区。

漏网的 12 处（实际门禁 = **18 项**）：

| 文件:行 | 现状 | 应为 |
|---------|------|------|
| `references/workflow-stages.md:119` | 聚合 11 项 | 18 项 |
| `references/09-continuity-tracking.md:4` | 12 个脚本（聚合 11 项） | 聚合 18 项 |
| `references/20-daily-update-sop.md:31` | 11 项全量 | 18 项 |
| `references/20-daily-update-sop.md:34` | 全量 11 项 | 18 项 |
| `COLLABORATION-AGREEMENT.md:104` | 11 项门禁 | 18 项 |
| `COLLABORATION-WORKFLOW.md:107` | 11 项门禁 | 18 项 |
| `COORDINATION.md:95` | 11 项全绿 | 18 项 ⚠️ 见下 |
| `COORDINATION.md:142` | 机器门禁 11 项全绿 | 18 项 |
| `COORDINATION.md:184 / 218 / 287` | 初版一次通过 11 项门禁全绿 | 18 项 |
| `COORDINATION.md:251 / 252 / 279` | 11 项门禁全绿 | 18 项 |

> 说明：`COORDINATION.md` 里带日期的历史记录属**正确历史**，不该改；但 `:95` 是**活语句**（批量闸口规则描述），必须改。

**另有一处口径错误（比计数更严重）**：

- `COORDINATION.md:95` 写「editor **十维** ≥80」
- `agents/fanqie-novel-team-lead.md:55` 写「editor **基础五维** ≥80（关键章加跑**十维 ≥160**）」
- `SKILL.md:208` 口径：「基础五维满分 100 / 过线 80；关键章十维满分 200 / 过线 **160**」

→ **COORDINATION.md:95 把两条轨道的分值混了**，真按它执行会让关键章的门槛低到形同虚设。

**修复动作**（两件，都要做）：
1. **扩体检工具扫描范围**：`check_skill_health.py:191` 的 `scan` 列表加入 `references/*.md`、`COLLABORATION-*.md`、`analysis/*.md`；`COORDINATION.md` 不整体排除，改为**只跳过带日期/版本号的行**（现有第 205-207 行逻辑已经能做，只是之前把它整个文件排除了）。
2. **修上述活语句**（历史记录行保留）。

### P1 · 上下文开销：SKILL.md 670 行，超业界门槛 3.3 倍

业界实证的门槛（同一篇腾讯云复盘）：**规则文件超过 200 行，模型在后续会话中的遵循率显著下降**。

实测：

| 项 | 体量 | 估算 token（中文） |
|----|------|------------------|
| `SKILL.md` | 670 行 / 71 KB | ≈ 24 K |
| 顶层 md 合计 | 158 KB | ≈ 53 K |
| `references/` 59 份 | 753 KB | ≈ 251 K |
| `agents/` 7 份 | 130 KB | ≈ 43 K |
| **合计（不含 corpus）** | **1.07 MB** | **≈ 358 K** |
| `corpus/fanqie-hot` 150 本 | 461 KB | 不应进上下文 |

档案层已经拆得不错（只有 `writing-craft.md` 827 行超标），**问题集中在 SKILL.md 本身**——它是每次会话的强制固定开销，670 行里塞了：红线速查、五阶段流程、能力索引、专项档案索引、主补档案关系、项目结构、版本记录。

**建议**：把 SKILL.md 拆成三层——

```
SKILL.md（≤200 行，常驻）     五阶段红线速查 + 门禁清单 + 索引指针
references/SKILL-annex-*.md   详细口径、映射关系、能力表
版本记录 → 独立 CHANGELOG.md  不进常驻上下文
```

按此估算可把常驻开销从 ≈24K 降到 ≈7K，**降 70%**。

### P1 · 部署与孤儿

| 项 | 现状 | 建议 |
|----|------|------|
| `install-top` 副本 | 不存在（`~/.workbuddy/skills/fanqie-novel` 未安装） | 要么装上要么从体检里去掉告警，否则每次体检都有假 WARN |
| `scripts/corpus_path.py` | **孤儿脚本**——全仓 md 零引用 | 若被其他 .py import 则保留（属内部模块，不算真孤儿），否则删 |
| `check_corpus_health.py` | 冒烟异常：`都市玄门医婿: 2章<50字` | 冒烟测试不该依赖语料内容——退化为"能执行即通过"，内容检查另走 `--check` |
| `auto_captcha.py` / `captcha_once.py` / `build_pua_mapping.py` | 反爬 / PUA 字体映射 | **建议整体删除**，见下节 |

### P2 · 细节

- `references/workflow-stages.md:138` 写「22 条反模板盲评清单」→ 核对 `references/reader.md:91-114`，实际确为 22 条，**无误报**。
- `crawl_fanqie.py` 抓取链路 + `auto_captcha.py` 验证码绕过：见下节合规判断。

---

## 五、减法清单（建议删的）

skil 现在有 59 个脚本。做减法比做加法更能提升可维护性。

| 目标 | 理由 | 处理 |
|------|------|------|
| `auto_captcha.py` + `captcha_once.py` | **验证码自动绕过**。技术上是抓取工具，但在网文创作语境下，这个能力的唯一用途是绕过平台反爬批量抓书。既与《反洗稿自律公约》精神冲突，也让整个 skill 在合规审查时说不清 | **删** |
| `build_pua_mapping.py` + `fanqie_charset.json` | PUA 混淆字体映射，用途是还原平台字体反爬。同上，且依赖 fontTools/PIL 却只服务抓取 | **删** |
| `crawl_fanqie.py` / `crawl_mid_end.py` | 批量抓书。若语料已抓够（150 本 / 558 万字），抓取链路属于一次性工具 | **移出 skill**，单独放 `tools/` 或归档，**不作为能力对外暴露** |
| `fetch_hot_memes.py` | 热梗抓取。能力 55 在用它，但热梗本质是时效性数据，抓一次就过期 | **保留但降级为可选**，改为"人工提供 + 脚本格式化" |
| `check_tts_readability.py`（依赖 edge-tts） | 真实 TTS 听读是好想法，但要装 edge-tts 且耗时长 | **保留为可选**，`check_audio_readability.py`（纯启发式）做默认 |
| `corpus/fanqie-hot`（461 KB / 150 本） | 已在 `.gitignore` 管控、且明确规定"禁止抓进书工作区"，做法正确 ✅ | **不删**，但建议把体积写进 README，避免误当上下文加载 |

**净效果**：删掉 5 个脚本 + 降级 2 个，脚本数 59 → 54，`requirements.txt` 可砍掉 `curl_cffi` / `fontTools` / numpy 三个重依赖，**安装负担和合规风险同时下降**。

---

## 六、固化清单（该变成脚本的）

判断标准：**每次都要做、有确定答案、靠模型记不住**。

### 优先级 1 · 现在靠"模型自觉遵守"，最容易漂

| 流程 | 现状 | 固化为 |
|------|------|--------|
| **评审引用真实性核验** | editor/reader 引用原文，无法验证真假 | `check_evidence_citations.py`：解析评审报告里的引用片段，回正文精确匹配，编造即 FAIL |
| **钩子议程** | 无 | `build_hook_agenda.py`：从伏笔台账生成下一章的"推进/回收"议程模板 + `check_hook_agenda.py` 比对实际执行 |
| **开篇多版 PK** | `workflow-stages.md:30` 要求产 ≥2 版开头由 reader 盲评 | `check_opening_variants.py`：核验 ch1 备选稿存在且 ≥2 版、盲评记录已归档，缺失则阻断进入阶段 2 |
| **台账更新完整性** | `workflow-stages.md` 阶段 7 有 11 条清单，全靠模型逐条做 | `check_ledger_sync.py`：比对"本章正文发生的事实"与"七本台账的实际更新"，漏更即告警（可先做**启发式**：正文出现金额变动但金钱账本无新行 → 告警） |

### 优先级 2 · 有确定算法，不该让模型算

| 流程 | 固化为 |
|------|--------|
| 卷级/全书主干合成 | `build_memory_tiers.py`（见 G2） |
| 质量趋势 | `check_quality_trend.py`（见 G4） |
| 熵热点扫描 | `check_entropy_hotspots.py`（见 G6） |
| AI 参与度统计 | `check_ai_disclosure.py` + 从 `apply_chapter_diff.py` 自动采集（见 G5） |

### 优先级 3 · 一键化（把已有的串起来）

现在已经有 `run_director_validation.py` 聚合验证，但**前置流程**还是散的。建议补一个：

```
scripts/run_chapter_pipeline.py --book-dir <书> --chapter N
  → build_context_pack → [模型写作] → check_all → check_hook_agenda
  → check_ledger_sync → run_director_validation → 产出统一报告
```

配合已有的 `orchestrator.py` 状态机，让"写一章"从 N 条命令变成 1 条。

---

## 七、落地路线图

按「投入产出比 × 风险紧迫度」排序：

| # | 动作 | 投入 | 收益 | 建议时机 |
|---|------|------|------|---------|
| 1 | **修 12 处门禁漂移 + COORDINATION 五维/十维口径** | 1h | 消除错误执行依据 | 立刻 |
| 2 | **扩 `check_skill_health.py` 扫描范围**（消除假阴性） | 0.5h | 让漂移从此可被自动发现 | 立刻 |
| 3 | **评审走独立子会话**（不传创作方过程） | 2h | 直接缓解 G1 架构缺陷 | 本周 |
| 4 | **AI 参与度声明 + 从 diff 自动采集** | 3h | 消除合规风险（G5） | 本周 |
| 5 | **拆 SKILL.md 到 ≤200 行** | 4h | 常驻上下文降 70%，遵循率提升 | 本周 |
| 6 | **删 5 个抓取/反爬脚本** | 1h | 合规 + 依赖瘦身 | 本周 |
| 7 | `check_evidence_citations.py` | 4h | 堵住"报告表演"（G1 配套） | 下周 |
| 8 | `check_hook_agenda.py` + 议程模板 | 4h | 钩子治理从事后改事前（G3） | 下周 |
| 9 | `build_memory_tiers.py`（L2/L3 分层） | 8h | 解长篇中段崩坏（G2） | 两周内 |
| 10 | `check_quality_trend.py` | 3h | 第一次能回答"在变好还是变坏"（G4） | 两周内 |
| 11 | `check_ledger_sync.py`（启发式版） | 6h | 台账漏更从"人盯"变"机器盯" | 有空再做 |
| 12 | `check_entropy_hotspots.py` | 2h | 唯一的事中预警（G6） | 有空再做 |
| 13 | `run_chapter_pipeline.py` 一键化 | 4h | 降低日常使用摩擦 | 有空再做 |

---

## 八、最后一句

这套 skill 最值钱的部分不是那 18 道门禁，而是**把"资深编辑的判据"沉淀成了可执行的机器规则**——这件事业界绝大多数产品没做到，Sudowrite 没做到，NovelCrafter 没做到，平台内置的助手更没做到。

所以接下来的方向不该是"再加几道门禁"。门禁已经够多了，再往下走就是那篇复盘里写的打补丁地狱。

该做的是三件事：**把评审的执行者真正分开**（否则所有门禁都是自己给自己打分）、**把记忆分层**（否则 200 章必崩）、**把人工参与度变成可举证的数据**（否则写得越好越危险）。

其余的减法——删掉反爬、砍掉 SKILL.md 的体量——是为了让这套东西**真的每天用得起来**，而不是只在审计当天跑得通。
