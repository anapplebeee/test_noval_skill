# 作品契约（book-config.md）

> 每本书单独保存一份在 `novel/settings/book-config.md`。动笔与审稿前必读。

## 一、基础定位（必填）

- PLATFORM_MODE: fanqie-short | fanqie-serial | qidian-serial
- GENRE_PACK: xianxia | xuanhuan | urban | suspense | historical | scifi | romance | infinite | light-novel | custom
- SUB_GENRE: （可选副标签，如 规则怪谈 / 古典志怪 / 职场商战 / 历史权谋）
- TARGET_WORDS_PER_CHAPTER: 2500（短故事填总目标字数，如 10000）
- POV_MODE: single-third（单第三人称）| first-person（第一人称）| multi-third（有限多视角）
- DEVICE: none（无金手指/现实逻辑）| artifact（异物/传承）| rule（特殊规则/信息差）| system（系统面板）

## 二、一句话卖点与差异化

- 核心卖点：
- 差异化亮点（2–3 条）：
- 明确不写的雷点/套路：

## 三、文风基调与禁忌

- 叙事语感：（例如：冷峻克制、偏古典文书质感 / 番茄快节奏口语悬疑 / 轻松市井吐槽）
- 时代/领域词汇纪律：（例如：古典仙侠或历史禁用“摘要/数据/机制”等现代办公词）
- 本书特别豁免：（如系统面板使用【】、刻意保留的修辞习惯）

## 九、风格锚点与去 AI 腔

### 6. 风格锚点银行

> 放入 3–8 组你最认可的段落或“改前 vs 改后”对照。支持用 `python3 scripts/ingest_style_anchor.py --book-config novel/settings/book-config.md ...` 自动追加。

| 场景类型 | 改前（不要这样写） | 改后（照这种质感写） | 原因 |
|---|---|---|---|
| 情绪 | 他心里十分愤怒，眼中闪过一丝寒意。 | 他把茶盏放回桌面，指节抵着杯沿停了一息，没接话。 | 去掉抽象情绪标签，用克制动作落地 |

**维护规则**：每 10 章清理一次，上限 20 条，优先保留作者亲手改定过的最新样例。
