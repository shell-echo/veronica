# Veronica 独立预览服务与统一多格式预览编辑系统架构与运维指南

> [!IMPORTANT]
> **治理与成熟度诚实声明**：本系统实现依据 Veronica 现有架构蓝图（会话与工作单状态权威、厂商中立能力契约、Agent 授权与执行治理、会话级彻底擦除与隐私隔离、写入前内容安全扫描及可观测性与不可篡改审计追踪）推演的候选预览、多存储与在线编辑语义。正式上游 Blueprint 修订审批以及 `ContractArtifactGate`、`PlatformIntegrationGate` 与 `ProductionApproval` 门禁尚未执行；受控交互 HTML、原始 PDF 直读与外部存储跨源另存等高风险能力默认处于关闭（fail-closed）状态。

## 1. 架构权威分层与所有权边界

本系统严格遵循单向依赖与零核心外部依赖原则：

`Blueprint -> Contract -> Application -> Adapters / Dedicated Services -> Web Studio UI`

- **纯契约层**：
  - Python 契约：[preview_contract.py](../src/veronica/preview_contract.py)
  - TypeScript 契约：[contract.ts](../apps/web/lib/preview/contract.ts)
  - 严格分离五个正交维度：`PreviewSource`、`Representation`、`TransportKind`、`IsolationTier`、`EditCapability` 与 `AllowedActions`；未知枚举、冲突状态、弱 ETag、缺失授权及未知更高 `schema_version` 一律 fail-closed 拒绝。
- **应用编排层**：
  - 核心服务：[preview_service.py](../src/veronica/preview_service.py)
  - 统一 HTTP/ASGI 路由委托：[preview_http_router.py](../src/veronica/preview_http_router.py)
  - Veronica 独占来源解析、存储连接治理、策略裁决、授权判定、不可变快照、分块验证、写回协调、撤权与会话级加密擦除责任；浏览器仅获得受控同源相对路径与不透明标识符，严禁下发对象存储直链、桶凭据或宿主机绝对路径。
- **适配器与存储层**：
  - 策略与存储连接持久化：[storage_connection_store.py](../src/veronica/adapters/storage_connection_store.py)
  - 对象存储（S3/OSS/GCS/MinIO）与云文件系统（NFS/EFS/CFS/受管云盘）适配器：[storage_backends.py](../src/veronica/adapters/storage_backends.py)
  - 不可变分块验证与每会话代际可销毁加密存储：[preview_derived_store.py](../src/veronica/adapters/preview_derived_store.py)
- **统一前端预览编辑引擎与控制平面**：
  - 统一宿主：[PreviewHost.tsx](../apps/web/components/preview/PreviewHost.tsx)、专业查看器套件：[ProViewers.tsx](../apps/web/components/preview/ProViewers.tsx)、行业共识文件图标：[FileTypeIcon.tsx](../apps/web/components/preview/FileTypeIcon.tsx)
  - 原生无损 OOXML 结构化补丁引擎：[office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py)
  - 渲染器注册表（权限只收窄不放大）：[registry.ts](../apps/web/lib/preview/registry.ts)
  - 策略与连接管理界面：[PreviewPolicyCard.tsx](../apps/web/components/admin/PreviewPolicyCard.tsx)、[StorageConnectionsPanel.tsx](../apps/web/components/admin/StorageConnectionsPanel.tsx)

## 2. 三信任边界拓扑

```mermaid
flowchart LR
    Browser["Browser / Web Studio"] -->|"Same-Origin Session + CSRF"| BFF["Studio BFF (/api/tenant/*)"]
    Browser -.->|"Cross-Site HTTPS, Cookieless, MessageChannel v2"| Frame["Boundary 2: Cookieless Frame Site (/frame)"]
    BFF -->|"Sig v2 (binds Range / If-Range / If-Match / Idempotency)"| Control["Boundary 1: Veronica Control Plane & PreviewService"]
    Control -->|"SSRF-Pinned + Logical Secret"| ObjStore["Object Storage / Cloud FS"]
    Control -->|"Encrypted Per-Generation Chunks"| Derived["Derived & Chunk Store"]
    Control -->|"Sig v2 + Job/Digest Binding"| Worker["Boundary 3: Isolated Conversion Worker (No Egress)"]
```

