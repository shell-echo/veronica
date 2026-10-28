# TF00 F3B2 transfer no-record frozen-manifest authority successor r7

## Status

`blocked`. This is a distinct ProjectControl successor for the immutable rejected
`f3b2_transfer_diagnostic_norecord_r6` frozen static candidate. r6 closed the two matrix-attribution
gaps inherited from r5 and passed its complete `96/96` offline suite, verifier CLI and recorded
static checks. A later pre-Commit audit returned `0 blocker / 1 major / 0 minor`: its verifier
recomputes candidate Digests from the current seven files, so a complete no-Git copy with only
`README.md` changed still verifies successfully. r6 is rejected without a candidate Commit.

Earlier live review attempts were invalidated by concurrent target drift and produced only
`TARGET INVALID`, not formal blocker/major/minor verdicts. The seven r7 files and external manifest
nevertheless exist with the frozen bytes below. A later formal exact current-state review returned
`2 blocker / 5 major / 0 minor`; it independently confirmed r7's pre-load, same-byte and pathname
traversal risks, but it does not backfill the nonexistent earlier plan or candidate reviews.

r7 therefore remains frozen unaccepted evidence with no candidate Commit and no standalone formal
candidate verdict. It must not be repaired, tested, committed as an accepted candidate or used as a
runtime input. No runtime or external action is authorized.

## Evidenced finding and objective

Create a distinct `f3b2_transfer_diagnostic_norecord_r7` static candidate only after this exact plan
passes independent review=`0 blocker / 0 major / 0 minor`. Preserve r6 runner behavior and its full
matrix, but replace current-tree self-consistency with a non-circular frozen identity chain:

1. exactly seven candidate files remain under the r7 namespace;
2. one canonical frozen-manifest document lives outside that namespace and lists the exact seven
   repository-relative paths and their frozen SHA-256 values;
3. the expected Digest of those exact manifest bytes is supplied by the repository-owner-authorized
   freeze/review context, outside the candidate files and outside the manifest itself;
4. before candidate code is loaded, the caller reads the manifest bytes once, checks those bytes
   against that expected Digest, parses those same authenticated bytes, then reads the candidate
   verifier bytes once and checks them against the verifier entry in the authenticated manifest;
5. only the exact verifier bytes checked in the previous step may be compiled and loaded, directly
   from that in-memory byte string without reopening the path. The verified entrypoint receives the
   same authenticated manifest bytes and expected manifest Digest, not a path that can be replaced.
   Missing, stale, substituted or dynamically recomputed authority fails closed.

Git may provide Repository provenance, but `.git`, a Git object database, `git status`, `git ls-files`
or a Commit lookup cannot be required for this identity check. The chain terminates at the exact
manifest Digest supplied by the external freeze/review context; it must not terminate at a value
derived from the tree being checked.

## Applicable inputs and preserved boundary

Applicable authority remains the accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md`, narrowed by accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_ORDER_DISPATCH_SUCCESSOR.md`. The r5 ownership and
capability design and the r6 matrix corrections are immutable rejected technical predecessors, not
accepted platform inputs. The accepted no-record assessment, F3B1 successor r4 helper, F3A artifact
lock, transfer-diagnostic r4 runner/lock and r24 accepted package/verifier/trusted tuple remain
read-only. `AGENTS.md`, `STATUS.md`, `plans/README.md` and this plan govern Repository ProjectControl.

r7 may change only candidate identity verification and the minimum CLI/runner plumbing required to
carry the externally supplied manifest path and expected manifest Digest. It must preserve r6
lifecycle, publication, signal, terminal schema, redaction, deadline and output behavior. It cannot
classify the consumed historical `exit code 2 + no record` invocation.

## Scope, non-goals, and ownership

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, `STATUS.md`, and the status text of the r6 plan. No r7
technical writer may start before the final exact bytes of this plan receive independent
review=`0/0/0`.

After that gate, a separately authorized r7 technical writer may own exactly seven new candidate
paths under `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r7/`, matching the r6 seven-file
layout, plus exactly one external canonical manifest path:

`feasibility/tf00/f3b2_transfer_diagnostic_norecord_r7.manifest.json`.

The manifest is freeze evidence, not an eighth candidate member, and must not list itself. The
candidate must not embed a manifest Digest in a file whose Digest is listed by that manifest, and
must not introduce verifier-to-manifest, runner-to-verifier or equivalent mutual Digest cycles.

Do not modify r1-r6 technical files, accepted helper/runner/locks, F3A, r24, legacy records or
observations. Do not add a dependency/adapter, access network/artifacts, retry acquisition, start a
service/worker/workflow, run T2/T3, publish a record, form an observation/disposition/report or
dispatch F3B3.

## Frozen manifest contract

