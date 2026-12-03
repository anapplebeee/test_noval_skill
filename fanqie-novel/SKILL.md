---
name: novel-craft
description: 策划、创作、续写与润色中文商业网文，完整适配「番茄快节奏短故事（5k-1.5万字）」「番茄长篇连载」「起点向全题材长篇」。包含双稿分离、爆款结构引擎、风格锚点去 AI 腔、长篇轻量台账与 13 项确定性缺陷门禁。Use when the user asks to 写小说、构思大纲、写短故事、续写章节、润色去AI味或审稿诊断。Do not use for 非虚构公文、纯翻译、代码或通用文案。
---

# 中文商业网文创作系统（novel-craft v2）

## 1. 模式分流（开书前先定模式，不混用）

| 模式 (`PLATFORM_MODE`) | 适用场景 | 核心节奏与结构 | 上下文与台账 |
|---|---|---|---|
| `fanqie-short` | 番茄短故事（5k–1.5 万字） | 300 字内入局，强信息差/情绪反转，3–5 幕一气呵成，结局余味或爽点彻底炸穿 | **零台账**（只需 `premise + 分幕纲`，直接双稿写完） |
| `fanqie-serial` | 番茄长篇连载 | 黄金三章高密度兑现（每章都有局势推进或情绪释放），强章末新事实钩子，口语顺滑易听书 | **轻量三件套**（摘要 + 伏笔 + 角色状态机）+ `context-pack` |
| `qidian-serial` | 起点向全题材长篇（仙侠/玄幻/都市/历史/科幻/悬疑/轻小说等） | 允许合理蓄力与世界观铺陈，重人物弧光、配角独立性、智商在线与长线伏笔回收，不强求每章打脸 | **轻量三件套** + 分层记忆（`build_memory_tiers.py`）+ `context-pack` |

**题材声明（必填）**：`GENRE_PACK` 由作者显式指定（如 `xianxia` / `xuanhuan` / `urban` / `suspense` / `historical` / `scifi` / `romance` / `infinite` / `light-novel` / `custom`），写入 `settings/book-config.md`。**任何单一题材套路（如系统流占比、观众围观打脸三件套）均不得作为全平台硬规则。**

## 2. 意图路由与写入边界

| 用户意图 | 加载文件 | 写入边界 |
|---|---|---|
| 构思/立项/大纲 | `agents/architect.md` + `references/01-platform-and-modes.md` + `references/02-hit-structure-and-hooks.md` | 只写设定与大纲，不擅自建重型台账 |
| 写短故事（全篇/分节） | `agents/novelist.md` + `references/01-platform-and-modes.md` + `references/04-prose-and-anti-ai.md` + `references/07-genre-emotion-engines.md` | 走双稿分离，不建长篇台账 |
| 长篇单章创作/续写 | `context-pack` + `agents/novelist.md` + `book-config` 切片 | 写本章正文；台账更新须经确认 |
| 局部润色/去 AI 味 | `references/04-prose-and-anti-ai.md` + 本书风格锚点 | **严禁改动情节、人物关系与台账** |
| 只读审稿/找毒点 | `agents/editor.md`（**必须独立新会话**） | **只出诊断与最小改写示范，不改正文** |

**加载纪律**：每次创作只读当步必需的 2–3 份文件，禁止把所有 `references/` 一次性灌入上下文。

## 3. 规则优先级（冲突时从上到下）

1. 安全、法律与平台合规红线
2. 用户本轮明确指令（作者拥有最高审美终裁权）
3. 本书 `book-config.md` 作品契约与风格锚点银行
4. 连续性、物理/社会常识逻辑与已确立世界规则
5. 当前 `PLATFORM_MODE` 与 `GENRE_PACK` 的阅读承诺

## 4. 创作核心工作流（极简闭环）

### 阶段 A · 立项与结构设计（`agents/architect.md`）
- 明确三件事：**核心卖点（一句话） / 差异化钩子（为什么非看这本不可） / 目标读者期待承诺**。
- 短故事出「3–5 幕结构卡」；长篇出「世界观底牌 + 核心人物卡 + 首卷细纲（前 10 章逐章目标/阻力/代价/新事实钩子）」。
- 详细方法见 `references/01-platform-and-modes.md` 与 `references/02-hit-structure-and-hooks.md`。

