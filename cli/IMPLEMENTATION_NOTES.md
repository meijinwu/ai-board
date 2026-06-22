# 实现说明 v0.3.1

状态: MVP CLI 已实现并通过测试与 wheel 安装验证
> 本文记录实现约束与维护要点。

## 技术栈（已锁定）

Python 3.10+ · typer（CLI，5 命令）· stdlib `json` / `pathlib` / `os`（JSONL、文件、`os.replace`）· pytest。除 typer 外无运行时依赖。

## 入口与路径解析

- 入口：`pyproject.toml` 的 `[project.scripts] ai-board = "ai_board.cli:app"`。
- `ai_board/templates/` 作为 package-data 随 wheel 发布，解析路径为：`Path(__file__).resolve().parent / "templates"`。
- `runs/` 根 = **当前工作目录** 下 `./runs`（便于 pytest 用 `tmp_path` 作 cwd 隔离）。

建议结构：
```text
ai_board/
  __init__.py
  cli.py            # typer 入口：init / status / round / decision / export
  runs.py           # run 目录、state.json 校验、runs/CURRENT、run id slug、路径安全、原子写
  decisions.py      # JSONL 读写 + 校验 + 派生 superseded + 自动 Dn + Markdown 转义
  render.py         # {{var}} 渲染（断言无残留 {{）+ export bundle 拼装
  atomic.py         # 临时文件 + os.replace 工具；export.tmp 目录交换
tests/
  test_init.py test_init_force.py test_render.py test_decision_add.py
  test_supersedes.py test_finalize.py test_export.py test_run_selection.py
  test_commands.py test_e2e.py
  test_atomic_recovery.py test_state_corruption.py test_path_escape.py
  test_open_supersedes.py test_round_conflict.py test_md_escape.py
  test_runid_collision.py test_export_confirm.py
pyproject.toml
```

## state.json 校验（→ 退出码 1）

必填+类型：`schema_version`(int==1) · `state`(DRAFT/DECIDED/EXPORTED) · `run_id`(==目录名) · `idea_file`(str) · `rounds`(int>=1) · `created_at`/`updated_at`(str)。**不允许未知字段。** JSON 损坏/未知 schema/非法值/run_id 不符/未知字段 → 1。

## 原子写入配方

- `state.json`、`CURRENT`：写 `*.tmp` → `os.replace`（同目录，保证原子）。
- `init`：建目录树+渲染全部产物成功后**最后** `os.replace` 写 `CURRENT`；中途失败清理半成品 run（或不写 CURRENT，留下可被下次 --force 修复的目录）。
- `decision add`：读全量 + 追加新行 → `decisions.jsonl.tmp` → `os.replace`（杜绝半行）。
- `round new`：先写 `round-NN.md`（目标存在则退 1），成功后原子 `rounds++` 写 state。
- `export`：渲染进 `export.tmp/`，成功后用目录交换替换 `export/`（如先 `export` → `export.old`，`export.tmp` → `export`，删 `export.old`）；任一步失败回滚，**保留原 export/**；最后原子置 EXPORTED。

## run id / 路径安全

- slug：idea 文件名 stem → 小写 → 非 `[a-z0-9]` 折叠 `-` → 去首尾 `-` → 空则 `idea`；id = `本地日期-slug`，冲突 `-02/-03`。
- `--run`：仅 ID；正则白名单（无 `/`、`..`、非绝对）；`(runs/<id>).resolve()` 必须仍在 `runs/` 下且非符号链接逃逸；否则退出码 2。

## 决策

- ID 正则 `D[1-9]\d*`（禁 D0/D01）；自动 = max 数字+1，不复用缺口。
- supersedes：仅 accepted 可带（open+supersedes → 4）；目标存在/有效/唯一/非自引用。
- 「更晚」按 JSONL 行顺序，不按 timestamp。
- `superseded` 仅渲染派生；decisions.md 转义 `|`→`\|`、换行→`<br>`；展示 `rationale`。

## 命令要点

- `finalize`：必须 `--confirm`（缺 2）；≥1 生效 accepted（否则 3）。
- `export`：必须 `--confirm-content`（缺 2）；三态；仅保证含 `tasks.md`，**不自动展开 task_prompt**。
- `init --force`：仅 DRAFT；目标 = --run 或 base id，须存在（否则 2）；新输入 ≠ 目标 idea → 2。

## 实现边界（不做）

不调模型/CLI 执行器；不自动辩论/收敛/拆任务；无语义冲突检测；无 DB/Web/账号/插件；不新增状态。

## 最小测试

覆盖 08 节全部验收用例，含：原子写入失败恢复、state/CURRENT 损坏、路径越界、open+supersedes、round 文件冲突、Markdown 转义、同日同名 run、export 缺 confirm-content、零外部调用断言。

## 工程约束

多个小文件 > 少数大文件，单文件 < 800 行；不可变优先；显式错误处理；边界校验；无硬编码密钥。
