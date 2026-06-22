# 03 · 工作流与状态模型

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）

---

## 唯一用户闭环（5 个顶层命令）

```text
1. ai-board init idea.md
   CLI: 建 runs/<id>/（同日同名自动 -02/-03），复制 idea，渲染 seat/round-01，
        复制 task_prompt 进 run，写 spec/tasks 骨架，写 state.json(DRAFT)，
        全部成功后最后原子写 runs/CURRENT
2. 人 + 模型: 贴 prompts/seats/*、prompts/debate/round-01.md 跑辩论、收敛
   需要更多轮 → ai-board round new（NN=rounds+1，rounds++，目标文件已存在则拒绝）
   把结论手写进 spec.md、tasks.md（人工位是 <!-- TODO -->）
3. ai-board decision add ...        （自动 Dn/timestamp，结构校验，原子追加）
   ai-board decision finalize --confirm   → DRAFT→DECIDED
4. ai-board export --confirm-content → DECIDED→EXPORTED（原子：先 export.tmp 再替换）
```

顶层命令恰为 **5 个**：`init` / `status` / `round` / `decision` / `export`。

## state.json 最小 schema 与校验

```json
{
  "schema_version": 1,
  "state": "DRAFT",
  "run_id": "2026-06-22-my-idea",
  "idea_file": "idea.md",
  "rounds": 1,
  "created_at": "2026-06-22T10:00:00+08:00",
  "updated_at": "2026-06-22T10:00:00+08:00"
}
```

校验规则（读取任一已选定 run 时）：
- 必填且类型：`schema_version`(int) · `state`(str) · `run_id`(str) · `idea_file`(str) · `rounds`(int) · `created_at`(str) · `updated_at`(str)。
- `schema_version` 必须 == 1（未知版本 → 退出码 1）。
- `state` ∈ {`DRAFT`,`DECIDED`,`EXPORTED`}。
- `rounds` >= 1。
- `run_id` 必须与所在目录名一致。
- **不允许未知字段**（出现 → 退出码 1）。
- JSON 解析失败 / 非法字段值 / run_id 不匹配 / 未知字段 → **退出码 1**。

> 决策 ID 序号不存此处，由 `decisions.jsonl` 派生（见 06）。

## 状态转移与退出码（权威表）

| 当前态 | 命令 | 守卫 | 结果 / 退出码 |
|---|---|---|---|
| ∅ | `init <idea>` | — | 分配空闲 id（base 或 -NN），建 run，最后原子写 CURRENT / 0 |
| DRAFT | `init <idea> --force [--run <id>]` | 目标=--run 或计算 base，须已存在且 DRAFT，且新输入==其 idea.md | 按 §init--force 重渲染，留 DRAFT / 0 |
| — | `init --force` | 目标 run 不存在 | 2 |
| — | `init <idea> --force` | 新输入 ≠ 目标 idea.md | 2 |
| DECIDED/EXPORTED | `init --force` | — | 3 |
| 任意 | `status` | run 可解析 | 打印, 只读 / 0 |
| DRAFT | `round new` | 目标 round 文件不存在 | 写 round-NN.md，rounds++ / 0 |
| DRAFT | `round new` | 目标 round 文件已存在 | 1（计数与文件漂移） |
| 非 DRAFT | `round new` | — | 3 |
| DRAFT | `decision add ...` | 结构校验通过（含 supersedes 规则） | 原子追加 jsonl / 0；校验失败 4 |
| 非 DRAFT | `decision add` | — | 3 |
| 任意 | `decision list` | — | 渲染 decisions.md, 只读 / 0 |
| DRAFT | `decision finalize --confirm` | ≥1 生效 accepted 决策 | DECIDED / 0 |
| DRAFT | `decision finalize`（无 --confirm） | — | 2 |
| DRAFT | `decision finalize --confirm` | 无生效 accepted 决策 | 3（jsonl 损坏则 4） |
| 非 DRAFT | `decision finalize` | — | 3 |
| DECIDED | `export --confirm-content` | — | 原子建 export/，EXPORTED / 0 |
| EXPORTED | `export --confirm-content` | 无 --force | 3 |
| EXPORTED | `export --confirm-content --force` | — | 原子重建 export/（失败保留原 export），EXPORTED / 0 |
| — | `export`（无 --confirm-content） | — | 2 |
| 非 DECIDED/EXPORTED | `export` | — | 3 |

退出码：`0` 成功 / `1` 通用错误（含 state.json 损坏、round 文件漂移）/ `2` 输入校验失败（含 run 无法解析）/ `3` 状态前置不满足 / `4` 决策校验失败。

## run ID 规则

- 组成：`<本地日期 YYYY-MM-DD>-<slug>`，日期取**机器本地时区**。
- slug 来源：idea 文件名去扩展名（stem）；规则：转小写，非 `[a-z0-9]` 连续字符折叠为单个 `-`，去首尾 `-`；为空则用 `idea`。
- 同日同名冲突：追加 `-02`、`-03`……（取下一个空闲后缀）。
- `init`（无 --force）总是分配**空闲** id（base 未占用则 base，否则 -NN），新建，不复用、不覆盖既有 run。
- 渲染变量 `idea_title := run_id`（spec/tasks/decisions 标题用）；完整变量定义见 `cli/CLI_SPEC.md` §渲染变量定义。

## init --force 精确选择已有 run

- 目标 run = `--run <id>` 指定者；未指定则取**计算 base id**（不含后缀）。
- 目标必须**已存在**（否则退出码 2，不新建）；必须 **DRAFT**（否则 3）。
- 命令行新 idea 内容须与目标 run 的 `idea.md` 一致（否则 2）。
- 逐文件（仅 DRAFT）：
  - 覆盖：`prompts/seats/*`、`prompts/debate/round-01.md`、`prompts/task_prompt.md`。
  - 保留：`prompts/debate/round-02+.md`、`spec.md`、`tasks.md`（仅缺失时创建）、`state.json`(DRAFT)。
  - 永不触碰：`idea.md`、`decisions.jsonl`。

## run 选择（无 mtime 猜测，含路径安全）

- 非 init 命令解析 run：`--run <id>` > `runs/CURRENT`；二者皆无 → 退出码 2。
- `--run` **只接受 run ID**，不接受任意路径：
  - 拒绝含 `/`、`..`、绝对路径、符号链接逃逸；run 必须是 `runs/` 的**直接子目录**且为真实目录。违反 → 退出码 2。
- 解析失败（CURRENT 为空/缺失/指向不存在目录、目标 run 目录不存在）→ 退出码 2。
- 目标 run 存在但 `state.json` 缺失/损坏/schema 非法/run_id 不匹配 → 退出码 1（见上 state.json 校验）。

## 原子写入（实现契约）

- `state.json`、`runs/CURRENT`：写临时文件 + `os.replace` 原子替换。
- `init`：全部产物成功后**最后**才原子写 `CURRENT`（中途失败不留下半成品当前指针）。
- `decision add`：不得产生半行 JSONL——读全量 + 追加新行写临时文件 + `os.replace`。
- `round new`：先安全写 round 文件，**再**原子更新 `state.json`。
- `export`：先写 `export.tmp/`，全部成功后替换 `export/`，最后更新 `EXPORTED`；`--force` 失败必须保留原 `export/`。

## 席位（固定小集合）

Product / Tech / Risk 三个可粘贴 prompt 模板（`ai_board/templates/seats/*`），主持/裁判收敛要求并入 `round.md`。CLI 不驱动辩论。详见 [05_DEBATE_PROTOCOL](05_DEBATE_PROTOCOL.md)。
