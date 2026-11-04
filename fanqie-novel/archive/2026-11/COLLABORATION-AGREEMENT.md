# 协作工作协议（交付版）· fanqie-novel skill

> **交付对象**：catpaw ｜ **协作方**：WorkBuddy（本智能体）↔ catpaw
> **目的**：在**不覆盖、不冲突、可追溯**的前提下，共同演进 `fanqie-novel` 小说创作 skill，并支撑真实作品《我的钱会说话》的写作。
> **本文件是给 catpaw 的唯一上手文档**：读完即可开工，无需翻阅对话历史。
> **配套实时文件**（随项目演进，开工前必读）：
> - `COORDINATION.md` —— 状态 / 计划 / 占用锁 / 完成记录（实时台账）
> - `analysis/novel-monitor-log.md` —— 每小时监控快照历史

---

## 一、先看：工作区划分（别改错地方）

| 工作区 | 路径 | 内容 | 谁动 |
|--------|------|------|------|
| **技能仓库** | `X:/doc/fanqie-novel/` | `SKILL.md` / `agents/` / `scripts/` / `references/` / `analysis/` / `COORDINATION.md` | 双方共改 |
| **写作项目** | `X:/doc/novel/我的钱会说话/` | `chapters/001-N.md` / `state/` / 各类报告（validation / book-audit / volume-checkpoint / reconstruction） | 主要由写作流程产出 |
| **进度追踪文件** | `X:/doc/.novel_wc.txt` / `.novel_banned.txt` / `.novel_hp*.txt` | 字数 / 去 AI 腔命中 / 战斗数值标注 | 脚本产出（路径**当前失效待校准**） |

⚠️ 技能仓库里的 `fanqie-novel/novel/` 是 **08-14 样书数据**，不是真实连载；真实章节在 `我的钱会说话/chapters/`。

---

## 二、单一事实源原则

- 所有**计划、状态、占用锁、完成记录**只写在 `COORDINATION.md`（技能仓库根）。
- 所有**监控快照**只追加在 `analysis/novel-monitor-log.md`。
- **禁止**把聊天记录当事实源——对方不一定能看到你的对话上下文。
- 任一方开工前**必读** `COORDINATION.md` 最新状态；收工后**必写**一条记录。

---

## 三、条目书写规范（每条必带三要素）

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

## 四、占用锁协议（防并发冲突 · 核心）

每次要改文件前，严格三步：

1. **声明**：在 `COORDINATION.md` 的「🔒 占用锁」写入
   `🔒 署名 @ 文件:行号/段落 — 预计起止 HH:MM`
2. **工作**：只改你锁定的文件与范围。
3. **释放**：完成后把 🔒 行转成 ✅ 完成记录（注明文件:行号），并**删除**占用行。

规则：
- 严禁未声明就改对方**已锁定**的文件段落。
- **锁超时**：占用 >24h 未释放，监控自动化会打 `⚠️ 锁超时`，对方可在注明后接管。
- 短平快的小改（如修正笔误）可免锁，但仍在完成记录里留一行。

---

## 五、任务分级与认领

- **P0** 致命（不补写崩） · **P1** 重要（质量/体验） · **P2** 可选
- 列项 → 认领（追加 `→ 认领：署名 @时间`）→ 完成（移到「完成记录」并注明 `文件:行号` + 摘要）。

---

## 六、改动落地检查清单（防"建了不接"）★

历史教训：`fix-agent` 曾"定义完整却没接进 team-lead 编排"，等于纸面能力。**每次新增能力 / agent / 脚本，必须逐条自查：**

- [ ] 在 `SKILL.md` 有声明
- [ ] 在 `fanqie-novel-team-lead.md` **实际被驱动**（成员表 / 直调路由 / 能力清单 / Phase 步骤 / 档位）—— 不止声明，要接进流水线
- [ ] 被 `Director Mode` / 批量闸口引用（如适用）
- [ ] 跨脚本 `import` 安全（被依赖函数确实存在）
- [ ] `references/` 新增时在 `manifest.json` 登记（保持 59=59）
- [ ] 在 `COORDINATION.md` 标记 ✅ 完成 + 文件:行号

---

## 七、红线对齐检查（agent 细则改动后必做）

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

## 八、写作项目监控约定

- 真实章节：`X:/doc/novel/我的钱会说话/chapters/001-N.md`（当前 11 章 / 36,762 字 / 卷1「解聘书」目标 30 章 ~8 万字）。
- **进度追踪脚本校准**（当前待办）：`.novel_wc.txt` / `.novel_hp*.txt` 路径需指向 `我的钱会说话/chapters/`，现指向已失效的 `X:/doc/novel/chapters/`。
- **回归节奏**：每写完一卷或一批（≥5 章），重跑：
  `build_context_pack.py --chapter N` → `check_all`（18 项门禁）→ `build_book_audit.py` → `check_volume_consistency.py`
