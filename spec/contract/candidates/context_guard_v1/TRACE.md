# CT60 selected obligation trace

Sole normative source is accepted [r27](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/README.md).
The exact member set and acceptance tuple are checked by the launcher; original
candidate hashes are checked before load. The table is this slice's selected
trace, not an exhaustive F00–F11 conformance claim.

| Source obligation | Encoding / actual consumer | Required counterexample |
|---|---|---|
| member02 Context and Conversation; ADR-BP01-004-R1 | CT59 `check_read` explicitly selected; actual CT08 lossless projection and native source ancestors compared | withdrawn privacy, stale observation, wrong native cut/ancestor, historical Context reuse |
| member02 Context Engineering; ADR-BP01-005-R1 | exact CT07 context/target/role/capacity request and existing protected predicates | changed purpose/actor/target/representation/precedence, invalid final Context |
| member06 independent current privacy and lifecycle | actual CT59 source query, exact source request and governance refs in Context binding | revoked consent, unresolved lifecycle, safe content attempting to restore visibility |
| member07 current-head discipline, F6/F7; ADR-BP03R3-001-R1 | actual CT26 `consume-safety`, explicit observed watermarks and full safety Context bytes | expired/denied/unknown safety, policy/evidence rollback after failed consumption |
| member07 interpretation/F2/F8; ADR-BP03R3-002-R1 | actual CT27 `consume-interpretation`, model-consume intent/consumer/destination/source binding | opaque/other mode, substituted intent/decision, incomplete coverage |
| member01 ownership; member07 directed order | no owner result fabricated; source/safety checks precede actual CT07; other predicates independent | native negative predicate, conflict alongside selected positive, downstream failure atomicity |
| member08 immutable history/current separation | full outer journal recovery, historical non-grant, detached query and result | same-id changed request, old success after adverse observation, duplicate journal |
| member11 bounded encoding | closed events, inherited schemas, JCS/byte pins, isolated current/no-Git execution | malformed shape/ref, excessive history/size, source drift |

Single projected source, same Principal, model-consume, protected normalized safety
upstreams and other native owner predicates remain finite profile limits. Original
CT08 compose and CT56 packaging are unchanged and require explicit future selection
of this entry. CT30 and the remaining composition gaps are not discharged.
