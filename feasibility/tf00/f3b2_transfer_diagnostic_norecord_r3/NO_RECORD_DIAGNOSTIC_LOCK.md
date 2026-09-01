# F3B2 no-record diagnostic lock r3

This is candidate-private and non-authoritative. It does not change any accepted input.

## Immutable bindings

- Candidate namespace: `feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3`
- F3A artifact lock: `feasibility/tf00/f3/artifacts.lock.json`
- F3A artifact lock SHA-256: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F3B1 r4 helper namespace: `feasibility/tf00/f3b1_successor_r4`
- F3B1 r4 contract: `tf00-f3b1-successor-failure-phase-v4`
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
after all gates, r24 authority verification, and Digest checks. The helper and immutable r4 runner
are never executed during dispatch or candidate review.

Darwin has no generic identity-preserving compare-and-delete primitive for a pinned directory
entry. The runner therefore rejects lifecycle entry/root removal by default and leaves any residue
unpublishable. A test-only or future platform adapter must be independently supplied and reviewed
before any removal can be considered proven; pathname `stat`/`unlink`/`rmdir` is not such an adapter.
