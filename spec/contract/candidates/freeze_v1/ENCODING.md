# CT53 encoding and serial boundary

`veronica-ct53-freeze-jcs-v1` uses admitted CT01 canonical JSON and SHA-256.
References preserve kind/branch, owner, logical ID, positive decimal revision and
Digest. Freeze-owned records hash `{encoding, identity, payload}`; upstream
records retain their own encodings and byte-pinned validators. Equal bytes never
merge different authority or identity. Ordered sets use canonical-byte ordering;
the eight Gate predecessors retain the accepted matrix order, not set order.

The offline Draft202012 schema closes command/config/policy/cut shapes. CT49
validates Kernel documents and CT51 validates Gate records. r27 target members and
qualified candidates must be empty. No future GateResult or decision is inserted
into Kernel content. Policy assessments are exact original protected owner input;
the helper encoding is not issuer authentication.

A stream accepts issue/replace/revoke/inspect, with at most 32 journal commands and
4 MiB canonical journal bytes. A current cut contains at most 256 distinct source
slots, including the explicit Kernel reference and the complete supplied proof
and policy source references. Conditions are nonempty, ordered, unique and bounded
to 32. A cut must be exact, same-tick and timely; equal serial contradictions are
rejected and lower serial/revision observations cannot establish currentness.
Unauthorized proposals cannot poison committed proposal currentness state.

Command identity includes every data/cut byte and the expected owner disposition;
authorization binds the config and complete request. Same-key changed-envelope
replay fails; identical replay returns historical output without re-executing
publication or proving present use. Every mutation is staged before state swap.
The two crash hooks represent precommit failure and a lost postcommit response,
not real storage crash recovery. History reconstruction is structural consistency,
never authentication or a new current proof. Public reads return detached copies.

New live use requires the latest inspection receipt at its exact tick, unchanged
owner head, no known invalidation, and a fresh actual CT52 GateAdapter consumption.
Inspection rebinds the same original GateResult to a new current Gate receipt;
another GateResult needs a new decision proposal. Positive support and proof
expiry bounds are retained explicitly. Null Gate/policy inputs are unresolved.
An invalidated positive decision never becomes current merely because a later
inspection is positive. The publication intent carries exact empty activations
and remains `untransported`; its narrowing disposition does not assert cleanup.
