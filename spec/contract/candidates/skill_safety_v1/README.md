# CT28 finite Skill-safety candidate

Unissued partial Contract candidate under accepted r27 member07 and
ADR-BP03R3-003-R1. Its independent Skill Safety Authority issues immutable
`satisfied`, `denied` or `unresolved` decisions for one exact package, later
action, purpose, lineage and complete current input set.

Actual CT13 consumes package/classification and revalidates the full content
manifest. Other safety and BP03R2 prerequisites are explicitly protected
normalized projections, not live composition with CT27 or those owners.
No scanner, installer, parser, interpreter or executor is run; satisfied safety
is only a possible input to a later BP02 owner and grants no lifecycle action.

[Encoding and limits](ENCODING.md), [plan](../../../../plans/CT28_SKILL_SAFETY.md),
[review](../../../../plans/contract_foundation/CT28_REVIEW.md).

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/skill_safety_v1/run.py fixtures
/usr/bin/python3 -I -S -B spec/contract/candidates/skill_safety_v1/run.py tests
```

The unchanged admitted native Darwin arm64 runtime and accepted r27 are verified
before execution; tools are rechecked afterward. A no-Git export can pass
`--tool-root` with the existing admitted tool directory. No environment is copied,
new dependency installed, network action taken or feasibility experiment repeated.
