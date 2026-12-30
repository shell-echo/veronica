<p align="right"><a href="REFERENCES.md"><strong>English</strong></a> · <a href="REFERENCES.zh-CN.md">简体中文</a></p>

# Standards & Technical References

This list collects open standards, core runtime foundations, and architectural design context referenced during Veronica's development. External ecosystem projects serve only as conceptual references and do not imply hard dependencies or API compatibility commitments.

## Adopted & Compatible Open Standards

| Standard / Protocol | Usage in Veronica |
| :--- | :--- |
| [OpenAI Chat Completions & Responses API](https://platform.openai.com/docs/api-reference) | Upstream LLM adapter plus tenant-scoped Chat Completions (sync & SSE), Responses API (`/openai/v1/responses`, sync, SSE & ASGI WebSocket), and `/openai/v1/models` |
| [Model Context Protocol (MCP)](https://modelcontextprotocol.io/specification/2025-11-25) | Governed tool host supporting revisions `2025-11-25`, `2025-06-18`, `2025-03-26`, and `2024-11-05` (`HTTP` JSON-RPC with `MCP-Protocol-Version` header & `stdio`), plus static advisory `ToolAnnotations` |
| [OpenAPI 3.1.0](https://spec.openapis.org/oas/v3.1.0) | Dynamically generated HTTP API specification served at `GET /openapi.json` |
| [Prometheus Exposition Format](https://prometheus.io/docs/instrumenting/exposition_formats/) | Zero-PII operational telemetry exported via `GET /metrics?format=prometheus` |
| [RFC 8032 (Ed25519)](https://datatracker.ietf.org/doc/html/rfc8032) | Multi-key request verification, `X-Veronica-Sig-Version: 2` canonical header signing, zero-downtime rotation, and offline governance bundle signatures |
| [ASGI 3.0 Specification](https://asgi.readthedocs.io/) | Decoupled async HTTP + SSE + pure-stdlib WebSocket interface under `MultiTenantAsgiAdapter` |

## Core & Optional Infrastructure

| Component | Role | Boundary Constraint |
| :--- | :--- | :--- |
| [Python Standard Library](https://docs.python.org/3/library/) | Core runtime, CLI, and SQLite WAL persistence | Zero mandatory third-party deps (Python 3.14+) |
| [Go Standard Library](https://pkg.go.dev/std) | Offline cross-language Witness (`crypto/ed25519` included) | Zero external `require` deps (`tools/witness_go/go.mod`) |
| [PostgreSQL](https://www.postgresql.org/) | Optional shared relational persistence backend | Isolated behind adapter boundary; supports `pg_dump` / `pg_restore` |
| [Uvicorn](https://uvicorn.dev/) | Optional production ASGI server | Isolated in optional runtime stack (`tools/runtime/`; locked optional ASGI/PostgreSQL wheels omit `websockets`/`wsproto`) |
| [Kubernetes](https://kubernetes.io/) | Container orchestration & baseline deployment manifests | Enforces non-root, read-only rootfs, minimal capabilities, NetworkPolicy |

## Architectural Context (Non-Authoritative)

Open-source projects and real-time architectures in the broader ecosystem that informed minimal-core design, branching sessions, provider compatibility, and controlled real-time boundaries:

- **Minimal Agent Core, Tree Sessions & Provider Compatibility**: [pi-mono](https://github.com/badlogic/pi-mono), [oh-my-pi](https://github.com/can1357/oh-my-pi), [reasonix](https://github.com/esengine/reasonix), [DeepSeek-TUI](https://github.com/Hmbown/DeepSeek-TUI), [nanobot](https://github.com/HKUDS/nanobot), [awesome-deepseek-agent](https://github.com/deepseek-ai/awesome-deepseek-agent)
- **OpenAI Realtime API (External Transport Reference)**: [OpenAI Realtime API Guide](https://platform.openai.com/docs/guides/realtime) and [Realtime API Reference](https://platform.openai.com/docs/api-reference/realtime) — low-latency bidirectional audio/data transport via WebRTC and WebSockets informs Veronica's external **Realtime Session Broker** boundary. Media negotiation, audio/video processing, and transport optimizations remain outside the zero-dependency Python core, with no runtime dependency or wire compatibility commitment.
- **Interactive Desktop Agents (Human Takeover & Visual Guidance)**: Real-time desktop computer-use interfaces (such as [OpenAI Skydive](https://openai.com/index/meet-skydive/)) and interactive CLI agent patterns inform Veronica's planned governance design for bounded observation scopes, continuous budget checkpoints, instant human interruption/takeover, emergency abort, and read-only visual overlay guidance. Desktop capture, OS input control, and overlay rendering stay external in a **Desktop Control Sandbox**, and product-specific interfaces do not establish a public developer endpoint contract.
- **Agent Frameworks & Protocol Gateways**: [LangGraph](https://github.com/langchain-ai/langgraph), [OpenAI Agents SDK](https://github.com/openai/openai-agents-python), [Microsoft Agent Framework](https://github.com/microsoft/agent-framework), [PydanticAI](https://github.com/pydantic/pydantic-ai), [LlamaIndex](https://github.com/run-llama/llama_index), [LiteLLM](https://github.com/BerriAI/litellm), [One API](https://github.com/songquanpeng/one-api), [MCP Servers](https://github.com/modelcontextprotocol/servers)
- **MCP Spec Revisions**: [2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25), [2025-06-18](https://modelcontextprotocol.io/specification/2025-06-18), [2025-03-26](https://modelcontextprotocol.io/specification/2025-03-26)
- **Workflow, Observability & Workbenches**: [Temporal](https://github.com/temporalio/temporal), [OpenTelemetry](https://opentelemetry.io/), [Langfuse](https://langfuse.com/), [Dify](https://github.com/langgenius/dify), [DeerFlow](https://github.com/bytedance/deer-flow), [Magentic-UI](https://github.com/microsoft/magentic-ui)
