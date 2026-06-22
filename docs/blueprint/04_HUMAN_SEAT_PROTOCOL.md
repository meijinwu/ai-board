# 04 · 人类主导（已极简）

状态: v0.3.1（实现安全性与契约歧义补齐，采纳 Codex v0.3 复审）

---

## 原则

人类是 Owner，拥有最终方向控制权。v0.2 不再设计 Observe/Intervene/Decide 三模式、不做中断/恢复——这些在无认知的 CLI 里无法落地，且对单人 7 天 MVP 是过度设计。

## 人如何掌控（就这些）

1. **编辑文件**：`spec.md`、`tasks.md` 由人（借助模型）撰写，这就是方向的载体。
2. **运行命令**：`decision add` 记录每个关键决策；`decision finalize` 显式拍板进入 DECIDED；`export` 打包。
3. **决策即留痕**：每条决策进 `decisions.jsonl`，`decided_by` 记录是谁拍的（如 `human` / `product+tech`）。

## 与 CLI 的边界

- CLI 不判断人写得对不对，不解析自然语言意图。
- CLI 只保证：状态推进是显式的、决策记录是结构合法的、产物是按模板拼出来的。

> 一句话：人通过"编辑文件 + 运行命令"掌控；决策记入 `decisions.jsonl`。详见 [03_AGENT_WORKFLOW](03_AGENT_WORKFLOW.md) 与 [06_DECISION_LOG_SCHEMA](06_DECISION_LOG_SCHEMA.md)。
