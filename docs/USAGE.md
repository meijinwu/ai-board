# AI Board 完整使用教程

本教程从一个想法文件开始，完整走到可交给 Claude Code / Codex 的执行 bundle。示例统一使用仓库里的 `examples/sample_idea.md`。

## 1. 安装

要求 Python 3.10 或更高版本。

```bash
git clone https://github.com/meijinwu/ai-board.git
cd ai-board
python3 -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
ai-board --help
```

Windows PowerShell 激活虚拟环境：

```powershell
.venv\Scripts\Activate.ps1
```

AI Board 不调用模型 API，不需要配置 OpenAI、Anthropic 或其他密钥。

## 2. 准备 idea 文件

idea 是普通 Markdown。建议至少写清：

- 想解决的问题和目标用户；
- 已知偏好和不能做的事情；
- 希望本轮讨论得到什么结论。

可以直接查看或复制示例：

```bash
cat examples/sample_idea.md
```

你也可以创建自己的 `idea.md`：

```markdown
# 我的想法

## 想法
我要解决什么问题，为谁解决。

## 初始偏好
- 第一版必须保留什么。
- 第一版明确不做什么。

## 希望得到
- 需要验证的产品判断。
- 7 天 MVP 范围。
- 可执行任务清单。
```

## 3. 初始化 run

```bash
ai-board init examples/sample_idea.md
```

输出类似：

```text
已初始化 run: 2026-06-22-sample-idea（state=DRAFT）
```

日期取本地时区。同一天重复初始化同名文件时，会生成 `-02`、`-03` 后缀，不覆盖旧 run。

查看当前 run：

```bash
ai-board status
cat runs/CURRENT
```

初始化后的主要结构：

```text
runs/<run-id>/
  idea.md
  state.json
  decisions.jsonl
  spec.md
  tasks.md
  prompts/
    seats/product.md
    seats/tech.md
    seats/risk.md
    debate/round-01.md
    task_prompt.md
```

`runs/CURRENT` 保存默认操作的 run ID。后续命令没有指定 `--run` 时，会操作这个 run。

## 4. 使用席位提示词

把以下文件分别贴进 Claude、Codex、ChatGPT 或其他模型：

```text
runs/<run-id>/prompts/seats/product.md
runs/<run-id>/prompts/seats/tech.md
runs/<run-id>/prompts/seats/risk.md
```

三个席位的关注点：

| 席位 | 关注内容 |
|---|---|
| Product | 用户、核心价值、付费意愿、MVP 范围 |
| Tech | 最简单架构、实现成本、技术风险 |
| Risk | 未验证假设、失败方式、最坏情况 |

这些文件已经包含原始 idea，可以直接整段复制。AI Board 只生成提示词，不会自动向模型发送内容。

## 5. 组织辩论和收敛

收集三个席位的回答后，把 `prompts/debate/round-01.md` 贴给一个模型，并附上三个席位的回答。

该提示词要求模型输出：

- 本轮共识；
- 本轮分歧；
- 需要 Owner 拍板的问题；
- 下一轮重点。

如果需要继续讨论：

```bash
ai-board round new
```

这会生成：

```text
prompts/debate/round-02.md
```

每执行一次 `round new` 增加一轮。只能在 `DRAFT` 状态执行。

## 6. 填写 spec 和 tasks

把讨论结果人工整理进：

```text
runs/<run-id>/spec.md
runs/<run-id>/tasks.md
```

`spec.md` 应至少覆盖：

- 背景与目标；
- 非目标和约束；
- MVP 范围；
- 方案概述；
- 风险和验收标准。

`tasks.md` 应写出：

- 每个任务的一句话目标；
- 执行器是 Claude 还是 Codex；
- 任务依赖关系。

`prompts/task_prompt.md` 是完整任务包的参考模板。CLI 不会自动把它展开成多个任务；需要时可以复制模板内容，填好后合并进 `tasks.md`。

## 7. 记录决策

### 添加 accepted 决策

```bash
ai-board decision add \
  --decision "第一版做 Chrome 插件，不做 Web SaaS" \
  --decided-by human \
  --rationale "浏览器入口更适合 7 天 MVP"
```

`--status` 默认是 `accepted`。CLI 自动生成 ID 和时间戳。

### 添加尚未拍板的 open 决策

```bash
ai-board decision add \
  --decision "是否在第一版加入云同步" \
  --decided-by product \
  --status open \
  --rationale "仍需验证用户是否有跨设备需求"
```

`open` 表示尚未采纳。它不能使用 `--supersedes`。

### 查看决策

```bash
ai-board decision list
```

命令同时生成当前 run 下的 `decisions.md`。真实数据仍在 `decisions.jsonl`，不要手工修改派生的 Markdown 文件。

### 更正旧决策

假设 D1 已经不再适用，追加一条 accepted 决策并显式引用它：

