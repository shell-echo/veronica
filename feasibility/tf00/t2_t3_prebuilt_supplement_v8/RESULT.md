# T2/T3 prebuilt supplement assets

```json
{
  "bindings": {
    "CodeSHA256": "b6586c0f2e55c153abe19b17256866fc2a47347a334a3d2776116bf3535ebc6a",
    "DecoderSHA256": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
    "IncidentSHA256": "fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480",
    "LocksSHA256": "f05575ee2f72dec76e13e4389e692a246e867c85ef0d59bb7888354adf7444ae",
    "TestsSHA256": "fe2d0fade16c49a9e3f43e4816a6250b4ab092c67e7fbecc94a0dee4c8955585"
  },
  "budgets": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "metadata": 7666339,
    "tool_output": 11536,
    "transfer": 309948527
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
        "attempts": 1,
        "bytes": 54682677,
        "successes": 1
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
  "prior_v7": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 2,
    "metadata": 1853755,
    "transfer": 55323237
  },
  "qualification": "not-qualified",
  "quarantine_cleanup": "verified-absent",
  "reason": "WorkerFailure:worker-exit:2:archive-scan-started",
  "sampled_rss_hard_limit": false,
  "source_diagnostic": {
    "bytes": 56808,
    "requests": 2
  },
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
  },
  "worker_diagnostic": {
    "phase": "archive-scan-started",
    "returncode": 2,
    "stderr_bytes": 332,
    "stderr_sha256": "d5b0806c9a719deff72ce2ceb4f772fde3a493b5cd8efa0cd989282dc5a3324a",
    "stderr_tail": "WORKER_PHASE:worker-entry\nWORKER_PHASE:code-and-lock-verified\nWORKER_PHASE:receipt-gate\nWORKER_PHASE:gate-passed\nWORKER_PHASE:canary-passed\nWORKER_PHASE:decoder-import-started\nWORKER_PHASE:decoder-imported\nWORKER_PHASE:archive-input-verified\nARCHIVE_FRAME_WINDOW_BYTES:134217728\nWORKER_PHASE:archive-scan-started\nHALT:tar-duplicate\n",
    "stdout_bytes": 0,
    "stdout_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "stdout_tail": ""
  }
}
```
