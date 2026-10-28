# CT01 review and validation

## Phase A admission — accepted

Initial independent review: 0 blocker / 1 major / 0 minor. CT01-A-R1-M1 found
underspecified download/archive/install boundaries, notably default RECORD validation.
The correction added exact transport/member/path/link/size/mode limits, complete
host-side RECORD hash/size checks before bootstrap, installer --validate-record all,
fresh venv and installed path containment. Independent correction review:
**0 blocker / 0 major / 0 minor**. No finding remains open in admission.

## Phase B/C candidate — accepted

Initial security review: **0 blocker / 1 major / 3 minor**. Initial semantic review:
**0 blocker / 0 major / 2 minor**. The shared current-state finding appears in both;
there are five distinct issues, all corrected below. Both exact-candidate correction
reviews reached **0 blocker / 0 major / 0 minor**. There is no open finding.
Reviewers receive candidate commit identity in task context, not here.

| Finding | Correction and regression |
|---|---|
| CT01-BC-R1-M1: bootstrap cwd/environment injection | Isolated Python/runpy inserts only the verified wheel. All exact-runtime subprocesses receive a minimal explicit environment, excluding loader/launcher/Python/proxy/credentials. Host entry uses cleared env and -I. Actual cwd shadow and hostile-env tests pass; fresh offline rebuild from exact cached artifacts passes. |
| CT01-BC-R1-m1: unhandled Decimal exponent failure | DecimalException maps to parse:number-domain. Large positive/negative exponent regression passes. |
| CT01-BC-R1-m2 / CT01-DOC-M02: stale phase state | Removed stale executing-A wording and qualified CT00's planning-only checks; current C state is consistent. |
| CT01-BC-R1-m3: interrupted download partial cleanup | Owned partials removed on error/KeyboardInterrupt/handled SIGTERM, signal handlers restored. Both interruption regressions pass. SIGKILL/power-loss limits explicit. |
| CT01-SEM-M01: terminal-LF Digest shape | Added minLength=maxLength=71 and shape-only regressions for LF/short/long digests. |

Additional local defensive tests show caller mutation cannot change a constructed
fixture context, and a wrong hex-input type returns parse:input-type rather than
resource exhaustion. No domain meaning, dependency or artifact hash was changed.
No Contract/Gate or production acceptance is implied by repository review.

## Validation

- Exact accepted r26 consumption passed in the worktree and a relocated no-Git export.
- All nine acquired artifacts matched table size/SHA; tar/ZIP safety checks and every
  wheel RECORD member hash/size passed before loading. Installer all-member validation
  and installed path containment passed. Python 3.13.16 and exactly eight package
  versions matched; no pip/setuptools or undeclared dependency entered the venv.
- Both current and no-Git runs passed **78 fixture cases and 32 unit tests**. Tests
  include known CBOR/JCS bytes, native-call guard tripwires, strict JSON precision,
  typed exact resolver/non-reuse semantics, network tripwires, hostile tar paths/links
  corrupted wheel RECORD, cwd shadow, child-env injection, interrupted cleanup and
  exact Digest/exponent regressions. No network occurs in candidate validation.
- Source/archive tests use only synthetic fixtures, including in the no-Git export.
  The export consumes the separately admitted interpreter; it requires no Git/history
  or downloaded binary copied into source. Owned temporary children were cleaned.
- Actual paths, UTF-8/LF/final LF, trailing whitespace, local links, admission/lock
  equality and git diff --check pass. Existing .f4-research-capture-parent is untouched.

## Closeout

CT01's three phases are complete; implementation and review corrections are locally
committed. Only current ProjectControl state is synchronized at closeout; reviewed
code/schema/fixture/lock bytes are unchanged. No push or external publication was
performed. The remaining product work is outside this partial slice, not an open
CT01 finding. The next planning entry is the remaining F00.1 lineage/scope/actor
foundation, before domain rules and full Contract closure.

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
conformance/Gate and Application remain unimplemented. Both independent B/C correction reviews are complete at 0/0/0. CT01 is closed.
