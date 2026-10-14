# CT57 r27 foundation compatibility bridge

Unissued finite Contract candidate. The sole current architecture is the exact
[accepted r27 package](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/README.md)
selected in the [plan](../../../../plans/CT57_FOUNDATION_COMPATIBILITY_AND_TRACE.md).
The launcher strictly verifies that selection and separately verifies the explicit
r26 comparison package. No latest alias, Git object or historical plan resolves
current meaning. Original CT01–CT56 bytes and dependencies remain unchanged.

## What is bridged

CT01 identity/reference and CT02 lineage/scope/actor retain their finite encoding.
CT03 projects r27's audit/admission/tier tables. CT04 gets an explicit new r27
catalog and writer boundary: Admission belongs to BP03 Authorization Authority
(admission role); Execution belongs to BP01 Execution Authority. CT05 gets a new
r27 source catalog and exact target declaration. Its empty public-target baseline
still requires all seven Kernel obligations. Equal member09 bytes do not make an
r26 declaration acceptable at the r27 boundary.

The 304 original fixture vectors execute under these explicitly declared adapters.
Only pinned offline CT04 writer labels/changed source rows and CT05 exact target
declarations are migrated. The runtime predicates do not translate old callers.
The original 159 unit tests remain the old candidates' regression suite, not r27
conformance by relabeling. CT57 also executes fourteen selected CT14 tests: thirteen
exercise the creation boundary that consumes through CT14 Model → CT06 Machine,
and one ends at BP03's unresolved admission decision. They cover separate owners,
current admission, failed creation, one-time consumption, competing identities and recovery/replay.
Those models still use protected fixture observations and serial in-memory state.

[TRACE.md](TRACE.md) describes the source-unit and reverse artifact inventory and
its explicit downstream gaps. [BRIDGE_TRACE.md](BRIDGE_TRACE.md) traces the new
adapter changes to fields, predicates and positive/negative tests. Source table
preservation is distinguished from behavioral validation. Every undeveloped
consumer remains a gap; this graph is not a proof of full Contract conformance.

## Run

Use the already admitted Apple Silicon macOS tool tree; install nothing here.
All manual Python starts use `-I -S -B`:

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/foundation_bridge_v1/run.py fixtures
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/foundation_bridge_v1/run.py tests
```

A relocated no-Git export uses the same source set and accepts `--tool-root` before
the mode, selecting the separately admitted original tool tree. The launcher
checks archive/runtime/site bytes before and after execution. The migration package's
old main launcher, network resolvers, installers and feasibility calls are not used. Supported startup is this
launcher, not importing arbitrary validator files with unverified dependencies.

## Surface and limits

Proposed `ct57.foundation-bridge`, `internal_governed`; current consumers are
CT57's offline validators/tests only. It is neither an issued ContractRevision nor
a migration of persisted data/public APIs. The bridge's encoding is explicitly
versioned; future real consumers require coordinated issuance and compatibility
work. [ENCODING.md](ENCODING.md) defines the finite adapter and resource boundaries.
Full Contract, Gate, independent runtime implementations, Application and platform
maturity remain incomplete. No Boolean completeness claim can grant them here.
CT56's immutable 55-candidate assembly still names its original corpus; it does not
automatically contain CT57. A later complete Contract composition must explicitly
select this bridge and its remaining owner-consumption obligations.
