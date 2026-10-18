# CT74 complete proof-history capacity review

`in_progress / shared-history-codec-verification`. Not yet accepted; CT72 remains
blocked and CT73 accepted. The plan explicitly selects a new stored-envelope node
rule and independent complete expansion bound; it does not claim equivalence to
the original expanded-history counter. Single policy owner and all original logs,
proofs and necessary assertions remain. No CT72 consumer bytes have changed yet.

## Original actual measurement

One retained native Chain reached the original third observation. Prior history:
129188 nodes / 2320509 bytes; pending event: 60288 / 1091050. Original combined
shape is 189477 / 3411562 / depth25, with four events before and five pending.
Only ordinary nodes exceed the original 180000 ceiling, by 9477. Native hard codec
still fits. Three producer histories are identical, each 29448 nodes / 535561 bytes.

Original test remains ERROR(history-limit); diagnostic host 0 after 2590.26s.
Actual closure retained the prefix, 129195 nodes / 2320569 bytes, and exact owner
reconstruction/snapshot comparison passed. The complete config/before/pending/after
capture is 5735246 bytes. All fourteen diagnostic/runtime source bytes were checked
unchanged after execution. Raw original log and measurement remain below
.checks/ct74-20261018 and .checks/ct74-20261018-current. Audit independently verifies
canonical full capture, recursive node/depth/stdlib byte counts, original predicate,
complete prefix and all original metrics without rebuilding a Chain.

## New finite codec

Full stored envelope: ordinary/closure 180000/200000 nodes, 30/32 MiB, 23/24 events.
Complete expanded history: <=1000000 nodes, 30/32 MiB, depth96. Each complete native
block and consumer event: <=200000 nodes /32 MiB/depth96; domain/segment checks
unchanged. Flat complete native events, exact config context, canonical byte Digest
and length, closed/ordered/reachable tables, deterministic re-encoding, all repeated
refs charged on expansion, no interpreted nested refs and no mutable aliasing.

Current 23/23 tests pass, 9.311s (host 0); full captured five-event history expands
to 189476 nodes /3411560 bytes and stores 130650 /2341515. The original counter's
extra enclosing shape accounts for one node/two bytes. Full canonical values and
closed original history roundtrip exactly. Near-1M expansion and corruption,
context/collision, preallocation limits, parser limits, closure reserve and alias
cases pass. Pending-sibling lower bounds also prevent stack growth before the node refusal. Final process maximum RSS 235421696 bytes, no swaps, host10.46s. This is finite
fixture/transport evidence, not a current domain proof or CT72 native positive pass.

No-Git final runtime validation, uninvolved exact-candidate security/reliability and
semantic/authority review, acceptance record and explicit CT72 adoption remain.
