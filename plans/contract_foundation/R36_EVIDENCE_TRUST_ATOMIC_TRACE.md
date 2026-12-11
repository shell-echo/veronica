# r36 Evidence Trust 原子追溯

以下按现行来源表与工作表核证据从生产到消费的前置条件。表中 `11` 指
[member11](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md)，
`ADR` 指 [DECISIONS.md](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md)
中的有效 `ADR-BP05-002-R1`。[计划](../CT483_R36_EVIDENCE_TRUST_ATOMIC_TRACE.md) ·
[来源](traceability/r36_bp05_remaining_sources.csv) · [工作](traceability/r36_bp05_remaining_work.csv) ·
[处置](traceability/r36_bp05_remaining_disposition.csv) · [Gate 追溯](R36_CONTRACT_ARTIFACT_GATE_TRACE.md)

| 原父 | 工作 | 阶段 | 直接来源 / r36 位置 | 权威与下游使用 |
|---|---|---|---|---|
| O-05-0553 | B5-W0506 | evidence | M11-U0083 · 11:294–296 | Collector 只写采集观察。领域 owner 保留来源事实，指定 Result Authority 保留结果写入。消费方应区分 audit/telemetry 与原状态转移。 |
| O-05-0554 | B5-W0507 | evidence | M11-U0083 · 11:297–298 | 验证器独立核加密完整性，拒绝载荷与承诺不符。摘要匹配只提供完整性证据。 |
| O-05-0555 | B5-W0508 | evidence | M11-U0083 · 11:297–298、303–306 | 验证器按精确 artifact class 的当前政策和独立方法认证原 producer，不能用 collector、摘要或自报签名代替。 |
| O-05-0556 | B5-W0509 | evidence | M11-U0083 · 11:297–298 | 消费方独立比较本证据与精确 subject。完整且通过认证的其它主题证据仍无效。 |
| O-05-0557 | B5-W0510 | evidence | M11-U0083 · 11:297–298、303–306 | 消费方独立核当前信任。历史已认证输入在当前政策未知或 key 已撤回时无法满足当前消费。 |
| O-05-0558 | B5-W0511 | evidence | M11-U0083 · 11:297–298 | 检查证据对当前消费的适用性。已认证且有效的证据仍需匹配规则和上下文。主体的 Gate 适用性由独立 authority 给出。 |
| O-05-0559 | B5-W0512 | evidence | M11-U0083 · 11:297–298 | 核完整性覆盖。个别证据验证成功仍不足以覆盖同一结果的全部必需证据。 |
| O-05-0560 | B5-W0513 | evidence | M11-U0083 · 11:297–298 | 核证据自身有效边界。信任策略当前或载荷完整均不能延长证据有效期。 |
| O-05-0561 | B5-W0514 | evidence | M11-U0083、MD-U1367 · 11:298–300、303–304 / ADR:3779 | BP05 Evidence Trust Authority 发行政策并绑定精确 Gate artifact class。消费方拒绝借用其它 class 的规则。 |
| O-05-0562 | B5-W0515 | evidence | M11-U0083、MD-U1367 · 11:299–300、303–306 / ADR:3779 | 政策绑定经认证的 issuer 身份。签发者、artifact owner 与验证 actor 按各自规则核定。 |
| O-05-0563 | B5-W0516 | evidence | M11-U0083、MD-U1367 · 11:300、303–307 / ADR:3779 | 政策绑定允许的 key/attestation 方法。Contract 先编码获准机制，验证器按政策选择。 |
| O-05-0564 | B5-W0517 | evidence | M11-U0083、MD-U1367 · 11:300–301 / ADR:3779 | 将政策定义的有效性绑定到同一 revision。检查有效性仍需结合当前策略和适用上下文。 |
| O-05-0565 | B5-W0518 | evidence | M11-U0083、MD-U1367 · 11:300–301、305–306 / ADR:3779 | 政策绑定撤回规则，对已撤回 key 保留历史事实并阻断当前证明。 |
| O-05-0566 | B5-W0519 | evidence | M11-U0083、MD-U1367 · 11:300–301 / ADR:3779 | 政策绑定受保护验证引用。实际解析仍须符合当前 BP03 数据政策及对应读取权限。 |
| O-05-0567 | B5-W0520 | evidence | M11-U0083 · 11:301–303 | 政策采用 Gate 决定的单 head、幂等和当前输入规则。Evidence Trust Authority 只能写信任政策，领域操作授权保留在原 authority。 |
| O-05-0568 | B5-W0521 | evidence | M11-U0083 · 11:303–306 | issuer 缺失使该信任验证 `unresolved`。 |
| O-05-0569 | B5-W0522 | evidence | M11-U0083 · 11:303–306 | issuer 无法认证时为 `unresolved`，自证或摘要均无法补足。 |
| O-05-0570 | B5-W0523 | evidence | M11-U0083 · 11:303–306 | 政策未知使该信任验证 `unresolved`。 |
| O-05-0571 | B5-W0524 | evidence | M11-U0083 · 11:303–306 | key 撤回使该信任验证 `unresolved`，即使同一 key 能验旧字节。 |
| O-05-0572 | B5-W0525 | evidence | M11-U0083 · 11:303–306 | 关联上下文不符使该信任验证 `unresolved`。 |
| O-05-0573 | B5-W0526 | evidence | M11-U0083 · 11:303–307 | Contract 在任何 Gate 执行前编码获准机制。Gate runner 只消费适用定义和验证，机制选择由获准输入承担。 |
| O-05-0843 | B5-W0796 | evidence | M11-U0082、M11-U0083 · 11:282–292、294–306 | 核有序 Manifest 和精确 Bundle 各自的实际 producer、装配来源和授权。每个成员另核原 producer、execution、source/cut 与 scope，collector 自身的观察、来源与 key 也各自核验。任一必需证明不足即阻断正向消费。装配者不代签成员，缺少既有 owner 的语义回到 Blueprint 裁决。 |
| O-05-0850 | B5-W0802 | gate-definitions | M11-U0077、M11-U0079、M11-U0083 · 11:182–191、203–209、297–307 | Gate 定义指定精确 Result Authority。由该 authority 绑定定义、政策和当前输入、执行及完整证据。证据认证沿同 class 的已选政策，实际结果发行者与政策来源各需独立证明。 |
| O-05-0851 | B5-W0803 | evidence | M11-U0082、M11-U0083、M11-U0084 · 11:282–292、294–307、309–316 | 每个必需对象依当前 BP03 规则解析。删节需精确规则允许且证明仍完整可验；删除或不可读的必要证明阻断消费。失败与未知在当前政策允许范围留处置。 |

