---
name: harness-memory
displayName: 持久化记忆
version: 2.0.0
description: 项目持久化记忆管理。在项目中建立和维护结构化的进度追踪、功能清单、项目上下文和经验教训，确保 Agent 跨会话的记忆连续性。当项目根目录存在 .harness/ 目录时自动触发 Phase 2 启动检查；当用户要求"初始化项目记忆"、"更新进度"、"查看功能清单"、"记录决策"时使用。
---

# harness-memory v2.0：持久化记忆管理

## 使用方式

| 命令 | 说明 |
|------|------|
| `/harness-memory init` | 初始化项目的持久化记忆 |
| `/harness-memory status` | 查看当前进度和功能状态 |
| `/harness-memory update` | 手动更新本次会话进度 |
| `/harness-memory log <内容>` | 记录一条关键决策 |
| `/harness-memory consolidate` | 手动触发记忆整合（Phase 4） |

---

## 一、为什么需要持久化记忆

Agent 每次新会话从零开始，对前一次做了什么一无所知——就像轮班工程师，每人上岗时对之前的进展一脸懵。

**核心原则：进度持久化在文件系统上，而非上下文窗口中。**

代码仓库是唯一事实源——Slack/Wiki 里的知识对 Agent 等于不存在，只有写入文件的内容才能跨会话传递。

---

## 二、文件体系

每个项目独立维护自己的 `.harness/` 目录，放在项目根目录下，纳入版本控制。

### 核心文件（每次启动都读取）

| 文件 | 格式 | 用途 | 更新频率 | 体积上限 |
|------|------|------|---------|---------|
| `.harness/context.md` | Markdown | 项目上下文（技术栈、架构、构建命令、约定） | 初始化时生成，偶尔更新 | ~50 行 |
| `.harness/progress.json` | JSON | 会话进度追踪 | 每次会话结束 | 最近 10 条会话 |
| `.harness/features.json` | JSON | 功能清单摘要（仅 id/name/status/priority） | 功能状态变更时 | ~100 行 |
| `.harness/learnings.md` | Markdown | 踩坑记录 + 用户偏好 | 发现新经验时追加 | ~50 行 |
| `.harness/decisions.log` | 纯文本 | 关键决策日志（追加式） | 有重要决策时 | 最近 20 条 |

### 按需加载文件（仅在开发对应功能时读取）

| 文件 | 格式 | 用途 | 更新频率 |
|------|------|------|---------|
| `.harness/features/F001.json` | JSON | 单个功能的详细任务清单 | 该功能的任务状态变更时 |
| `.harness/features/F002.json` | JSON | 同上 | 同上 |
| `.harness/archive/` | 目录 | 归档的旧决策日志 | 记忆整合时 |

> **分层加载**：启动检查只读核心文件（~200 行），功能明细按需加载，减少 ~70% token 消耗。
> **JSON 优于 Markdown**：Agent 不太可能不恰当地修改或覆盖结构化数据。
> **决策日志用纯文本**：追加式记录，纯文本最简单可靠。

---

## 三、工作流程与强制约束

> **红线规则：以下三条必须严格执行，不得跳过或延后。**
>
> 1. **开始编码前必须先初始化/读取 `.harness/`**：如果 `.harness/` 目录不存在，先执行 Phase 1 初始化；如果已存在，先执行 Phase 2 启动检查。**禁止**在未完成此步骤的情况下开始任何代码修改。
> 2. **每个功能完成后必须立即更新 `features.json` 中对应功能的 status**：代码修改完成后，在同一次操作中更新对应功能状态，不要等到"会话结束"再统一更新。同时更新 `features/F00x.json` 中的任务状态。
> 3. **发现踩坑经验或用户偏好时，立即追加到 `learnings.md`**：不要等到会话结束，发现即记录。

### Phase 1：项目初始化（必须在编码前完成）

1. **扫描项目结构**，读取根目录配置文件和模块目录
2. **识别已有功能**，扫描业务层代码，列出可识别的功能点
3. **创建 `.harness/` 目录**，生成以下文件：
   - `context.md`：项目上下文（技术栈、架构、目录结构、构建命令、关键约定）
   - `features.json`：功能清单摘要
   - `features/F001.json` 等：每个功能的详细任务清单
   - `progress.json`：空的初始状态
   - `learnings.md`：空的初始状态
   - `decisions.log`：写入初始化记录一条
4. **检查 `.gitignore`**，确认 `.harness/` 未被忽略

### Phase 2：会话开始时（必须在编码前完成）

**6 步启动检查**（只读核心文件，不读功能明细）：

1. 读取 `.harness/context.md`，快速理解项目技术栈和架构
2. 读取 `.harness/progress.json`，了解上次做了什么
3. 读取 `.harness/features.json`，找到最高优先级的未完成功能
4. 读取 `.harness/learnings.md`，了解已知的坑和偏好
5. 读取 `.harness/decisions.log` 最近 10 条记录
6. 执行 `git log --oneline -10` 了解最近代码变更
7. 综合以上信息，向用户确认当前状态

> **注意**：Phase 2 不读取 `features/F00x.json`，只有在确定要开发某个功能时才按需加载。

### Phase 3：任务完成时（实时更新，不要延迟）

**每完成一个功能就立即更新**，不是等到会话结束才统一更新：