### 阶段 B · 双稿分离创作（`agents/novelist.md`）
长篇动笔前先跑上下文包：
```bash
python3 scripts/build_context_pack.py --chapter N --book-dir novel
```
每章严格分两步（短故事按幕或按节执行）：
1. **Pass 1 · 剧情因果稿**（只管戏，不管辞藻）：锁定本章三个爆款引擎问题——
   - 这一章读者在替主角**捏什么汗 / 期待什么**？
   - 主角面对阻力做了什么**有性格、出人意料但合情理的选择**？
   - 冲突如何改变真实局势，并在章末抛出什么**新事实钩子**（而非空喊口号或“他决定明天去查”）？
2. **Pass 2 · 语言声音稿**（只管文风与呼吸，不偷改因果）：
   - 先读本书**风格锚点银行**（3–5 对改前/改后样文或目标文风锚段），再落笔正文。
   - **去 AI 腔原则（正例驱动，拒绝打卡腔）**：零容忍廉价 AI 模板句（如“嘴角勾起一抹弧度”“眼中闪过一丝”“空气中弥漫着”“命运的齿轮”“这一刻他终于明白”）；情绪优先通过动作、生理反应、停顿与选择外化；**不强行机械禁用“突然/似乎/微微”等正常中文词，也不强制“每段必带数字”或“段尾必停物件”**，一切服从文风呼吸感与题材调性。

### 阶段 C · 确定性缺陷门禁（机器只查错，不打质量分）
成稿后运行统一门禁（Python 3.9+，零第三方依赖）：
```bash
python3 scripts/fix_dialogue_quotes.py novel/chapters/001.md --dry-run
python3 scripts/check_all.py --all novel/chapters --book-dir novel --config novel/settings/book-config.md
```
- `check_all.py` 聚合 **13 项硬闸**（1 项题材前置 + 1 项字数下限 + 11 项确定性缺陷：转义残留、Markdown 残留、元文本、引号断裂、章号连续、句段重复、数值矛盾、时间倒流、违规引流、跨书抄袭、动词悬空）。
- **铁律**：13 项全过**只代表没有低级硬伤，绝不代表写得好或能爆**。文笔、爽点、张力交由独立审稿与作者判断。详见 `references/06-defect-gates.md`。

### 阶段 D · 独立毒舌审稿与最小修订（`agents/editor.md`）
- **独立会话隔离**：审稿必须在**新会话**进行，不传入主笔的写作思考或辩护理由，只传正文 + 必要设定/摘要。
- **反虚荣原则**：禁止编造“完读率 68%”“首月均订 3000”“28 人读者画像平均分 8.7”等伪精确数据，也不输出 200 分制综合分。每次只挑 **3–5 条最致命的剧情、节奏、人物或出戏问题**，附原文行号与最小改写示范。
- **作者改稿沉淀**：一旦作者手改了 AI 段落，立刻用 `scripts/ingest_style_anchor.py` 存入风格锚点银行，让后续章节越写越贴合作者文风。

## 5. 推荐项目结构

- **短故事（`fanqie-short`）**：只需 `premise.md` + `outline.md` + `chapters/001.md`（或单文件稿）+ `settings/book-config.md`。
- **长篇连载（`fanqie-serial` / `qidian-serial`）**：
```text
novel/
├── settings/
│   ├── book-config.md      # 模式、题材、文风基调、风格锚点银行
│   └── check-exemptions.md # 人工确认的门禁豁免项
├── premise.md              # 卖点与核心设定
├── world.md                # 世界规则与势力（长篇用）
├── characters.md           # 人物卡与声音卡
├── outline.md              # 卷纲与章纲
├── foreshadowing.md        # 开放伏笔台账
├── chapter-summaries.md    # 每章摘要（固定 6 列表头）
├── state/characters.json   # 角色运行态（可选，长篇推荐）
└── chapters/               # 正文（001.md, 002.md...）
```
