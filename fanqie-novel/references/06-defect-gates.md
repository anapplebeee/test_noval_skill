# 06 · 13 项确定性缺陷门禁说明

唯一入口：
```bash
python3 scripts/check_all.py --all novel/chapters --book-dir novel --config novel/settings/book-config.md
```

## 核心口径（不可误用）

- **13 项全部通过（exit 0）= 正文没有已定义的确定性技术错误**，绝不代表剧情精彩、文风好或能爆。
- 风格类指标（句长、段长、对话占比、词频）全部不设机器硬闸，交由风格锚点与独立审稿判断。

## 13 项硬闸清单（与 `scripts/check_all.py` 一致）

| # | 脚本 | 类别 | 检查内容 |
|---|---|---|---|
| 1 | `check_book_config.py` | 前置条件 | `settings/book-config.md` 存在且显式指定了 `GENRE_PACK` |
| 2 | `check_chapter_wordcount.py` | 平台规则 | 单章字数达下限（默认 1000 字，可用 `-- --min N` 覆盖） |
| 3 | `check_escape_residue.py` | 缺陷闸 | 字面量 `\n`/`\t`/`\uXXXX`/`&nbsp;`/`<br>` 等转义残留 |
| 4 | `check_markdown_residue.py` | 缺陷闸 | 正文混入 `**粗体**`、`## 标题`、列表、表格、链接等 Markdown 语法 |
| 5 | `check_meta_text.py` | 缺陷闸 | `{{}}`、TODO、作为AI、作者注等创作过程元文本残留 |
| 6 | `check_quote_balance.py` | 缺陷闸 | 无主右引号、跨段引文未续写、章末引号未闭合、括号不配对 |
| 7 | `check_chapter_numbering.py` | 缺陷闸 | 章号跳号、重复、回退、缺标题或文件名与标题章号不一致 |
| 8 | `check_dup_text.py` | 缺陷闸 | 本书内段落/句子意外重复粘贴（段落 ≥50 字相似度 ≥0.95；同章句子 ≥20 字重复） |
| 9 | `check_number_conflict.py` | 缺陷闸 | 同一度量前后数值自相矛盾或 `剩余 a/b` 出现 `a > b` |
| 10 | `check_time_order.py` | 缺陷闸 | 跨章或章内显式日期、`第 N 天` 计数序列倒流 |
| 11 | `check_compliance.py` | 缺陷闸 | 违规引流联系方式+交易动作、违法违禁交易红线 |
| 12 | `check_plagiarism.py` | 缺陷闸 | 跨书抄袭（需传 `-- --ref-dir <目录>`；未配置时记为 `[SKIP] 未检查`） |
| 13 | `check_dangling_verb.py` | 缺陷闸 | 强及物动词句尾悬空等确定性病句（对白内降级提示） |

## 豁免机制

若某条告警经人工确认属于刻意设计（如特殊章节字数），可登记至 `novel/settings/check-exemptions.md`，按 `## <脚本名>` 分组、每条格式为 `- 名称——理由`。
