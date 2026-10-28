# CT39 finite encoding

## Authority and protected boundary

This is an unissued local encoding of accepted r27 member09, not a new authority or
Gate. `config.inputs` binds the accepted Blueprint tuple and the actual launcher,
oracle, schema and catalog bytes. Config is protected and immutable: one authenticated
CT02 tenant principal, exact lineage/scope, environment, managed location, Module,
policy, clock/epoch, CT09 identity database and synthetic test context. CT09 compound
validation resolves exact namespace allocation, Port, revision and Profile with
scope contraction. It does not create a public target or qualification.

The input bridge is a **protected synthetic premise**, not a public JSON trust API.
`module-input` rows attest complete current role predicates for the full command and
config Digest. They bind role owner/authority, purpose, exact source revision, previous
role head and validity. Admission means the separate Test Admission Authority's current
positive exact decision for this fixture/limits/cleanup context. Independent current
BP03 authorization remains required. Positive provenance covers the exact package's
source, signature if present, and review references; it does not come from file hashes.
Other BP03 roles own credential, security, isolation and data predicates. BP04 owns
physical, fencing and cutover inputs. No owner gateway or completeness acquisition is
implemented here; callers cannot make arbitrary untrusted claims authoritative.

Rows are immutable; source identity is fixed per config/role, versions cannot roll back
or equivocate. Each admission source also binds its immutable exact package/Contract/
configuration. Each provenance source binds its exact package, including the package
Digest's source/signature/review closure. Fresh bridge rows cannot rebind those subjects;
another subject needs a new current source. Other role sources are protected policy/
owner input bases; their per-command predicate rows still bind the entire request. A fresh row referring to an older known source is unresolved, even if it
says permit. Missing/expired/unknown required inputs dominate refusal; a complete
conclusive negative cut is denied. Malformed bindings, duplicate current roles or
same-reference equivocation are rejected transactionally. Rejection retains no newly
learned external knowledge; a real adapter must refresh its protected complete cut.
Formal lifecycle positivity is unavailable regardless of supplied claims: the necessary
accepted Gate semantics/Contract do not yet exist. Cleanup reconciliation is a separate
non-grant action; it cannot turn a formal chain positive.

## Content and immutable identity

Definitions include consumers, exact CT09 surfaces, required host/Contract interfaces,
supported dependency revision sets, Principal scope and upgrade/migration/exit/security
policy references. All sets are explicit and canonically ordered. Definition revisions
append serially. Package identity is `(module_id, revision)`, immutable even when the
package is not installed. Package versions bind exact definitions; no numeric ordering
implies compatibility. Registration can preserve old definitions/packages without
making them currently installed or usable.

The inert content manifest is at most eight files, each at most 1024 bytes, no more than
8192 total and within the protected test byte limit. Lowercase hex encodes exact bytes.
Each file binds SHA-256 and length. Sorted path/Digest/length objects (excluding hex)
form the JCS SHA-256 content Digest. Paths are ASCII relative segments without empty,
`.` or `..` segments, case collisions or file/directory collisions. No extraction or
filesystem operation occurs. Package total length is the sum of exact file lengths.
Source/license/integrity/supply-chain refs and optional signature have distinct kinds.

Protected dependency metadata rows declare exact `requires` edges. Every direct root
must be in its definition's explicit supported set; every reachable row must exist
with matching Digest, with no cycle, duplicate edge, extra row or omitted dependency.
This proves finite metadata closure, not downloaded dependency integrity/installation.
The dependency graph may share a node. No solver, implicit range or latest fallback.

## Requests, state and local transaction

Every request carries issuer, authenticated actor, scope, environment/location, purpose,
policy, clock/epoch, action and full action payload, idempotency, exact command predecessor
and monotonic integer time. In addition to the command CAS, definition updates bind the
exact previous definition reference (or absence), and lifecycle intents bind the exact
old installation reference (or absence), preventing same-binding reinstall ABA.
Config and full request bind all input rows. Schema is closed;
integers exclude integral floats and booleans; reference revision/Digest lexical ends
are strict. At most 64 committed requests and 1024 owned records are modeled.

