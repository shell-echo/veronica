# Runnable Veronica Examples

Self-contained, zero-external-dependency Python 3.14+ demos you can run immediately from the repository root:

| Script | What It Demonstrates | Run Command |
| :--- | :--- | :--- |
| [governed_openai_sse_demo.py](governed_openai_sse_demo.py) | `X-Veronica-Sig-Version: 2` HMAC signing, Agent budget grant issuance, live OpenAI Chat Completions SSE streaming, model allowlist (`403`) & hard token-budget circuit breaker (`403`), verified cryptographic session erasure, and read-only Auditor export | `PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_openai_sse_demo.py` |
| [provider_routing_and_rbac_demo.py](provider_routing_and_rbac_demo.py) | Platform Control Plane tenant registration, dynamic Model Provider registration (env-var-only key references & forbidden-secret blocking), live `/models` health probe, tenant-scoped keyless provider override, tenant suspension (`423`), and hash-chained Platform Audit Ledger verification | `PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/provider_routing_and_rbac_demo.py` |
| [office_and_preview_studio_demo.py](office_and_preview_studio_demo.py) | On-demand composable `office` sandbox capability manifest verification, fail-closed preview defaults vs Office Studio preset, doc-type-aware Collabora WOPI launch (`v_doctype=spreadsheet|presentation|text`, readonly vs edit fencing), and governed read-only share isolation | `PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/office_and_preview_studio_demo.py` |
| [governed_otlp_langfuse_demo.py](governed_otlp_langfuse_demo.py) | Zero-dependency OTLP/HTTP JSON trace tree, Langfuse v4 native projection (`x-langfuse-ingestion-version: 4`), fail-closed external runtime export authorization (`DenyAllExportAuthorizer`), `prod_zero_pii` isolation vs `dev_whitebox` URL credential stripping, and optional `--live` Langfuse v4 readback | `PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py` |

For visual four-SPA Web Studio walkthroughs, `apps/web/extensions/` customization recipes, `veronica.cli export-openapi` usage, and Python + Go offline audit verification examples, see [docs/EXAMPLES.md](../docs/EXAMPLES.md) ([简体中文](../docs/EXAMPLES.zh-CN.md)).
