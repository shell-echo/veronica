# CT02 review and validation

## Current review state

Initial security review: **0 blocker / 1 major / 0 minor**. Initial independent
architecture-to-Contract semantic review: **0 blocker / 0 major / 0 minor**.
CT02-SEC-R1-M1 found version-only dependency checks and ordinary Python startup
insufficient to establish which installed bytes execute. The isolated run.py
correction and its tests passed both independent exact-candidate re-reviews:
**0 blocker / 0 major / 0 minor** for security and **0/0/0** for semantics.
Reviewers receive the exact candidate commit in task context, not as a semantic
input in this record. M1 is closed; no finding remains open. The slice is accepted.

The correction uses a trusted host stdlib-only -I -S -B bootstrap, exact lock/nine
archive hashes and full runtime/site-packages byte comparison before launching the
checked interpreter with no site startup and a minimal environment. Extra/missing
files, hooks, path/link drift and duplicate archive members reject. Only exact
archive runtime links and enumerated installer RECORD rewrites are allowed; RECORD
never supplies trusted hashes or import paths. Generated venv console scripts are
outside execution. The same comparison runs after execution. No install/acquisition
or change to accepted CT01/tooling/architecture is involved.

## Validation

- Current and relocated no-Git isolated runs passed **57 fixture cases and 33 unit tests**.
  Cases cover typed parents, retired/duplicate/unknown identities, four scope
  branches, three actor branches, scope contraction and lineage preservation.
- Boundary tests cover all 4×4 scope directions, required/extra actor fields,
  cross-product/Tenant/Principal identities, service-principal Tenant forging,
  explicitly governed service scopes, independent authentication assertions,
  input/resolver mutation isolation and authentication not inherited by continuity.
- Negative-only operation probes reject missing authorization even for a valid
  identity, service principal or reduction-only service actor. No positive grant,
  live authentication, side effect, registry, lifecycle or Gate is implemented.
- Canonical checks use independent JSON/CBOR bytes. Strict parser resource limits,
  duplicate JSON keys, exact offline schema/file/check closure, unknown references,
  network tripwires and dependency/runtime drift checks passed.
- Copied-tool tests modify package Python/native code, runtime stdlib and executable
  bytes without changing versions: every case fails before candidate import, and
  poison markers stay absent. Added .pth/sitecustomize/pyc, missing/extra members,
  links, malformed/duplicate RECORD rows and archive/lock drift reject. Actual cwd/
  PYTHONPATH shadow tests and child-environment exclusion checks pass. Only owned
  temporary copies are modified, never the admitted tools.
- Unchanged CT01 compatibility regression passed **78 cases and 32 unit tests** in
  both locations. Exact accepted r26 consumption passed in both locations. The
  no-Git export used source plus the separately checked admitted tool tree/archives, no historical
  package/Git database or dependency acquisition. Owned export scratch was removed.
- The existing CPython 3.13.16/Darwin arm64/eight-package closure and exact CT01
  helper/schema/lock bytes were checked. No consumed input, dependency, runtime,
  Blueprint or unrelated .f4-research-capture-parent content was changed.
- Exact 16-path allowlist, UTF-8/LF/final LF, trailing whitespace, new document
  links, Python syntax and git diff --check passed.

## Closeout

All three CT02 phases are complete. Implementation and the security correction are
locally committed; closeout updates only this record, the CT02 plan, STATUS.md and
plans/README.md. Reviewed candidate bytes remain unchanged. No push or external
publication occurred. The pre-existing .f4-research-capture-parent is untouched.
CT02 has zero remaining actions; this does not close full F00 or the complete
Contract. The next planning entry is F00.2 surface tiers and Kernel admission
boundaries, followed by the remaining foundation/domain obligations.

## Deviation

Security review required an isolated integrity bootstrap; its one new file and
copied-tool tests were added to the plan before implementation. Domain predicates,
schemas, fixtures and dependency versions did not change. The plan also explicitly
includes the existing CT01 regression suite and its owned temporary children. No
new dependency, separate plan-review loop or runtime experiment was added.

## Remaining risk

This is an unissued static partial Contract candidate. Fixture assertions do not
prove production authentication/governance, currentness, atomic non-reuse, source
provenance, real lifecycle/migration or authorization. No production identity space,
ContractRevision/manifest/acceptance or platform Gate is issued. CT01's admitted
flat-CBOR and publisher-provenance limits remain. Full F00 composition, F01-F11,
Contract conformance/compatibility/Gate and Application remain future work.
The host Python/OS and reviewed source remain trust preconditions. Exclusive
ownership is required: pre/post checks detect ordinary drift but cannot defeat
adversarial filesystem replacement between checking and execution.
