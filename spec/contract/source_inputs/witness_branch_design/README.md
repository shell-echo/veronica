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
