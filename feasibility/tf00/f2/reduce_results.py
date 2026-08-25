"""Reduce retained F2 T1/T4 runs through the exact F1 result model."""

from __future__ import annotations

import argparse
import hashlib
import json
import stat
from pathlib import Path
from typing import Dict, List, Mapping, Sequence, Tuple

from reference_experiment import CANDIDATE, FAMILY, R24, generate_observation
from verify_database_unit import verify as verify_database

import sys

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))
from runner import CandidateRecord, derive_hypothesis, load_json_strict, parse_run


POSTGRES_FAMILY = "postgresql"
POSTGRES_CANDIDATE = "postgresql-18.6-source"
MATRIX = {
    "T1": [
        {"family_id": POSTGRES_FAMILY, "candidate_id": POSTGRES_CANDIDATE},
        {"family_id": FAMILY, "candidate_id": CANDIDATE},
    ],
    "T4": [
        {"family_id": POSTGRES_FAMILY, "candidate_id": POSTGRES_CANDIDATE},
        {"family_id": FAMILY, "candidate_id": CANDIDATE},
    ],
}


class ReductionError(ValueError):
    pass


def bytes_digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical_digest(value: object) -> str:
    data = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def strict_json(data: bytes, label: str):
    try:
        return load_json_strict(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise ReductionError(f"{label}: invalid strict JSON") from error


def candidate_from_items(
    hypothesis: str,
    family: str,
    candidate: str,
    items: Sequence[Mapping[str, object]],
) -> CandidateRecord:
    selected = []
    for item in items:
        if not isinstance(item, Mapping) or set(item) not in (
            {"record", "fixtures", "fixtures_digest"},
            {"record", "fixtures", "fixtures_digest", "unix_socket"},
        ):
            raise ReductionError("run item schema is not a recognized retained F2 shape")
        record = parse_run(item["record"])
        if item["fixtures_digest"] != canonical_digest(item["fixtures"]):
            raise ReductionError("run fixture Digest mismatch")
        if record.observations_digest != item["fixtures_digest"]:
            raise ReductionError("RunRecord/fixture Digest mismatch")
        if (
            record.hypothesis_id == hypothesis
            and record.family_id == family
            and record.candidate_id == candidate
        ):
            selected.append(record)
    selected.sort(key=lambda record: record.run_index)
    if len(selected) != 3 or {record.run_index for record in selected} != {0, 1, 2}:
        raise ReductionError("candidate requires exact retained run indexes 0, 1 and 2")
    result = CandidateRecord(hypothesis, family, candidate, tuple(selected))
    result.validate()
    return result


def candidate_json(candidate: CandidateRecord) -> Dict[str, object]:
    disposition = candidate.disposition()
    return {
        "hypothesis_id": candidate.hypothesis_id,
        "family_id": candidate.family_id,
        "candidate_id": candidate.candidate_id,
        "run_ids": [run.run_id for run in candidate.runs],
        "outcomes": [run.outcome.value for run in candidate.runs],
        "failure_codes": [run.failure_code for run in candidate.runs],
        "disposition": disposition.value,
        "excluded_failure_code": candidate.excluded_failure_code(),
    }


def build_result_from_values(
    postgres: Mapping[str, object],
    reference: Mapping[str, object],
    postgres_digest: str,
    reference_digest: str,
) -> Dict[str, object]:
    if reference != generate_observation():
        raise ReductionError("reference observation is not the exact deterministic execution")
    if set(postgres) != {"schema_version", "inputs", "setup", "runs", "cleanup"}:
        raise ReductionError("PostgreSQL observation schema mismatch")
    if postgres["inputs"] != R24 or reference["inputs"] != R24:
        raise ReductionError("F2 input binding mismatch")
    postgres_runs = postgres["runs"]
    reference_runs = reference["runs"]
    if not isinstance(postgres_runs, list) or not isinstance(reference_runs, list):
        raise ReductionError("run arrays required")

    candidates: List[CandidateRecord] = []
    hypotheses = {}
    for hypothesis in ("T1", "T4"):
        mature = candidate_from_items(
            hypothesis, POSTGRES_FAMILY, POSTGRES_CANDIDATE, postgres_runs
        )
        custom = candidate_from_items(hypothesis, FAMILY, CANDIDATE, reference_runs)
        pair = (mature, custom)
        candidates.extend(pair)
        disposition = derive_hypothesis(
            hypothesis,
            pair,
            matrix_frozen=True,
            reference_boundary_ok=True,
            reference_reproduces_failure=False,
            reference_failure_code=None,
            independent_architecture_confirmation=False,
        )
        hypotheses[hypothesis] = {
            "disposition": disposition.value,
            "reason": "f1-eligible-mature-pass-with-normalized-reference-boundary",
        }

    return {
        "schema_version": "tf00-f2b3-result-v1",
        "inputs": R24,
        "matrix": MATRIX,
        "observation_digests": {
            "postgres": postgres_digest,
            "python_reference": reference_digest,
        },
        "candidates": [candidate_json(candidate) for candidate in candidates],
        "reference_boundary": {
            "ok": True,
            "reason": "closed-normalized-harness-observations-without-private-object-authority",
        },
        "hypotheses": hypotheses,
        "limitations": [
            "candidate-disposition-is-not-technology-selection",
            "hypothesis-disposition-is-not-gate-or-maturity",
            "python-reference-t1-retains-receipt-attempt-binding-limitation",
            "python-reference-t4-lacks-protected-dispatch-observation-boundary",
        ],
    }


def build_result(root: Path) -> Dict[str, object]:
    verify_database(root, run_tests=False)
    package = root / "feasibility" / "tf00" / "f2"
    postgres_bytes = (package / "POSTGRES_OBSERVATION.json").read_bytes()
    reference_bytes = (package / "REFERENCE_OBSERVATION.json").read_bytes()
    return build_result_from_values(
        strict_json(postgres_bytes, "PostgreSQL observation"),
        strict_json(reference_bytes, "reference observation"),
        bytes_digest(postgres_bytes),
        bytes_digest(reference_bytes),
    )


def checked_output(root: Path) -> Path:
    script = Path(__file__).absolute()
    if not root.is_absolute() or root != script.parents[3]:
        raise ReductionError("root must exactly match the executing export root")
    path = root
    for part in ("feasibility", "tf00", "f2"):
        path /= part
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            raise ReductionError("output path components must be regular directories")
    output = path / "F2_RESULT.json"
    if output.exists() or output.is_symlink():
        raise ReductionError("result output must not already exist")
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    output = checked_output(args.root)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(build_result(args.root), stream, ensure_ascii=True, indent=2, sort_keys=True)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
