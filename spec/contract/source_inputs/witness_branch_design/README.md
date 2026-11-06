# Witness branch design relation candidate

An unissued finite C3 component under the currently selected accepted r34. It
encodes one branch's design relationships, not a complete WitnessScenarioRevision,
an Applicability decision, an observation, an execution or a verdict. The source
and current C2 disposition are in [the semantic mapping](../../../../plans/contract_foundation/WITNESS_BRANCH_BINDING.md).

`branch.schema.json` is closed JSON Schema 2020-12. Parsing, resource bounds and
JCS reuse CT01's admitted codec; the fixed r34 tooling verifies the complete
15-member/60-ADR package and independently selected acceptance tuple. The schema
and loader are fixed by `source_binding.json`; no input supplies code, a schema
or a resolver. No new package is installed. Old CT46/47 and their consumers retain
their original inputs and pins. This component adds no candidate-inventory row.

## Content and relationships

`BranchDesign` has fixed encoding and BP05 Witness Scenario Authority issuer,
planned Scenario version identity, separate branch identity, exact immutable
fixture and selected Contract references, exact r34 Blueprint/BP05 ADR binding,
obligation definitions, branch mode, observation specifications, expected outcomes,
allowed unresolved alternatives and prohibited-effect requirements.

Scenario version identity is a design parameter without its own Digest, a global
head, successor or numeric revision rule. It is not an issued Scenario Ref. Fixture
identity is distinct. There is no execution identity or future source/result field.
Subjects discriminate `planned` identity from `existing` exact immutable reference;
encoding a planned subject does not require that a future WorkOrder already exist.

Every definition binds the selected exact Contract Ref, its member locator and
member Digest. The codec compares these declared bindings; it does not resolve,
execute, authenticate or prove the semantic adequacy of that member. Definitions
with the same locator cannot claim different Digests. Source references retain
original type, issuer, full version identity and Digest without rebinding. The
ContractRevision owner header is fixed to its upstream role; arbitrary domain
owner names in design expectations remain unverified, never registered authorities.

An observation specification declares its own original domain owner, exact boundary
definition and planned/existing subject, interface and source definition, and one
of `authoritative`, `recording`, `telemetry`. A label never authenticates a source.
Each expected outcome and allowed unresolved alternative names an existing
authoritative observation and must match that observation's own owner, boundary
and subject. The expected domain outcome value and definition remain explicit.
Conflicting multiple expected values for one observation reject in this finite
profile. Local labels are unique within each relation collection; dangling
observation links reject, including in allowed unresolved alternatives.

For a negative or fault branch at least one prohibited-effect requirement is
mandatory. Each requirement names its *own* original effect owner/boundary/subject
and an authoritative observation, or explicit `null` for an unselected mapping.
Outcome and effect owners may differ: an OAD denial and absence of a second
WorkOrder belong to separate original boundaries. Neither recording nor telemetry
can fill either requirement. The returned `unselected_absence` preserves the IDs
of null mappings. Positive branches may also declare effect absence. These lists
are selected design requirements, not proof of the complete forbidden-effect set.
The original eleven coverage rows and four scope cases are not a permanent enum
here; this component neither supplies their full coverage nor waives any of them.

## Comparison, phases and consumers

`encode(kind, value)` and `decode(kind, raw)` accept only `BranchDesign` or
`Expectation`. The latter includes a complete independently selected expected
design and its recomputed Digest. Inputs are bounded canonical bytes: 64 KiB,
depth 32, at most sixteen entries per array, NFC exact nonempty text without
control characters, wildcard or implicit latest/current names. These finite codec
limits are not runtime resource limits or policy thresholds.

`compare(raw, expectation_raw=...)` compares every root field and the complete
Digest. Callers must select the expectation independently before receiving actual
content; taking it from that actual content is circular and supplies no check.
Even exact matching returns immutable `unresolved=True`, all four source/permission/
execution/pass flags false and six explicit unproven obligations. Repeating the
same comparison returns the same local knowledge without refreshing currentness.
An explicit absence gap may match the independently selected gap; it remains a gap.
Malformed or inconsistent wire rejects locally, not as a failed platform Witness.

The Scenario design assembler is the first intended consumer of these relations;
the whole Scenario/Applicability and eventual branch evaluator must consume their
own exact bound inputs. C4 has not selected this component as the unique current
implementation. Design can precede execution; actual Witness work still needs
current MinimumTestAdmissionDecision, BP03 operation authority, resource/data
boundaries, lawful source/observation access and the exact environment. At execution
and verdict consumption, original-owner native content/cut/authentication and
current/revocation/expiry/drift must be checked independently. Missing, denied,
unavailable or unknown inputs stop the affected positive result. Old bytes or a
replayed receipt do not prove those conditions. Future actual observations and
cleanup must separately prove the outcome and every required absence requirement;
a declaration, ref, label or this comparison cannot substitute for them.

