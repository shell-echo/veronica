# CT62 explicit migration and current recovery cut encoding

## Profile and owners

One actual CT34 Model with one source-to-target migration and one protected CT07
suspended execution/checkpoint. Require same Principal, actor and purpose, non-null
Context, unchanged checkpoint Context/History/Workspace references and the exact
current suspended revision and current selected cuts. Context/History/Workspace contents remain
under BP01/BP03 ownership. CT07 supplied predicates remain authenticity, completeness
and currentness premises; every required proof is checked by original CT07 validate.
The adapter never creates a permit, applies execution or claims a checkpoint.

CT34 owns migration decisions/observations and replays its typed whole journal on
reads. Its actual recovery_input requires latest unique succeeded decision, exact
current observation cut, current positive five guards, no backpressure and exact
target fence. CT33 alone owns handoff/Lease/fencing; CT34's protected handoff is
explicitly still a premise, not an actual CT33 producer join. Real authentication
and global token revocation are not proven. Serial source ownership is a premise.

## Domain-separated references and association

Every projection is `record(kind, 'ct62:' + digest([kind, material]), material)`;
its reference has a distinct kind/identity/Digest from native references. Provider
material includes the exact native Provider Binding/configuration pair. Lease and
fencing material includes exact native resource, scope and the complete native
Lease/generation/token tuple. Output kind participates in identity and Digest;
old and target fences cannot alias. This projection issues neither a Lease nor a
token. Native source/target references remain inspectable in the returned binding.

Native CT02 identity tuples map to CT07 lineage labels by deterministic identity
commitments; the operation actor separately commits the complete native actor.
These labels are an encoding correspondence, not a new Lineage Authority decision.
The actual CT34 constructor verifies native lineage/actor/scope; supplied BP01
checkpoint/original/suspended lineages and each non-null current Context/History/
Workspace container lineage must equal the exact four-field projection. Same Tenant
alone is insufficient for these selected container heads. Individual content sources
retain their original provenance and independent protected reading predicates.

The config source-cut is the domain-separated reference committing the complete
Context dependency closure (exact rows plus external refs). Recovery-input commits
operation/resource/Artifact, scope/actor/purpose, exact checkpoint/suspended refs and
full closure. All checkpoint fields, plan/step/effects and source state participate.
Changed association cannot reuse that config. Current cuts are checked at every read;
this finite profile rejects changed checkpoint cuts rather than guessing a migration
or automatically replacing an input. Optional fields retain explicit null values.

## Current native projection and read

`prepare(owner,database,request)` constructs the projection for a protected trusted
caller; migration must be required and unset. No preexisting CT07 migration row is
allowed in that base. This is a binding proposal, without authorization/continuation
or a freshness promise; the caller must supply independently owned CT07 proofs.

The projection identity commits the complete actual CT34 config, current command
head, native decision row, all current migration observations/guards, exact handoff
row and complete history Digest, plus the mappings and checkpoint association.
The closed CT07 migration payload carries exact source/target bindings, checkpoint,
Context source-cut, target lease/fencing, succeeded and reconciled. Richer native
fields are committed in the projection identity and separately returned in binding;
no native row is rewritten as a CT07 owner fact.

`recover(owner,envelope,expected_cut)` reconstructs the original base, calls prepare
again, compares the single exact managed projection and expected cut, then invokes
actual CT07 validate. No standalone supplied migration row can substitute for live
native consumption. Before returning anything, the full current proof chain is
checked and each exact issuer/role/request has one current assertion: extra negative
or duplicate-positive current assertions reject rather than being ignored. Expected cut binds native material, migration/request and full
BP01 source closure; it is a stale-read comparison, never a currentness authority.
The native cut is checked again after validation to detect source drift in this
serial model. Repeat calls are fresh checks, not cached successful permissions.

Late observations, new negative guards, changed native command head, unknown/failed
migration or missing/corrupt members invalidate old reads. A new successful native
reconciliation needs a new projection and reissued request-bound proofs. Exact
native retries preserve history and do not issue new grants. Input/output objects
are detached; recovery reads change no native/BP01 owner state. Pending effects
stay pending; no resend, usage, terminal, physical delivery or maturity is inferred.

## Limits and input checking

Input, output preparation and native binding material each have a 64 KiB canonical
bound. Existing native count/schema/history limits apply unchanged. All transitive
reuse code/schema and smaller candidate artifacts are pinned before loading; the
unrelated large CT57 trace is not executed here. Complete original tracked bytes,
including that trace, are preserved and verified before/after final tests. The
launcher checks admitted original tools and complete accepted r27; no dependency,
tool or upstream schema is changed.

Actual CT06 unique continuation/claim/CAS, changed-cut recovery, non-migration or
provider-less profiles, CT33 handoff, real protected-source authentication, durable
currentness and complete Contract/Application are independent remaining work.
