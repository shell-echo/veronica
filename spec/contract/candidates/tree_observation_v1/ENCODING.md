# CT80 fixed-tree read encoding

`Model(execution, database, config, inputs, tree_inputs, history=())` retains the
original CT79/CT61 bootstrap and complete event journal, adds exact CT80 inputs and
selects exactly a root plus one direct child. Native `children` binds role->run;
required/optional result roles both remain part of the tree. Root-only, deeper,
missing, foreign or new-slot profiles are outside this entry. Original writers,
mutations, native limits and public APIs keep their bytes and scope.

The expected cut binds actor/scope, CT80 inputs, exact topology and all three native
current source references/full-row canonical Digests/lengths. It also retains the
original independent WorkOrder and both Run observation cuts, including each route,
source sequence, complete event references, final receipt/watermark and a Run's
exact historical WorkOrder dependency. A newer WorkOrder need not be the revision
embedded in an unchanged Run projection. Current WorkOrder delivery is independently
required; no receipt substitution or global sequence is introduced.

`tree_view()` returns construction views plus that expected cut and a private
whole-tree request. The request binds the original actor reference, exact
`observe fixed execution tree` purpose and a `tree-observation-cut` reference
committing the complete cut. This reference is a private fixture request commitment,
not a formal domain fact, Kernel type, authorization issuance or new source owner.

The caller independently supplies complete ordered native predicate rows for that
whole-tree request. CT80 reuses the original CT07 predicate database schema,
request/dependency Digest rules, owners, currentness, ordered upstream links and
`proofs` verifier for every native reconnect role, including handling/authorization.
The group database contains exactly the selected current predicate rows, with no
extra conflicting assertion or missing member. The private request shape is exact;
it is not claimed to be an original public CT07 reconnect request. These group
predicates are protected normalized owner inputs, just like original node predicates;
no real BP03 authorization/handling producer or authentication service is joined.

`reconnect_tree(envelope)` accepts exactly `version`, `cut`, `authorization`,
`workorder` and ordered `runs` (root, child). Each Run member has exactly its native
run identity and complete node envelope. Validate JSON/resource bounds, exact cut,
coverage and group predicates first. Then call actual original WorkOrder and both
Run reconnect validators, preserving every independent native predicate and source/
event/receipt condition. All nodes are checked before returning an unresolved
delivery result; a denied/unknown later predicate raises even if an earlier route
is pending. Omitted optional child, wrong order, altered source, stale cut, foreign
scope, substituted envelope, conflicting predicate or incomplete events reject.

Recheck model integrity and the complete source/delivery cut after node reads.
An actual intervening WorkOrder-only transition remains committed but prevents a
mixed cut from qualifying. Any delivery gap returns `tree-publication-gap`, node
gap labels and null cut/sources/WorkOrder/Runs. No partial qualified tree is returned.
On success, return the complete cut/commitment, the original WorkOrder read's source
row, original Run projection rows/references and a fixture-only joint-current flag.
Do not export native Run grants/accounting/criteria/result fields absent from those
projections. All other grant/individual-observation flags remain false. Cursor gaps
may converge only through complete native governed chains. Repeated valid reads
create no receipt, history event, native fact or permission.

Read input accounting is explicitly segmented. The control document contains
version/cut/ordered Run identities; the whole-tree predicate envelope and the three
native node envelopes are each complete. Every segment retains the original
64-KiB JSON/structural/canonical limit. Count each complete segment plus exact
outer framing: 17 bytes for authorization key/comma, 13 for WorkOrder key/comma,
12 for each Run envelope key/comma. The full outer JCS length is capped at 327808
bytes without flattening it through a native single-document bound. No field,
proof or repeated occurrence is omitted. All original row/event/journal/state limits
remain; accepted native mutation history does not guarantee read capacity.

CT80 inputs and fixed membership are part of verified typed state and full
bootstrap/journal reconstruction; divergence rejects without repair. Inherited
source/consumer before/after-commit windows preserve their original meanings and
historical replay never becomes a fresh joint observation. This is a protected
serial-owner finite model, not distributed snapshot isolation or proof of production
currentness/concurrency/durability. Source authenticity/completeness and external
predicate currentness remain protected premises. CT78 result consumption, physical
effects/cleanup, arbitrary trees and full Contract/Application/Gate remain open.
