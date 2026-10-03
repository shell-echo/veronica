# Proposed Decision Revision payloads

Unissued non-authoritative payloads for the two reviewed proposals only.

<!-- ADR-CANONICAL-START:ADR-BP02R3-001-R1 -->
## Module, Provider and Skill lifecycle

- Decision Revision identity: `ADR-BP02R3-001-R1`
- Owner: BP02 Lifecycle authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Adopt member 09 Module content/installation, Provider configuration/activation and Skill lifecycle. Each owner uses immutable decisions with one current head, exact scope/purpose, idempotency and durable publication. BP03 predicates and final authorization remain separate; BP04 alone owns physical resource, Lease/fencing and cleanup knowledge. Installation, enabling, configuration-active and activation are distinct non-substitutable checkpoints. Unknown side effects prevent reuse; rollback never restores revoked authority. Package presence, Digest integrity and current BP03-authenticated provenance are distinct and none grants admission. The member's disposition section distinguishes completed lifecycle semantics, Model/Tool offering roles, private caches/registry, Contract serialization and retained BP03/BP04/BP05 ownership.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP02R3-001-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP02R3-002-R1 -->
## Offering selection and semantic completion

- Decision Revision identity: `ADR-BP02R3-002-R1`
- Owner: BP02 Offering, Selection and Capability Operation authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Adopt member 09 deterministic offering selection and governed reselection/fallback. Exact candidate, policy, source-cut and binding revisions are frozen; missing input is unresolved, not a permissive no-match. Possibly-dispatched work reconciles before another side effect. BP01 re-evaluates Context after changed target/capacity. Semantic capability completion is separate from BP04 transport and BP01 execution; existing transformation completion retains its sole BP02 owner and is referenced rather than rewritten.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP02R3-002-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP02R3-003-R1 -->
## Directed test admission, qualification and formal governance

- Decision Revision identity: `ADR-BP02R3-003-R1`
- Owner: BP02 Test Admission, Compatibility Qualification and Formal Module Admission authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

MinimumTestAdmissionDecision permits only exact bounded qualification tests and does not depend on formal Module admission or frozen public ports. ExtensionPortQualificationDecision creates a QualifiedExtensionPortCandidate after the applicable BP05 Witness, not a public port. After Kernel freeze, FormalModuleAdmissionDecision binds exact package, frozen inputs and current evidence; installation, enabling, active configuration and Provider activation bind that same formal authority. Production readiness consumes the complete FormalProviderActivationSetRevision; test decisions cannot be reused as formal authority. Every positive admission or qualification requires all its current, complete, authentic and subject-matched prerequisites to be positive, including all required qualification Witness results and exact passed ModuleAdmissionGate for formal admission. Missing, stale, conflicting, unverifiable or unresolved required input is unresolved; complete conclusive negative input is denied or rejected at its owner, never positive.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP02R3-003-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP02R3-004-R1 -->
## Explicit initial public target baseline and protocol-role boundary

- Decision Revision identity: `ADR-BP02R3-004-R1`
- Owner: BP02 Capability Governance and Interoperability Mapping authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Select an explicit zero-member Kernel-v1 public-extension target set for this revision. No exact Port/Profile is registered or classified by the decision. This deliberate architecture-first baseline creates no public compatibility promise and waives only zero-member extension replacement rows, never Kernel portability, security/recovery/usage or T7. A later target needs a new BP02-owned accepted revision and complete Profile applicability. Protocol specification, SDK, implementation and Client/Server/Adapter/Importer/Renderer/gateway roles require distinct exact mappings; none is selected here.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP02R3-004-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP05-001-R1 -->
## Layered Witness coverage and implementation independence

- Decision Revision identity: `ADR-BP05-001-R1`
- Owner: BP05 Witness Scenario and Applicability authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Adopt member 10 exact Witness input/execution binding, required owner coverage and fail-closed applicability. Empty public targets do not waive Kernel obligations. Reference, probe, mock and replay do not count as either of two IndependentRealThinImplementations. Kernel replacement and every exact public-target replacement retain distinct coverage. Every required positive/negative/fault branch needs its own valid verdict; no aggregate score or TF00 observation can substitute for future Witness evidence.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP05-001-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP05-002-R1 -->
## Typed Gate subjects, evidence and directed maturity catalog

- Decision Revision identity: `ADR-BP05-002-R1`
- Owner: BP05 Gate Definition, Applicability, Result, Evidence Trust and Assessment Environment authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Adopt member 11 closed typed Gate subject union and closed Gate/dependency catalog. Each artifact verifies its own typed content, issuer, exact subject and current applicability. Contract encodes the defined semantics and cannot add a branch/Gate or weaken a mandatory predecessor. Evidence integrity, authenticity, completeness, current trust, scope and data permissions are independent. Passed/failed/unresolved results are immutable and do not perform separate freeze, admission or approval decisions. Repository review and Git provide none of those facts. BP05 Assessment Environment Authority alone owns the declarative EnvironmentRevision and current/replacement/revocation disposition; Each source retains its respective existing Contract revision, Application dependency-lock/baseline/integration, Deployment configuration, or applicable BP02/BP03/BP04 authority. Exact admission/execution and deployment/evaluation bindings are required; qualification preserves each implementation's own environment and evaluates explicit common conditions. Drift, wrong issuer, missing currentness or mismatched environment fails closed; test evidence never silently becomes deployment proof.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP05-002-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP05-003-R1 -->
## Kernel freeze and exact public activation

- Decision Revision identity: `ADR-BP05-003-R1`
- Owner: BP05 Kernel Baseline and Kernel Freeze authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Adopt member 12 exact eight-predecessor freeze matrix. EvaluationGate is not a freeze predecessor. KernelBaselineRevision is lifecycle-neutral and cannot include its own future results. Only a unique current frozen KernelFreezeDecision consuming the passed KernelFreezeGate and eight exact passed inputs creates its exact public activation bindings. ExtensionFreezeGate and qualified candidates do not activate ports. Empty targets still require all eight predecessors. Drift/revocation blocks future use without rewriting facts; upgrades and rollback require new authorized chains.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP05-003-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP05-004-R1 -->
## Post-freeze Evaluation and production consumption

- Decision Revision identity: `ADR-BP05-004-R1`
- Owner: BP05 Evaluation and Production Approval authorities

### Context

The inherited boundaries assign this meaning to the named owner but do not supply
its complete downstream decision here. This decision has no implementation or
maturity result and cannot supply another owner's facts.

### Decision

Select ProductionReadinessGate, after freeze and applicable formal Module admission and deployment qualification, as the sole required consumption point of scenario/product EvaluationGate. EvaluationProfile freezes data/Fixture/evaluator/model/prompt/activation/environment, metric thresholds and repeated-run uncertainty policy before execution. Quality/correctness/latency/cost/intervention/operability metrics stay separate from Kernel/security/reliability proof. Readiness is not traffic permission: exact current ProductionApprovalDecision plus per-operation BP03 and BusinessApplication authorization are still required.

### Alternatives and tradeoffs

Reuse the inherited exact identity, current-head, authorization and publication
boundaries. An implicit lifecycle flag, Provider self-qualification, arbitrary
framework object or downstream default would collapse those independent facts
and is rejected. No new runtime mechanism or technology dependency is selected.

### Required checks

The corresponding normative member's complete positive/negative architecture
cases are mandatory. Missing, stale, conflicting, cross-lineage, wrong-Digest,
wrong-current-head, unknown applicability and maturity-substitution cases fail
closed. Content-consistency review is not executable platform evidence.
<!-- ADR-CANONICAL-END:ADR-BP05-004-R1 -->
