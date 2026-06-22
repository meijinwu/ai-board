# AI Board

> 一个本地的「脚手架 + 决策台账」CLI：把一个想法整理成结构化 run，准备好可粘贴给模型的辩论 prompt，记好决策台账，最后打包成给 Claude Code / Codex 的执行包。

**它不会替你思考。** 模型级的认知（理解想法、辩论、收敛、写 spec、拆任务）由你和你的模型在工具外完成。CLI 只负责三件事：管理 run 目录、管理结构化决策数据、把静态模板渲染成可粘贴的 prompt 与导出包。

---

## 当前阶段

蓝图 **v0.3.1** + **MVP CLI 已实现**（Python + typer）。本仓库包含：

- `docs/blueprint/` — 架构与协议文档（8+1 份）。
- `ai_board/templates/` — 席位 / 辩论轮次 / spec / tasks / 任务包 / review / 导出 bundle 模板。
- `cli/` — CLI 接口契约与实现说明。
- `ai_board/` — CLI 实现（init/status/round/decision/export）。
- `tests/` — pytest 验收（覆盖蓝图 08 的 18 条标准及发布回归，62 个用例全绿）。

## 安装与运行

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ai-board --help
pytest -q
```

## 自动 vs 人工（诚实分工）

| 谁 | 做什么 |
|---|---|
| CLI 自动 | 建/管 run + `runs/CURRENT` 指针；复制 idea；`{{var}}` 渲染 prompt；追加/校验/渲染决策（自动 Dn/timestamp）；显式状态转移；打包 bundle |
| 人 + 模型 | 理解想法；贴 prompt 跑辩论；收敛；写 `spec.md` / `tasks.md`（人工位是 `<!-- TODO -->`）；决定每条决策内容 |

## 唯一用户闭环（5 个命令）

```text
1. ai-board init idea.md              # 建 run、写 CURRENT、渲染 prompt、复制 task_prompt、写 spec/tasks 骨架  → DRAFT
2. 把 prompts/seats/* 与 prompts/debate/round-01.md 贴进模型，辩论、收敛
   需要更多轮 → ai-board round new
   把结论手写进 spec.md、tasks.md
3. ai-board decision add --decision "..." --decided-by human   # 记录决策（自动 Dn/timestamp，结构校验）
   ai-board decision finalize --confirm                        # 显式拍板  → DECIDED（需 ≥1 生效 accepted 决策）
4. ai-board export --confirm-content  # 打包给执行器（仅保证含 tasks.md）  → EXPORTED
```

`--run` 只接受 run ID（禁路径/`..`/符号链接逃逸）；非 init 命令默认读 `runs/CURRENT`。所有落盘原子写入（临时文件 + `os.replace`），不留半成品。

顶层命令恰为 5 个：`init` / `status` / `round` / `decision` / `export`。

## 状态模型

`DRAFT → DECIDED → EXPORTED`。状态唯一真值在 `state.json`，绝不从 Markdown 内容推断。完整转移表与退出码见 `docs/blueprint/03_AGENT_WORKFLOW.md`。

## run 目录结构

```text
runs/
  CURRENT                 # 指针：当前 run 目录名（init 写；非 init 命令默认读它，--run 覆盖）
  <id>/
    state.json            # 状态唯一真值
    idea.md               # 输入副本（不可变）
    decisions.jsonl       # 结构化决策真值（status 仅 open/accepted；superseded 为渲染派生）
    spec.md / tasks.md    # 人 + 模型撰写
    prompts/
      seats/              # product.md / tech.md / risk.md
      debate/round-01.md  # round new 追加 round-02.md…（不硬编码轮数）
      task_prompt.md      # init 复制进来，闭环内可取用
    export/               # export 产出：bundle-claude.md / bundle-codex.md / decisions.md
```

## 模板变量约定

- CLI 替换变量用 `{{var}}`（渲染后无残留）。
- 人工填写位用 `<!-- TODO: ... -->`（不用 `{{}}`）。

## 实现技术栈

Python 3 + typer + pytest。详见 `cli/IMPLEMENTATION_NOTES.md`。

## 下一步

MVP CLI 已实现并通过验收。后续可选：用 `examples/sample_idea.md` 实跑闭环、补充更多席位/模板、或按 `docs/blueprint/02` 的演进方向（远期 v1+）扩展——但需遵守 `CLAUDE.md` 的硬约束（无模型/DB/Web/插件、不新增状态）。
