# Codex CLI 0.103.0 Agent 配置速查（multi-agent）

本页汇总 0.103.0 里和 Agent 相关的可用配置方法。

---

## 1. 启用 multi-agent

- 告警提示里旧字段 `collab` 已弃用。
- 统一为 `multi_agent`。

### 配置文件方式

```toml
[features]
multi_agent = true
```

### CLI 方式

```bash
codex --enable multi_agent
```

### 额外注意

- `collab` 在 0.103.0 中是 legacy alias（仍可能被识别），但会提示迁移。
- 当前环境默认 `multi_agent` 为 `false`（可用 `codex features list` 确认）。

---

## 2. 内置角色（Built-in roles）

默认可见角色为：

- `default`
- `explorer`
- `worker`

- `explorer` 有内置角色配置文件：`explorer.toml`。
- `default` / `worker` 默认没有内置角色配置文件。

内置角色在 `spawn` 工具提示中可见。

---

## 3. `description` 的作用

- 角色定义支持 `description`。
- 作用是“给主 Agent 的可见描述”，用于在可用角色列表中说明该角色用途。
- `spawn` 逻辑优先展示自定义角色，再展示内置角色；
  - 重名角色（例如你自定义了 `explorer`）会覆盖内置描述并按你的配置执行。

---

## 4. 自定义角色（自定义 Agent）

你可在配置中通过 `agents` 表定义任意角色：

```toml
[agents]
[agents.researcher]
description = "负责调研代码库，快速给出相关文件与改动建议"
config_file = "/Users/you/.codex/roles/researcher.toml"
```

### 自定义角色配置文件内容

角色文件是“会话级配置层”，可写任意可被 Codex 配置接受的字段。最常见是：

```toml
model = "gpt-5.3-codex-spark"
model_reasoning_effort = "high"
```

这样该角色就会使用该模型与推理强度。

> 注意：未指定的配置项会继承全局/上层配置；不会被清空。

### 覆盖内置角色

用同名角色可覆盖内置行为：

```toml
[agents.explorer]
description = "重写 explorer 的用途"
config_file = "/Users/you/.codex/roles/my-explorer.toml"
```

---

## 5. 设置默认模型与推理强度（角色级）

内置 `explorer` 的默认模型在 0.103.0 为：

- `model = "gpt-5.1-codex-mini"`
- `model_reasoning_effort = "medium"`

想用不同模型可通过角色覆盖。

示例（覆盖 explorer）：

```toml
# ~/.codex/config.toml
[features]
multi_agent = true

[agents]
[agents.explorer]
description = "探索与预研"
config_file = "/Users/you/.codex/agents/explorer.toml"
```

```toml
# ~/.codex/agents/explorer.toml
model = "gpt-5.3-codex-spark"
model_reasoning_effort = "medium"
```

---

## 6. 并发 Agent 数量上限

### 配置

```toml
[agents]
max_threads = 3
```

- 含义：最多可同时打开的 agent 线程数。
- 未设置时，通常表示不设上限。

### 行为

- 超过限制会返回 `agent thread limit reached` / `AgentLimitReached`。
- 关闭/结束 agent 后会释放名额。

---

## 7. 深度限制（可选了解）

源码里还有“线程生成深度” guard（当前实现约束到 1 层）。

- 这表示子 Agent 的继续 spawn 深度有结构性限制。
- 与 `max_threads` 是两类不同的限制：
  - `max_threads`：并发个数。
  - 深度限制：spawn 嵌套层级。

---

## 8. 常用命令

```bash
# 启用
codex --enable multi_agent

# 查询特性状态
codex features list

# 关闭 legacy 旧字段（若已设置 collab）
codex features disable collab
```

---

## 9. 我这边已应用的示例（当前环境）

我已在 `~/.codex/config.toml` 与 `~/.codex/agents/explorer.toml` 下按以下方式覆盖了 explorer：

- `~/.codex/agents/explorer.toml`
  - `model = "gpt-5.3-codex-spark"`
  - `model_reasoning_effort = "medium"`
- `~/.codex/config.toml`
  - `[agents.explorer] config_file = "~/.codex/agents/explorer.toml"`

