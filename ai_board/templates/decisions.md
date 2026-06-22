# Decision Log（渲染视图）— {{idea_title}}

> 这是**派生的可读视图**，由 `ai-board decision list` / `export` 从 `decisions.jsonl` 渲染生成。
> 真值是 `decisions.jsonl`，不要手改本文件。字段与校验见 docs/blueprint/06_DECISION_LOG_SCHEMA.md。
> `status` 列为**派生值**：存储仅 `open`/`accepted`；若某 id 被更晚记录（按 JSONL 行顺序）的 `supersedes` 引用，则此处显示 `superseded`。
> Markdown 转义：自由文本字段（decision/decided_by/rationale）中 `|` 转为 `\|`、换行转为 `<br>`。

| id | decision | decided_by | status (派生) | supersedes | rationale | timestamp |
|----|----------|-----------|---------------|-----------|-----------|-----------|
{{rows}}
