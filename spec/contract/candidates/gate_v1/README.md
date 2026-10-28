# CT51 Gate definition, applicability and result candidate

Finite unissued F10.3 Contract candidate. The closed catalog, immutable Definition
and Applicability inputs, complete conditional verdicts and single Result owner
lifecycle remain separate from actual Gate execution and lifecycle decisions.
See [encoding](ENCODING.md), [plan](../../../../plans/CT51_GATE_DEFINITION_APPLICABILITY_AND_RESULT.md)
and [review](../../../../plans/contract_foundation/CT51_REVIEW.md).

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/gate_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/gate_v1/run.py fixtures
```

The isolated offline launcher checks the admitted tools and exact accepted r27
package. A no-Git export can use `--tool-root` with the separately admitted original
tool directory. No network, install, provisioning or actual Gate execution occurs.
Synthetic authority/currentness and evidence verification remain explicit protected
premises. A conditional `passed` never issues a real GateResult or any grant.
