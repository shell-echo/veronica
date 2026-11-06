"""Read-only Repository source-locator checks, never a semantic/trust verifier."""

import csv
import hashlib
import io
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MEMBER = "00_ARCHITECTURE_BASELINE.md"
OLD = "veronica-blueprint-kernel-v1-revision-0029"
CURRENT = "veronica-blueprint-kernel-v1-revision-0034"
MAP = ROOT / "plans/contract_foundation/bp00-member00-r34-reanchor.json"
INPUT_SHA256 = {
    "old": "bd4e47e93d6ec6f801f2c6583d28c7bb11008c656e5b11afea01e7ab520231ab",
    "current": "528d0f8b38cd6419a1aecd302eeebcf502efd989ef2981ef006cf60048c24bd9",
    "sources": "37a95a57ece8369a129818383d5124a031dd517c2b057489b2e59e2bc7bf775b",
    "installation": "96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a",
}
CHOICE = {
    "blueprint_revision": CURRENT,
    "blueprint_digest": "sha256:8f5fdb3099f2f55b912b142bf433e78eacdd1dad438e22350c1bea040c11308b",
    "authority": "veronica-repository-owner",
    "acceptance_record": "920f1efc-16d3-4014-b0d4-10f9f3718cef",
    "record_digest": "sha256:972f4badff9155177e112e05a3b95dd64172ce16caca6886f2a47d45502cf115",
}
FLAGS = {
    "semantic_migration_proven": False,
    "domain_cases_executed": False,
    "source_authentication_proven": False,
    "current_authorization_proven": False,
    "installation_or_execution_admitted": False,
    "c2_or_c3_closed": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keys(value, expected, label):
    require(type(value) is dict and set(value) == set(expected), label + " fields")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(raw):
    require(type(raw) is bytes and b"\r" not in raw and raw.endswith(b"\n"), "UTF8/LF input")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)


def inputs():
    base = ROOT / "spec/blueprint/revisions"
    trace = ROOT / "plans/contract_foundation/traceability"
    return {
        "old": (base / OLD / MEMBER).read_bytes(),
        "current": (base / CURRENT / MEMBER).read_bytes(),
        "sources": (trace / "bp00_sources.csv").read_bytes(),
        "installation": (trace / "r34_installation_sources.csv").read_bytes(),
    }


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))


def section_at(lines, start):
    # Only this fixed member's literal heading lines; not a Markdown parser.
    section = None
    for line in lines[:start]:
        if line.startswith(("# ", "## ", "### ", "#### ")):
            section = line.lstrip("#").strip()
    return section


def span(lines, bounds):
    require(type(bounds) is list and len(bounds) == 2, "line pair")
    start, end = bounds
    require(type(start) is int and type(end) is int, "integer line bounds")
    require(1 <= start <= end <= len(lines), "line bounds")
    return lines[start - 1:end]