No source fetch/disclosure, state mutation, CAS, use consumption, installation,
SDK or real runtime is performed. The native domain definition codecs, source trust
and lawful current reads, full Scenario/Applicability closure, execution/cleanup
and individual verdict remain open. [The plan](../../../../plans/CT281_WITNESS_BRANCH_DESIGN_BINDING.md)
records the exact finite delivery and tool preflight recovery.

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/witness_branch_design/run.py --tool-root /absolute/path/to/admitted/tools
```

The default tool root is `tools/contract`. Drift fails before dependency import.
Tests are synthetic design comparisons only. An exact no-Git export can use the
same separately admitted tool root; no virtual environment is copied into it.

## Finite whole Scenario content

`scenario.py` adds a finite Kernel design-content codec, reusing the unchanged
branch codec. It is an unissued source-input candidate, with no new public
Application surface or candidate inventory entry. It does not migrate CT46/47,
issue a Scenario, or produce Applicability/execution/verdict/current knowledge.
The [current field/phase mapping](../../../../plans/contract_foundation/WITNESS_SCENARIO_CONTENT.md)
states exactly what is encoded and what remains open.

The root `Scenario` contains a claimed Scenario version identity/issuer, exact
Blueprint and all sixty selected effective ADRs, Contract, purpose, Kernel subject
class, fixture/source references, required planned/existing subjects and declared
lineage constraints, high-level input requirements, environment, setup/order,
evaluator, sampling, limits, cleanup/rollback/stopping and validity. High-level
authorization/admission/source-cut definitions are requirements on future use;
they do not pre-store future WorkOrder, OAD, execution, result or cleanup facts.
Two declared product lineages and four shared/private MCP/Skill scope designs
retain their separate bindings. Their private identity representation and source
labels do not establish a valid Lineage graph or protocol compatibility.

The root lists exact branch identities/Digests and fifteen coverage-row entries
with exact key/definition/Digest. Each `CoverageRow` is a separate canonical frame,
with its own explicit branch selections. A selection includes the exact branch
identity/Digest, complete selected expected/allowed-unresolved/effect objects and
local observation IDs. Each selected object must equal the corresponding native
object in that exact branch. Every selected row's obligation must belong to the
branch; all declared branch obligations, outcomes, alternatives, effects and
observations must be mapped back to some row. Local IDs never resolve across
branches by bare string. Shared branches retain each row's own selections.
All observation, outcome, alternative and effect subjects must be declared in the
root required subjects and lineage constraints, including effects whose absence
observation is null. A missing observation is not an exemption from subject binding.

Each row has positive and negative designs; durable recovery also has a fault
design. The operability row selects telemetry, and the whole declared profile
separates authoritative, recording and telemetry observations. Negative/fault
selections require effect requirements; `null` absence mappings propagate as
exact row/branch/effect gaps. Outcome and effect owners remain independent.
Fifteen keys constrain this selected finite r34 Kernel profile; they are not a
permanent Scenario/type enumeration. Empty public targets do not waive these
rows, create a real extension target or supply two real implementations. These
relations do not prove every named adversarial predicate or all forbidden effects.

Every frame uses the unchanged 64 KiB/depth-32 parser. A root declares at most
64 branch frames plus exactly fifteen row frames; their combined bytes including
root are bounded by 2 MiB. Caller inputs are explicit byte tuples, in declared
order, with no fetch, code execution or fallback resolver. Missing, extra,
duplicate, reordered, malformed or mismatched members reject. Across all frames,
exact Contract/fixture/Blueprint/Scenario binding and Ref/Definition consistency
are checked together. Setup prerequisites must precede their steps; integer
sampling/counts and calendar/validity ordering are checked. These are codec and
declared-policy checks, not OS resource enforcement or a trusted clock.

`encode`/`decode` support `Scenario`, `CoverageRow` and `Expectation`. Root encode
alone only validates root content; it does not validate unavailable child frames.
`scenario_ref(raw, branch_contents=..., row_contents=...)` validates the full typed
declared closure before deriving the `WitnessScenarioRevision` candidate Ref from
its canonical root bytes. The root binds all child Digests. There is no typed Ref
API accepting an arbitrary dictionary or an incomplete closure. Computing this
unissued content Ref does not authenticate its issuer or make it current.

`compare(..., expectation_raw=...)` requires a complete independently selected
expected root and its Digest. That root also fixes every branch and row Digest;
the actual member bytes must match the validated actual root. Callers must not
construct the expected root from an arriving actual payload. Every comparison
remains unresolved with all four source/permission/execution/pass flags false,
six explicit unproven obligations and all selected absence gaps. Repeating it
does not refresh any authority/current receipt. Domain/policy definition semantics,
actual required-source/effect coverage, namespace/lineage, lawful source cuts and
current reads, full Applicability, execution/cleanup and individual verdict remain
open, as documented in the mapping. No universal CAS/current-head protocol is added.

Only the two owned schemas resolve. Full r34 accepted metadata is checked under
the existing independent selection; caching the immutable ADR tuple is not caching
runtime source/currentness. Use the newly selected suite explicitly:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/witness_branch_design/run.py --suite scenario --tool-root /absolute/path/to/admitted/tools
```

The default `--suite branch` preserves the prior branch test selection. The new
suite checks complete synthetic declared packages; it never runs a Witness or SDK.