1. **更新 `progress.json`**：记录本次摘要，追加到 `sessions`（最多保留 10 条，FIFO）
2. **更新 `features.json`**：更新功能状态和 `lastUpdated`
3. **更新 `features/F00x.json`**：更新对应功能的任务状态
4. **追加 `decisions.log`**（如有重要决策）
5. **追加 `learnings.md`**（如有新的踩坑经验或用户偏好）

### Phase 4：记忆整合（每 5 次会话或手动触发）

当 `sessions` 数组长度达到 5 的倍数，或用户手动执行 `/harness-memory consolidate` 时：

1. **decisions.log 归档**：超过 20 条时，将旧决策压缩为摘要，归档到 `.harness/archive/decisions-YYYY-MM.log`
2. **features.json 剪枝**：已完成的功能（status=done）移除 description 字段，只保留 `{id, name, status, completedDate}`
3. **features/ 归档**：已完成功能的明细文件移动到 `.harness/archive/features/`
4. **learnings.md 去重**：检查是否有重复或矛盾的记录，合并或标记
5. **context.md 更新**：如果项目架构发生了重大变化，更新上下文

---

## 四、文件格式规范

### context.md

详见 [templates/context.md](templates/context.md)

```markdown
# Project Context

## Tech Stack
- Backend: {框架和版本}
- Frontend: {框架和版本}
- Database: {数据库类型}

## Architecture
- {模块1}: {路径和说明}
- {模块2}: {路径和说明}

## Build Commands
- {命令1}: {说明}
- {命令2}: {说明}

## Key Conventions
- {约定1}
- {约定2}

## Git
- {提交规范或特殊配置}
```

### progress.json

详见 [templates/progress.json](templates/progress.json)

```json
{
  "project": "{项目名称}",
  "lastSession": {
    "date": "YYYY-MM-DD HH:mm:ss",
    "summary": "本次会话做了什么",
    "keyChanges": ["2-3 个最重要的变更点"],
    "issuesEncountered": ["遇到的问题"],
    "nextSteps": ["下次建议做什么"]
  },
  "sessions": [
    { "date": "YYYY-MM-DD HH:mm:ss", "summary": "会话摘要" }
  ]
}
```

> **注意**：v2.0 将 `filesModified` 改为 `keyChanges`，只记录 2-3 个最重要的变更点，具体文件变更用 `git log --stat` 查看。

### features.json（摘要级，启动时加载）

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
      "priority": "high"
    }
  ]
}
```

> **注意**：v2.0 的 features.json 只保留摘要信息，不包含 tasks 数组。任务明细存放在 `features/F001.json` 中。

**status**：`pending` / `in_progress` / `testing` / `done` / `blocked`
**priority**：`critical` / `high` / `medium` / `low`

### features/F001.json（明细级，按需加载）

详见 [templates/feature-detail.json](templates/feature-detail.json)

```json
{
  "id": "F001",
  "name": "功能名称",
  "description": "功能描述",
  "status": "pending",
  "priority": "high",
  "lastUpdated": "YYYY-MM-DD HH:mm:ss",
  "tasks": [
    {
      "layer": "domain",
      "file": "路径/文件名",
      "description": "任务描述",
      "status": "pending"
    }
  ],
  "testSteps": ["测试步骤"]
}
```

### learnings.md

详见 [templates/learnings.md](templates/learnings.md)

```markdown
# Learnings

## 踩坑记录
- [YYYY-MM-DD HH:mm:ss] {问题描述} → {解决方案}

## 用户偏好
- {偏好描述}
```

> **追加式记录**：新记录追加到对应分类末尾，不修改已有记录。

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
🔧 技术栈：{从 context.md 提取的一行摘要}

🕐 上次会话（{date}）
  {summary}
  遗留：{issuesEncountered}
  下一步：{nextSteps}

📌 功能清单（{done}/{total} 已完成）
  🔴 critical：{名称} [{status}]
  🟠 high：{名称} [{status}]
  🟡 medium：{名称} [{status}]
  ⚪ low：{名称} [{status}]

💡 关键经验（最近 3 条）
📝 最近决策（最后 3 条标题）
```

---

## 六、设计原则

1. **项目级别**：每个项目独立维护自己的 `.harness/`
2. **分层加载**：启动只读核心文件（~200 行），功能明细按需加载
3. **体积控制**：`progress.json` 最多 10 条会话，`decisions.log` 最多 20 条（超出归档），`features.json` 已完成功能自动剪枝
4. **与 git 配合**：`.harness/` 纳入版本控制，文件变更历史用 `git log` 查看
5. **不替代注释**：追踪进度和决策，不替代代码注释
6. **轻量优先**：宁可记录少但准确，不要多但噪音大
7. **学习型记忆**：踩坑经验和用户偏好持久化，避免重复犯错

---

## 七、从 v1.0 迁移到 v2.0

如果项目已有 v1.0 格式的 `.harness/` 目录，按以下步骤迁移：

1. **创建 `context.md`**：根据项目 README 和代码结构生成
2. **拆分 `features.json`**：
   - 将每个 feature 的 `tasks` 数组提取到 `features/F00x.json`
   - `features.json` 只保留 `{id, name, status, priority}`
   - 已完成的功能额外添加 `completedDate` 字段
3. **创建 `learnings.md`**：从 `decisions.log` 中提取踩坑经验
4. **精简 `progress.json`**：将 `filesModified` 改为 `keyChanges`
