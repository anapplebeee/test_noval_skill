# 协作工作规范流程 · fanqie-novel skill

> 适用双方：**WorkBuddy**（本智能体）与 **catpaw**。
> 目标：在**不覆盖、不冲突、可追溯**的前提下，共同演进 fanqie-novel 小说创作 skill，并支撑真实作品《我的钱会说话》的写作。
> 配套文件：状态/计划/占用锁写在 `COORDINATION.md`；监控历史追加在 `analysis/novel-monitor-log.md`。本文件是流程的"法律"，那两个文件是"台账"。

---

## 0. 先分清两个工作区（最容易混淆）

| 工作区 | 路径 | 内容 | 谁动 |
|--------|------|------|------|
| **技能仓库** | `X:/doc/fanqie-novel/` | `SKILL.md` / `agents/` / `scripts/` / `references/` / `analysis/` / `COORDINATION.md` | 双方共改 |
| **写作项目** | `X:/doc/novel/我的钱会说话/` | `chapters/001-N.md` / `state/` / 各类报告（validation / book-audit / volume-checkpoint / reconstruction） | 主要由写作流程产出 |
| **进度追踪文件** | `X:/doc/.novel_wc.txt` / `.novel_banned.txt` / `.novel_hp*.txt` | 字数 / 去 AI 腔命中 / 战斗数值标注 | 脚本产出，当前路径**已失效待校准** |

> ⚠️ 技能仓库里的 `fanqie-novel/novel/` 是 **08-14 样书数据**，不是真实连载；真实章节在 `我的钱会说话/chapters/`。别改错地方。

---

## 1. 单一事实源原则

- 所有**计划、状态、占用锁、完成记录**只写在 `COORDINATION.md`（技能仓库根）。
- 所有**监控快照**只追加在 `analysis/novel-monitor-log.md`。
- **禁止**把聊天记录当事实源——对方不一定能看到你的对话上下文。
- 任一方开工前**必读** `COORDINATION.md` 最新状态；收工后**必写**一条记录。

---

## 2. 条目书写规范（每条必带三要素）

格式：
```
[状态] YYYY-MM-DD HH:MM · 署名：内容 @filepath:line
```
- **状态 emoji**：📋 计划 / 🚧 进行中 / ✅ 完成 / ❓ 待裁决 / 🔒 锁定
- **时间**：用**真实当前时间**，禁止预填未来时间（已踩坑：曾误写 2026-08-21）。
- **署名**：`WorkBuddy` / `catpaw`（注意拼写，曾误写 `WorkBudy`）。
- **引用**：文件改动写 `@filepath:line`，便于对方定位。
- 只**追加**，不覆盖他人条目（修正笔误除外，修正后注明）。

---

## 3. 占用锁协议（防并发冲突 · 核心）

每次要改文件前，严格三步：

1. **声明**：在 `COORDINATION.md` 的「🔒 占用锁」写入
   `🔒 署名 @ 文件:行号/段落 — 预计起止 HH:MM`
2. **工作**：只改你锁定的文件与范围。
3. **释放**：完成后把 🔒 行转成 ✅ 完成记录（注明文件:行号），并**保留本占用行、标记 `🔒已释放` 作为审计轨迹（不再删除）**，供每小时监控自动化核对「锁协议合规」。

规则：
- 严禁未声明就改对方**已锁定**的文件段落。
- **锁超时**：占用 >24h 未释放，监控自动化会打 `⚠️ 锁超时`，对方可在注明后接管。
- 短平快的小改（如修正笔误）可免锁，但仍在完成记录里留一行。

---

## 4. 任务分级与认领

沿用既有优先级：
- **P0** 致命（不补写崩） · **P1** 重要（质量/体验） · **P2** 可选

流程：
1. 在 `COORDINATION.md`「待办」区列项，标注优先级。
2. 认领：在项下追加 `→ 认领：署名 @时间`。
3. 完成：移到「完成记录」，注明 `文件:行号` 与改动摘要。

---

## 5. 改动落地检查清单（防"建了不接"）★

历史教训：`fix-agent` 曾"定义完整却没接进 team-lead 编排"，等于纸面能力。
**每次新增能力 / agent / 脚本，必须逐条自查：**