1. **边界一（Veronica 控制面与存储适配器）**：负责全部身份校验、策略评估、SSRF 防护（禁用重定向、禁用代理、IP 固定防 DNS 重绑定、恒久阻断 IMDS 元数据地址）、逻辑密钥解析、原生条件写/原子锁写与会话级加密擦除。
2. **边界二（无状态独立 Cookieless Frame 站点）**：见 [preview-server.ts](../apps/web/scripts/preview-server.ts)。部署于独立可注册跨站 HTTPS 域名，仅暴露 `GET /frame` 与 `GET /healthz`，拒绝任意 Cookie / Authorization / Host 不匹配请求，通过一次性挑战 `MessageChannel` 挂载受控 HTML。
3. **边界三（独立隔离转换与媒体探测服务）**：见 [preview_worker_service.py](../src/veronica/preview_worker_service.py)。无外网、无凭据、只读根文件系统、独立进程组与资源限制，超时或取消时立即回收整个进程树；退出码 0 仅作观测，输出文件必须逐项校验魔数、尺寸、数量与清单归属。

## 3. 在线编辑、CAS 与失效刷新闭环

- **不可变交付物保护**：`delivery_revision` 永不原地修改，仅允许走正式交付权威流程签发新修订（`save_as_new_revision`）或另存副本（`save_as_copy`）。
- **乐观锁 CAS**：原地覆盖写回强制携带基线版本令牌（缺基线返回 `428`，版本不匹配返回 `409/412` 并保留前端未保存草稿供刷新对比或另存）；支持 `X-Veronica-Idempotency-Key` 幂等重试。
- **后端原子写**：
  - 对象存储严格使用原生条件写（S3/MinIO/OSS 用 `If-Match` / `If-None-Match: *`，GCS 用 `ifGenerationMatch`）；不支持条件写的后端自动关闭原地覆盖。
  - 云文件系统使用目录描述符 `O_NOFOLLOW` 防符号链接穿越 + 排他文件锁 + 同目录 `O_EXCL` 临时文件 + `fsync` + 原子 `os.replace` + 父目录 `fsync`。
- **保存后闭环**：写入前执行内容安全扫描复检；提交成功后立即失效旧描述符与派生缓存、吊销在途 Range 流租约、标记旧任务终态防迟到结果发布，并按需重建派生物。

## 4. 会话级加密擦除与分块校验

- 每个 `(tenant_id, scope_id, session_generation)` 持有独立加密密钥边界，严禁跨租户或跨会话去重，对外 `ETag` 与表示 ID 均为作用域内 HMAC 派生的不透明值。
- 大媒体与大文件以 256 KiB 不可变加密块存储，每次 Range 读仅加载对应分块并逐块校验认证标签与 SHA-256，防止篡改、短读或错序。
- 擦除会话立即递增代际（阻断一切新旧读写、缓存命中与迟到结果提交）、中止在途流、销毁代际密钥并记录可重试清理义务，清晰区分 `access_blocked`、`cleanup_pending` 与 `verified_erased`；启动或恢复时自动重放删除处置。

## 5. 三档运行与部署模式

