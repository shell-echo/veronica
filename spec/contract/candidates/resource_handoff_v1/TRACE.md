# CT63 authority and actual consumer trace

| Accepted authority | Implemented owner boundary | Verification |
|---|---|---|
| member08 Resource lifecycle; ADR-BP04-004-R1 | Actual CT33 bootstrap, authorization/digest/CAS/transition/Lease/effect machinery in an explicitly versioned one-slot profile | Original prefix unchanged, same head/Lease slot, fresh token, exact binding authorization, contention, faults/replay, cleanup knowledge |
| member08 Provider migration; ADR-BP04-005-R1 | Actual CT34 begin/observe/reconcile receives recomputed native Lease guard and exact producer handoff | Predicted target refusal, forged label/identity/guard, source/target route exclusivity, unknown/failed/late evidence |
| member01 one authority key and separate transactions | One resource journal continues its generation; one owner writes per event; Provider failure retains committed resource facts | No second plan, source proof stale, restore/corruption, before/after commit, cache invalidation |
| member00 lineage; member03 BP02 Binding ownership | Exact unchanged scoped use and supplied existing source/target references; no holder-derived Binding | Wrong resource/subject/scope/actor/Capability/Profile/Provider/configuration/purpose/payload |
| member04 authorization and member06 handling | Native CT33 exact-command authorization includes binding; CT34/CT07 independent predicates remain required | Denied or changed binding request, negative current Lease, no operation/eligibility grants |
| member02 recovery boundary | Actual CT62/CT07 reads select current checked migration/resource cut; no execution write | Pending effects preserved; revocation rejects old read/qualification |
| member11 encoding permission | New closed binding cut/profile without changing original candidate bytes | Closed/unknown fields, resource/source integrity, bounds, explicit entry selection |

Original bytes plus finite tests are not exhaustive full Contract coverage. Protected
sources, global namespace/fencing, real concurrency/durability, BP02 producer joins
and BP01 continuation are explicit remaining work.
