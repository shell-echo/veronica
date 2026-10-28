# CT52 Evidence and trust

## Status and phases

`accepted / evidence-trust-slice-closed`. F10.4 implementation, validation,
independent review and local delivery are complete. This finite slice has zero
remaining items; no real Gate or full Contract result is claimed.

## Applicable authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Member11 Evidence integrity, authenticity and current use and adversarial cases;
member04 authorization and Credential isolation; member06 classification/handling,
retention/deletion and redaction/export. ADR-BP05-002-R1
`sha256:c480bd0b4ab60ecfd808802b37cb358e930666c14b66e89c62860bd39f6447d4`.
CT49 SafeTree, CT50 lifecycle patterns and CT51 typed Gate interfaces are executable
reuse, not architecture authority. The F10 inventory is only a scope guide.

## Scope and ownership

Immutable ordered complete EvidenceManifest and EvidenceBundle for one exact Gate
execution, definition, subject, consumer scope/purpose and obligation closure.
Each required evidence artifact binds producer, original verdict/reason, source
facts/decisions/cut, collection/evaluator/Fixture, environment/dependencies,
classification/export/retention/handling/authorization decisions, validity and gaps.
A collector can publish only collection observations; evaluator and source owners
retain their facts. Digest equality cannot merge authority, identity or scope.

Resolve exact canonical artifacts from an actual bounded local bundle or immutable
protected references. Verify order, logical uniqueness, exact bytes/Digest/length,
complete physical closure and current BP03 access before content consumption.
Manifest, Bundle and artifacts require independent producer authentication under
one exact current EvidenceTrustPolicyRevision. Policy owns issuer/role/key/method/
protected verifier bindings, artifact class, validity, revocation rule and BP03
inputs; its create/replace/revoke/inspect lifecycle preserves expected-head CAS,
idempotency, actor/lineage, fresh current inputs and staged publication.

Encode a closed HMAC-SHA256 verification adapter using the admitted Python standard
library. Long-lived secrets never enter domain Models, JSON or records. Only the
protected adapter transiently accesses a key; the caller cannot supply a wire key.
Issuer enrollment, isolated per-issuer key custody, source-fact correspondence and
current BP03/key services remain explicit protected premises, not facts created by
hashes. HMAC provides no third-party nonrepudiation. Separate seven-state check
results and exact original verdicts project into the CT51 evidence interface.
An adapter requires fresh actual evidence verification at CT51 issue/inspect/consume,
including all predecessor frames. A shared policy inspects the complete aggregate
source closure once; each frame retains exact own-source coverage and all uses
consume that same latest same-tick receipt. Aggregate extra coverage is exactly the
union of consumed frames, with one live policy model per slot. Historical passed
bytes cannot bypass deletion,
revocation, inaccessible proof or no-export. No data policy or source transition
is issued by the evidence owner.

## Alternatives and reuse

Reuse admitted offline Draft202012/JCS, CT02 principal lineage, CT49 descriptor-safe
reads and CT51 typed Gate evaluator. Standard-library HMAC implements the finite
symmetric method without a handwritten primitive or new package. Asymmetric
signature/certificate stacks would add dependency/key admission and are not required
by the accepted Blueprint; they remain unimplemented methods and fail closed.
Schema alone cannot prove bytes/authentication/currentness; generic workflow,
logging or signing frameworks cannot supply the domain joins and owner semantics.
Custom code is limited to these joins, bounded resolution and serial owner state.

## Non-goals and write ownership

No Blueprint/upstream modification, new Gate, real issuer enrollment or credential
service, external key retrieval, certificate ecosystem, production authentication,
physical deletion, distributed persistence, source-owner decision engine, actual
Gate execution, full Contract, Application, freeze or production permission.
No feasibility rerun, installation/download, push or external publication.
Main owns core/schema/catalog/launcher/docs/integration. Scoped policy lifecycle
and tests may be delegated with exclusive paths; independent reviewers are readonly.
Whitelist: `STATUS.md`, `plans/README.md`, this plan,
`plans/contract_foundation/CT52_REVIEW.md`, `spec/contract/candidates/evidence_v1/`,
and exclusively owned `plans/contract_foundation/.checks/ct52-*` scratch.
Unchanged CT51 regression alone allocates/removes its existing test-owned
`ct51-gate-*` temporary children.

## Validation

Positive complete inline/protected closure and CT51 integration; reject duplicate,
reordered/missing/extra/changed bytes, wrong issuer/role/key/subject/scope/obligation,
collector substitution, forged/self-declared proof, unknown/revoked/expired policy
or key, stale cut/receipt, environment relabel, gaps, hidden failure, forbidden
redaction/export and deleted/inaccessible proof. Exercise policy successor/CAS,
idempotency conflicts, before/after commit failure, denied proposal isolation,
source high-water/equivocation, detached views, reconstruction and revocation.
Run identical current/no-Git tests and fixtures with source/export hash checks;
run unchanged CT51 regression. Include a real Deployment composition with two
different ModuleAdmission predecessors sharing one policy and one aggregate
inspection; missing subset, changed/revoked source or replaced policy invalidates
the affected combination. Check actual paths, syntax, local links and
`git diff --check`. Independent security and semantic reviewers inspect an exact
candidate commit. All manual Python uses `-I -S -B`; existing admitted tools only.

## Stops, rollback, deviations and remaining risks

Stop affected writing on authority/lock drift, failed platform admission, unresolved
owner boundaries, invalid verification evidence or material open review findings.
Update this plan before material scope/input/verification changes. Preserve diffs;
rollback accepted work via a new explicit commit, never reset shared history.
No architecture deviation is proposed. Synthetic keys and protected owner premises
prove only this finite oracle; serial atomicity is not distributed durability.
F11, remaining owner composition, full Contract and Application remain later work
without a fixed count. This slice does not issue any maturity or operational grant.

## Review-driven corrections

Semantic review found that per-frame exact inspection invalidated the preceding
receipt when multiple ModuleAdmission frames used one policy. The finite CT51
composition permits this case. The correction preserves the single current
policy/inspection rule, adds one aggregate source inspection with exact per-frame
coverage, and verifies the complete multi-Module consumer chain. Initial full runs
are development evidence only; the final changed CT52 combination was rerun.
Unchanged CT51 regression was reused with its byte-locked input set still identical.
Further review found that grouping by the full policy config allowed different
owner labels to split one logical slot. Grouping now uses Gate/scope/purpose and
rejects distinct live models in that slot, verified with a separately authenticated
dual-head negative case. No new architecture or weaker inspection rule is introduced.
Both findings are closed in the final independent code reviews and covered by the
complete passing frozen executions.

## Accepted validation and continuation

Current and no-Git exports each passed **43 tests and 43 fixture scenarios**; the
scenarios dispatch the same named tests through a second execution mode. All 449
source/export files and the complete file set matched before and after execution.
Unchanged CT51 passed 35 regression tests; its 437 upstream input files remained
identical. Actual paths, the 16-file whitelist, AST/JSON, local links and Git
whitespace checks passed. Final independent security/reliability and semantic
reviews each report **0 Critical / 0 Major / 0 Minor**; no findings remain open.
See the [review record](contract_foundation/CT52_REVIEW.md) for the corrections,
evidence distinctions and remaining trust premises. All owned test/review commands
exited and temporary paths were removed. Local delivery only; no push occurred.

Next is **F11.1 Kernel subject and freeze**, requiring a separately indexed plan with
its exact accepted inputs. The remaining full Contract and Application work is
not assigned a fixed step count.
