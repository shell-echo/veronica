<p align="right"><a href="README.md"><strong>English</strong></a> · <a href="README.zh-CN.md">简体中文</a></p>

# Veronica Governed Modules

This directory contains Veronica's built-in governed capability modules. Each module lives in its own directory with a declarative manifest (`manifest.json`) and entrypoint verified for integrity and lifecycle governance by the platform host (`src/veronica/module_host.py`).

## Lifecycle & Security Rules

- **Explicit Admission (`Admit`)**: Modules are disabled per tenant by default and must be explicitly admitted with manifest and entrypoint SHA-256 verification before invocation.
- **Dependency Closure**: Modules declaring upstream dependencies are automatically blocked if any dependency is unadmitted or revoked.
- **Deprecation & Instant Revocation (`Deprecate` / `Revoke`)**: Revoked modules fail closed (`403`) immediately across direct HTTP calls, Agent tool loops, and MCP hosts.
- **Trusted Built-In Code & Default Subprocess Isolation**: Built-in modules are audited pure-stdlib implementations (zero network, no implicit disk writes). By default the host executes verified built-in modules in clean isolated subprocesses (`subprocess`) with stripped environment variables, bounded timeout, output caps, and POSIX process-group reaping (`killpg`), and also supports explicit in-process execution (`VERONICA_MODULE_EXECUTION_ISOLATION=in_process`). External untrusted third-party modules require dedicated container or microVM OS isolation.

## Built-In Module Catalog

| Directory | Capability | Purpose |
| :--- | :--- | :--- |
| `echo_governed_module/` | `transform.echo` | Deterministic zero-dependency echo module exercising admission, digest binding, and invocation paths |
| `audit_summary_module/` | `audit.summary` | Summary module declaring a dependency on `echo_governed_module` to verify dependency closure and cascading revocation |
| `workspace_search_module/` | `workspace.readonly_search` | Restricted read-only workspace module (`list` / `read` / `search`) strictly jailed under `VERONICA_WORKSPACE_SEARCH_ROOT`, blocking traversal, symlinks, `.git`, `.env*`, `*.pem`, `*.key`, and `*secret*` |
| `json_policy_eval_module/` | `policy.json_check` | Pure-memory JSON policy checker and canonical digester (`digest` / `check_required_keys` / `diff_keys`) enforcing payload size, depth, node-count, and integer bit limits |
