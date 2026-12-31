<p align="right"><a href="EXTENSION_SDK_GUIDE.md">English</a> · <a href="EXTENSION_SDK_GUIDE.zh-CN.md"><strong>简体中文</strong></a></p>

# Veronica 扩展开发 SDK 指南

本实战手册说明如何基于 Veronica 平台扩展底座（[PLATFORM_EXTENSION_FOUNDATION.zh-CN.md](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)，`CAP-01`–`CAP-14`）开发薄而健壮的垂直业务插件、声明式技能与受治理模块。

**快速导航（按开发目标直达）**：

| 你要做什么？ | 对应章节 |
| :--- | :--- |
| 注册插件、替换内置技能或配置授权裁剪 | [1. 插件注册与授权裁剪（`CAP-01`）](#1-插件注册分层与-fail-closed-授权裁剪cap-01) |
| 开发右侧栏面板或全屏 `/ext/<slug>` 工作室 | [2. Host SDK 与全屏页面（`CAP-02`）](#2-作用域围栏-host-sdk-与全屏-extslugcap-02) |
| 持久化草稿（CAS 乐观锁）或接入服务端 HITL 审批 | [3. 会话文档与服务端审批协议（`CAP-03`）](#3-会话结构化文档与服务端动作--hitl-审批协议cap-03) |
| 实时流式渲染结构化 JSONL 画布 | [4. CoW 流式归约与焦点仲裁（`CAP-04`）](#4-结构化流式协议cow-归约器与右侧栏焦点仲裁cap-04) |
| 渲染无脚本 HTML/SVG 预览、放映舞台或本地二维码 | [5. 无脚本预览与放映/二维码套件（`CAP-05`）](#5-编译器级无脚本安全预览与通用画布组件库cap-05) |
| 新增后端 Python 受治理模块或外部声明式技能 | [6. 扩展模块与外部技能目录（`CAP-07`、`CAP-08`）](#6-自描述受治理扩展模块与外部受治理技能目录cap-07cap-08) |
| 导出多产物 ZIP 或手机端 PNG/JPEG 扫码交接 | [7. 交付对账、ZIP 导出与媒体交接（`CAP-06`、`CAP-11`、`CAP-14`）](#7-临时交付流模式受治理-zip-打包与隔离公开媒体交接cap-06cap-11cap-14) |
| 打包官方可选插件包 | [8. 官方插件包配套 README 规范](#8-官方插件包强制配套-readmemd-规范) |

> **治理与复用提示**：仓库零冲突升级布局见 [BUSINESS_DEVELOPMENT_GUIDE.md](BUSINESS_DEVELOPMENT_GUIDE.md)，提报底座缺口见 [PLATFORM_REQUIREMENT_INTAKE.zh-CN.md](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)，CAS / SoD / HITL / CoW 白话解释见 [TERMINOLOGY.zh-CN.md](TERMINOLOGY.zh-CN.md)。`CAP-01`–`CAP-14` 属于应用层内部原型能力（`prototype_only=true`、`production_approved=false`）。

---

## 1. 插件注册分层与 Fail-Closed 授权裁剪（`CAP-01`）

Veronica 将前端插件注册严格划分为三个边界：

| 注册平面 | 代码位置 | 职责说明 | 上游默认状态 |
| :--- | :--- | :--- | :--- |
| 核心插件（Core Plugins） | `apps/web/studio.config.ts`（`corePlugins`） | 严格领域无关的平台基础能力（`builtinGovernancePlugin`） | 始终启用 |
| 官方可选插件包（Official Optional Packs） | `apps/web/plugins/packs/{selection,catalog}.ts` | 通过编译期环境变量 `VITE_VERONICA_PLUGIN_PACKS` 按需开启的官方垂直插件包（兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`；逗号分隔白名单，遇到未知包名 fail-closed 报错） | 默认关闭（`''`） |
| 下游业务扩展（Downstream Extensions） | `apps/web/extensions/index.ts` 与 `policy.ts` | 下游团队私有插件、`/ext/<slug>` 定制页面、内置模板技能覆盖（`disabledStarterSkillIds`）与增量 HITL 审批策略 | 上游保持空桩 |

### 禁用或替换内置 Starter 技能

下游扩展无需修改 `apps/web/studio.config.ts`，即可隐藏或替换单个内置 Starter 技能（例如 `apps/web/plugins/starterTemplates.tsx` 中 `/deck` 对应的真实 ID 为 `skill.template.deck`）：

```ts
import { defineStudioExtension } from '@/plugins/registry';

export const studioExtension = defineStudioExtension({
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [/* 你的垂直业务 StudioPlugin */],
  pages: [/* 可选 /ext/<slug> ExtensionPageDefinition */],
});
```

### 集中式 Fail-Closed 权限裁剪

所有插件 UI 入口均统一经过 `resolveAuthorizedStudioCapabilities(...)`（[pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts)）裁决：

- 当 `policyStatus !== 'ready'`（`loading`、`error` 或策略为空），或者拉取到的策略作用域键与当前 `(tenantId, principalId, appId, authGen, catalogRefreshSeq)` 不一致时，**全部**插件技能、右侧面板、制品渲染器与结构化实时流均同步 fail-closed 关闭。
- 策略生效时（`policy.enforced === true`），按注册面精准执行过滤：
  - **技能（Skills）**：校验 `allowed_ui_skills` 白名单；若该技能归属的插件声明了 `structuredStreamLanguages` 或 `workspacePanels`，还须同时满足 `allowed_ui_extensions`。
  - **工作区面板（Workspace Panels）**：校验 RBAC 权限（`hasPermission(panel.permission)`），并在 `policy.enforced === true` 时同步校验所属插件位于 `allowed_ui_extensions`。
  - **工具/制品渲染器与结构化流语言**：严格按 `allowed_ui_extensions` 过滤。
- 编译期设置 `VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note` 仅控制是否将该官方包注册进目录（并写入 `dist/studio/ui-capabilities.manifest.json`），运行期可见性与执行权限仍由租户/应用授权策略和 RBAC 严格把关。

---

## 2. 作用域围栏 Host SDK 与全屏 `/ext/<slug>`（`CAP-02`）

工作区侧边栏面板（`WorkspaceInspectorPanel`）与制品渲染器（`ArtifactRenderer`）统一接收带作用域围栏的 `host?: StudioPluginHost`（[studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts)）：

```ts
export interface StudioPluginHost {
  view: StudioPluginView;
  actions: StudioPluginActions;
  workspace?: StudioWorkspaceClient;
}

export interface StudioPluginView {
  sessionId: string;
  activeBranchLeafId: string | null;
  isStreaming: boolean;
  streamMode: 'incremental' | 'buffered_fallback' | 'unknown';
  activeSkill: WorkspaceSkill | null;
  planSteps: readonly StudioPluginPlanStepView[];
  deliveries: readonly StudioPluginDeliveryView[];
  pendingDeliveries: readonly StudioPluginPendingDeliveryView[];
}

export interface StudioWorkspaceClient {
  listDocuments: () => Promise<readonly StudioDocumentView[]>;
  getDocument: (docId: string) => Promise<StudioDocumentView | null>;
  saveDocument: (docId: string, input: StudioDocumentSaveInput) => Promise<StudioDocumentSaveResult>;
}

export interface StudioPluginActions {
  prefillComposer: (text: string) => void;
  openInspectorTab: (tabId: string) => void;
  selectArtifact: (artifactId: string) => void;
  openExtensionPage: (slug: string, params?: Readonly<Record<string, string>>) => void;
  listActions?: () => Promise<readonly StudioActionView[]>;
  requestAction?: (input: StudioActionRequestInput) => Promise<StudioActionMutationResult>;
  cancelAction?: (actionId: string, reason?: string) => Promise<StudioActionMutationResult>;
}
```

### 安全与一致性不变量

- **DTO 边界级密钥与权责隔离**：传递给工作区面板与制品渲染器的 `StudioPluginHost` DTO **绝不**包含 `csrfToken`、`tenantId`、`approval_token`、原始 SSE 帧、未脱敏的 `toolCards`，也不暴露审批或消费方法（`approve` / `consume` 仅保留在受信任的 Studio 宿主与服务端路由中）。需注意，前端插件与 `/ext/<slug>` 扩展页仍运行在同一受信任应用代码包内（且 `/ext/<slug>` 为向后兼容仍会收到可能携带 `csrfToken` 的旧版 `sessionInfo`），因此 `StudioPluginHost` 与 `sessionSummary` 属于接口层最小暴露边界，而非面向不可信第三方代码的浏览器隔离沙箱。
- **快速切会话防串写保护（`scopeEpoch` 围栏）**：当用户在保活（`keepAlive`）面板发出的异步请求尚未返回时快速切换会话（例如 A → B → A），`createScopedStudioMutationClients(...)` 在请求发出前与返回后双重校验 `sessionId` 和单调递增的 `scopeEpoch`；过期写请求直接 fail-closed 返回 `{ ok: false, status: 409, error: 'session-switched-mid-flight' }`（读取返回空数组/`null`），彻底杜绝跨会话误写。
- **保活与非保活面板输入一致**：无论面板是否启用 `keepAlive`，输入均由 `buildPluginPanelRenderInput(...)` 统一组装，并绑定 `(tenantId, principalId, appId, sessionId, bindingRev, authGen, panelId)` 作用域。

### 示例：CAS 持久化草稿并发起受治理动作请求

```ts
async function saveAndRequestExport(host: StudioPluginHost, docId: string, nextPayload: Record<string, unknown>) {
  if (!host.workspace || !host.actions.requestAction) {
    return null;
  }

  // 1. 读取当前文档（首次创建版本 1 时 expectedRevision 为 0）
  const existing = await host.workspace.getDocument(docId);
  const expectedRevision = existing ? existing.revision : 0;

  // 2. 带显式幂等键与强 ETag（If-Match）的乐观锁 CAS 保存
  const saved = await host.workspace.saveDocument(docId, {
    documentType: 'deck.outline',
    expectedRevision,
    idempotencyKey: `save-${docId}-r${expectedRevision + 1}-${crypto.randomUUID().slice(0, 8)}`,
    expectedBranchLeafId: host.view.activeBranchLeafId,
    ifMatch: existing ? existing.etag : '"0"',
    payload: nextPayload,
  });
  if (!saved.ok) {
    // 若遇 HTTP 409 revision-conflict 或 412 document-if-match-failed，重新加载后再合并
    return null;
  }

  // 3. 发起服务端动作申请（真实审批与 token 消费位于插件边界之外）
  const requested = await host.actions.requestAction({
    actionType: 'export.deck_bundle',
    idempotencyKey: `act-export-${docId}-r${saved.document.revision}`,
    docId: saved.document.docId,
    expectedRevision: saved.document.revision,
    expectedBranchLeafId: host.view.activeBranchLeafId,
    requiresApproval: true,
    payload: { format: 'zip', revision: saved.document.revision },
  });
  if (!requested.ok) {
    return null;
  }

  // 在插件面板内直接展示返回的脱敏 StudioActionView（actionId、status、requiresApproval）；
  // approval_token 绝不会返回给插件。
  return requested.action;
}
```

> **当前界面状态说明**：Veronica 服务端已完整实现 `CAP-03` 审批生命周期（`GET .../approval-view`、`POST .../approve`、`POST .../consume`），但 Web Studio 目前**尚未**内置独立的服务端 `approval_token` 审批侧边栏标签页（从 BFF `X-Studio-Hitl-Approved: 1` 确认头向强制服务端 `action_approval` 的完整 UI 切换仍列为 `CAP-03` 后续待完成工作）。

### 全屏工作室页面（`/ext/<slug>`）

`ExtensionPageDefinition` 可配置 `layout: 'fullscreen-studio'` 启用满屏视口锁定（`StudioShell` `viewportLock`），省去默认外边距页头。扩展页面作为受信任应用模块运行，接收：

- `sessionSummary`（`StudioPageSessionSummary`）：已剔除 `csrfToken` 的身份投影（`authenticated`、`principalId`、`roles`、`tenantPermissions`、`platformPermissions`、`rbacEnabled`、`appId`），优先替代为向后兼容保留（且可能含 `csrfToken`）的旧版 `sessionInfo`。
- `searchParams`（`ExtensionPageSearchParams`）：只读查询参数（`sessionId`、`branchLeafId`、`artifactId`、`raw`），用于资源定位；页面内所有业务数据拉取仍必须在服务端重新鉴权。

---

## 3. 会话结构化文档与服务端动作 / HITL 审批协议（`CAP-03`）

`CAP-03` 在服务端提供带乐观锁 CAS 的会话级结构化 JSON 文档存储，以及带一次性 `approval_token` 签发、可选职责分离（SoD）与会话级彻底擦除墓碑的受治理动作协议（`src/veronica/session_actions.py`、`src/veronica/adapters/session_action_store.py`）。

### HTTP 接口清单（租户鉴权，Sig v2）

以下 10 条路由均位于 `/v1/tenants/{tenant_id}/agent/sessions/{session_id}/` 下：

| 方法与路径 | 用途 | 关键请求字段 / Header |
| :--- | :--- | :--- |
| `GET documents` | 列出当前会话持久化结构化文档 | — |
| `GET documents/{doc_id}` | 读取单个文档（`revision`、`etag`、`payload`、`payload_digest`） | — |
| `PUT documents/{doc_id}` | 乐观锁 CAS 写入/更新文档（带幂等保护） | Header `X-Veronica-Idempotency-Key`（或请求体 `idempotency_key`）、可选强 `If-Match`；请求体：`document_type`、`expected_revision`、`payload`、可选 `expected_branch_leaf_id` |
| `GET actions` | 列出当前会话受治理动作列表（永不返回明文 `approval_token`） | — |
| `POST actions` | 发起受治理动作（带幂等保护与可选文档/分支绑定） | Header `X-Veronica-Idempotency-Key`（或请求体 `idempotency_key`）；请求体：`action_type`、可选 `target_id`、`doc_id`、`expected_revision`、`expected_branch_leaf_id`、`requires_approval`、`enforce_sod`、`ttl_seconds`、`payload` |
| `GET actions/{action_id}/approval-view` | 面向 SoD 审批人的最小脱敏视图（隐藏原始敏感载荷） | 跨主体审批时须具备审批 RBAC 权限 |
| `POST actions/{action_id}/approve` | 批准处于 `awaiting_approval` 的动作并签发一次性 `approval_token` | 可选 `{ "reason": "..." }`；明文 `approval_token` **仅在此响应返回一次**（落盘仅存 SHA-256 哈希） |
| `POST actions/{action_id}/reject` | 拒绝处于 `awaiting_approval` 的动作 | 可选 `{ "reason": "..." }` |
| `POST actions/{action_id}/cancel` | 取消非终态动作并立即作废已签发令牌 | 可选 `{ "reason": "..." }` |
| `POST actions/{action_id}/consume` | 原子校验并单次消费 `approved` 动作 | 当 `requires_approval=true` 时提交 `{ "approval_token": "vact_..." }` |

### 动作状态机

```mermaid
stateDiagram-v2
    [*] --> awaiting_approval: POST /actions (requires_approval=true、enforce_sod=true 或敏感前缀)
    [*] --> approved: POST /actions (非敏感且 requires_approval=false 且 enforce_sod=false)
    awaiting_approval --> approved: POST /approve (签发一次性 approval_token)
    awaiting_approval --> rejected: POST /reject
    awaiting_approval --> cancelled: POST /cancel
    awaiting_approval --> expired: 超过 TTL 过期
    approved --> consumed: POST /consume 或 turn/handoff 的 action_approval
    consumed --> execution_failed: 认领后下游执行失败
    approved --> cancelled: POST /cancel (立即作废令牌)
    approved --> expired: 超过 TTL 过期
```

### 硬性约束、格式规范与安全不变量

- **标识符与 Header 正则**（`doc_id`、`document_type`、`action_type`、`target_id` 与 `idempotency_key` 均额外拒绝连续 `..`）：
  - `doc_id`：`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`
  - `document_type`：`^[a-z0-9][a-z0-9._-]{0,47}$`
  - `action_id`：`^act_[0-9a-f]{32}$`
  - `action_type`：`^[a-z0-9][a-z0-9._:-]{0,63}$`
  - `target_id`：`^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$`
  - `idempotency_key`：`^[A-Za-z0-9._:-]{8,128}$`（必须在 `X-Veronica-Idempotency-Key` 或请求体中提供；同时提供时必须完全一致）
  - 强 `If-Match`：`^"(?:0|[1-9][0-9]{0,18}|sha256:[0-9a-f]{64})"$`（拒绝弱 `W/` 标签）
  - `approval_token`：`^vact_[A-Za-z0-9_-]{32,96}$`
- **体积与配额上限**：
  - 文档 `payload` `<= 512 KiB`（规范 UTF-8）；动作 `payload` `<= 64 KiB`；JSON 最大嵌套深度 `24`；重复键及 `NaN`/`Infinity` 直接 fail-closed 拒绝。
  - 单会话硬上限：最多 `64` 个文档与 `256` 条动作（动作幂等键直接随动作表存储，受 `256` 条动作上限约束）。
  - 文档幂等记录保留策略（存储后端差异）：SQLite 会在单会话超出 `512` 条文档幂等记录时自动淘汰最旧记录；PostgreSQL 适配器当前插入时未执行对应的 `512` 条淘汰逻辑，请勿依赖跨后端一致的文档幂等淘汰行为。
  - 动作 TTL：`30`–`3600` 秒（默认 `900` 秒）。
- **敏感前缀与 SoD 服务端强制审批**：凡 `action_type` 以 `sensitive.`、`publish.`、`delete.`、`handoff.`、`external.`、`tool.`、`export.` 或 `turn.` 开头，或设置 `enforce_sod = true`，服务端均**无条件强制** `requires_approval = true`（进入 `awaiting_approval`），忽略调用方传入的 `requires_approval = false`。
- **职责分离（SoD）**：开启 `enforce_sod = true` 时，服务端要求已启用 RBAC（否则报 `action-sod-rbac-required`）并禁止申请人自批（报 `action-sod-violation`）；审批人通过 `GET .../approval-view` 查看脱敏摘要。
- **敏感轮次与外发交接强制审批及载荷绑定规则**：
  - 设置 `VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS`：
    - 当设为 `*` 时，**无条件要求每轮均携带审批**，即使当前有效工具集合为空也不例外。
    - 当设为逗号分隔的工具名列表时，只要该轮次的有效工具集合包含任一配置工具（在轮次执行前判定，不取决于模型后续是否实际调用该工具），即强制要求携带已审批的 `action_approval`。
  - 设置 `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL=1`，服务端将强制要求 `POST .../handoffs` 携带已审批的 `action_approval`。
  - 调用方在轮次或交接请求体中附带 `{ "action_approval": { "action_id": "act_<32-hex>", "approval_token": "vact_<token>" } }`。服务端会原子完成消费（`approved -> consumed`，仅在认领后下游执行失败时转为 `consumed -> execution_failed`），并强制执行精确绑定：
    - `turn.execute` 与 `handoff.create` 的 `target_id` 均必须匹配 `session_id`。
    - `turn.execute` 校验 `{ model, work_order_id, message_sha256, allowed_tools }` 的规范载荷摘要：其中 `model` 为自动路由后的 `resolved_model`、`work_order_id` 转为字符串（缺省为 `""`）、`message_sha256` 为技能展开后 `effective_user_message` 的 SHA-256（若启用自动路由或技能展开，可能与原始请求不同），`allowed_tools` 为去重排序后的有效工具列表。
    - `handoff.create` 校验 `{ revision_ids, title, plain_text, ttl_seconds }` 的规范载荷摘要：使用去除首尾空白后的 `revision_ids` 与 `title`（缺省为 `""`）、`plain_text`（缺省为 `""`）以及 `ttl_seconds`（缺省为 `900`）。
    - 始终核验 `app_id` 绑定；当创建动作时显式设置了 `expected_branch_leaf_id`，消费时还会核验分支绑定（`action-branch-binding-mismatch`）。
- **会话级彻底擦除**：执行会话擦除会同步清理全部文档、动作、幂等记录与令牌哈希并写入擦除墓碑；此后任何读写统一返回 `410 session-erased`。

### 常见错误码（`CAP-03`）

| HTTP 状态码 | 错误码 | 含义与处理建议 |
| :--- | :--- | :--- |
| `400` | `document-invalid-doc-id`、`document-invalid-type`、`action-invalid-type`、`idempotency-key-required`、`idempotency-key-header-body-mismatch`、`invalid-if-match-header`、`json-duplicate-key-rejected`、`json-max-depth-exceeded` | 请求参数、Header 或 JSON 结构不符合严格校验 |
| `403` | `action-approval-required`、`action-invalid-approval-token`、`action-owner-mismatch`、`action-sod-rbac-required`、`action-sod-violation` | 缺少有效审批、令牌无效/已作废、跨主体访问或违反 SoD 策略 |
| `404` | `action-not-found` | 当前 `(tenant_id, session_id)` 下不存在该动作 |
| `409` | `revision-conflict`、`branch-leaf-conflict`、`idempotency-key-payload-mismatch`、`action-already-consumed`、`action-expired`、`action-document-revision-drift`、`action-payload-digest-mismatch`、`session-document-limit-exceeded`、`session-action-limit-exceeded` | 乐观锁冲突、分支或文档版本漂移、动作已消费/过期，或超出单会话配额 |
| `410` | `session-erased` | 会话已完成彻底擦除，不可重试 |
| `412` | `document-if-match-failed` | 强 `If-Match` ETag 与当前文档版本或摘要不匹配 |

---

## 4. 结构化流式协议、CoW 归约器与右侧栏焦点仲裁（`CAP-04`）

实时增量文档画布（如图文排版、演示大纲、结构化卡片）应统一复用平台流式解析与写时复制（CoW）状态归约底座：

1. **声明结构化流语言**：在 `StudioPlugin.structuredStreamLanguages` 中声明语言标识（如 `structuredStreamLanguages: ['my-jsonl']`），配合同语言 `ArtifactRenderer`（`languages: ['my-jsonl']`）及可选的 `summarizeStructuredArtifact` / `renderInlineCard` 钩子，使 `MarkdownMessage` 渲染业务卡片时无需在核心工作区硬编码领域操作类型。
2. **直接消费 `liveSnapshot`**：在 `ArtifactRenderer` 中消费由工作区按 `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)` 自动隔离投递的 `LiveArtifactSnapshot`。
3. **调用 `reduceStructuredDocumentSnapshots(...)` 归约 NDJSON/JSONL**（[structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts)）：
   - 暴露标准状态：`status` 取值 `'idle' | 'streaming' | 'commit_received' | 'committed' | 'interrupted' | 'conflict' | 'invalid'`。
   - 严格区分**代码块闭合**与**已提交版本（committed revision）**：在 `requireCommitOp`（默认 `true`）模式下，若未收到合法终结 `{"op":"commit"}`、存在非整数 `expectedBlocks`/`expectedEntities`、数量不匹配、提交后篡改、重复提交或致命解析错误，**绝不**推进 `committed.revision`，始终保留上一个合法已提交快照。
   - 通过 `documentId` 隔离多文档流（`committedByDocumentId`），保证相同快照重放幂等，提供单次遍历 O(N) 的谱系作用域键（`computeStructuredDocumentScopeKey`），并在不削弱提交不变量的前提下暴露只读判定 `canExportCommitted` / `isCommittedDocumentExportable` 与 `onlyCommitCountMismatch` / `isOnlyCommitCountMismatch`。
4. **有界 `veronica-followup` 内部控制围栏清洗**（[followups.ts](../apps/web/lib/workspace/followups.ts)）：
   - `extractFollowUpsFromContent` 与 `stripFollowUpFences` 采用 O(n) CommonMark 逐行围栏状态机，确保独立 `veronica-followup` 控制块（无论合法、畸形或流式未闭合）绝不把原始控制 JSON 泄漏到聊天气泡或复制文本中，同时完整保留嵌套在外层代码块中的文档示例。
5. **右侧栏焦点仲裁**（[inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts)）：
   - 用户主动关闭右侧栏（`manual_close`）后保持尊重，直至用户再次显式打开（`manual_open`）或切换会话。
   - 活跃的结构化实时流优先于后台沙箱自动发现。

---

## 5. 编译器级无脚本安全预览与通用画布组件库（`CAP-05`）

### 编译器级无脚本预览校验与隔离框

面向确定性编译器产出的无脚本 HTML/SVG 片段：

- **`verifyCompiledScriptlessHtml(input, policy)`**（[compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts)）：执行确定性结构校验，覆盖 UTF-8 字节上限、标签平衡、最大 DOM 深度、显式标签/属性白名单、禁用注释/CDATA/PI/DOCTYPE、无引号/重复属性检查、URI/内联样式安全与按策略受控的 SMIL 属性。
- **`verifyCompiledFragmentInBrowserDom(input, policy)`**（[compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts)）：先运行 `verifyCompiledScriptlessHtml`，再使用浏览器原生 `DOMParser` 核验 `namespaceURI`（`xhtml` vs `svg`）与真实树深度；由 `CompilerOnlyScriptlessFrame` 自动触发。
- **`CompilerOnlyScriptlessFrame`**（[CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx)）：默认启用保守语义散文策略 `CONSERVATIVE_SCRIPTLESS_POLICY`；垂直业务插件须显式传入自身领域白名单策略（可附带 `validateElement` 钩子校验领域级 SMIL 约束）。校验通过后挂载至 `<iframe sandbox="" referrerPolicy="no-referrer">` 并施加严格 CSP（`default-src 'none'; script-src 'none'; connect-src 'none'`）。

> **安全边界提示**：编译器级无脚本 HTML/SVG 隔离沙箱仅适用于确定性编译器输出。切勿将任意不可信第三方 HTML 直接传入 `CompilerOnlyScriptlessFrame` 充当通用清洗器。

### 通用画布壳、演示放映舞台与本地二维码交接套件

- **`LiveCanvasShell`**、**`LiveCodeStreamPane`**、**`LiveStudioSplitPane`** 与 **`useStudioTransientState`**（[LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx)、[LiveCodeStreamPane.tsx](../apps/web/components/workspace/LiveCodeStreamPane.tsx)、[LiveStudioSplitPane.tsx](../apps/web/components/workspace/LiveStudioSplitPane.tsx)、[useStudioTransientState.ts](../apps/web/components/workspace/useStudioTransientState.ts)、[liveJsonlView.ts](../apps/web/lib/workspace/liveJsonlView.ts)）：可复用的工作室顶栏/告警/合规底栏壳、吸底 JSONL 与编译源码双视图面板、基于 `@container` 的响应式分屏工作台，以及按文档作用域重置的反馈状态与独立于谱系作用域键的单调异步导出守卫（`useAsyncExportGuard`）。
- **Unicode/中文 SVG 排版、静态 SVG 栅格化与纯 TS Store ZIP 打包**（[svgTextLayout.ts](../apps/web/lib/workspace/svgTextLayout.ts)、[staticSvgPolicy.ts](../apps/web/lib/workspace/staticSvgPolicy.ts)、[storeZip.ts](../apps/web/lib/workspace/storeZip.ts)、[svgRasterize.browser.ts](../apps/web/lib/workspace/svgRasterize.browser.ts)）：
  - `layoutSvgText` / `measureTextUnits` / `computeBadgeLayout`：零 DOM 依赖的 Unicode 字素安全、中文避头尾禁则断行与动态胶囊宽度计算引擎。
  - `prepareSafeSvgForRasterization` + `STRICT_STATIC_SVG_RASTER_POLICY`：不可放宽的静态 SVG 栅格化安全契约，在浏览器 XML `DOMParser` 复核与顺序离屏 `<canvas>` PNG 栅格化（`rasterizeScriptlessSvgToPngBlob`、`rasterizeScriptlessSvgBatchToPngs`）之前，fail-closed 拦截 XML DTD/PI/CDATA/注释、脚本、外来命名空间、外链引用及超限路径/像素预算。
  - `buildStoreZipBytes` / `sanitizeZipEntryName` / `crc32`：零依赖 PKZIP Store（方法 0）UTF-8 归档构建器，自动中和路径穿越与 Windows 保留设备名并覆盖整包归档字节上限（与服务端受治理 `CAP-14` ZIP 交付包严格区分）。
- **`PresentationStageChrome`**（[PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx)）：领域无关的演示放映舞台，适用于 PPT 幻灯片、故事板或分步交互画布：
  - Props（`PresentationStageChromeProps`）：`title`、`currentIndex`、`totalCount`、`currentStep?`、`totalSteps?`、`aspectRatio?`（默认 `16 / 9`）、`items?: readonly PresentationStageItemMeta[]`、`activeNotes?`、`publicProjection?`（对外投影时彻底剥离演讲者备注）、`locale?: 'zh' | 'en'`、`watermarkOverlay?`、`headerActions?`、`onSelectIndex`、`onStepForward?`、`onStepBackward?`、`onExit?`、`children`。
  - 内置快捷键：`F`（全屏）、`L`（激光笔）、`N`（演讲者备注抽屉，`publicProjection=true` 时禁用）、`G`（网格总览）以及方向键 / `Esc` 导航。
- **`qrSvg.ts` 与 `LocalQrHandoffModal`**（[qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts)、[LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx)）：
  - `encodeQrMatrix(text)`：零依赖纯 TypeScript ISO/IEC 18004 二维码编码器（Byte 模式、ECC-M 纠错、Versions 1–10，最高支持 213 字节 UTF-8）。
  - `renderQrSvgString(text, options?: { quietZone?: number; fgColor?: string; bgColor?: string; sizePx?: number })`：100% 本地生成矢量 `<svg>` 路径（**零**外部二维码图片服务调用）。
  - `isPrivateOrLocalHandoffHost(urlString)`：自动识别外部手机无法直连的本地/内网主机（`localhost`、`.local`、`.localhost`、`.internal`、RFC1918 IPv4、RFC6598 CGNAT、回环/ULA/链路本地及 IPv4 映射 IPv6）。
  - `LocalQrHandoffModal`（`LocalQrHandoffModalProps`：`open`、`title`、`handoffUrl`、`expiresAtUnixSec`、`status`、`locale?`、`busy?`、`onClose`、`onRevoke?`、`onConfirm?`、`onDownloadZipFallback?`）：内置 TTL 倒计时、四态进度（`ready | handoff_issued | launch_requested | user_confirmed` 及终态 `revoked | expired`——明确标注 `user_confirmed` 为调用方自报确认而非第三方平台回执）、一键撤销以及内网主机自动告警与受治理 ZIP 降级下载入口（`CAP-14`）。
- **`htmlCompileUtils.ts`**（[htmlCompileUtils.ts](../apps/web/lib/workspace/htmlCompileUtils.ts)）：提供 `escHtml`、`utf8ByteLength`、`buildSafeDownloadableHtmlDocument`（自动转义 `<title>`）、`copyDualMimeHtmlToClipboard`、`triggerTextFileDownload` 与 `triggerBinaryFileDownload`。复制剪贴板或导出文件前应先执行独立的最终产物校验。

```tsx
import { PresentationStageChrome } from '@/components/workspace/PresentationStageChrome';
import { LocalQrHandoffModal } from '@/components/workspace/LocalQrHandoffModal';

// 将业务幻灯片视图挂载到共享 16:9 舞台：
<PresentationStageChrome
  title="季度复盘演示"
  currentIndex={index}
  totalCount={slides.length}
  items={slides.map((s) => ({ id: s.id, title: s.title, notes: s.notes }))}
  publicProjection={isPublicShare}
  locale="zh"
  onSelectIndex={setIndex}
>
  <MySlideCanvas slide={slides[index]} />
</PresentationStageChrome>;

// 搭配零 CDN 本地二维码弹窗与 ZIP 兜底下载：
<LocalQrHandoffModal
  open={handoffOpen}
  title="手机端扫码交接"
  handoffUrl={handoffUrl}
  expiresAtUnixSec={expiresAt}
  status={handoffStatus}
  locale="zh"
  onClose={() => setHandoffOpen(false)}
  onRevoke={handleRevoke}
  onConfirm={handleUserConfirm}
  onDownloadZipFallback={handleDownloadZip}
/>;
```

---

## 6. 自描述受治理扩展模块与外部受治理技能目录（`CAP-07`、`CAP-08`）

### 自描述受治理扩展模块（`CAP-07`）

位于 `modules/<module_dir>/` 或 `VERONICA_EXTRA_MODULES_DIR` 下的受治理扩展模块可在 `manifest.json` 中声明 4 个可选自描述字段（同样受 `manifest_digest` 完整性封印）：

```json
{
  "format": "veronica-module-manifest-v1",
  "module_id": "my-governed-tool",
  "version": "0.1.0",
  "entrypoint": "module.py",
  "entrypoint_sha256": "sha256:<64-hex-sha256>",
  "dependency_ids": [],
  "prototype_only": true,
  "description": "Concise single-purpose description of what this module does.",
  "side_effect_level": "read_only",
  "annotations": {
    "title": "My Governed Tool",
    "readOnlyHint": true,
    "destructiveHint": false,
    "idempotentHint": true,
    "openWorldHint": false
  },
  "input_schema": {
    "type": "object",
    "properties": {
      "query": { "type": "string", "minLength": 1, "maxLength": 200 }
    },
    "required": ["query"],
    "additionalProperties": false
  },
  "manifest_digest": "sha256:<64-hex-sha256>"
}
```

**Fail-Closed 校验规则**：

- 清单文件 `<= 64 KiB`、严格 UTF-8、拒绝重复 JSON 键与非有限浮点数（`NaN`/`Infinity`）。
- `description`：非空字符串且 `<= 512` 字符，禁止 NUL 字节。
- `side_effect_level`：仅允许 `'read_only'`、`'bounded_write'`、`'external_side_effect'`。
- `annotations`：仅允许白名单内的 `title`（`<= 128` 字符）与严格布尔提示字段（`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint`）。
- `input_schema`：根节点必须为 `type: "object"`、规范 UTF-8 体积 `<= 16 KiB`、最大嵌套深度 `8`、最大节点数 `256`，仅接受白名单 JSON Schema 关键字（禁止 `$ref`、`$defs`、远程引用或任意扩展关键字）。
- 经校验的描述符会统一注入 MCP（`tools/list`，遵循各协议版本注解规则）、普通 Agent 工具循环、会话 Agent 轮次与流式会话轮次，且仅对已准入的 `active` 模块并经 RBAC 及租户/应用能力授权允许的调用方可见。

### 外部受治理声明式技能目录（`CAP-08`）

Veronica 内置 5 个声明式技能位于 `extensions/skills/`（`deep-research`、`frontend-design`、`data-analysis-viz`、`ppt-generation`、`document-export`）。如需在不改动内置目录的前提下挂载下游或垂直业务声明式技能，可配置外部技能目录（`src/veronica/external_skills.py`）：

1. **按需启用环境变量（必须同时提供独立信任锚）**：
   - `VERONICA_EXTRA_SKILLS_DIR`：外部技能目录根路径。
   - `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`：**必填**，`<VERONICA_EXTRA_SKILLS_DIR>/registry.json` 的精确 64 位小写十六进制 SHA-256 摘要。缺失或格式无效直接 fail-closed 报错 `external-skill-catalog-digest-required`；若加载时 `registry.json` 实际 SHA-256 与部署锚点不符，则报错 `untrusted-external-skill-registry`。
2. **目录结构与 `registry.json`（`veronica-external-skill-catalog-v1`）**：

```text
my-skills/
├── registry.json
└── ext.acme.slide-story/
    ├── manifest.json
    ├── SKILL.md
    └── template.md
```

```json
{
  "format": "veronica-external-skill-catalog-v1",
  "revoked_revisions": [],
  "skills": {
    "ext.acme.slide-story": {
      "version": "1.0.0",
      "description": "Draft a structured presentation narrative with verified outputs.",
      "requires": ["present_files", "sandbox_write_file"],
      "files": {
        "manifest.json": [320, "<64-hex-sha256-of-manifest>"],
        "SKILL.md": [1024, "<64-hex-sha256-of-skill-md>"],
        "template.md": [480, "<64-hex-sha256-of-template-md>"]
      }
    }
  }
}
```

3. **供应链与治理不变量**：
   - **强制命名空间隔离**：外部技能名必须匹配 `^ext\.[a-z0-9][a-z0-9_-]{1,23}\.[a-z0-9][a-z0-9_-]{1,31}$`，彻底杜绝遮蔽内置技能。
   - **必需文件与体积上限**：每个技能目录必须包含 `manifest.json`、`SKILL.md` 与 `template.md`；`registry.json <= 256 KiB`，单文件 `<= 1 MiB`，单目录最多 `128` 个外部技能。平台永不执行技能包中的任意代码。
   - **原子 `O_NOFOLLOW` + `dir_fd` 读取**：逐级路径组件使用 `O_NOFOLLOW | O_DIRECTORY` 校验，持有单一根目录 FD 读取 `registry.json` 及包内普通文件（`O_NONBLOCK` + 精确字节长度与 SHA-256 核验），拒绝符号链接、非普通文件与包文件摘要篡改（`external-skill-symlink-rejected`、`external-skill-non-regular-file`、`skill-digest-mismatch`）。
   - **显式授权白名单（兼容模式默认拒绝）**：即使在兼容模式下，外部技能也**绝不**自动放行，必须在租户/应用授权策略的 `allowed_skill_packages` 中显式列明。
   - **版本吊销与发布期漂移校验流程**：如需紧急吊销某个技能修订版，将其 64 位 `skill_revision` 摘要写入 `registry.json` 的 `revoked_revisions` 数组，重新计算 `registry.json` 的 SHA-256 并更新 `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`：
     - **发现阶段**：直接跳过 `revoked_revisions` 中的修订版，不对外暴露。
     - **激活阶段（`package`）**：遇到已吊销版本报 `external-skill-revision-revoked`，包文件摘要不符报 `skill-digest-mismatch`。
     - **发布阶段（`validate_set`）**：按激活时绑定的原 `catalog_digest` 重新加载目录（若磁盘上的 `registry.json` 内容已变化会首先触发 `untrusted-external-skill-registry`；目录/修订漂移或命中吊销列表则分别拒绝为 `external-skill-catalog-drift`、`external-skill-revision-drift` 或 `external-skill-revision-revoked`），并强制核验 `manifest.json` 声明的封闭输出集（多余文件报 `unexpected-skill-output`）。

---

## 7. 临时交付、流模式、受治理 ZIP 打包与隔离公开媒体交接（`CAP-06`、`CAP-11`、`CAP-14`）

### 临时交付对账（`CAP-06`）与流模式观测（`CAP-11`）

- **临时交付（`CAP-06`）**：轮次中的 `artifact_published` 与 `artifact_status_changed` SSE 事件驱动 `liveDeliveries.ts` 状态迁移（`published_pending -> awaiting_catalog -> confirmed | unavailable -> removed`），按 `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)` 与 `runId` 隔离，让面板实时呈现交付进展而不绕过 `artifacts.ts` `currentDeliveries()` 的权威目录核验。
- **流模式观测（`CAP-11`）**：`turn_start`、`turn_end` 与 `agent_end` 如实透传底层模型适配器上报的 `stream_mode`（`'incremental'`、`'buffered_fallback'` 或 `'unknown'`），按会话持久化并通过 `host.view.streamMode` 暴露给插件。

### 受治理多产物 ZIP 打包导出（`CAP-14`）

`POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip` 仅从当前活跃分支已核验的 `ArtifactDelivery` 修订版构建确定性 ZIP 包（`src/veronica/artifact_bundle.py`）：

```json
{
  "revision_ids": ["rev_01", "rev_02"],
  "bundle_name": "campaign-assets",
  "companion_text": "配套文案与发布核查备注。",
  "companion_filename": "README.md",
  "include_manifest": true
}
```

- **硬性上限与归档安全**：`1`–`32` 个修订版、单文件 `<= 16 MiB`、未压缩总量 `<= 32 MiB`、最终 ZIP 产物 `<= 36 MiB`；可选 `companion_text <= 64 KiB` 且 `companion_filename` 后缀白名单仅限 `.txt` / `.md` / `.json`。
- **路径与元数据净化**：彻底防范 zip-slip 路径穿越与控制字符，自动转义 Windows 保留设备名（包含多扩展名形式如 `CON.notes.txt` -> `file_CON.notes.txt`）；当 `include_manifest: true` 时写入 `manifest.json`（`format: "veronica-artifact-bundle-v1"`）并剥离内部租户、主体、会话及修订 ID。
- **错误码**：`400`（`artifact-bundle-invalid-*`、`artifact-bundle-duplicate-revision-id`、`artifact-bundle-unsupported-companion-suffix`、`artifact-bundle-reserved-companion-filename`）、`404`（`artifact-bundle-revision-unavailable:<rev>`）、`413`（`artifact-bundle-file-too-large`、`artifact-bundle-total-size-exceeded`、`artifact-bundle-output-too-large`、`artifact-bundle-companion-text-too-large`）、`429`（`artifact-bundle-busy`）。

### 隔离公开媒体交接（`CAP-14`）

面向移动端跨设备转存已核验 PNG/JPEG 图像及可选纯文本（配合 `LocalQrHandoffModal` 使用），全程受外发治理策略约束（`src/veronica/media_handoff.py`、`src/veronica/handoff_http_router.py`）：

| 平面 | 方法与路径 | 鉴权与 Header | 职责 |
| :--- | :--- | :--- | :--- |
| 租户接口 | `GET /v1/tenants/{tid}/agent/sessions/{sid}/handoffs` | 租户 Sig v2 + RBAC | 列出当前会话活跃与历史交接记录 |
| 租户接口 | `POST /v1/tenants/{tid}/agent/sessions/{sid}/handoffs` | 租户 Sig v2 + RBAC（当 `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL=1` 时强制校验 `action_approval`） | 创建交接（`revision_ids` 1–18 项，可选 `title <= 160`、`plain_text <= 16384`、`ttl_seconds` 60–1800） |
| 租户接口 | `POST /v1/tenants/{tid}/agent/sessions/{sid}/handoffs/{handoff_id}/revoke` | 租户 Sig v2 + RBAC | 立即撤销交接并作废所有已签发媒体能力令牌 |
| 租户接口 | `POST /v1/tenants/{tid}/agent/sessions/{sid}/handoffs/{handoff_id}/confirm` | 租户 Sig v2 + RBAC | 记录调用方自报完成（`user_confirmed`，非第三方平台证明） |
| 公开后端 | `GET /v1/public/handoff/{token}` | BFF Sig v2 + `X-Veronica-Handoff-Access: public` | 读取脱敏公开元数据（不含租户/会话/主体/修订 ID） |
| 公开后端 | `POST /v1/public/handoff/{token}/prepare` | BFF Sig v2 + `X-Veronica-Handoff-Access: public` | 签发受父级 TTL 与预算约束的短生命周期单槽位媒体能力令牌（`<= 300s`） |
| 公开后端 | `GET\|HEAD /v1/public/handoff/media/{cap}/{filename}` | BFF Sig v2 + `X-Veronica-Handoff-Access: public`（支持单段 `Range`） | 流式传输经魔数校验的 PNG/JPEG 字节（`200`/`206`/`416`，`HEAD` 不扣减次数，`Cross-Origin-Resource-Policy: cross-origin`） |
| Web Studio BFF 与落地页 | `/api/handoff/[token]`、`/api/handoff/[token]/prepare`、`/api/handoff/media/[cap]/[filename]`、`/p/[token]` | 公开只读令牌链接；`/p/:path*` 独立安全响应头 | 移动端转存落地页，强制 `Referrer-Policy: no-referrer`、`Cache-Control: no-store, private`、`X-Robots-Tag: noindex, nofollow` |

**强制 `TenantPreviewPolicy` 策略门禁（默认关闭）**：
- **创建与公开访问阶段实时复核**（在创建、元数据读取、`prepare` 与媒体拉取全阶段实时复核）：
  - 租户处于活跃生命周期（冻结/归档返回 `403 handoff-tenant-inactive`）
  - 允许对外分享（`handoff-policy-external-share-disabled`）
  - 允许公开链接（`handoff-policy-public-link-disabled`）
  - 允许下载（`handoff-policy-download-disabled`）
  - 允许图像预览与图像下载（`handoff-policy-image-preview-disabled`、`handoff-policy-image-download-disabled`）
  - 未被强制水印策略禁止原始导出（`handoff-policy-watermark-blocks-raw-export`）
  - `TenantPreviewPolicy` 实时单文件与总大小上限（超限返回 `403 handoff-policy-file-size-exceeded` 或 `403 handoff-policy-total-size-exceeded`）
- **创建期 TTL 上限校验**：创建时校验请求的 `ttl_seconds` 不超过策略上限（`handoff-ttl-exceeds-policy-limit`）。后续若调低租户策略 TTL 上限，不会追溯缩短已签发交接的有效期（如需提前终止请显式调用 `POST .../revoke`）。

**硬性预算与媒体校验**：
- 允许格式：**仅限 PNG 与 JPEG**，严格校验文件魔数（`415 handoff-unsupported-media-type`、`422 handoff-media-magic-mismatch`）。
- 体积与频次预算：`1`–`18` 个槽位、单槽 `<= 16 MiB`、源文件总量 `<= 64 MiB`、总外发流量 `<= 128 MiB`（`429 handoff-egress-budget-exhausted`）、单槽最多 `12` 次 GET 拉取（`429 handoff-slot-fetch-budget-exhausted`）、单交接最多 `5` 次 `prepare`（`429 handoff-prepare-budget-exhausted`）、TTL `60`–`1800s`（默认 `900s`）、媒体能力令牌 TTL `<= 300s`。
- 共享并发配额与擦除屏障：单节点运行时与 `PreviewShareService` 原子共享 `32` 个活跃对外分享/交接并发上限（`403 handoff-active-quota-exceeded`）。会话擦除后会立即禁止访问该会话关联的全部交接与媒体令牌——记录已从存储中清理时返回 `404`（`handoff-not-found` / `handoff-media-not-found`），命中实时会话擦除屏障校验时返回 `410`（`handoff-session-erased`）。

---

## 8. 官方插件包强制配套 `README.md` 规范

凡位于 `apps/web/plugins/<pack>/` 下（并注册于 `apps/web/plugins/packs/catalog.ts`）的官方可选插件包，**必须**附带面向人类读者的 `README.md`（建议配双语 `README.zh-CN.md`），并至少包含：

1. **包与插件身份及启用方式**：包 ID、技能/面板/渲染器 ID、编译期 `VITE_VERONICA_PLUGIN_PACKS` 启用参数（兼容旧变量 `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS`）及运行期 RBAC / `capabilityUiPolicy` 门禁。
2. **复用的平台底座能力**：显式列出所消费的 `CAP-*` 能力编号，证明未在插件内重复实现底层基础设施。
3. **目录结构与协议说明**：文件职责表、结构化流 / AST 协议概要及领域安全不变量。
4. **验证命令与诚实边界**：可重复执行的自动化单测/构建命令及人工验收范围。

标准范例见 [apps/web/plugins/wechat/README.zh-CN.md](../apps/web/plugins/wechat/README.zh-CN.md)（[English](../apps/web/plugins/wechat/README.md)）与 [apps/web/plugins/xiaohongshu/README.zh-CN.md](../apps/web/plugins/xiaohongshu/README.zh-CN.md)（[English](../apps/web/plugins/xiaohongshu/README.md)）。CI 门禁 [test_platform_foundation_sync.py](../tests/integration/test_platform_foundation_sync.py) 会自动校验配套 README 存在性、章节结构、相对链接完整性与文档整洁规范。
