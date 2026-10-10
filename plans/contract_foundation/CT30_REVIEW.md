# CT30 review and validation

The initial security/reliability review found 0 Blocker / 1 Major / 0 Minor;
semantic review found 0/0/0. The Major concerns unchecked owned records during
historical Inbox resolution, publication retry and knowledge aggregation. A
corrupt successor could yield a false completed receipt; a corrupt attempt could
make a possibly dispatched non-idempotent publication look safe to retry.

The first concentrated correction reconstructs the complete bounded command
history and compares every derived fact/index with exact typed equality before
any public action, replay or knowledge read. It rejects partial/lost transactions,
corrupt observations, current-head/watermark/dedup/cache damage and Boolean/integer
confusion. Valid historical receipts remain resolvable after legitimate successors.
Corrected current/no-Git validation and independent reviews are pending; no final
acceptance is claimed.

The admitted environment and unchanged CT02 regression passed 33 tests in this
slice. Earlier current/no-Git 49-test/49-scenario success did not cover the Major
and does not serve as corrected acceptance evidence. No real transport, durable
store, service, authentication or full owner composition was exercised.
