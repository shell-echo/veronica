<p align="right"><a href="STATUS.md">English</a> · <a href="STATUS.zh-CN.md"><strong>简体中文</strong></a></p>

# 项目当前状态

本页汇总 Veronica 当前已验证的核心能力基线、CI 覆盖情况与后续工程规划，便于快速了解各子系统成熟度。

---

## 能力总览

| 领域 | 当前状态 | 核心摘要 |
| :--- | :--- | :--- |
| 核心运行时与多租户隔离 | 已就绪 | 纯 Python 3.14+ 标准库内核，实现 **用户 → 租户 → 平台** 三级隔离、RBAC、有界流式背压（`429`）与优雅停机排水 |
| ASGI 与 Ed25519 认证 | 已就绪 | 可选 Uvicorn/ASGI 托管、零停机轮换 Ed25519 与 `X-Veronica-Sig-Version: 2` 规范签名、防重放 Nonce 及纯标准库 ASGI WebSocket（网络 WS 协议包由外层提供） |
| 受治理 Agent 与内置工作台 | 已就绪 | 模型白名单、调用前原子预算预留与硬熔断、跨库崩溃对账、分叉树形会话与可验证擦除、推理过程严格隔离及零 CDN `/ui` 工作台 |
| 企业控制平面与 Web Studio 模板 | 已就绪 | 默认拒绝的 `/v1/platform/*` 控制平面（`build_openapi_schema()` 当前导出 190 个 OpenAPI 路径）+ 解耦的 Node 26 / Vite 8 四 SPA 套件（`studio`、`tenant-console`、`control-plane`、`public-surfaces`）与零依赖独立 BFF |
| 项目空间、可组合沙箱与工作台体验 | 已就绪 | 多租户 `/projects` 项目空间、极简冷启动可组合沙箱（`coding` + 按需 `office` 插件）、多会话并发 SSE、结构化决策卡片与 `⌘K` 命令面板 |
| 独立预览、原生 Office 套件与对外分享 | 已就绪 | 三边界 20 格式预览服务（15 种可编辑含 OOXML/ODF，5 种只读配问号说明）、主题化 Collabora Office 套件与纯 Python OOXML 降级、4 GiB 流式摄入、动态水印与受控对外分享 |
| OpenAI 网关与 MCP 宿主 | 已就绪 | 租户级 OpenAI Chat Completions、Responses API（同步/SSE/ASGI WS）、`/models`，以及 `2025-11-25`..`2024-11-05` MCP HTTP/`stdio` 工具宿主 |
| 受治理模块体系 | 已就绪 | 4 个纯标准库内置模块，覆盖 SHA-256 准入、依赖闭包、默认子进程隔离（`killpg` 回收）、即时 `403` 吊销与自描述清单 |
| 平台扩展底座与插件体系 | 已就绪（应用层原型；`CAP-01`/`02`/`03`/`08`/`10`/`13`/`14` 为 `partial`，`CAP-12` 为 `planned`） | 领域无关 `corePlugins`、按需官方插件包（`VITE_VERONICA_PLUGIN_PACKS`）、作用域隔离 Host SDK、服务端动作/HITL、CoW 流式画布、无脚本预览/二维码、外部技能、OTLP 遥测与 ZIP/媒体交接 |
| PostgreSQL 18 与多副本共享状态 | 已就绪 | 共享 PostgreSQL 18 后端覆盖 Agent、工作单、控制平面、项目空间、交付、预览、模块与 WAL 持久防重放 Nonce，通过真实双进程并发压测 |
| 容器与 Kubernetes 部署 | 已就绪 | 多目标非 root 只读 `Dockerfile`（`core`/`a2`/`a3`）、默认生产形态 `compose.yaml`（PostgreSQL + Ed25519）、`deploy/compose/` 叠加层、冻结 `deploy/k8s/` 与独立 `deploy/k8s-preview/` |
| Python / Go 跨语言离线审计 | 已就绪 | 零外部依赖 Go Witness（`tools/witness_go/`），内置 13 项离线校验与 Python 规范 JSON 逐字节对齐 |
| 治理签批归档 | 已归档 | 内核冻结签批记录、部署资格演练手册与生产批准记录已归档于 [plans/README.zh-CN.md](plans/README.zh-CN.md) |

---

## 重点子系统说明

### 企业控制平面与四 SPA Web 套件
- **平台控制平面（`/v1/platform/*`，SQLite 与 PostgreSQL 18 对等）**：
  - 租户生命周期管理（`active` / 冻结 `423` / 归档 `410`）以及带乐观锁（CAS）与防锁死保护的动态 RBAC。
  - 多模型 Provider 注册中心（仅存环境变量名、IMDS/SSRF 防护、无密钥本地 Ollama/vLLM 支持、`/models` 实时探测、跨副本被动熔断器与带审计复位）。
  - 可扩展模型定位（`text_chat`、`vision_understand`、`image_generation`、`judge_arbiter`、`video_generation`、`realtime_interactive` 及自定义定位）、含滑窗 P50/P95 遥测的模型供给目录、确定性自动路由规则（`model="auto"` / `task_tag`）、租户零密钥路由预演及零 PII 路由统计流水。
  - 令牌预算冻结/恢复与哈希链平台审计账本。
