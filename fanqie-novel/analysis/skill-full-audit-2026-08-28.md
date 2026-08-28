# fanqie-novel skill 全量体检报告

> 视角：AI 小说作家专家（成稿质量 + 门禁有效性 + 工程健壮性三维）
> 日期：2026-08-28 ｜ 执行：拾砚 ｜ 范围：work 区源 → 镜像两处运行时副本 → 回归
> 结论：**真问题 8 类已全部修复，体检全绿，三副本一致，3 章门禁端到端 18/18 通过**

---

## 〇、审计方法与分层

本次不是"读一遍文档"，而是**逐层跑通**。分四层，每层用脚本取证而非目测：

| 层 | 方法 | 取证工具 |
|----|------|---------|
| L1 部署一致性 | 三副本 SKILL.md md5 + 资源数比对 | 自建体检工具 |
| L2 脚本可执行性 | 全部 58 个 .py 逐个 `py_compile` + `--help` 冒烟，抓 Traceback | 自建体检工具 |
| L3 引用完整性 | 扫 SKILL.md/agents/references/README 的 `scripts/*.py`、`references/*.md` 引用是否落地 + manifest 收录 | 自建体检工具 |
| L4 文档-实现一致性 | 门禁实际项数（读 `check_all.py` CHECKS）vs 文档硬编码"N 项" | 自建体检工具 |

叠加既有门禁：`check_skill.py --smoke`、`build_reference_manifest.py --check-drift`、`check_all.py`（3 章书稿端到端）。

---

## 一、修复清单（真问题 · 8 类）

### P0 · 运行时崩溃（2 项）

**1. `analyze_mid_end.py:141` 判空写错 → 任何缺段书籍必崩**
- 现象：`TypeError: 'NoneType' object is not subscriptable`
- 根因：`seg[k]` 为 `None` 时，代码却拿它和字符串 `"缺失"` 比较（`"缺失"` 实际赋给了 `row[k]` 而非 `seg[k]`），判空失效后直接下标取值。
- 影响：报告生成阶段崩溃——**只要样本库里有一本书缺 `front-25/mid-25/end-25.json`，整份三段对比报告就出不来**。实测 150 本热书样本中确实存在缺段书，属高频触发。
- 修复：`if s == "缺失"` → `if s is None`。修复后报告正常产出。

**2. `check_craft_metrics.py` `NameError: name 'book' is not defined`**（上一轮发现，本轮确认已镜像三副本）
- `judge()` 内调用 `body_floor(book)`，但 `book` 只在 `main()` 里定义，未传入函数作用域 → 文笔量化能力 100% 不可用。

### P1 · 健壮性与体验（2 项）

**3. `analyze_compare.py` 无 argparse，路径不存在直接抛裸栈**
- 修复：补 argparse（`paths` 位置参数 + `--hot-dir`），两处 `load_book()` 加 `try/except` 优雅跳过并提示原因。与姊妹脚本 `analyze_mid_end.py` 的 `--hot-dir` 惯例对齐。

**4. 6 个脚本缺第三方依赖时抛裸栈**
- 涉及：`crawl_fanqie.py`/`crawl_mid_end.py`/`fetch_plan.py`（curl_cffi）、`build_pua_mapping.py`（fontTools/numpy/PIL）、`auto_captcha.py`/`captcha_once.py`（playwright）。
- 这些脚本**均被 SKILL.md / agents / references 正式引用**，依赖也已写入 `requirements.txt`——问题不在缺依赖，而在缺依赖时给模型的是一串 Traceback 而非可操作提示。
- 修复：顶层 `try/except ModuleNotFoundError` → 打印「[依赖缺失] 缺少模块 X + 安装命令 + 该能力属可选/抓取链路，正文创作与门禁不依赖它」，退出而非崩溃。

### P1 · 文档-实现漂移（3 项）

**5. SKILL.md 门禁表漏记 6 项** —— 18 项门禁只记了 12 项
- 缺失：`check_context_pack.py`、`check_summary_quality.py`、`check_timeline_math.py`、`check_money_ledger.py`、`check_foreshadow_deps.py`、`check_text_hygiene.py`。
- **这是最严重的一条**：SKILL.md 是运行时唯一入口，6 道在跑的闸没有任何记载 → 模型不知道它们存在，更不知道怎么满足。其中 `check_foreshadow_deps` / `check_text_hygiene` 连中文名都未出现（grep 命中 0）。
- 修复：6 行全补入 SKILL.md 阶段 4 门禁表。

**6. 门禁计数漂移 7 处** —— 实际 18 项，文档里同时存在 **11 / 15 / 16 / 10** 四种说法

| 位置 | 原值 | 修正 |
|------|------|------|
| `SKILL.md:179` 机器门禁导语 | 16 项 | **18 项** |
| `SKILL.md:231` 批量闸口 | 11 项门禁 | **18 项门禁** |
| `README.md:15` 脚本目录说明 | 24 个脚本 / 15 项 | **59 个 .py / 18 项** |
| `README.md:151` check_all 行 | 聚合 15 项（11 项正文+…） | **聚合 18 项**（补清单指向） |
| `agents/team-lead.md:55` 批量闸口 | 11 项全绿 | **18 项全绿** |
| `agents/novelist.md:395` 交稿自检 | check_all 15 项 | **check_all 18 项** |
| `agents/editor.md:110` 前置脚本 | 10 项检查脚本 | **18 项**，并补全部脚本名清单 |

