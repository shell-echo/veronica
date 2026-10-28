# Skill content finite Contract candidate

CT13 implements F02.6 from accepted Blueprint r27 as an **unissued partial
Contract candidate**. It supplies logical Skill identity, immutable package
revisions, exact content manifests and independent classification decisions.
It does not install a Skill or execute a classifier or any package content.

The three classification outcomes are `declarative_only`, `executable_bearing`
and `unresolved`. All supply only exact inputs for later BP03 decisions; none
grants parsing, installation, activation, execution, qualification or maturity.
Unknown, partial, conflicting, stale or uncovered inputs stay unresolved.

Use the admitted offline environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/skill_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/skill_v1/run.py tests
```

The launcher verifies the complete accepted r27 package and exact tool bytes
before execution, then rechecks the tools afterward. CT01 JSON/JCS and CT02
lineage primitives are pinned through the reused CT07 record helper. No new
package, real content parser, network or Git history is required.

See [encoding and limits](ENCODING.md), [implementation plan](../../../../plans/CT13_SKILL_CONTENT_IDENTITY_AND_CLASSIFICATION.md),
[review record](../../../../plans/contract_foundation/CT13_REVIEW.md) and
[tool admission](../../../../tools/contract/README.md).
