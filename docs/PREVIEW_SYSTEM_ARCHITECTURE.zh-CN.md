# Veronica 独立预览服务与原生 Office 套件架构指南

> [!IMPORTANT]
> **治理与成熟度说明**：本预览、多存储与在线编辑系统运行在 Veronica 应用层之上，遵循严格的默认拒绝（fail-closed）安全策略；交互式 HTML、原始 PDF 直读与外部存储跨源另存等高风险能力默认关闭，正式治理门禁保持诚实原型状态。

---

## 1. 分层架构与核心代码入口

本系统遵循单向依赖与零核心外部依赖原则：`Blueprint -> Contract -> Application -> Adapters / Dedicated Services -> Web Studio UI`。

| 层次 | 关键文件 | 核心职责 |
| :--- | :--- | :--- |
| **纯契约层** | [preview_contract.py](../src/veronica/preview_contract.py)、[contract.ts](../apps/web/lib/preview/contract.ts) | 定义来源、展示形态、传输方式、隔离级别与编辑能力；未知枚举、弱 ETag 或更高版本一律 fail-closed。 |
| **应用编排层** | [preview_service.py](../src/veronica/preview_service.py)、[preview_http_router.py](../src/veronica/preview_http_router.py) | 负责来源解析、权限裁决、不可变快照、分块验证、写回协调与会话擦除；浏览器仅见同源相对路径，不暴露桶凭据或宿主机路径。 |
| **存储与加密派生层** | [storage_connection_store.py](../src/veronica/adapters/storage_connection_store.py)、[storage_backends.py](../src/veronica/adapters/storage_backends.py)、[preview_derived_store.py](../src/veronica/adapters/preview_derived_store.py) | 接入 S3/OSS/GCS/MinIO 与云文件系统，并以每会话独立代际密钥加密缓存 256 KiB 分块。 |
| **前端查看器与 Office 引擎** | [PreviewHost.tsx](../apps/web/components/preview/PreviewHost.tsx)、[ProViewers.tsx](../apps/web/components/preview/ProViewers.tsx)、[FileTypeIcon.tsx](../apps/web/components/preview/FileTypeIcon.tsx)、[office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py) | 20 格式统一查看/编辑宿主、无损纯 Python OOXML 补丁引擎与 [PreviewPolicyCard.tsx](../apps/web/components/admin/PreviewPolicyCard.tsx) / [StorageConnectionsPanel.tsx](../apps/web/components/admin/StorageConnectionsPanel.tsx) 管理界面。 |

---

## 2. 三信任边界拓扑

```mermaid
flowchart LR
    Browser["Browser / Web Studio"] -->|"Same-Origin Session + CSRF"| BFF["Studio BFF (/api/tenant/*)"]
    Browser -.->|"Cross-Site HTTPS, Cookieless, MessageChannel v2"| Frame["Cookieless Frame Site (/frame)"]
    BFF -->|"Sig v2 (binds Range / If-Range / If-Match / Idempotency)"| Control["Veronica Control Plane & PreviewService"]
    Control -->|"SSRF-Pinned + Logical Secret"| ObjStore["Object Storage / Cloud FS"]
    Control -->|"Encrypted Per-Generation Chunks"| Derived["Derived & Chunk Store"]
    Control -->|"Sig v2 + Job/Digest Binding"| Worker["Isolated Conversion Worker (No Egress)"]
```

1. **边界一（Veronica 控制面与存储适配器）**：执行鉴权、策略判定、SSRF 防护（禁重定向、固定 IP 防 DNS 重绑定、阻断 IMDS）、逻辑密钥解析、原子条件写与会话加密擦除。
2. **边界二（无 Cookie 独立 Frame 站点）**：[preview-server.ts](../apps/web/scripts/preview-server.ts) 部署于独立跨站 HTTPS 域名，仅暴露 `GET /frame` 与 `GET /healthz`，拒绝任意 Cookie / Authorization 请求，通过一次性 `MessageChannel` 挂载受控 HTML。
3. **边界三（独立隔离转换 Worker）**：[preview_worker_service.py](../src/veronica/preview_worker_service.py) 无外网、无凭据、只读根文件系统，超时或取消时回收整棵进程树；对输出文件逐项复核魔数、尺寸与数量。

---

## 3. 在线编辑、乐观锁 CAS 与会话擦除