| 模式 | 配置文件 | 适用场景 | 能力边界 |
| :--- | :--- | :--- | :--- |
| 本地最小模式 | [preview-minimal.yaml](../deploy/compose/preview-minimal.yaml) | 零重型依赖快速开发 | `VERONICA_PREVIEW_WORKER_MODE=minimal_local`；纯 Python 安全解析文本/代码/Markdown/JSON/YAML/CSV/TSV/HTML/SVG/图片/Office 表格与大纲；PDF/Office 光栅化与 ffprobe 显式标记受限能力 |
| 本地完整隔离模式 | [preview-isolated.yaml](../deploy/compose/preview-isolated.yaml) | 跨站 HTTPS + 隔离转换验收 | 独立可注册跨站 HTTPS Frame 站点（`PREVIEW_REQUIRE_HTTPS_STUDIO=1`）+ 无网内部转换容器（`VERONICA_PREVIEW_WORKER_MODE=remote_required`）+ MinIO S3 夹具 |
| 生产等价配置模板（待接入共享 PG 适配器） | [preview-production.yaml](../deploy/compose/preview-production.yaml) / [preview-stack.yaml](../deploy/k8s-preview/preview-stack.yaml) | 企业多副本与 Kubernetes 模板 | 强制 `VERONICA_PREVIEW_WORKER_MODE=remote_required`、`VERONICA_PREVIEW_USE_AESGCM=1`、`VERONICA_PREVIEW_REQUIRE_SHARED_PG=1` 与三边界独立 NetworkPolicy；交付物目录通过独立 `VERONICA_SHARED_DELIVERY_DIR` 与派生缓存目录隔离 |

> [!NOTE]
> **当前实现边界与验收诚实说明**：
> 1. **多副本共享存储**：支持通过可选 Apache-2.0 `asyncpg` 适配器（[preview_postgres_store.py](../src/veronica/adapters/preview_postgres_store.py)）接入共享 PostgreSQL，覆盖策略/连接治理、会话擦除代际与密钥、分块索引、任务状态、加密描述符、幂等对账与跨副本 Range 租约；未注入 `VERONICA_POSTGRES_DSN` 时开启 `VERONICA_PREVIEW_REQUIRE_SHARED_PG=1` 将主动 fail-closed 拒启。
> 2. **转换任务生命周期与主动取消**：支持同步与异步（`async: true`）转换模式；远程 Worker（[preview_worker_service.py](../src/veronica/preview_worker_service.py)）提供 Sig v2 鉴权的 `POST /internal/v1/jobs/<job_id>/cancel` 接口，在用户取消、保存覆盖失效或会话彻底擦除时主动回收子进程树。
> 3. **部署镜像与实时联调**：独立 Boundary-3 转换镜像定义于 [Dockerfile.preview-worker](../deploy/docker/Dockerfile.preview-worker)（内置 `libreoffice-nogui`、`poppler-utils`、`ffmpeg` 与 `fonts-noto-cjk` 中文字体，子进程受 `RLIMIT_AS=1536 MiB` / `RLIMIT_NOFILE=512` 约束，并对 Poppler 亚像素舍入溢出自动执行精确像素钳制以消除 16:9 幻灯片边缘白线；macOS 本地开发支持隔离 PDFKit 降级）；端到端多副本联调脚本见 [verify_preview_stack_live.py](../tests/integration/verify_preview_stack_live.py)。

## 6. 运维排障要点

1. **交互 HTML 自动降级为静态沙箱**：检查运行期 `VERONICA_ISOLATED_PREVIEW_ORIGIN`（经独立 BFF `GET /api/config` 动态下发，向后兼容 `NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN`）是否与 Studio 属于不同可注册站点（registrable site）且使用 HTTPS、目标站点 `STUDIO_ORIGIN` 与 `PREVIEW_REQUIRE_HTTPS_STUDIO` 配置是否正确、浏览器是否支持 `credentialless` iframe 以及租户策略中 `allow_interactive_html` 是否显式开启。
2. **保存后提示「已保存，预览暂不可用」**：原件写回已安全提交，可检查转换服务 `/healthz` 状态或策略中该格式的安全扫描规则与页数/体积上限。
3. **擦除后处于 `cleanup_pending`**：访问已在毫秒级彻底阻断，排查共享存储卷写权限后触发清理重试即可迁移至 `verified_erased`。
4. **启动或转换失败报错 `preview-remote-worker-misconfigured` / `preview-aesgcm-backend-unavailable` / `preview-shared-postgres-adapter-required`**：均为 fail-closed 安全护栏，说明当前部署开启了强隔离/加密/多副本要求但对应依赖或共享适配器尚未就绪，切勿回退至非隔离模式绕过。

