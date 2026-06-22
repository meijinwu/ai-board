# AI Board — 项目级指令（所有 Agent 必读）

本文件是项目硬约束（v0.3.1，实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）。任何在本仓库工作的 Agent 行动前必须遵守。

## 诚实边界（最重要）

CLI 是**无认知工具**，只做三件事：

1. **Run 管理**：建/管 `runs/<id>/` 与 `runs/CURRENT` 指针，读写 `state.json`，复制 idea，处理 `--force`/逐文件覆盖。
2. **决策台账**：`decisions.jsonl` 追加/校验/渲染（唯一有真实校验逻辑的部分）。
3. **模板渲染**：`{{var}}` 静态替换，拼出可粘贴 prompt 与导出 bundle。

所有模型级认知（理解想法、辩论、收敛、写 spec、拆任务）由**人 + 模型在工具外**完成。**禁止把需要模型理解的能力伪装成模板渲染或 Markdown 校验。**

## v0.3 契约不变量（实现必须遵守）

1. **finalize 用 `--confirm`**，不读 spec 内容（无"非空"守卫）；缺 --confirm → 退出码 2；无生效 accepted 决策 → 3。
2. **supersedes 追加式**：存储 status 仅 `open`/`accepted`；`superseded` 是渲染派生，禁止用户写；supersedes 目标须存在、当前有效、被引用唯一、非自引用，违反 → 4。
3. **模板变量**：CLI 变量 `{{var}}`（渲染后无残留）；人工位 `<!-- TODO -->`，"无残留"只针对 CLI 输出。
4. **export 三态**：DECIDED→EXPORTED；EXPORTED 无 force→3；EXPORTED+force→重建。
5. **init --force**：仅 DRAFT；从 run 内 idea.md 重渲染；新输入≠原 idea→2；逐文件覆盖/保留见 CLI_SPEC。
6. **run 选择**：`--run` > `runs/CURRENT`；皆无→2；**禁止 mtime 猜测**。
7. **decision add**：`--decided-by`；status 默认 accepted；自动 `Dn`；timestamp 由 CLI 生成。
8. **task_prompt 复制进 run**（`prompts/task_prompt.md`）。
9. **顶层命令恰 5 个**：init/status/round/decision/export；`CLI_SPEC`/`03`/`08`/`README`/pytest 五处一致。

## v0.3.1 安全性与契约不变量（实现必须遵守）

1. **原子写入**：state.json/CURRENT 用临时文件 + `os.replace`；init 成功后**最后**写 CURRENT；decision add 无半行 JSONL；round new 先写文件再原子计数；export 先 `export.tmp/` 再替换，`--force` 失败保留原 export。
2. **export 边界**：必须 `--confirm-content`（缺 → 2，仅表示已检查、不解析内容）；只保证含 `tasks.md`；task_prompt 仅参考模板，不自动展开打包。
3. **supersedes**：仅 accepted 可带（open+supersedes → 4）；「更晚」按 JSONL 行顺序；`superseded` 仅渲染派生。
4. **run 选择安全**：`--run` 只接受 run ID（禁 `/`、`..`、绝对路径、符号链接逃逸；须 `runs/` 直接子目录）；解析失败 → 2。
5. **run ID**：本地时区日期 + idea 文件名 slug；同日同名 `-02/-03`；init --force 目标 = `--run` 或计算 base id，须已存在。
6. **state.json 校验**：必填/类型/state 枚举/schema_version==1/rounds>=1/run_id==目录名；**不允许未知字段**；损坏统一 → 退出码 1。
7. **round new**：`state.json.rounds` 为计数真值；目标 round 文件已存在 → 退出码 1（不覆盖）。
8. **decision ID**：`D[1-9]\d*`（禁 D0/D01）；自动 = max+1，不复用缺口。
9. **decisions.md**：转义 `|`→`\|`、换行→`<br>`；展示 `rationale`。

## 状态模型

`DRAFT → DECIDED → EXPORTED`。状态唯一真值在 `state.json`，**绝不从 Markdown 内容推断**。转移必须显式（命令触发）；`--force` 不能绕过状态守卫；不以"文件存在"作为阶段完成依据。权威转移表见 `docs/blueprint/03_AGENT_WORKFLOW.md`。

退出码：`0` / `1` 通用（state.json 损坏、round 漂移）/ `2` 输入校验（run 无法解析、缺 confirm/confirm-content、路径非法）/ `3` 状态前置 / `4` 决策校验。

## 硬约束

- 全程无网络 / 无模型 API / 无 shell 调用执行器 / 无数据库 / 无 Web / 无账号 / 无插件 / 不新增工作流状态。
- 实现语言锁定 Python + typer + pytest。
- 不以"为未来扩展预留"为由保留复杂度。
- 文档与产出默认中文；运行产物落 `runs/`，不污染 `ai_board/templates/`。

## 编码（实现阶段）

多个小文件 > 少数大文件，单文件 < 800 行；不可变优先；显式错误处理；边界校验；无硬编码密钥。pytest 必须覆盖 08 节全部验收标准（含零外部调用断言）及安装包回归。
