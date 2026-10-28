# T2/T3 prebuilt supplement wheel-recovery

```json
{
  "bindings": {
    "CodeSHA256": "87189ccaae0898e167838242a8c660a6ddc6e31d91fcbf36c9841e6cf0e29748",
    "DecoderSHA256": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
    "IncidentSHA256": "fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480",
    "LocksSHA256": "8f2eb93429601e549864386f488932d5a3a010af0d77b505155c4a46c25238de",
    "TestsSHA256": "43db94dac87fd4f1aeaf389bf9b9fe0ebf007156aa03a78e3c0ad44ed6271da1"
  },
  "budgets": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "metadata": 4210151,
    "tool_output": 11536,
    "transfer": 199942613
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
    "accepted_window_bytes": 67108864,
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
  "qualification": "not-qualified",
  "quarantine": "/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v7-quarantine-m23o12tq/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl",
  "quarantine_cleanup": "retained-for-independent-review",
  "quarantine_identity": {
    "device": 16777234,
    "inode": 82394349,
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
    "inode": 82394350,
    "uid": 501
  },
  "wheel_recovery_network": null
}
```
