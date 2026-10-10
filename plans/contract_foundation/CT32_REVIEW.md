# CT32 review and verification

Status: `in_progress`. Final candidate verification and independent reviews are
pending; this record makes no acceptance or platform maturity claim.

The accepted r27 package and ADR-BP04-003-R1 authorize dispatch ownership and
unknown-side-effect convergence. The finite profile retains protected guard and
observation inputs, exact attempts, immutable normalized outcomes and explicit
reconciliation. Real CT12 consumption is directed through an exact source
verifier; BP02 alone decides semantic completion. Scope and limitations are in
the [plan](../CT32_DISPATCH_KNOWLEDGE_AND_RECONCILIATION.md) and
[encoding](../../spec/contract/candidates/dispatch_v1/ENCODING.md).

Implementation inspection expanded the initial Principal-only scope to exact
Tenant-or-Principal with one authenticated contracting tenant Principal, to
consume CT12's existing scope without relabeling it. The plan was updated before
the dependent implementation. No accepted Blueprint or upstream candidate changed.

Current/no-Git validation, unchanged CT12 regression counts, exact-byte export
comparison, path checks and final independent findings will be recorded at closure.
No push or external publication is authorized by this record.
