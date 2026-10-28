# WorkOrder observation v1 — unissued finite candidate

This explicitly selected CT79 entry extends the unchanged CT61 owner composition
with a distinct WorkOrder snapshot/event reconnect profile. It preserves the
native WorkOrder identity, open/closing/closed and committed outcome; an AgentRun
projection is a different type and remains governed by the original API.

Only native CT58/CT06 transitions create execution facts. Actual CT30 source
commits and incoming final receipts precede current client progress. Reconnect is
read-only and rechecks all independent native predicate roles before reporting
either a current result or a publication gap. Nothing here grants execution,
result use, installation, deployment or production rights.

See [encoding](ENCODING.md), [independent plan](../../../../plans/CT79_WORKORDER_PUBLICATION_AND_CLIENT_RECONNECT.md)
and [review record](../../../../plans/contract_foundation/CT79_REVIEW.md).
Use the existing admitted `tools/contract` through `run.py tests` with an isolated
host Python (`-I -S -B`); `smoke` selects three overlapping core methods.

One same-Principal existing WorkOrder, fixed native slots and the protected prior
baseline are selected. The new view describes only its exact WorkOrder source;
it does not assert current root/descendant progress or consume CT77/78 results.
Authentication, real transport/persistence, external latestness, physical cleanup
and general late-dispute blocking remain outside this finite candidate. No full
Contract, Application, Gate or production maturity conclusion follows.
