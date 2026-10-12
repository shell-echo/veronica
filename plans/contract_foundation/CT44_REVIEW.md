# CT44 Restricted tests and qualification review

Implementation and validation are in progress. No final acceptance is claimed.
Initial core security/reliability review reported 0 Blocker / 0 Major / 0 Minor;
semantic review reported 0 Blocker / 3 Major / 0 Minor. Corrections now bind report
subject source identity separately from implementation provenance, require same-execution
authorized reservation and reconciled cleanup in the admission proof, and check the
package's declared Contract interface. Final combined-candidate review remains pending.

The actual CT39 package positive also exposed a collision between CT39 and CT44 private
owner tokens. The adapter preserves verified private token namespaces while continuing
exact domain-reference and full proof-prefix checks. Tests are being added for this real
composition and the semantic corrections.

Unchanged CT39 44 tests and CT10 43 tests passed on this machine. Current/no-Git CT44
validation remains pending. Review covers separate admission/qualification owners,
exact current subject/environment/limit/cleanup binding, unknown-over-negative semantics,
no formal bootstrap cycle, explicit zero public targets, protected evidence and no maturity
substitution. Full Contract and Application remain unfinished.
