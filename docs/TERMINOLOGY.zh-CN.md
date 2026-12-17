<p align="right"><a href="TERMINOLOGY.md">English</a> · <a href="TERMINOLOGY.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 项目术语表

本文档固定 Veronica 的核心领域词汇、命名规则与信息分层边界，便于研发、测试与运维人员在代码和文档中使用统一语言。详细字段结构与状态机以 `spec/blueprint/` 和 `spec/contract/` 中的规范定义为准。

## 命名规则

- **规范实体**：平台事实、命令、决定、版本与接口使用无空格 PascalCase，例如 `WorkOrder`、`AuditRecord`。
- **版本与运行态区分**：不可变规范或内容版本使用 `Revision`；运行期临时对象使用 `Instance`、`Session`、`Allocation` 或 `Lease`。
- **动作与结果区分**：`Request`、`Command`、`Decision`、`Grant`、`Record`、`Receipt`、`Observation` 与 `Evidence` 语义各不相同，不混用。
- **内部实现隔离**：框架或适配器私有对象（如 Pod ID、Container ID、第三方 SDK 响应对象）不能直接作为平台规范事实或长期公开兼容承诺。

## 核心领域词汇

| 术语 | 含义与边界 |
|---|---|
| `BusinessApplication` | 平台之外的业务系统，保有自身业务与商业事实权威 |
| `ClientApplication` | 业务系统在 Veronica 内的接入入口投影 |
| `Tenant` | 租户隔离边界；跨租户数据与操作默认 fail-closed 拒绝 |
| `Principal` | 租户内的可审计操作主体，用于鉴权、RBAC 角色判定与审计归属 |
| `WorkOrder` | 经平台准入后执行的受治理任务单元 |
| `AgentRun` / `AgentSession` | 受治理的多轮 Agent 执行与会话上下文，受模型白名单、令牌预算与数据擦除证明规则约束 |
| `Grant` | 为指定主体签发的显式模型与令牌预算授权，不经授权默认拒绝调用 |
| `GovernedModule` | 受平台生命周期管理的能力模块，必须经过显式准入（Admit）后方可调用，吊销（Revoke）后立即失效 |
| `CapabilityInvocation` | 一次逻辑层面的受治理能力调用，与底层的网络或重试尝试分离 |
| `PlatformEvent` | 从权威状态变化生成的追加式事件投影，不反向覆盖当前状态 |
| `AuditRecord` | 安全、准入、授权与管理操作的防篡改追加式审计记录 |
| `Tombstone` | 会话或敏感数据执行擦除后留存的防篡改墓碑记录，保证已删数据不可恢复且擦除行为可审计 |
| `Telemetry` | 指标、健康探针与日志等运行期观测数据，不包含敏感业务内容，也不替代权威状态或审计记录 |

## 必须分离的判断边界

在设计安全策略与接口时，以下概念彼此独立、不能互相推导：

- **身份（Identity）**：确认调用方是谁或引用哪个版本，不自动授予访问权限。
- **作用域（Scope）**：界定对象归属哪个租户或主体，不自动代表可执行或可发现。
- **完整性（Integrity）**：校验内容摘要未被篡改，不自动代表已通过外部签名认证或治理准入。
- **准入与运行（Admission vs. Dispatch）**：模块已安装不等于已准入，已准入不等于当前未被吊销或处于配额范围内。

凡遇未知、缺失、过期、冲突或跨租户输入，系统默认 **fail-closed（默认拒绝）**。

## 信息四层模型

1. **权威状态（Authoritative State）**：由唯一逻辑归属方持久化维护的当前事实。
2. **审计记录（Audit）**：追加式、防篡改的安全与治理操作轨迹，可独立离线验真。
3. **运行录制（Recording）**：面向排障与回放的受治理执行记录，受保留与擦除策略约束。
4. **遥测观测（Telemetry）**：`/health`、`/ready` 与 Prometheus `/metrics`，可采样聚合且严格零 PII。
