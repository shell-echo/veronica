# F2B3 reference execution and reduction lock

F2B3 is a non-authoritative TF00 reduction unit for T1 and T4. It does not select PostgreSQL,
admit a dependency, define a Veronica Contract, produce a Gate/Evidence result, or authorize BP05.

## Immutable inputs

- Accepted Blueprint: `veronica-blueprint-kernel-v1-revision-0024`, Digest
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`.
- AcceptanceRecord: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`, Digest
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`.
- F1 exact candidate matrix and reduction code in `../runner.py` and `../CANDIDATES.md`.
- F2A `reference_model.py` and its retained tests.
- F2B2 `POSTGRES_OBSERVATION.json`, accepted only after the retained F2B2 verifier succeeds.

All inputs above are read-only. F2B3 never reruns PostgreSQL or changes a retained RunOutcome.

## Reference execution

The exact reference identity is family `python-state-machine-reference`, candidate
`python-state-machine-reference-v1`. T1 and T4 each run at indexes 0, 1 and 2 with seed `20260825`.
Each width-six F1 fault schedule directly orders all mandatory phases. Runs are deterministic,
in-process and standard-library-only, with one logical CPU, 1 GiB memory and scratch, no child
process, container, VM, listener, credential read or network, and a five-minute envelope.

The reference model remains visible even when excluded. Its final `ConsumerCommit` does not retain
the exact processing-attempt identity and duplicate resolution does not append the later attempt;
therefore T1 must deterministically fail with `receipt-attempt-binding-unobservable`. The model also
has no protected dispatch-observation fact and accepts the invalid `dispatched/unknown` pair, so T4
must fail with `dispatch-protected-observation-unobservable`. The reducer may not invent either
missing boundary. These candidate limitations are not accepted Blueprint failures.

## Reduction

For each T1/T4 family/candidate tuple, the reducer constructs the F1 `CandidateRecord` from exactly
three retained RunRecords and calls `CandidateRecord.disposition()`. It then calls F1
`derive_hypothesis()` over exactly the frozen `postgresql` and `python-state-machine-reference`
families. The reference boundary is `true` only because outputs contain closed, normalized harness
observations and no Python object or PostgreSQL row/function is used as Veronica authority. A
reference candidate exclusion remains visible but cannot supply mature pass eligibility.

`F2_RESULT.json` may contain only T1/T4 CandidateDisposition and HypothesisDisposition. A passing
T item means the F1-eligible mature PostgreSQL candidate passed and the comparison exposed no
authority inversion. It is not technology selection, compatibility, production readiness or a
platform Gate. F2 closeout and the next TF00 unit require a separate ProjectControl dispatch.
