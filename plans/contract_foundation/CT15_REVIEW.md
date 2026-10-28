# CT15 verification and independent review

Current state: accepted; implementation, validation and independent correction
reviews are complete. No open findings or remaining slice actions.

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
checks pass; owned scratch is removed. Both final independent correction reviews
report 0 blocker / 0 major / 0 minor and confirm the submitter Major is closed.
Each reviewer independently ran 14 scenarios and 59 tests, checked the exact
candidate and clean trees, and reported no writes or remaining commands.

An additional successor-policy concern was raised and then withdrawn after the
reviewer and submitter independently inspected exact request Digests and current
refs. For the same request, the probe explicitly superseded the required policy
with a new current not-required revision. A narrower request has its own exact
policy, while its grant still contracts the predecessor boundary. Neither case
ignored a still-applicable current ancestor policy. Historical policies are not
permanent requirements on different governed requests. No code change was needed
for this concern. Real policy provenance remains an external protected input.

Two read-only reviewers received the precise corrected commit in transient task
context; neither implements this slice. Role configuration is gpt-6-sol/xhigh;
actual runtime model metadata remains unexposed, the previously disclosed limit.
Finite synthetic inputs cannot prove real authentication, currentness, reservation
concurrency, dispatch or full Contract/Application maturity. No network, installation,
feasibility rerun, push or deployment is authorized by this record.
Closeout only updates STATUS, the plan index, this plan and review metadata;
validated implementation bytes remain unchanged. The next independent slice is
F03.3 Approval/control, with no claim of full Contract or Application completion.
