# Encoding and bounded restoration

Use the original admitted JCS/ref/Schema tools. Exact refs include kind, identity,
positive revision and Digest; caller fields never choose an alternative current.
Commands hash `[ct122.workspace-use.v1,request]`. The full original native merge
envelope Digest remains distinct from the exact merge request Digest. Source
commitments hash each raw segment independently; they are provenance commitments,
not authentication or global absence evidence.

The closed event Schema accepts use and revoke only. Use names work/active/full
merge, expected lifecycle, Lease/Binding refs, generation/Token/Resource/holder
and ownership. Revoke names the same current resource inputs without a new work
request. Closed distinct BP03 authorization payloads bind command/key/source/input
locks; use additionally binds credential, policy, authentication and nine named
boolean predicates. Runtime requires every predicate and current/allowed positive.

Source preflight retains CT121's original maximum16 segments and at most five
mixed entries (four native, exactly one admission). Add at most two BP04 events:
maximum23 raw segments. This is a structural maximum, not a claim that every
maximal cut is semantically eligible. Original BP04 prefix events must canonically
match the supplied source; they are not another enlarged source budget.
Each raw event, normalized journal entry and owned field retains the native
64KiB/depth/node/string limits. Counts and raw bounds precede copies/reconstruction;
aggregate sources are not flattened into an enlarged admission object.

BP04 history is exactly the original claim/plan/allocation prefix plus zero,
one or two actual new operations, at most one of each. Replay calls the real
producers and requires one new journal entry per event; duplicate historical
entries and missing/reordered necessary predecessors reject. A valid earlier
prefix represents another protected cut, not detectable global truncation.

Typed integrity seals include all inherited and new owned fields. Original
scope/allocation checkers retain their two/three-event budgets; each extension
validates its additional fields and raw journal separately. Mutation of a live
owned field rejects before an operation or exported observation. Returned values
and constructor inputs are detached. Before-commit faults preserve prestate;
after-commit faults preserve committed facts, obligations and historical retry.
These are local in-memory serial simulations, not a durable transaction proof.
