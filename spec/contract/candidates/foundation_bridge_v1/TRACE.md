# CT57 finite foundation trace

`trace.json` is an unissued, checked declaration for the CT01–CT05 foundation
comparison. `validate_trace.validate_trace(graph=None)` rebuilds its inventories
from exact local source/artifact bytes, checks fixed `pins.SOURCES` and
`pins.UPSTREAM` hashes, then requires the caller graph or saved declaration to
match. `load_trace()` returns detached data. Neither function runs the old
fixtures, issues a Gate, grants authorization, or establishes full Contract
conformance; the bridge runner performs actual migrated fixture execution.

The graph selects all paragraph, bullet, code and table-row spans in r27
members 00/01, effective BP00 ADRs and ADR-BP01-009-R1, CT05's thirteen selected
regions, plus the relevant member04 and member11 regions. An individual source
unit has a file, line span, byte Digest, owner, disposition, source-audit
disposition when present, finite consumer and explicit gap. Selected-region
children deliberately overlap member00/01 units so their boundary is preserved.
These are **653 selected source-unit records**, not 653 distinct semantic
obligations: 585 `(source,start,end,Digest)` spans are distinct. The records
contain 285 table rows, 214 bullets, 146 paragraphs and eight code blocks;
67 are downstream-owned and 586 are source projections. The exact r27
Admission and Execution owner rows have no CT04 `rule` edge. The bridge overlay
and actual CT14→CT06 admission consumer are separately described in
`BRIDGE_TRACE.md`.

Every one of 36 original check dispatch labels links to its *applicable*
selected source-unit IDs and actual positive/negative fixture case IDs. Each
of the 304 old fixture cases separately records its *exercised* source units,
the check's wider `applicability_source_units`, an `evidence_claim` and any
`evidence_gap`. Reverse `cases` links use only exercised units. For example,
CT03's ControlPlane demotion case links only the ControlPlane audit row, not
the BusinessApplication row; CT04 table-source cases resolve the exact row
key; CT05 source cases resolve only their named region and probes select a
relevant clause. Shape, parse and resource failures do not become domain
proof. Four BP03 retention cases have no selected exact source unit and say
so explicitly. In total 27 cases have no selected domain evidence (23
shape-only, four retention outside this selection); 26 other cases link only
an encoding/resource rule. The 159 original `test_` methods are inventoried
as original unit tests, not claimed as per-obligation semantic proofs. Source
units carry reverse check, field and case links. ADR children have no
automatic family/keyword edges; selecting an ADR byte range is not evidence
that CT01–05 executed its every paragraph.

All 426 original Schema `properties`/`$defs` pointers are inventoried. A
`predicate-linked-shape` pointer is reachable from the literal
`Schemas.check(name,value,check)` `$defs/<check>` entry (including local
`$ref` dependencies), or from CT01/02's corresponding named Schema check.
CT02 additionally calls `Schemas.check('fixture', value, 'contraction')`;
that named fixture definition is predicate-linked, while other fixture
fields remain harness shape. `constructor-shape-only` pointers are reachable
from the root Snapshot constructor without a named dispatch predicate;
`fixture-loader-shape-only` belongs to the fixture harness. Unreferenced `$defs` declarations are
`declared-unused-shape`, never counted as constructor reachability. The current
declaration has 257, 58, 82 and 29 of these four dispositions respectively.
Shape reachability establishes the named finite consumer only;
it does not make a Schema field an authorization, admission or Gate decision.
Of the 653 selected source-unit records, 272 link to a finite CT01–05 check;
the other 381 retain a specific source/downstream gap. Five checks are
source-preservation or encoding only, three have negative-only cases, and 28
have bounded positive/negative execution cases. The old fixture outcomes are
99 `pass` and 205 `reject`; these are inventory counts, not a fresh run result.

Source/artifact reads use relative, no-follow directory traversal, regular
single-link files, nonblocking leaf opens (including FIFO rejection) and size
limits. Ordinary input files are capped at 1 MiB;
the declaration graph is capped at 4 MiB and caller-supplied graphs must be
plain bounded JSON values before copy or equality. The larger graph limit is
an operational allowance for the explicit reverse edges, not an expansion of
domain authority. Any fixed source or original artifact byte drift rejects
before a regenerated caller graph can be accepted. No network, dynamic trace
code execution, source revision inference, or old validator mutation occurs.
