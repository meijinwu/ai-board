# 执行 Bundle — 交给 {{target}}

> 合并自旧的 claude/codex 双模板，按 {{target}} 参数化。由 `ai-board export` 渲染：把 spec + 决策 + `tasks.md` 拼成一份可直接粘贴的执行包。CLI 只做拼装，不拆任务、不生成内容。
> 注：下方「任务清单」即 run 内 `tasks.md` 原文；export **只保证包含 tasks.md**，不自动展开 `prompts/task_prompt.md`（它仅为参考模板）。

你是执行器（{{target}}）。请严格按下方内容执行，不要自行扩大范围。开工前先读「已记录决策」，不得违背。

## 已记录决策（来自 decisions.jsonl）
{{decisions_rendered}}

## Final Spec
{{spec_content}}

## 任务清单
{{tasks_content}}

## 执行要求
1. 严格遵守各任务的边界、禁止事项、验收标准。
2. 不确定处先提问，不要擅自发挥。
3. 完成后输出：修改的文件列表、实现说明、运行方式、已知问题、自测结果。
