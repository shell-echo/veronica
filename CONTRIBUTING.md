# Contributing to Veronica

Thank you for your interest in contributing to Veronica. This guide summarizes the repository's architecture boundaries, coding conventions, and local verification steps.

For the full engineering ruleset, also read [AGENTS.md](AGENTS.md).

## Architecture & Core Invariants

1. **Unidirectional Architecture Order**
   Changes must follow the single-direction dependency flow:

   `Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)`

   Application code and modules consume upstream contracts and must never weaken or bypass contract invariants. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

2. **Zero Mandatory Core Dependencies**
   - `pyproject.toml` (`dependencies = []`) and `tools/witness_go/go.mod` must remain zero-external-dependency pure standard library.
   - Optional runtime integrations (ASGI, Ed25519, PostgreSQL) stay strictly lazy-imported behind adapter boundaries (`src/veronica/adapters/`) and SHA-256 locked manifests (`tools/runtime/`).

3. **Platform Foundation & Plugin Boundaries**
   - Before building a vertical plugin, skill, or custom workspace view, review [docs/PLATFORM_EXTENSION_FOUNDATION.md](docs/PLATFORM_EXTENSION_FOUNDATION.md) and [docs/EXTENSION_SDK_GUIDE.md](docs/EXTENSION_SDK_GUIDE.md) and reuse existing platform primitives instead of re-implementing parsers, reducers, preview frames, or approval flows.
   - General-purpose platform gaps should be proposed as domain-neutral contracts via [docs/PLATFORM_REQUIREMENT_INTAKE.md](docs/PLATFORM_REQUIREMENT_INTAKE.md).
   - Keep upstream `apps/web/extensions/index.ts` and `apps/web/extensions/policy.ts` as empty stubs; optional official packs belong under `apps/web/plugins/packs/` with human-readable documentation.
   - When adding or changing platform capabilities or optional packs, synchronize the registry, documentation, and `tests/integration/test_platform_foundation_sync.py`.

4. **Telemetry Vocabulary Anti-Drift**
   If you add or modify built-in tools, LLM wire protocols, subagent delegation modes, artifact verification states, error codes, or traced execution stages in `src/veronica/`, update `src/veronica/telemetry/`, [docs/OBSERVABILITY_OTLP_LANGFUSE.md](docs/OBSERVABILITY_OTLP_LANGFUSE.md), and `examples/governed_otlp_langfuse_demo.py`, and pass `tests/unit/test_telemetry_otlp.py`.

5. **Honest Governance Scope & Clean Repository Hygiene**
   - Preserve honest maturity markers (`prototype_only=true`, `production_approved=false`; see [STATUS.md](STATUS.md) and [plans/README.md](plans/README.md)). Never modify signed archive files under `plans/contract_foundation/` outside formal re-issuance.
   - Fix issues in place rather than adding version-suffixed duplicate files.
   - Keep long-lived human-facing documentation free of raw commit/artifact digests, local absolute paths, secrets, private keys, and `__pycache__/` artifacts.

## Local Development Setup

See [docs/QUICKSTART.md](docs/QUICKSTART.md) for full run options.

### Runtime Prerequisites

- **Python**: `3.14+` for packaging (`pyproject.toml`) and locked optional ASGI/Ed25519/PostgreSQL wheels (`tools/runtime/`); the zero-dependency core CLI and unit suites also run from source on Python `3.12+`.
- **Go**: `1.24+` (`tools/witness_go/go.mod`, zero external dependencies).
- **Node.js & pnpm**: `Node.js 24 LTS+` (`24` / `26`) and `pnpm 12+` (`apps/web/`).
- **PostgreSQL**: External PostgreSQL `16–18` (bundled Docker Compose uses `postgres:18-alpine`).

### Fast Try-Out (Zero-Config Local Demo Container)

```bash
docker compose -f deploy/compose/demo.yaml up --build
```

### Native Local Workbench (Zero External Python Dependencies)

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

### Web Studio (`apps/web/`)

```bash
cd apps/web && pnpm install --frozen-lockfile && pnpm bootstrap
```

## Verification Before Opening a Pull Request

Always run Python with `-B` so `__pycache__/` bytecode is not written into the working tree.

1. **Whitespace and conflict-marker check**

   ```bash
   git diff --check
   ```

2. **Core Python unit and integration suites**

   On a fresh clone, hydrate the locked contract test artifacts once before running suites that verify production readiness:

   ```bash
   python3 -B tools/contract/setup.py --download-artifacts-only
   ```

   Run affected tests and core regression gates:

   ```bash
   PYTHONPATH=spec/contract/source_inputs python3 -B -m unittest \
     shared_store_r36.test_sqlite_tx \
     shared_store_r36.test_c4_selection_integrity \
     contract_closure_r36.test_closure_manifest \
     contract_closure_r36.test_conformance_runner \
     contract_closure_r36.test_gate_preflight

   PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest \
     tests.unit.test_telemetry_otlp \
     tests.unit.test_skills \
     tests.integration.test_platform_foundation_sync
   ```

   For broader regression coverage, see [docs/VERIFICATION.md](docs/VERIFICATION.md).

3. **Go Offline Witness (when touching audit schemas, snapshots, or `tools/witness_go/`)**

   ```bash
   (cd tools/witness_go && go vet ./... && go test -count=1 ./...)
   ```

4. **Web Studio & Standalone BFF (when touching `apps/web/`)**

   ```bash
   (cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
   ```

## Pull Request Process

1. Fork the repository and create a focused branch from `main`.
2. Keep pull requests scoped to one logical change and include tests covering new behavior or bug fixes.
3. Fill out the pull request template with exact verification commands executed.
4. Changes touching contracts, security boundaries, persistence, or deployment templates require independent review before merge.

## Security Reports

Please **do not** open public issues or pull requests for unpatched security vulnerabilities. Follow the private reporting process in [SECURITY.md](SECURITY.md).

## License

By contributing to Veronica, you agree that your contributions will be licensed under the repository's [LICENSE](LICENSE).
