# CT77 private encoding, integrity and failure boundary

All source references keep their native kind/id/revision/Digest. Private invocation,
result and predicate identities use distinct `ct77.*.v1` domain strings and the
admitted JCS encoder. Invocation binds the exact admitted creation request and
initial immutable facts. The versioned witness commits the complete native source
journal under `ct77.native-history.v1`, including every accepted original envelope.
The composite boundary prechecks its own budget before using the admitted JCS
encoder for that complete commitment; it does not enlarge the primitive helper's
independent 64-KiB bound or alter any native encoder.

The result's id and payload Digest are separate domain commitments to the witness.
A mapped CT06 predicate retains its original body fields and normal body Digest;
its id additionally commits the witness-derived result and exact close request
Digest. Complete comparison of the independently issued decision and predicate
prevents a bare satisfied status or an unrelated result ref from substituting for
the selected source cut. This is a private typed mapping, not a new public Kernel
registration, permission service or cryptographic source authentication protocol.

Inputs are exact Python JSON primitives passed to the finite API. Native Schemas
validate their original bodies; private config/event shapes are closed by explicit
key checks, and private witnesses/proofs are recomputed and compared type-exactly.
This API does not parse untrusted text or accept a caller-supplied owner snapshot.
JSON text transport, persistent storage format and public compatibility are not
selected. Recovery accepts the protected config/admission/source config and full
ordered event list, never the cached seal or caller state.

Each new event is first bounded, then staged on a detached owner. The unchanged
native reducer validates and applies the event. Only after the complete candidate
state passes capacity checks are owner state, source history, execution receipts
and composite journal replaced together. A pre-commit fault changes none of them;
a response loss after commit is resolved by exact replay. A native B disposition
is journaled without execution successor/state/publication, and cannot later be
changed to A under its identity. Source transactions precede and survive later
execution refusal. This local model is not a distributed transaction or a durable
storage implementation.

An exact detached seal covers all private config/base/invocation/journal/receipts,
all CT43 owner attributes and the full CT06 state/disposition/decision bindings.
Repeated reads compare the complete view against the seal. Controlled mutations
check the prior seal and only then enter the native reducer; full construction/
recovery replays every original source/execution event and checks all bindings.
The seal is model-private, not an imported trust input. Snapshots/history are
copies. The Python process and protected input owner remain trusted; this is not
an in-process malicious-code sandbox.

Bounds are independent and cumulative: 64 composite events, 2 MiB for each
seed/event, 16 MiB encoded seed plus journal, depth 48, 100000 expanded nodes per
value and 262144 characters per string. Each of the complete retained owner view
and its detached seal has an 8-MiB ceiling, together at most 16 MiB; node limits
apply separately to each view. Native CT43 16 commands, 24-MiB envelopes and
64-MiB history plus every CT11/native Schema limit remain unchanged. A smaller
native or composite limit can reject first; none of these are guaranteed capacity.

The prewalk counts JSON keys, scalars and punctuation; escaped UTF-8 is measured
in 4096-character chunks before whole-value encoding. Cycles, unsafe integers,
floats, unknown Python types and over-depth/over-size data reject. Shared values
count per expanded occurrence, including complete proof histories. Internal tuple
keys/containers are explicitly counted for the retained private owner view only;
wire/API inputs remain JSON. No proof, log or observation is truncated or omitted
for capacity. Byte checks assume exclusive local source/tool ownership and are
not independent binary attestation or an OS permission boundary.
