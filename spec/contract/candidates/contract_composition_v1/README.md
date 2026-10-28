# CT56 Contract artifact composition candidate

Unissued finite assembly adapter for the exact CT01–CT55 corpus: **55 candidates,
457 original files**, plus three explicit assembly/encoding/compatibility metadata
documents. It builds a typed synthetic `ContractRevision` and consumes the actual
pinned CT49 resolver. All subordinate files are then checked against the selected
paths, roles, lengths and Digests; all 64 schemas are checked with the admitted
Draft202012 validator and an offline reference registry.

This resolves a concrete assembly limit: CT49 permits 64 members and an 8 MiB
package, while this corpus has 457 files and 7,988,598 unframed bytes. Bounded JCS
groups with canonical gzip compression fit those limits without changing pinned
upstream implementations. Groups are never extracted or executed. The original
candidate bytes, including their r26/r27 selections, remain unchanged.

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/contract_composition_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/contract_composition_v1/run.py fixtures
```

The isolated launcher validates the accepted r27 tuple and existing admitted
Darwin arm64 tool environment. In a relocated no-Git source export, pass
`--tool-root /absolute/path/to/admitted/tools/contract`. No installation, network,
old feasibility or contained candidate suite is run. Fixtures are five selected
tests from the full new suite, not additional conformance obligations. Scratch
packages live only in owned `plans/contract_foundation/.checks/ct56-tests` children.

`artifact_assembly=verified` means the selected artifact corpus is intact and
structurally composable. `semantic_conformance` and `compatibility` remain
`unresolved`; all Gate, Contract issuance, authorization and maturity flags remain
false. The protected current cut is a fixture premise, not authenticated ownership.
The packaged source files are not a standalone runtime: running their own launchers
still requires their declared Blueprint packages and admitted toolchain. No complete
ConformanceSuite or issued ContractManifest is claimed.

See [encoding](ENCODING.md), [independent plan](../../../../plans/CT56_CONTRACT_COMPOSITION_AND_GAP_CONVERGENCE.md)
and the [whole-family gap register](../../../../plans/contract_foundation/CT56_COMPOSITION_GAPS.md).
The latter covers the current F00–F11 audit; it is not an exhaustive per-field /
per-predicate semantic trace. That trace, r26→r27 compatibility and missing owner
consumption joins remain necessary before full Contract acceptance.
