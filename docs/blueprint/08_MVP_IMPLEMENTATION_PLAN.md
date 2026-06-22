# 08 · MVP 实施计划

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）

---

## CLI 契约（5 个顶层命令 / 3 个状态）

| 命令 | 行为（CLI 可独立完成，无需模型） | 状态作用 |
|---|---|---|
| `ai-board init <idea.md> [--force] [--run <id>]` | 建 run（同日同名 -02/-03）、复制 idea、渲染 prompt、复制 task_prompt、写骨架，最后原子写 CURRENT | 创建 → DRAFT；--force 重渲染已有 DRAFT run |
| `ai-board status [--run <id>]` | 只读：打印状态 + 下一步 | 读 state.json |
| `ai-board round new [--run <id>]` | 写 round-(rounds+1).md，目标存在则拒绝(1)，再原子 rounds++（仅 DRAFT） | 不改状态 |
| `ai-board decision <add\|list\|finalize> [--run <id>] ...` | add 原子追加+校验；list 渲染（转义/派生）；finalize --confirm 推进 | finalize: DRAFT→DECIDED |
| `ai-board export --confirm-content [--run <id>] [--force]` | 原子（export.tmp→替换）打包；仅保证含 tasks.md | DECIDED→EXPORTED |

要点（v0.3.1）：
- `decision add`：`--decided-by`；status 默认 accepted；自动 `D[1-9]\d*`（max+1，不复用缺口）；timestamp 自动；supersedes 仅 accepted 可带。
- `export`：必须 `--confirm-content`（缺 → 2）；task_prompt 仅参考模板，**不随 export 自动展开打包**。
- `init --force`：仅 DRAFT；目标 = --run 或计算 base id，须已存在（否则 2）。
- run 选择：`--run`(仅 ID，路径安全) > `CURRENT`；皆无 → 2。无 mtime 猜测。
- 原子写入与 state.json 校验见 [03_AGENT_WORKFLOW](03_AGENT_WORKFLOW.md)；决策字段见 [06_DECISION_LOG_SCHEMA](06_DECISION_LOG_SCHEMA.md)。

退出码：`0` / `1` 通用（state.json 损坏、round 漂移）/ `2` 输入校验（含 run 无法解析、缺 confirm/confirm-content）/ `3` 状态前置 / `4` 决策校验。

## 7 天开发计划（单人，Python + typer + pytest）

| 天 | 交付 | 当日验收 |
|---|---|---|
| D1 | typer 骨架（5 命令）；state.json 读写+校验；原子写工具；`init`（含 CURRENT 最后写、task_prompt 复制、同日同名后缀） | `test_init` / `test_commands` / `test_runid_collision` |
| D2 | 渲染引擎（无残留 `{{`、保留 `<!-- TODO`）；seat+round-01 | `test_render` |
| D3 | JSONL + `decision add`（自动 Dn/timestamp、`--decided-by`、原子追加、ID 正则） | `test_decision_add` |
| D4 | supersedes 校验（含 open+supersedes 拒绝、行顺序派生）；`round new`（冲突拒绝）；`finalize --confirm` | `test_supersedes` / `test_open_supersedes` / `test_round_conflict` / `test_finalize` |
| D5 | `export`（--confirm-content、export.tmp 原子替换、--force 失败保留、decisions.md 转义） | `test_export` / `test_export_confirm` / `test_md_escape` |
| D6 | run 选择 + 路径安全；state/CURRENT 损坏处理；原子失败恢复 | `test_run_selection` / `test_path_escape` / `test_state_corruption` / `test_atomic_recovery` |
| D7 | 端到端 + README 打磨 | `test_e2e` |

## 可自动测试的验收标准（pytest）

核心：
1. `test_init`：建 run + state.json(DRAFT) + idea 副本 + 复制 task_prompt；**CURRENT 最后写**。
2. `test_init_force`：DRAFT 上从目标 idea 重渲染（覆盖 seats/round-01/task_prompt），保留 spec/tasks/round-02+/decisions；目标不存在 → 2；新输入 ≠ 目标 idea → 2；非 DRAFT → 3。
3. `test_render`：CLI 输出无残留 `{{`；`<!-- TODO` 保留。
4. `test_decision_add`：自动 `Dn`（max+1 不复用缺口）；默认 accepted；`--decided-by`；自动 timestamp；`--id` 须 `D[1-9]\d*`；缺必填/重复 id/D0/D01/写 superseded → 4。
5. `test_supersedes`：合法 supersedes 渲染旧条 superseded（按行顺序）；目标不存在/已被引用/自引用 → 4。
6. `test_finalize`：无 `--confirm` → 2；有 confirm 无生效 accepted → 3；有 confirm + ≥1 生效 accepted → DECIDED。
7. `test_export`：DECIDED→EXPORTED 产出 bundle×2 + decisions.md（与 jsonl 派生一致，仅保证含 tasks.md）；EXPORTED 再 export → 3；`--force` 重建 → EXPORTED。
8. `test_run_selection`：无 CURRENT 且无 `--run` → 2；`--run` 覆盖 CURRENT；无 mtime 猜测。
9. `test_commands`：顶层命令恰 5 个。
10. `test_e2e`：`init → round new → decision add → finalize --confirm → export --confirm-content` 全绿，末态 EXPORTED；全程零外部调用（monkeypatch 断言）。

v0.3.1 新增：
11. `test_atomic_recovery`：模拟写中途失败 —— state.json/CURRENT/jsonl/export 不留半成品；export --force 失败保留原 export。
12. `test_state_corruption`：state.json 坏 JSON / schema_version≠1 / 非法 state / run_id 不符 / 未知字段 → 退出码 1；CURRENT 指向不存在 → 2。
13. `test_path_escape`：`--run` 含 `/`、`..`、绝对路径、符号链接逃逸 → 退出码 2。
14. `test_open_supersedes`：`--status open --supersedes D1` → 退出码 4。
15. `test_round_conflict`：目标 round 文件已存在 → 退出码 1，不覆盖。
16. `test_md_escape`：决策含 `|` 与换行 → decisions.md 中转义为 `\|` 与 `<br>`。
17. `test_runid_collision`：同日同名第二次 init → 生成 `-02`。
18. `test_export_confirm`：export 缺 `--confirm-content` → 退出码 2。

## 范围之外（MVP 不做）

自动调用模型/CLI 执行器；自动辩论/收敛/拆任务；语义决策冲突检测；Web/账号/DB/插件；新增工作流状态。
