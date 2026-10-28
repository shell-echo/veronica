# CT77 finite current result-source consumption

This is an **unissued partial Contract candidate**, explicitly selected by
[the CT77 plan](../../../../plans/CT77_BP01_CURRENT_RESULT_SOURCE_CONSUMPTION.md).
It connects one native CT43 generic operation with one required final CT11
Artifact output with positive content length to the unchanged native CT06 `run.close`. It does not issue a
Contract, platform Gate, Application, authorization, Artifact eligibility, physical
cleanup, accounting conclusion or production approval.

The sole architecture input is the accepted r27 standalone package, with its
exact trust tuple in the plan. The launcher checks the complete accepted package,
the original admitted native Darwin arm64 tool root and pinned native sources.
No install, network, lock change or copied environment is involved.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/execution_result_consumption_v1/run.py smoke
/usr/bin/python3 -I -S -B spec/contract/candidates/execution_result_consumption_v1/run.py tests
```

For an independent no-Git source export, pass `--tool-root` with the original
repository's admitted `tools/contract` absolute path. This verifies export source
bytes using the same external tool root; it does not transfer an environment.

`Model(config, admission, source_config, history=())` owns one native admitted
WorkOrder/root and one CT43 owner. The fixed authenticated Principal's exact typed
actor/scope are retained; CT06 actor and four lineage components are their JCS
Digests. The tenant-to-Principal scope contraction is checked by CT02. Creation
criteria are immutable, have no child roles, require a result and share the CT43
purpose. The invocation reference binds admission/initial facts/criteria/actor/
scopes before source production, without depending on any future result.

`observe(envelope)` runs a native CT43 revision/decision/consume and commits its
full accepted source history separately. A caller must supply the actual nonempty
outputs, observations, dispatch and current Artifact/content proofs on **consume**;
the original fixture's empty-output consume does not qualify. Negative and unknown
updates remain even when a later BP01 application refuses. Source observation
alone does not stop the run or establish BP01 criteria.

After native stopping, `witness()` requires the latest source command to be a
conformant consume of the exact current completion and operation. Its versioned
BP01 witness includes original owner refs, complete source-journal commitment,
ordered sources/source cut, original output/Artifact/version/content data and the
exact current WorkOrder/root/criteria/actor/scope/invocation boundary. A separate
BP01 result identity commits this witness; no source ref is renamed into a result.

The caller puts `result_reference(witness)` in a CT06 close request and obtains
`results_proof(request, witness)`. It independently issues a full BP01 decision
whose inputs include that exact predicate. `apply(envelope, witness)` recomputes
and compares the witness, result and entire results proof before native close;
it does not modify or reseal the decision. Native criteria, failure, handling,
effects and cleanup proofs stay independent. Failure and committed cancellation
retain their native outcome priority over semantic completion.

Only root activate/request-stop/record-drain/close are selected. WorkOrder close,
child runs, operation revision replacement, transformation, no-output, multiple targets and eligibility-required
outputs need separate selection. Original CT06/11/12/43/75/76 and CT56 assembly
are unchanged; callers do not upgrade automatically.

Exact same-entry/payload replay returns a visibly historical receipt and no new
consume/successor. Changed payload or entry point under the same application id
conflicts. A source update invalidates the previous current cut; replay of an old
positive cannot undo that update. Late conflicts after closure remain visible and
block a new selected result witness without rewriting the terminal fact.

See [encoding and failure boundaries](ENCODING.md) and
[verification/review](../../../../plans/contract_foundation/CT77_REVIEW.md).
Real owner authentication/external latestness/completeness, production persistence,
cross-owner currentness, BP04 physical cleanup/release and a general durable
cross-system dispute blocker remain protected premises or follow-up gaps.
