# TF00 F3B1 successor runtime lock

This is a non-authoritative successor experiment lock. It inherits the accepted F3B1 artifact,
transport, environment, deadline, resource, process, cleanup, and no-service boundaries without
expanding them. The legacy lock and artifact lock remain read-only inputs.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F3A artifact lock Digest: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`

## Inherited execution boundary

- Exactly seven locked artifacts and `80194803` total bytes; no URL, version, host, redirect,
  security, deadline, retry, cache, package-manager, credential, or service flag changes.
- Whole F3B1 wall deadline: 1200 seconds; connect/read idle timeout: 30 seconds; one artifact:
  300 seconds; archive inspect/extract: 180 seconds; offline pip install: 300 seconds; probe: 60 seconds.
- At most 20000 archive members, 512 MiB one regular file, 768 MiB expanded bytes per archive,
  1 GiB combined expanded bytes, 12 child invocations, 8 process-group members, 4 GiB RSS, and
  2 GiB aggregate task-local scratch. Limits may only be reduced.
- HTTPS acquisition is limited to the locked artifact URLs; inherited proxy, credential, cookie,
  keylog, global cache, and environment-selected endpoint settings are forbidden. Only read-only
  listener snapshots and network-denied runtime probes are permitted besides artifact acquisition.
- The candidate never starts a Temporal service, worker, workflow, activity, stream, timer, or T2/T3;
  it never emits a feasibility disposition, report, selection, Gate/Evidence, or maturity claim.
- The helper enables `sys.dont_write_bytecode = True` before loading non-builtin modules. The
  global-state signature still monitors the inherited Python cache/package locations for external
  drift; this guard does not waive that check.

## Successor provenance and publication

The successor verifier binds the helper, this lock, `FAILURE_PHASE_CONTRACT.md`, static tests,
itself, and the inherited artifact lock by SHA-256. A successful observation additionally carries
those digests, the finite phase trace, cleanup proof, and its own digest using the contract's
`canonical-json-with-observation_sha256-omitted` basis. Technical-candidate review, one owner-
authorized acquisition, and an independent post-run observation/closeout review are separate gates.
Failed or partial execution leaves no observation.
