## Summary

<!-- Describe what this PR changes and why. -->

## Type of Change

- [ ] Bug fix
- [ ] Feature / enhancement
- [ ] Documentation / examples
- [ ] Deployment / DX / CI
- [ ] Refactor / test improvement

## Affected Areas

- [ ] Core runtime / CLI (`src/veronica/`)
- [ ] Contracts / blueprints (`spec/`)
- [ ] Governed modules / skills (`modules/`, `extensions/`)
- [ ] Web Studio / BFF (`apps/web/`)
- [ ] Go Offline Witness (`tools/witness_go/`)
- [ ] Deployment / containers / workflows (`deploy/`, `Dockerfile`, `.github/`)
- [ ] Documentation (`docs/`, `README*.md`, `STATUS*.md`)

## Verification

<!-- List exact commands run and summarize results. Use `python3 -B` for Python runs. -->

```bash
git diff --check
```

## Compliance Checklist

- [ ] Changes respect the unidirectional architecture order (`spec/blueprint/ -> spec/contract/ -> src/veronica/ -> modules/`).
- [ ] Core zero-dependency invariants remain intact (`pyproject.toml` `dependencies = []`, `tools/witness_go/go.mod` zero external modules).
- [ ] No signed archive files under `plans/contract_foundation/` were altered outside formal re-issuance, and honest maturity markers remain intact.
- [ ] `git diff --check` passes with zero whitespace errors, no `__pycache__/`, no secrets/private keys, and no local absolute paths.
- [ ] Human-facing docs contain no raw commit/artifact digests and all relative links resolve.
- [ ] Relevant sync/drift tests were run when touching platform foundations (`test_platform_foundation_sync.py`) or telemetry (`test_telemetry_otlp.py`).
