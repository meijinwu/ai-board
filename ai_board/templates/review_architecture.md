# 架构 Review（可粘贴 Prompt）

> 用于让模型反审蓝图/架构（非代码）。CLI 不做评审，只生成此 prompt。与代码 Review 模板区分。

请反审以下架构/蓝图，给出工程视角意见：

输入：
- docs/blueprint/ 全部
- spec.md

请回答（来自 Codex 反审 6 问）：
1. 哪些设计过度复杂？
2. 哪些模块第一版不该做？
3. 哪些地方实现成本高？
4. 哪些状态/流程会出 bug？
5. 哪些文件结构不利于扩展？
6. 如何改成 7 天内单人能完成的 MVP？

按严重度（CRITICAL/HIGH/MEDIUM/LOW）列出问题 + 位置 + 建议，最后给结论：Approve / Warning / Block。
