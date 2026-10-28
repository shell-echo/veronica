# T2/T3 prebuilt supplement wheel-recovery

```json
{
  "bindings": {
    "CodeSHA256": "b5a31ae1504de15befcc1a1e405435ffbf7b14b410212a3b7b154daf288cff15",
    "DecoderSHA256": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
    "IncidentSHA256": "fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480",
    "LocksSHA256": "6cbaacb0d5c1b8c625dd9707f84188abc201dbbfcd1414d8bbcf1b057a74fcb9",
    "TestsSHA256": "b15ebf64a9d1b00034dfc4a3b07689d83ce60f0a778d94052b691748753facc4"
  },
  "budgets": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "metadata": 502641,
    "tool_output": 11536,
    "transfer": 1992633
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
  "qualification": "not-qualified",
  "quarantine": "/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v5-quarantine-o9yzc74z/zstandard-0.25.0-cp39-cp39-macosx_11_0_arm64.whl",
  "quarantine_cleanup": "retained-for-independent-review",
  "quarantine_identity": {
    "device": 16777234,
    "inode": 82268141,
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
    "inode": 82268142,
    "uid": 501
  },
  "wheel_recovery_network": null
}
```
