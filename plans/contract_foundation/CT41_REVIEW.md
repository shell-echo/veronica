# CT41 Skill lifecycle and interoperability review

## Current state and verification

CT41 is `accepted / skill-lifecycle-interoperability-slice-closed`, with **0 remaining
slice items**. The final combined candidate received independent security/reliability
and semantic reviews, each **0 Blocker / 0 Major / 0 Minor**; no finding remains open.
The delivery is locally committed and not pushed. Full Contract and Application remain unfinished.

Current and identical-byte no-Git isolated validation each passed **35 tests and 35
fixture scenarios**. Unchanged CT13 **48**, CT28 **33** and CT09 **63** regression tests
passed on this machine. All 405 exported runtime/input files matched the source before
and after execution. Actual nonsymlink paths, the twelve-file whitelist, JSON/AST,
local links and `git diff --check` passed. All validation commands ended; owned temporary
exports and helpers were removed. Final documentation does not change tested runtime bytes.

## Review scope

Accepted r27 member09 common decision and Skill lifecycle/interoperability rules,
member03 exact content/classification, member07 current Skill Safety and mode boundaries,
and ADR-BP02R3-001-R1. Review covered separate logical owners, actual CT13/CT28 consumption,
exact current importer/content/closure/source/mode/access, executable boundary, private/
shared scope, revoke/copy/update/re-import, unknown cleanup, source subject/revision
binding, CAS/replay/atomicity and independent directional mapping components.
Exact candidate identities were supplied in transient review tasks, not as content authority.

## Closed findings

The security/reliability Major was reproduced: reusing one BP04 cleanup observation ref
with changed unknown effects/disposition to clear/complete could remove the installation.
Each observation ref now binds its entire immutable payload, including installation and
observation times; changing it is rejected atomically. A later result needs a new ref.
The regression verifies the rejected rebind leaves the snapshot unchanged and a new
observation can complete cleanup. Independent re-review confirmed closure.

The Minor was stale F08.3 indexing guidance despite CT41 already being indexed. The
current index and continuation entry now consistently identify the completed CT41 and
the next F08.4 planning input. Independent re-review confirmed the stale guidance fix.

## Implementation corrections and limits

A positive proof exceeded the inherited single-value JCS size bound during development.
CT41 binds exact bounded record/request/current/lineage and ordered event Digests, charging
history through the existing CT13/CT28 bounded containers. Upstream candidates and limits
are unchanged. Fixture corrections use stable CT28 context, a separate owner key for the
reverse mapping and the actual wrapped error codes; assertions retain rejection checks.

No authority or scope deviation. External owner authenticity/currentness remains a protected
synthetic premise. Actual CT13/CT28 replay proves finite content/safety consumption, not
real execution or live freshness. Full CT39/CT40 and BP01/BP03/BP04 composition, physical
cleanup, durable publication and cross-instance uniqueness remain later work. Formal
positive admission and protocol compatibility are unavailable; no wire protocol, Credential,
tool execution, recipient permission, platform Gate or production approval is granted.

F08.4 Offering and deterministic selection needs a separate plan locking accepted r27
member09 and ADR-BP02R3-002-R1. No F08.4 implementation is included in this delivery.
