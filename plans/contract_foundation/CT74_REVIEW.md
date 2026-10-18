# CT74 complete proof-history capacity review

`in_progress / final-independent-review`. Not yet accepted; CT72 remains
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

No-Git final codec runtime also passes 23/23 in8.956s (host0,10.06s), with identical
full/expanded metrics, RSS235569152 bytes and no swaps. Export contains1708 byte-equal
tracked files and no Git object database or copied environment. Both final legacy
measurement-counter suites pass6/6 and both complete-capture audits return0; no second
Chain is constructed. Full raw logs are codec-queue-current/no-git.log,
measurement-queue-current/no-git.log and audit-queue-current/no-git.log below the
owned CT74 evidence directory. Runtime source/fixture/method bytes are unchanged
between tested code and this review candidate; later changes here are result text.

Uninvolved exact-candidate security/reliability and semantic/authority final reviews,
local component acceptance and explicit CT72 adoption remain. Component acceptance
will not by itself accept CT72, durable storage, current domain proofs or the full
Contract/Application.

## Final-review correction in progress

The initial final security review found P2: the lexical scanner counted a decimal
integer as one node before json.loads but did not bound its digits, allowing
unbounded integer construction on bootstrap Python3.9. The semantic review found
0/0/0 within the finite component scope; this does not override the security stop.
The corrected scanner limits token length during scanning (17 integer /5 literal
characters), requires exact safe-integer syntax/range or true/false/null before
json.loads, and rejects floats/exponents and malformed literals before allocation.
A new regression patches json.loads to forbid decoder entry for long, out-of-range
and malformed scalar tokens and tests valid safe scalar boundaries. Current final
24/24 pass in9.138s, host0/10.33s, RSS238911488 bytes, no swaps. The former23/23
logs remain historical evidence and do not cover this correction. Fresh no-Git24
validation and both exact corrected-candidate final reviews remain required.
