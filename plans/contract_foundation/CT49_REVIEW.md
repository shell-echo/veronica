# CT49 independent review and validation

## Current disposition

`accepted / typed-subject-content-slice-closed`. F10.1 finite Contract candidate;
remaining slice items **0**. Final independent semantic and security/reliability
reviews each report **0 Blocker / 0 Major / 0 Minor** on the exact reviewed
combination. Local delivery is complete and unpushed. No Gate, issuance or higher
maturity is claimed.

## Findings closed

Security pre-review found one Major: directory enumeration materialized an unbounded
filename list before enforcing the entry cap. Streaming descriptor-based iteration
now rejects at the 513th entry and closes the iterator; regression checks the actual
iteration count. Root replacement is rejected by reopening the path without following
symlinks and checking its inode. The shared dependency DAG is expanded once per node.
Final independent reviews have no open finding.

Semantic review confirmed the finite raw-member integrity boundary: the accepted
sources do not require schema/fixture/conformance files to share one JSON format.
The resolver proves their declared bytes, lengths and Digests, not a parseable or
valid Schema, Fixture, ConformanceSuite or complete issued Contract. The later
ContractArtifactGate retains format and conformance checks. Protected source/current
cuts do not establish authentic owner records or their actual semantic relationships.

## Completed validation

Current and no-Git isolated runs each passed **39 tests and 39 fixture cases**. The
unchanged CT01 regression passed **32 tests**. The no-Git export contained **465**
regular files with source/export hashes equal before and after. Actual paths,
Python/JSON syntax, document links and `git diff --check` passed. Earlier schema
smoke failures and fixture-order debug failures are not final evidence. All
validation commands ended and owned scratch was removed. No runtime/source change
followed the reviewed and tested combination; closeout only updates Repository
status, index, plan and this record.

Coverage includes all nine branches, exact accepted Blueprint/56 ADRs, three Contract
member roles, typed identity and branch Digest, ordered complete subject/file/dependency
closure, shared and cyclic dependency graphs, exact Contract/lock/baseline/integration/
Kernel/Module/deployment/evaluation bindings, explicit zero public targets, external
freeze and no future Kernel result. Negatives cover current-reference equivocation,
stale/missing/revoked/unknown cuts, canonical bytes, wrong hashes/lengths/layout,
missing/extra/unreachable entries, symlink ancestors/files/directories, hard links,
root replacement, scan limits and content checks before current premises. Relocation
and adding/changing/removing optional provenance preserve results. Applicability is
unresolved and all permission/maturity/source-authentication flags remain false.

## Scope and ownership

Accepted r27 member11 / ADR-BP00-004-R2 / ADR-BP05-002-R1; member09 explicit target
declaration, member12 lifecycle-neutral Kernel and member10 Evaluation bindings.
Main owns core/schema/launcher/catalog/encoding/docs and integration. A scoped
implementation_agent wrote tests/fixtures and returned ownership before final review.
Reviewers were read-only and independent of implementation. The configured
implementation_agent gpt-6-sol/xhigh role and previously acknowledged runtime metadata
observation limitation apply. The main agent inspected the full implementation and
assertions and verified the same no-Git combination.

## Remaining risks and successor

Source authentication and currentness, actual supply-chain approval, freeze/admission/
activation, environment, profile/data/coverage relations and physical handling remain
protected owner premises or later work. The directory adapter returns a bounded
verified snapshot, not immutable storage or immunity to privileged filesystem
interference. Consumers must re-resolve before later use. No feasibility rerun, live
Provider work, installation, external side effect or push occurred. Next is **F10.2
Environment** under its own indexed plan. F10.3 applicability/Gates, F10.4 evidence/trust,
full Contract composition and Application remain incomplete.
