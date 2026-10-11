# CT38 review and validation

## Current state

`in_progress / verification-and-review`. F07.9 finite candidate implementation is
complete with corrections under verification. The initial candidate passed **36 tests**;
those results do not certify the corrected bytes. The scoped test writer stopped and
returned ownership; its commands ended. Main owns the corrections and inspected
the combined core, schema and assertions. No independent acceptance claim yet.

## Authority and scope

Accepted r27 member08 and ADR-BP04-009-R1, with member00/01 boundaries. One exact
protected profile subject, complete measurement source cuts, immutable evaluation and
current positive consumption. All higher-level grants remain false. Naming an issuer
and hashing input do not authenticate it; input trust/currentness is a fixture premise.

## Development corrections and verification

The first positive fixture exposed a duplicate `previous` keyword in successor
construction; fixed before final validation. Main self-review added future-window
rejection, known-input revision high-water marks and same-slot uniqueness. Test runs
while the core changed are discarded. Final negative assertions check the intended
rejection cause, including valid-Digest support mismatch, plus six strict lexical
patterns with positive controls. Final current tests passed **36 tests**. Unchanged
CT02 lineage regression passed **33 tests**. No upstream/tool/environment bytes changed.

Initial current/no-Git each passed 36 tests/scenarios; all 381 runtime files matched
before/after, and the owned export was cleaned. These results are superseded for
acceptance by the corrected validation still pending below.

Independent initial semantic review reported 0/0/0. Independent security review found
one Major: a later complete measurement cut could omit already accepted conflicting
observations, changing unknown back to satisfied. The correction requires every complete
cut to retain all known measurements for the exact profile, including observations first
seen in incomplete cuts. No withdrawal/correction authority is invented. Main also
reproduced acceptance of integral float expiry; explicit integer-only validation now
precedes Schema/JCS. Two new regressions and an updated cumulative-successor positive
case cover these corrections. Final current/no-Git validation and exact corrected
candidate independent reviews remain required.

Pending: corrected current/no-Git tests/fixtures and runtime-byte comparison,
physical-path/whitelist/link/diff checks and independent security/reliability and semantic
review of an exact committed candidate. Findings must close before acceptance.

## Limits

This is a finite unissued partial Contract candidate, not a ReliabilityGate, formal SLO,
benchmark, dependency choice, deployment/production approval or full Contract. Scalar
measurement definitions and truthful complete evidence are protected fixture premises;
actual instrumentation, upstream current resolvers and full owner composition are later
work. All manual Python runs use -I -S -B, with the existing admitted tools.
