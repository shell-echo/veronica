# Internal finite encoding

The [README](README.md) and [plan](../../../../plans/CT98_RESOURCE_REVOCATION_PROTECTIVE_SUSPENSION.md)
state the complete scope and limits. This is a synthetic private candidate format.

The `ct98.parent-revocation-suspension.v1` proof identity uses admitted JCS over
the complete bounded witness and BP01 predicate body. The witness commits the
whole native request digest, versioned input lock, eleven fixed primitive source
components, original activated fencing/ownership/current parent, and actual native
revoked Resource decision and current negative proof. Those components are the
seven original CT96 bootstrap components, Workspace seed, complete Resource
bootstrap, CT97 input lock and complete ordered outer history. They reconstruct
all producers and caches; no original owned non-JSON tuple-key cache is projected
as primitive Contract data. Native shape/ref/digest checks and full owned-state
seals are separate and remain mandatory.

Protection is a new BP01 predicate projection of governed revocation. It is not
BP03 business authorization, a Lease ref, an old_owner_fenced proof, a result cut,
a source bundle or a physical execution-owner claim. Its protected source prefix
is immutable after handoff; only the detached original native CT58 current owner
accepts the closed protection transitions. The historical prefix is not a second
current writer. Original handling/source_cuts predicates remain protected inputs.

Native A alone records successor/proof/decision/witness provenance. Native B keeps
its full disposition in the original owner and ordered wrapper history, with no
mapping. Duplicate raw events reject reconstruction; exact live retry is historical
and produces no fresh current grant. Missing history reconstructs only that shorter
prefix and cannot resolve a missing successor. Resume, physical fencing and full
observation require independently governed successor work.
