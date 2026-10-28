# CT44 finite encoding and owner boundaries

## Authority and API

Accepted r27 member09 and ADR-BP02R3-003-R1 define admission and qualification.
Member10 retains Witness ownership and member11 Environment/evidence ownership.
The catalog contains exact excerpts and full member hashes; the launcher verifies
the accepted package. No new runtime dependency or protocol is selected.

`Model(config, history=(), schemas=None)` exposes `apply`, `history`, `snapshot`,
`resolve` and `status`. Config fixes `authority` (`admission` or `qualification`),
owner key, stable test-resource reference, authenticated Principal actor/scope/lineage,
actual capability and Provider databases, policy, clock/epoch and four runtime hashes.
Each authority has its own journal, heads and publication intent. A request cannot
switch the writer or act on another owner's head. Cross-owner inputs remain references
or replayed proof snapshots; no joint transaction occurs.

Actions for admission are `admit`, `consume`, `begin_test`, `reconcile`; qualification
has only `qualify`. An envelope contains `request`, `guards`, optional `module` and
`admissions` proofs. The request binds actor/scope, explicit purpose, policy/clock/epoch,
action/data, idempotency identity, exact expected command head, monotonic time, ordered
guard role/source cut and segmented proof Digest. Only `restricted-test` can be positive
on the admission/use path. Business/formal purpose is a conclusive negative when the
other required current inputs are complete; unknown required inputs dominate it.

## Restricted subject and current admission

`admit` data is `{subject, previous}`. The immutable `restricted-test-subject` record
uses the config owner key and binds exact configuration record, Profile, source reference
and content Digest, distinct license/supply-chain/security reviews, exact
`environment-revision`, synthetic fixture/purpose/data, expiry, cleanup/reconciliation
owners and declared limits. The limits explicitly cover network, filesystem, process
count, bytes, duration, resources, Credential use, isolation and data policy. This finite
profile rejects unrestricted network/filesystem/Credential use and zero byte/time limits.
Positive enforcement is still a protected owner predicate, not physical enforcement.

The CT40 closed configuration encoding and actual CT10 Provider binding/CT09 compound
Profile are checked without requiring an active configuration. Scope contraction,
definition/binding/profile/configuration references and external integration match exactly.
Configuration and environment revisions cannot roll behind already observed current
revisions. A fresh protected source must establish their currentness/revocation status.

For a package, `module={config,history}` replays actual CT39 registration. Only `define`
and `package` operations belong to this finite proof: requiring installed/enabled/active
state here would create a test-admission bootstrap cycle. The exact registered package
and dependency closure, supplied profiles, declared Contract interface, content Digest,
source and reviews are matched.
Module config/history identity and the full known prefix are retained. The module proof's
actor, scope and lineage match the request. Its registration environment is not relabeled
as the new test environment. Verified CT39 private `input-authority` tokens stay in their
adapter namespace; all domain references retain shared exact identity/Digest continuity.
No code executes or files extract. External-service source
bytes/provenance instead remain exact protected owner inputs.

`minimum-test-admission` is `admitted`, `denied` or `unresolved`, consumes its exact
previous admission and becomes the unique current decision even when negative. It binds
subject, environment, expiry and stable resource. A historical admitted result is no new
permission. `consume={subject,admission}` requires the current decision, same exact subject,
fresh proof/guards and no pending effects, and yields only `usable`, `denied` or `unresolved`.
Changing the subject needs a new admission. A later negative admission prevents consuming
the old positive head; expiry and source drift are rechecked on every current use.

`begin_test` adds a fresh `witness-execution` reference and independently requires the
BP03 operation-authorization input. `reserved` creates only a local `restricted-test-use-intent`
and reserves the configured resource. It does not create or run a BP05 execution. Reusing
an execution identity is rejected even after cleanup. Unknown effects block new use or
readmission under a changed subject; a different local label does not free the resource.

`reconcile={intent,observation}` consumes an exact immutable BP04 cleanup observation
binding resource, intent, execution, environment/scope and cleanup/reconciliation owners.
Observations have one expected-current chain. Complete cleanup, converged effects, an
explicit immutable reconciliation reference, freshness and current positive cleanup
authorization are all required. Reconciliation references cannot rebind another intent
or effect result. An unresolved/refused observation retains the reservation. Cleanup is
independent of revoked admission/trust and cannot restore them. `reconciled` releases only
the local reservation, not a physical fact or a Witness success.