## 七、三层架构下的任务与产物对外分享能力（用户 -- 租户业务层 -- 平台核心层 / `PreviewShareService`）

在独立预览服务底座之上，Veronica 提供企业级受控只读对外分享层：

1. **独立快照作用域与密钥隔离（`scope_id = share:<share_id>`）**：
   - 每次创建分享在 `PreviewShareService` 中固化选定的交付物、对话片段或受权存储对象为独立只读快照，绑定独立的加密擦除代际密钥与作用域不透明 ETag / 描述符标识。
   - 访客接口（`/v1/public/shares/<token>/...` 与 Node 26 独立 BFF `/api/share/[token]/[[...path]]`）绝不返回原始 `tenant_id`、`session_id`、`principal_id`、沙箱路径或底层对象存储直链，并强制禁用编辑（`edit_mode = none`、`save_modes = []`）。
2. **默认 fail-closed 策略与三档可见性**：
   - 租户/应用预览策略默认关闭对外分享（`allow_external_share = false`、`allow_public_link_share = false`、`allow_share_download = false`），需管理员在控制平面显式开启。
   - 支持三档可见性：`tenant_internal`（同租户已登录成员）、`invited_principals`（显式 `tenant_id:principal_id` 受邀名单）、`public_link`（256-bit 高熵只读链接 `vshr_...`，服务端仅落库 SHA-256 哈希，明文仅创建时返回一次）。
   - 支持可选访问密码（每分享独立盐值 PBKDF2-HMAC-SHA256 200,000 次迭代 + 5 次失败自动锁定，BFF 签发限定路径的 `HttpOnly` / `SameSite=Strict` 短期解锁 Cookie）、原子访问次数上限（`max_views`）与服务端脱敏任务对话摘要。
   - 公开与受邀访客路由统一返回 `404 share-not-found` 防枚举，并附加 `Referrer-Policy: no-referrer`、`X-Robots-Tag: noindex, nofollow` 与 `Cache-Control: no-store, private`。
3. **级联撤权与安全复核**：
   - 主动撤销、原会话彻底擦除或钉选的 `delivery_revision` 确认撤回时，立即阻断外部读取、终止在途 Range 租约并不可逆销毁分享专属代际密钥（级联失败持久化为可重试 `cleanup_pending` 义务并在启动恢复阶段重放）。
   - 租户临时暂停或管理员收紧/关闭分享策略时，立即阻断外部读取并终止在途 Range 租约（属于可逆治理拦截，不提前销毁未擦除租户的底层快照密钥，待恢复策略或租户状态后再按现行策略复核）。
   - 独立只读分享页（`/share/[token]`）直接复用统一 `<PreviewHost />` 与独立跨站 Frame 沙箱，支持多格式分页/表格/媒体流式拖动播放。
   - **治理边界说明**：分享契约（`preview_share_contract.py` 与 `shareContract.ts`）当前作为应用与适配器边界的受控候选能力运行在已批准预览底座之上，默认策略全关（fail-closed）；正式上游 Blueprint/Contract 提升仍按仓库治理流程单独推进。

## 八、Boundary-4 可插拔专业 Office 引擎与企业级全格式能力矩阵

为在不引入重型核心依赖的前提下提供企业级 DOCX / XLSX / PPTX / ODT / ODS / ODP 高保真渲染、原生动效放映、电子表格公式与所见即所得编辑，Veronica 在 `PreviewService` 之外增加**可插拔 Boundary-4 专业 Office 引擎层**（[office_engine_boundary.py](../src/veronica/adapters/office_engine_boundary.py)）：

