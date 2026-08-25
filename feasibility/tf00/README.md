# TF00 reproducibility baseline

This directory contains non-authoritative, harness-local research assets for TF00. It is not a
Blueprint, Contract, Application, Module, Gate, Evidence bundle, technology selection, compatibility
promise, or maturity claim.

## Bound input

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- Applicable hypotheses: exactly `T1` through `T7` from accepted BP04.

Git metadata, a repository path, a review, and this directory are not trust or architecture inputs.
The baseline can be inspected and verified from a filesystem export with no `.git` directory.

## F1 boundary

F1 uses only the Python standard library. It provides:

- a read-only environment probe that never starts a service, accesses the network, or reads
  credential values;
- a researched candidate matrix whose entries are not admitted or selected dependencies;
- immutable run/candidate/hypothesis result types and deterministic reduction preconditions;
- a baseline verifier and adversarial unit tests.

F1 does not download packages, images, or source; create a service; run T1-T7 experiments; or emit a
feasibility conclusion. Candidate artifact digests marked `pending` must be locked and reviewed in the
later unit that actually uses the artifact.

## Resource envelope

The maximum future per-unit envelope is 6 logical CPUs, 12 GiB RAM, 30 GiB cleanable scratch, 24
child processes, 8 containers, 2 VMs, 12 distinct loopback-only allocated port endpoints, and 90
minutes per candidate run. Each recorded listener endpoint contains one IP literal and one concrete
port in `1..65535`; the cap counts endpoints, not distinct host strings. F1 itself starts no service,
container, or VM and binds no port.

## Commands

Run without bytecode output:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/environment_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/verify_baseline.py --root .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s feasibility/tf00/tests -p 'test_*.py'
```

The environment probe writes JSON only to standard output. No generated output is a tracked project
fact. The verifier rejects extra files in this F1 baseline, symlinks, malformed text, invalid result
objects, authority-hiding reductions, non-loopback listeners, credential-value reads, and resource
limits above the frozen envelope.

## Result levels

Each run has an immutable `RunOutcome`. A candidate has an immutable `CandidateDisposition` only
after all predeclared runs are present. A T item has one `HypothesisDisposition`, derived without
voting:

- one candidate being excluded never means the architecture failed;
- a passing candidate never removes or hides other excluded or unknown candidates;
- neither pass nor fail can be derived before the exact T-specific family matrix is frozen, and the
  runner rejects caller-selected family substitutions;
- a pass must satisfy the T-specific mature-family eligibility rule; reference-only candidates never
  supply that condition, and T5 requires both materially different provider families to pass;
- a T-level failure additionally requires every family in the frozen matrix and the reference
  boundary to reproduce the same identified accepted BP04 failure code, with independent
  architecture confirmation;
- everything not satisfying the exact pass or fail rule remains unknown.

All seven T items remain applicable under r24. A later applicability change is upstream input drift
and requires a new indexed TF00 run; it cannot be expressed as `not_applicable` in this baseline.
