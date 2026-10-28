# CT78 finite current root-result propagation to WorkOrder

This is an **unissued partial Contract candidate**, explicitly selected by
[the CT78 plan](../../../../plans/CT78_BP01_WORKORDER_CURRENT_RESULT_PROPAGATION.md).
It consumes an actually committed CT77 root result and a new native CT43 current
consume before entering original CT06 `wo.close`. The WorkOrder propagates the
exact root outcome and publishes one terminal successor; it does not rewrite the
root or create a second result, invocation, Artifact or execution writer.

The only architecture input is accepted r27 and its exact external trust tuple in
the plan. The offline launcher verifies the complete package and existing admitted
native Darwin arm64 tools; no dependency installation or environment copy occurs.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/workorder_result_consumption_v1/run.py smoke
/usr/bin/python3 -I -S -B spec/contract/candidates/workorder_result_consumption_v1/run.py tests
```

A no-Git source export uses these commands with an explicit `--tool-root` pointing
to the original admitted repository tool root. Exporting source does not transfer
an environment or establish a platform Gate.

`Model(config, admission, source_config, inputs, history=())` explicitly extends
the pinned CT77 finite model. `inputs=contract_inputs()` separately locks CT78;
the original CT77 config/admission/source inputs keep their meanings. There is
one execution machine, one source owner and one shared complete journal/claim map.
Original source/root entry points are unchanged. Only the new separately named
`apply_workorder(envelope, witness)` selects WorkOrder close.

After root close, call `observe` with a genuinely new native CT43 consume carrying
the original nonempty final output and full current Artifact/content proofs.
`workorder_witness()` requires current WorkOrder closing, the exact sole root
closed, its actual applied close event and bound original CT77 witness/result.
It retains the committed root revision/outcome, explicit one-root tree cut,
criteria, actor/scope/invocation, original application/decision and the current
source command/receipt/full journal commitment. Replayed current CT11 proofs must
retain the original exact Artifact/version/source content and lineage.

An old positive replay does not append a new consume after root close. New
negative/unknown/conflicting observations block selected current use. A newer
positive completion also requires separate reassociation; it cannot silently
replace the completion committed by the root result. Original result identity is
preserved instead of creating a WorkOrder alias.

The caller obtains `workorder_results_proof(request, witness)` and independently
issues the full BP01 decision over that predicate plus all other native predicates.
Before applying, the adapter recomputes the complete witness and results proof.
It never reseals the decision or supplies criteria/failure/handling/effects/cleanup.
Original CT06 compares the actual expected-current slots and propagates the exact
committed root outcome, including failed/cancelled. A known late failure cannot
turn a committed succeeded root into a different WorkOrder outcome by inference.

This profile retains CT77's fixed authenticated Principal, one root, zero children,
immutable result-required criteria, one initial generic operation and one required
positive-length final Artifact. Parent code, limits and native owners stay pinned
and unchanged. Old CT77 and CT56 entry points do not upgrade automatically.
WorkOrder convergence/control, children, reassociation/dispute resolution and
other source/result profiles require independently indexed scope.

Exact replay is visibly historical and creates no new successor or permission.
Adverse sources commit separately before closure attempts and survive refusal.
Before-commit faults change no state; response loss after commit resolves by the
same application claim. Full replay reconstructs all source/root/WorkOrder events,
including denied dispositions and late evidence. See [encoding](ENCODING.md) and
[verification/review](../../../../plans/contract_foundation/CT78_REVIEW.md).

The invocation is a private protected BP01 context association, not a formal BP04
CapabilityInvocation fact. Actual authentication/external latestness/completeness,
physical cleanup/release, production persistence/cross-owner currentness and a
general persistent dispute blocker remain premises or gaps. This does not complete
terminal/F01/Contract, Application, platform maturity or production approval.
