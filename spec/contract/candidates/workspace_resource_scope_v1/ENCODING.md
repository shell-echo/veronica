# Private scope encoding and protected-input boundary

The private unissued version is `ct117.workspace-resource-scope.v1`. JCS, reference framing,
strict JSON primitive validation and identity labels reuse CT07/CT02/CT01.
No Provider-private process or framework identity becomes a platform fact.
The closed [Schema](schemas/workspace_scope.schema.json) covers command,
authorization and produced scope/publication/result structures.

Producer input is exactly `{seed, fork}`. Each primitive segment is checked under
the unchanged native64KiB/depth32/node/string budget before copying or native
construction. The selected Workspace is absent from the seed and must be the
actual `forked` successor. A claim envelope is independently bounded64KiB before
Schema/JCS/copy, with exactly `{request, read, authorization}`. No additional Run,
holder, key/configuration selector or alternate receipt field is accepted.

The request contains operation `claim-workspace-scope`, idempotency, null expected
scope predecessor, exact Workspace reference, Resource and resource-lifecycle
policy references, actor, purpose and complete native-read Digest. The fixed
authority/boundary and full source Workspace lineage determine the namespace;
Workspace head revision and arbitrary command/configuration fields are excluded.
This finite source has immutable Workspace lineage and no lineage remapping.
Native full identity/record/current sets, actor/purpose/target/head, sharing,
handling, authorization and other native read predicates remain mandatory.

Claim authorization is a `workspace-scope-authorization` record from protected
BP03-Authorization input, with stable per-key identity, positive revision, exact
key, whole command Digest and complete seed/fork basis. It must assert current
and allowed independently. Its record bytes are integrity-checked, but their
Digest/current marker alone is not authentication or proof of global latestness.
Untrusted supplied predicates cannot satisfy this component's protected-input
premise. No auto-permit constructor or BP03 issuer is provided.

An applied scope record binds exact component/architecture input locks, issuer,
key, generation1, null previous scope
claim, Resource, policy, actor/purpose, actual Workspace, complete source basis,
read and native-check Digests, command, authorization and publication identity.
Its identity uses only the stable namespace; payload changes cannot create an
alternative slot. A separately committed-in-the-same-model publication record
references that exact scope fact and remains `not-sent`. Null previous means
initial namespace claim in this protected finite model; it does not assert that
an external Resource or Lease is absent.

The distinct `plan-workspace-resource` envelope retains the claim's request fields
and adds `scope`, which must be the exact owned namespace current. Resource,
policy, actor and purpose must match its payload. Its separate
`workspace-plan-authorization` input has a distinct per-key identity and binds
the planning command, source basis, current and allowed status. It cannot be
replaced by a namespace or native-read authorization. The complete native read
is validated again against the unchanged owner-produced fork and source closure.

The initial lifecycle record has kind `workspace-resource-lifecycle`, a stable
same-key lifecycle identity, generation1/null previous and `state=planned`,
`scope=<owned namespace ref>`, `lease=null`, plus the same closed authority/input/
source/command/authorization/publication bindings. Namespace and lifecycle
payloads share one Schema definition of these common bindings. Planning commits
its record/current, idempotency and unsent publication in the same existing BP04
owner transaction. The original namespace fact/intent remains immutable; the
publication view selects the latest intent. The two operations share one request
idempotency namespace, so cross-operation reuse conflicts.

`pending_basis(scope_ref, lifecycle_ref)` requires both exact owned current
references and returns the actual records, key, expected planned predecessor,
null Lease and all-false grants. It refuses an unplanned scope or caller-selected
predecessor. This read-only basis is not a BP01 assignment or global currentness
certificate. Namespace current alone never supplies lifecycle/Lease absence.

Scope/current, idempotency and publication commit in one BP04 model step. Cross-
authority source reads remain references/validated inputs, never hidden joined
transactions. Exact request replay returns `historical=True` after current input
validation, without a second commit or fresh permission. A different request at
the same idempotency or any second mapping/planning rejects. At most two applied
events are allowed, ordered claim then plan; restoration takes the complete
primitive command journal, not outputs, cached heads or claimed scope facts.
History container/type/count is checked before replay, with each event preflighted
under the unchanged native64KiB/depth/node bounds. Owned history is similarly
checked per event; other existing per-field bounds remain. All returned objects
are deep detached.
Owned-state comparison reuses the native canonical bytes already produced by
primitive preflight, so JSON booleans cannot alias numeric generation/grant values
through Python equality. No additional serialization pass or stored cache is added.

No actual Workspace mutation, CT33 journal, Lease issuance, pending assignment,
Run transition, transport send, physical fencing or Kernel/Core promotion occurs.
Later producers must consume the owner's exact key/current claim, independently
consume this exact planned predecessor and establish BP01 ownership/operation scope,
and retain all current authorization and enforcement obligations from accepted r28.
