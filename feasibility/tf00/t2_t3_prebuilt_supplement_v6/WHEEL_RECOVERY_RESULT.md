# T2/T3 prebuilt supplement wheel-recovery

```json
{
  "bindings": {
    "CodeSHA256": "47232d6a2bf788e570c07d65e866c4cdddaa0e51026593e4188ab427f99bb584",
    "DecoderSHA256": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
    "IncidentSHA256": "fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480",
    "LocksSHA256": "8925006e89e86f58fa103006ea4ad3a363e7170948fa95894f1722f72ac8c4b0",
    "TestsSHA256": "1e0a9d2018971af6bfc28a7125b630325f45ce4c931205190418b025b922abf0"
  },
  "budgets": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "metadata": 2356396,
    "tool_output": 11536,
    "transfer": 100967623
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
    "backend": "cext",
    "compressed_bytes": 26,
    "native": {
      "zstandard/_cffi.cpython-39-darwin.so": "2de21ff7b002ea70c7d7af31e93807ad747cdabb7e7337ffb3f49000a6c20b0b",
      "zstandard/backend_c.cpython-39-darwin.so": "76cf2dd5bee8c5341e520facff92a62e8d1c878e4fd7c05fa72623fca2c271ab"
    },
    "network_requests": 0,
    "plain_bytes": 17,
    "plain_sha256": "4577df5a2118bb3defc2da627b05e7ed73f8d4befb40a26221f38c7a79e32882",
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
  "qualification": "not-qualified",
  "quarantine": "/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-quarantine-_5vwosz4/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl",
  "quarantine_cleanup": "retained-for-independent-review",
  "quarantine_identity": {
    "device": 16777234,
    "inode": 82357256,
    "uid": 501
  },
  "sampled_rss_hard_limit": false,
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
    "inode": 82357257,
    "uid": 501
  },
  "wheel_recovery_network": null
}
```
