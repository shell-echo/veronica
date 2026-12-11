# `lineage_commissioning_r36`（CT596 — B01 有限首次安装委任与服务账号映射）

本包是 accepted r36 `B01` 的第 30 个 `r36_canonical` 包，将旧 r31/r34 模块 `commissioning_mandate` 与 `service_account_mapping` 升级至规范 r36 本地 SQLite 权威存储（原目录保留只读并转为 `r34_superseded_reference`）。

## 三个严格独立的权威存储（各自独立 SQLite 文件）

1. **`LineageCommissioningStore`**（`B01 Lineage Authority`）：仅写有限首次安装中 `veronica_service_actor` 分支的治理 actor 阶段记录；强制 `staged → closed_for_handoff → handed_off`（或 `revoked`），`staged` 不得作普通消费，`handed_off` 后 commissioning-only 读凭据即失效。
2. **`Bp03CommissioningSeedStore`**（`BP03 Authorization Authority`）：与 Lineage 分库独立提交（绝不形成联合事务），仅写有限管理动作 policy 种子，绝不发行普通业务 OAD 或 CredentialGrant。
3. **`ServiceAccountMappingStore`**（`B01 Lineage Authority`，独立 SQLite 文件）：仅记录已单独选定的既有三元组映射（`BusinessApplication` / `ClientApplication` / `ClientApplicationServicePrincipal`）及精确外部选择器（禁止 `*`/`latest`/`current` 与控制字符），仅允许 `record → restrict` 单调缩减不可逆。

## 严格边界声明（Non-goals）

- 全部收据与 outbox publication 固化不可变负向标志：`tenant_or_principal_created=False`、`business_oad_issued=False`、`credential_grant_issued=False`、`reader_authenticated=False`、`live_root_provisioned=False`。
- 本包不执行真实根供给、外部认证或部署，不替代原 owner 的真实身份/策略供给。
