# CT41 Skill lifecycle and interoperability mapping

Unissued finite F08.3 Contract artifact under accepted r27 member09 and
ADR-BP02R3-001-R1. [Encoding](ENCODING.md) defines the bounded oracle;
[plan](../../../../plans/CT41_SKILL_LIFECYCLE_AND_INTEROPERABILITY.md) records
scope and validation. This is not a complete accepted Contract or Application.

Skill Lifecycle Authority consumes actual pinned CT13 content/classification and
CT28 Skill Safety history. Installation, activation, fresh consumption, sharing,
revocation, updates, re-import and uninstall keep current access, interpretation
and execution boundaries distinct. Skill content is not the importer Module.
Interoperability Mapping Authority maintains a separate stream for each exact
role/direction/profile key; specification, SDK and implementation revisions remain
separate, and every semantic mapping component must be known.

Positive cases are bounded synthetic restricted tests. Protected external-owner
premises are not client-supplied authority. No Skill/Module/Provider is executed,
no protocol implementation is selected, and no MCP/Agent Skills compatibility,
public profile, formal admission, Gate or production claim is created.

Run with the existing admitted Darwin arm64 tool closure:

```
/usr/bin/python3 -I -S -B spec/contract/candidates/skill_lifecycle_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/skill_lifecycle_v1/run.py tests
```

An identical no-Git export uses `--tool-root` pointing to the original admitted
`tools/contract`. No environment copying or dependency/feasibility rerun is required.
