# CT89 actual tree-result close and joint closed-snapshot observation

## Status and phases

`in_progress / joint-closed-snapshot-review`. The principal is the sole
writer. This independent plan is indexed before Contract writes. Owner authorizes
implementation, verification, two uninvolved read-only reviews, local commits,
push to the current branch and final local/remote equality verification.

1. Inspect remaining gaps, authority and primitive reachability (complete).
2. Implement the finite closed-snapshot joint adapter and adversarial fixtures (complete).
3. Verify frozen current/no-Git bytes, relevant regression/evidence, independent
   exact-candidate dual review and finite acceptance (in progress).

## Authority and remaining gap

Sole architecture is accepted veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord aa65ed48-1462-4711-990a-7f85ee1ee00a,
record Digest sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
Members00/01 identity, sole writers and rebuildable projections; member02 distinct
WorkOrder/Run facts, whole-tree currentness, terminal absorption and reauthorized
snapshot/event observations; members04/06 independent authorization/handling;
member08 final receipt, scoped ordering and client gaps; member09 result-use
separation; member11 maturity apply. Effective ADR-BP01-008-R1/009-R1 and
ADR-BP04-001-R1 apply. Original CT88/87/79/80/61/07/30 are implementation inputs,
not architecture authority. STATUS, index and CT56 guide work only.

CT88 proves fixed-root/required-child actual result closure, atomic subsequent
WorkOrder publication, final receipt and WorkOrder-only read. CT80 proves a
separate joint tree over CT08-derived projections. Their entry surfaces are not
composable as-is: CT87's initial opaque cuts and, decisively, CT83's mandated
result-cut namespace cannot resolve through CT08's source-bundle-only resolver.
Changing initial fixture cuts alone cannot remove the latter gap. No original
cut is relabelled, and no invented Context/Workspace/bundle content repairs it.
Original CT88 raw reachability confirms both current native Run facts are closed;
original CT07 predicate verification supports a private snapshot request without
claiming its public reconnect schema. Full atomic adapter proof follows in tests.

## Scope, design and alternatives

Select the same one-Principal WorkOrder, exactly one root and one succeeded
required direct child accepted by CT88. Root owns an independent actual CT43
result, succeeded or failed, with post-root-close fresh consumption. Retain the
same original CT87/58 execution writer, CT88 close/source/revocation/publication
events, CT30 source/final consumer and CT79 WorkOrder observation. No second live
execution owner or new mutation/publication event. Complete original inputs and
journals reconstruct the owner; imported state/seals never bootstrap it.

Add a separate explicit entry for the closed WorkOrder and its two stable closed
Run baselines. Each Run's read-only private summary contains only lineage,
causal WorkOrder reference at its emission, phase, outcome and ownership, derived
from original verified immutable history. No Context/History/Workspace/lease,
criteria/grant/accounting/cuts/result/Artifact payload is invented or exported.
This new minimized closed-snapshot profile is not a CT08 execution projection or
a claim to invoke original CT61/public CT07 Run reconnect. Native opaque cut
support in those older entries remains open. Root/child have no new mutation in
this slice, so their protected snapshots have no fabricated event/receipt or
retroactive publication. WorkOrder's subsequent close still requires CT88's
actual original final receipt/event/watermark before any joint success.

The private Run request binds actor, exact purpose and a full current snapshot cut.
Reuse original CT07 Database, roles and ordered proofs verifier, requiring exactly
one complete current predicate set, including handling/authorization, with no
extra/conflicting rows. Every Run has independent predicates; individual permits
cannot grant the additional tree relationship. Reuse CT80's original independent
group proof verifier and bounded outer shape/accounting. The complete tree cut
binds new inputs, topology, all three native source refs/full-row digests/lengths,
minimized summary commitments, the CT88 source-base/complete journal commitment,
and exact WorkOrder final-delivery cut. Check integrity and this cut before and
after reads. Validate all group/node predicates even behind a WorkOrder gap; any
gap returns no partial sources, cut or facts. Refusal/unknown raises. Only a
closed WorkOrder can be read jointly; initial closing is construction state.
Late authoritative source conflicts remain retained, change the cut and invalidate
old predicates without rewriting historical outcomes or granting result use.
All public/helper/fresh/historical results are detached.

