# bp00_package_v1 (CT433)

This entry-only shape fixture accepts three local, synthetic labels. It checks label type and
presence and preserves accepted labels verbatim. The separate
[206-parent matrix](../../../../plans/contract_foundation/R36_BP00_PACKAGE_C3.md) records every parent as `out`
and retains the original `open` / `not_executed` disposition. Fixture tests exercise local
structure only. Contract conformance, actual source reads, execution and Gate evidence require
their own implementation and validation.

Run `python3 -B spec/contract/reference_models/bp00_package_v1/test_bp00_package.py` from the repository root with the default interpreter flags.
