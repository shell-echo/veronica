# T2/T3 prebuilt supplement wheel-recovery

```json
{
  "bindings": {
    "CodeSHA256": "44861bf5d018346c75df6a8bce519df0ec0d5c56184b2ae876393661c456ed29",
    "DecoderSHA256": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
    "IncidentSHA256": "fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480",
    "LocksSHA256": "79d24b844b1e3f389df1404cd8871d22d81f80871be0c78a1c559c501eb6e9bb",
    "TestsSHA256": "1b48ba5cc52dbd36c651666704b4bf9b2b97dfdab705f55c0907aaef0627636b"
  },
  "budgets": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "metadata": 9735204,
    "tool_output": 11536,
    "transfer": 365912324
  },
  "canaries": {
    "env": "exact",
    "fd": "closed",
    "network": "denied",
    "outside_read": "denied",
    "outside_write": "denied",
    "process": "denied",
    "scratch": "fixed-output-only",
    "securityd": "lookup-denied",
    "stdin": "devnull",
    "stdlib": "ok"
  },
  "decoder_probe": {
    "accepted_window_bytes": 134217728,
    "api": "stream_reader",
    "backend": "cext",
    "compressed_bytes": 48,
    "frame_window_bytes": 262144,
    "native": {
      "zstandard/_cffi.cpython-39-darwin.so": "2de21ff7b002ea70c7d7af31e93807ad747cdabb7e7337ffb3f49000a6c20b0b",
      "zstandard/backend_c.cpython-39-darwin.so": "76cf2dd5bee8c5341e520facff92a62e8d1c878e4fd7c05fa72623fca2c271ab"
    },
    "network_requests": 0,
    "plain_bytes": 262144,
    "plain_sha256": "f352041517bc268de85aec2d94a77df3fac7b4455d960784efd69181c728cb3c",
    "rejected_window_bytes": 65536,
    "state": "passed",
    "version": "0.25.0"
  },
  "historical": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "artifact_gets": 2,
    "metadata": 251319,
    "transfer": 1352073
  },
  "network": {
    "counts": {
      "advisory": {
        "attempts": 0,
        "bytes": 0,
        "successes": 0
      },
      "artifact": {
        "attempts": 1,
        "bytes": 640560,
        "successes": 1
      },
      "metadata": {
        "attempts": 3,
        "bytes": 251322,
        "successes": 3
      }
    },
    "phase": "wheel-recovery",
    "requests": [
      {
        "bytes": 90168,
        "kind": "metadata",
        "method": "GET",
        "state": "succeeded",
        "url": "https://pypi.org/pypi/zstandard/0.25.0/json"
      },
      {
        "bytes": 160795,
        "kind": "metadata",
        "method": "GET",
        "state": "succeeded",
        "url": "https://api.github.com/repos/indygreg/python-zstandard/releases/tags/0.25.0"
      },
      {
        "bytes": 359,
        "kind": "metadata",
        "method": "GET",
        "state": "succeeded",
        "url": "https://api.github.com/repos/indygreg/python-zstandard/git/ref/tags/0.25.0"
      },
      {
        "bytes": 640560,
        "kind": "artifact",
        "method": "GET",
        "state": "succeeded",
        "url": "https://files.pythonhosted.org/packages/ca/aa/ceb8d79cbad6dabd4cb1178ca853f6a4374d791c5e0241a0988173e2a341/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl"
      }
    ]
  },
  "prior_audit_v1": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 2,
    "metadata": 1817543,
    "transfer": 55323237
  },
  "prior_v5": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 4,
    "metadata": 1853755,
    "transfer": 98974990
  },
  "prior_v6": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 4,
    "metadata": 1853755,
    "transfer": 98974990
  },
  "prior_v7": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 2,
    "metadata": 1853755,
    "transfer": 55323237
  },
  "prior_v8": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 2,
    "metadata": 1853755,
    "transfer": 55323237
  },
  "projection_source_diagnostic": {
    "bytes": 30407,
    "requests": 1
  },
  "qualification": "not-qualified",
  "quarantine": "/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v9-quarantine-2h13ju60/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl",
  "quarantine_cleanup": "retained-for-independent-review",
  "quarantine_identity": {
    "device": 16777234,
    "inode": 82509012,
    "uid": 501
  },
  "sampled_rss_hard_limit": false,
  "source_diagnostic": {
    "bytes": 56808,
    "requests": 2
  },
  "stage": "wheel-recovery",
  "state": "wheel-recovery-review-pending",
  "transfers": [
    {
      "bytes": 640560,
      "name": "zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl",
      "sha256": "4b14abacf83dfb5c25eb4e4a79520de9e7e205f72c9ee7702f91233ae57d33a2",
      "url": "https://files.pythonhosted.org/packages/ca/aa/ceb8d79cbad6dabd4cb1178ca853f6a4374d791c5e0241a0988173e2a341/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl"
    }
  ],
  "wheel_identity": {
    "device": 16777234,
    "inode": 82509013,
    "uid": 501
  },
  "wheel_recovery_network": null
}
```
