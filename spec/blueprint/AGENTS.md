# Blueprint collaboration rules

This file adds rules for `spec/blueprint/` and does not weaken the repository-root `AGENTS.md`.

## Authority and language

- Normative Blueprint members and normative ADR Decision Revision text are written in English.
- A Blueprint Candidate is not an accepted Blueprint. Repository review, a clean diff, a Digest match, or a local commit cannot change that lifecycle fact.
- Blueprint owns architecture, domain boundaries, authority allocation, and acceptance obligations. It does not define machine Contract artifacts, Application implementation, Gate results, Evidence, or production maturity.
- Project-level documents and reference projects are inputs to audit, not architecture authority. A lower layer must not repair or reinterpret a missing Blueprint decision.

## Canonical content

- `README.md` is the only reading entry point and carries self-contained revision metadata and the declared Blueprint Digest.
- The exact canonical member list, order, canonicalization version, and Digest algorithm are declared in `README.md`. Files outside that list do not become members by location.
- Each ADR Decision Revision has an independent identity, canonical payload, and declared Digest. ADR payload markers and extraction rules are defined in `DECISIONS.md`.
- Canonical validation must work from an export with no `.git` directory or Git object database. Git metadata is optional repository provenance only.
- A change to a canonical member or ADR payload requires recomputing the affected declared Digest. A change to an explicitly declared non-member must not change the Blueprint Digest.

## Change boundaries

- Preserve one logical writer for each fact and one writer for each repository ownership boundary.
- Do not add framework-private objects, a database or workflow-engine selection, runtime code, Contract schemas, UI definitions, Provider-specific promises, or maturity claims to close an architecture gap.
- BP01 owns execution, Context, Workspace, Recovery, and multi-agent detail; BP02 owns capability, Provider, Module, model, and Artifact lifecycle detail; BP03 owns security, tenancy policy, credentials, usage, and data governance detail; BP04 owns reliability and operability detail; BP05 owns Witness, freeze, and Evaluation detail. BP00 may only fix their authority interfaces and fail-closed boundaries.
- If a downstream decision requires changing an accepted upstream meaning, stop and create a new indexed Blueprint revision slice. Do not silently edit around the dependency.

## Validation

Every candidate change must at least validate:

- exact changed paths against the active plan;
- `git diff --check` and the candidate commit with `git show --check`;
- local Markdown links;
- canonical member and ADR Digest recomputation;
- export verification with no `.git` directory;
- positive and negative identity, authority, eligibility, applicability, Kernel admission, and maturity fixtures relevant to the change.

These are repository and content-consistency checks. They are not Veronica Gate results or Evidence.