`apply` stages a complete copy, commits decision, local successor, replay receipt and
`module-publication-intent` together, then returns. Before-commit failure changes nothing;
after-commit response loss permits exact historical receipt replay. Changed payload,
inputs, expected predecessor or clock under the same idempotency identity rejects.
An exact replay is never fresh permission; `consume` needs a new current input cut.
There is no broker, database, durable process recovery or distributed transaction.
Owned state is reconstructed from the complete bounded history before public operations;
changed records, heads, config, source cuts or replay receipts fail integrity checks.
Returned values are detached copies.

`define` and `package` issue registration decisions after current authorization.
Package input metadata may be retained as protected observations even when registration
is denied; that does not register or install the package. Published immutable local
records are distinct from physical presence.

`begin` binds operation (`install`, `uninstall`, `upgrade`, `rollback`), target
package/Contract/configuration, exact old binding or absence, and explicit rollback
target. Complete positive current inputs create a pending intent and reserve the path.
Each new intent requires a strictly newer current BP04 fencing source. Pending intents
block new intent identities even if a caller changes packages. A negative decision does
not replace an installed fact. An authorized uninstall/upgrade/rollback intent clears
new-use enablement before drain. `pending` is a local intent result, not an installed
ModuleInstallationDecision.

`finish` consumes a BP04 physical result bound to that exact pending intent, entire intent
Digest, current fencing, observation/expiry and current protected physical-owner cut.
Success requires clear effects, complete cleanup, proven no-dual-writer state and the
operation's required physical state. The same purpose admission identity must remain
current from intent through installation and enablement. Uninstall binds the installed
admission identity historically and instead requires independent current cleanup
authorization, physical/fencing and retained-data inputs; revoked admission/trust does
not have to become positive for deletion. Missing/unknown effects yield
unresolved and retain the reservation even when another predicate refuses. Installing
or upgrading commits an `installed` record; uninstall commits absence only with separate
current retained-data disposition. Unreachable resources cannot imply absence.

`reconcile` consumes the same bound physical result but independently requires current
cleanup authorization, physical/fencing and retained-data inputs. It does not require
revoked admission to become positive. Proven removal releases the path; proven old-binding
unchanged aborts an upgrade/rollback while preserving its old installation **disabled**.
Unknown cleanup stays reserved. Reconciliation never creates a new installed or enabled
record. This finite profile requires the pending intent's fencing to remain current;
recovery after loss of that fence needs a separately designed BP04 recovery composition.

`enable`, `disable` and `consume` bind the exact installed decision and admission.
Enable consumes fresh admission/trust/credential/security/isolation/data/authorization.
Disable requires current authorization and clears enablement immediately; it does not
claim physical cleanup. Consume supplies only a fresh test lifecycle predicate and needs
an existing enabled state and fresh inputs. A current negative or incomplete enable/use
cut withdraws new use. Historical installation/enable references in `status()` are facts,
not a current authorization predicate; only a new consume request evaluates current use.

Upgrade/rollback require exact old/new package, Contract and configuration, migration,
compatibility and no-dual-writer inputs. Upgrade names the old package as rollback target;
rollback names a previously installed target package. Every new operation requires fresh
fencing and fresh source predicates; restoring package bytes cannot restore prior trust,
credentials, grants, visibility or an old fencing token. Neither CT33 resource outcomes
nor CT36 operational outcomes are relabelled as Module physical proof.

## Limits and non-grants

All source/physical results are protected fixtures. Positive admission includes the
separate owner's complete requirements as a premise; this candidate does not implement
that authority, enforce limits in an actual process, authenticate signatures or validate
real cleanup. `registered`, `pending`, `uninstalled`, `reconciled`, `usable` are local
encoding results, not new platform-wide lifecycle enums. Actual installation facts use
`installed`; negative decisions use `denied` or `unresolved`; enable decisions use
`enabled`/`disabled`/`denied`/`unresolved`. Formal admission stays unresolved. No result
grants Provider activation, code execution, final operation authorization, public Profile,
qualification, accepted Contract, platform Gate, deployment or production approval.