1. **三类标准引擎适配器（租户/应用级可配）**：
   - **`collabora_wopi`（标准 MS-WOPI Host）**：完整实现 `CheckFileInfo`、`GetFile`、`LOCK`、`GET_LOCK`、`REFRESH_LOCK`、`UNLOCK`、`UNLOCK_AND_RELOCK`、`PutFile` 与 `PutRelativeFile`，通过 Veronica 签发的单文件短期 `voff_...` Token（数据库仅存 SHA-256 哈希）鉴权，直接兼容 **Collabora Online（MPL-2.0 开源许可，推荐企业自托管默认选项）** 与 Microsoft 365 WOPI。
   - **`onlyoffice`（ONLYOFFICE Docs，AGPL-3.0 / 商业许可）**：纯标准库 HS256 JWT 签名会话配置（`view` / `edit` / `present`）与受验签且强制同源防 SSRF 校验的 Callback 写回。
   - **`wps_weboffice`（启动契约只读原型）**：依托 `LogicalSecretRegistry` 零硬编码凭据治理生成标准 WPS 签名启动链接；在完整文件回调写回链路落地与验收前，显式限定为只读原型（`maturity: prototype_launch_only`）。
2. **可控降级与安全闭环**：
   - 支持 `fallback_to_raster`（降级至 Boundary-3 LibreOffice + Poppler 高清逐页图）、`fallback_to_minimal`（纯 Python 安全解析，PPTX 优先提取 OOXML `ctrTitle`/`title` 标题占位符与演讲者备注）与 `fail_closed`（引擎不可用即显式拒绝预览，前端同步禁止切换降级分页视图）。
   - **会话最小权限与下载防绕过**：`view` / `present` 只读会话强制持久化 `can_edit = 0` 且禁止 WOPI 锁/写；跨协议令牌严格拒绝；当策略禁止下载原件（`allow_download = false`）时，仅在配置可信引擎通道密钥（`VERONICA_OFFICE_ENGINE_TRUSTED_SECRET`）并完成服务端通道校验时允许引擎拉取原件，杜绝浏览器凭令牌直接提取原始文件。
   - **不可变交付与格式扫描边界**：`delivery_revision` 严禁原地修改（`PutFile` 返回 `405`），授权另存统一走 `PutRelativeFile` 签发新交付修订或受控副本；OOXML（`docx`/`pptx`/`xlsx`）与 ODF（`odt`/`odp`/`ods`）均具备纯标准库写入前全包内容安全扫描（阻断宏、脚本、事件监听器、加密归档、DDE/外链媒体、嵌入式对象、XXE 与未识别二进制成员）并支持开启在线编辑，而 `image`/`pdf`/`video`/`audio`/`binary` 始终保持严格只读；可变存储写回强制校验序列化 WOPI 锁代际 + 擦除代际栅栏 + 存储原生 CAS + 写入前全字节内容安全扫描 + 原子幂等预约。
   - **前端与出站强隔离**：ONLYOFFICE Docs SDK 严格隔离于不透明源沙箱 `iframe` 与源限定 CSP 内，绝不向 Studio 主文档注入远程脚本；所有引擎探测、发现与回调下载均执行 DNS 解析后全 IP 校验、IP 固定防重绑定与禁重定向。
   - **会话擦除级联吊销**：会话擦除、策略收紧或租户暂停/归档立即吊销全部 Office 会话 Token 与跨副本 WOPI 锁（SQLite WAL 与 PostgreSQL `preview_office_sessions` / `preview_wopi_locks` 双栈持久化）。
