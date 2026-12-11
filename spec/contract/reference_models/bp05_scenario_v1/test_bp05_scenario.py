"""Verify only the local fixture labels using the standard library."""

import sys
import unittest

from model import FixtureShape


LABELS = {
    "scenario_label": ' scenario-example ',
    "case_label": ' case-example ',
    "observation_label": ' observation-example ',
}


class FixtureShapeTests(unittest.TestCase):
    def test_scenario_label(self):
        self.assertEqual(FixtureShape(**LABELS).scenario_label, ' scenario-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, scenario_label=invalid)
                with self.assertRaisesRegex(ValueError, "^scenario_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_case_label(self):
        self.assertEqual(FixtureShape(**LABELS).case_label, ' case-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, case_label=invalid)
                with self.assertRaisesRegex(ValueError, "^case_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_observation_label(self):
        self.assertEqual(FixtureShape(**LABELS).observation_label, ' observation-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, observation_label=invalid)
                with self.assertRaisesRegex(ValueError, "^observation_label must be a non-blank string$"):
                    FixtureShape(**labels)


if __name__ == "__main__":
    if sys.flags.optimize:
        print("Run the fixture tests with the default interpreter flags.", file=sys.stderr)
        raise SystemExit(2)
    unittest.main(verbosity=2)