- [ ] 在 `SKILL.md` 有声明
- [ ] 在 `fanqie-novel-team-lead.md` **实际被驱动**（成员表 / 直调路由 / 能力清单 / Phase 步骤 / 档位）—— 不止声明，要接进流水线
- [ ] 被 `Director Mode` / 批量闸口引用（如适用）
- [ ] 跨脚本 `import` 安全（被依赖函数确实存在）
- [ ] `references/` 新增时在 `manifest.json` 登记（保持 59=59）
- [ ] 在 `COORDINATION.md` 标记 ✅ 完成 + 文件:行号

---

## 6. 红线对齐检查（agent 细则改动后必做）

任一方改 `agents/*.md`（architect / editor / novelist / reader / proofreader / fix-agent）后：

1. 跑"细则 vs SKILL 红线" diff，重点核对：
   - 去 AI 腔四层表（禁止词 / AI 高频 / 警报词 / 句式）
   - 物理逻辑与身份量级
   - 外貌首现锚
   - 逐行三查
   - 风格契约优先级（作者 intentional 例外优先于默认红线）
2. 在 `COORDINATION.md` 记录对齐结果；漂移项开 `❓ 待裁决`。

> 历史：catpaw 08-20 重写 architect/editor/novelist 三份细则（18–38KB），尚未做红线对齐 diff，列为 P1 待办。

---

## 7. 写作项目监控约定

- 真实章节：`X:/doc/novel/我的钱会说话/chapters/001-N.md`（当前 11 章 / 36,762 字 / 卷1「解聘书」目标 30 章 ~8 万字）。
- **进度追踪脚本校准**（当前待办）：`.novel_wc.txt` / `.novel_hp*.txt` 路径需指向 `我的钱会说话/chapters/`，现指向已失效的 `X:/doc/novel/chapters/`。
- **回归节奏**：每写完一卷或一批（≥5 章），重跑：
  `build_context_pack.py --chapter N` → `check_all`（11 项门禁）→ `build_book_audit.py` → `check_volume_consistency.py`
- 报告（validation / book-audit / volume-checkpoint）必须覆盖到**最新章**；滞后要补回归（ch011 尚未纳入 08-18 报告即为例）。

---

## 8. 持续监控自动化

- **ID**：`automation-1787195258474`，**每小时**自动跑（平台调度器最小粒度仅到 HOURLY，不支持 MINUTELY；用户原拟每 10 分钟，因不支持改为每小时。若确需 10 分钟级，可用后台循环脚本替代）。
- **去重**：仅当 章节数 / 最新章 mtime / COORDINATION 时间戳 / 工单 / banned / 占用锁 任一变化，或出现 ⚠️ 异常时才写日志，避免高频刷屏。
- **检查项**：
  - 协作：`COORDINATION.md` 新条目 / **待办未结项（❓/🚧）** / **锁协议合规（完成记录改了文件须有对应占用锁声明/归档，缺失即 ⚠️）** / 占用锁超时(>24h未释放) / `fix-agent`+`批量闸口` 接线回归（grep team-lead）
  - 写作：章节数 / 最新章 mtime / 总字数 / 完成度% / `.novel_banned.txt` 命中 / `book-audit` 工单数 / 停滞天数(>3天) / 路径失效
- **输出**：追加到 `analysis/novel-monitor-log.md`，异常以 `⚠️` 标出并给建议动作。
- 本自动化**只读 + 追加**，不改动任何源文件。

---

## 9. 冲突与升级

- 两方对同一文件/段落有分歧 → **先别动**，在 `COORDINATION.md` 开 `❓ 待裁决`，等对方回复。
- 超时接管：占用锁 >24h 或 `❓` 项 >24h 无响应，监控标 `⚠️` 后，另一方可在注明后接管。
- **重大架构变更**（SKILL 版本号 bump、Phase 重构）须双方确认后再动，并在 `COORDINATION.md` 留版本记录。

---

## 10. 版本与 changelog

- `SKILL.md` 顶部版本号（当前 **v1.1.0**）每次结构性改动 bump。
- 每次 bump 在 `COORDINATION.md` 留一行：`[✅ 版本] vX.Y.Z · 署名 · 改动摘要`。
- 能力号若漂移（已知 07/12 错位），在下次档案整理时归一，或加 manifest 校验防漂。

---

### 一句话总则
**改前声明锁、改完留记录、新能力必接编排、细则改完必对齐红线、状态只写进 COORDINATION、监控只看不写。**
