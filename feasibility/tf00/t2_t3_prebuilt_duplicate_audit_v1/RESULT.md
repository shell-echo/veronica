# T2/T3 prebuilt supplement assets

```json
{
  "bindings": {
    "CodeSHA256": "39f6af85b452096f35e423a4506d4d3687abfb8bb46d3385e920b007ed5a361e",
    "DecoderSHA256": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
    "IncidentSHA256": "fd9bb4d115a05f8f8618c2b3f92b8e56496833256d93017f4d79c965a8b49480",
    "LocksSHA256": "894758265f226ddcb34b50b65346dabfeb9c5bc41fe1b3e3ff7dadfaa2fc7932",
    "TestsSHA256": "9e98b3170a19c139be3b96ed68ffb2bb939f0bbe1df986b304693d84b81be857"
  },
  "budgets": {
    "advisory_bytes": 2,
    "advisory_requests": 1,
    "metadata": 9483882,
    "tool_output": 11536,
    "transfer": 365271764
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
        "attempts": 1,
        "bytes": 1566221,
        "successes": 1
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
  "prior_v8": {
    "advisory_bytes": 0,
    "advisory_requests": 0,
    "artifact_gets": 2,
    "metadata": 1853755,
    "transfer": 55323237
  },
  "python_duplicate_audit": {
    "duplicate_count": 4,
    "duplicates": [
      {
        "canonical_path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging",
        "current": {
          "identity": {
            "bytes": 10174,
            "kind": "regular",
            "path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging",
            "sha256": "0d542e0c8804e39aa7f37eb00da5a762149dc682d7829451287e11b938e94594"
          },
          "member_index": 1245,
          "raw_path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging/"
        },
        "first": {
          "identity": {
            "bytes": 197,
            "kind": "regular",
            "path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging",
            "sha256": "cad1ef5bd340d73e074ba614d26f7deaca5c7940c3d8c34852e65c4909686c48"
          },
          "member_index": 1244,
          "raw_path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging/"
        },
        "same_manifest_identity": false
      },
      {
        "canonical_path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging",
        "current": {
          "identity": {
            "bytes": 1344,
            "kind": "regular",
            "path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging",
            "sha256": "b70e7e9b742f1cc6f948b34c16aa39ffece94196364bc88ff0d2180f0028fac5"
          },
          "member_index": 1246,
          "raw_path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging/"
        },
        "first": {
          "identity": {
            "bytes": 197,
            "kind": "regular",
            "path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging",
            "sha256": "cad1ef5bd340d73e074ba614d26f7deaca5c7940c3d8c34852e65c4909686c48"
          },
          "member_index": 1244,
          "raw_path": "python/install/lib/python3.12/site-packages/pip-26.2.1.dist-info/licenses/src/pip/_vendor/packaging/"
        },
        "same_manifest_identity": false
      },
      {
        "canonical_path": "python/install/lib/python3.12/test/test_importlib/namespace_pkgs/module_and_namespace_package/a_test",
        "current": {
          "identity": {
            "bytes": 0,
            "kind": "regular",
            "path": "python/install/lib/python3.12/test/test_importlib/namespace_pkgs/module_and_namespace_package/a_test",
            "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
          },
          "member_index": 2630,
          "raw_path": "python/install/lib/python3.12/test/test_importlib/namespace_pkgs/module_and_namespace_package/a_test"
        },
        "first": {
          "identity": {
            "bytes": 19,
            "kind": "regular",
            "path": "python/install/lib/python3.12/test/test_importlib/namespace_pkgs/module_and_namespace_package/a_test",
            "sha256": "5d740a6b510156140c5a35fc70036d3350a56651835b8b1579089a4f7712b0f3"
          },
          "member_index": 2629,
          "raw_path": "python/install/lib/python3.12/test/test_importlib/namespace_pkgs/module_and_namespace_package/a_test"
        },
        "same_manifest_identity": false
      },
      {
        "canonical_path": "python/install/lib/python3.12/test/test_tomllib/data/valid/multiline-basic-str/ends-in-whitespace-es",
        "current": {
          "identity": {
            "bytes": 38,
            "kind": "regular",
            "path": "python/install/lib/python3.12/test/test_tomllib/data/valid/multiline-basic-str/ends-in-whitespace-es",
            "sha256": "1b81438418551171833eaff90250e95a88ed285d2ebcbe2ab3e23f9fe78f89a9"
          },
          "member_index": 3059,
          "raw_path": "python/install/lib/python3.12/test/test_tomllib/data/valid/multiline-basic-str/ends-in-whitespace-es"
        },
        "first": {
          "identity": {
            "bytes": 54,
            "kind": "regular",
            "path": "python/install/lib/python3.12/test/test_tomllib/data/valid/multiline-basic-str/ends-in-whitespace-es",
            "sha256": "edfda8a49294b619455cd29df6b16467372e6c49d13b0bd7a14571f7f345f120"
          },
          "member_index": 3058,
          "raw_path": "python/install/lib/python3.12/test/test_tomllib/data/valid/multiline-basic-str/ends-in-whitespace-es"
        },
        "same_manifest_identity": false
      }
    ],
    "expanded": 245913600,
    "frame_window_bytes": 134217728,
    "members": 3659,
    "mode": "duplicate-audit",
    "qualification": "not-qualified",
    "unique_paths": 3655
  },
  "qualification": "not-qualified",
  "quarantine_cleanup": "verified-absent",
  "sampled_rss_hard_limit": false,
  "source_diagnostic": {
    "bytes": 56808,
    "requests": 2
  },
  "stage": "assets",
  "state": "result-review-pending",
  "transfers": [
    {
      "bytes": 54682677,
      "name": "cpython-3.12.14+20260901-aarch64-apple-darwin-pgo+lto-full.tar.zst",
      "sha256": "dbefa04d4107b449e17022f9c78d3eacbd37a1aa8c166c6220dbd95addf3f318",
      "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20260901/cpython-3.12.14%2B20260901-aarch64-apple-darwin-pgo%2Blto-full.tar.zst"
    }
  ],
  "unresolved": [
    "Duplicate audit does not qualify the archive or toolchain",
    "Sampled RSS is not a hard memory bound",
    "No install projection, native, license or component qualification performed"
  ],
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
