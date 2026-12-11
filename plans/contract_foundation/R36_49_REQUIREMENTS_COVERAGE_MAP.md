# r36 49 项新增架构要求（M1–M7 / P1–P7 / A1–A15 / S1–S20）契约覆盖映射与目标环境执行缺口

本总账由 [CT599](../CT599_R36_49_REQUIREMENTS_MAP_AND_AP00_PLANNING.md) 生成，依据 [R36_INPUT_DELTA.md](R36_INPUT_DELTA.md)（CT312 路由的 49 项 r36 新增架构要求）与 [R36_C6_C7_PREFLIGHT_BASELINE.md](R36_C6_C7_PREFLIGHT_BASELINE.md)（CT598 全 31 包 1,325/1,325 全绿实测基线），将全部 **49 项** 要求逐条映射到当前 `spec/contract/source_inputs/` 规范包的本地契约编码与单测位置，并显式标明距离真实目标环境关闭所需的运行时证据缺口。

> **成熟度声明**：本表所有 49 项要求的正式平台执行状态仍为 **`not_executed`**（与 `gate_preflight.py` 中 `r36_new_architecture_requirements_unexecuted:49` 保持严格一致）。下表「本地契约编码与单测覆盖」仅代表合成/本地 SQLite 契约级验证已通过，绝不替代目标环境的跨进程真实服务、真实认证源、真实持久化故障恢复与正式 Gate 验收。

## 1. Memory 六维与边界要求（`M1–M7`，7 项 — `memory_r36`，105/105 本地全绿）

| ID | 所属路由与核心语义 | 本地契约编码与单测覆盖（`spec/contract/source_inputs/`） | 正式状态 | 距离目标环境关闭的剩余证据缺口 |
|---|---|---|---|---|
| `M1` | B06 有界 record 提交/发布，原 source/privacy 不变 | `memory_r36/tests/test_memory.py`、`test_memory_tx.py` | `not_executed` | 真实独立 Context 服务进程持久化与跨进程 Outbox 投递 |
| `M2` | B06 同 payload 重试返回原 record/cut 及 publication，不生新权限 | `memory_r36/tests/test_memory_tx.py`、`test_memory_use.py` | `not_executed` | 真实网络断连/丢响应后重放验证 |
| `M3` | B06 变 payload/stale/竞争最多一 target successor | `memory_r36/tests/test_memory_tx.py`、`test_source_evidence_successor.py` | `not_executed` | 真实多写入并发竞争压测与崩溃恢复 |
| `M4` | B06 merge 仅写 target/disposition，不跨源写 | `memory_r36/tests/test_memory_tx.py`、`workspace_writer_r36/test_context_merge_store.py` | `not_executed` | 跨真实存储实例的物理写隔离证明 |
| `M5` | B04/B05/B06 拒 search/vector 替 record/cut/provenance | `memory_r36/tests/test_memory.py`、`test_memory_use.py` | `not_executed` | 真实索引/向量投影旁路对抗验证 |
| `M6` | B03/B13/B06 复用遇 revocation/unknown 阻新读/选择 | `memory_r36/tests/test_read_admission.py`、`test_read_admission_composition.py`、`test_evidence_revalidation.py` | `not_executed` | 真实 BP03/B13 实时撤销源联调验证 |
| `M7` | B01/B06 合法跨产品 import 新 identity/provenance，不 reparent | `memory_r36/tests/test_import_boundary.py` | `not_executed` | 真实多产品 Lineage 跨边界导入端到端验收 |

## 2. Provider 三事实与无环配置要求（`P1–P7`，7 项 — `provider_r36`，178/178 本地全绿）

| ID | 所属路由与核心语义 | 本地契约编码与单测覆盖（`spec/contract/source_inputs/`） | 正式状态 | 距离目标环境关闭的剩余证据缺口 |
|---|---|---|---|---|
| `P1` | B08 各自发行，source issuer/Lineage 保自身事实 | `provider_r36/tests/test_definition_issuance.py`、`test_projection_issuance.py`、`test_provider.py` | `not_executed` | 真实外部 Provider 源与独立 Lineage 服务隔离运行 |
| `P2` | B08 不从 claim/Digest/Adapter 取得 source trust/current | `provider_r36/tests/test_provider_source.py`、`test_source_trust_read.py`、`test_source_current_composition.py` | `not_executed` | 真实外部认证根与不可信 Adapter 对抗测试 |
| `P3` | B08 basis→binding→runtime 顺序，保 exact Ref 不授 activation | `provider_r36/tests/test_binding_prerequisites.py`、`test_binding_issuance.py`、`test_provider_configuration.py` | `not_executed` | 真实 BP02 生命周期服务按序部署验证 |
| `P4` | B08 拒 future 依赖 cycle/原位 role 变更/私有对象替 Ref | `provider_r36/tests/test_provider_configuration.py`、`test_binding_prerequisites.py` | `not_executed` | 真实配置变更流中的跨版本拒环测试 |
| `P5` | B08 拒 inert basis 收 active runtime 决定 | `provider_r36/tests/test_provider_configuration.py`、`test_provider_activation.py` | `not_executed` | 真实激活服务对 inert basis 的拒入验证 |
| `P6` | B07/B08/B09 原 basis/source/binding 受限或 unknown 阻新 use，保历史 | `provider_r36/tests/test_binding_use_check.py`、`test_provider_current.py`、`test_runtime_checkpoint_composition.py` | `not_executed` | 真实撤回/故障场景下在途对账与新用阻断 |
| `P7` | B03/B08/B09/B15 拒 binding/config-active 替授权/Lease/formal | `provider_r36/tests/test_provider_authorization.py`、`test_provider_dispatchability.py`、`test_binding_decision_store.py` | `not_executed` | 真实 Dispatch/Resource/BP03 跨服务边界防旁路验收 |

