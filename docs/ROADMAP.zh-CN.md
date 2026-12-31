<p align="right"><a href="ROADMAP.md">English</a> · <a href="ROADMAP.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 路线图

本文档记录 Veronica 已完成的核心里程碑与下一阶段工程重点。当前详细实现状态见 [项目当前状态](../STATUS.zh-CN.md)。

---

## 已完成里程碑

1. **架构蓝图与契约基线**
   - 在可机检契约中明确多租户隔离、模块生命周期、数据擦除与可靠性不变量。
2. **零依赖核心运行时**
   - 交付纯 Python 标准库多租户运行时、工作单调度、RBAC 分级授权、SQLite WAL 持久化与优雅停机排水。
3. **ASGI、Ed25519 与 PostgreSQL 适配**
   - 在独立适配器边界后接入 Uvicorn ASGI、三阶段零停机 Ed25519 验签与 PostgreSQL 持久化后端。
4. **受治理 Agent 与开放实时协议闭环**
   - 交付模型白名单、调用前原子预算预留、硬预算熔断、跨库崩溃对账、工具幂等声明与协作式运行取消。
   - 新增分叉树形会话与可验证擦除、推理过程严格隔离、零 CDN `/ui` 工作台、OpenAI Chat/Responses 网关与 MCP 宿主（`2025-11-25`..`2024-11-05`）。
5. **跨语言离线审计与云原生高可用**
   - 交付零依赖 13 子命令 Go Witness、非 root 只读 Kubernetes 清单、基于共享 PostgreSQL 18 与建议锁/WAL Nonce 的多副本同步、`X-Veronica-Sig-Version: 2`、有界背压（`429`）与故障转移验证。
6. **企业控制平面与四 SPA Web 套件**
   - 交付默认拒绝的 `/v1/platform/*` 企业控制平面（租户生命周期、带 CAS 与防锁死的动态 RBAC、多模型 Provider 注册与路由、预算冻结/恢复及哈希链审计账本）。
   - 交付解耦的 **Node 26 + Vite 8 四 SPA + 独立 BFF** 套件（`spa/studio`、`spa/tenant-console`、`spa/control-plane`、`spa/public-surfaces`），含 OIDC PKCE/JWKS 登录、内置零 CDN **开发文档**（`/tenant/api-docs`、`/admin/api-docs`）、4 层目录多语言、HITL 审批门禁与可复制 `templates/minimal-app/`。
7. **自主 Agent 核心、确定性验证与多协议引擎**
   - 交付任务规划（`update_plan`）、结构化澄清（`ask_clarification`）、由 52 场景离线 CI 门禁守护的诚实完成门禁（离线评测 0% 伪完成）以及多格式确定性产物验证闭环（`sandbox_verify_artifact`）。
   - 新增零第三方依赖的 OpenAI、Anthropic Messages 与 Gemini GenerateContent 原生协议适配器、有界只读工具与子代理并发、受治理外部 MCP 客户端、带密钥拦截的长期记忆及配套 Web 面板。

---

## 下一阶段工程重点

| 优先级 | 方向 | 目标 |
| :--- | :--- | :--- |
| **高** | 多厂商分层路由与多模态视觉自审实测 | 结合 Offering 能力档案按阶段自动分层路由（复杂规划与视觉质检用强模型/多模态模型，常规检索走低成本模型），实测跨厂商自动容灾与视觉评审修复闭环。 |
| **中** | 多副本持久化 / 无状态文件版本句柄 | 将进程内 `file_version` 乐观并发句柄升级为共享存储或无状态摘要句柄，避免进程重启或多副本切换时触发版本失效。 |
| **中** | Web Studio 可观测与信任分级可视化 | 在工作区与管理台透出提示词缓存命中率、`token_usage_summary` 可视化、完整三级产物信任分级标识及验证器修复轨迹。 |
| **中** | 受治理交互会话控制面 | 定义有界会话租约、连续预算检查点、`ControlEpoch` 人类接管屏障、一次性 `ActionPermit`、分权观察/输入 RBAC 与原始媒体零落盘边界。 |
| **中** | 外部 Realtime Broker 与桌面沙箱参考接入 | 接入解耦的外部 **Realtime Session Broker**（先落地 WebSocket 再评估 WebRTC）与 **Desktop Control Sandbox** 适配器，具备本地立即急停与硬预算上限。 |
| **中** | 可选 Redis 防重放与流租约适配器 | 在内存、SQLite WAL 与 PostgreSQL 之外，为超高 QPS 网关提供可选 Redis 适配器。 |
| **中** | 独立分发包与版本演进 | 在下一契约周期将 `spec/contract/source_inputs` 打包进独立发布 wheel。 |
| **中** | 扩展受治理模块与第三方容器沙箱 | 按需扩展内置模块、为不可信第三方代码提供容器/微虚拟机强隔离，并在未来依赖锁集评估按需纳入 `websockets`/`wsproto`。 |

---

## 演进原则

- **先内核稳固，再生态扩展**：任何新增适配器或外部协议都不能削弱租户隔离、预算熔断、模块吊销与离线审计不变量。
- **核心保持极简**：Python 核心运行时与 Go Witness 长期保持零强制第三方依赖，外部组件严格收敛在适配器之后。
- **问题原地修复**：直接在既有模块与文档原地演进，不堆积版本号副本文件。
