# 02 · 系统架构

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）

---

## 设计取向

CLI 是一个**无认知的本地工具**：只做文件 IO、结构化决策数据、静态字符串模板渲染。不联网、不调模型、不连数据库。所有思考由人 + 模型在工具外完成。

## 三职责（这就是全部架构）

```text
┌───────────────────────────────────────────────────────────┐
│ 职责 1 · Run 管理                                          │
│   创建/解析 runs/<id>/；读写 state.json（状态唯一真值）；   │
│   复制 idea.md；幂等与 --force 规则。                       │
├───────────────────────────────────────────────────────────┤
│ 职责 2 · 决策台账（唯一有真实校验逻辑的部分）             │
│   decisions.jsonl 追加/读取；结构校验（必填/ID/枚举/引用）；│
│   渲染 decisions.md（派生视图）。无语义冲突检测。           │
├───────────────────────────────────────────────────────────┤
│ 职责 3 · 模板渲染                                          │
│   读 ai_board/templates/*；{{var}} 静态替换；写入 run 目录；         │
│   export 时把 spec + tasks + decisions 拼成 bundle。       │
└───────────────────────────────────────────────────────────┘
```

## 原子写入（落盘契约）

所有状态/产物落盘均原子化，避免半成品（详见 03、IMPLEMENTATION_NOTES）：
- `state.json`、`runs/CURRENT`：临时文件 + `os.replace`。
- `init`：全部产物成功后**最后**才写 CURRENT。
- `decision add`：临时文件替换，杜绝半行 JSONL。
- `round new`：先安全写 round 文件，再原子更新计数。
- `export`：先写 `export.tmp/`，成功后替换 `export/`，再置 EXPORTED；`--force` 失败保留原 `export/`。

## export 边界（只保证 tasks.md）

`export` 把 `spec.md` + 渲染决策 + `tasks.md` 拼成 `bundle-{claude,codex}.md`。**`task_prompt.md` 仅为参考模板**（init 复制进 run 供取用），**不随 export 自动展开为完整任务包**——避免"声称导出完整任务包"的契约矛盾。

## 自动 vs 人工（诚实分工，本架构核心）

| 谁 | 做什么 |
|---|---|
| **CLI 自动** | 建/管 run；复制 idea；`{{var}}` 渲染 prompt；追加/校验/渲染决策；显式状态转移+守卫；打包 bundle |
| **人 + 模型（工具外）** | 理解想法；贴 prompt 跑辩论；收敛；写 `spec.md` 与 `tasks.md`；决定每条决策内容（CLI 只存与校验） |

强约束（措辞纪律）：
- `init` 只复制输入 + 生成模板，**不**理解 idea。
- `round`/seat prompt 只生成可粘贴文本，**不**自动辩论或总结。
- `export` 只打包已有内容，**不**在无模型下自动拆任务。

## 数据流

```text
idea.md ──init──▶ runs/CURRENT(指针) + runs/<id>/{state.json, idea.md, spec.md(骨架),
                  tasks.md(骨架), prompts/seats/*, prompts/debate/round-01.md,
                  prompts/task_prompt.md}
   │  (人贴 prompt 给模型 → 辩论/收敛 → 人写 spec.md / tasks.md)
   │  ai-board round new ──▶ prompts/debate/round-02.md ...
   ▼
decisions.jsonl ◀──decision add（自动 Dn/timestamp + 结构校验）── 人记录关键决策
   │  ai-board decision finalize --confirm（守卫: ≥1 生效 accepted 决策）──▶ state=DECIDED
   ▼
export/ ◀──export（state==DECIDED）── bundle-claude.md / bundle-codex.md / decisions.md
   │  (人把 bundle 贴给执行器)  ──▶ state=EXPORTED
```

## run 目录结构

```text
runs/
  CURRENT                         # 指针：当前 run 目录名（init 写；非 init 命令默认读它）
  <id>/
    state.json                    # 状态唯一真值（schema 见 03）
    idea.md                       # 不可变源
    decisions.jsonl               # 追加式真值（status 仅 open/accepted）
    spec.md  tasks.md             # 人+模型撰写（人工位用 <!-- TODO -->）
    prompts/
      seats/{product,tech,risk}.md
      debate/round-01.md ...      # round new 追加 round-02+
      task_prompt.md              # init 复制进来（闭环内可取用，无需回源码目录）
    export/                       # export 产出
      bundle-claude.md  bundle-codex.md  decisions.md   # decisions.md 含派生 superseded
```

## 模板变量 vs 人工 TODO（措辞纪律）

- **CLI 替换变量 `{{var}}`**：由 CLI 渲染时替换，渲染后**不得有残留 `{{`**。如 `{{idea}}`、`{{round_no}}`、`{{idea_title}}`、`{{rows}}`、export 的 `{{target}}`/`{{spec_content}}` 等。
- **人工填写 `<!-- TODO: ... -->`**：由人 + 模型填写（spec/tasks 正文、task_prompt 各字段、review_code 被审产物），**不用 `{{}}`**，不进入"无残留"断言。

## 技术栈（已锁定，不留候选）

Python 3 + typer（CLI）+ stdlib `json`/`pathlib`（JSONL 与文件）+ pytest（验收）。无第三方运行时依赖（除 typer）。理由：单人 7 天内最稳、JSONL/模板处理样板最少、验收测试最直接。

> 不讨论远期 LangGraph/FastAPI/Next.js/DB——超出 MVP 范围。
