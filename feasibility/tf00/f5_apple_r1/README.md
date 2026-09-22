# TF00 T6 Apple Container 1.4.1 static technical candidate

This directory is the U3 pre-execution candidate for the Apple Container 1.4.1
route. It is research infrastructure only. It does not define a Blueprint,
Contract, Gate, Application dependency, production sandbox, or maturity claim.

## Frozen identity

- technical identity: `tf00-t6-apple-container-technical-successor-r1`
- candidate: `apple-container-1.4.1-local-signed-v1`
- mandatory reference: `t6-reference-harness-v1`
- baseline: `f5-t6-baseline-v1`
- baseline locks: `sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe`
- Apple CLI: `/usr/local/bin/container`, version `1.4.1`, commit `9a8917c`
- Apple CLI SHA-256: `sha256:50edb17e6f1016c135cb9eed6f60cf9302d0091b39d67e155e952201848ac9c4`
- workload image: `docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40`
- platform: `linux/arm64/v8`

`LOCKS.json` binds the other six static files and all external inputs. An
external U3 review manifest binds `LOCKS.json` itself and all seven files;
the lock file intentionally has no self-digest field.

## Boundary

U3 is static and offline. Importing any module has no filesystem, network,
daemon, launchd, container, Keychain, Docker, BoxLite, or Apple CLI side
effect. The tests use fake executables, synthetic JSON and task-owned
temporary paths only. Runtime output candidates must remain absent:

- `F5_APPLE_OBSERVATION.json`
- `F5_APPLE_RESULT.json`

The future U4 runner requires separate owner authorization for the daemon,
public registry network, container/VM, one top-level invocation, and exact
`docker.io` Keychain read/use. Without the credential authorization it must
perform zero image pulls and publish preexecution `unknown`. Registry login,
list, logout, credential writes, deletion, export, prompts, and secret
publication are forbidden.

## Offline checks

Run from the repository root with the locked interpreter and bytecode disabled:

```text
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/f5_apple_r1/verify_candidate.py --root .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest feasibility.tf00.f5_apple_r1.tests.test_candidate
```

These commands must not invoke the Apple CLI or any service command. They
validate the exact file inventory, six content digests, lock inputs, command
grammar, authorization gates, deadline arithmetic, fixture mapping and pure
reference reduction.

## Later U4 shape

`run_t6_apple.py` exposes a plan builder and a fail-closed execution entry
point. A future bounded invocation must first prove the default
`com.apple.container.` service namespace is absent or unambiguous, bind exact
task app/log roots, use `--disable-kernel-install`, and prove ownership before
any stop or cleanup action. It may use only the command grammar in
`apple_adapter.py`; it may not retry, adopt foreign resources, or treat a
missing observation as a pass.
