# Endpoint-local private encoding

The source is exactly source/inputs/history. The actual pinned Dispatch constructor
validates/replays its full Resource source and original history. Exactly one initial
Dispatch claim is required. This model derives stable key, admission/attempt,
endpoint and initial logical generation/token from the owned original basis;
no caller-selected namespace/configuration/hash supplies a parallel authority.

The journal has at most2 entries, at most one accept-cleanup-at-endpoint and one
install-cleanup-endpoint-fence. Each entry stores event, complete Dispatch and
Resource histories, three independent reads, own read and exact result. Native
Dispatch max4/1MiB-per-entry and Resource max8/native64KiB/depth32 checks are reused.
Each local event/read/result and each foreign read is independently native64KiB/
depth32; the combined entry stays within5MiB. Ordered identifiers hash independently
native-validated parts, retaining their field structure/order without digesting an
oversized concatenation or lifting primitive limits. Full raw evidence is retained
and replayed, not replaced by its Digest. Foreign reference namespaces are never
flattened into the local own-reference cache.

Each method checks typed canonical seals. Public values detach. Own current read
binds command bytes, key/source/inputs/endpoint, local watermark and both claim
states. Native CT138 own-read purpose separately binds both complete Resource read
proofs and its current claim/knowledge cut. Actual Resource admission/current and
cleanup basis getters enforce independent purposes. Source and complete original
prefixes are verified against actual model types. Digests and sealed objects do
not authenticate global current heads or actual producers.

Fresh accept checks exact current native joint basis, original admission/Binding/
full command/actor/endpoint/scope/route, unchanged original Resource owner cut,
negative current lifecycle/Lease refs, original generation/token and no later
endpoint watermark. No prior Dispatch observation/resolution is allowed in this
initial profile. Endpoint-stage final BP03 effect, identity/coverage and BP02 route
proofs have distinct kinds/purposes and full current basis Digests. They cannot be
replaced with earlier Binding/admission/Dispatch records. BP02 aggregate means a
protected conjunction over independently checked respective owner facts/authority/
currentness/applicability/eligibility/configuration and cross-reference bounds,
never a combined issuer. Expected-payload helpers are not authentication issuers.

A fence installation requires a different protected current scoped source/policy
assertion and all native/own reads, matching actual current Resource values with
a strictly greater token and nondecreasing generation. Only one install is allowed.
Initial/local watermarks model ordering only; they prove no actual physical
installation, exhaustive endpoint set or former-holder quiescence. Missing/partial
coverage input rejects, rather than weakening that premise.

One local staged commit writes its own immutable modeled acceptance or fence,
unique operation/idempotency claim, local refs, ordered entry and unsent intent.
The acceptance is in-flight and effect unknown; the fence records only a local
watermark. Before-commit failure changes nothing; after-commit response loss keeps
all facts. Exact replay requires current independent native/own reads but returns
history without revalidating old effect permission as new authority. Later Resource
restrictions/fences do not erase accepted history. New identity, cross-operation
identity collision, changed bytes, duplicate/reordered/tampered history or budget
excess rejects. No foreign owner is written and no effect callback exists.

All results are modeled_only; all physical acceptance/cleanup/fence/call/retry/
reuse/work grants remain false, orphan retained, globally_atomic=false. Endpoint
acceptance is distinct from Dispatch technical outcome and protected-runtime
physical observation. Resource alone may later reconcile under its own complete
source and lawful handling protocol. This candidate is no physical proof, issued
Contract, complete pause or Application/production/performance qualification.
