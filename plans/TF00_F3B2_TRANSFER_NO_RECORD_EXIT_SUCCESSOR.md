# TF00 F3B2 transfer diagnostic no-record exit successor

## Status

`accepted`. This is a read-only ProjectControl capability assessment for the transfer
diagnostic r4 terminal outcome `exit code 2 + no record`. ProjectControl writing has started in
the exact four-path allowlist below. The first independent exact review returned `0 blocker / 0
major / 1 minor`; the correction was re-reviewed at exact `0 blocker / 0 major / 0 minor`. It does
not create a technical candidate, authorize another acquisition, or change the blocked F3B2/F3B3
state.

## Review status

The first independent exact review found one minor omission: `run()` calls
`install_signal_handlers()` and can fail during installation or partial rollback before entering
its main `try/finally`; a signal can also arrive in that boundary. Those paths can return exit code
`2` without a record and were not explicitly named in the matrix. This correction adds a separate
signal-setup boundary and requires deterministic coverage for installation, rollback, and the
pre-`try/finally` signal race. The corrected plan then received an independent exact
`0 blocker / 0 major / 0 minor` re-review. This acceptance still authorizes no technical candidate
or runtime action.

## Confirmed facts, invalid inference, and open question

- The only owner-authorized bounded r4 invocation exited with code `2` and published neither
  `TRANSFER_FAILURE_RECORD.json` nor an observation or disposition. Its lifecycle child and empty
  caller scratch parent were removed; residue checks did not observe an associated open handle or
  runner process. The one-run authorization is consumed.
- At the process boundary, `argparse` can exit with code `2` before `run()` starts. After argument
  parsing, the frozen r4 CLI maps `DiagnosticError`, `OSError`, and `ssl.SSLError` to the same code.
  A no-record exit can therefore occur in at least seven reachable local control-flow regions: CLI
  argument parsing; signal-handler installation, partial rollback, or the pre-`try/finally` signal
  boundary; preflight/input/gate/verifier/environment/listener checks; acquisition failure before
  a valid trace failure is recordable; cleanup or signal restoration; post-cleanup listener/global
  proof; and record construction/publication/rollback. `main()` also contains a defensive `return 2`
  for an unexpected `run()` result; the frozen `run()` implementation returns only its two
  recognized strings, so that fallback is currently unreachable but must remain fail-closed if
  source drift ever makes it reachable.
- Successful external residue checks prove only that no enumerated persistent residue remained at
  check time. They do not identify which internal terminal region ran, and runtime duration does
  not supply that missing evidence.
- Therefore `exit code 2 + no record` is not evidence of a network, remote, artifact, TLS, cleanup,
  publication, or system cause. The current outcome remains `unknown` beyond the facts above.
- The open question is narrower: can a distinct future runner expose a finite, redacted terminal
  reason for no-record exits without weakening cleanup, provenance, redaction, deadline, or
  record/observation authority boundaries?

## Objective and Scope

1. Build an offline deterministic branch/outcome matrix for every r4 process and `run()` terminal
   region that can return exit code `2` without a record, including signal setup/rollback and the
   defensive `main()` fallback, using only source, tests, locks, and retained outcome facts.
2. Compare existing verifier/exit-code behavior, a finite terminal-reason envelope, raw stdout/
   stderr exceptions, OS tracing/debugging, transport interception, and another acquisition against
   functional coverage, redaction, authority, stability, security, cleanup, compatibility, and
   cost.
3. Determine whether a later separately indexed technical dispatch has one bounded candidate
   direction. If a safe finite class cannot be proven for a branch, preserve
   `unobservable_fail_closed`; do not invent a more specific attribution.
4. Keep the current no-record outcome immutable and self-contained. A future mechanism could only
   classify its own execution; it cannot retroactively prove the cause of the consumed r4 run.

## Read-only capability assessment

### Candidate comparison

| Candidate | What it can establish | Boundary and cost | Assessment |
|---|---|---|---|
| Existing verifier and exit code | Record validity/absence and common process failure | Collapses distinct terminal regions into code `2`; cannot establish attribution | insufficient |
| Offline deterministic branch/outcome matrix | Which source branches are recordable, safely exposable, or intentionally unobservable; regression and redaction expectations | No network or runtime attribution; requires complete branch coverage and source-Digest binding | preferred assessment method |
| Distinct finite terminal-reason envelope | A future invocation's local terminal region when it can be emitted after the required cleanup/proof ordering | Requires a new namespace, closed enum/schema, provenance, publication/rollback, verifier and tests; must remain non-authoritative | candidate direction only |
| Raw stdout/stderr exception | Potentially exposes implementation detail | Can leak URL, header, body, credential, local path, exception text or private state; unstable interface | excluded |
| OS tracing, debugger, or `sys.settrace` | May observe internal execution on one host/runtime | Host/version dependent, can expose locals and private state, complicates signal/deadline behavior and is not a stable contract | excluded for a technical candidate |
| Proxy/interceptor or extra network probe | Additional transport observations | Expands locked transport/security/listener lifecycle and cannot explain the consumed run | excluded |
| Another acquisition | A new runtime sample only | Authorization is exhausted; adds external side effects and still would not retroactively explain this outcome | forbidden |

### Candidate semantic partition

Any later technical dispatch must test, rather than assume, exactly these candidate semantics:

