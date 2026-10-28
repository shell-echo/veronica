# Resource fencing input and state encoding

`ct97.parent-resource-fencing.v1` is a separate finite profile over the exact
unchanged joint-source and Resource Lifecycle inputs pinned by `pins.py`.
`contract_inputs()` commits its own runtime/launcher/pins, joint contract lock and
native input map. Native loaders check transitive source/schema/fixture pins.
Digests of primitive inputs use admitted canonical JSON; complete owned state
uses the original bounded traversal, including tuple-key caches. Schema mechanics
are excluded from native state exactly as in the original owners.

A construction has exactly `context`, `parent`, `workspace`, `resource`, `inputs`
and optional ordered `history`. Context is genuinely issued; Workspace starts
from a complete seed and receives one real fork/read. Parent keeps the original
successful required child, Handoff wait and current authorization history. Its
first root activation must already contain the computed fencing ref, BP04 proof,
committed native decision and proof inputs. An old unanchored prefix is invalid.

Resource bootstrap has exactly `config`, `history`, `intent`; history is exactly
native plan then activate. Intent fixes version, the closed activate/continue-wait
operation pair, WorkOrder/Run IDs, raw scope/actor and purpose before resource
creation. Its digest equals protected Resource config.payload_digest. It contains
no future execution or Lease refs and grants no permission. Resource subject is
platform-technical-operation. Complete native config commits resource,
Capability/Profile/Provider/configuration/policy/holders and lineage independently.

The typed fencing record payload contains version, complete input lock, intent,
complete Resource bootstrap digest, full config/history source basis, actual
Lease proof and actual native check_use result digest. Its ref uses kind fencing,
ID prefixed ct97, revision1 and the exact payload digest; it never aliases a Lease.
Activation witness binds the whole activation request and that producer record.
Continuation witness additionally binds the exact current parent predecessor,
original BP01 ownership label, committed activation ref, unchanged anchor and
fresh complete Resource source basis/native consumption. The versioned BP04
predicate binds the whole request and whole witness. It cannot replace the
separately versioned CT96 source_cuts or original predicates.

Events are closed shapes: Resource `{kind:resource,envelope}`, original owner
observation `{kind:source,event}` (context/parent/workspace only), and continuation
`{kind:continue,event,fencing}` with the exact original CT96 continuation event.
Only continuation may invoke the parent execution writer. Prepare and apply stage
full owners; apply repeats current-use and exact witnesses. The joint mapping and
fencing proof must both be inputs of the same single actual parent successor.
Outer identities namespace the original identities; exact retries return detached
historical/no-grants results, conflicting payloads reject. Native replay hidden
inside a fresh outer event rejects. Ordered recovery must append every event.

There are38 fixed complete segments: all35 original joint segments, full Resource
state, full Resource bootstrap and outer control. Full journals, claims, mappings,
locks, counters, all native caches and nested seals are retained. Aggregate16MiB
plus a separate equal seal budget; each segment uses original100000 expanded
nodes/depth48/string262144 checks. Event2MiB; outer journal64/16MiB including raw
bootstrap; Resource commands8 after initial2. Bounds precede copying/digesting.
No dynamic splitting, selective authoritative state or silent truncation occurs.

The resolver replays full raw input/history and returns only historical provenance
for an exactly mapped original result cut. Original result cut is preserved;
Resource/joint proof namespaces do not become an original complete Run source
bundle. Unknown complete Lease collection, physical ownership/attempt and other
source dimensions remain explicit, with every permission/grant false.
