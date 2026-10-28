# CT74 complete proof-history carriage

Unissued private encoding over accepted r27. This component shares complete native
producer history events without changing their content, order, original refs,
lineage or fact owners. It creates no current proof, authenticity, authorization,
Gate result, production approval or domain lifecycle decision. CT72 must explicitly
select the accepted codec and pass its own complete native composition separately.

The capacity-accounting choice is explicit: the old complete-expanded-history node
rule is replaced by a versioned complete stored-envelope rule, plus a separately
bounded full expansion. This is not an equivalent count of the old JSON tree.

| Cost | Ordinary | Closure |
|---|---:|---:|
| Complete stored envelope nodes | 180000 | 200000 |
| Complete stored envelope bytes | 30 MiB | 32 MiB |
| Ordered consumer events | 23 | 24 |
| Complete expanded history nodes | 1000000 | 1000000 |
| Complete expanded history bytes | 30 MiB | 32 MiB |

Stored/expanded depth is at most 96. Each full consumer event and native block
retains the 200000-node / 32-MiB / depth-96 native materialization bound. Native
segment and domain validation limits remain with their original owners. Count all
keys, values, wrappers, refs, metadata, blocks and ordered repetitions. Expansion
cost is checked before copying block content, including every repeated reference.

`codec.context(validated_config)` binds the separately validated full owner config.
`pack(events, context, closing=False)` produces a complete envelope; `unpack` verifies
and restores every original JSON field. Only a list-valued proof.history on an
exact ct72-activation-observation is factored. Its ordered entries reference full
canonical native events in one flat table. Digests bind encoding/context/content;
lengths bind complete canonical bytes. No refs inside block payloads are interpreted.
The complete table is unique, sorted and reachable; refs and event order are kept.
Re-encoding must be exact. Returned data does not share mutable aliases with inputs
or other repeated occurrences. Historical/unknown/failed proof is not removed.

Before the canonical encoder allocates its full buffer, measure counts exact JCS
bytes for every occurrence: UTF-8 and escaped strings/keys, quotes, scalar tokens
and container punctuation. String counting uses bounded chunks; aggregate overflow
refuses before encoding. The pinned encoder must then produce that exact length.
Numeric limits and canonical bytes are unchanged.

`dumps` and `loads` require canonical JSON. Before JSON parsing, loads bounds bytes,
lexical nodes and depth; duplicate keys, malformed/noncanonical values, corrupted
refs, extra/missing blocks, cross-context replacement and collisions fail closed.
`room` uses an equal-length zero context for pure budget computation only. An owner
always uses its real config commitment for persisted carriage and restoration.
Domain integration must stage carriage and state atomically, verify logical view
against decoded carriage, replay the original reducer and preserve reserved closure.
No database, durable transaction, concurrent service or new dependency is supplied.

Use admitted Apple Silicon macOS tools with manual Python -I -S -B:

- `run.py tests`: 26 standalone codec tests, including the complete captured third
  proof, near-limit expansion, resource/corruption/alias and closure-reserve cases.
- `run.py measurement-tests`: six original-counter checks against eleven exactly
  pinned historical CT72 files; no Pair is constructed.
- `run.py audit --capture <retained-directory>`: independently re-count the complete
  original capture and original refusal; no owner reconstruction or new grant.

The last two modes are historical diagnostics and deliberately refuse if those
CT72 bytes change after explicit adoption. Standalone codec tests do not depend on
mutable CT72 sources. All modes verify admitted tools and strict accepted r27;
no environment is copied. The complete 5735246-byte synthetic capture is retained
as a pinned fixture. Its file paths are historical observations, never current
artifact availability or permission to execute them.

`diagnose.py --out <new-owned-ct74-directory>` preserves the original predicate's
result and one actual method. It already measured 189477 nodes / 3411562 bytes /
depth 25 at the third observation; original test remains history-limit ERROR.
Actual reserved closure and reconstruction succeeded. Do not automatically rerun
that known failure. Full raw logs, original pending proof and source checkpoint
remain in owned .checks/ct74-* evidence. See the [independent plan](../../../../plans/CT74_COMPLETE_PROOF_HISTORY_CAPACITY.md)
and [review](../../../../plans/contract_foundation/CT74_REVIEW.md).
