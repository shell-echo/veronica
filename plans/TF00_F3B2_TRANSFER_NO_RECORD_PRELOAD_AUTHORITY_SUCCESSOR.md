# TF00 F3B2 transfer no-record pre-load authority successor r8

## Status

`blocked`. This plan was created as a distinct ProjectControl response to independently observable
r7 technical risks, but earlier live reviews were invalidated by target drift and produced no formal
r7 or r8 verdict. The recorded multi-round r8 review history and ready-state re-review did not occur.

A concurrent writer then created the nine r8 technical paths without a valid exact plan review or
separate repository-owner technical-writer authorization. A later formal exact current-state review
returned `2 blocker / 5 major / 0 minor`. r8 is immutable rejected evidence with no candidate Commit.
It must not be repaired, tested, staged or submitted as an accepted candidate. No runtime, network,
artifact acquisition, retry or external action is authorized.

## Evidenced findings and objective

The later formal exact current-state review independently confirmed three technical risks:

1. candidate runner/verifier code is loaded before the claimed authority chain; the verifier then
   reopens the manifest by path instead of consuming the same authenticated bytes;
2. the bootstrap and parser tests import candidate code before bootstrap, authenticate different
   reads, and omit independently named negative gates;
3. `lstat` followed by pathname `open`/`read_bytes` leaves ancestor replacement between checks and
   use; final-component `O_NOFOLLOW` does not close that race.

Create a distinct `f3b2_transfer_diagnostic_norecord_r8` static candidate only after the plan gate.
Preserve r7 diagnostic behavior and its inherited matrices, but establish this exact authority order:

1. a caller-owned launcher receives externally reviewed SHA-256 values for both the independent
   bootstrap program and frozen manifest; neither value may originate in candidate arguments,
   candidate files, manifest bytes or the current tree;
2. before any repository bootstrap or candidate code is loaded, the launcher pins the repository
   root descriptor, reads the canonical bootstrap path by descriptor-relative no-follow traversal,
   checks the exact bootstrap bytes against the reviewed bootstrap Digest, and compiles only those
   in-memory bytes;
3. the authenticated bootstrap reads the canonical manifest exactly once through the pinned root,
   checks its exact bytes against the reviewed manifest Digest, parses those same bytes, then reads
   and authenticates the verifier and runner bytes named by that manifest;
4. only the exact authenticated verifier and runner bytes are compiled. The bootstrap passes one
   immutable authority context containing the same manifest bytes, parsed bindings and a protected
   reader capability backed by the launcher's pinned root descriptor into the loaded verifier and
   runner. Raw descriptor ownership is not exposed to candidate code. Neither candidate module may
   reopen the manifest, verifier, runner or repository root by pathname;
5. all remaining protected reads use descriptor-relative, component-by-component no-follow opens
   from the pinned root. Missing, stale, substituted, oversized, non-regular, multi-link, noncanonical
   or dynamically recomputed authority fails closed before any later gate receives credit.

The caller-owned launcher is part of reproducible review evidence, not a repository candidate file.
It may be a fixed standard-library-only invocation whose exact source bytes and both reviewed Digests
are supplied by the freeze/review context. A direct bootstrap, runner or verifier CLI that accepts a
replacement Digest from ordinary candidate-controlled arguments is not an acceptance entrypoint and
must fail closed or be absent. No program can prevent a different authority from deliberately choosing
a different trust root; the evidence must instead prove that candidate-controlled input cannot replace
the exact externally selected values within this invocation.

## Applicable inputs and preserved boundary

