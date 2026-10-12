# CT45 Formal admission and target set

This is an **unissued finite Contract candidate** for F08.7. Accepted r27 member09,
member12 and ADR-BP02R3-003-R1 / ADR-BP02R3-004-R1 own the meaning. The byte-checked
catalog and isolated launcher preserve the accepted input independently of Git.

The oracle records `FormalModuleAdmissionDecision` observations as `unresolved`:
BP05 freeze/Gate/evidence Contract verification is unavailable. Claimed positive
inputs, successful restricted tests and matching bytes cannot supply that missing
verification. Even conclusive negative predicates do not turn incomplete required
inputs into a conclusively `denied` decision. No positive formal installation,
configuration, Provider activation or business right is issued.

Activation-set requests contain explicit required instances and exact linked
formal chains. Their stored `formal-activation-set-proposal` is a request record,
**not an issued FormalProviderActivationSetRevision**. Valid empty or populated
proposals remain unresolved on consumption. No empty-set shortcut waives complete
Application/Kernel dependency closure, freeze or formal lifecycle verification.
The r27 public-target projection is separately fixed to its explicit zero-member
declaration; it does not register any capability or create public compatibility.

Run from the repository root on the existing admitted Darwin arm64 tools:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/formal_admission_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/formal_admission_v1/run.py fixtures
```

The commands make no network calls and execute no Module or Provider code. Tests
replay actual CT39 inert package registration, with CT09 identity/CT02 lineage reuse.
A no-Git copy uses the same launcher with `--tool-root` pointing to the admitted
original `tools/contract` directory; exported source bytes must match.

See [encoding](ENCODING.md), [plan](../../../../plans/CT45_FORMAL_ADMISSION_AND_TARGET_SET.md)
and [review](../../../../plans/contract_foundation/CT45_REVIEW.md).
