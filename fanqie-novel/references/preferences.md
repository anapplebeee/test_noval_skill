# 偏好记忆与中断续写协议（跨会话机制）

> 来源灵感：chinese-novelist skill 的「偏好系统 + 写作计划 JSON + 中断续写」。
> 本文件为 fanqie-novel 多智能体流水线补上**跨会话持久化**能力：让团队记住用户创作偏好，并能从意外中断处续写。

---

## 一、用户偏好系统（user-preferences.json）

### 存储位置

`novel/settings/user-preferences.json`（与 `book-config.md` 同目录；首次使用自动创建）。

### 数据结构

```json
{
  "version": 1,
  "updatedAt": "2026-07-30",
  "preferences": {
    "favoriteGenres": [],
    "preferredProtagonist": "",
    "preferredPerspective": "",
    "preferredTone": "",
    "typicalChapterCount": null,
    "styleReferences": [],
    "dislikes": [],
    "creationHistory": []
  }
}
```

### 偏好更新规则

| 时机 | 行为 |
|------|------|
| Phase 0 每完成一轮架构师团评议 | 静默将用户确认的关键选择（题材/层级/主角设定/视角/基调）同步到偏好文件（追加/更新，不删历史） |
| 用户说「记住我的偏好」 | 保存当前本书配置到偏好 |
| 用户说「忘记 XX 偏好」 | 清除指定维度 |
| 用户说「重置偏好」 | 清空所有偏好数据 |
| 一部长篇创作完成 | 把作品信息（书名/题材/层级/章数）追加到 `creationHistory` |

### 偏好如何影响交互

1. **启动欢迎语**：有偏好时显示「欢迎回来！基于你之前的创作习惯，我为你做了推荐（⭐ 标记）。」
2. **选项排序**：架构师团调研提案时，把匹配 `favoriteGenres` 的题材排前面。
3. **常用标记**：Q5/Q8 等深度定制项用 ⭐ 标记「你的常用 / 上次选择」。
4. **需求报告**：结合偏好给个性化建议（如「你之前偏好悬疑+第三人称限制，这次要不要试试多视角？」）。
5. **风格参考追问**：优先推荐 `styleReferences` 中的作者/作品。
6. **随机生成**：优先从偏好范围内随机选取，保持一致性。

### 错误恢复

- **偏好文件损坏**：JSON 解析失败时忽略偏好，用默认配置，并在后台重建文件。

---

## 二、进度追踪系统（progress.json）

### 存储位置

`novel/settings/progress.json`（Phase 0 初始化时创建，主理人维护）。

### 数据结构

```json
{
  "book": "小说名",
  "modelProfile": "DS",
  "level": "A",
  "status": "in_progress",
  "chapters": [
    {
      "chapterNumber": 1,
      "title": "章节名",
      "file": "novel/chapters/volume-1/chapter-01.md",
      "status": "completed",
      "wordCount": 0,
      "wordCountPass": true,
      "passGate": "dual-pass",
      "retryCount": 0
    }
  ],
  "updatedAt": "2026-07-30"
}
```

### 字段说明

| 字段 | 含义 |
|------|------|
| `status`（顶层） | `planning` / `in_progress` / `validating` / `completed` |
| `chapters[].status` | `pending` / `in_progress` / `completed` / `failed` |
| `passGate` | 本章实际走的门控：`dual-pass`（双门）/ `editor-only`（A级）/ `proof-only`（B级） |
| `wordCountPass` | 字数红线是否通过（由 `scripts/check_chapter_wordcount.py` 写入） |
| `retryCount` | 自动校验修复循环累计重试次数（上限 3） |

### 作用

- **进度跟踪**：记录每章创作状态与门控结果。
- **中断续写**：Phase 0 读取 JSON，检测 `status` 为 `in_progress`/`validating` 且未全部 `completed` 的项目，询问「继续上次的《XXX》？」。
- **校验依据**：全稿自动校验（`python scripts/check_all.py --all <章目录>` 全量门禁）基于 JSON 批量检查字数。
- **JSON 损坏处理**：解析失败时，由 `scripts/check_chapter_wordcount.py --all` 重建字数状态；章节存在性以 `novel/chapters/` 目录为准。

---

## 三、中断续写检测流程（Phase 0 第 0 步）

每次触发 skill 时，主理人首先执行：

1. **加载偏好**：读 `novel/settings/user-preferences.json`，用于选项排序与欢迎语。
2. **扫描未完成项目**：读 `novel/settings/progress.json`。
   - `status == in_progress` 或 `validating`，且存在非 `completed` 章节 → 展示进度（X/Y 章已完成），提供：
     - 「继续上次创作」→ 从中断章进入 Phase 2 量产。
     - 「开始新作品」→ 进入 Phase 0 评议。
   - 无未完成项目 → 正常进入 Phase 0 创意工坊。
3. **快捷入口检测**：若用户首条输入已含题材/主角/冲突，展示提取结果，提供「直接规划 / 先确认 / 走问答」三选项（与 chinese-novelist 一致）。

> 与既有「废弃重写 / 回溯修改」不冲突：续写只恢复「未写完的章节」，已定稿章节（含 v1.1 / supersede）保持不动。
