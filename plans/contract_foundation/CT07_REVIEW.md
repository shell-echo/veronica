# CT07 independent review record

## Subject and boundary

The unissued Context/Workspace/recovery/observation candidate, its plan and current
entrypoints. Exact candidate commits are supplied in reviewer task context only.
The reviewers did not participate in writing. No platform Gate or authority claim
follows from repository review.

## Initial review and corrections

Security: **0 blocker / 2 major / 0 minor**. Semantics:
**0 blocker / 1 major / 0 minor**. Three distinct findings:

- SEC-R1-M1: a late supplied historical Workspace identity was absent from the
  model's retained history and could be reused by fork. Check incoming plus retained
  identities, and retain predicate-valid observations across later omissions.
  Invalid oracle applications persist no new claim. Direct and delayed-reuse tests
  cover both boundaries.
- SEC-R1-M2: fixed owner predicate closure omitted BP03 export. Add explicit export
  before handling/final authorization; direct tests cover missing, refusal, unknown,
  wrong owner and incomplete source closure across all operation kinds.
- SEM-R1-M1: read/fork/merge shared a schema with ignored or non-total merge outcome
  fields. Split the three closed request branches; only merge accepts merge policy
  and outcomes. Read/fork reject those fields. Fork's local success is `forked`.
  Exercise every formerly accepted outcome on each branch and all merge outcomes.

Both initial reviewers independently passed 12 scenarios and 67 tests plus the
41-test CT06 regression. Those results did not close the three defects.
Corrections are implemented; current/no-Git checks pass 12 scenarios and 72 tests.
Both exports contained only r27 architecture; owned scratch was removed. Those
checks covered the first correction and were followed by the rereview below.

## First correction rereview

Security and semantics each reported **0 blocker / 1 major / 0 minor**. These
reports identify the same interaction, not two extra defects: SEC-R2-M1 /
SEM-R2-M1 found that unrelated database rows could create persistent Workspace
identity vetoes without appearing in the owner-bound request closure. Export and
the operation-specific schema finding were closed; identity handling still required
an explicit authority-bound cut.

The corrected requests now carry the exact canonical `identity_cut`; its complete
Workspace reference coverage and new BP01 workspace-identities fixture predicate
bind every observation before persistence. An injected row outside the cut rejects;
adding it to the cut under old proofs also rejects. Neither attempt poisons future
fork. A fresh valid owner assertion covers the late history and correctly prevents
reuse. Tests exercise all three cases. Corrected current/no-Git validation passes 12
scenarios and 74 tests. The next exact rereview below identified a further generic
reference-map interaction; prior passing tests did not prove that boundary.

## Second correction rereview

Semantics returned **0/0/0**, closing the shared Workspace identity-cut finding.
Security returned **0 blocker / 1 major / 0 minor** (SEC-R3-M1): the generic
retained reference map still consumed all database references, permitting an
unrelated non-Workspace row to poison a future actor/reference comparison.
Restrict initial bindings to the Workspace history closure and later comparisons/
persistence to owner-bound request/proof references and generated output. Direct
regressions cover unsigned unrelated rows, preexisting bindings, initial unrelated
rows, old-proof changes and fresh owner-bound immutable inputs. Current/no-Git
verification passes 12 scenarios and 78 tests. Both exact final independent reviews
of this correction are **0 blocker / 0 major / 0 minor**.

## Final disposition

Security and semantics each returned **0/0/0** for the same final implementation.
All initial and correction findings are closed. The security reviewer reran the
original Workspace and non-Workspace injection repros plus four focused binding
regressions; the semantic reviewer independently passed 12 scenarios, 78 tests and
CT06's unchanged 41-test regression. Current/no-Git full validation, source/tool
checks, scope, text, links, syntax and Git checks pass. Owned scratch is removed.

The reviewed implementation has been committed; repository closeout changes only
this record, the CT07 plan, STATUS and the plan index. CT07 is accepted with zero
remaining actions; its artifacts remain unissued partial candidates. No Blueprint,
prior candidate or tool input changed. No push or external action was performed.

## Remaining risk

Fixture owner/currentness assertions do not establish authentic live decisions,
crash durability or cross-domain conformance. See the plan and candidate encoding
for unimplemented owning-domain and composition boundaries.
