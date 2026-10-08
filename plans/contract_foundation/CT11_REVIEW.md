# CT11 review and verification

## Final result

CT11 is `accepted / artifact-identity-eligibility-slice-closed`. All three phases
are complete, with zero remaining actions in this slice. The exact committed
candidate received two independent read-only reviews by agents that did not
implement it:

| Review | Blocker | Major | Minor | Open findings |
|---|---|---|---|---|
| Security and reliability | 0 | 0 | 0 | None |
| Domain semantics and authority boundaries | 0 | 0 | 0 | None |

The precise candidate commit was supplied in transient task context, not retained
as domain input. Both roles were configured as implementation_agent with
`gpt-6-sol / xhigh`; the tool exposed running tasks but not independently verifiable
runtime model metadata. Reviewers reported no observed mismatch. They modified no
files, created no scratch and left no running processes.

## Verified behavior

Current and no-Git CT11 runs pass **8 scenarios and 37 tests**. Both reviewers
independently reran these checks. Coverage includes exact content bytes and length,
independent equal-byte lineages, source/actor/scope mismatch, immutable reference
bindings, fresh output eligibility, complete-payload idempotency conflicts,
expected-head contention, all seven negative-successor causes, conflicting current
assertions, refusal/unknown inputs, delivery-specific predicates, observed source
rollback, detached results, rejection atomicity and bounded journal recovery.

The complete promotion payload includes its ordered predicate/authorization
references; the intent is hashed before these assertions and the full request
payload afterward, avoiding circular references. An old successful request returns
only a historical result and cannot restore a current eligibility head.

Restoration also passes all **28 package checksums**, all **9 runtime/wheel
size/SHA locks** against the tracked admission, fresh environment setup and exact
package closure. CT10 current/no-Git checks pass **6 scenarios and 43 tests**;
CT09 regression passes **63 tests**. The legacy archive's **17 payloads** match
its manifest hashes and sizes and remain a separate unaccepted backup.

The no-Git projection contains only exact r27, required helper/candidate trees and
admitted tools; it has no Git database. Exact upstream/tool pins, the 12-path
allowlist, Python syntax, UTF-8/LF/final LF, local links and Git diff/show checks
pass. All prior candidates and accepted Blueprint/tool inputs remain unchanged.
Owned validation scratch has been removed. Closeout changes only project status,
plan and this record; reviewed candidate implementation bytes remain unchanged.

## Limits and next work

These are Repository reviews of an unissued partial Contract candidate. Synthetic
BP03 assertions and a bounded single-writer memory model do not prove authentic
owners, global currentness, complete external journals, durable CAS/crash recovery
or BP04 physical delivery. They issue no real operation authorization or platform
Gate. Full Contract and Application remain incomplete.

Initial restoration proceeded offline under explicit authorization because HTTPS
authentication was unavailable. Owner-requested SSH verification and fetch on
2026-10-08 succeeded via ssh.github.com:443 with the existing trusted github.com
host-key entry; the development and backup branches still match the handoff.
The remote-update uncertainty is closed. No push was performed. This later
status-only correction is submitter-self-reviewed; it does not change the
independently reviewed candidate or its validation evidence. Follow the [CT11 plan](../CT11_ARTIFACT_IDENTITY_AND_ELIGIBILITY.md)
for scope and authority. Next is a separately indexed F02.5 Transformation slice;
F02.6, F03-F11, full owner composition, Contract acceptance and Application remain
later work without an invented fixed step count.
