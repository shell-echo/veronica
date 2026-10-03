# CT01 review and validation

## Phase A admission — accepted

Initial independent review: 0 blocker / 1 major / 0 minor. CT01-A-R1-M1 found
underspecified download/archive/install boundaries, notably default RECORD validation.
The correction added exact transport/member/path/link/size/mode limits, complete
host-side RECORD hash/size checks before bootstrap, installer --validate-record all,
fresh venv and installed path containment. Independent correction review:
**0 blocker / 0 major / 0 minor**. No finding remains open in admission.

## Phase B/C candidate — independent review pending

Implementation is complete under the indexed CT01 plan. The exact committed candidate
will be reviewed by non-authors for identity/reference/encoding authority and bounded
setup/parser safety. Reviewers receive commit identity in task context, not here.
No Contract/Gate or production acceptance is implied by repository review.

## Validation

- Exact accepted r26 consumption passed in the worktree and a relocated no-Git export.
- All nine acquired artifacts matched table size/SHA; tar/ZIP safety checks and every
  wheel RECORD member hash/size passed before loading. Installer all-member validation
  and installed path containment passed. Python 3.13.16 and exactly eight package
  versions matched; no pip/setuptools or undeclared dependency entered the venv.
- Both current and no-Git runs passed **78 fixture cases and 25 unit tests**. Tests
  include known CBOR/JCS bytes, native-call guard tripwires, strict JSON precision,
  typed exact resolver/non-reuse semantics, network tripwires, hostile tar paths/links
  and corrupted wheel RECORD. No network occurs in candidate validation.
- Source/archive tests use only synthetic fixtures, including in the no-Git export.
  The export consumes the separately admitted interpreter; it requires no Git/history
  or downloaded binary copied into source. Owned temporary children were cleaned.
- Actual paths, UTF-8/LF/final LF, trailing whitespace, local links, admission/lock
  equality and git diff --check pass. Existing .f4-research-capture-parent is untouched.

## Deviation

Added tools/contract/setup.py to the plan before implementation, for reproducible
execution of the already reviewed setup safeguards. Static wheel inspection found
only metadata spelling differences: marker quotes, spaces, excluded dev-extras order.
Exact observed strings are now recorded separately; versions, dependency meaning and
artifact hashes did not change. No generic dependency resolver was introduced.

## Remaining risk

cbor2's recursion advisory has no confirmed fixed version here; only guarded flat
identity inputs are admitted. Publisher-provided binary provenance is not independent
attestation. Tests establish this bounded candidate only; production registries,
currentness, atomic claims, all remaining F00/F01-F11 obligations, full Contract
conformance/Gate and Application remain unimplemented. Independent B/C review pending.
