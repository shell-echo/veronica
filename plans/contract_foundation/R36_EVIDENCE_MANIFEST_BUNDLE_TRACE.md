# r36 EvidenceManifest 与 EvidenceBundle 原子追溯

表中直接来源和阶段来自 BP05 原表。行号以 [member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md) 为准。
参见 [计划](../CT487_R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md)、[来源](traceability/r36_bp05_remaining_sources.csv)、
[工作](traceability/r36_bp05_remaining_work.csv)、[处置](traceability/r36_bp05_remaining_disposition.csv) 和 [信任追溯](R36_EVIDENCE_TRUST_ATOMIC_TRACE.md)。

| 原父 | 工作 | 阶段 | 直接来源 / 行 | 精确比较与拒绝 |
|---|---|---|---|---|
| O-05-0533 | B5-W0486 | evidence | M11-U0082 · 283 | 条目指向精确证据标识。错误标识即使字节相同仍不能占据所选条目。 |
| O-05-0534 | B5-W0487 | evidence | M11-U0082 · 283 | 条目绑定精确 revision。替换版本须由本次选定清单明确引用。 |
| O-05-0535 | B5-W0488 | evidence | M11-U0082 · 283、287–288 | 按所选类型核内容与 Digest。内容变化或摘要不符阻断。 |
| O-05-0536 | B5-W0489 | evidence | M11-U0082 · 283、291–292 | 比对成员自身 producer authority。验证该角色的认证和当前信任按 CT483。 |
| O-05-0537 | B5-W0490 | evidence | M11-U0082 · 283–284 | 比对产生证据的精确执行，不以本次汇总记录替代。 |
| O-05-0538 | B5-W0491 | evidence | M11-U0082 · 284、291–292 | 各条目锚定精确 subject，内容摘要相同仍保留主题和 lineage 区分。 |
| O-05-0539 | B5-W0492 | evidence | M11-U0082 · 284 | 核对应 obligation。本次无关义务满足不能补目标义务证据。 |
| O-05-0540 | B5-W0493 | evidence | M11-U0082 · 284 | 核来源事实、决定和来源 cut 的精确引用。原事实由来源 owner 保留，历史 cut 不推出当前可用。 |
| O-05-0541 | B5-W0494 | evidence | M11-U0082 · 285 | 核适用的采集定义。错来源或错版本时不能用采集输出反推规则。 |
| O-05-0542 | B5-W0495 | evidence | M11-U0082 · 285 | 核适用 evaluator 定义。评估输出与定义的版本分别保留。 |
| O-05-0543 | B5-W0496 | evidence | M11-U0082 · 285 | 核适用 Fixture 定义及其版本关系。缺少必需选择时停止正向消费。 |
| O-05-0544 | B5-W0497 | evidence | M11-U0082 · 285 | 核条目自己的环境标识。切换环境须满足原适用性与实际绑定。 |
| O-05-0545 | B5-W0498 | evidence | M11-U0082 · 285 | 核本条实际依赖标识，拒绝用其它执行或同名依赖填补。 |
| O-05-0546 | B5-W0499 | evidence | M11-U0082 · 286、291 | 绑定精确分级决定。消费仍核当前规则和本表表示，分级不推出可出口。 |
| O-05-0547 | B5-W0500 | evidence | M11-U0082 · 286、291 | 绑定精确出口决定，在当前目标范围核可消费表示及其处置。 |
| O-05-0548 | B5-W0501 | evidence | M11-U0082 · 286 | 绑定精确保留决定，引用可定位仍须依当前策略验证可用性。 |
| O-05-0549 | B5-W0502 | evidence | M11-U0082 · 286 | 条目绑定有效性，消费时过期或未知均不能补成证明。 |
| O-05-0550 | B5-W0503 | evidence | M11-U0082 · 286–288 | 显式保留缺口，与通过的事实区分。必需证明缺失时阻断。 |
| O-05-0551 | B5-W0504 | evidence | M11-U0082 · 282、286–288 | 一个结果对应不可变、有序完整清单，按精确 Contract 的顺序与唯一性规则拒绝错序、重复、缺项与载荷变化。 |
| O-05-0552 | B5-W0505 | evidence | M11-U0082 · 289–292 | Bundle 携带精确 artifact 或可解析的不可变受保护引用。必需对象逐项按当前 BP03 Handling/出口规则确认精确内容和来源，摘要相同仍要核主题、lineage、producer 和 scope。 |
| O-05-0574 | B5-W0527 | evidence | M11-U0084 · 309–313 | BP03R2 管保留、删除和 no-export。删除后仅可保留明示授权的最小证明，metadata、引用及 Digest 也受保护。 |
| O-05-0575 | B5-W0528 | evidence | M11-U0084 · 309–315 | 必需 artifact 无法合法解析，或原证明已删除且可验证证明不足时，旧结果停止后续消费。 |
| O-05-0576 | B5-W0529 | evidence | M11-U0084 · 311–313 | 仅精确证据规则准许本投影且必需证明仍可验证时接受删节。 |
| O-05-0577 | B5-W0530 | evidence | M11-U0084 · 315–316 | 失败、未知和禁止的副作用保留独立处置，按当前规则限定可见范围。 |
| O-05-0843 | B5-W0796 | evidence | M11-U0082、M11-U0083 · 282–292、294–307 | Manifest 和 Bundle 分别核真实装配来源、签发者及授权。每项成员的 producer 与 collector 各自核证。聚合写入者和受保护来源未证时阻断消费。 |
| O-05-0851 | B5-W0803 | evidence | M11-U0082、M11-U0083、M11-U0084 · 282–292、294–307、309–316 | 逐项核 artifact、source/cut、执行、义务与环境关系，以及完整顺序、合法解析、保留/出口和许可删节。只接受可验证的现行证明。 |

