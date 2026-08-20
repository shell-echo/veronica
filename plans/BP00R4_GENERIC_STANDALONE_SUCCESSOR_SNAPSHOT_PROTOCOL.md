# BP00R4 Generic Standalone Successor Snapshot Protocol

## Status and scope

in_progress. BP00R4 is a BP00-owned ProjectControl slice. Its B0
architecture-decision candidate defines a generic standalone successor-snapshot
protocol and an exact future B1 proposal. It is not Blueprint authority. It does
not create canonical Blueprint bytes, an AcceptanceRecord, a trusted tuple, a
verifier, fixtures, or a lifecycle conclusion.

The active B0 or finding-resolution ProjectControl writer may modify only STATUS.md,
plans/README.md, and this plan. All other Repository paths are read-only. In
particular, this ProjectControl phase cannot write
spec/blueprint/**, the BP01 plan, README/docs, or BP02-BP05.

BP00, BP00R1, BP00R2, and BP00R3 remain accepted. r7 is the current selected
accepted Blueprint input. r5 and r6 remain immutable, unaccepted historical
Candidates. BP01 remains blocked; BP02-BP05 remain planned.

This B0 finding-correction proposal must be frozen and independently reviewed as
one exact immutable Repository candidate by a reviewer who did not write it.
Until that review reaches 0 blocker / 0 major / 0 minor, r11 B1 is not authorized.
A review verdict, this plan, or its Repository provenance does not issue an
identity or make Blueprint content accepted.

The issued r9 B1 Candidate received independent 0 blocker / 1 major / 0 minor
review. Its Major is a ProjectControl protocol completeness defect: the new
ADR-BP00-008-R2 payload says "matching ADR heading", which is ambiguous and can
be read as reintroducing heading-to-identity binding. r9 and ADR-BP00-008-R2
remain immutable, unaccepted historical Candidate content. This correction
records and resolves only that defect through a distinct successor proposal.

The initial B0 independent review returned 0 blocker / 2 major / 0 minor. Its
two ProjectControl completeness findings were: the r8-specific owner issuance
pattern was not yet a generic downstream successor rule, and ADR declaration /
replacement bytes were not fully fixed by this protocol. The B0 finding-correction
candidate closed those two findings at independent 0 blocker / 0 major / 0 minor.

The separately issued r8 B1 Candidate received 0 blocker / 1 major / 0 minor.
The original Major is an incompatibility in the issued c14n-v1 rule: it requires
both byte-for-byte r7 R2 payload copies and an exact `## <identity>: ` payload
heading, although each immutable r7 R2 payload uses a descriptive heading without
the Decision Revision suffix. r8 and ADR-BP00-008-R1 remain immutable, unaccepted
historical Candidate content and are neither repaired nor rebound. The r9 Candidate
attempted to apply the corrected c14n-v2 rule but retained ambiguous canonical
wording. The r10 Candidate corrected that wording but its B1 review found one
verifier Major: the verifier checked that the expected identity field occurred once
but did not reject an additional foreign Decision Revision identity field after the
ADR and Blueprint Digests were recomputed. r10, ADR-BP00-008-R3, and c14n-v2 remain
immutable, unaccepted historical Candidate content and are neither repaired nor
rebound. The new proposal uses r11/ADR-BP00-008-R4 under the same proposed c14n-v2
semantics: a heading remains descriptive canonical payload text, never an identity
binding, and the verifier must enforce exactly one identity field for the current
payload identity and reject every foreign identity field. This correction changes
verifier enforcement only; it does not reopen c14n-v2 semantics, package topology,
member/Digest model, acceptance boundary, D boundary, or BP01 recovery boundary.

## Finding-resolution target proposals and identity boundary

The one concrete replacement B1 target proposal is:

| Role | Exact proposed identity | Status |
|---|---|---|
| BlueprintRevision | veronica-blueprint-kernel-v1-revision-0011 | non-authoritative, not-issued, not-accepted, not-current |
| BP00 Decision Revision | ADR-BP00-008-R4 | non-authoritative, not-issued, not-accepted, not-current |
| metadata protocol | veronica-blueprint-standalone-successor-metadata-v1 | existing issued protocol identity; not acceptance/current selection authority |
| canonicalization protocol | veronica-blueprint-standalone-successor-c14n-v2 | non-authoritative, not-issued, not-accepted, not-current |

The proposed r11, ADR-BP00-008-R4, and c14n-v2 are future B1 issuance targets,
not currently issued BlueprintRevision, Decision Revision, or canonicalization
protocol identities. metadata-v1 is an existing issued identity reused unchanged;
c14n-v2 remains the same distinct unissued proposal selected by the prior B0
decision; this correction only requires its verifier implementation to enforce the
already-required exactly-one identity-field grammar. Neither protocol identity
becomes an accepted/current revision or authority by that fact. No identity derives
acceptance/current selection authority from this plan.

Only a later explicit repository-owner B1 authorization, after this exact
finding-resolution candidate has independent 0/0/0 review, may issue the exact
r11, ADR-BP00-008-R4, and c14n-v2 identities together and activate the exact B1
paths below. That authorization must state that each proposed identity equals its
issued identity and that the reviewed B1 path set equals its writable allowlist.
Any identity, protocol, member, or path difference fails closed and requires a new
ProjectControl candidate and independent review. The B1 writer has no authority to
select, issue, substitute, renumber, add/remove, or reinterpret an identity,
protocol, member, or path.

Once B1 authorization has issued an identity, its canonical bytes, metadata,
member declaration, metadata protocol, canonicalization protocol, and declared
Digest bind one immutable BlueprintRevision. Any canonical change requires a
distinct BlueprintRevision; a changed ADR payload requires a distinct Decision
Revision. An identity is never rebound. An unaccepted or rejected Candidate is
immutable historical content, not a pre-issuance rebinding exception. Revision
numbers, latest, and current never provide selection or lifecycle authority.

## Generic downstream successor issuance and writer activation

After BP00R4 has been accepted, a downstream slice that needs a new standalone
successor under this protocol must use this exact VCS-neutral issuance procedure.
It does not receive an identity merely because r8 used the procedure, because a
revision number appears available, or because the package protocol is applicable:

1. The downstream ProjectControl slice prepares one non-authoritative successor
   proposal. It names exactly one proposed BlueprintRevision identity, every new
   Decision Revision identity needed by its content, every selected existing or
   proposed new metadata/canonicalization protocol identity, one complete ordered
   canonical member proposal, the exact canonical package path, the verification
   boundary, and its complete per-file canonical writer path proposal. A verifier
   implementation path is not part of this architecture-design proposal.
2. It freezes that proposal as an exact immutable Repository candidate. A
   reviewer who did not write it performs an independent read-only review of that
   exact candidate. A mutable worktree, general reconciliation state, another
   successor, historical review, or Git ancestry cannot substitute for the
   candidate. A non-0/0/0 verdict fails closed.
3. Only after that exact review reaches 0 blocker / 0 major / 0 minor may the
   repository owner separately issue the exact reviewed BlueprintRevision, every
   reviewed new Decision Revision identity, and every reviewed new protocol
   identity, then activate exactly the reviewed per-file writer allowlist. The
   authorization must restate that every proposal equals its issued identity and
   that every reviewed path equals its writable path.
4. Issuance is not acceptance. The ProjectControl proposal and its review remain
   non-authoritative for Blueprint semantics, and the writer may implement only
   the activated paths. The writer cannot choose, substitute, renumber, rebind,
   add, remove, or otherwise repair an identity, protocol, member, or path.
5. Any proposal/issued identity mismatch, protocol mismatch, path mismatch,
   additional member, missing member, or failed review requires a new
   ProjectControl candidate and new independent review. A rejected issued
   Candidate remains immutable historical content; it cannot be rebound or
   repaired in place.

This is a generic issuance/activation procedure, not a generic writer dispatch.
It does not authorize any downstream slice, does not alter BP01's separate
reconciliation/review/readiness/dispatch/baseline chain, and does not make
ProjectControl, owner issuance, a verifier, or Git an acceptance authority. r8
is an immutable failed first Candidate, not an applicability example or input;
r11's exact B1 authorization remains separately required.

## Generic protocol applicability and selection

veronica-blueprint-standalone-successor-metadata-v1 together with
veronica-blueprint-standalone-successor-c14n-v2 is an opt-in,
revision-agnostic protocol for a future BlueprintRevision that explicitly
declares both exact identities. It applies only to that selected revision
package. A consumer supplies exactly:

    (revision_id, expected_blueprint_digest, export_root)

The package metadata must match the supplied revision identity and the declared
Digest must match the supplied expected Digest before integrity is reported.
Unknown, unsupported, mismatched, or absent protocol identifiers fail closed. No
consumer or verifier may infer a protocol, package, identity, member set, or
applicability from a revision number, directory name, Git ancestry, branch,
worktree, latest, current, filesystem discovery, sibling package, registry, or
transport location.

r7 remains governed only by its accepted r7-specific metadata and
canonicalization identities. This B0 decision does not retroactively alter r7,
ADR-BP00-007-R2, veronica-blueprint-snapshot-metadata-v1, or
veronica-blueprint-snapshot-c14n-v1. c14n-v1 remains the immutable protocol used
by unaccepted r8; it is not reinterpreted, while c14n-v2 is the distinct proposal
for the corrected future r11 package.

## Package addressing and portable resolution

Every package using the proposed protocol has this canonical package path:

    spec/blueprint/revisions/<revision_id>

The exact metadata revision_id is substituted literally for <revision_id>. The
metadata canonical_package_path must be byte-for-byte equal to that
repository-relative path. It is a canonical addressing value: every declared
canonical member key begins with it, and the key enters the Blueprint Digest.

export_root is only an existing physical transport directory. It is not an
identity, canonical member, Digest input, or rewriting rule. Physical resolution
is exactly:

    export_root / canonical_member_key

Moving the entire export root without changing canonical keys preserves the
Digest. Moving the package inside that root, accepting a separately supplied
package locator, suffix matching, or guessing a repository layout fails closed.
Verification reads no Git data, network resource, registry, base package,
ancestor closure, or historical package.

All canonical addressing is strict POSIX-relative text. It rejects empty values,
absolute paths, backslashes, NUL, duplicate separators, dot, dot-dot, path
escape, or a non-normalized spelling. The export root, every package-path
component, and every member must be reached through non-symlink directories; a
member must be a regular file. A symlink, nonregular entry, wrong package
identity, missing path, or two declarations resolving to one physical member
fails closed. The verifier never enumerates a directory to discover members;
undeclared files cannot become canonical.

## Metadata wire grammar

The metadata lives exactly once in the root README.md canonical member between
the exact ASCII marker lines:

    <!-- BLUEPRINT-METADATA-START -->
    <!-- BLUEPRINT-METADATA-END -->

The exact opening fence is the three ASCII grave-accent bytes followed by `yaml`
and LF; the exact closing fence is the three ASCII grave-accent bytes and LF.
The enclosed bytes are exactly that one yaml fence. The content has no blank
lines, comments, quoting, escaping, aliases, duplicate fields, unknown fields,
or additional whitespace, and its keys occur in this exact order:

    metadata_version: veronica-blueprint-standalone-successor-metadata-v1
    revision_id: <identity>
    canonicalization: veronica-blueprint-standalone-successor-c14n-v2
    physical_representation: standalone_snapshot
    digest_algorithm: sha-256
    canonical_package_path: spec/blueprint/revisions/<same-identity>
    declared_digest: sha256:<64-lowercase-hex>
    canonical_members:
      - <canonical-member-key-1>
      - <canonical-member-key-2>
      ...

<identity> is ASCII and matches [A-Za-z0-9][A-Za-z0-9._:-]{0,199}. Digests use
lowercase sha256: plus exactly 64 hexadecimal characters. Every member key is an
exact normalized canonical-package-path prefix followed by one nonempty,
normalized POSIX relative member name. The ordered list contains at least one
item, has no duplicate, and contains README.md and DECISIONS.md at their
package-root keys exactly once. Member count and order are revision-specific;
there is no generic four-member topology. A malformed fence, scalar, field,
list, count, duplicate, missing required member, extra member, reorder, or
substitution fails closed rather than being normalized.

All canonical member bytes are UTF-8 without BOM, LF-only, and exactly one final
LF. The metadata block itself is ASCII. The README.md canonical representation
replaces only its single metadata-block line:

    declared_digest: sha256:<64-lowercase-hex>

with:

    declared_digest: SELF_REFERENCE_EXCLUDED

Every other byte of every member is used as written. No other self-reference
exclusion exists.

## Canonical Digest

The proposed canonical stream is SHA-256 over these exact byte-framed fields:

    veronica-blueprint-standalone-successor-c14n-v2 NUL
    decimal-byte-length(metadata_version) NUL metadata_version NUL
    decimal-byte-length(canonicalization) NUL canonicalization NUL
    decimal-byte-length(revision_id) NUL revision_id NUL
    decimal-member-count NUL
    for each canonical member in declared order:
      decimal-byte-length(canonical-member-key) NUL canonical-member-key NUL
      decimal-byte-length(canonical-member-bytes) NUL canonical-member-bytes NUL

Every decimal value is base 10 without a sign or leading zeroes except the single
digit 0; the member count is positive. metadata_version, canonicalization,
revision identity, ordered canonical keys, and exact canonical bytes are thereby
bound. The output is lowercase sha256: followed by the hash hexadecimal.

The AcceptanceRecord, trusted tuple, Git data, ProjectControl, review verdict,
lifecycle state, physical export_root, verifier, and every nonmember are
excluded from this Blueprint Digest. Changing any canonical input produces a new
BlueprintRevision rather than altering this protocol or silently repairing a
declared Digest.

## Standalone ADR model and explicit replacement

DECISIONS.md is a required canonical member. It carries all local canonical
payloads for the final complete ordered effective ADR set and binds each payload
with veronica-adr-c14n-v2. No resolver reads an earlier Decision file, base
package, Git object, ADR family/name, numeric suffix, directory order, latest,
or current to obtain, replace, order, or validate an ADR.

For a successor package, DECISIONS.md has one contiguous declaration/payload
cluster. It starts with the inherited block marker and ends with the final
effective payload end marker. Between sequential grammar elements, no byte
occurs beyond the terminal LF explicitly required for the preceding line. In
particular, a blank line or any other intervening byte sequence is forbidden.
The literal marker lines, each at column one and ending in LF, occur only in this
order:

    <!-- ADR-INHERITED-EFFECTIVE-START -->
    <!-- ADR-INHERITED-EFFECTIVE-END -->
    <!-- ADR-EFFECTIVE-START -->
    <!-- ADR-EFFECTIVE-END -->
    <!-- ADR-REPLACEMENTS-START -->
    <!-- ADR-REPLACEMENTS-END -->
    <!-- ADR-CANONICAL-START:<effective-identity> -->
    <!-- ADR-CANONICAL-END:<same-effective-identity> -->

The declaration blocks occur exactly as inherited, then effective, then
replacement. They are followed by exactly one canonical start/end payload pair
for every and only every effective_adrs identity, in effective_adrs order. An
identity appears in exactly one pair. Each inherited/effective declaration block
is exactly:

    its start marker and LF
    | Decision Revision identity | Canonicalization | Declared Digest | and LF
    |---|---|---| and LF
    zero or more exact inherited/effective rows
    its end marker and LF

Each replacement declaration block is exactly:

    its start marker and LF
    | Replacement identity | Replacement Digest | Target identity | Target Digest | and LF
    |---|---|---|---| and LF
    zero or more exact replacement rows
    its end marker and LF

An inherited/effective row is exactly this ASCII lexical template, including one
ASCII space after every opening or interior vertical bar, one ASCII space before
every closing or interior vertical bar, the Markdown backticks, and LF:

    | `<identity>` | `veronica-adr-c14n-v2` | `sha256:<64-lowercase-hex>` |

A replacement row is exactly this ASCII lexical template, with the same spacing,
backticks, and LF:

    | `<replacement-identity>` | `sha256:<64-lowercase-hex>` | `<target-identity>` | `sha256:<64-lowercase-hex>` |

The fixed declaration blocks contain no other line type, leading/trailing
whitespace, Markdown quoting, alternate table syntax, escape, comment, or
prose. Their empty representation is precisely the marker, header, separator,
and end-marker lines with no row.

Every effective payload pair is exactly:

    <!-- ADR-CANONICAL-START:<identity> --> and LF
    payload bytes
    <!-- ADR-CANONICAL-END:<same-identity> --> and LF

The payload begins at column one with exactly `## `, followed by one nonempty
descriptive heading and LF. Its heading is canonical payload text but is not a
Decision Revision identity, does not need to contain one, and is never an input
to identity binding, replacement, ordering, applicability, family/suffix
inference, selection, or authority. It contains exactly one identity field line
at column one in this form and ending in LF:

    - Decision Revision identity: `<identity>`

No other line may match this identity-field grammar with a second current identity
or a foreign Decision Revision identity. A missing field, duplicate current field,
or foreign identity field is invalid even when the enclosing ADR declaration and
Blueprint Digest are recomputed. The future verifier must enforce this exact
grammar rather than merely counting occurrences of the expected identity line.

It ends with exactly one LF immediately before its end marker. The end marker is
immediately followed by the next effective start marker, or is the final LF of
the declaration/payload cluster. The start-marker identity, the one field
identity, the end-marker identity, and the matching effective declaration identity
must be byte-for-byte equal; the payload Digest must equal that declaration's
Digest. No payload marker, field identity, declaration identity, or declaration
row may be duplicated, omitted, reordered, substituted, or malformed.

The three declaration blocks have these meanings:

1. inherited_effective_adrs: a local canonical comparison declaration of the
   prior effective identity/Digest sequence explicitly selected for this
   successor. It neither identifies nor locates a historical package and is not
   a base or external verification input.
2. effective_adrs: the final complete ordered identity/Digest sequence whose
   local canonical payloads are present in this package.
3. adr_replacements: explicit replacement rows.

Every inherited/effective row uses the identity grammar above, exact
veronica-adr-c14n-v2, and one digest. Every replacement row uses four matching
identity/Digest scalars. All markers, headers, separators, rows, payload pairs,
and block order are fixed by this protocol. The future verifier must only encode
and enforce these exact bytes; it has no protocol-selection or grammar-design
authority. A malformed, duplicate, unknown, or omitted structure fails closed.

Replacement is never inferred. A replacement row is legal only when its target
identity/Digest occurs exactly once in inherited_effective_adrs, its replacement
identity/Digest occurs exactly once in effective_adrs with a local valid payload,
the two identities differ, and the replacement target is not also effective. A
target has at most one row, a replacement has at most one row, and rows appear
in the target's inherited order. A replacement cannot be another row's target; a
self-replacement, duplicate, conflict, replacement cycle, missing target,
obsolete/current mixed set, or implicit substitution is rejected.

The deterministic effective-order algorithm is:

1. Iterate inherited_effective_adrs in its declared order.
2. Preserve an unchanged entry at its position, or replace it in place with its
   one explicit replacement.
3. Append, in declared effective order, only new effective ADRs that are neither
   inherited entries nor replacement entries.
4. Require the resulting sequence to equal effective_adrs byte-for-byte by
   identity and Digest.

Thus unaffected inherited order cannot change, a superseded ADR is removed from
the final effective set, and replacement chains are one explicit hop per
successor: if R1 was replaced by R2, a later R3 must target R2 in its own local
inherited declaration, not infer or skip back to R1. The local inherited
comparison declaration records that semantic transition without requiring a
historical package at verification time. All final effective payloads are local;
the comparison declaration never causes inherited payload resolution.

For the proposed r11 target, the B1 package must locally declare the seven r7
effective ADR-BP00-001-R2 through ADR-BP00-007-R2 entries, append the proposed
ADR-BP00-008-R4, and use the empty replacement representation. The final
effective set therefore has eight local payloads in that order. The existing R2
payloads remain independent local snapshot bytes, not inherited runtime inputs.

## Ownership, acceptance, and portable verification

BP00 owns snapshot packaging, identities, metadata, canonicalization, canonical
Digest, ADR composition/replacement mechanics, portability, verifier boundary,
and AcceptanceRecord/trusted-tuple interaction. A downstream slice may propose
its domain member purpose and its own Decision Revision only under separately
accepted upstream authority; it cannot alter this protocol. A needed packaging
change stops downstream work and requires a new BP00 slice.

Candidate integrity verifies only the explicitly selected canonical package. It
accepts no record or trusted tuple inputs and claims no acceptance. Accepted
consumption additionally requires exactly one noncanonical ACCEPTANCE_RECORD at:

    spec/blueprint/revisions/<revision_id>/ACCEPTANCE_RECORD

The record uses the existing veronica-blueprint-acceptance-v1 wire order and
veronica-blueprint-acceptance-c14n-v1. It must bind the exact selected revision
identity, Blueprint Digest, and final complete ordered effective ADR
identity/Digest sequence. A package-external trusted tuple separately supplies
the exact authority identity, record identity, and expected record Digest.
Missing, malformed, duplicate, cross-revision, reordered, extra, or mismatched
records, bindings, or tuple values fail closed. Canonical integrity, a local
verifier, Git, review, and ProjectControl never become acceptance or trust
authority.

Both candidate and accepted verification work after copying only the selected
package under an arbitrary export_root with no .git, network, registry, base,
ancestor closure, or historical package. Rollback is an authorized explicit
selection and independent verification of another immutable package; there is no
fallback, auto-upgrade, merging, reconstruction, or mutable current pointer.

## Replacement B1 exact path proposal

The finding-resolution B1 proposal is complete, per-file, and has no glob or
placeholder. It is not writable until the separate owner B1 authorization issues
the exact proposed r11, ADR-BP00-008-R4, and c14n-v2 identities above:

| Path | Role |
|---|---|
| spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0011/00_ARCHITECTURE_BASELINE.md | canonical |
| spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0011/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md | canonical |
| spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0011/DECISIONS.md | canonical |
| spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0011/README.md | canonical |

The four canonical files have a locked content boundary. B1 must copy the r7
00_ARCHITECTURE_BASELINE.md and 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md payloads
byte-for-byte as local r11 members. It must copy the local canonical payloads for
ADR-BP00-001-R2 through ADR-BP00-007-R2 byte-for-byte into r11 DECISIONS.md; their
new enclosing declarations are allowed only where this protocol requires them.
The only new Decision Revision payload is proposed ADR-BP00-008-R4. It must
faithfully encode the already locked generic snapshot protocol, including the
descriptive non-authoritative payload-heading grammar, marker/field/declaration
identity binding, generic downstream successor identity issuance, and writer
activation rule. The r11 README.md may define only
the r11 metadata, selection, package, Digest, ADR, acceptance, and portability
rules selected here. No B1 path may alter BP01-BP05 domain semantics, Kernel fact
ownership, Contract/Application/Module, Gate/Evidence, or maturity.

The B1 candidate has exactly the four canonical members above. It has no
repository verifier path, fixture-directory path, or other implementation file.
The verifier boundary remains an architecture requirement: any later validation
implementation must accept only an explicit root, expected revision identity, and
expected Blueprint Digest; accepted-consumption mode additionally accepts the
complete external trusted tuple. It must not accept an independent package
locator, select a protocol, use Git/discovery, or claim lifecycle authority. Its
positive and negative fixtures are validation requirements only and must be
constructed outside the Repository package, leaving no Repository artifact. The
implementation and its transient fixtures are not B1 canonical content. Only a
later D2 authorization may add its exact ACCEPTANCE_RECORD; no other package path
is authorized by B1 or D2.

The validation requirements include at least these cases:

| Fixture class | Required result |
|---|---|
| exact r11 selected tuple, local four-member list, complete eight-ADR set, and relocated no-Git export | candidate integrity succeeds without acceptance claim |
| matching record and external tuple after D2 | accepted consumption succeeds |
| wrong/unknown protocol, identity, Digest, package map, metadata grammar, member key/count/order, or ADR block | reject |
| empty or malformed descriptive payload heading | reject |
| start marker, one identity field, end marker, or effective declaration identity mismatch, even if the ADR declaration and Blueprint Digest are recomputed | reject |
| missing identity field, duplicate current identity field, or any additional foreign Decision Revision identity field, even if the ADR declaration and Blueprint Digest are recomputed | reject |
| declaration Digest that differs from the exact canonical payload | reject |
| attempt to infer identity, replacement, ordering, or applicability from a payload heading, ADR family/name, or revision suffix | reject |
| missing, extra, reordered, substituted, duplicate, changed, path-escaping, symlinked, or nonregular member | reject |
| duplicate/conflicting ADR, missing target, duplicate/multiple replacement, cycle, implicit family/suffix substitution, obsolete/current mix, or unaffected inherited reorder | reject |
| record/tuple missing, duplicate, cross-revision, reordered, extra, or Digest-mismatched | reject |
| Git, directory/registry/latest/current discovery, base/history lookup, or identity rebind attempt | reject |

## Lifecycle, review, and downstream boundary

After B0 review reaches 0/0/0, the only permitted sequence is:

    separate owner B1 authorization and exact identity issuance
      -> B1 candidate preparation on the four exact canonical paths
      -> freeze exact immutable B1 candidate
      -> independent read-only B1 review at 0/0/0
      -> separate D1 owner authorization and package-external trusted-tuple issuance
      -> D2 one-path AcceptanceRecord materialization and freeze
      -> independent read-only D3 review of that exact D2 candidate at 0/0/0
      -> separate D4 Repository closeout authorization

B1 review does not enter D1; D1 does not create the record; D2 does not enter
D3; D3 does not perform D4; and D4 does not recover BP01. D4 is already locked
to these seven ProjectControl/navigation paths only:

1. STATUS.md
2. plans/README.md
3. plans/BP00R4_GENERIC_STANDALONE_SUCCESSOR_SNAPSHOT_PROTOCOL.md
4. README.md
5. docs/README.md
6. docs/ROADMAP.md
7. docs/TERMINOLOGY.md

It may only synchronize proven lifecycle/navigation facts. It cannot create or
modify canonical content, an AcceptanceRecord, a trusted tuple, or BP01 state.
Git provenance may select an immutable candidate for review or rollback, but is
not a Blueprint identity, canonical/Digest input, lifecycle authority, or
long-lived ProjectControl fact.

BP01 remains blocked through B0, B1, review, D1-D4, and BP00R4 closeout. Only
after BP00R4 is accepted may a new BP01 reconciliation candidate be prepared,
then independently reviewed as that exact candidate at 0/0/0, followed by a
separate owner blocked -> ready transition, a separate owner dispatch,
ready -> in_progress, and a newly verified clean/no-lock/no-drift writer
baseline. Historical readiness, dispatch, baseline, and root-path allowlist do
not recover. BP02-BP05 remain planned.

## Applicable inputs, validation, and stop conditions

Applicable read-only inputs are the root AGENTS.md, STATUS.md, plan index, this
plan, the BP01 plan, spec/blueprint/AGENTS.md, and the accepted r7 README,
Decisions, AcceptanceRecord, and verifier. r7's accepted binding is
veronica-blueprint-kernel-v1-revision-0007 /
sha256:b9ced7debc0b6e9350e0215f0f54827405d8a84a3bbc7314d1452b363c814fd2 /
veronica-repository-owner / 9f02210e-3a17-45ce-a542-21fc30eed1f5 /
sha256:308e823b9066ffbb0fb3bd21d2973113ce32cc3fa9a7145e47586021565499a9.

Before finding-resolution freeze, verify the exact three ProjectControl changed
paths, Markdown relative links, git diff --check, clean worktree/index/untracked
state, one worktree, no Git lock, no second writer, r7 strict accepted-consumption,
and r4 strict accepted-consumption regression. Confirm every
`spec/blueprint/**` path, r2-r8, the BP01 plan, README/docs, and BP02-BP05 remain
unchanged. A drift in those protected inputs, scope, clean single-writer
environment, or acceptance verification stops the work. Do not repair a protected
input or widen the allowlist.

After this finding-resolution candidate is committed, the next stage is only
independent read-only review of that exact candidate. Only a 0/0/0 verdict may
precede separate owner issuance of r11/ADR-BP00-008-R4/c14n-v2 and a separate r11 B1 writer
authorization. No accepted package, Candidate identity, or shared history is
rewritten.
