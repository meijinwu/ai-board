# 代码 Review（可粘贴 Prompt）

> 用于让模型反审执行器产出的代码。CLI 不做评审，只生成此 prompt。与架构 Review 模板区分。建议审者与作者为不同模型，防止自证正确。

请对以下代码产出做交叉 review：

输入：
- spec.md
- decisions.md（已记录决策，不可违背）
- <!-- TODO: 被审产物：文件/PR/diff -->

请检查：
1. 是否符合 spec 与已记录决策？
2. 正确性、错误处理、边界、安全。
3. 是否越界实现了任务包之外的功能？

按严重度（CRITICAL/HIGH/MEDIUM/LOW）列出问题 + 位置 + 最小修复建议，最后给结论：Approve / Warning / Block。
