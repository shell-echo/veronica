# BP03R2 Data、Conversation、Memory 与 deletion governance

## 状态

`planned`。等待 BP03R1 accepted 后重新执行 readiness reconciliation；当前无 writer。

## 目标

定义跨 authoritative state、Audit、RuntimeRecording、Workspace、Conversation/History、Memory、Artifact、
Object、Cache、index、queue、backup 和 telemetry projection 的 data classification、visibility、consent、
sharing/revocation、retention/deletion 与最小导出治理，不反向定义 BP01 execution/context semantics。

## 适用权威输入

- 根 `AGENTS.md`、`STATUS.md`、[计划索引](README.md)、本计划及未来 accepted BP03R1 successor。
- r16 BP01 Conversation/Memory/source-cut/provenance 与 BP00 information-layer separation。
- BP02 exact Artifact/Skill content lineage；BP03R3 和 BP04 只作为 downstream consumers。

## Scope

- 定义 open/extensible data classification 与 handling decision；`full`、`redacted`、`digest-only`、
  `metadata-only`、`forbidden` 仅作为待比较候选，不预造永久封闭枚举。
- 定义同 Tenant 跨 Principal Conversation/History read/append/branch/share/revoke predicates，以及 Memory
  consent、cross-session retrieval authorization、cross-scope isolation、export 和 audit。
- 分离必须保留的 identity/Decision/Revision/Digest/最小审计元数据与可删除/密钥销毁的 payload/blob/
  sensitive fields；覆盖主存储、Object、Cache、index、queue、backup、derived copies 和恢复后再删除。
- 定义 telemetry/export 的 redaction/no-export directed decision；exporter/backend 不能自行决定或反向写事实。

## Non-goals

- 不拥有 BP01 Conversation/Memory execution/context、BP02 content lifecycle、BP03R3 threat predicates 或
  BP04 deletion/export reliability；不选择存储、KMS、DLP 或 telemetry backend，不创建实现。

## 所有权边界

本计划与 `plans/README.md`、`STATUS.md` 是未来 readiness ProjectControl 范围；Blueprint exact paths 必须在
BP03R1 accepted 后另行冻结并授权。其他路径只读。

## 验证与审查

- 覆盖 cross-ClientApplication/Tenant/Principal、share/revoke race、source-cut drift、consent withdrawal、
  retention expiry、partial deletion、backup restore、projection resurrection、secret leakage 和 no-export bypass。
- exact candidates 需未参与修改者 security/privacy review；非零 finding fail closed。

## 停止条件

- 上游未 accepted/漂移，或必须反向定义 BP01 object/action semantics、删除全部 immutable causal facts、
  永久保留全部 payload，或让 projection/exporter 成为 authorization/data authority。

## Rollback

提交前只撤销获准 allowlist；提交后使用新 Commit，已被下游消费时先索引 rollback/successor。

## 偏差

- 从原 BP03 拆出，以隔离 privacy/deletion authority 与 operation authorization、usage 和 content threat decisions。

## 剩余风险

- 法规/区域/客户策略可能要求附加 profile；unknown mapping 必须 fail closed。
- 物理删除、备份恢复和密钥销毁的可证明性仍需 Contract 与 BP04 failure/reconciliation semantics。