The future manifest must be canonical UTF-8/LF JSON with an exact closed schema containing one
schema version, the exact r7 candidate namespace, and one ordered array of exactly seven entries.
Each entry contains only a normalized repository-relative path and lowercase `sha256:<64 hex>`
Digest. Duplicate, absolute, dot-segment, non-normalized, missing, extra or out-of-order paths fail
closed. The bootstrap accepts only the exact canonical repository-relative manifest path. Every path
component must be non-symlink, and the final manifest must be a regular single-link file read through
one controlled open/fstat/read boundary; alternate paths, symlinks, directories, devices and
multi-link files fail before authentication. Invalid UTF-8, CRLF, NUL, extra candidate path and
bytecode or cache residue remain failures.

The expected manifest Digest is mandatory input. Neither the candidate runner, candidate verifier,
manifest nor current tree may select, default, discover or recompute that trusted value. An ordinary
candidate CLI argument is transport for a caller-owned value, not proof of its authority; the
candidate CLI cannot by itself establish acceptance. A caller that lacks the exact freeze/review
value must stop before loading candidate code. Updating candidate bytes requires a newly frozen
manifest and a newly authorized expected manifest Digest; a current tree cannot retroactively bless
itself. Manifest and verifier paths are opened only to obtain the byte strings authenticated by the
bootstrap; parsing and verifier execution continue from those exact bytes without a second path
lookup.

## Required no-Git negative matrix

Preserve all applicable r6 tests and split the new evidence into two non-substitutable layers.

### Frozen-identity end-to-end matrix

Every case uses a complete no-Git copy and the original externally supplied expected manifest
Digest:

1. baseline bootstrap and verifier CLI pass without `.git`;
2. changing each of the seven candidate files one at a time fails; verifier-file drift must fail at
   the pre-load bootstrap check, and each other drift must fail against the authenticated manifest;
3. an alternate manifest path, same-bytes alternate file, symlink, non-regular file or multi-link
   file fails at the bootstrap filesystem boundary; missing input fails there, and any manifest byte
   drift fails at the later bootstrap Digest boundary before parser or candidate code is credited;
4. changing a candidate file and regenerating a matching current-tree manifest still fails because
   the externally supplied expected manifest Digest is unchanged;
5. substituting a different manifest plus its self-recomputed Digest as untrusted candidate input
   cannot replace the separately supplied expected value;
6. omitting the expected manifest Digest, deriving it from the manifest at runtime, bypassing the
   pre-load verifier check, reopening manifest/verifier paths after authentication or compiling
   verifier bytes other than the exact authenticated in-memory bytes fails. A same-bytes replacement
   at the canonical path after the controlled open cannot affect the pinned bytes used by the rest
   of the bootstrap and is not misreported as a Digest-detectable event;
7. exact tree, immutable upstream inputs, envelope binding, marker/legacy absence and all r6 matrix
   assertions remain independently passing.

These cases prove frozen identity and intentionally attribute any changed manifest byte to the
earliest bootstrap Digest gate. They do not claim to exercise the manifest parser on unauthenticated
mutations.

### Authenticated-parser unit matrix

The harness must first authenticate and load the original verifier through the baseline bootstrap.
It then calls the loaded verifier's pure manifest-byte parser directly with test mutations, without
issuing a new trusted Digest for those mutations. Individually assert rejection of an extra field,
missing/extra/duplicate/reordered entry, wrong schema version or namespace, absolute/dot-segment/
non-normalized/path-substituted entry, malformed Digest, invalid UTF-8,
CRLF/NUL and noncanonical JSON. Filesystem identity and file-type cases remain exclusively in the
bootstrap matrix; these are parser-contract unit tests, not frozen-identity E2E evidence.

Test names and assertions must identify whether bootstrap, authenticated manifest parser, candidate
tree or envelope validation rejected the input. A passing current/no-Git suite without all seven
single-file drift cases and the separately attributable parser matrix is not frozen-identity
evidence.

## Validation and staged gates

1. Confirm current branch/HEAD, three trees, the exact frozen r6 files, its `96/96` result, the
   reproducible no-Git drift finding, protected inputs and this ProjectControl allowlist.
2. Earlier live reviews were `TARGET INVALID`; this plan has no valid independent exact plan-review
   or dispatch-only reconciliation verdict to cite as r7 creation provenance. The former
   task-local authorization wording is not a durable ProjectControl fact and does not authorize a
   candidate Commit or runtime.
3. Create the seven r7 files and one external manifest, preserve the complete r6 matrix, add the
   required identity negatives, then run the full
   offline suite, bootstrapped verifier CLI, in-memory compilation, exact-tree/current/no-Git,
   UTF-8/LF and marker/legacy/bytecode/cache absence checks plus `git diff --check`.