### 编辑与保存闭环
- **不可变交付物保护**：`delivery_revision` 永不原地修改，仅允许签发新修订（`save_as_new_revision`）或另存副本（`save_as_copy`）。
- **乐观锁与幂等**：原地写回强制基线版本校验（缺失返回 `428`，冲突返回 `409`/`412` 并保留前端草稿供对比），支持 `X-Veronica-Idempotency-Key` 幂等重试。
- **后端原子写**：对象存储使用原生条件写（`If-Match` / `ifGenerationMatch`），云文件系统使用 `O_NOFOLLOW` + 排他锁 + 同目录临时文件 + `fsync` + `os.replace`。
- **保存后失效**：写前复检内容安全，提交成功后立即失效旧缓存、吊销在途 Range 租约并重建派生物。

### 会话级加密擦除与分块校验
- 每个 `(tenant_id, scope_id, session_generation)` 持有独立加密密钥，严禁跨租户或跨会话去重。
- 大文件按 256 KiB 不可变加密块存储，每次 Range 读取逐块校验认证标签与 SHA-256。
- 擦除会话立即递增代际、中止在途流、销毁代际密钥，并清晰区分 `access_blocked`、`cleanup_pending`（启动自动重放清理）与 `verified_erased`。

---

## 4. 三档部署模式

| 模式 | 配置文件 | 适用场景 | 能力边界 |
| :--- | :--- | :--- | :--- |
| **本地最小模式** | [preview-minimal.yaml](../deploy/compose/preview-minimal.yaml) | 零重型依赖快速开发 | `VERONICA_PREVIEW_WORKER_MODE=minimal_local`；纯 Python 解析文本/代码/表格/大纲，PDF/Office 光栅化显式标记受限。 |
| **本地完整隔离模式** | [preview-isolated.yaml](../deploy/compose/preview-isolated.yaml) | 跨站 HTTPS + 隔离转换验收 | 跨站 HTTPS Frame 站点 + 无网转换容器（`remote_required`）+ MinIO S3 夹具。 |
| **生产等价模板** | [preview-production.yaml](../deploy/compose/preview-production.yaml) / [preview-stack.yaml](../deploy/k8s-preview/preview-stack.yaml) | 企业多副本与 Kubernetes | 强制 `remote_required`、`VERONICA_PREVIEW_USE_AESGCM=1`、`VERONICA_PREVIEW_REQUIRE_SHARED_PG=1` 与独立 NetworkPolicy。 |

> **多副本与远程 Worker 补充**：支持通过 [preview_postgres_store.py](../src/veronica/adapters/preview_postgres_store.py) 接入共享 PostgreSQL（未配 DSN 时开启强要求将 fail-closed 拒启）；远程 Worker（[Dockerfile.preview-worker](../deploy/docker/Dockerfile.preview-worker)）内置 LibreOffice、Poppler、ffmpeg 与中文字体，并支持 Sig v2 `POST /internal/v1/jobs/<job_id>/cancel` 主动取消。联调脚本见 [verify_preview_stack_live.py](../tests/integration/verify_preview_stack_live.py)。

---

## 5. 受控只读对外分享（`PreviewShareService`）

- **独立快照与密钥隔离（`scope_id = share:<share_id>`）**：每次创建分享固化选定内容为独立只读快照并绑定独立密钥；访客接口绝不暴露原始租户、会话、主体、沙箱路径或对象存储直链，强制禁用编辑。
- **默认关闭与三档可见性**：默认关闭对外分享与下载；管理员开启后支持 `tenant_internal`（同租户成员）、`invited_principals`（受邀名单）与 `public_link`（256-bit 只读链接，库内仅存 SHA-256 哈希）。
- **防爆破与防枚举**：支持访问密码（PBKDF2-HMAC-SHA256 20 万次迭代 + 5 次锁定）与访问上限（`max_views`）；非法或越权链接统一返回 `404` 并附加 `no-referrer` / `noindex` / `no-store`。
- **级联撤权**：主动撤销、原会话擦除或交付撤回时立即阻断访问并销毁分享密钥；租户暂停或收紧策略时实时阻断读取。

---

## 6. 可插拔专业 Office 引擎与统一查看器

### 三类 Office 引擎适配器（[office_engine_boundary.py](../src/veronica/adapters/office_engine_boundary.py)）
- **`collabora_wopi`（推荐自托管默认，MPL-2.0）**：标准 MS-WOPI 协议，通过单文件短期 `voff_...` Token（库内仅存哈希）直接接入 Collabora Online 或 Microsoft 365 WOPI。
- **`onlyoffice`（AGPL-3.0 / 商业）**：纯标准库 HS256 JWT 会话与防 SSRF 回调写回；SDK 隔离在沙箱 `iframe` 内。
- **`wps_weboffice`（只读启动原型）**：基于逻辑密钥生成标准启动链接，当前限定为只读原型（`prototype_launch_only`）。

