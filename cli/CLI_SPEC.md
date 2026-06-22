# CLI 接口契约 v0.3.1

状态: v0.3.1 已实现（Python + typer）
> 接口规格，不含实现代码。CLI 全程不发起网络/模型调用。顶层命令恰为 **5 个**。所有落盘均原子写入（见 §原子写入）。

## 命令

### `ai-board init <idea.md> [--force] [--run <id>]`
- **无 --force**：计算 run id（见 §run ID）；同日同名自动 `-02/-03`，总是分配空闲 id 新建；建 `runs/<id>/`，复制 idea→`idea.md`，渲染 `seats/*`、`debate/round-01.md`，复制 `ai_board/templates/task_prompt.md`→`prompts/task_prompt.md`，渲染 `spec.md`/`tasks.md` 骨架（替换 `{{idea_title}}`），写 `state.json`(DRAFT, rounds=1)；**全部成功后最后原子写 `runs/CURRENT`**。
- **--force**（重渲染已有 run）：目标 = `--run <id>`，未给则取计算 base id。
  - 目标不存在 → 退出码 2（不新建）；目标非 DRAFT → 3；新输入内容 ≠ 目标 `idea.md` → 2。
  - 覆盖 `prompts/seats/*`、`prompts/debate/round-01.md`、`prompts/task_prompt.md`；保留 `round-02+.md`、`spec.md`、`tasks.md`（仅缺失时建）、`state.json`(DRAFT)；永不触碰 `idea.md`、`decisions.jsonl`。

### `ai-board status [--run <id>]`
- 只读：打印 `run_id`、`state`、`rounds`、下一步建议（人类可读，数行）。解析 run 见 §run 选择。

## 渲染变量定义

- `{{idea_title}}` := `run_id`（用于 spec.md / tasks.md / decisions.md 标题）。
- `{{idea}}` := run 内 `idea.md` 全文（注入 seats / round）。
- `{{round_no}}` := 当前轮号（init 为 1，round new 递增）。
- `{{decisions_rendered}}`（export bundle 内）:= 与 `decisions.md` **相同的渲染表体**（复用同一渲染函数，含派生 superseded 与 Markdown 转义）。
- `{{spec_content}}` / `{{tasks_content}}` := run 内 `spec.md` / `tasks.md` 全文。
- `{{target}}` := `claude` 或 `codex`。
- `{{rows}}` := decisions.md 表体行。

### `ai-board round new [--run <id>]`
- 仅 `DRAFT`（否则 3）。NN = `state.json.rounds + 1`，写 `prompts/debate/round-NN.md`；**目标文件已存在 → 退出码 1**（计数与文件漂移，不覆盖）。先写 round 文件，再原子 `rounds++`。
- `rounds` 是计数唯一真值；手工增删 round 文件不改变它。

### `ai-board decision <add|list|finalize> [--run <id>] ...`
- `add --decision "<文本>" --decided-by "<谁>" [--status open|accepted] [--id D<n>] [--supersedes D<k>] [--rationale "<理由>"]`
  - 仅 `DRAFT`（否则 3）。`--status` 默认 `accepted`；写 `superseded` → 4。
  - `--id` 须 `D[1-9]\d*` 且唯一；缺省自动 = 历史最大数字+1（不复用缺口）。`timestamp` 由 CLI 生成。
  - supersedes 校验（违反 → 4）：仅 accepted 可带；目标存在、当前有效、被引用唯一、非自引用（见 06）。
  - **原子追加**：不得产生半行 JSONL。
- `list`：从 jsonl 渲染 `decisions.md`（派生 superseded、Markdown 转义）。只读。
- `finalize --confirm`：`DRAFT→DECIDED`。无 `--confirm` → 2；无生效 accepted 决策 → 3；jsonl 校验失败 → 4。

### `ai-board export --confirm-content [--run <id>] [--force]`
- **`--confirm-content` 必填**（表示用户已检查 spec/tasks，不解析 Markdown 内容）；缺失 → 退出码 2。
- `state==DECIDED`：渲染 `export_bundle.md`（target=claude/codex）+ 从 jsonl 渲染 `decisions.md`；**先写 `export.tmp/`，全部成功后替换 `export/`**，再置 `EXPORTED`。export 仅保证包含 `tasks.md` 内容（task_prompt 仅参考模板，不自动展开打包）。
- `state==EXPORTED` 无 `--force` → 3；`--force` → 原子重建（**失败保留原 `export/`**），保持 EXPORTED。
- 其它状态 → 3。

## run ID

`<本地日期 YYYY-MM-DD>-<slug>`，日期取机器本地时区。slug = idea 文件名 stem 转小写、非 `[a-z0-9]` 折叠为 `-`、去首尾 `-`，空则 `idea`。同日同名 → `-02/-03`。

## run 选择（含路径安全）

- `--run <id>` > `runs/CURRENT`；皆无 → 退出码 2。**不靠 mtime 猜测。**
- `--run` 只接受 run ID：拒绝 `/`、`..`、绝对路径、符号链接逃逸；须为 `runs/` 直接子目录且真实目录，违反 → 2。
- CURRENT 空/缺失/指向不存在目录、目标 run 不存在 → 2。
- 目标存在但 `state.json` 缺失/损坏/schema 非法/run_id 不符 → **退出码 1**（校验见 03）。

## 原子写入

`state.json`、`CURRENT`：临时文件 + `os.replace`。`init`：成功后最后写 CURRENT。`decision add`：临时文件替换，无半行。`round new`：先写文件再原子更新 state。`export`：`export.tmp/` → 替换 → 更新 EXPORTED；`--force` 失败保留原 export。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 成功 |
| 1 | 通用错误（state.json 损坏/schema 非法/run_id 不符/未知字段；round 文件漂移） |
| 2 | 输入校验失败（idea 不存在 / --force 目标不存在或 idea 不一致 / 缺 --confirm / 缺 --confirm-content / run 无法解析 / --run 路径非法） |
| 3 | 状态前置不满足 |
| 4 | 决策校验失败 |

权威状态转移表见 [../docs/blueprint/03_AGENT_WORKFLOW.md](../docs/blueprint/03_AGENT_WORKFLOW.md)。