## 3. Approval-Use 与共同 Allocation Key 要求（`A1–A15`，15 项 — `approval_use_r36`，128/128 本地全绿）

| ID | 所属路由与核心语义 | 本地契约编码与单测覆盖（`spec/contract/source_inputs/`） | 正式状态 | 距离目标环境关闭的剩余证据缺口 |
|---|---|---|---|---|
| `A1` | B03 同 allocation 最后额度竞争最多一个 reservation | `approval_use_r36/tests/test_reservation_store.py`、`test_allocation.py` | `not_executed` | 多进程/多线程真实并发争抢最后 1 额度压测 |
| `A2` | B03 同 reservation/OAD/payload 重放不双 reserve/consume | `approval_use_r36/tests/test_reservation_store.py`、`test_consumption.py` | `not_executed` | 真实网络重试下幂等不双扣验证 |
| `A3` | B03 同 request/OAD 身份换 grant/actor/operation 冲突，不另路由 | `approval_use_r36/tests/test_reservation_store.py`、`test_consumption.py` | `not_executed` | 真实网关/服务端载荷篡改重放对抗 |
| `A4` | B03 authorized finite OAD/use 全成员同 commit | `approval_use_r36/tests/test_consumption.py`、`test_reservation_store.py` | `not_executed` | 真实持久化引擎崩溃恢复原子性验证 |
| `A5` | B03 precommit 任一 prepare 后 crash 无 partial 授权/use | `approval_use_r36/tests/test_reservation_store.py`、`shared_store_r36/test_sqlite_tx.py` | `not_executed` | 真实进程 `SIGKILL` 注入后库完整性验证 |
| `A6` | B03/B16 postcommit 丢 reply/publication 重放，use 仍 consumed | `approval_use_r36/tests/test_consumption.py`、`test_dispatch_preparation.py` | `not_executed` | 真实 Outbox 投递中断恢复验证 |
| `A7` | B03 denied/unresolved 后合法 release 只还 capacity 不还 grant 权 | `approval_use_r36/tests/test_release.py`、`test_nonpositive.py` | `not_executed` | 真实 BP03 容量回收与 grant 不可复活联调 |
| `A8` | B03 release/consume 序列竞争，consumed 永不 release | `approval_use_r36/tests/test_release.py`、`test_consumption.py` | `not_executed` | 真实并发 release vs consume 竞态压测 |
| `A9` | B04/B09/B15 dispatch 失败/timeout/cancel/unknown 不 undo use | `approval_use_r36/tests/test_dispatch_preparation.py`、`test_consumer.py` | `not_executed` | 真实执行器超时/失败后 use 不可逆验证 |
| `A10` | B03 及原 source 无 revocation ordering 证明不 commit authorized/use | `approval_use_r36/tests/test_restriction.py`、`test_successor.py` | `not_executed` | 真实上游撤回源不可达/乱序时 fail-closed 验证 |
| `A11` | B03 restore/新 allocation 缺 continuity 不得 reset use | `approval_use_r36/tests/test_allocation.py`、`test_reservation_store.py` | `not_executed` | 真实备份恢复/冷启空库防重置验证 |
| `A12` | B03 换 grant/新 request 不绕 grant bound/已消费 reservation | `approval_use_r36/tests/test_consumption.py`、`test_allocation.py` | `not_executed` | 真实多请求配额绕过对抗测试 |
| `A13` | B03 无 finite approval 仍同 OAD key/idempotency，不造 reservation | `approval_use_r36/tests/test_standalone.py` | `not_executed` | 真实无审批 OAD 路径联调验证 |
| `A14` | B03 拒 WorkOrder grant key/Approval-Control/shared host/Audit 代 use authority | `approval_use_r36/tests/test_allocation.py`、`test_consumer.py` | `not_executed` | 真实多组件隔离部署与角色越权拒止 |
| `A15` | 原治理/Approval-Control/B03 仅 grant 已绑定 allocation 可初始化，两空库不双用 | `approval_use_r36/tests/test_allocation.py`、`test_reservation_store.py` | `not_executed` | 真实双实例冷启动防脑裂初始化验证 |

## 4. Witness Scenario 精确不可变来源与使用要求（`S1–S20`，20 项 — `witness_scenario_r36`，140/140 本地全绿）

