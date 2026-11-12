# member11 四个增量的来源与当前语义桥接

[CT305](../CT305_MEMBER11_INCREMENT_RECONCILIATION.md) 固定 member11 四个增量的
有限边界：Grant 16 source、initial installation 4 source、original provisioning
3 source、OAD lawful-read 23 source，共 46 个 source。原 source、当前 r34 行段和
既有当前处置分别保留职责；本页不复制原 CSV，也不把 source count 当义务完成率。

## 精确绑定

| family | legacy source IDs | current r34 span | relation | existing current evidence |
|---|---|---|---|---|
| Grant | `G30-S052..G30-S067` | `11_ARCHITECTURE_ACCEPTANCE.md:219-242` | `literal_equal` from r30 | `r34_grant_sources.csv`, `r34_grant_disposition.csv`, `GR-G36/GR-G37`, Grant cases not executed |
| Installation | `IN34-S034|IN34-S019..S021` | `11_ARCHITECTURE_ACCEPTANCE.md:244`, `246-260` | r34 current additions | `r34_installation_sources.csv`, `r34_installation_obligations.csv`, `r34_installation_cases.csv`, CT215 boundary |
| Original provisioning | `OP33-S064..OP33-S066` | `11_ARCHITECTURE_ACCEPTANCE.md:262-278` | `literal_equal` from r33 244–260 | `r34_provisioning_sources.csv`, `r34_provisioning_disposition.csv`, `PR-G31/PR-G33`, cases not executed |
| OAD lawful read | `OR31-S052..OR31-S074` | `11_ARCHITECTURE_ACCEPTANCE.md:376-404` | `text_changed` only at R3 -> R6 reference; remaining lines literal | `r34_oad_sources.csv`, `r34_oad_disposition.csv`, `OA-G51`, cases not executed |

The source tables are the canonical row-level evidence. The CT305 bridge only states
the cross-table relation and repeats no new source, work, or authority. `current_position`,
`current_relation`, `runtime_status`, `case_status`, and owner/phase fields must be read
from the referenced tables; no field is inferred from a matching line number.

## Responsibility and failure boundary

- Grant issuance/currentness remains BP03 Authorization Authority; BP01 consumes a valid
  grant but cannot mint it. Approval-use, Credential, execution creation and Gate results
  remain separate owners.
- Installation keeps the independent external delegation, actor/state allocation,
  retry/closure/restore and maturity boundary. A fixture assumption is not a real seed or
  external source admission.
- Original provisioning keeps its prior-root and original route. Missing/unknown prior
  input is unresolved; it does not become an installation genesis fallback.
- OAD lawful read keeps original owner, exact reader, target/representation, current
  policy and A/B phase. R6 identity binding does not authenticate a source or authorize
  downstream operation; drift, revocation, replay and phase mismatch remain negative.

All four families retain `not_proven_here`/`not_executed` where their referenced tables
say so. CT305 static verification and independent two-way review are complete with
P1/P2/P3 `0/0/0`. This page is a finite C2 input and does not close C3, real
source/current, independent trust, isolation, installation or execution.