### 安全编辑边界与主题定制（`deploy/office/`）
- **格式与安全扫描**：20 种格式中 15 种支持在线编辑（含 OOXML `docx`/`pptx`/`xlsx` 与 ODF `odt`/`odp`/`ods`，均经纯标准库全包安全扫描阻断宏/脚本/外链/XXE）；`image`/`pdf`/`video`/`audio`/`binary` 始终只读。
- **统一入口与零重载深浅色同步**：挂载 `deploy/office/` 极简 Zinc 主题与简体中文字体映射，切换深浅色通过源校验 `Veronica_SetTheme` PostMessage 原地生效（零 iframe 重载，保留未保存修改与撤销栈）；电子表格自动切换深色网格画布，文档/幻灯片保持 WYSIWYG 纸面。零依赖环境自动支持纯 Python 无损 OOXML 降级编辑（[office_ooxml_patch.py](../src/veronica/office_ooxml_patch.py)）。
- **统一专业查看器体验**：图片/SVG/PDF/音视频/Word/PPT 统一采用 16×16 棋盘格舞台与统一单色 `<FileTypeIcon>`；PDF 支持连续滚动与缩略图大纲；PPT 支持纯标准库原生影院放映器（`NativeSlidePlayer`，含演讲者视图与激光笔，对外分享自动剥离备注）；代码/Markdown/JSON/YAML/CSV 集成 Monaco Diff 与分栏预览。

一键拉起可选 Office 引擎：

```bash
# 本地隔离栈 + Collabora Online (MPL-2.0)
docker compose -f deploy/compose/preview-isolated.yaml --profile collabora up -d
# 或 ONLYOFFICE Docs
docker compose -f deploy/compose/preview-isolated.yaml --profile onlyoffice up -d
```

---

## 7. 大文件能力边界与企业防泄密增强

| 能力维度 | 当前上限与机制 |
| :--- | :--- |
| **流式摄入与热缓存** | 单文件流式摄入硬上限 `4 GiB`（默认 `64 MiB`，Worker 输入默认 `256 MiB`）；自适应 `256 KiB / 1 MiB` 加密分块 + AEAD 热打开缓存 + 有状态跨块安全扫描。 |
| **窗口化渲染（`VPWG01`）** | Sig v2 流式 `/probe`、`/convert-to-pdf`、`/stage`、`/render-window` 与擦除联动 `/scopes/purge`，窗口上限受 `min(actual, policy.max_pages, 5000)` 约束。 |
| **大文本 / CSV / JSON** | `GET .../text-window` 半开字节切片、`POST .../search`（查询词不进 URL 日志）与流式 CSV 加密检查点深跳分页；`> 2 MiB` JSON 自动降级只读文本窗口。 |
| **分层编辑与分片写回** | 策略默认 `max_edit_bytes = 1 MiB`（最高可配 `4 MiB`），通过事务分片 `write_workspace_file_chunked` 原子写回；浏览器内联编辑上限 `2 MiB`。 |
| **动态防泄密与审计** | 按请求签发动态水印（`no-store` 不进共享缓存，强制模式锁定外层全屏防绕过）；分享访问审计含异常检测并在擦除后仅留匿名聚合计数；加密文档批注按版本隔离并随会话同步擦除。 |
| **保守关闭项** | `enable_live_range_passthrough` 与 `allow_share_pinned_ref` 保持默认关闭（fail-closed），待后续正式评审后推进。 |

---

## 8. 常见运维排障

1. **交互 HTML 降级为静态沙箱**：核查运行期 `VERONICA_ISOLATED_PREVIEW_ORIGIN` 是否为不同跨站 HTTPS 源、`STUDIO_ORIGIN` 与 `PREVIEW_REQUIRE_HTTPS_STUDIO` 是否一致，以及租户策略 `allow_interactive_html` 是否开启。
2. **保存后提示「已保存，预览暂不可用」**：原件写回已安全提交，检查转换 Worker `/healthz` 状态或策略中该格式的安全扫描与体积/页数上限。
3. **擦除后停留在 `cleanup_pending`**：对外访问已在毫秒级阻断，排查共享存储卷写权限后触发清理重试即可迁移至 `verified_erased`。
4. **启动报错 `preview-remote-worker-misconfigured` / `preview-aesgcm-backend-unavailable` / `preview-shared-postgres-adapter-required`**：属于 fail-closed 护栏，表示当前配置强制要求对应隔离/加密/共享组件，请补齐依赖而不要降级绕过。
