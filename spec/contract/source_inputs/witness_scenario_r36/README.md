# Finite r36 native Scenario content candidate

An unissued private C3 component selected against the complete accepted r36 package,
all sixty effective ADRs and an independently fixed outside acceptance tuple. This
is a separate profile: the old `witness_branch_design` r34 component, its launcher,
schemas and evidence remain unchanged. This is not a pin-only migration, a current
Contract issuance, a Scenario registration, source authentication or permission.
The [plan](../../../../plans/CT319_R36_NATIVE_SCENARIO.md) and
[field mapping](../../../../plans/contract_foundation/R36_NATIVE_SCENARIO.md)
state its scope and remaining obligations.

Reuse is deliberate: the finite branch/row/whole-closure algorithms and derived
regression fixtures come from CT281/282. Their small domain adapters are copied
into this separately selected profile so the fixed r34 dependency chain cannot
silently change meaning. Mature JSON Schema 2020-12, strict bounded JSON and RFC8785
remain the existing admitted implementations. This duplicate private adapter is a
maintenance cost until C4 chooses a unique implementation; no general JSON, schema,
CBOR or calendar framework is introduced.

`branch.py` validates each observation/outcome/unresolved/effect against its own
owner, boundary and subject. Negative/fault designs require prohibited effects;
explicit unmapped absence remains a gap. `scenario.py` validates typed root,
branch and coverage-row canonical frames, exact member Digests and order, all
bidirectional object/obligation links, declared subjects/lineage, two distinct
product designs, four MCP/Skill scope designs, fifteen selected Kernel rows and
positive/negative plus durable-fault information-layer requirements. These are
finite declared designs, not proof of real required coverage or two independent
real implementations. An empty public target list waives no Kernel row.

Every frame is at most 64 KiB/depth32; at most64 branches and exactly15 rows sum
with the root to at most2 MiB. Only the two fixed local schemas resolve; remote
retrieval is forbidden. Setup is ordered, counts are exact integers and native
window endpoints are strict Gregorian UTC seconds with lower < upper. These
content budgets are not OS resource controls. `scenario_ref` accepts only complete
validated closure, never an arbitrary root dictionary or incomplete members.

The native root explicitly selects `finite-kernel-r36-v1`, its window requirement
`required` or `optional`, and `proleptic-gregorian-utc-seconds-v1`. `validity` is a
window or explicit null. Required+null is representable incomplete design content;
new use remains unresolved/blocked. Optional+null adds no time prerequisite.
Optional with a declared window still constrains new use. Endpoints remain
unresolved because r36 defines no global inclusivity. The selected profile and
window cannot override another owner's validity or create trusted time.

`native.compare` validates both actual and independently selected expected complete
root/branch/row closures, then calls CT317 on exact Ref, logical authority key,
whole root bytes and known permanent-version claims. Child bytes are transitively
bound by root Digests. The expected Ref is independently supplied and must equal
the fully validated expected root. The caller must independently select that
entire expected closure before receiving actual input; equality does not prove
selection independence or lawful acquisition. Known claims are neither a complete
store nor authenticated registration. No version ordering or Scenario current head
is introduced.

`native.design` extracts profile/window only after full native validation.
`native.assess` joins both complete independently selected native designs and one
separately selected occurrence to actual CT318 `window.assess`. UTC seconds are
computed by integer day/second arithmetic from epoch, without host-clock reads,
floating timestamp, timezone inference or normalization. The caller supplies the
time claim in that exact domain with bound consumer/occurrence/phase/sample. It
still must establish governed provenance and freshness independently. Content
extraction does not authenticate profile authority, clock, source or original
current inputs. Returned CT317/CT318 results keep their original conservative
unproven lists and seven permission flags false; replay cannot refresh them.

New assessment/execution/repetition/proof consumption differs from historical
comparison, in-flight observation, stop/cleanup/recovery. Existing controls and
stopping rules remain required, with no automatic cancellation/restoration,
historical rewrite, Kernel waiver or override. Ordinary Handling, final OAD,
source disclosure and limited OAD A/B, source trust, original input currentness,
actual boundary, atomic registration/idempotency/publication/audit/recovery and
Applicability/verdict/Gate remain separate C3 work, as does full C2/C3 closure.
S1–20 and the49 r36 architecture cases are not executed by these synthetic tests.

Run only with the exact repository-private admitted tool view:

```sh
/usr/bin/python3 -I -S -B spec/contract/source_inputs/witness_scenario_r36/run.py --tool-root /absolute/path/to/admitted-tools
```

The host stdlib verifies current lock, all nine archive hashes/sizes, runtime tree,
wheel RECORD and installed site before supplier import and again after validation.
The child uses isolated/no-site/no-bytecode Python, explicit paths and minimal env.
This is offline repository artifact validation under the existing bounded tool
admission, not real Scenario/SDK/VM/security software/platform execution. The old
external workspace is only a candidate byte source, never architecture authority;
no outside writes, installer hooks, package resolution, download or global changes.
