# TF00 F3B2 transfer no-record publication-order dispatch successor

## Status

`accepted`. This is a distinct ProjectControl dispatch successor for the accepted
`TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md` publication ordering. The downstream r4
implementation plan correctly requires atomic publication to be the last operation, but its
corrected-plan review returned `1 blocker / 0 major / 1 minor` because the accepted dispatch still
lists output/self-Digest verification after publication. This successor resolves only that ordering
contradiction. It does not authorize or create a technical candidate.

The first independent exact plan review returned `0 blocker / 0 major / 1 minor`: the blocked r4
plan still called itself the only current writer, conflicting with this successor's exact
ProjectControl ownership. That wording was corrected without changing scope or technical semantic.
The independent exact re-review returned `0 blocker / 0 major / 0 minor`. This dispatch successor
is accepted. It has no current writer and authorizes only the blocked r4 plan to update its
applicable input and seek a new independent plan review; it still does not authorize candidate
creation or runtime.

No network, acquisition, retry, service/worker/workflow, runtime, record publication, observation,
disposition, report, T2/T3 or F3B3 is authorized. The historical invocation authorization remains
exhausted and F3B2 remains blocked.

## Problem and bounded objective

The accepted dispatch requires both:

1. candidate output is atomically committed and verified within the same deadline; and
2. failed or uncertain publication leaves no candidate record.

Its current sequence lists atomic publication before final output/self-Digest verification. On the
locked Darwin runtime there is no accepted identity-preserving deletion primitive for rolling back
a valid final-name marker. Therefore a postcommit verification failure cannot both preserve the
original no-record outcome and safely remove only the committed inode. Hard-link-then-verify and
path-check-then-unlink are excluded by the r3 candidate review.

This successor narrows the r4 dispatch ordering only: prove the complete canonical output against
the exact owned source inode and bytes before commit; then use one atomic no-replace, identity-
preserving move as the final candidate operation. No other terminal enum, schema, provenance,
deadline, signal, cleanup, redaction, authority, artifact, transport or F3B2/F3B3 boundary changes.

## Corrected publication authority

For an r4 candidate, “output atomically committed and verified within the same deadline” means all
of the following must hold:

1. Construct the canonical UTF-8/LF envelope bytes in memory after cleanup, signal restoration,
   final listener/global proof and immutable-input verification. Compute and validate the exact
   `record_sha256` basis before filesystem staging.
2. Extend the candidate-private verifier interface to validate those exact bytes, not merely a
   parsed mapping. It must prove canonical serialization/order, exact schema and enum, self-Digest,
   all r24/F3A/F3B1/r4/candidate bindings, redaction and legacy isolation. Validation must occur
   after canonical construction; a pre-envelope `expect_envelope=False` check is not a substitute.
3. Through a previously proved filesystem-safety capability, create an exclusive non-final
   temporary under the pinned publication parent, write the already verified bytes, flush as
   required by the candidate contract, pin its descriptor and identity, reread the exact bytes from
   that descriptor, and rerun the same complete verifier on those bytes. Any mismatch or uncertainty
   leaves the final name absent and is `unobservable_fail_closed`.
4. Immediately before commit, prove the source descriptor/identity/bytes and pinned parent are the
   same verified objects, the final name is absent, and the unchanged absolute deadline remains
   valid. The publication capability must bind that exact source identity and perform one atomic
   no-replace move to the final name. The move preserves the verified inode and bytes and removes the
   temporary name at the same linearization point.
5. Successful atomic move is the publication commit and last candidate operation. There is no
   postcommit verifier, read, deadline check, signal restoration, cleanup or rollback. Returning the
   already fixed exit code is not a new obligation. A signal/process termination before commit may
   leave only a non-final, explicitly unpublishable temporary; termination after the linearization
   point observes a fully verified final record.

If the exact byte-verifier, source-identity preservation, atomic no-replace move, final-name absence
or deadline-at-linearization property cannot be proved, publication capability is unavailable: the
candidate must not create/link the final name. Default Darwin remains unsupported until a separate
reviewed adapter or primitive exists. Synthetic test capabilities do not create a runtime
compatibility claim.

This ordering explicitly supersedes only the accepted dispatch wording that placed output/self-
Digest verification after atomic publication. All accepted dispatch requirements not named here
remain unchanged.

## Candidate comparison and exclusion

- Pathname `unlink`/`rmdir` and hard-link-then-cleanup cannot guarantee rollback of the exact inode
  after replacement; rejected.
- Direct final-name create/write can leave complete-looking bytes before verification or partial
  output after failure; rejected.
- A precommit byte check without descriptor reread/source-identity binding does not prove the moved
  output equals verified bytes; rejected.
- A mature atomic no-replace move plus exact source descriptor/identity/byte verification is the
  smallest candidate direction. Python/Darwin does not currently expose an accepted complete
  removal/publication capability, so default runtime remains fail closed. A package, native
  extension or helper service is outside this slice and would require version, license, source,
  security and supply-chain review.

## Applicable inputs and ownership

Read-only inputs are `AGENTS.md`, `STATUS.md`, `plans/README.md`, the accepted no-record assessment,
the accepted technical dispatch, the immutable r1-r3 candidate plans/files and the blocked r4 plan.
Accepted F3B1 r4, F3A, transfer r4 and r24 inputs remain unchanged. External projects and Git history
are not authority inputs.

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, `STATUS.md`, and the status/applicable-input text in
`plans/TF00_F3B2_TRANSFER_NO_RECORD_IDENTITY_PUBLICATION_SUCCESSOR.md`. No feasibility namespace is
in this plan's write allowlist.

## Non-goals

- Do not create or modify any r1-r4 technical candidate, accepted helper/runner/lock/verifier,
  F3A/r24 input, observation, record or legacy F3B2 path.
- Do not define a platform Contract, Gate/Evidence, production claim, remote attribution or
  compatibility promise.
- Do not add a dependency, native adapter, helper process or lock protocol.
- Do not access network/artifacts, execute a candidate, retry F3B2, start a service/worker/workflow,
  run T2/T3, publish output, form a disposition/report or dispatch F3B3.

## Validation and acceptance

1. Confirm branch/HEAD, three trees, current status/plan and exact allowlist; r4 namespace and marker
   remain absent.
2. Check this successor against accepted dispatch lines for recordability, publication ordering,
   deadline, signal restoration, exact envelope/bindings, offline matrix and no-record uncertainty.
3. Obtain independent exact plan review at `0 blocker / 0 major / 0 minor`. A non-zero finding keeps
   this plan `blocked`/`in_progress` and r4 blocked; no technical file may be created.
4. On `0/0/0`, mark this dispatch successor `accepted`; then update the r4 implementation plan to
   consume it and independently re-review r4 at exact `0/0/0` before candidate creation.
5. Validate links/status consistency, actual path absence and `git diff --check`. No runtime test is
   applicable to this ProjectControl-only slice.

## Stop, rollback, deviation, and remaining risk

Stop on any ambiguity about byte-verifier completeness, source identity/byte preservation,
atomic-no-replace semantics, deadline linearization, a postcommit obligation, schema/binding drift,
protected-input change, r4 path creation, external side effect or non-zero review. Preserve a
reviewable diff. Before commit, rollback is limited to this plan's ProjectControl allowlist; after
commit, use a new indexed successor.

Even after acceptance, this dispatch correction supplies no usable Darwin removal/publication
primitive and no runtime authorization. It only removes an internally contradictory ordering so a
future static r4 candidate can be reviewed honestly. F3B2 and F3B3 remain blocked.
