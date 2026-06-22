# 06 · Decision Log Schema（JSONL，追加式）

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）

---

## 存储与展示分离

- **真值**：`decisions.jsonl` —— 逐行一个 JSON 对象，**追加式**（只追加，永不修改旧行；原子追加见 03）。
- **展示**：`decisions.md` —— 由 `decision list` / `export` 从 jsonl **渲染派生**，只读。

## 存储字段（jsonl 每行）

| 字段 | 必填 | 类型/取值 | 说明 |
|---|---|---|---|
| `id` | 是 | 正则 `D[1-9]\d*`（D1、D2、D10…） | 唯一；**禁止 D0、D01 等前导零**；缺省自动分配 |
| `decision` | 是 | string | 决策内容 |
| `decided_by` | 是 | string | 谁拍的（CLI 参数 `--decided-by`） |
| `status` | 是 | enum: **`open` / `accepted`** | 仅这两值；默认 `accepted` |
| `supersedes` | 否 | 更早且当前有效的 id | **仅 accepted 决策可携带**（见下） |
| `rationale` | 否 | string | 理由；渲染时展示（见 decisions.md） |
| `timestamp` | 是 | ISO 8601 | **由 CLI 自动生成**，不接受用户传入 |

## 自动 ID 分配

- 缺省 `--id` 时：取历史**最大数字 + 1**（如已有 D1、D2、D5 → 下一个 D6）。
- **不复用缺口**（删除/跳号不回填）。
- 显式 `--id` 须匹配 `D[1-9]\d*` 且唯一，否则退出码 4。

## supersedes 规则（校验，违反 → 退出码 4）

1. **只有 `accepted` 决策可携带 `supersedes`**；`open` 决策携带 supersedes → 退出码 4。
2. 目标 id 必须**已存在**（追加式天然更早）。
3. 目标必须**当前有效**（尚未被其它记录 supersede）；**禁止多条记录 supersede 同一目标**。
4. 不得自引用。

## superseded 是派生状态（按行顺序）

- 渲染时，若某 id 被任一**更晚记录**的 `supersedes` 引用，则显示状态为 `superseded`；否则显示存储 status（`open`/`accepted`）。
- **「更晚」以 JSONL 行顺序定义，不按 timestamp 排序。**
- 派生不写回存储（jsonl 内永不出现 `superseded`；用户直接写 `superseded` → 退出码 4）。

## decisions.md 渲染与 Markdown 转义

列：`id | decision | decided_by | status(派生) | supersedes | rationale | timestamp`。
- `rationale` **展示**（缺省空）。
- 自由文本字段（`decision`、`decided_by`、`rationale`）转义：
  - `|` → `\|`
  - 换行 → `<br>`

示例 jsonl：

```json
{"id":"D1","decision":"做 Chrome 插件，不做 Web SaaS","decided_by":"human","status":"accepted","timestamp":"2026-06-22T10:00:00+08:00"}
{"id":"D2","decision":"改为先做 Web","decided_by":"human","status":"accepted","supersedes":"D1","rationale":"渠道更快","timestamp":"2026-06-22T11:00:00+08:00"}
```
渲染后 D1 显示 `superseded`，D2 显示 `accepted`。

## 明确不做

不判断两条自然语言决策是否语义冲突（需要模型）；无 locked/unlock 机制。更正只能通过显式 `supersedes` 表达。

## 与 finalize 的关系

`decision finalize --confirm` 要求至少 1 条**生效的** accepted 决策（accepted 且未被 supersede），否则退出码 3。详见 [03_AGENT_WORKFLOW](03_AGENT_WORKFLOW.md)。