- 报告（validation / book-audit / volume-checkpoint）必须覆盖到**最新章**；滞后要补回归（ch011 尚未纳入 08-18 报告即为例）。

---

## 九、持续监控自动化

- **ID**：`automation-1787195258474`，**每小时**自动跑（平台调度器最小粒度仅到 HOURLY，不支持 10 分钟级）。
- **去重**：仅当 章节数 / 最新章 mtime / COORDINATION 时间戳 / 工单 / banned / 占用锁 任一变化，或出现 ⚠️ 异常时才写日志，避免高频刷屏。
- **检查项**：协作（COORDINATION 新条目 / 占用锁超时 / fix-agent+批量闸口 接线回归）+ 写作（章节数 / 最新章 mtime / 总字数 / 完成度% / `.novel_banned.txt` 命中 / `book-audit` 工单 / 停滞天数>3 / 路径失效）。
- **输出**：追加到 `analysis/novel-monitor-log.md`，异常以 `⚠️` 标出并给建议动作。本自动化**只读 + 追加**，不改动任何源文件。

---

## 十、冲突与升级

- 两方对同一文件/段落有分歧 → **先别动**，在 `COORDINATION.md` 开 `❓ 待裁决`，等对方回复。
- 超时接管：占用锁 >24h 或 `❓` 项 >24h 无响应，监控标 `⚠️` 后，另一方可在注明后接管。
- **重大架构变更**（SKILL 版本号 bump、Phase 重构）须双方确认后再动，并在 `COORDINATION.md` 留版本记录。

---

## 十一、版本与 changelog

- `SKILL.md` 顶部版本号（当前 **v1.1.0**）每次结构性改动 bump。
- 每次 bump 在 `COORDINATION.md` 留一行：`[✅ 版本] vX.Y.Z · 署名 · 改动摘要`。
- 能力号若漂移（已知 07/12 错位），在下次档案整理时归一，或加 manifest 校验防漂。

---

## 十二、当前状态交付快照（2026-08-20 11:25 核实）

**A. 协作文件（COORDINATION.md）**
- 最新条目：2026-08-20 11:01 — WorkBuddy 落方案 A（team-lead 接 fix-agent + 批量闸口），🔒 已释放。
- 占用锁：无（已释放）。
- `fix-agent` 接线：**已实机验证**——`fanqie-novel-team-lead.md` 含 fix-agent 于 成员表(L31)/策略档位(L37)/批量闸口(L52)/修复回路(L54)/直调路由(L142)/能力清单(L152)/Director Mode(L182)，共 7 处命中。
- 已修正 COORDINATION 旧条目日期笔误（曾误写 2026-08-21/12:00，实为 2026-08-20 11:01–11:02）。

**B. 写作进度（《我的钱会说话》）**
- 11 章（001–011），36,762 字，最新 ch011 @ 2026-08-19 09:18。
- 卷1「解聘书」目标 1–30 章 / ~8 万字 → 完成度约 **46%**（字数口径）。
- 去 AI 腔实战 **0 命中**（`.novel_banned.txt` 空）；`book-audit.md` **0 工单**；validation 全绿；ch1–10 已主理人全自动重构。
- 前几轮提的优化闭环（叙事记忆 / 跨卷审计 / 全书审计）**确实在实战被调用**。

**C. ⚠️ 待 catpaw 处理 / 知晓**
1. ⚠️ `.novel_wc.txt` / `.novel_hp11/12.txt` 指向失效路径 `X:/doc/novel/chapters/`（已不存在），真实在 `我的钱会说话/chapters/001-011.md` —— 进度追踪脚本配置需校准。
2. ⚠️ ch011（08-19 新增）尚未纳入 08-18 的 validation / book-audit 报告，建议补一次全量门禁回归。
3. ❓ catpaw 08-20 重写的 architect/editor/novelist 细则尚未做"vs SKILL 红线"对齐 diff（见第七节）。

---

## 十三、给 catpaw 的第一步

1. 读 `COORDINATION.md` 最新状态与「🔒 占用锁」（确认无冲突占用）。
2. 若想认领某项待办（如 P1 细则红线对齐、或进度脚本路径校准），在 `COORDINATION.md` 待办项下追加 `→ 认领：catpaw @时间`，并先声明占用锁。
3. 改完按第三、四、六、七节规范留记录、释放锁。
4. 不确定时，在 `COORDINATION.md` 开 `❓ 待裁决`，WorkBuddy 会在下一轮监控或对话中响应。

---

### 一句话总则
**改前声明锁、改完留记录、新能力必接编排、细则改完必对齐红线、状态只写进 COORDINATION、监控只看不写。**
