# CT03 review and validation

## Current state

Implementation and writer checks are complete. Independent non-author review of
the exact candidate is pending; the slice is not yet accepted. Reviewers receive
candidate commit identity in task context, not as a semantic input here.

## Validation

- Complete source projection preserves **55 audit rows, 34 admission rows and six
  tier rows**, every column and row order. Selected r26 strict accepted consumption
  and exact verifier/member hashes pass before the supported candidate run.
- Current and relocated no-Git runs both pass **55 fixtures and 26 unit tests**.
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

None. The explicit cross-tier context mapping closure was clarified in the plan
before implementation. It closes finite fixture proof, not a production policy
requiring all implementations to share one primitive. Consumed inputs are unchanged.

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