Mature existing validators, stdlib/unittest, exact JCS and original CT88 owner are
reused. Individual reads cannot prove group permission/currentness. Rewriting
CT83 cuts or manufacturing CT08 bundles would assert unavailable content meaning;
a second CT61 owner would lose sole-writer provenance. A database/workflow/broker
cannot supply this domain binding. The small private closed-snapshot adapter is
necessary for those precise gaps; no package/service/runtime/lock is added.

## Ownership, bounds and verification

Principal whitelist: this plan, plans/README.md, STATUS.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md,
plans/contract_foundation/CT89_REVIEW.md,
spec/contract/candidates/joint_tree_result_observation_v1/ and exclusively owned
plans/contract_foundation/.checks/ct89-*. Reviewers are uninvolved/read-only, assess
the same exact candidate and do not delegate or run expensive full suites.
Old candidates, Blueprint, AGENTS, tools/config/credentials/locks/environments and
unrelated user work stay unchanged. Scratch stays untracked.

All native budgets remain unchanged, including CT88's five fixed complete state
segments/shared8MiB plus separate8MiB seal,64-event/16MiB journal and CT43's16-event
cap. New immutable reader metadata is one fixed complete segment bounded by the
original2MiB/100000 occurrences/depth48/string262144 primitive, plus a separate
same-size seal. Do not duplicate native state/proofs/history into that segment.
Original complete native history and every repeated occurrence remain charged.
The CT80-shaped outer read uses five complete native64KiB segments and exact
framing, capped327808 bytes; Run predicates each use the unchanged64KiB bound.
Bounds precede dependent copying/encoding. No dynamic segments, truncation,
proof omission, deduplication discount or capacity promise.

Use manual Python -I -S -B and verify admitted Darwin arm64 tools/accepted r27;
no installation/environment copy. Prove both actual root outcomes through original
CT88 close/final consumer/CT79 and both private Run reads plus original CT80 group
proofs. Lock unique methods before final verification. Full current/no-Git suite
must run on identical frozen runtime/test bytes; fresh original CT80 regression.
Original CT88 five-suite evidence may be reused only after checking all prior
1818 export hashes, all1813 nonreport current hashes, exact pins, raw method/log/
parent exit0 evidence and five-report-only boundary; label it prior unchanged-
component evidence, never new CT89 execution. No-Git export excludes Git,
environments, symlinks and bytecode; existing verified tool root remains external.

Adversarial tests cover closed/profile/source/bootstrap/input binding, missing/
extra/duplicate/reordered nodes, source/cut/actor/scope/topology substitution,
every refused/unknown group and node predicate even behind gaps, conflicting rows,
exact current WorkOrder read and receipt, source/consumer failure windows, native
B/replay, duplicate final delivery, complete recovery and tampered metadata/native
state, stale/interleaved source or delivery cut, minimal detached output, resource
bounds and no result/use/grant inflation. Verify whitelist, syntax/local links,
pins and staged/unstaged/full-baseline git diff --check. Only five reports may
change after tests/review; required checks precede dependent commit/push/fetch.

## Non-goals, stops and rollback

No optional/other/deeper/new-slot/multi-Principal trees, failed/cancelled child,
cancelled/no-result root, arbitrary execution transitions, original CT08/61 opaque
cut adapter, complete Run event streams, result content/use/eligibility, source
authentication/external latestness, real transport/storage/concurrency, physical
cleanup, persistent dispute service or full Contract/Application/Gate/production.
Original APIs and CT56 assembly do not automatically upgrade. No PR/deployment/
production write/external message; authorized Git is the only network effect.