3. **统一 Office 编辑入口与 Veronica 原生极简视觉定制（`deploy/office/`）**：
   - 前端对 Office 套件（`docx` / `pptx` / `xlsx` / `odt` / `odp` / `ods`）仅保留**单一「预览 / 编辑 / 放映」统一切换入口**（不强制自动全屏，无独立「快捷编辑」拆分）。启用 Boundary-4 Collabora Online 时，挂载 `deploy/office/` 主题资产（`veronica-collabora-theme.css`、`veronica-collabora-branding.js`、`veronica-collabora-fonts.conf` 与深色补全图标 `dark-icons/`），去除第三方品牌与红/绿/橙旧色头，对齐 Veronica Zinc 中性设计令牌与简体中文 `Noto Sans SC` 字体映射，并通过版本化主题目录名实现静态资源强缓存失效控制。
   - **预览与编辑双模式原地深浅色同步**：切换 Studio 深浅色模式时通过源校验 `Veronica_SetTheme` PostMessage 在 Collabora 内部确定性切换主题，**零 iframe 重载**（完整保留未保存修改、撤销栈、活动工作表页签与滚动位置，并免疫历史 `localStorage` 偏好失步）；表格（`xlsx`/`ods`）在深色模式下自动切换为 `#141417` 深色网格画布、`#71717a` 清晰网格线与 `#18181b` 滚动条轨道，而文档与演示（`docx`/`odt`/`pptx`/`odp`）保持 WYSIWYG 纸张/幻灯片渲染并在外围绘制统一 16×16 棋盘格与四边对称页框；只读预览态自动隐藏闪烁文字光标，编辑态保持完整编辑体验与确定性保存/重连状态机（`officeSessionState.ts`）。
   - 在零外部依赖部署或仅允许另存的交付修订场景下，仍支持 Veronica 原生无损 OOXML 编辑视图（[office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py)），与 WOPI 共享源级写互斥锁并强制校验 `If-Match` / `expected_version_token` / `X-Veronica-Idempotency-Key` 与双重写入前内容安全扫描。
4. **统一前端全格式专业查看器与 16×16 网格画布（`PreviewHost` + `ProViewers` + `FileTypeIcon`）**：
   - 所有**居中内容 + 外围背景**类查看器（图片、SVG、PDF、视频、音频、Word/ODT 与 PPT/ODP）统一使用 16×16 棋盘格背景（浅色 `#f4f4f5` / 深色 `#09090b` 基底 + 柔光描边与投影），全站视觉体验高度一致。
   - **PDF 连续滚动阅读器**：采用类 Chrome 连续垂直滑动交互（`IntersectionObserver` 懒预载 + 顶栏实时页码联动与输入直达 + 可折叠缩略图/大纲抽屉 + `Ctrl/Cmd` 滚轮与双指捏合缩放 + 16×16 棋盘格画布 + 四边柔和描边投影）。
   - **PPTX / DOCX / ODP / ODT**：Collabora 原生高保真预览编辑（含 16×16 棋盘格与四边对称页/片框、只读隐藏光标与无重载主题切换），以及降级零闪烁分页缓存、PPTX 全屏放映与演讲者备注计时器。
   - **图片 / SVG**：统一采用 `ProImageViewer`（SVG 通过浏览器零脚本、零外链的 `image/svg+xml` Blob URL 渲染并支持自动沙箱回退），提供触控板/移动端双指捏合缩放、拖拽平移（带安全可视边界）、双击居中/缩放、90° 旋转、16×16 透明棋盘格、悬浮「居中复位」胶囊、全屏与键盘快捷键。
   - **音视频**：256 KiB 分块校验 + HTTP Range 断点拖动、0.5x–2x 倍速、静音/画中画、隔离 `ffprobe` 编解码与分辨率元数据展示，统一居中呈现于 16×16 棋盘格舞台之上。
   - **代码 / Markdown / JSON / YAML / CSV / TSV / HTML**：Monaco 自动换行与保存前逐行 Diff 对比、CAS 409/412 冲突对比保留草稿、Markdown 分栏预览/目录大纲与 Mermaid 流程图（支持暗/亮色同步与安全换行规范化）、JSON/YAML 交互式折叠树与路径搜索、CSV/TSV/XLSX 筛选排序与表格编辑、HTML 全屏演示模式；全站统一采用行业共识配色与符号的文件图标（`FileTypeIcon.tsx`）。
