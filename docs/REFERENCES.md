<p align="right"><a href="REFERENCES.md"><strong>English</strong></a> · <a href="REFERENCES.zh-CN.md">简体中文</a></p>

# Standards & Technical References

This list collects open standards, core runtime foundations, and architectural design context referenced during Veronica's development. External ecosystem projects serve only as conceptual references and do not imply hard dependencies or API compatibility commitments.

## Adopted & Compatible Open Standards

| Standard / Protocol | Usage in Veronica |
| :--- | :--- |
| [OpenAI Chat Completions API](https://platform.openai.com/docs/api-reference/chat) | Upstream LLM adapter and non-streaming `/v1/tenants/{tenant}/openai/v1/chat/completions` governed proxy subset |
| [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) | Governed tool host supporting HTTP JSON-RPC and `stdio` transports |
| [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0) | Dynamically generated HTTP API specification served at `GET /openapi.json` |
| [Prometheus Exposition Format](https://prometheus.io/docs/instrumenting/exposition_formats/) | Zero-PII operational telemetry exported via `GET /metrics?format=prometheus` |
| [RFC 8032 (Ed25519)](https://datatracker.ietf.org/doc/html/rfc8032) | Multi-key request verification, zero-downtime rotation, and offline governance bundle signatures |
| [ASGI Specification](https://asgi.readthedocs.io/) | Decoupled async web server interface under `MultiTenantAsgiAdapter` |

## Core & Optional Infrastructure

| Component | Role | Boundary Constraint |
| :--- | :--- | :--- |
| [Python Standard Library](https://docs.python.org/3/library/) | Core runtime, CLI, and SQLite WAL persistence | Zero mandatory third-party deps (Python 3.9+ / 3.13) |
| [Go Standard Library](https://pkg.go.dev/std) | Offline cross-language Witness (`crypto/ed25519` included) | Zero external `require` deps (`tools/witness_go/go.mod`) |
| [PostgreSQL](https://www.postgresql.org/) | Optional shared relational persistence backend | Isolated behind adapter boundary; supports `pg_dump` / `pg_restore` |
| [Uvicorn](https://uvicorn.dev/) | Optional production ASGI server | Isolated in optional runtime stack (`tools/runtime/`) |
| [Kubernetes](https://kubernetes.io/) | Container orchestration & baseline deployment manifests | Enforces non-root, read-only rootfs, minimal capabilities, NetworkPolicy |

## Architectural Context (Non-Authoritative)

Open-source projects in the broader ecosystem that informed adjacent orchestration, workflow durability, and workbench patterns:

- **Agent Frameworks**: [LangGraph](https://github.com/langchain-ai/langgraph), [OpenAI Agents SDK](https://github.com/openai/openai-agents-python), [Microsoft Agent Framework](https://github.com/microsoft/agent-framework), [PydanticAI](https://github.com/pydantic/pydantic-ai), [LlamaIndex](https://github.com/run-llama/llama_index)
- **Workflow & Observability**: [Temporal](https://github.com/temporalio/temporal), [OpenTelemetry](https://opentelemetry.io/)
- **Workbenches & Runtime Isolation**: [Dify](https://github.com/langgenius/dify), [OpenHands](https://github.com/OpenHands/OpenHands), [DeerFlow](https://github.com/bytedance/deer-flow), [Magentic-UI](https://github.com/microsoft/magentic-ui)