- **四 SPA Web 套件（`apps/web/`、`deploy/compose/studio.yaml`）**：
  - 与 **用户 → 租户 → 平台** 一一对齐的四套隔离 Vite 8 SPA（`spa/studio`、`spa/tenant-console`、`spa/control-plane`、`spa/public-surfaces`）+ 零第三方依赖独立 Node 26 BFF（`server/standalone/cli.ts`），经纯 JSON `ui-capabilities.manifest.json` 解耦。
  - 内置零 CDN **开发文档**（`/tenant/api-docs`、`/admin/api-docs` 及工作区按权限露出的快捷入口），默认展示 4 章定制开发指南，配合视角裁剪 `GET /api/dev/openapi` 与 `veronica.cli export-openapi`。
  - OIDC PKCE + 原生 JWKS 登录、RBAC `policy_version` 实时会话驱逐、4 层目录多语言、全站中性单色图标体系、跨 SPA 零闪烁切换、可复制 `templates/minimal-app/` 起步模板及 BFF HITL 门禁（可叠加后端一次性 `approval_token` 强制审批）。

### 项目空间、可组合沙箱与工作台体验
- **项目空间（`/projects`）**：SQLite 与 PostgreSQL 18 双实现，支持项目级指令、参考资料、默认技能配置、跨会话产物聚合与擦除墓碑。
- **可组合沙箱**：默认极简 `coding` 能力槽，按需动态挂载 `office` 插件（`deploy/sandbox/plugins/office/`，含 LibreOffice、Poppler、中文字体与 Python Office 栈）；内置 `O(n)` 线性 Shell 词法快败止损与上下文压缩关键状态保护。
- **工作台交互**：多会话并发 SSE 流式运行（自由切换不丢流）、结构化交互决策卡片、拖拽/粘贴上传、右侧视图持久化、首轮自动语义标题、置顶/归档/重命名、`⌘K` 全局命令面板与移动端抽屉布局。

### 独立预览、原生 Office 套件与受控对外分享
- **20 种全格式预览与编辑**：15 种可编辑格式（含 OOXML 与纯标准库预写安检的 ODF `odt`/`ods`/`odp`）+ 5 种只读格式（悬停问号说明原因），全站统一单色 `<FileTypeIcon>` 图标。
- **原生 Office 套件（`deploy/office/`）**：Veronica 极简 Zinc 主题包赋能 Collabora Online（`docx`/`xlsx`/`pptx`/`odt`/`ods`/`odp`），支持零重载原地深浅色同步、表格深色网格与文档 WYSIWYG 纸面分离、简体中文字体映射、确定性保存/重连状态机（`officeSessionState.ts`）以及零依赖纯 Python 无损 OOXML 降级编辑（`office_ooxml_patch.py`）。
- **大文件、防泄密与对外分享**：支持最高 `4 GiB` 流式加密摄入与热缓存、窗口化二进制渲染（`VPWG01`）、服务端大文本切片/检索与流式 CSV 分页、按请求签发的动态防泄密水印、加密文档批注，以及带访问审计与异常检测的受控只读分享（`/share/:token`）。

### 平台扩展底座（`CAP-01` – `CAP-14`）
- 详细能力台账、源码入口与验证范围见 [平台扩展底座能力台账](docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md) 与 [扩展开发 SDK 指南](docs/EXTENSION_SDK_GUIDE.zh-CN.md)。
- 可观测性链路与 Langfuse v4 接入详见 [OTLP 遥测与 Langfuse 集成指南](docs/OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md)。

---

## 测试与持续集成基线

- **Python 3.14 & 3.15**：核心契约与全量集成测试零强制外部依赖全通过。
- **可选运行栈与 PostgreSQL 18**：启用 `uvicorn`、`cryptography`、`httpx`、`asyncpg` 锁定轮子的 PostgreSQL 18 并发与可选依赖组合实现零跳过全通过。
- **Go 离线校验器**：Go 1.26+ 零外部依赖构建、`go vet`、单元测试与跨语言签名包复验全通过。
- **Web 多 SPA 与独立 BFF**：Node 26 + Vite 8 + pnpm 12 CI 验证 BFF 安全/Sig v2/OIDC/HITL/SPA 隔离单测、TypeScript 7 类型检查（含 `templates/minimal-app`）、多 SPA 生产构建（默认关闭与官方插件包）及真机 BFF ↔ Veronica SSE 端到端联调。

---

## 后续工程规划

1. **多后端防重放扩展**：在内存有界窗口、本地 SQLite WAL 与 WAL 持久 PostgreSQL 防重放之外，为超高吞吐网关按需追加 Redis `NonceStorePort` 适配器。
2. **第三方不可信模块强隔离**：内置模块运行于可信进程内或干净 `subprocess` 子进程；托管不可信第三方代码需在外层配置独立容器或微虚拟机隔离边界。
3. **独立分发包演进**：在后续契约周期中将 `spec/contract/source_inputs` 直接打包进独立发布 wheel。
4. **实时 Range 直通与引用计数分享**：`enable_live_range_passthrough` 与 `allow_share_pinned_ref` 保持显式关闭（fail-closed），待不透明传输与共享块擦除语义完成正式评审后再推进。
