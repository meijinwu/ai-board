# 07 · 任务包与 Review 模板

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）

---

## 单一通用任务包模板

v0.1 的固定 `frontend_agent` / `backend_agent` 专用模板已删除，改为**一个通用模板** `ai_board/templates/task_prompt.md`。任务的具体内容由人 + 模型填充，CLI 不拆任务。

八要素仍保留为模板字段：上下文 / 边界 / 目标 / 输入 / 输出 / 验收标准 / 禁止事项 / 依赖关系。模板内的字段占位用**人工 TODO 注释** `<!-- TODO: ... -->`（非 `{{}}`），因为这些由人 + 模型填写。

## task_prompt 是参考模板（自包含在 run 内）

`init` 会把 `ai_board/templates/task_prompt.md` **复制进 run**：`runs/<id>/prompts/task_prompt.md`，供人在闭环内取用，**无需回源码目录**。它是**参考模板**——由人 + 模型按需手工展开每个任务，**CLI 不会自动展开它，也不会把"完整任务包"随 export 打包**。

## 与导出的关系（只保证 tasks.md）

`ai-board export` 把 `spec.md` + 渲染后的决策 + **`tasks.md`** 拼成 `export/bundle-{claude,codex}.md`。CLI 只做**拼装**：MVP 下 export **只保证包含 `tasks.md` 内容**，不自动把 task_prompt 展开成完整任务包（删除 v0.3 中"完整任务包随 export 打包"的矛盾表述）。若需要完整任务包，由人用 run 内 `prompts/task_prompt.md` 手工填好后并入 `tasks.md`。

## Review 模板分两种（不再混用）

- `ai_board/templates/review_architecture.md`：反审蓝图/架构（非代码），含 Codex 反审 6 问。
- `ai_board/templates/review_code.md`：反审执行器产出的代码。

二者都是可粘贴 prompt，由人贴进模型；CLI 不做评审。建议审者与作者为不同模型，防止自证正确。

## 与决策的一致性

任务包的边界与禁止事项应与 `decisions.jsonl` 中已记录决策一致——这由填写者（人 + 模型）保证，CLI 不校验语义。
