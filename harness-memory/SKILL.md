---
name: harness-memory
displayName: 持久化记忆
version: 1.0.0
description: 项目持久化记忆管理。在项目中建立和维护结构化的进度追踪、功能清单和决策日志，确保 Agent 跨会话的记忆连续性。当用户要求"初始化项目记忆"、"更新进度"、"查看功能清单"、"记录决策"时使用。
---

# harness-memory：持久化记忆管理

## 使用方式

| 命令 | 说明 |
|------|------|
| `/harness-memory init` | 初始化项目的持久化记忆 |
| `/harness-memory status` | 查看当前进度和功能状态 |
| `/harness-memory update` | 手动更新本次会话进度 |
| `/harness-memory log <内容>` | 记录一条关键决策 |

---

## 一、为什么需要持久化记忆

Agent 每次新会话从零开始，对前一次做了什么一无所知——就像轮班工程师，每人上岗时对之前的进展一脸懵。

**核心原则：进度持久化在文件系统上，而非上下文窗口中。**

代码仓库是唯一事实源——Slack/Wiki 里的知识对 Agent 等于不存在，只有写入文件的内容才能跨会话传递。

---

## 二、文件体系

每个项目独立维护自己的 `.harness/` 目录，放在项目根目录下，纳入版本控制。

| 文件 | 格式 | 用途 | 更新频率 |
|------|------|------|---------|
| `.harness/progress.json` | JSON | 会话进度追踪 | 每次会话结束 |
| `.harness/features.json` | JSON | 功能清单及状态 | 功能状态变更时 |
| `.harness/decisions.log` | 纯文本 | 关键决策日志（追加式） | 有重要决策时 |

> **JSON 优于 Markdown**：Agent 不太可能不恰当地修改或覆盖结构化数据。
> **决策日志用纯文本**：追加式记录，纯文本最简单可靠。

---

## 三、工作流程与强制约束

> **红线规则：以下两条必须严格执行，不得跳过或延后。**
>
> 1. **开始编码前必须先初始化/读取 `.harness/`**：如果 `.harness/` 目录不存在，先执行 Phase 1 初始化；如果已存在，先执行 Phase 2 启动检查。**禁止**在未完成此步骤的情况下开始任何代码修改。
> 2. **每个任务完成后必须立即更新 `features.json` 中对应 task 的 status**：代码修改完成后，在同一次操作中更新对应功能的任务状态，不要等到"会话结束"再统一更新。

### Phase 1：项目初始化（必须在编码前完成）

1. **扫描项目结构**，读取根目录配置文件和模块目录
2. **识别已有功能**，扫描业务层代码，列出可识别的功能点
3. **创建 `.harness/` 目录**，生成三个文件：
   - `features.json`：初始功能清单，未知状态标记为 `pending`
   - `progress.json`：空的初始状态
   - `decisions.log`：写入初始化记录一条
4. **检查 `.gitignore`**，确认 `.harness/` 未被忽略

### Phase 2：会话开始时（必须在编码前完成）

**5 步启动检查**：

1. 读取 `.harness/progress.json`，了解上次做了什么
2. 读取 `.harness/features.json`，找到最高优先级的未完成功能
3. 读取 `.harness/decisions.log` 最近 10 条记录
4. 执行 `git log --oneline -10` 了解最近代码变更
5. 综合以上信息，向用户确认当前状态

### Phase 3：任务完成时（实时更新，不要延迟）

**每完成一个任务就立即更新**，不是等到会话结束才统一更新：

1. **更新 `progress.json`**：记录本次摘要，追加到 `sessions`（最多保留 10 条，FIFO）
2. **更新 `features.json`**：更新相关功能状态和 `lastUpdated`
3. **追加 `decisions.log`**（如有重要决策）

---

## 四、文件格式规范

### progress.json

详见 [templates/progress.json](templates/progress.json)

```json
{
  "project": "{项目名称}",
  "lastSession": {
    "date": "YYYY-MM-DD HH:mm:ss",
    "summary": "本次会话做了什么",
    "filesModified": ["路径/文件名"],
    "issuesEncountered": ["遇到的问题"],
    "nextSteps": ["下次建议做什么"]
  },
  "sessions": [
    { "date": "YYYY-MM-DD", "summary": "会话摘要" }
  ]
}
```

### features.json

详见 [templates/features.json](templates/features.json)

```json
{
  "project": "{项目名称}",
  "lastUpdated": "YYYY-MM-DD HH:mm:ss",
  "features": [
    {
      "id": "F001",
      "name": "功能名称",
      "status": "pending",
      "priority": "high",
      "tasks": [{ "layer": "domain", "file": "路径", "status": "pending" }],
      "testSteps": ["测试步骤"]
    }
  ]
}
```

**status**：`pending` / `in_progress` / `testing` / `done` / `blocked`
**priority**：`critical` / `high` / `medium` / `low`

### decisions.log

详见 [templates/decisions.log](templates/decisions.log)

```
[YYYY-MM-DD HH:mm:ss] DECISION: {标题}
  CONTEXT: {背景}
  CHOICE: {选择}
  REASON: {原因}
  IMPACT: {影响}
---
```

---

## 五、status 输出格式

```
📋 项目：{project}

🕐 上次会话（{date}）
  {summary}
  遗留：{issuesEncountered}
  下一步：{nextSteps}

📌 功能清单（{done}/{total} 已完成）
  🔴 critical：{名称} [{status}]
  🟠 high：{名称} [{status}]
  🟡 medium：{名称} [{status}]
  ⚪ low：{名称} [{status}]

📝 最近决策（最后 3 条标题）
```

---

## 六、设计原则

1. **项目级别**：每个项目独立维护自己的 `.harness/`
2. **体积控制**：`progress.json` 只保留最近 10 次会话
3. **与 git 配合**：`.harness/` 纳入版本控制
4. **不替代注释**：追踪进度和决策，不替代代码注释
5. **轻量优先**：宁可记录少但准确，不要多但噪音大
