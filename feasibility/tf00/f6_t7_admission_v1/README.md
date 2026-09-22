# TF00 F6 T7 Collector admission tool

This directory is the pre-admission namespace for F6 action 1.  It contains a
Python 3.9 standard-library-only client that can perform the single reviewed
official-source admission attempt.  Merely importing or testing the code never
opens a network connection, launches a child process, creates the external
scratch directory, or creates `../f6_t7_v1`.

Gate A consists of exactly these five static files:

- `README.md`
- `REQUEST_POLICY.json`
- `admit_collector.py`
- `verify_admission_tool.py`
- `tests/test_admit_collector.py`

Before Gate A receives an independent `0/0/0` review, only the following
offline commands are permitted:

```text
PYTHONDONTWRITEBYTECODE=1 <locked-python-3.9> -m unittest discover -s feasibility/tf00/f6_t7_admission_v1/tests -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 <locked-python-3.9> feasibility/tf00/f6_t7_admission_v1/verify_admission_tool.py --project-root <repo>
```

The real attempt is fail closed.  It publishes an immutable attempt witness
before creating scratch or issuing HTTPS, records bounded raw official
responses, never executes the downloaded Collector, and publishes either one
admission-success marker or one pre-execution outcome.  A crash that cannot be
closed safely is left for the separately governed action-3 reconciliation
path; the acquisition is never retried.

`--run` requires two externally supplied, digest-pinned JSON manifests.  The
Gate A review manifest binds the exact five files, execution baseline, and
upstream inputs.  A second execution-lock manifest, created only after the
independent Gate A `0/0/0` decision is recorded, binds all four current
ProjectControl readers and their exact Gate B authorization state.  The helper
recomputes both manifests before publishing the attempt witness:

```text
PYTHONDONTWRITEBYTECODE=1 <locked-python-3.9> admit_collector.py \
  --project-root <repo> --run \
  --review-manifest <gate-a-review.json> \
  --review-manifest-sha256 <gate-a-review-sha256> \
  --project-control-manifest <project-control-lock.json> \
  --project-control-manifest-sha256 <project-control-lock-sha256>
```

Success additionally requires one SBOM object to bind both the exact archive
name and digest, a bounded and exact Mach-O command region, explicit
upgrade/rollback sections, absence of unresolved signature material, and a
single-function structural listener handoff proof.  Any missing proof stops at
a pre-execution outcome; no downloaded binary is executed.
