# CT69 finite authority and consumer trace

Sole architecture: accepted r27, full package checked by `run.py`. CT68/67/45 and
other source candidates are exact-byte reuse, not upstream architecture authority.

| Accepted obligation | Encoding / predicate | Positive and negative verification |
|---|---|---|
| member09 common governed decisions; member08 immutable/current; member01 sole writers | CT45 native guards, predecessor/CAS, idempotency/publication; staged CT69 observation/application and prefix knowledge | Actual nonempty set; stale receipt/head, source/owner rollback, fault/replay, reconstruction/corruption |
| member09 formal governance; ADR-BP02R3-003-R1 | `_chain`, `_read`, `_knowledge`, `_Owner._decision`; one actual formal ref across all four actual member decisions | Actual CT67→CT68→set chain; mismatched members/authority/inputs and old positive failure |
| member09 Module dependency closure and exact complete set | Definition/package/member dependencies exactly empty; one explicit required instance equals complete member vector | Positive empty closure; nonempty/extra/missing/rebound member/dependency refusal |
| member03 exact compound identity, scope and normalized Provider binding; ADR-BP02R3-001-R1 | Authentic records, Module-prefix reconstruction for original configuration/activation, original instance/binding/context joins | Actual exact internal surface; substituted record/package/config/instance/environment/scope rejected |
| member09/current BP03 and BP04 boundaries; member04 | Typed command-bound native-source inspections, independent CT45 guards; current lifecycle status | Source revocation/unknown/expiry/version replacement, Module disable, Provider drain/inactive and unapplied observations |
| member11 current Gate/Evidence; member12 freeze; ADR-BP05-002-R1/003-R1 | Actual CT67/CT68 current proof and explicit lifecycle/assessment environment separation | Live current proof; missing/stale/invalid formal proof remains unresolved |
| member09 explicit empty target baseline; ADR-BP02R3-004-R1 | Exact target declaration, single internal compound surface; all NO_GRANTS preserved | Empty public targets do not waive Kernel or create public/operation/production permission |

The tests are finite serial conformance fixtures, not a complete ContractRevision
or a Gate. Nonempty dependency support, multiple members and CT55 production
consumption remain unselected. Completeness/application/requirements inputs and
real BP03/BP04 source services remain protected premises. Exact test outcomes and
reviews belong to the [plan](../../../../plans/CT69_FORMAL_ACTIVATION_SET_CURRENT_CONSUMPTION.md)
and its ProjectControl review; this table alone is not execution evidence.