4. Freeze exact candidate and manifest bytes. Record the manifest Digest as external review input,
   not as a value selected by candidate code. Re-run every no-Git negative using that unchanged
   expected value.
5. With separate repository-owner authorization, create an exact candidate Commit and obtain
   independent exact-Commit review=`0/0/0`. Any non-zero finding rejects r7 and requires another
   indexed successor.
6. Static acceptance would not authorize runtime. Any future invocation requires a separately
   indexed runtime plan, usable reviewed adapter, independent entrypoint trust root and new owner
   approval.

## Frozen static candidate result

Exactly seven r7 candidate files and one external manifest are frozen. The complete offline suite
passed `103/103`: `66/66` runner tests and `37/37` verifier tests. The inherited r6 behavior and
matrix remain passing. New evidence covers external verifier-byte bootstrap before in-memory load,
the complete no-Git seven-file single-drift matrix, original-Digest rejection of manifest drift and
current-tree manifest regeneration, canonical manifest filesystem boundaries, and the separately
attributable authenticated-parser schema/byte matrices.

The current tree and a complete no-Git copy each passed the full `103/103`, verifier CLI, in-memory
compilation, exact-tree, UTF-8/LF and marker/legacy/bytecode/cache absence checks. In the no-Git copy,
changing only r7 `README.md` made the verifier CLI return non-zero with the unchanged external
manifest Digest. `git diff --check` passed. No runtime, network, artifact acquisition, service,
worker, workflow, T2/T3, record, observation, disposition, report or F3B3 action occurred.

External frozen manifest SHA-256:
`sha256:6a6cbc52b3e6ef424a0029715fe309940b7170955adfea636158b484da000b65`.

| Candidate path | SHA-256 |
|---|---|
| `README.md` | `6065eaf8eeb930233267b799862cc66bafa2e7829acc647dcdc213f265165b5b` |
| `TERMINAL_REASON_CONTRACT.md` | `0a2908202e8e692445af5dc16ea65c66e3f4fa052eabe86c035fe9db0511f7b2` |
| `NO_RECORD_DIAGNOSTIC_LOCK.md` | `fe53d99fd47aab96a3f7f26d0a8b3837df8b211fc94cf5675a489b5dc6ed4c98` |
| `execute_no_record_diagnostic.py` | `9fd3f5a25920ffbdafe623d94cbed2fcd9abfe33cee43c829941e162b5509b6f` |
| `verify_no_record_diagnostic_unit.py` | `e0f3803bb7d55486a0c603f6d13d5fe263ebcb07b632156d69e4e18620d1bd43` |
| `tests/test_execute_no_record_diagnostic.py` | `e368d1bd395c243df39d27bcbd7425504a203166c0f0f2a9d23bc011591201e6` |
| `tests/test_verify_no_record_diagnostic_unit.py` | `5eb31036ca2d9b6040587402393d655b0c2efc9f6d717e12ac86dbf31c1aeb39` |

No standalone r7 pre-Commit verdict exists. The later formal current-state review independently
confirmed these three technical risks:

1. the runner and verifier load candidate code before the manifest authority chain, and the verifier
   reopens the manifest instead of receiving the exact bytes authenticated by an external bootstrap;
2. the claimed external-bootstrap and authenticated-parser tests import candidate modules before
   bootstrap, authenticate different reads, and omit several named negative gates;
3. manifest and candidate path checks use `lstat` followed by a pathname reopen, so ancestor
   replacement is not excluded by one descriptor-relative no-follow traversal.

The original external Digest does reject manifest or candidate drift when it remains fixed, but the
current CLI can accept a caller-selected replacement Digest after candidate and manifest regeneration.
CLI success therefore cannot establish the externally frozen identity claimed by this plan.

r7 is frozen unaccepted evidence. No candidate Commit is authorized or created; the seven technical
files and external manifest remain frozen as review evidence and must not be repaired in place. Any
technical successor requires clean-three-trees consolidation, a new exact plan review and separate
repository-owner technical-writer authorization.

## Stop, rollback, deviation, and remaining risk

Stop on protected-input drift, r1-r6 modification, extra path, circular Digest authority, trusted
manifest value derived from candidate-controlled bytes, verifier loaded before its external Digest
check, incomplete single-file drift matrix, Git dependency, changed runner behavior beyond manifest
plumbing, external side effect or non-zero review. Preserve a reviewable diff. Before a candidate
Commit, rollback is limited to this plan's allowlist; after a shared Commit, use a new indexed
successor rather than rewriting history.

An external manifest Digest is only a Repository candidate-identity trust root. It does not prove
Darwin primitive conformance, authorize runtime, explain the historical no-record result or elevate
TF00, F3B2, Contract, Application, deployment or production maturity. The default Darwin runtime
still lacks a usable reviewed lifecycle/removal/publication adapter.
