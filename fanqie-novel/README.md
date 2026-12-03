# novel-craft v2 · 双平台商业网文创作 Skill

面向**番茄小说（快节奏短故事 / 长篇连载）**与**起点中文网（全题材长篇）**的精简、高杠杆 AI 网文创作系统。由旧版 `fanqie-novel` 重构瘦身而来：保留真正有效的长篇工程与确定性门禁，彻底移除窒息文风的微观打卡约束与无效复杂度。

## 与旧版 `fanqie-novel` 的核心改动

| 维度 | 旧版 v1 | 新版 v2 |
|---|---|---|
| 平台与形态 | 强绑定番茄系统打脸长篇 | 三模式原生分流：`fanqie-short`（短故事）/ `fanqie-serial`（番茄连载）/ `qidian-serial`（起点全题材长篇） |
| 角色与流程 | 7 个 Agent + 10 阶段状态机 + 28 人读者精分 | 精简为 **3 角色**：`architect`（策划）+ `novelist`（双稿主笔）+ `editor`（独立新会话毒舌责编） |
| 写作约束 | 第十二轮 8 条微观打卡硬约束 + 零容忍高频词禁表 | 移除打卡约束，改为**风格锚点正反例驱动**，保留高危 AI 套话零容忍，放宽正常中文词 |
| 审稿口径 | 200 分制 + 均订/月票/完读率伪预测 + 观众反应三件套 | 严禁伪精确分数与单一模板教条；只输出 3–5 条带原文证据的致命问题与最小改写示范 |
| 废弃链路 | 保留结构同构（准确率 36%）与 19 个旧门禁残留 | 彻底移除结构同构与机械合句脚本；保留 **13 项确定性硬闸** |
| 代码健康 | 2 个脚本 Python 3.9–3.11 语法报错 + 硬编码 `X:/doc` | 全部脚本通过 Python 3.9+ 编译与门禁单测，零硬编码本机路径 |

## 快速开始

### 1. 写一篇番茄短故事（5k–1.5 万字）
1. 在 `novel/settings/book-config.md` 填好 `PLATFORM_MODE: fanqie-short` 与 `GENRE_PACK`（如 `suspense` / `urban` / `romance`）。
2. 用 `agents/architect.md` 产出 1 页卖点与 3–5 幕大纲。
3. 用 `agents/novelist.md` 走 Pass 1（剧情因果）→ Pass 2（正文成稿）。
4. 跑缺陷门禁与独立会话 `agents/editor.md` 审稿。

### 2. 写一部番茄或起点长篇连载
1. 复制 `references/book-config.template.md` 到 `novel/settings/book-config.md`，设定 `PLATFORM_MODE`（`fanqie-serial` 或 `qidian-serial`）、`GENRE_PACK` 与 3–5 段风格锚点。
2. 用 `agents/architect.md` 完成立项与首卷细纲。
3. 每章固定三步：
```bash
# 1) 生成本章上下文包
python3 scripts/build_context_pack.py --chapter 1 --book-dir novel

# 2) 主笔按双稿分离写出 novel/chapters/001.md 后，规范引号并跑 13 项确定性缺陷闸
python3 scripts/fix_dialogue_quotes.py novel/chapters/001.md --dry-run
python3 scripts/check_all.py --all novel/chapters --book-dir novel --config novel/settings/book-config.md

# 3) 若作者手改了某段，沉淀进风格锚点银行，越写越贴合文风
python3 scripts/ingest_style_anchor.py --book-config novel/settings/book-config.md --scene 情绪 --old "AI原句" --new "作者定稿" --reason "去解释感，用动作落地"
```

## 目录说明

- `SKILL.md`：唯一核心入口
- `agents/`：`architect.md`、`novelist.md`、`editor.md`
- `references/`：7 份无冲突核心方法论与模板（按需加载）
- `scripts/`：24 个零第三方依赖的实用工具与确定性门禁脚本
- `tests/`：`test_defect_gates.py` 确定性门禁单元测试
