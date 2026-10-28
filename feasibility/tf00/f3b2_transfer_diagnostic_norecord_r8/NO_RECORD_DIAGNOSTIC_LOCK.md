# F3B2 no-record diagnostic lock r8

This is candidate-private and non-authoritative. It does not change any accepted input.

## Immutable bindings

- Candidate namespace: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8`
- Independent bootstrap: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8_bootstrap.py`
- Bootstrap authority: exact SHA-256 supplied separately by the caller-owned external freeze/review
  context and verified before the bootstrap bytes are compiled
- Frozen manifest: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8.manifest.json`
- Frozen manifest authority: a second exact SHA-256 supplied by that external context and verified
  against the bootstrap's single descriptor-relative manifest read
- Authority handoff: one immutable context containing the authenticated manifest bytes and bindings,
  exact candidate bytes and inventory, upstream inventories, and a bounded protected-reader
  capability backed by the launcher-owned pinned root descriptor
- Digest-cycle prohibition: neither reviewed Digest is embedded in the bootstrap, manifest, or
  candidate files; no current-tree calculation or direct CLI argument may select either trust root
- r24 revision: `veronica-blueprint-kernel-v1-revision-0024`
- r24 Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- r24 verifier SHA-256: `sha256:04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d`
- r24 AcceptanceRecord authority: `veronica-repository-owner`
- r24 AcceptanceRecord id: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- r24 AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F3A artifact lock: `feasibility/tf00/f3/artifacts.lock.json`
- F3A artifact lock SHA-256: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F3B1 r4 helper namespace: `feasibility/tf00/f3b1_successor_r4`
- F3B1 r4 contract: `tf00-f3b1-successor-failure-phase-v4`
- F3B1 r4 helper SHA-256: `sha256:727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf`
- F3B1 r4 contract SHA-256: `sha256:5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88`
- F3B1 r4 runtime lock SHA-256: `sha256:3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db`
- F3B1 r4 verifier SHA-256: `sha256:cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760`
- F3B1 r4 execute test SHA-256: `sha256:e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7`
- F3B1 r4 verifier test SHA-256: `sha256:ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233`
- F3B2 r4 runner SHA-256: `sha256:df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa`
- F3B2 r4 lock SHA-256: `sha256:597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5`
- Outer deadline: exactly `1560` seconds from r4 `OUTER_DEADLINE_SECONDS`
- Locked artifact count: exactly seven, total size `80194803` bytes

## Artifact order

1. `temporal-cli-1.8.2-darwin-arm64`
2. `cpython-3.14.7-20260814-darwin-arm64`
3. `temporalio-1.31.0-cp310-abi3-darwin-arm64`
4. `nexus-rpc-1.4.0-py3-none-any`
5. `protobuf-7.36.0-py3-none-any`
6. `types-protobuf-7.35.1.20260825-py3-none-any`
7. `typing-extensions-4.16.0-py3-none-any`

The candidate may load the exact immutable helper only during a separately owner-authorized run,
after the external launcher authenticates the bootstrap, the bootstrap authenticates the manifest
and every candidate file, and all r24 authority and locked source Digest gates verify through the
bounded protected reader. Direct bootstrap, verifier, and runner CLIs fail closed without that bound
context. The helper and immutable r4 runner are never executed during dispatch or candidate review.

Darwin has no accepted generic create-and-pin workspace, identity-preserving removal, namespace
release plus atomic publication capability. The runner gates all four interface members before
scratch access or any lifecycle root, temporary or final marker creation; the default therefore
fails closed without filesystem residue. Create must return one opaque workspace and retain its
namespace guarantee across the identity-stable helper path and cleanup through final release. A
future real adapter must be explicitly supplied and independently reviewed. The test-only model
assumes the interface solely to exercise runner call order and fail-closed routing; its pathname
`stat`/`unlink`/`rmdir` and ordinary rename are not primitive conformance or Darwin evidence.
Hard-link-then-cleanup and direct final-name writes are not conforming implementations either.

The publication adapter contract binds the pinned parent, exact source descriptor/inode/bytes,
absent final name and the unchanged `1560`-second deadline. It must invoke the same complete raw-byte
verifier on canonical in-memory bytes and pinned-descriptor reread bytes before an atomic no-replace
move. Only after all fallible preparation is complete may it return a `PreparedPublication` whose
`commit()` has that move as its final action. The runner performs no postcommit result check. Commit
authorizes no runtime by itself.
