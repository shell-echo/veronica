# CT15 verification and independent review

Current state: implementation and submitter validation complete; independent
candidate reviews and acceptance are pending.

The F03.2 candidate implements explicit reduction-only WorkOrder/root/child grants,
immutable operation authorization and current consumer checks. CT14's compatible
optional source limits remain covered by the issuer source Digest and projection;
old source admission behavior is preserved. No authority is inferred from an
absent dimension or from a supporting predicate. Approval/Credential use producers
remain outside this slice. All operational/maturity flags remain false.

Initial submitter testing passed 48 tests. Six additional boundary tests cover
persisted cross-identity conflict omission, explicit exhausted uses, exact consumed
payload, authoritative data/content denial, unknown inputs and missing dimensions.
Current/no-Git each passed 12 scenarios and 54 tests. CT14 51-test compatibility
and CT02 33-test regressions passed. Complete accepted r27/source projection and
exact tool-byte checks, 15-path/text/link/AST and Git checks passed. Only the three
planned CT14 extension files changed upstream; implementation/tests, Blueprint and
tools stayed unchanged. Owned no-Git/log scratch is removed.

Two read-only reviewers will receive the precise candidate commit in transient
task context; neither implements this slice. Role configuration is gpt-6-sol/xhigh;
actual runtime model metadata remains unexposed, the previously disclosed limit.
Finite synthetic inputs cannot prove real authentication, currentness, reservation
concurrency, dispatch or full Contract/Application maturity. No network, installation,
feasibility rerun, push or deployment is authorized by this record.
