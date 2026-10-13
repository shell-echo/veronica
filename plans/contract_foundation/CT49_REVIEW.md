# CT49 review and validation

`in_progress / validation-and-review`. Finite F10.1 content resolution; no Gate or
issuance. Implementation and current validation are complete; no-Git validation,
independent exact-candidate reviews and local closeout remain.

Current isolated runs passed 39 tests and 39 fixture cases; unchanged CT01 regression
passed 32 tests. The no-Git export has 465 regular files with exact source/export
hashes before validation. Final post-validation hashes remain to be checked.

Security pre-review found one Major: directory enumeration materialized an unbounded
filename list before enforcing the entry cap. Streaming descriptor-based iteration
now rejects at the 513th entry; tests also verify the cap and root replacement
rejection. Semantic pre-review confirmed the finite raw-member integrity boundary:
these bytes need not all be JSON, and this resolver does not prove a valid Schema,
Fixture, ConformanceSuite or complete Contract issuance. The later ContractArtifactGate
retains those checks. Neither pre-review substitutes for final exact-candidate review.

The main agent owns the implementation and integration and has inspected the full
code and assertions. The test writer has returned both files and ended all commands.
Scope, protected-premise limits and ownership are in the indexed CT49 plan.
