# CT45 finite encoding and ownership

## Authority and exact inputs

Accepted r27 member09 owns formal admission, complete formal activation sets and
the explicit initial zero public targets; member12 owns the separate BP05 freeze
and production boundaries. ADR-BP02R3-003-R1 / 004-R1 are pinned with complete
source member hashes and exact excerpts. No package, framework, protocol or
private registry is selected as new platform authority.

`Model(config, history=(), schemas=None)` exposes `apply`, `history`, `snapshot`,
`resolve` and `status`. Config binds one Formal Module Admission Authority owner
key, authenticated Principal actor/scope/lineage, actual CT09 identity database,
policy, clock/epoch and the four local runtime/schema/catalog/launcher hashes.
A changed accepted input or runtime needs new config. The model is a bounded
single-writer oracle, not persistence, distributed CAS or an authenticated gateway.

## Requests and protected current input

Commands are `admit`, `assemble`, `consume`, all with exact formal purpose and the
fixed writer `BP02-FormalAdmission`. Each binds actor/scope, current input source
cut, proof Digest, policy, clock/epoch, idempotency key, expected command head and
exact accepted target declaration. An omitted/unknown target declaration is not
empty; modification, extra targets, wildcard or missing fields reject.

Guards are synthetic **protected bridge premises**, never a public trust API.
Every role has a fixed owner, immutable source reference, command/config/purpose
Digest, validity interval and exact preceding guard head. Duplicate/unknown roles,
wrong issuer or Digest, source equivocation and subject rebinding reject. Omitted,
stale, expired or unknown roles are recorded unknown. Source high watermarks and
complete proof prefixes prevent rollback across accepted commands. A failed local
transaction does not persist new source knowledge; the real source owner must
preserve and reacquire complete current cuts even after failed requests.

Reference equality binds exact kind/id/revision/Digest; references cannot be rebound.
Source subjects bind the whole action data, targets, proof cut, actor/scope/purpose;
authorization binds the entire command. Immutable guard receipts are observations
of another owner, not local issuance of that owner's decisions. The private owner
ids/Digests used by CT39 are verified in its replay and remain adapter-local; all
its domain references retain cross-proof identity continuity.

## Formal admission observations

The subject has one immutable package/content Digest/source, exact Profile vector,
Kernel/Contract, optional freeze and ModuleAdmissionGate references, environment,
license/supply-chain/security/compatibility/evidence references, support/upgrade/exit
policy, scope and expiry. Actual CT09 validates Profile identities; every named
Profile is absent from the accepted public-target declaration and cannot become a
public binding through this request. Empty Profiles do not discharge freeze/Gates.

The optional package proof reconstructs the pinned CT39 owner journal. Only content
registration (`define`, `package`) is allowed; an installation is not a bootstrap
prerequisite. Package files/Digest/length/dependency closure are validated by CT39;
this adapter matches actor/scope/lineage, identity database, package source/content,
license/supply-chain, Profile subset, declared Contract interface and upgrade/exit
policies. A refused registration request retained in history does not count as a
registered package; CT39 does not place that package in its registered records.
Missing proof is unknown; malformed, mismatched or rewritten proof rejects. Replay
proves historical registration only; fresh protected provenance/current inputs are
still required. No source bytes are imported or executed.

BP05 has no applicable freeze/ModuleAdmissionGate verifier here. Both obligations
are unconditionally unknown, independently of the caller's guard assertions or
opaque result references. Thus every well-formed admission request yields an
immutable `formal-admission` observation with `outcome=unresolved`, exact reasons
and per-role verdicts. `admitted` and `denied` remain Blueprint outcomes but are
unreachable in this incomplete-input candidate. This is not a new all-unknown
formal lifecycle definition; later independently planned composition must implement
the real current BP05 readers before any positive or conclusive-negative result.

## Activation-set proposals

An `assemble` request binds one deployment scope, Kernel/Contract/freeze/environment,
Application/Kernel closure, activation-requirements reference, an explicit vector
of required Provider instances, member claims and expiry. Null means unknown;
an explicit empty vector means only a requested empty vector. The requirement and
closure refs are protected private input assertions, not new platform entities or
Gate subjects. Their authoritative completeness cannot be established here.

When the required vector is supplied it must match members exactly, including zero:
no omission, extra member, duplicate instance or sorting-based hidden membership.
Each member claims one package, formal admission and Provider instance, dependencies,
and four exact lifecycle steps. Installation and enabling keep Module Lifecycle
ownership; configuration and activation keep Provider Lifecycle ownership. Steps
bind the same formal admission, package, environment and scope. Enabling links the
installation state; configuration links that state and enabling; activation links
those plus configuration decision/content/binding and its exact instance. Actions,
purpose, kind and issuer are closed. Conflicting reused decision slots, mismatched causal refs,
wrong scope/environment or test-admission refs reject even when source bytes match.
Two Provider members may share the same exact installation/enabling projection;
reusing its reference with different content is a conflict.

These are **request projections**, not copied issuer facts or verified lifecycle
transcripts. The opaque refs retain the current CT39/CT40 reference kinds, but these
projections neither parse nor substitute for their full payloads. Correct shape
cannot prove source truth, currentness or that an issued decision was positive.
Stored revisions append under a stable proposal id and exact predecessor; no
proposal is issued as a FormalProviderActivationSetRevision. `consume` requires the
latest owned proposal and a new complete guard cut; freeze and formal lifecycle
composition remain unknown for both empty and populated proposals. Unknown effects,
revocation and expired inputs are retained as unknown/refused observations, never
converted to a usable set. No domain member is reissued or mutated by this owner.

## Local transaction and bounds

The command head, immutable decision/observation, proposal when present, idempotency
result and untransported publication intent commit together on a staged private
copy. A pre-commit failure changes nothing; response loss after commit preserves
exact replay. A same key with changed envelope, stale CAS or backward clock rejects.
History reconstruction checks owned-state integrity; returned values are detached.
Limits are 16 commands, 16 members/Profiles/dependencies, 32 CT39 proof entries,
4 MiB per envelope, 32 MiB total and 1024 records. Closed schemas use exact integer,
NFC and bounded lexical references; unknown fields and implicit identities reject.

No output grants admission, formal-set issuance/currentness, installation, enabling,
Provider activation, operation authorization, dispatch, qualification, public ports,
Kernel obligation exemption, accepted Contract, Gate, business/deployment/production
readiness or approval. F09/F10/F11, live BP03/BP04/BP05 composition, durable concurrency
and Application remain separate work. No cache, DI container, concrete protocol role,
ProviderBindingProfilePairSet or ConformanceProfile authority is introduced.
