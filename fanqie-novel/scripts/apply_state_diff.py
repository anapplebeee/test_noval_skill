#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_state_diff.py — 把单章 state diff 应用到 novel/state/characters.json

diff 格式（模板见 novel/state/state-diff.template.json）：
{
  "chapter": 11,
  "changes": [
    {"character": "钱有余", "field": "emotional.current", "value": "警觉", "evidence": "ch11 原文句"},
    {"character": "钱有余", "field": "relationships.秦照雪.level", "value": "friend", "note": "事件说明", "evidence": "ch11 原文句"},
    {"character": "钱有余", "field": "secrets_known.add", "value": "新秘密内容", "evidence": "ch11 原文句"},
    {"character": "钱有余", "field": "knowledge.add", "value": "腾退红线文件已签", "note": "来源：王婶口述", "evidence": "ch11 原文句"},
    {"character": "钱有余", "field": "location", "value": "市场管理处", "evidence": "ch11 原文句"}
  ]
}

用法:
    python scripts/apply_state_diff.py --state novel/state/characters.json --diff novel/state/state-diff-ch011.json
    python scripts/apply_state_diff.py --state ... --diff ... --write   # 合入并保存
"""
import argparse
import copy
import json
import sys
from pathlib import Path


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception as e:
        print(f"读取失败 {p}: {e}")
        sys.exit(2)


def validate_change(data, change, chapter, issues):
    name = change.get("character")
    field = change.get("field", "")
    value = change.get("value")
    evidence = change.get("evidence", "").strip()
    if not name or name not in data.get("characters", {}):
        issues.append(f"角色不存在：{name!r}")
        return False
    if not field:
        issues.append(f"[{name}] field 为空")
        return False
    if not evidence:
        issues.append(f"[{name}] {field} 缺 evidence")
        return False
    allowed = {
        "physical.injuries", "physical.fatigue", "physical.carried_items", "physical.appearance_change",
        "emotional.current", "emotional.trigger", "emotional.evidence",
        "goals.active", "goals.blocked_by",
        "secrets_known.add", "secrets_kept.add", "voice_anchor",
        "knowledge.add", "location",
    }
    FATIGUE_ENUM = {"normal", "tired", "exhausted"}
    LEVEL_ENUM = {"stranger", "contact", "ally", "friend", "crush", "partner", "antagonist"}
    if field == "physical.fatigue" and value not in FATIGUE_ENUM:
        issues.append(f"[{name}] physical.fatigue 非法值 {value!r}（允许：{'|'.join(sorted(FATIGUE_ENUM))}）")
        return False
    if field.startswith("relationships.") and field.endswith(".level"):
        if value not in LEVEL_ENUM:
            issues.append(f"[{name}] {field} 非法值 {value!r}（允许：{'|'.join(sorted(LEVEL_ENUM))}）")
            return False
    if field in allowed:
        return True
    if field.startswith("relationships.") and field.count(".") >= 2:
        return True
    issues.append(f"[{name}] 不支持的 field：{field}")
    return False


def apply_change(char, change, chapter):
    field = change["field"]
    value = change.get("value")
    evidence = change.get("evidence", "")
    note = change.get("note", "")

    if field == "physical.injuries":
        char.setdefault("physical", {})["injuries"] = value if isinstance(value, list) else [value]
    elif field == "physical.fatigue":
        char.setdefault("physical", {})["fatigue"] = value
    elif field == "physical.carried_items":
        char.setdefault("physical", {})["carried_items"] = value if isinstance(value, list) else [value]
    elif field == "physical.appearance_change":
        char.setdefault("physical", {})["appearance_change"] = value
    elif field == "emotional.current":
        emo = char.setdefault("emotional", {})
        emo["current"] = value
        emo["since_chapter"] = chapter
        emo["evidence"] = evidence
        if change.get("trigger"):
            emo["trigger"] = change["trigger"]
    elif field == "emotional.trigger":
        char.setdefault("emotional", {})["trigger"] = value
        char["emotional"]["since_chapter"] = chapter
        char["emotional"]["evidence"] = evidence
    elif field == "emotional.evidence":
        char.setdefault("emotional", {})["evidence"] = value
        char["emotional"]["since_chapter"] = chapter
    elif field == "goals.active":
        g = char.setdefault("goals", {})
        g["active"] = value
        g["since_chapter"] = chapter
        if change.get("blocked_by"):
            g["blocked_by"] = change["blocked_by"]
    elif field == "goals.blocked_by":
        char.setdefault("goals", {})["blocked_by"] = value
        char["goals"]["since_chapter"] = chapter
    elif field == "secrets_known.add":
        items = char.setdefault("secrets_known", [])
        if not any(x.get("secret") == value for x in items):
            items.append({"secret": value, "since_chapter": chapter, "evidence": evidence})
    elif field == "secrets_kept.add":
        items = char.setdefault("secrets_kept", [])
        if not any(x.get("secret") == value for x in items):
            items.append({"secret": value, "since_chapter": chapter, "evidence": evidence})
    elif field == "voice_anchor":
        char["voice_anchor"] = value
    elif field == "knowledge.add":
        items = char.setdefault("knowledge", [])
        if not any(x.get("fact") == value for x in items):
            items.append({
                "fact": value,
                "since_chapter": chapter,
                "source": note or evidence,
            })
    elif field == "location":
        char["location"] = {"place": value, "since_chapter": chapter, "evidence": evidence}
    elif field.startswith("relationships."):
        target = field.split(".", 1)[1].rsplit(".", 1)[0]
        attr = field.rsplit(".", 1)[1]
        rel = char.setdefault("relationships", {}).setdefault(target, {})
        if attr in ("level", "note"):
            rel[attr] = value
            rel["last_change_chapter"] = chapter
            if note:
                rel["note"] = note


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--diff", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    data = load(args.state)
    diff = load(args.diff)
    chapter = diff.get("chapter")
    if not isinstance(chapter, int) or chapter < 1:
        print("diff.chapter 必须是正整数")
        return 2
    changes = diff.get("changes", [])
    if not isinstance(changes, list) or not changes:
        print("diff.changes 必须是非空数组")
        return 2

    issues = []
    valid = [c for c in changes if validate_change(data, c, chapter, issues)]
    if issues:
        print("校验失败：")
        for i in issues:
            print(" -", i)
        return 1

    result = copy.deepcopy(data)
    for c in valid:
        apply_change(result["characters"][c["character"]], c, chapter)
    result["updated_chapter"] = max(int(data.get("updated_chapter", 0)), chapter)

    if args.write:
        Path(args.state).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已合入 {len(valid)} 条变更 -> {args.state}（updated_chapter={result['updated_chapter']}）")
    else:
        print(f"dry-run：{len(valid)} 条变更可合入。加 --write 落盘。")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
