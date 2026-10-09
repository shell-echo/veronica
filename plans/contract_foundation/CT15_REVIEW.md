# CT15 verification and independent review

Current state: correction and submitter validation complete; independent correction
reviews and acceptance are pending.

The F03.2 candidate implements explicit reduction-only WorkOrder/root/child grants,
immutable operation authorization and current consumer checks. CT14's compatible
optional source limits remain covered by the issuer source Digest and projection;
old source admission behavior is preserved. No authority is inferred from an
absent dimension or from a supporting predicate. Approval/Credential use producers
remain outside this slice. All operational/maturity flags remain false.

Initial submitter testing passed 48 tests. Six additional boundary tests cover
persisted cross-identity conflict omission, explicit exhausted uses, exact consumed
payload, authoritative data/content denial, unknown inputs and missing dimensions.
Initial current/no-Git each passed 12 scenarios and 54 tests. CT14 51-test compatibility
and CT02 33-test regressions passed. Complete accepted r27/source projection and
exact tool-byte checks, 15-path/text/link/AST and Git checks passed. Only the three
planned CT14 extension files changed upstream; implementation/tests, Blueprint and
tools stayed unchanged. Owned no-Git/log scratch is removed.

Both initial read-only independent reviews reported 0 blocker / 0 major / 0 minor.
Subsequent submitter self-review reproduced one Major: a WorkOrder grant policy
with `approval_mode=required` was ignored at issuance and ancestor checking, so a
descendant operation could be authorized. Grant succession and revocation also
omitted the finite-profile check. This finding was not discovered by the initial
independent reviews. The correction enforces explicit `not-required` for
both Approval/Credential modes on every governing grant and revocation policy,
including ancestor revalidation, and rejects unsupported mutations atomically.
Regression coverage includes all grant levels, successors, unknown requirements,
revocation, changed ancestor policies and recovery of unsupported journal events.
The new tests reproduced 26 failing assertions before the fix. The corrected
current/no-Git exports each pass 14 scenarios and 59 tests. Earlier CT14/CT02
regressions remain applicable because all their code, tests, schema and tool inputs
are unchanged by the correction. Source/package/tool, path/text/link/AST and Git
checks pass; owned scratch is removed. Independent confirmation remains pending.

Two read-only reviewers receive the precise corrected commit in transient task
context; neither implements this slice. Role configuration is gpt-6-sol/xhigh;
actual runtime model metadata remains unexposed, the previously disclosed limit.
Finite synthetic inputs cannot prove real authentication, currentness, reservation
concurrency, dispatch or full Contract/Application maturity. No network, installation,
feasibility rerun, push or deployment is authorized by this record.
