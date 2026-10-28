# T2/T3 prebuilt supplement assets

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
    "metadata": 2105074,
    "tool_output": 11536,
    "transfer": 100327063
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
        "attempts": 3,
        "bytes": 98334430,
        "successes": 3
      },
      "metadata": {
        "attempts": 3,
        "bytes": 1602433,
        "successes": 3
      }
    },
    "phase": "assets",
    "requests": [
      {
        "bytes": 1566221,
        "kind": "metadata",
        "method": "GET",
        "state": "succeeded",
        "url": "https://api.github.com/repos/astral-sh/python-build-standalone/releases/tags/20260901"
      },
      {
        "bytes": 28272,
        "kind": "metadata",
        "method": "GET",
        "state": "succeeded",
        "url": "https://api.github.com/repos/temporalio/cli/releases/tags/v1.9.1"
      },
      {
        "bytes": 7940,
        "kind": "metadata",
        "method": "GET",
        "state": "succeeded",
        "url": "https://pypi.org/pypi/protobuf/7.36.2/json"
      },
      {
        "bytes": 54682677,
        "kind": "artifact",
        "method": "GET",
        "state": "succeeded",
        "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-pgo%2Blto-full.tar.zst"
      },
      {
        "bytes": 43195714,
        "kind": "artifact",
        "method": "GET",
        "state": "succeeded",
        "url": "https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz"
      },
      {
        "bytes": 456039,
        "kind": "artifact",
        "method": "GET",
        "state": "succeeded",
        "url": "https://files.pythonhosted.org/packages/32/72/98342feb672507c8f3a69e34b4fa8961f608edba5c1a48a6f47156d92cb5/protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl"
      }
    ]
  },
  "qualification": "not-qualified",
  "quarantine_cleanup": "verified-absent",
  "reason": "Halt:worker-exit:Traceback (most recent call last):\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v5-scratch-cenhg6na/worker.py\", line 1698, in <module>\n    sys.exit(ma",
  "sampled_rss_hard_limit": false,
  "stage": "assets",
  "state": "terminal-failed",
  "transfers": [],
  "wheel_recovery_network": {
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
  }
}
```