```bash
ai-board decision add \
  --decision "第一版改做本地 Web 应用" \
  --decided-by human \
  --supersedes D1 \
  --rationale "目标用户主要在桌面端使用"
```

再次执行：

```bash
ai-board decision list
```

D1 会在渲染视图中显示为 `superseded`，但历史 JSONL 不会被修改。

## 8. Finalize

确认方向已经拍板后：

```bash
ai-board decision finalize --confirm
ai-board status
```

成功后状态从 `DRAFT` 变成 `DECIDED`。

Finalize 的条件：

- 必须显式提供 `--confirm`；
- 至少存在一条未被 supersede 的 `accepted` 决策。

Finalize 不会分析 `spec.md` 或 `tasks.md` 是否写得好，内容质量由你负责确认。

## 9. 导出执行 bundle

检查完 `spec.md` 和 `tasks.md` 后：

```bash
ai-board export --confirm-content
```

生成：

```text
runs/<run-id>/export/
  bundle-claude.md
  bundle-codex.md
  decisions.md
```

使用方式：

- 把 `bundle-claude.md` 整段贴给 Claude Code；
- 把 `bundle-codex.md` 整段贴给 Codex；
- bundle 已包含 spec、决策视图和 tasks。

成功导出后状态变成 `EXPORTED`。

如果已经导出，但修改了人工内容并希望重建：

```bash
ai-board export --confirm-content --force
```

不加 `--force` 重复导出会被拒绝。

## 10. 多 run 操作

`init` 每次都会更新 `runs/CURRENT`。默认命令操作 CURRENT 指向的 run。

查看指定 run：

```bash
ai-board status --run 2026-06-22-sample-idea
```

对指定 run 添加决策：

```bash
ai-board decision add \
  --run 2026-06-22-sample-idea \
  --decision "第一版不做账号系统" \
  --decided-by human
```

`--run` 只接受 run ID，不接受路径：

```text
正确：--run 2026-06-22-sample-idea
错误：--run runs/2026-06-22-sample-idea
```

## 11. 重新生成 prompt

如果模板已更新，想重新生成已有 DRAFT run 的提示词：

```bash
ai-board init examples/sample_idea.md \
  --force \
  --run 2026-06-22-sample-idea
```

该操作：

- 覆盖 seats、round-01 和 task_prompt；
- 保留 `spec.md`、`tasks.md`、决策和 round-02 之后的文件；
- 只允许目标 run 仍处于 `DRAFT`；
- 输入 idea 内容必须与 run 内的 `idea.md` 一致。

## 12. 状态模型

```text
DRAFT → DECIDED → EXPORTED
```

| 状态 | 可做的主要操作 |
|---|---|
| DRAFT | `round new`、`decision add`、`decision finalize --confirm` |
| DECIDED | `export --confirm-content` |
| EXPORTED | `export --confirm-content --force` |

状态唯一真值是 `state.json`。不要通过手工修改文件强制跳转。

## 13. 退出码

| 退出码 | 含义 | 常见情况 |
|---|---|---|
| 0 | 成功 | 命令正常完成 |
| 1 | 通用或内部数据错误 | state 损坏、round 文件与计数冲突 |
| 2 | 输入错误 | idea 不存在、缺确认参数、run ID 非法 |
| 3 | 状态前置不满足 | finalize 后继续 add、DRAFT 时 export |
| 4 | 决策校验失败 | 重复 ID、非法 status、错误 supersedes |

在脚本中可以使用 `$?` 检查退出码：

```bash
ai-board status
echo $?
```

## 14. 常见问题

### `ai-board: command not found`

确认已经激活虚拟环境并完成安装：

```bash
. .venv/bin/activate
pip install -e ".[dev]"
```

### 找不到当前 run

先检查：

```bash
cat runs/CURRENT
```

或者显式传入：

```bash
ai-board status --run <run-id>
```

### `finalize` 返回退出码 3

通常表示没有生效的 accepted 决策。先执行：

```bash
ai-board decision list
ai-board decision add --decision "明确结论" --decided-by human
```

### `export` 返回退出码 2

必须确认已经检查人工内容：

```bash
ai-board export --confirm-content
```

### 已经 EXPORTED，但还想修改

CLI 不提供状态回退。可以：

- 修改 `spec.md` 或 `tasks.md` 后，用 `export --confirm-content --force` 重建 bundle；
- 如果需要重新进入讨论阶段，创建一个新的 run。

## 15. 一次完整命令清单

```bash
ai-board init examples/sample_idea.md
ai-board status
ai-board round new

ai-board decision add \
  --decision "第一版做 Chrome 插件，不做 Web SaaS" \
  --decided-by human \
  --rationale "更适合快速验证"

ai-board decision list
ai-board decision finalize --confirm
ai-board export --confirm-content
ai-board status
```

命令执行完成后，把当前 run 的 `export/bundle-claude.md` 或 `export/bundle-codex.md` 交给对应执行器。
