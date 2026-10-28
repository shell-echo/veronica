# TF00 F3B1 successor runtime inspection

This directory is an isolated, non-authoritative correction successor technical candidate. It is not a
Blueprint, Contract, Application dependency lock, Gate/Evidence bundle, technology selection,
compatibility promise, or maturity claim. The legacy `feasibility/tf00/f3/` tree remains immutable
and is consumed only as a protected input.

The candidate adds a finite, local failure-phase contract to the locked F3B1 acquisition boundary.
Phase labels describe only the helper control-flow boundary; they never identify DNS, TLS, remote,
network, Temporal, or architecture root causes. Failure records are redacted and contain only stable
artifact identity, locked initial host, phase, sanitized code, and cleanup status.

The r4 coverage correction retains the recovery guard that disables Python bytecode writes before non-builtin modules are loaded while
retaining the inherited global cache/package-state drift check. This addresses a possible helper-side
cache mutation without treating the observed r2 drift as a proven root cause.

`RUNTIME_OBSERVATION.json` is intentionally absent during technical-candidate review. It may be
created only by the reviewed runner after one separately authorized complete acquisition,
runtime/version inspection, cleanup, and post-run closeout review. A failed, partial, timed-out, or
interrupted run must not create it.

The future F3B2 successor must verify the helper, phase contract, runtime lock, tests, verifier,
artifact-lock, and observation digests from the same successor namespace before consuming the
observation. Legacy F3B2 and the legacy runtime observation never consume this directory.