5. **当前大文件与超大文件容量边界（诚实声明）**：
   - **已落地流式主链路与窗口化渲染**：单文件流式摄入硬上限提升至 `4 GiB`（默认 `64 MiB`，默认 Worker 输入上限 `256 MiB`），通过 `put_chunked_stream`、`PinnedEgressHttpClient.request_stream`（校验长度一致性与拒绝冲突长度头）、自适应 `256 KiB / 1 MiB` 加密分块、分段密封索引（每 `256` 块一页；摄入时仅驻留密封页句柄列表而非原始数据）、大端整数高速 XOR 与有状态 `StreamingContentScanner`（覆盖大小写不敏感 `AKIA`/`Bearer` 与跨块无界 `BEGIN..PRIVATE KEY` / `<!DOCTYPE..SYSTEM` / `TargetMode..External`，确认的 `failed` 结论不被超时覆盖，未全量验证格式诚实返回 `unresolved`）。流式 Office 文件在进入预览/转换/编辑前复用 `inspect_zip_office_file` 执行有界中央目录与 XML 闭包检查。
   - **Worker 二进制窗口协议（`VPWG01`）**：新增 Sig v2 流式 `/internal/v1/probe`、`/internal/v1/convert-to-pdf`、TTL 有界且带后台回收、引用计数与代际/上传起点擦除栅栏的 `/internal/v1/stage`、`/internal/v1/render-window` 与会话擦除联动 `/internal/v1/scopes/purge`（严格校验唯一请求头、全链路磁盘预留与 `RLIMIT_FSIZE`、`X-Veronica-Stage-Id`、`policy_version`、`dpi`、输出摘要与 `VPWG01` 帧，若存在活跃渲染占用或删除失败则保持 `cleanup_pending` 待重试），配合两阶段 `derived_pages`（SQLite `BLOB` / PostgreSQL `BYTEA` 同步，PG 写/编辑失效/擦除路径统一以 `pg_advisory_xact_lock` 做跨副本栅栏保护；多副本 PG 实压仍待预发验证，强制 `VERONICA_SHARED_PREVIEW_DIR`）与仅锁映射表的 Singleflight 并发合并。窗口渲染严格受 `min(actual, policy.max_pages, 5000)` 限制。
   - **超大文本 / 日志 / JSON / CSV 切片与检索**：新增严格半开区间 `[start_byte, end_byte)` 的 `GET .../text-window`（`head`/`tail`/`window`，最小码点对齐窗口 `>= 4` 字节）、查询词不进 URL 日志的 `POST .../search`（跨预算重叠续扫、滚动保留最新 500 条命中、大小写敏感与 ASCII 折叠精确字节偏移）及有界流式 CSV/TSV reader（支持 CR/CRLF/LF 跨块边界精确对齐、EOF 空引号记录保留、字段溢出诚实标记、按 `next_offset` 推进防短页跳行与空页同偏移续扫，并在 `derived_cache` 内以作用域加密持久化记录检查点支撑 >16 MiB 深跳分页，随编辑先推版本后失效、随会话彻底擦除/撤权物理清零且不向公网响应暴露原始字节偏移）；超大 JSON（`> 2 MiB`）诚实降级为只读文本窗口（`structure_validated: false`，非 JSON 描述符省略该字段）。
   - **分层编辑与事务分片写回**：保留旧 HTTP `POST /sandbox/files` `44 KiB` 上限不动，新增跨 exec 事务分片原子写回 `write_workspace_file_chunked`（`BEGIN/WRITE/COMMIT/ABORT`、`dir_fd + O_NOFOLLOW`、inode 绑定、`expected_offset`、流式终验与异常清理）；默认策略 `max_edit_bytes` 为 `1 MiB`，租户策略可按需上调至 `4 MiB`（完整摄入的流式文本在 `<= 2 MiB` 时开放浏览器内联编辑，在 `2 MiB ～ 4 MiB` 且策略放行时通过 `GET .../edit-source` + `PUT .../edit` `Content-Type` 必签 `text/plain` / `6 MiB` JSON 兼容开放 API 编辑、浏览器保持只读窗口；下载与编辑门禁均独立校验源完整性而非内联窗口截断），内部 Delivery 暂存通道上限 `16 MiB`（同时修复 `sandbox_file_worker.py` 分页 `read` 重复全读放大）；Office 在线补丁上限通过统一交集收敛（`cloud_fs`/`object_storage` 受 `OfficePatchLimits` 约束，`delivery_revision` `16 MiB`，`sandbox_file` `4 MiB`）。
   - **受控分享与前端大文件体验**：本期对外分享统一采用独立 `stream_copy` 流式摄入（严格保留 `share:<share_id>` 密钥销毁与擦除边界及 `max_share_total_bytes` 配额）；前端提供 `LargeTextWindowViewer`、受页数/压缩字节/解码像素三重预算约束的连续滚动真 LRU 两阶段淘汰页缓存与 `> 24` 页 DOM 虚拟化、`ProMediaPlayer` 绑定 ETag 的 `HEAD` 版本漂移探测、ASGI 阻塞读并发断连租约回收以及 BFF `ReadableStream` 流式限体。高风险的 `enable_live_range_passthrough` 与 `allow_share_pinned_ref` 保持默认关闭（fail-closed），待后续上游不透明传输与引用擦除 ADR 审批后再独立演进。
   - **大文件首屏与热打开性能加速**：引入基于代际密钥 AEAD 密封的 `source_ingest_cache` 与 `source_epoch` 单调围栏（绑定源内容 SHA-256 与校验配置，杜绝仅凭 `stat` 误命中）、沙箱单次 `stat + digest + 64 KiB peek` 与有界滑窗并发分片读（遵守单次 exec 输出上限且在途内存严格有界）、冷加载单通道明文 Tee（消除入库后二次解密落盘，并纳入持久化 `pending_plaintext_cleanup` 会话擦除屏障），以及支持重授权与有界线程池的两阶段异步转码（HTTP `202` 轮询）。
   - **PPT 原生交互放映与专业引擎融合**：新增纯标准库 `preview_presentation_scene.py`（解析前执行 ZIP/ZIP64 EOCD 与中央目录线性预检、全包 `.rels` 阻断外链、解码后拒绝 DTD/ENTITY），提取真实幻灯片顺序、`p:transition`/`p159:morph` 转场、`p:timing` 点击步进动效、内部跳转热点与演讲者备注；前端提供 `NativeSlidePlayer` 原生影院放映（含激光笔与演讲者视图），工作区支持一键切换 Collabora/ONLYOFFICE `present` 专业放映，对外分享自动剥离演讲者备注与隐藏页且不暴露工作区 Office 会话。
   - **企业文档安全增强（动态水印 + 分享访问审计 + 加密批注）**：新增租户策略可控的按请求动态防泄密水印（绝不写入共享缓存，`Cache-Control: private, no-store`，强制模式锁定外层含水印容器全屏并禁用子 iframe/视频原生全屏绕过）；分享访问日志（`preview_share_access_logs`）记录验签访客 HMAC IP 哈希、四类窗口异常告警（突发访问、多端扩散、拒绝尖峰、批量下载）并在撤回/擦除后清零可识别明细、仅保留匿名聚合计数（`preview_share_erased_counters`）；新增 SQLite/PostgreSQL 18 双实现 `preview_annotations` 文档批注，正文与锚点使用会话代际密钥 AEAD 加密、严格按 `version_token` 隔离并强制 CAS（含删除 `428/409`），随会话擦除同步销毁。
6. **一键拉起可选 Office 引擎 Profile**：
   ```bash
   # 拉起本地隔离栈 + Collabora Online (MPL-2.0)
   docker compose -f deploy/compose/preview-isolated.yaml --profile collabora up -d
   # 或拉起 ONLYOFFICE Docs
   docker compose -f deploy/compose/preview-isolated.yaml --profile onlyoffice up -d
   ```
