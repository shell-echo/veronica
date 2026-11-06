"""Repository locator invariants derived from the selected source scope."""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location("member00_map", Path(__file__).with_name("member00_map.py"))
mapping = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mapping)


class Member00MapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = mapping.decode(mapping.MAP.read_bytes())
        cls.source = mapping.inputs()

    def setUp(self):
        self.data = copy.deepcopy(self.original)

    def reject(self, data=None, source=None):
        with self.assertRaises(ValueError):
            mapping.validate(self.data if data is None else data, self.source if source is None else source)

    def test_complete_actual_source_map(self):
        result = mapping.validate(self.data, self.source)
        self.assertEqual((result["legacy_units"], result["literal_equal"], result["identity_changes"]), (151, 150, 1))
        self.assertFalse(any(result["proof_flags"].values()))

    def test_missing_or_duplicate_legacy_unit(self):
        for action in [lambda d: d["rows"].pop(), lambda d: d["rows"].append(copy.deepcopy(d["rows"][0]))]:
            with self.subTest(action=action):
                data = copy.deepcopy(self.original)
                action(data)
                self.reject(data)

    def test_non_object_rows_never_silently_disappear(self):
        for position in [0, 75, 151]:
            for value in [None, False, []]:
                with self.subTest(position=position, value=value, mode="insert"):
                    data = copy.deepcopy(self.original)
                    data["rows"].insert(position, value)
                    self.reject(data)
        for position, value in [(0, None), (75, False), (150, [])]:
            with self.subTest(position=position, value=value, mode="replace"):
                data = copy.deepcopy(self.original)
                data["rows"][position] = value
                self.reject(data)

    def test_no_implicit_revision_upgrade(self):
        self.data["current_input"]["blueprint_revision"] = "veronica-blueprint-kernel-v1-revision-0033"
        self.reject()

    def test_identity_change_must_be_explicit(self):
        row = next(r for r in self.data["rows"] if r["old_unit"] == "M00-U0003")
        row["relation"] = "literal_equal"
        self.reject()

    def test_old_line_number_not_current_location(self):
        row = next(r for r in self.data["rows"] if r["old_unit"] == "M00-U0120")
        row["current_lines"] = [164, 164]
        self.reject()

    def test_line_boundaries_and_bool_are_rejected(self):
        for pair in [[0, 1], [True, 1], [1, 218], [1.0, 1], [2, 1]]:
            with self.subTest(pair=pair):
                self.data["rows"][0]["current_lines"] = pair
                self.reject()

    def test_heading_or_old_obligation_not_relabelled(self):
        for field, value in [("section", "Common canonical rules"), ("old_obligation_ids", ["made-up-obligation"])]:
            with self.subTest(field=field):
                data = copy.deepcopy(self.original)
                data["rows"][0][field] = value
                self.reject(data)

    def test_new_installation_interval_cannot_be_hidden(self):
        row = next(r for r in self.data["rows"] if r["old_unit"] == "M00-U0116")
        row["current_lines"] = [158, 167]
        self.reject()

    def test_existing_ct215_links_and_actor_boundary_required(self):
        for mutate in [lambda d: d["supplement"]["obligation_ids"].pop(),
                       lambda d: d["supplement"]["retained_interface"].update(old_unit="IN34-S001"),
                       lambda d: d["supplement"].update(current_lines=[160, 168])]:
            with self.subTest(mutate=mutate):
                data = copy.deepcopy(self.original)
                mutate(data)
                self.reject(data)

    def test_source_drift_cannot_choose_new_digest(self):
        source = dict(self.source)
        source["current"] = source["current"].replace(b"Original identity issuance", b"Altered identity issuance")
        self.data["current_input"]["sha256"] = hashlib.sha256(source["current"]).hexdigest()
        self.reject(source=source)

    def test_original_trace_input_drift(self):
        for name in ["sources", "installation"]:
            with self.subTest(name=name):
                source = dict(self.source)
                source[name] += b"\n"
                self.reject(source=source)

    def test_unknown_fields_or_proof_promotion_rejected(self):
        for mutate in [lambda d: d.update(unknown=True), lambda d: d["proof_flags"].update(c2_or_c3_closed=True)]:
            with self.subTest(mutate=mutate):
                data = copy.deepcopy(self.original)
                mutate(data)
                self.reject(data)

    def test_duplicate_json_key_rejected(self):
        with self.assertRaises(ValueError):
            mapping.decode(b'{"purpose":"one","purpose":"two"}\n')

    def test_json_roundtrip_and_input_immutability(self):
        before = copy.deepcopy(self.data)
        decoded = mapping.decode((json.dumps(self.data, ensure_ascii=False) + "\n").encode())
        mapping.validate(decoded, self.source)
        self.assertEqual(decoded, before)
        self.assertEqual(self.data, before)


if __name__ == "__main__":
    unittest.main()