Applicable authority remains the accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_TECHNICAL_DISPATCH.md`, narrowed by accepted
`plans/TF00_F3B2_TRANSFER_NO_RECORD_PUBLICATION_ORDER_DISPATCH_SUCCESSOR.md`. r5-r7 are immutable
rejected technical predecessors, not accepted platform inputs. The accepted no-record assessment,
F3B1 successor r4 helper, F3A artifact lock, transfer-diagnostic r4 runner/lock and r24 accepted
package/verifier/trusted tuple remain read-only. `AGENTS.md`, `STATUS.md`, `plans/README.md` and this
plan govern Repository ProjectControl.

r8 may change only entrypoint identity verification, descriptor-relative protected reads and the
minimum verifier/runner plumbing needed to carry the authenticated authority context. It must
preserve r7 lifecycle, signal, deadline, cleanup, publication, terminal schema, redaction and output
behavior. It cannot classify or retry the consumed historical `exit code 2 + no record` invocation.

## Scope, ownership and exact future allowlist

The ProjectControl writer owns only this plan, `plans/README.md`,
`plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`, `STATUS.md`, and the status/result text of the r7 plan.
No r8 technical writer exists while this plan's current exact bytes have non-zero review or lack
separate repository-owner authorization.

After exact plan review=`0/0/0` and separate repository-owner authorization, one bounded technical
writer may create exactly these paths and no others:

- seven files under `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8/`, matching the r7
  seven-file layout;
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8.manifest.json`;
- `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8_bootstrap.py`.

The bootstrap is an independent review entrypoint outside the seven-file candidate namespace and is
not listed by the candidate manifest. Its exact Digest and the manifest Digest are separate external
freeze inputs. The bootstrap must not embed either expected Digest. Candidate files and manifest must
not embed either expected Digest or the bootstrap Digest. No verifier-to-manifest, runner-to-verifier,
bootstrap-to-manifest or equivalent mutual Digest cycle is allowed.

Do not modify r1-r7 technical files or manifests, accepted helper/runner/locks, F3A, r24, legacy
records or observations. Do not add a dependency/adapter, access network/artifacts, retry acquisition,
start a service/worker/workflow, run T2/T3, publish a record, form an observation/disposition/report
or dispatch F3B3.

## Bootstrap and filesystem contract

The external launcher and authenticated bootstrap must use a pinned repository directory descriptor;
`Path.resolve`, `lstat` followed by reopen, unbounded pathname recursion and final-component-only
`O_NOFOLLOW` are insufficient for protected identity reads. Each relative component is validated and
opened from its already pinned parent descriptor. Intermediate components require
`O_DIRECTORY | O_NOFOLLOW`; final files require
`O_RDONLY | O_NONBLOCK | O_NOFOLLOW`, followed immediately by `fstat` regular-file identity and
single-link checks before any read, then bounded read and EOF. `O_CLOEXEC` is used where available.
This ordering must return promptly for a FIFO and reject it before read. Absolute, empty, dot-segment,
non-normalized and alternate paths fail before open.

The launcher exclusively owns the pinned root descriptor and closes it exactly once in its outermost
`finally`, after bootstrap return or failure. The authenticated bootstrap borrows that root only
through the duration of the call and never closes or transfers it. Bootstrap exclusively owns every
intermediate/final descriptor it opens and closes each exactly once in a local `finally`. Candidate
modules receive only a bounded `read_protected(relative_path, byte_limit)` capability; they receive no
raw descriptor and cannot close, duplicate or transfer root ownership. The launcher proves the root is
still valid before its final close, and an instrumented open/close ledger proves balance and no
double-close for every success and failure gate.

The authenticated bootstrap also owns exact candidate-namespace inventory. From the pinned root it
opens the candidate directory and its sole allowed `tests` child by descriptor-relative
`O_DIRECTORY | O_NOFOLLOW`, then uses bounded `scandir(directory_fd)` or an equivalent descriptor-based
primitive. Inventory depth is exactly two directory levels, total entry and per-directory counts are
bounded before accumulation, names are exact single path components, and entry classification never
follows symlinks. The only allowed directory is `tests`; the exact seven regular single-link files are
the manifest entries, with five at candidate root and two below `tests`. Unknown file, directory,
symlink, bytecode, cache or special entry fails. Bootstrap closes every inventory descriptor locally
and passes an immutable normalized inventory tuple and verdict in the authority context; candidate
code receives no enumeration descriptor. Manifest and bootstrap remain individually authenticated at
their two canonical external paths and are not members of the candidate-namespace inventory.

The canonical manifest remains UTF-8/LF canonical JSON with a closed schema, exact r8 namespace and
an ordered list of exactly seven candidate paths plus lowercase `sha256:<64 hex>` values. It does not
list itself or the bootstrap. The manifest and bootstrap each have an explicit byte limit. Candidate
source/text boundaries retain their existing limits and UTF-8/LF rules.

