# `oad_handling_binding_r36`（CT597 — B03/B13 OAD 本地处置与操作 Payload/Handling/DCD 绑定）

本包是 accepted r36 `B03`/`B13` 的第 31 个 `r36_canonical` 包，将最后 3 个旧 r34 模块（`oad_local_disposition`、`operation_payload_binding`、`projection_classification_binding`）升级至规范 r36 实现（原目录保留只读并转为 `r34_superseded_reference`，全仓 `r34_unique_pending_r36_upgrade` 归零）。

## 两个严格分离的组件

1. **`oad_disposition_store.py`**（`BP03 Authorization Authority` 独立 SQLite 存储 `OadLocalDispositionStore`）：
   - 支持 `register`、`restrict`（单调不可逆）、`supersede`（防自继、竞争后继、成环与限制洗白）；
   - 固化 5 项负向标志：`oad_issued=False`、`operation_authorized=False`、`caller_authenticated=False`、`audit_appended=False`、`outbox_delivered=False`。
2. **`content_binding.py`**（零 writer 纯内容关系绑定与校验器）：
   - 提供 `bind_operation_payload` 与 `bind_operation_with_handling_and_classification`；
   - 保持 B03 OAD、B13 Data Handling、B13 Data Classification 原 owner 分离，强制拒绝 `authorized` OAD 与 `denied`/`unresolved` DHD 的矛盾、同 `(owner, identity)` 多 revision 证据伪造独立性以及跨帧 `(owner, identity, revision)` 摘要分叉；
   - 固化 4 项负向标志：`permission_granted=False`、`currentness_proved=False`、`source_authenticated=False`、`reservation_consumed=False`。
