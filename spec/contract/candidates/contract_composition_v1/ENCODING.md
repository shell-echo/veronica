# CT56 finite assembly encoding

## Authority, consumer and scope

Accepted r27 member00 identity/stability, member11 ContractRevision/ContractArtifactGate
and ADR-BP00-004-R2 / ADR-BP05-002-R1 authorize typed member encoding and preserve
the distinction between integrity, complete semantic conformance, trust and Gate
results. This adapter chooses representation only. The existing CT49 branch and
its protected current-source semantics remain unchanged.

The only consumer is an offline Contract assembly validator, proposed tier
`internal_governed`. No issued predecessor, Application API, persisted platform
state, public compatibility promise or migration is created. Changes to the
selected corpus require a separately reviewed selection; an issued identity must
never be rebound. `assembly.json` is the finite candidate's selected content table,
not a mandatory repository inventory or ProjectControl Gate.

## Original files and selection

The byte-pinned `assembly.json` enumerates CT01–CT55 in slice order. Each row keeps
the actual candidate directory and its original Blueprint selection: CT01–CT05
are r26; the others r27. Each ordered file descriptor binds original relative
ASCII path, role, SHA-256 Digest and exact byte length. Paths reject dot/parent/
empty components, absolute paths, NUL and backslashes. The selected candidate
directories are read through CT49's descriptor-anchored bounded SafeTree; links,
hardlinks, nonregular files, omissions, insertions, changes and races reject.
No Git index/history or directory discovery chooses this corpus. Other unselected
candidate directories are outside it; their presence does not extend its claim.

Role mapping is `schema` for `schemas/`, `fixture` for `fixtures/`, and `conformance`
for remaining implementation, launcher, source-catalog, test and boundary-document
files. A role is an artifact classification, not a claim that every file is an
executable test or that every architecture predicate is covered. The three extra
files are canonical `metadata/assembly.json`, `metadata/encoding.json` and
`metadata/compatibility.json`; the latter two bind exact typed source refs in the
synthetic CT49 subject. Their declared compatibility is unresolved.

## Group and package bytes

For each role in schema, fixture, conformance order, sort files by ASCII path.
Each group is a closed JCS object `{format, role, files}`, where format is
`ct56-jcs-gzip-group-v1` and each row contains its descriptor plus `text`.
Text is strict UTF-8 decoded from the original file without normalization; encoding
it again must recover every original byte, including whitespace/newlines. Only
exact JSON strings, objects, arrays, Booleans, null and safe integers are admitted;
no floats, duplicate keys, BOM, nonfinite values, invalid scalars or coercion.
Depth is at most 32. The expanded byte and value budget is 384 KiB per group.
Append files greedily until either budget would be exceeded, then start the next
group; a single file that cannot fit rejects. There is no silent omission.

Compress each JCS group with the admitted standard-library `gzip.GzipFile`, level
9, mtime zero, empty filename. On consumption, read at most 384 KiB + 1 expanded
bytes, reject overflow, and require byte-identical recompression. This rejects
alternate gzip encodings, trailing bytes, concatenated streams, truncated data
and expansion bombs. No archive extraction, loader import or content execution
exists in this adapter. Its compression bytes are local to the exact admitted
toolchain; cross-implementation compatibility is not inferred.

Each compressed group becomes a CT49 member with its own role/path/Digest/length.
CT49 still requires at most 64 members, at most 1 MiB each, a complete package
under 8 MiB and its bounded directory layout. `ContractRevision` uses CT49's
canonical rules, exact accepted r27/56-ADR selection and explicitly synthetic
identity `ct56-fixture-contract-corpus`. Metadata source references bind complete
canonical `{kind, owner, id, revision, payload}` bytes. This finite encoder does
not add a GateSubject branch or apply a fallback Digest to other subject types.

CT49's optional noncanonical `provenance.json` remains ignored, as required by
ADR-BP00-004-R2: its addition/removal cannot alter subject identity or resolution.
It cannot supply a required member, currentness or authority. Other extra files
reject; no provenance exception is allowed inside the selected original corpus.

## Validation API and limits

`read_corpus(root)` verifies the original selected files and adds exact metadata.
`package(files)` returns the typed document and package bytes; it performs no
filesystem writes. `fixture_context(document)` constructs a clearly synthetic
protected current cut for tests. `verify(absolute_path, exact_ref, explicit_cut)`
first calls the actual CT49 resolver, then validates canonical compression/JCS,
every nested file, selected closure and exact deterministic grouping/subject.
It also meta-validates all schemas and resolves every declared `$ref` against
the local registry with remote retrieval disabled. Shape/reference closure is
not validation of every possible fixture or semantic decision.

Both original corpus and package validation are read-only. The total original
file/metadata budget is 10 MiB; SafeTree's existing per-tree limits also apply.
The trusted/exclusively owned host filesystem and admitted toolchain remain
premises. A protected cut does not authenticate an issuer or make its data live.
No complete-runtime export, full conformance, authority bridge, Gate execution
or acceptance is returned. In particular, valid r27 packaging cannot relabel the
five original r26 candidate suites as r27 conformance.