The bootstrap reads manifest, verifier and runner paths once each. It compiles the verifier and runner
from the exact byte objects whose Digests it checked. The verifier accepts authenticated manifest bytes
and the bootstrap's parsed bindings; its pure parser independently parses those same bytes and bootstrap
requires exact binding-map equality before verification continues. Any API that accepts only
`root + expected Digest` and reopens the manifest is forbidden. The runner accepts the already
authenticated verifier/authority context and must not load or select a verifier through an embedded
Digest. Envelope candidate bindings come only from the bootstrap's one authenticated manifest parse,
not from a later authentication or current-tree recomputation.

Replacement of a pathname after its controlled open cannot change the pinned bytes or descriptors
used by the invocation. Such a replacement is attributed to descriptor pinning, not falsely claimed
as a Digest rejection. An ancestor renamed after its descriptor is pinned either leaves the operation
on the original pinned tree or causes a closed failure; it must never redirect the read into the
replacement tree.

## Required no-Git and authority matrix

Preserve every applicable r7 and r6 behavior assertion. Add separately named tests whose setup proves
the intended gate rather than accepting any generic exception.

### Launcher and pre-load bootstrap matrix

1. A complete no-Git baseline authenticates bootstrap bytes before compilation, then manifest,
   verifier and runner in the exact order above; an audit trace asserts one read of each authority
   path and no candidate import/module load before its Digest check. The open/close ledger is balanced,
   the borrowed root remains valid until launcher cleanup, and launcher cleanup closes it exactly once.
2. Missing, malformed or stale expected bootstrap Digest fails before bootstrap compile. Drift of the
   bootstrap file fails there. A same-tree recomputed replacement bootstrap Digest supplied as
   candidate input cannot replace the separately fixed reviewed value.
3. Missing, malformed or stale expected manifest Digest fails before manifest parse or candidate
   load. Manifest drift, manifest regeneration after candidate drift, and a caller-selected replacement
   manifest plus recomputed Digest all fail against the unchanged reviewed value.
4. Direct bootstrap/runner/verifier CLI self-selection is rejected. Omitting either external Digest,
   deriving either from repository bytes, bypassing verifier or runner pre-load checks, compiling
   different bytes, or reopening manifest/verifier/runner after authentication is independently
   rejected and named.
5. Replacing manifest, verifier or runner path after its controlled read does not change the pinned
   bytes used downstream. Tests assert byte identity/read counts and do not misattribute this case to
   a Digest mismatch.
6. Every early failure above, including expected-Digest validation, bootstrap/manifest/verifier/runner
   path, type, size, Digest, parser and compile failure, independently asserts prompt return, balanced
   intermediate/final opens and closes, a still-valid borrowed root before launcher cleanup, and one
   final launcher-owned root close. No generic exception assertion substitutes for this ledger.

### Descriptor-relative filesystem matrix

1. Canonical root/bootstrap/manifest/verifier/runner paths pass; alternate path, same-bytes alternate
   file, symlink at every path depth, directory, device/FIFO where safely constructible, multi-link
   final file, missing path, oversized file and non-normalized relative path each fail at a named
   filesystem gate. A FIFO fixture specifically proves `O_NONBLOCK` open, pre-read `fstat` rejection,
   prompt return and exact descriptor cleanup; no test opens an unsafe host device.
2. A deterministic hook replaces an ancestor between component opens. The test proves that pinned
   descriptors cannot traverse into the replacement tree and checks descriptor cleanup.
3. Each of the seven candidate files is changed independently in a complete no-Git copy. Verifier and
   runner drift fail before compile; every remaining drift fails against the one parsed manifest map.
4. Descriptor-relative bounded inventory independently rejects one extra regular file, extra directory,
   symlink, `__pycache__` directory, `.pyc` file and special entry where safely constructible. Each case
   asserts the named inventory gate, depth/count bound, balanced enumeration opens/closes and no use of
   Git or pathname recursion.
5. The exact seven-file candidate inventory plus the individually authenticated manifest/bootstrap
   paths prove the future nine-path allowlist. Immutable upstream inputs, marker/legacy absence and all
   inherited envelope bindings remain independently passing.

### Authenticated manifest parser matrix