## 装配与消费边界

member01 第 38 行将 Revision 与 Gate 治理归对应 revision 或 Gate 定义 authority，
具体 Gate 事务由 Contract 定义。member11 第 203–217 行单列正式 Result Authority
及当前再验，第 294–307 行单列 collector、原事实 owner 和 Evidence Trust Authority。
有效 ADR-BP05-002-R1 第 3779 行要求每个 artifact 验自己的 typed content、issuer、
subject 和当前适用性。实际装配与签发角色须由相应的既有原权威确认，未定角色返回
上游裁决。CT52 的 collector 装配只用于旧候选比较。[member01](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md) ·
[有效 ADR](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md) · [CT52](../CT52_EVIDENCE_AND_TRUST.md)

member06 第 226–270 行补保留、hold、删除完成及删节角色。结果再验分别识别受影响
成员、当前是否仍可验证，以及可见处置；读取权限与正式证明由对应 owner 提供。后继
先核有界的 Machine Manifest/Bundle 精确内容闭包，再接装配来源和成员实际收集关系。
原工作与案例仍为 `open` / `not_executed`。[member06](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)

[CT488](../CT488_R36_EVIDENCE_INLINE_CLOSURE.md)（`accepted`，有限 C3）比较
B5-W0486–0505、B5-W0796 与 B5-W0803 的有限内联内容关系。正式来源、保护引用解析与
合法披露仍须各自核验。工作与案例仍为 `open` 和 `not_executed`。

[CT489](../CT489_R36_AUTHENTICATED_INLINE_EVIDENCE.md)（`accepted`，有限 C3）对应
B5-W0489–0491、B5-W0504–0513、B5-W0796 和 B5-W0803。比较每个选定帧及精确
验证请求，保留本地政策的逐项时点。原工作与案例仍为 `open` 和 `not_executed`。

[CT490](../CT490_R36_PROTECTED_EVIDENCE_RESOLUTION.md)（`accepted`，有限 C3）对应
B5-W0505 与 B5-W0803 的保护解析关系。验证保护 Bundle 和同一消费方访问后，比较实际
返回的精确引用、表示和字节。原工作与案例仍为 `open` 和 `not_executed`。

[CT491](../CT491_R36_REDACTED_EVIDENCE_PROOF.md)（`in_progress`，有限 C3）对应
B5-W0527–0530 与 B5-W0803。核选择的删节规则和必需证明，允许的 fixture 能保留原处置，
失去必需证明或访问条件即停止使用。原工作与案例仍为 `open` 和 `not_executed`。