- `recordable_after_cleanup`: the existing failure-record contract has a valid trace failure and
  can publish only after its required cleanup and proof ordering succeeds.
- `ephemeral_non_authoritative`: a finite redacted terminal reason may be exposed for operator
  diagnosis, but is not a failure record, observation, phase attribution, disposition, Gate/
  Evidence, or downstream-consumable platform fact.
- `unobservable_fail_closed`: safe classification is not proven, so only exit code `2` and record
  absence remain visible.

The names above are assessment vocabulary, not an accepted schema. A later technical plan must
freeze a smaller closed enum if possible, bind it to exact runner/verifier/test Digests, and prove
that emission cannot precede or bypass cleanup, listener/global proof, signal restoration,
deadline enforcement, and rollback. If those obligations create a publication cycle or require raw
data, the direction is infeasible and `unknown` remains the result.

## Non-goals

- Do not modify, copy, monkeypatch, rebind, execute, or repair
  `feasibility/tf00/f3b2_transfer_diagnostic_r1/` through
  `feasibility/tf00/f3b2_transfer_diagnostic_r4/`, any helper, lock, verifier, test, record, or
  observation. The r4 seven-file frozen SHA-256 set remains immutable.
- Do not access network, acquire artifacts, retry, create runtime scratch, run a service/worker/
  workflow/T2/T3, bind a socket, inspect credentials, publish a record/observation/disposition/
  report, or dispatch F3B3.
- Do not infer a cause from duration, exit code, cleanup success, missing output, exception family,
  source branch existence, or prior network failures.
- Do not define Blueprint or Contract semantics, choose a technology, form Gate/Evidence, authorize
  BP05, or claim any higher maturity.

## Applicable inputs

- Root `AGENTS.md`, `STATUS.md`, `plans/README.md`, this plan, and
  `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`.
- The accepted transfer diagnostic dispatch and r4 correction plans, their recorded independent
  reviews, the retained 2026-08-31 no-record outcome, and the accepted transfer-phase assessment.
- The frozen `feasibility/tf00/f3b2_transfer_diagnostic_r4/` source, contract, lock, verifier, and
  tests as read-only evidence. Accepted r24, F3A, F3B1, F3B2 successor r4 inputs and all legacy/
  rejected namespaces remain read-only.

## Ownership boundary and staged gates

The ProjectControl writer allowlist is exactly:

- this plan;
- `plans/README.md`;
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`;
- `STATUS.md`.

One writer owns this boundary. The fixed stage order is:

1. Create this self-contained read-only assessment candidate and verify the exact four-path diff.
2. Obtain an independent exact plan review at `0 blocker / 0 major / 0 minor`. **Closed:** the
   corrected plan re-review returned exact `0 blocker / 0 major / 0 minor`; no technical writer was
   created by this slice.
3. Only if that review accepts a bounded direction may a distinct indexed technical-dispatch plan
   freeze a new namespace, exact allowlist, closed schema, source Digests, offline matrix,
   publication/cleanup ordering, rollback, and independent technical review.
4. No plan or technical review authorizes acquisition. Any future runtime action would still need
   separate owner authorization; the consumed r4 invocation remains non-repeatable.

## Validation

- Confirm current branch/HEAD and clean starting trees; verify changed paths are exactly the four
  ProjectControl files, then run `git diff --check` and local link/path checks.
- Recompute all seven frozen r4 SHA-256 values and confirm they match the accepted r4 correction
  plan; confirm `TRANSFER_FAILURE_RECORD.json` and observation remain absent.
- Read-only enumerate every r4 argument-parser, signal-setup/rollback boundary, `main()`, and
  `run()` exit-code-2/no-record path and map it to the candidate semantic partition. Treat incomplete coverage as
  `unobservable_fail_closed`, not as a reason to widen instrumentation.
- Check regular-file, UTF-8/LF/final-LF, no-secret, self-contained/no-Git wording, and consistent
  `STATUS.md`, plan-index, TF00, F3B2/F3B3, retry, acquisition, and authorization state.

## Stop conditions

- Any protected technical path, frozen Digest, record/observation state, accepted input, retry
  policy, or path outside the four-file allowlist changes.
- A candidate requires raw exception text, URL/header/body, credential, absolute path, local/private
  object state, host-specific tracing, proxy/interceptor, extra network evidence, or another
  acquisition to classify a terminal region.
- A terminal reason can be emitted before required cleanup/proof/rollback, can be mistaken for the
  contract-valid failure record or observation, or cannot preserve `unknown` for unsafe branches.
- Any later independent re-review is non-zero or changes scope, non-goals, validation, or staged
  gates. Stop with a reviewable ProjectControl diff; do not create or run a technical candidate.

## Rollback, deviation, and remaining risk

Before commit, rollback is limited to the exact four ProjectControl paths. After commit, an error is
corrected only by a new indexed successor, never by rewriting shared history. No local commit is
authorized by this plan.

The accepted deviation is that some or all no-record branches may remain
`unobservable_fail_closed`; completeness is not obtained by weakening redaction or cleanup. Even a
future safe terminal reason would be local diagnostic metadata for that future invocation, not a
retroactive attribution of the consumed r4 outcome. F3B2 remains blocked and F3B3 remains
unauthorized until their independent existing prerequisites are actually satisfied.