上述七项证据检查独立。后继 C3 可以先编码精确政策 revision、class、issuer、方法、
scope 及拒绝关系，使用独立选择和可验证输入。原 BP03 策略读取、真实 issuer 的认证
和当前撤回需要独立来源和证据。CT52 可作为旧候选比对入口，r36 的输入、迁移与
最终同版 Conformance 各自验收。表中原工作与案例为 `open` 和 `not_executed`。

发行和后续消费时点另见 member11 第 211–217 行。每次结果发行和下游决定均重验
当前 authority、有效性及同一 composition，撤回和漂移影响后继消费并保留历史事实。

[CT484](../CT484_R36_EVIDENCE_TRUST_BINDING.md)（`accepted`，有限 C3）
对应 B5-W0514–0519、B5-W0521–0525 与 B5-W0802。比较合成政策、当前观察及
精确证据上下文后才请求 fixture 验证。本片各工作和案例仍为 `open` 和 `not_executed`。

[CT485](../CT485_R36_EVIDENCE_TRUST_POLICY_LIFECYCLE.md)（`accepted`，有限 C3）
对应 B5-W0520 与 B5-W0802。本地日志验证选定变更命令和当前 BP03 输入的匹配、
单 head 和旧请求的精确历史恢复。工作和案例仍为 `open` 和 `not_executed`。

[CT486](../CT486_R36_EVIDENCE_TRUST_CURRENT_CONSUMPTION.md)（`accepted`，有限 C3）
对应 B5-W0510、B5-W0519、B5-W0525、B5-W0802 与 B5-W0803。以前后本地政策
读取及同一合成请求的 Handling 和 OAD 关系验证消费边界。原工作和案例仍为
`open` 和 `not_executed`。

[CT487 清单、Bundle 和数据约束追溯](R36_EVIDENCE_MANIFEST_BUNDLE_TRACE.md)
细分实际装配、每个必需成员的封闭关系与当前保留/删节消费要求。
