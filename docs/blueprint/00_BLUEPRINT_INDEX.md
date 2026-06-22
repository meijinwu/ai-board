# 00 · 架构蓝图索引

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）
作者: Chief Architect (Claude)
日期: 2026-06-22

---

## 诚实界线（v0.2 确立，v0.3 延续）

v0.1 曾把模型级认知塞进无模型 CLI。自 v0.2 起划定：

> **CLI 只做三件事：① 管理 run 目录与文件；② 管理结构化决策数据（JSONL，唯一有真实校验逻辑的部分）；③ 把静态模板做 `{{var}}` 替换，拼出可粘贴 prompt。所有模型级认知（理解、辩论、收敛、写 spec、拆任务）由"人 + 模型在工具外"完成，CLI 绝不声称会做。**

## v0.3 要点（契约一致性，延续）

finalize 用 `--confirm`；`superseded` 渲染派生；CLI 变量 `{{var}}` / 人工位 `<!-- TODO -->`；export 三态；`init --force` 仅 DRAFT 逐文件；run 选择用 `runs/CURRENT`（无 mtime）；`decision add` 自动 Dn/timestamp、`--decided-by`、默认 accepted；task_prompt 复制进 run；顶层命令 **5 个**。

## v0.3.1 修订要点（实现安全性 + 剩余歧义）

不增功能/状态，只补：
- **export 契约**：task_prompt 仅参考模板；export 只保证含 `tasks.md`（删除"完整任务包随 export 打包"表述）。
- **原子写入**：state.json/CURRENT 用临时文件+`os.replace`；init 成功后最后写 CURRENT；decision add 无半行；round new 先写文件再原子计数；export 先 `export.tmp/` 再替换，`--force` 失败保留原 export。
- **supersedes**：仅 accepted 可带（open+supersedes → 4）；「更晚」按 JSONL 行顺序。
- **run 选择安全**：`--run` 只接受 run ID，禁 `/`、`..`、绝对路径、符号链接逃逸；须 `runs/` 直接子目录。
- **run ID**：本地时区日期 + idea 文件名 slug；同日同名 `-02/-03`；init --force 精确选目标。
- **state.json 校验**：必填/类型/合法 state/schema_version==1/rounds>=1/run_id==目录名；不允许未知字段；损坏 → 退出码 1。
- **round new**：以 `state.json.rounds` 为计数真值；目标文件已存在则拒绝(1)。
- **decision ID**：`D[1-9]\d*`（禁 D0/D01）；自动 = max+1，不复用缺口。
- **decisions.md 转义**：`|`→`\|`、换行→`<br>`；展示 `rationale`。
- **export 人工确认**：新增 `--confirm-content`（缺 → 2），仅表示已检查，不解析内容。

退出码分工：state.json 损坏/round 漂移 → 1；run 无法解析/缺确认参数/路径非法 → 2；状态前置 → 3；决策校验 → 4。

硬约束：**单人开发、7 天内交付一个真实可用的 MVP**，实现语言 **Python + typer + pytest**。不以"为未来扩展预留"保留复杂度。

## 阅读顺序

| 文档 | 一句话摘要 |
|---|---|
| [01_PRODUCT_CONCEPT](01_PRODUCT_CONCEPT.md) | 产品定位与明确边界（删了什么） |
| [02_SYSTEM_ARCHITECTURE](02_SYSTEM_ARCHITECTURE.md) | 三职责架构 + run 结构 + 模板变量规则 |
| [03_AGENT_WORKFLOW](03_AGENT_WORKFLOW.md) | 3 态模型 + 状态转移权威表 + state.json schema |
| [04_HUMAN_SEAT_PROTOCOL](04_HUMAN_SEAT_PROTOCOL.md) | 人通过编辑文件+运行命令掌控（已极简） |
| [05_DEBATE_PROTOCOL](05_DEBATE_PROTOCOL.md) | 每轮一个 round-NN prompt，人工驱动，不硬编码轮数 |
| [06_DECISION_LOG_SCHEMA](06_DECISION_LOG_SCHEMA.md) | JSONL 真值 + 派生 superseded + 仅结构校验 |
| [07_AGENT_TASK_PACKAGE_SCHEMA](07_AGENT_TASK_PACKAGE_SCHEMA.md) | 通用任务包（复制进 run）；架构/代码 Review 分开 |
| [08_MVP_IMPLEMENTATION_PLAN](08_MVP_IMPLEMENTATION_PLAN.md) | 5 命令/3 态 CLI 契约 + 7 天计划 + pytest 验收 |

配套骨架：`ai_board/templates/`（席位/轮次/spec/tasks/任务包/review/bundle 模板）、`cli/`（契约与实现说明）。

## 设计第一性原则

1. **诚实边界**：能力归属写清楚——CLI 做什么、模型做什么，不互相伪装。
2. **状态显式**：状态唯一真值在 `state.json`，绝不从 Markdown 内容推断。
3. **决策结构化**：JSONL 是真值，Markdown 是派生视图；只做结构校验。
4. **单人 7 天可交付可测**：每个命令都能被 pytest 自动验收。
