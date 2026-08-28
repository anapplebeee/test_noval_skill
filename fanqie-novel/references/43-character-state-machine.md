# 43 角色状态机 · 能力 57（Character State Machine）

> 用途：把“人物是谁”和“人物现在怎样”分离。`characters.md` 是静态人设卡，`novel/state/characters.json` 是每章更新的运行态。长篇小说最常见的崩坏不是设定忘写，而是状态跳变：上一章还在恐惧，这一章若无其事；关系一夜升温；伤情凭空消失。
> 铁律：**状态迁移必须有章节来源与证据**。没有来源的迁移 = 未发生。

## 一、文件与更新时机

| 文件 | 说明 |
|------|------|
| `characters.md` | 静态卡：七要素/声音卡/外貌锚/灰度光谱（08 号人物塑造档案；原 07 号已并入） |
| `novel/state/characters.json` | 运行态：身体/情绪/目标/关系/秘密，每章更新 |
| `scripts/check_character_state.py` | 机器校验：schema、章节号、关系目标、状态来源 |

更新时机：阶段 7（更新资料库）。novelist 写完后提交本章 **state diff**（哪些字段变了、来源段、证据句），architect/editor 复核后合入 JSON。缺少 diff 视为“本章没有人物状态变化”，允许，但需在章节摘要登记。

## 二、JSON schema

```json
{
  "book": "书名",
  "schema_version": 1,
  "updated_chapter": 10,
  "characters": {
    "角色名": {
      "role": "protagonist|lead|support|antagonist|gray",
      "status": "active|away|dead",
      "physical": {
        "injuries": [],
        "fatigue": "normal|tired|exhausted",
        "carried_items": [],
        "appearance_change": ""
      },
      "emotional": {
        "current": "",
        "trigger": "",
        "since_chapter": 1,
        "evidence": ""
      },
      "goals": {
        "active": "",
        "blocked_by": "",
        "since_chapter": 1
      },
      "relationships": {
        "目标角色": {
          "level": "stranger|contact|ally|friend|crush|partner|antagonist",
          "last_change_chapter": 1,
          "note": ""
        }
      },
      "secrets_known": [
        {"secret": "", "since_chapter": 1, "evidence": ""}
      ],
      "secrets_kept": [
        {"secret": "", "since_chapter": 1, "evidence": ""}
      ],
      "voice_anchor": "",
      "knowledge": [
        {"fact": "角色本章新得知的一条信息", "since_chapter": 10, "source": "来源说明"}
      ],
      "location": {
        "place": "角色章末所在地点",
        "since_chapter": 10,
        "evidence": "ch10 原文证据句"
      }
    }
  }
}
```

## 三、铁律

1. **身体连续**：伤情必须出现在 `physical.injuries` 中，并与 `check_injury_ledger.py` 台账一致；恢复时移出并写 `appearance_change`。
2. **情绪有来源**：`emotional.current/trigger/evidence` 三项缺一不可；跨章跳变必须在新章正文有可见事件（不是作者说“他变了”）。
3. **关系有台阶**：`level` 只能逐级或经事件跳级，且 `last_change_chapter` 必须指向关系变化的那一章。
4. **秘密单向**：`secrets_known` 只记角色实际知道的信息；不得把作者视角/读者视角信息塞进角色。
5. **目标可阻塞**：`goals.active` 与 `blocked_by` 同源更新；连续 2 章无推进要在章节摘要写明原因。
6. **状态 diff 与正文同存**：JSON 改动必须有 `since_chapter` + `evidence`；无法给出证据的改动退回。

## 四、与既有档案/脚本接驳

| 接驳点 | 作用 |
|--------|------|
| `check_character_state.py` | schema/章节号/关系引用/knowledge/location 结构校验，加入 check_all |
| `check_knowledge_boundary.py` | 认知边界反向检查：knowledge[] 越权/空白/since_chapter 超界（v1.3.9） |
| `check_injury_ledger.py` | 伤情台账与 `physical.injuries` 互核 |
| `check_continuity_ledger.py` | LV/能力次数/HP 连续 |
| `09-continuity-tracking.md` §六 | 五链内容审计 |
| `build_context_pack.py` | 写前自动注入角色当前状态摘要 |
| `08-character-design.md` | 静态人设与声音卡 |

## 五、单章 state diff 格式与合入

- 模板：`novel/state/state-diff.template.json`（每章一份 `state-diff-chNNN.json`）。
- 支持字段：`physical.injuries/fatigue/carried_items/appearance_change`、`emotional.current/trigger/evidence`、`goals.active/blocked_by`、`relationships.<目标>.level/note`、`secrets_known.add`、`secrets_kept.add`、`voice_anchor`、`knowledge.add`（认知台账·谁知道什么）、`location`（当前位置）。
- 合入：`python scripts/apply_state_diff.py --state novel/state/characters.json --diff novel/state/state-diff-ch011.json --write`。
- 校验：每条变更必须有 `evidence`；关系变更自动写 `last_change_chapter`，情绪/目标变更自动写 `since_chapter`。
- `knowledge.add`：合入时自动去重（同 `fact` 不重复写入）；`source` 填来源（谁说/哪看到），缺省回填 `evidence`。
- `location`：覆盖写，不追加；对象格式 `{place, since_chapter, evidence}`。

## 六、knowledge[] 与 location 字段说明

| 字段 | 类型 | 用途 | 写入规则 |
|------|------|------|----------|
| `knowledge[]` | `[{fact, since_chapter, source}]` | 角色**实际知道**的信息台账（不是作者知道的） | 每章有新知时 `knowledge.add`；同 fact 自动去重；跨章越界触发 FAIL |
| `location` | `{place, since_chapter, evidence}` 或 `string` | 角色章末所在地点 | 覆盖写；用于 `check_knowledge_boundary.py` 反向检查（角色不该知道的地点信息/角色行踪矛盾） |

**易错点**：
1. `knowledge` 只记**角色本人在正文里实际接触过**的信息；作者旁白/上帝视角不算。
2. `knowledge.since_chapter` 必须 ≥1 且 ≤ `updated_chapter`；超界 = 工具 bug。
3. 角色**不知道的事**不会进 `knowledge[]`（用 `check_knowledge_boundary.py` 反向扫——越权 = 章纲里写了角色知道，但 knowledge[] 里没有来源）。
4. `location` 非必填；若角色整章未移动，可不写。