The launcher first authenticates and loads the bootstrap without importing any candidate module. The
bootstrap authenticates the baseline manifest bytes, validates them with its own pure parser, then
authenticates and loads the verifier. The harness retains that exact manifest byte object. It proves
that bootstrap and verifier pure parsers return the identical exact seven-binding map for the baseline.
Parser unit cases then call both authenticated pure parsers separately; these mutations are
parser-contract tests, not newly trusted manifests.

Individually reject extra/missing/duplicate top-level fields; missing/extra/duplicate/reordered entry;
wrong schema version/namespace; absolute, dot-segment, empty, doubled-separator, backslash and other
non-normalized path; path substitution; malformed Digest; invalid UTF-8; CRLF; NUL; missing/extra final
LF; duplicate JSON key; noncanonical JSON; and oversized bytes. Every case names the parser gate. The
test authenticates the baseline bytes before deriving mutations and never authenticates a different
second read. Each mutation must be rejected independently by the bootstrap parser and verifier parser;
an earlier Digest rejection cannot receive parser credit. Neither r8 test module may import or execute
bootstrap, verifier or runner code at module scope; test fixtures obtain those modules only through the
authenticated launcher/bootstrap chain.

## Validation and staged gates

1. Confirm branch/HEAD, three trees, exact frozen r7/r6 technical files and manifests, r7 review
   reproduction, protected inputs and ProjectControl allowlist.
2. Obtain independent exact plan review=`0 blocker / 0 major / 0 minor`. A non-zero plan review permits
   only ProjectControl correction and re-review; it authorizes no technical file.
3. Obtain separate repository-owner authorization for the exact nine-path technical allowlist.
4. Create r8, run the full current/no-Git offline suite, externally bootstrapped verifier path,
   in-memory compilation, exact-tree, UTF-8/LF, marker/legacy/bytecode/cache absence and
   `git diff --check`. No direct candidate CLI result counts as authority evidence.
5. Freeze exact bootstrap, manifest and candidate bytes. Record bootstrap and manifest Digests only
   as external review inputs. Re-run every negative with both reviewed values unchanged.
6. Obtain independent pre-Commit review=`0/0/0`. Any non-zero candidate review rejects r8 and requires
   another indexed successor; no in-place technical repair is allowed.
7. Only separate repository-owner authorization may create an exact candidate Commit. Static
   acceptance would still not authorize runtime. Any future invocation requires a separately indexed
   runtime plan, usable reviewed adapter, independent launcher trust root and new owner approval.

## Formal current-state review result

The valid exact review returned `2 blocker / 5 major / 0 minor`:

1. ProjectControl asserted formal r7/r8 review provenance that did not exist;
2. all nine r8 technical paths bypassed valid plan review and owner authorization;
3. rejected-predecessor preservation and clean-three-trees consolidation were missing;
4. no reproducible external launcher trust-root source existed outside candidate tests;
5. the verifier bypassed required r24 `verify_candidate()` consumption and omitted the
   `metadata.declared_digest` binding;
6. candidate inventory and subsequent member reads were not pinned to the same namespace; and
7. launcher/bootstrap/descriptor/parser negative attribution and audit matrices remained incomplete.

The findings reject these exact r8 bytes. They may be retained only as immutable rejected evidence
under the separately indexed Repository consolidation plan. Any technical correction requires a new
namespace after that consolidation reaches clean three trees.

## Stop, rollback, deviation and remaining risk

Stop on protected-input drift, r1-r7 modification, extra path, any trusted Digest selected from the
tree being checked, candidate import before authentication, path reopen after authentication,
descriptor-relative traversal gap, incomplete negative attribution, Git dependency or external side
effect. Preserve a reviewable diff. Before a candidate Commit, rollback is limited to this plan's exact
technical allowlist; after any shared Commit, use another indexed successor instead of rewriting
history.

This static authority design proves only that one explicitly trusted launcher invocation can bind
reviewed bytes without Git. It does not prove Darwin primitive conformance, authorize runtime, explain
the historical no-record result, or elevate TF00, F3B2, Contract, Application, deployment or production
maturity. The default Darwin runtime still lacks a usable reviewed lifecycle/removal/publication
adapter.
