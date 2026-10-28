# CT03 review and validation

## Current state

CT03 is accepted and closed as an unissued static partial Contract candidate.
Final independent security and semantic exact-candidate re-reviews each report
**0 blocker / 0 major / 0 minor**. The initial three distinct Major findings are
closed; zero findings or CT03 actions remain. Both reviewers independently ran
55 fixtures and 28 tests and confirmed exact scope and unchanged protected inputs.
The reviewed implementation is committed; closeout changes ProjectControl state
only. Candidate commit identity stays in task context, not a semantic input here.

## Review corrections

- Reuse now resolves a detached registry of declared primitive mappings and requires
  complete ordered equality. Unknown primitive names, subsets, supersets, reordered
  lists and substituted bindings reject; the positive example is explicitly declared.
- Fixture source keys bind to checker/probe kind. Every known-but-wrong source is
  tested, and source mismatch rejects the envelope outside expected case outcomes.
- Same-concept surfaces no longer require a shared primitive spanning all tiers.
  Separate implementations and partial sharing have positive tests. Only declared
  actual reuse carries mapping obligations; no upstream implementation coupling
  is invented by this finite candidate.

## Validation

- Complete source projection preserves **55 audit rows, 34 admission rows and six
  tier rows**, every column and row order. Selected r26 strict accepted consumption
  and exact verifier/member hashes pass before the supported candidate run.
- Current and relocated no-Git runs both pass **55 fixtures and 28 unit tests**.
  Every audit row is tested against all wrong outcomes; every admission row against
  all four categories. All six tiers, all binding fields and every requested tier
  transition are covered without a maturity-order assumption.
- Boundary coverage includes explicit cross-tier mappings, unknown/duplicate
  surfaces/consumers/mappings, private consumer isolation, private-fact promotion,
  missing persistence governance, no implicit promotion, private Workflow identity
  substitution, telemetry missing Core facts and empty targets retaining portability.
- Source row/text/ordering tamper rejects. Closed schema/file/check enumeration,
  strict JSON/NFC/resource errors, loader hash/link drift before execution, actual
  cwd/PYTHONPATH shadowing, no-network tripwires and minimal child environment pass.
- CT01 regression passes **78 fixtures / 32 tests** and CT02 **57 / 33**, in both
  current and no-Git locations. CT02's original byte-integrity bootstrap is reused
  unchanged, including copied-tool corruption tests. No installation, extraction,
  acquisition, network or feasibility experiment was performed.
- The export contains current source, exact r26 and tools source/lock; the existing
  separately admitted tool tree/cache is reverified through --tool-root. No Git
  database, predecessor revision or committed runtime binary is needed. Owned
  exports/test copies were removed; unrelated .f4-research-capture-parent is untouched.
- Exact 13-path allowlist, UTF-8/LF/final LF, whitespace, local document links,
  Python syntax and git diff --check pass. Consumed r26/CT01/CT02/tool bytes are unchanged.

## Deviation

The initial cohort-wide primitive requirement exceeded the accepted source and
was removed. The plan was updated before correction; exact declared reuse/source
binding checks now match the intended boundary. Scope, write paths, dependencies
and consumed inputs are unchanged.

## Remaining risk

This is an unissued static partial candidate. A matching synthetic owner/policy/
consumer label does not establish real authority, currentness, compatibility,
migration, qualification, freeze or permission. All lifecycle obligations are
preserved as source text and explicitly deferred to their real owners and later
surface issuance. No surface, Gate or Application maturity is issued here.
Trusted host/OS/source and exclusive filesystem ownership remain preconditions;
pre/post checks do not prevent malicious concurrent file replacement. CT01's flat
CBOR and publisher-provenance limits remain. Other F00 foundations, F01-F11 and
complete Contract conformance/Gate and Application remain future work.
