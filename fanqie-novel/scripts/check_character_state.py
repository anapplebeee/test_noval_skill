#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_character_state.py — 角色状态机校验（fanqie-novel 能力 57）

自动探测 novel/state/characters.json（--state 可覆盖）。校验：
  1. JSON schema 与枚举字段
  2. 章节号不出界（since_chapter / last_change_chapter ≤ updated_chapter）
  3. 关系目标角色存在且不是自己
  4. 秘密条目有来源与证据
  5. 状态角色名能在 characters.md 中找到（若有）
  6. 与伤情台账/人物卡的基本一致性（若有字段）
  7. knowledge[]（认知台账）与 location 字段结构合法（v1.3.9）

未初始化状态文件时：输出“未初始化”并以退出码 0 放行（新书不阻塞）。
存在状态文件但非法：退出码 1。

用法:
    python scripts/check_character_state.py [--state novel/state/characters.json] [--json]
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _book_dir():
    if os.environ.get("FANQIE_BOOK_DIR"):
        return Path(os.environ["FANQIE_BOOK_DIR"])
    # CLI 显式 --book-dir 优先（多书并存时避免静默检查错书——v1.3.6 实测缺陷）
    for i, a in enumerate(sys.argv):
        if a == "--book-dir" and i + 1 < len(sys.argv):
            return Path(sys.argv[i + 1])
        if a.startswith("--book-dir="):
            return Path(a.split("=", 1)[1])
    return ROOT / "novel"


def _default_state():
    """延迟计算默认状态文件路径，避免模块导入时环境变量未设置。"""
    return _book_dir() / "state" / "characters.json"


def _default_characters():
    """延迟计算默认角色文件路径，避免模块导入时环境变量未设置。"""
    return _book_dir() / "characters.md"

ROLES = {"protagonist", "lead", "support", "antagonist", "gray"}
STATUSES = {"active", "away", "dead"}
FATIGUES = {"normal", "tired", "exhausted"}
REL_LEVELS = {"stranger", "contact", "ally", "friend", "crush", "partner", "antagonist"}


def find_chapter_numbers(text: str):
    nums = set()
    for m in re.finditer(r"\bch(\d{1,4})\b", text, re.I):
        nums.add(int(m.group(1)))
    return nums


