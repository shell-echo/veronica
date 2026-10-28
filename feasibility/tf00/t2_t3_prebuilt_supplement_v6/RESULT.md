# T2/T3 prebuilt supplement assets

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
    "metadata": 3958829,
    "tool_output": 11536,
    "transfer": 199302053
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
  "prior_v5": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 4,
    "metadata": 1853755,
    "transfer": 98974990
  },
  "qualification": "not-qualified",
  "quarantine_cleanup": "verified-absent",
  "reason": "WorkerFailure:worker-exit:3:archive-scan-started",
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
  },
  "worker_diagnostic": {
    "phase": "archive-scan-started",
    "returncode": 3,
    "stderr_bytes": 1529,
    "stderr_sha256": "6fa3941b556541e53df56a28bc1afd1ef33408b8fce91117c02bde822f3fb18d",
    "stderr_tail": "WORKER_PHASE:worker-entry\nWORKER_PHASE:code-and-lock-verified\nWORKER_PHASE:receipt-gate\nWORKER_PHASE:gate-passed\nWORKER_PHASE:canary-passed\nWORKER_PHASE:decoder-import-started\nWORKER_PHASE:decoder-imported\nWORKER_PHASE:archive-input-verified\nWORKER_PHASE:archive-scan-started\nTraceback (most recent call last):\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-scratch-5lzs9enr/worker.py\", line 1815, in <module>\n    sys.exit(main())\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-scratch-5lzs9enr/worker.py\", line 1796, in main\n    run_worker(argv[1:])\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-scratch-5lzs9enr/worker.py\", line 1392, in run_worker\n    result = worker_decode(scratch, lock, Path(args.extra[0]), Path(args.extra[1]))\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-scratch-5lzs9enr/worker.py\", line 1322, in worker_decode\n    scan = scan_tar(stream, lock[\"caps\"], full=True, prefix=\"python/install/\", extract_root=scratch,\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-scratch-5lzs9enr/worker.py\", line 501, in scan_tar\n    header = reader.read(512)\n  File \"/Users/echo/.codex/worktrees/e8ee/veronica/feasibility/tf00/.t2t3-prebuilt-v6-scratch-5lzs9enr/worker.py\", line 394, in read\n    data = self.source.read(size)\nzstandard.backend_c.ZstdError: zstd decompress error: Frame requires too much memory for decoding\n",
    "stdout_bytes": 0,
    "stdout_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "stdout_tail": ""
  }
}
```