| ID | 所属路由与核心语义 | 本地契约编码与单测覆盖（`spec/contract/source_inputs/`） | 正式状态 | 距离目标环境关闭的剩余证据缺口 |
|---|---|---|---|---|
| `S1` | B19 精确注册 fact/claim/idempotency/publication，无 head/执行权 | `witness_scenario_r36/tests/test_registration.py`、`test_scenario.py` | `not_executed` | 真实 Witness 注册服务与 Outbox 持久化 |
| `S2` | B19/B20 两个 exact 版本各满足独立条件可并存 | `witness_scenario_r36/tests/test_registration.py`、`test_native.py` | `not_executed` | 真实双版本并发评估共存验证 |
| `S3` | B19 拒 revision 大小/path/latest 别名替 expected Ref | `witness_scenario_r36/tests/test_source.py`、`test_current_use.py` | `not_executed` | 真实客户端别名请求拦截验证 |
| `S4` | B19 同 version 身份不同 Digest 冲突 | `witness_scenario_r36/tests/test_registration.py`、`test_source.py` | `not_executed` | 真实跨进程防内容篡改冲突验证 |
| `S5` | B19 拒 Digest/revision 加入路由绕 logical key | `witness_scenario_r36/tests/test_registration.py` | `not_executed` | 真实路由层键空间隔离验证 |
| `S6` | B19 重试仅历史，变 payload 拒，均不 refresh permission | `witness_scenario_r36/tests/test_registration.py`、`test_current_use.py` | `not_executed` | 真实重试不续期权限端到端验证 |
| `S7` | B19/B16 恢复原 claim/request/publication，无 fresh authority | `witness_scenario_r36/tests/test_registration.py` | `not_executed` | 真实崩溃恢复与 Outbox 重建验证 |
| `S8` | B19 合法读/有效 window/完整 current 只准 bounded selection，不授 Gate/runtime | `witness_scenario_r36/tests/test_read_binding.py`、`test_current_use.py` | `not_executed` | 真实读链路与 Gate 边界分离验证 |
| `S9` | B19/B20 expired 阻新 positive，不将 required Kernel 免除 | `witness_scenario_r36/tests/test_current_use.py`、`contract_subject_r36/test_kernel_freeze_predecessors.py` | `not_executed` | 真实受控时钟过期后阻断评估验证 |
| `S10` | B19 及原 time/current 源 unknown 保持 unresolved | `witness_scenario_r36/tests/test_current_use.py`、`test_source.py` | `not_executed` | 真实时钟/源不可达故障注入验证 |
| `S11` | B03/B13/B19 原 Handling/OAD/source/policy 失效独立停披露/use | `witness_scenario_r36/tests/test_read_binding.py`、`oad_handling_binding_r36/test_oad_handling_binding.py` | `not_executed` | 真实多服务撤回联动阻断验证 |
| `S12` | B03/B13/B19 旧/expired 历史 comparison 只按独立历史读条件，不新 semantic use | `witness_scenario_r36/tests/test_current_use.py` | `not_executed` | 真实审计历史读与新执行分离验证 |
| `S13` | B03/B13 拒 Scenario Ref/metadata/service actor 内部读豁免 | `witness_scenario_r36/tests/test_read_binding.py` | `not_executed` | 真实内部服务账号零豁免对抗测试 |
| `S14` | B03/B13/B19 A/B 成功仅披露 OAD，Scenario 仍自己 ordinary 链 | `witness_scenario_r36/tests/test_read_binding.py`、`oad_handling_binding_r36/test_oad_handling_binding.py` | `not_executed` | 真实 A/B 通道与普通 Scenario 通道隔离验证 |
| `S15` | B19 不以 typed Ref/header/self-signature/接受 tuple/审查作 source 认证 | `witness_scenario_r36/tests/test_source.py`、`evidence_trust_r36/test_authenticated_inline.py` | `not_executed` | 真实独立信任根与伪造自签对抗验证 |
| `S16` | B04/B15/B19 保历史，in-flight/late 按原 stop/cleanup，不自动取消/restore | `witness_scenario_r36/tests/test_branch.py`、`resource_cleanup_r36/test_cleanup_store.py` | `not_executed` | 真实在途任务迟到回报与清理收敛验证 |
| `S17` | B03/B13/B19 新 Scenario/window 不复活独立受限 source/grant | `witness_scenario_r36/tests/test_current_use.py` | `not_executed` | 真实新版本 Scenario 不复活旧受限源验证 |
| `S18` | B19 不发 own-current/revoke；需此控制先新 Blueprint | `witness_scenario_r36/tests/test_registration.py`、`test_scenario.py` | `not_executed` | 真实 API 面确认无 Scenario own-revoke 端点 |
| `S19` | B19/B20 零 target/Scenario expired 不造 target、不免 Kernel | `witness_scenario_r36/tests/test_native.py`、`contract_subject_r36/test_kernel_freeze_decision_store.py` | `not_executed` | 真实零扩展 target 冻结前置评估验证 |
| `S20` | B19/B04/B15 拒 design/read 等待未来 execution/result/cleanup 的 phase cycle | `witness_scenario_r36/tests/test_branch.py`、`test_read_binding.py` | `not_executed` | 真实跨阶段无环执行顺序验收 |
