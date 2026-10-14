# CT58 non-creation execution authority consumption

Unissued finite Contract composition of the actual CT06 Machine, CT15 authorization
model and CT16 Approval/control model. Sole architecture is the owner-selected
[accepted r27 package](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/README.md).
The [independent plan](../../../../plans/CT58_NONCREATION_AUTHORITY_CONSUMPTION.md)
defines scope and acceptance. Original candidates and tools retain their bytes.

The consumer checks current BP03 authority before actual BP01 application. It covers
continuation, requested pause/cancellation, reduction-only interventions, protective
stopping and pure convergence as separate operation classes. Historical grants keep
immutable topology anchors while an explicit adapter validates the real latest CT06
projection, including waiting/suspended/stopping/closing states. No state is renamed
to running to pass a prior profile. Commands and operations bind the complete exact
execution request and its current cut; caller-supplied success flags are insufficient.

`Model` starts from a fixed protected already-committed CT06 journal, a CT14 source
journal and an exact principal scope/actor. It replays those journals and owns a new
mixed journal of BP03 issuance and BP01 application. The prior execution journal is
validated by CT06, not retroactively claimed to have passed CT58 consumption. All
new transitions go through the guarded API. Fixtures are finite exact profiles;
renewing commercial source limits is an independently constructed composition, not
an implicit grant widening or live policy service.

Supported offline commands, with the previously admitted Apple Silicon tool tree:

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/execution_authority_v1/run.py fixtures
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/execution_authority_v1/run.py tests
```

For a no-Git export pass `--tool-root` before the mode. The launcher verifies the
accepted package and admitted tool tree, and rechecks tools after the child exits.
`fixtures` executes the selected core scenario tests; those assertions overlap the
full test suite and must not be summed as independent evidence.

See [ENCODING](ENCODING.md) for the exact API/adapter and
[TRACE](TRACE.md) for source-to-consumer/test obligations. No live authentication,
material release, cleanup, dispatch, durable concurrency, complete Contract, platform
Gate or Application is delivered. All production-authority result flags remain false;
`fixture_execution_applied` describes only this in-memory reference execution.
