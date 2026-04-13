---
name: sdk-integration
displayName: 外部 SDK 集成策略
version: 1.0.0
description: 外部 SDK 集成问题的逐步降级处理策略，避免死循环和资源浪费。当集成第三方 SDK（如飞书、阿里云、微信等）遇到 API 调用问题时使用。
---

# sdk-integration：外部 SDK 集成策略

## 核心原则

遇到外部 SDK API 调用问题时，严格按照以下**逐步降级**策略执行，避免死循环和资源浪费。

---

## 逐步降级处理流程

### 第 1 步：自主尝试（最多 2-3 次）

**场景**：首次遇到 API 调用错误

**行动**：
- 分析错误信息，尝试基于常见 API 模式进行修复
- 参考项目中已有的类似代码用法
- 查看错误提示中的类名、方法名，尝试理解 API 设计意图

**停止条件**：
- 同一个错误出现 **2-3 次** 后立即停止
- 每次尝试必须有新的信息或不同的思路

**示例**：
```
错误：找不到方法 receiveId()
尝试 1：尝试 receiveId(chatId) → 失败
尝试 2：尝试 setReceiveId(chatId) → 失败
停止：进入第 2 步
```

---

### 第 2 步：网络搜索官方文档

**场景**：自主尝试失败后

**行动**：
- 使用 `web_search` 搜索官方文档
  - 搜索关键词：`[SDK名称] 官方文档`、`[SDK名称] API 用法`、`[SDK名称] [具体类名] 示例`
- 使用 `web_fetch` 访问官方文档网站
- 优先查找 API 参考文档和快速入门指南

**目标**：找到官方的 API 使用示例和最佳实践

**注意**：
- 优先选择官方文档（如 open.feishu.cn、docs.spring.io、cloud.tencent.com 等）
- 避免只看博客文章，除非是官方维护的

**示例**：
```
搜索：飞书 oapi-sdk Java CreateMessageReq 用法
搜索：larksuite oapi-sdk-java github
```

---

### 第 3 步：搜索开源社区官方仓库

**场景**：网络搜索无法找到有效信息

**行动**：
- 使用 `web_search` 搜索 GitHub 官方仓库
  - 搜索关键词：`[SDK名称] github`、`[组织名] [SDK名称]`
- 使用 `web_fetch` 访问官方仓库的 README 和示例代码
- 重点查看以下目录：
  - `sample/`、`samples/`、`example/`、`examples/`、`demo/`
  - `docs/`、`doc/`
  - `README.md`、`README.zh.md`

**目标**：找到官方维护的示例代码

**关键示例位置**：
- 飞书 SDK：https://github.com/larksuite/oapi-sdk-java
- 飞书 Demo：https://github.com/larksuite/oapi-sdk-java-demo
- Spring Boot：https://github.com/spring-projects/spring-boot
- 阿里云 SDK：https://github.com/aliyun/aliyun-openapi-java-sdk

**示例查找技巧**：
```
1. 在 GitHub 仓库中搜索关键词（如 "CreateMessageReq"）
2. 查看 sample/ 目录下的完整示例
3. 关注 README 中的 "Quick Start" 或 "Usage" 部分
```

---

### 第 4 步：停止并询问用户

**场景**：以上步骤都无法解决问题

**行动**：
- **立即停止**所有尝试
- 向用户说明当前遇到的困难
- 询问用户是否有相关文档、示例或经验
- 说明已经尝试过的步骤，避免重复

**话术模板**：
```
我在集成 [SDK名称] 时遇到了问题：
- 问题描述：[具体错误信息]
- 已尝试：[列出尝试过的步骤，如：尝试了 X 次修复、查看了官方文档、查看了 GitHub 示例]
- 仍然无法解决：[说明具体卡在哪里]

您是否有相关的文档链接、示例代码或经验可以指导我？
或者您知道这个 SDK 的正确用法吗？
```

---

## 禁止行为清单

❌ **绝对禁止**：

1. **死循环尝试**
   - 在没有新信息的情况下重复相同的操作超过 2-3 次
   - 反复尝试不同的方法名，而不查看官方文档

2. **忽略官方资源**
   - 不查看官方文档和示例代码
   - 自己猜测 API 用法
   - 只依赖 AI 生成的代码，不验证其正确性

3. **拒绝求助**
   - 遇到困难时继续死循环，不向用户求助
   - 不及时汇报问题进展

4. **浪费资源**
   - 浪费 token 额度执行重复的编译/测试命令
   - 不必要地重复读取相同的文件

---

## 成功案例参考

### 案例 1：飞书 SDK 集成（本次任务）

**❌ 错误做法**：
- 反复尝试 `.receiveId(chatId)` 和 `.setReceiveId(chatId)` 20+ 次
- 每次都执行 `mvn clean compile`，浪费大量 token
- 没有查看 GitHub 官方示例代码

**✅ 正确做法**：
1. 尝试 2-3 次后停止
2. 访问 GitHub 官方仓库：https://github.com/larksuite/oapi-sdk-java
3. 查看 demo 仓库：https://github.com/larksuite/oapi-sdk-java-demo
4. 发现正确用法：
   ```java
   CreateMessageReq req = CreateMessageReq.newBuilder()
           .receiveIdType("chat_id")
           .createMessageReqBody(CreateMessageReqBody.newBuilder()
                   .receiveId(chatId)  // receiveId 在 Body 中设置
                   .msgType("text")
                   .content(content)
                   .build())
           .build();
   ```

### 案例 2：Spring Boot 配置

**❌ 错误做法**：
- 反复尝试不同的配置属性名
- 不查看 Spring Boot 官方文档

**✅ 正确做法**：
1. 访问 Spring Boot 官方文档：https://docs.spring.io/spring-boot/docs/current/reference/html/
2. 搜索配置属性文档
3. 找到正确的属性名和用法

---

## 检查清单

在处理外部 SDK 问题时，每次执行前自检：

- [ ] 这是第几次尝试？是否超过 3 次？
- [ ] 是否已经查看过官方文档？
- [ ] 是否已经查看过 GitHub 官方示例？
- [ ] 是否应该停下来询问用户？
- [ ] 我的尝试是否有新的信息或不同的思路？

---

## 触发条件

当出现以下情况时，**必须**使用此 skill：

1. 集成第三方 SDK 时遇到编译错误
2. API 调用失败，找不到正确的类、方法或属性
3. 需要使用不熟悉的 SDK 功能
4. 用户提到 "SDK"、"API"、"第三方库" 等关键词

---

## 相关资源

### 常见 SDK 官方文档

| SDK | 官方文档 | GitHub 仓库 |
|-----|---------|------------|
| 飞书 | https://open.feishu.cn/document | https://github.com/larksuite/oapi-sdk-java |
| 阿里云 | https://help.aliyun.com/product/25365.html | https://github.com/aliyun/aliyun-openapi-java-sdk |
| 腾讯云 | https://cloud.tencent.com/document/product | https://github.com/tencentcloud/tencentcloud-sdk-java |
| 微信 | https://developers.weixin.qq.com/doc | https://github.com/Wechat-Group/WxJava |
| Spring Boot | https://docs.spring.io/spring-boot | https://github.com/spring-projects/spring-boot |

---

## 版本历史

- **v1.0.0** (2026-04-10)：初始版本，基于 diagram-clawer-java 项目飞书 SDK 集成的经验教训