def validate(data, source=None):
    source = inputs() if source is None else source
    for name, expected in INPUT_SHA256.items():
        require(hashlib.sha256(source[name]).hexdigest() == expected, "fixed source input drift")
    keys(data, ["purpose", "legacy_input", "current_input", "rows", "supplement", "proof_flags"], "map")
    require(data["purpose"] == "Repository source locators only", "purpose")
    require(data["proof_flags"] == FLAGS and all(type(v) is bool for v in data["proof_flags"].values()), "proof flags")
    keys(data["legacy_input"], ["blueprint_revision", "member", "sha256"], "legacy input")
    keys(data["current_input"], [*CHOICE, "member", "sha256"], "current input")
    require(data["legacy_input"]["blueprint_revision"] == OLD, "legacy revision")
    require(all(data["current_input"][k] == v for k, v in CHOICE.items()), "independent C1 choice")
    for name, key in [("old", "legacy_input"), ("current", "current_input")]:
        require(data[key]["member"] == MEMBER, "fixed member")
        require(data[key]["sha256"] == INPUT_SHA256[name], "source digest expectation")
        require(b"\r" not in source[name] and source[name].endswith(b"\n"), "source LF")
    old_lines = source["old"].decode("utf-8").splitlines()
    current_lines = source["current"].decode("utf-8").splitlines()
    original = [r for r in rows(source["sources"]) if r["source_member"] == MEMBER]
    require(len(original) == 151 and len({r["unit_id"] for r in original}) == 151, "legacy source set")
    require(type(data["rows"]) is list, "row list")
    require(len(data["rows"]) == 151 and all(type(r) is dict for r in data["rows"]), "exact object row set")
    require([r.get("old_unit") for r in data["rows"]] == [r["unit_id"] for r in original], "complete ordered legacy units")
    covered_old, covered_current = set(), set()
    identity_changes = []
    previous_old_end = previous_current_end = 0
    for entry, original_row in zip(data["rows"], original):
        keys(entry, ["old_unit", "old_lines", "current_lines", "kind", "section", "relation", "old_obligation_ids"], "row")
        old_bounds = [int(original_row["start_line"]), int(original_row["end_line"])]
        require(entry["old_lines"] == old_bounds, "original line binding")
        require(entry["kind"] == original_row["kind"] and entry["section"] == original_row["section"], "original context binding")
        require(entry["old_obligation_ids"] == original_row["obligation_ids"].split("|") if original_row["obligation_ids"] else entry["old_obligation_ids"] == [], "original obligation links")
        previous, current = span(old_lines, entry["old_lines"]), span(current_lines, entry["current_lines"])
        require(entry["old_lines"][0] > previous_old_end and entry["current_lines"][0] > previous_current_end, "source order")
        previous_old_end, previous_current_end = entry["old_lines"][1], entry["current_lines"][1]
        require(section_at(current_lines, entry["current_lines"][0]) == entry["section"], "current heading context")
        if entry["relation"] == "literal_equal":
            require(previous == current, "literal source mismatch")
        elif entry["relation"] == "snapshot_identity_change":
            require(entry["old_unit"] == "M00-U0003" and entry["old_lines"] == [5, 5] and entry["current_lines"] == [5, 5], "identity declaration location")
            require(current == [line.replace(OLD, CURRENT) for line in previous] and previous != current, "explicit identity substitution")
            identity_changes.append(entry["old_unit"])
        else:
            raise ValueError("unknown relation")
        for bounds, covered in [(entry["old_lines"], covered_old), (entry["current_lines"], covered_current)]:
            selected = set(range(bounds[0], bounds[1] + 1))
            require(not selected & covered, "overlapping source spans")
            covered.update(selected)
    require(identity_changes == ["M00-U0003"], "one explicit identity change")
    supplement = data["supplement"]
    keys(supplement, ["source_id", "current_lines", "obligation_ids", "case_ids", "retained_interface"], "supplement")
    retained = supplement["retained_interface"]
    keys(retained, ["source_id", "current_lines", "old_unit"], "retained interface")
    installation = {r["source_id"]: r for r in rows(source["installation"])}
    require(supplement["source_id"] == "IN34-S001", "existing CT215 addition")
    for obj, identity in [(supplement, "IN34-S001"), (supplement["retained_interface"], "IN34-S028")]:
        r = installation[identity]
        require(r["member"] == MEMBER and r["blueprint_revision"] == CURRENT, "CT215 selected source")
        require(obj["source_id"] == identity and obj["current_lines"] == [int(r["start_line"]), int(r["end_line"])], "CT215 source binding")
        span(current_lines, obj["current_lines"])
    require(retained["old_unit"] == "M00-U0116" and retained["current_lines"] == [158, 158], "existing actor interface")
    require(supplement["obligation_ids"] == installation["IN34-S001"]["obligation_ids"].split("|"), "existing installation leaves")
    require(supplement["case_ids"] == installation["IN34-S001"]["case_ids"].split("|"), "existing installation requirements")
    addition = set(range(*[supplement["current_lines"][0], supplement["current_lines"][1] + 1]))
    require(not addition & covered_current, "addition swallowed by legacy map")
    covered_current.update(addition)
    require({i for i, line in enumerate(old_lines, 1) if line.strip()} <= covered_old, "unlocated legacy source text")
    require({i for i, line in enumerate(current_lines, 1) if line.strip()} <= covered_current, "unlocated current source text")
    return {"legacy_units": 151, "literal_equal": 150, "identity_changes": 1, "existing_ct215_additions": 1, "scope": "source locators only", "proof_flags": FLAGS}


if __name__ == "__main__":
    print(json.dumps(validate(decode(MAP.read_bytes())), ensure_ascii=False))