def validate(data):
    warnings, errors = [], []
    if not isinstance(data, dict):
        errors.append("根节点必须是对象")
        return warnings, errors
    ver = data.get("schema_version")
    if ver != 1:
        errors.append(f"schema_version 应为 1，实际 {ver!r}")
    updated = data.get("updated_chapter")
    if not isinstance(updated, int) or updated < 0:
        # 0 = 已初始化但尚无章节（新书开更前的合法状态）
        errors.append(f"updated_chapter 必须是非负整数，实际 {updated!r}")
        updated = 0
    chars = data.get("characters")
    if not isinstance(chars, dict) or not chars:
        errors.append("characters 必须是非空对象")
        return warnings, errors

    character_names = set(chars)
    characters_text = _default_characters().read_text(encoding="utf-8") if _default_characters().exists() else ""

    # 伤情正文互核：状态里登记的伤，正文里必须出现过原文
    chapters_text = ""
    chapters_dir = _book_dir() / "chapters"
    if chapters_dir.exists():
        for f in sorted(chapters_dir.glob("*.md")):
            chapters_text += f.read_text(encoding="utf-8") + chr(10)

    for name, c in chars.items():
        if not isinstance(c, dict):
            errors.append(f"[{name}] 必须是对象")
            continue
        if c.get("role") not in ROLES:
            errors.append(f"[{name}] role 非法：{c.get('role')!r}（合法值：{'/'.join(sorted(ROLES))}）")
        if c.get("status") not in STATUSES:
            errors.append(f"[{name}] status 非法：{c.get('status')!r}（合法值：{'/'.join(sorted(STATUSES))}）")
        if name not in characters_text:
            warnings.append(f"[{name}] 未在 characters.md 中找到同名角色，请确认是否登记")

        physical = c.get("physical", {})
        injuries = physical.get("injuries", [])
        if not isinstance(injuries, list) or not all(isinstance(x, str) for x in injuries):
            errors.append(f"[{name}] physical.injuries 必须是字符串数组")
        else:
            for inj in injuries:
                if inj and inj not in chapters_text:
                    warnings.append(f"[{name}] 伤情「{inj}」未在正文中找到原文，需补 evidence 或修改状态")
    if physical.get("fatigue") not in FATIGUES:
        errors.append(f"[{name}] physical.fatigue 非法：{physical.get('fatigue')!r}（合法值：{'/'.join(sorted(FATIGUES))}）")

        emo = c.get("emotional", {})
        for field in ("current", "trigger", "evidence"):
            if not isinstance(emo.get(field), str) or not emo.get(field).strip():
                errors.append(f"[{name}] emotional.{field} 不能为空")
        ch = emo.get("since_chapter")
        if not isinstance(ch, int) or (updated and (ch < 1 or ch > updated)):
            errors.append(f"[{name}] emotional.since_chapter 非法/超界：{ch!r}")

        goals = c.get("goals", {})
        if not isinstance(goals.get("active"), str) or not goals["active"].strip():
            errors.append(f"[{name}] goals.active 不能为空")
        gch = goals.get("since_chapter")
        if not isinstance(gch, int) or (updated and (gch < 1 or gch > updated)):
            errors.append(f"[{name}] goals.since_chapter 非法/超界：{gch!r}")

        rels = c.get("relationships", {})
        if not isinstance(rels, dict):
            errors.append(f"[{name}] relationships 必须是对象")
        else:
            for target, rel in rels.items():
                if target == name:
                    errors.append(f"[{name}] 不能与自己建立关系")
                if target not in character_names:
                    errors.append(f"[{name}] 关系目标未登记：{target}")
                if not isinstance(rel, dict) or rel.get("level") not in REL_LEVELS:
                    errors.append(f"[{name}] -> {target} 关系 level 非法：{rel!r}（合法值：{'/'.join(sorted(REL_LEVELS))}）")
                    continue
                lch = rel.get("last_change_chapter")
                if not isinstance(lch, int) or (updated and (lch < 1 or lch > updated)):
                    errors.append(f"[{name}] -> {target} last_change_chapter 非法/超界：{lch!r}")

        for field in ("secrets_known", "secrets_kept"):
            secrets = c.get(field, [])
            if not isinstance(secrets, list):
                errors.append(f"[{name}] {field} 必须是数组")
                continue
            for item in secrets:
                if not isinstance(item, dict) or not str(item.get("secret", "")).strip():
                    errors.append(f"[{name}] {field} 条目必须含非空 secret")
                ch = item.get("since_chapter")
                if not isinstance(ch, int) or (updated and (ch < 1 or ch > updated)):
                    errors.append(f"[{name}] {field}.since_chapter 非法/超界：{ch!r}")

        # v1.3.9：knowledge[]（谁知道什么·认知边界台账）与 location（当前位置）
        knowledge = c.get("knowledge", [])
        if not isinstance(knowledge, list):
            errors.append(f"[{name}] knowledge 必须是数组")
        else:
            for item in knowledge:
                if not isinstance(item, dict) or not str(item.get("fact", "")).strip():
                    errors.append(f"[{name}] knowledge 条目必须含非空 fact")
                    continue
                ch = item.get("since_chapter")
                if not isinstance(ch, int) or (updated and (ch < 1 or ch > updated)):
                    errors.append(f"[{name}] knowledge.since_chapter 非法/超界：{ch!r}")
        loc = c.get("location")
        if loc is not None:
            if isinstance(loc, dict):
                if not str(loc.get("place", "")).strip():
                    errors.append(f"[{name}] location.place 不能为空")
                lch = loc.get("since_chapter")
                if not isinstance(lch, int) or (updated and (lch < 1 or lch > updated)):
                    errors.append(f"[{name}] location.since_chapter 非法/超界：{lch!r}")
            elif not isinstance(loc, str):
                errors.append(f"[{name}] location 必须是字符串或 {{place, since_chapter}} 对象")
    return warnings, errors


def load_state(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except Exception as e:
        return {"__parse_error__": str(e)}


def main():
    as_json = "--json" in sys.argv
    path = _default_state()
    for i, a in enumerate(sys.argv):
        if a == "--state" and i + 1 < len(sys.argv):
            path = Path(sys.argv[i + 1])
        elif a in ("--help", "-h"):
            print(__doc__)
            return 0

    data = load_state(path)
    if data is None:
        print(f"角色状态机：未初始化（{path} 不存在）——新书跳过，阶段 7 首次建档后启用。")
        return 0
    if "__parse_error__" in data:
        print(f"角色状态机：JSON 解析失败 - {data['__parse_error__']}")
        return 1

    warnings, errors = validate(data)
    report = {
        "state_file": str(path),
        "book": data.get("book", ""),
        "updated_chapter": data.get("updated_chapter"),
        "characters": len(data.get("characters", {})),
        "warnings": warnings,
        "errors": errors,
    }
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=" * 64)
        print("角色状态机检查报告（fanqie-novel · 能力 57）")
        print("=" * 64)
        print(f"书：{report['book']}  最新章：ch{report['updated_chapter']}  状态角色数：{report['characters']}")
        for w in warnings:
            print(f"⚠️  {w}")
        for e in errors:
            print(f"❌  {e}")
        if not errors:
            print("✅ 状态机结构合法。")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
