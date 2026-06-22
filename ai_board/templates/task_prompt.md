# 通用任务包 (Prompt Contract)

> 单一通用模板，取代旧的 frontend/backend 专用模板。`init` 会把本文件**原样复制**进 run（`prompts/task_prompt.md`），由人 + 模型填充；export 时连同 spec + 决策打包给执行器。
> 本文件全部为人工填写位（`<!-- TODO -->`），CLI 不渲染、不替换。

Task: <!-- TODO: task_id · task_title -->
执行器: <!-- TODO: claude / codex -->

## 上下文
<!-- TODO: 背景 + 目标用户 + 所处阶段 -->

## 边界
- 负责：<!-- TODO -->
- 不负责：<!-- TODO -->

## 目标
<!-- TODO: 本任务要达成的结果 -->

## 输入
- spec.md
- decisions.md（已记录的决策，不可违背）
- <!-- TODO: 其它输入 -->

## 必须完成 / 输出
1. <!-- TODO -->
2. 修改的文件列表 + 实现说明 + 运行方式 + 已知问题 + 自测结果

## 禁止做
- 不要自行扩大范围
- <!-- TODO -->

## 验收标准（可验证）
- <!-- TODO -->

## 依赖关系
- <!-- TODO: 无 / 依赖 T? -->
