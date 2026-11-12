# member12 r34 source 与当前责任桥接

[CT306](../CT306_MEMBER12_SOURCE_RECONCILIATION.md) 已 accepted 为有限 C2 source bridge，固定 accepted r34 member12
[原文](../../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0034/12_EXTENSION_AND_KERNEL_FREEZE.md)
的 43 个 source 单位（M12-U0001–U0043）。r34
正文共 141 行；与 r26、r27、r28、r29、r30、r31、r32、r33 对应文件逐字相同，
但本片仍把 r34 作为当前输入，不能把跨版本同文当成当前语义、来源认证或 Gate 结果。

## 五区段与精确绑定

| family | source units | r34 lines | relation | existing current evidence |
| --- | --- | --- | --- | --- |
| Freeze eligibility / exact inputs | M12-U0001–U0017 | 1–42 | headings/table framing plus accepted freeze-input text | `bp05_sources.csv`、`bp05_obligations.csv`；freeze/support and Gate input disposition rows |
| Freeze decision / public activation | M12-U0018–U0021 | 44–72 | decision, activation and publication text | `r34_freeze_support_disposition.csv`、`r34_freeze_support_gaps.csv`；existing WD-G35 scoped boundary |
| Compatibility / support | M12-U0022–U0024 | 74–89 | supported predecessor, upgrade, retirement and first-baseline rules | `bp05_obligations.csv`；existing freeze/support rows and compatibility ownership boundaries |
| Formal activation / deployment / production | M12-U0025–U0029 | 91–125 | formal admission, deployment, readiness and production approval phases | existing Gate input, witness design/coverage and freeze/support disposition rows |
| Required consistency cases | M12-U0030–U0043 | 127–141 | table cases for missing predecessor, wrong subject, activation, formal and production edges | `bp05_sources.csv`/`bp05_obligations.csv`; each remains a future case requirement |

The source table contains 32 `mapped` units and 11 `metadata` units. Across the selected
units there are 123 unique obligations; repeated references such as O-05-0858 count once.
All 123 retain `implementation_status=definition_gap`, and their notes retain
`case设计未执行` and the statement that Repository trace is not machine Conformance,
platform Evidence or a Gate result.

The exact union resolves once per parent into these existing current disposition rows:

| Current disposition | Selected obligation IDs | Count |
| --- | --- | --- |
| [Freeze/support](traceability/r34_freeze_support_disposition.csv) | O-05-0735–O-05-0833, O-05-0845, O-05-0852 | 101 |
| [Gate input](traceability/r34_gate_input_disposition.csv) | O-05-0401–O-05-0409, O-05-0694–O-05-0700, O-05-0702 | 17 |
| [Witness design](traceability/r34_witness_design_disposition.csv) | O-05-0857–O-05-0860 | 4 |
| [Witness coverage](traceability/r34_witness_coverage_disposition.csv) | O-05-0853 | 1 |

[Source](traceability/bp05_sources.csv) and [obligation](traceability/bp05_obligations.csv)
rows retain their original source relations. A shared paragraph does not make every work
govern every parent: each referenced disposition keeps its own direct/context relation and
applicability. Metadata units are M12-U0001/U0002/U0005/U0007/U0008/U0018/U0022/U0025/
U0030/U0031/U0032; their headings and table framing create no extra obligation or N/A waiver.

## Responsibility and phase boundary

- Freeze eligibility remains separate from activation. BP05 Kernel Freeze Authority owns the
  freeze decision; BP02 owns exact target declaration and qualified candidates; the two Gate
  results only provide their specified eligibility/coverage inputs.
- A lifecycle-neutral KernelBaselineRevision is content only. It does not contain its future
  GateResult, freeze decision or public activation. Results and decisions bind that exact
  content from outside.
- The eight predecessor results, KernelFreezeGate, freeze decision, per-target activation,
  formal admission, deployment qualification, readiness and Production Approval remain
  governed by their own authority and dependency rules. The exact freeze decision, activation
  bindings and durable publication intent commit together within Kernel Freeze Authority;
  BP04 publication/application and BP02 consumption follow that commit. A qualified candidate,
  a Gate pass, a baseline digest,
  a readiness score or a Repository review cannot substitute for a later phase.
- Compatibility is exact and directional. An explicit first-baseline rule removes only the
  predecessor migration branch; it does not waive integrity, isolation, negative evolution,
  support expiry or replacement requirements.
- Production Approval is bounded by its exact deployment, readiness, activation set, purpose,
  limits, validity and current predecessor. It does not grant BusinessApplication commercial
  authority or per-operation BP03 permission.

For every selected obligation, required missing, wrong-subject, stale, revoked, contradictory,
partial or phase-mismatched input remains rejection or `unresolved` according to the existing
row. Valid same-payload replay keeps its original idempotent result without a second activation;
old bytes cannot restore revoked current authority or authorize a new use. The bridge adds
no issuer, reader, current source, activation, traffic or
production fact. Owner, phase, consumer, applicability and gap values are read from the
existing disposition tables; they are not inferred from matching line numbers or identical
bytes.

## Verification boundary

CT306 verifies source IDs, section/line spans, the 32/11 disposition split, the 123-obligation
union and its reverse references, and links each family to existing current disposition
entrances. Each of the 123 obligation rows has positive, negative and unknown/failure case
design fields; these remain unexecuted. The original member12 consistency table separately
contains 11 case requirements. This bridge does not read a real source or
current registry, issue any Gate/Evidence/Result, or authorize installation, SDK, VM, password,
network or runtime activity. Full C2 atomic closure, C3 typed source/current/phase closure,
Memory6, Provider3, approval-use writer/key and the independent trust/isolation/resource
preconditions remain open.
