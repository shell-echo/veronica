# CT47 Witness independence and execution candidate

Unissued finite F09.2 Contract candidate, locked to accepted r27 member10 and
ADR-BP05-001-R1. See [encoding](ENCODING.md) and the indexed
[implementation plan](../../../../plans/CT47_INDEPENDENCE_AND_EXECUTION.md).

This executable oracle consumes real pinned CT46 Scenario/Applicability replay.
It freezes a complete pair/repetition schedule before any execution start, separates
restricted admission from operation authorization, records immutable per-run reports,
and derives every required branch verdict. It preserves failed runs and new retry
identities; it never selects only the best runs. The explicit zero target declaration
produces zero extension rows and retains all Kernel obligations and the real pair.

All implementation and execution observations in local fixtures are synthetic
protected premises. No runtime/provider is executed by this candidate. Conditional
`passed` and `counted` fields test rules under those premises; they are not issued
Witness results, real implementation evidence, portability, qualification or Gate
success. Every permission/maturity flag is false. Real BP02 admission/BP03 operation
and BP04 cleanup adapters, independent runtime proof, F10 trust/current environment
and full Contract composition remain required later work.

Use the admitted tools, without copying a virtual environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/witness_execution_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/witness_execution_v1/run.py fixtures
```

For an exact no-Git export, supply `--tool-root` pointing at the separately admitted
original `tools/contract`. The launcher verifies pinned upstream bytes and accepted
Blueprint inputs; it does not fetch, install or modify dependencies.