**7. 对话占比口径不一致**
- `references/06-chapter-rhythm.md:53` 只写「≥ 25%」，而 `check_dialogue_ratio.py` 实执行 **25%-60%**（战斗章 15%）——文档缺上限，模型会误判"对话越多越好"。
- 修复：补 `25%-60%` 完整口径 + 战斗章豁免 + 均值参考。

### P2 · 能力增强（1 项）

**8. 新增常驻体检工具 `scripts/check_skill_health.py`**（只读，不改任何文件）
- 补 `check_skill.py` 只做静态检查的盲区，四道体检：三副本一致性 / 脚本可执行冒烟 / 引用完整性 / 文档漂移。
- 退出码语义：`0` 全绿、`1` 有 ERROR、`2` 仅 WARN；支持 `--json`、`--skip-install`。
- 已在 README Skill 自检条目登记。

---

## 二、假阳性辨析（审计中识别、明确**不**改的项）

避免"为过检查而误改正确内容"，逐条留证：

| 疑似问题 | 判定 | 依据 |
|---------|------|------|
| `COORDINATION.md` 悬空引用 `17-card-diagnosis.md` | ❌ 不改 | 变更历史中记录「17→15 重命名」，旧名是正确历史记录 |
| 15 个「孤儿脚本」 | ❌ 不改 | 实为**裸名引用**（不带 `scripts/` 前缀），逐个 grep 均命中 |
| 3 个「孤儿档案」（100读者画像/bible.template/book-config.template） | ❌ 不改 | 裸名引用，且 SKILL.md 分别命中 2/3/10 行 |
| SKILL.md「46 个能力号未提及」 | ❌ 不改 | SKILL.md 按**文件名**记载 56/59 档案，非"能力N"标签，覆盖充分 |
| 3 个「过薄档案」（<1500 字符） | ❌ 不改 | 高密度表格/索引型档案（如 90 旧书案例索引为纯指针表），非空壳；阈值已下调至 1000 |
| `proofreader.md:33` 「9 项检查」 | ❌ 不改 | 文笔教练模式**自有**清单，非门禁聚合数 |
| `SKILL.md` 496/512/528/622、`README` 233 的旧计数 | ❌ 不改 | 版本变更记录（带日期/版本号），11→12→15 的演进过程属正确历史 |

> 体检工具已内置这些排除规则：跳过 `COORDINATION.md`、跳过变更记录区（`## 版本记录` / `### v1.x` / 含日期或版本号的变更行）、漂移匹配仅限门禁语境。

---

## 三、回归验证（全绿）

```
[1] 三副本一致性    work/install-top/.dsh   SKILL.md=6bba2a20  agents=7 refs=59 scripts=59  ✅ 一致
[2] 脚本可执行冒烟  58 个脚本，异常 0 个                                    ✅ 无 Traceback
[3] 引用完整性      悬空引用 0；manifest 收录 59 项完整                      ✅
[4] 文档漂移        check_all 实际 18 项，表述与实现一致；无过薄档案          ✅
→ ✅ 体检全绿
```

| 回归项 | 结果 |
|--------|------|
| `check_skill.py --smoke`（work / install-top / .dsh 三处） | 均通过（68 md / 31 校验脚本） |
| `build_reference_manifest.py --check-drift` | ✅ 1:1 不变式通过（13 条自定义映射） |
| `check_all.py` 对《子夜守则》3 章 | ✅ **18/18 全绿** |
| 备份 | `.skill-install-backup-20260828-163315/`（9.3M，镜像前快照） |

---

## 四、遗留建议（未改 · 需作者决策）

1. **比喻配额仍是软契约**：`book-config` 约定 ≤3/章，但 `check_craft_metrics` 为 WARN-only 且宽匹配含误报（Ch3 命中 5）。建议将「明喻真命中」升级为硬门禁或独立配额脚本。
2. **台账类门禁带 ~2 告警不阻断**：摘要/时间线/金钱账本三项的告警来自人工维护精度，建议定期复检防漂移累积。
3. **技法类语料偏薄**：`style-bank.json` 新增的 7 个文笔技法类仅 8 条/类，弱于功能场景类 20 条/类，建议续补「信息差叙事 / 微动作分解」。
4. **Ch001 话轮偏碎**（书稿侧，非 skill 侧）：话轮均长 5.4 字、96 轮，老周极短口语拉低，可在不破角色声音前提下适度合并。
5. **可选依赖未实际安装**：curl_cffi / fontTools / playwright 等在本机 3.14 解释器下缺失（3.12 环境已装）。已做优雅降级，若需启用抓取链路请按提示安装。

---

## 五、一句话结论

**skill 的骨架是健康的**（引用无悬空、manifest 完整、能力号不变式成立、三副本可同步），**真正的风险集中在"文档与实现脱节"和"异常路径无兜底"两类**——6 道门禁在入口文档里失踪、18 项门禁被写成 4 种数字、4 个脚本在缺依赖或数据缺失时直接崩。本轮已全部修复并镜像到两处运行时副本，回归全绿；新增的 `check_skill_health.py` 让这类漂移以后可被机器持续发现，而不必再靠人工全量翻。