Stop affected work on authority/input/tool drift, unavailable positive, capacity
failure, invalid evidence, concurrent writer, meaning/owner disagreement or open
required review finding. Material changes update this plan before dependent
writes. Keep reviewable diff; rollback uses a new explicit commit/plan, never
reset/shared-history rewrite or cleanup of unrelated work. Normalized group/node
predicate producers and snapshot authentication/currentness remain protected
premises. Simulated local commit/recovery is not physical durability. Before final validation, principal review removes repeated per-Run full owner
traversals inside the joint read: entry/exit complete integrity and cut checks
remain, every original WorkOrder check and every node/group predicate remain.
The private pure Run verifier consumes the already checked current cut; public
individual snapshot reads still check before/after. The first diagnostic smoke
was intentionally interrupted with SIGINT after the actual succeeded chain passed,
while later work remained; its nonzero exit is not final pass/failure evidence.
All owned smoke processes ended before implementation edits. The complete final
suite retains all30 methods, including every44 negative Run-predicate case.
Broader gaps remain open after this finite edge.

## Principal review: strict version input repair before final verification

A minimal actual probe reproduced a strict JSON-type bypass: a str-subclass
version rejected by the original exact JSON validator was accepted by the adapter's
version substitution/accounting. This is a private Python-input boundary defect,
not an external-service observation. Both affected verification children were stopped;
all parents/coordinator ended before edits. Partial initial full runs (nonzero
interrupt exits) are diagnostic, never final pass coverage. Exact string/key
type checks now precede comparison/substitution, with subtype/callback regressions
in the existing shape method. Scope, authority, native budgets and30 method identities stay.
Complete corrected current/no-Git suites and original CT80 have now passed on
the new frozen bytes.
Test construction may reuse a detached valid request template while the owner is
unchanged; every refused/unknown case still calls the full public joint validator
and compares complete before/after state. All44 Run,22 group and22 WorkOrder
negative cases/assertions remain. This removes redundant fixture input generation,
not predicate/owner validation. No old incomplete run is relabelled as passing.

## Completed verification; independent review pending

| Context | Methods | Test seconds | Wall seconds | Max RSS bytes | Parent exit | Swaps |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ct89-current | 30/30 | 3309.254 | 3314.701 | 681574400 | 0 | 0 |
| ct89-no-git | 30/30 | 3226.943 | 3232.628 | 678756352 | 0 | 0 |
| ct80-regression | 30/30 | 200.773 | 202.673 | 178700288 | 0 | 0 |

The three complete fresh suites passed with no skip/failure/error and exact
verbose method identities matching the locked30 AST methods. All1826 current/
export file hashes/inventory matched before and after all three jobs. Export has
no Git/environment/pycache/symlink; original admitted tools and accepted r27 were
verified by launchers. After testing only five reports may change; all1821 other
files retain tested bytes. Exact12 direct pins plus6/19/6/6/15/9/13 source pin maps,
owned paths, syntax/local links and staged/unstaged/full-baseline whitespace pass.

Prior unchanged-component evidence is explicitly reused, not new CT89 execution:
original CT88 current/no-Git34/34, original CT87/79/30 regressions26/30/54; all five
raw logs and parent/coordinator exits0 checked, all1818 old export hashes and1813
old nonreport current hashes match. Four verbose suites match method identities;
original CT30 is nonverbose, limited to its raw54 summary and fixed AST set.

The initial smoke was intentionally interrupted with SIGINT/exit254 after one
positive method completed, for principal review of repeated per-Run integrity
traversals. It is diagnostic only. Final source retains complete native WorkOrder
checks, complete composite before/after owner integrity and cut guards, every
predicate and all30 methods including44 later-Run refused/unknown cases. The actual
last-child authoritative source interleaving is retained and rejected by final
tree-cut comparison.

Principal review also reproduced and fixed an exact JSON-version-type bypass:
a string subclass rejected by the original primitive was accepted after version
substitution. Exact dictionary-key/string type checks now precede comparison and
substitution; subtype/callback regressions reject with zero callback invocations.
The first incomplete full run was stopped with SIGINT (parent254/coordinator1),
preserved as diagnostic evidence only. Final suites rerun the corrected bytes.
All44 Run/22 group/22 WorkOrder refusal cases retain full public joint validation,
exact predicate-outcome error assertions and complete before/after state checks;
only unchanged detached fixture request templates are reused for construction.

Exact-candidate independent dual review and finite acceptance remain pending.