## Protected owner inputs

Required admission roles are authorization, provenance, license, supply_chain, security,
data, isolation, credential, limits, environment, cleanup_owner, prior_effects and
configuration. `begin_test` additionally requires operation_authorization. Reconciliation
uses only authorization, cleanup_owner and cleanup. Qualification requires authorization,
target_current, evidence, applicability, independence, environment and cleanup.

Owner IDs are fixed by the model. Each guard binds config/command Digest, explicit purpose,
validity, role source and exact preceding guard. Role sources have fixed identities,
immutable subject/outcome and monotonically observed revisions. Authorization sources bind
the entire command; other sources bind action/data/proof cut and actor/scope/purpose. They
cannot be reused for a changed subject. Missing, stale, expired or unknown inputs yield
unresolved before any conclusive refusal. Duplicate/conflicting/malformed bindings reject
atomically. Source authenticity/completeness/currentness remain protected synthetic premises.

## Qualification with explicit zero targets

`qualify={previous,surface,reports}` checks the exact current owner predecessor and real
CT09 Profile/scope. The accepted target projection is fixed by r27; callers cannot supply
a target list. It has zero members, so no `qualified` result is reachable. Complete current
applicable inputs produce `rejected` with `not-selected`; missing/unknown required inputs
produce `unresolved`. The result always has empty extension Witness rows and a null candidate.
This conclusion creates no Kernel waiver, public-port activation or formal admission.

Optional `exploratory-witness-report` records are explicitly exploratory restricted-test
submissions, never applicable public-target Witness rows. They retain implementation type,
source/build/dependencies/runtime engine/state/lifetime/adapter, unchanged normalized
consumer/Contract, exact admitted `subject_source` and configuration/content Digest,
Profile/environment/fixture,
execution, comparison, evidence, per-obligation reported applicability/verdict and cleanup.
The current candidate can check their finite internal consistency but cannot authenticate
real implementations, validate BP05 evidence or select obligations for a nonexistent target.

Each report supplies one `admissions` proof `{config,history,receipt}` from an actual CT44
admission journal. Its last command is fresh `consume`, with the exact current admission,
same actor/scope/Profile/environment/fixture/configuration/source identity and Digest,
current time and no pending reservation. The same execution must have a reserved
`begin_test` intent under that exact admission/subject, including independent operation
authorization, and its own reconciled complete/converged cleanup. The report's implementation
`source` remains a separate provenance reference. This chain proves only local reservation
and reconciliation; actual BP05 execution/report truth remains protected. Full known proof
histories cannot regress. The report list itself
preserves its complete known prefix, including failed/unresolved observations.

An incomplete submitted pair/result/comparison or unknown cleanup/evidence stays unresolved.
Reference/probe/mock/replay/wrapper substitutes and a shared authoritative engine cannot
satisfy the real-pair constraint; mismatched consumers/Contract or a failed required report
cannot turn positive. Not-applicable needs an exact accepted-rule reference and protected
applicability input. All report truth, real independence and total applicable coverage remain
external BP05 premises; no fixture is counted as a real implementation. Even a complete,
internally consistent passing pair is rejected as not-selected under this accepted baseline.

## Atomicity, limits and maturity

Schema is closed, offline and strictly typed; float/bool integer confusion, implicit labels,
malformed or newline-suffixed revision/Digest encodings fail closed. Replay requires the
entire exact envelope and returns only the detached historical receipt. A fresh command
uses CAS and revalidates current inputs. Recovery reconstructs the owned snapshot from its
bounded history. Before-commit failure changes nothing; committed response loss replays once.
Decision, local successor/reservation, idempotency and publication intent commit together
in this in-memory oracle. Public views are detached; no distributed CAS or durability is proven.

There are at most 16 accepted commands, 1536 records, 32 CT39 registration events, eight
exploratory reports/proofs and sixteen report obligations per action. An envelope charges
its bounded segments up to 8 MiB and the journal up to 32 MiB. Admission proofs cannot
nest qualification proofs. Existing upstream primitive limits remain unchanged.

Atomic rejection does not retain newly supplied external negative knowledge. Source owners
must keep later cuts complete/current across failed attempts. Real enforcement, full BP03/BP04
and BP05 composition, durable resource ownership and positive selected-target qualification
remain later work. All operation, execution, Credential, physical cleanup, Witness pass,
qualified candidate, public port, formal/business use, Gate and production flags stay false.
