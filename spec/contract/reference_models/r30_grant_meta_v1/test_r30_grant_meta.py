"""Verify only the local fixture labels using the standard library."""

import sys
import unittest

from model import FixtureShape


LABELS = {
    "profile_label": ' profile-example ',
    "positive_case_label": ' positive-example ',
    "negative_case_label": ' negative-example ',
}


class FixtureShapeTests(unittest.TestCase):
    def test_profile_label(self):
        self.assertEqual(FixtureShape(**LABELS).profile_label, ' profile-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, profile_label=invalid)
                with self.assertRaisesRegex(ValueError, "^profile_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_positive_case_label(self):
        self.assertEqual(FixtureShape(**LABELS).positive_case_label, ' positive-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, positive_case_label=invalid)
                with self.assertRaisesRegex(ValueError, "^positive_case_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_negative_case_label(self):
        self.assertEqual(FixtureShape(**LABELS).negative_case_label, ' negative-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, negative_case_label=invalid)
                with self.assertRaisesRegex(ValueError, "^negative_case_label must be a non-blank string$"):
                    FixtureShape(**labels)


if __name__ == "__main__":
    if sys.flags.optimize:
        print("Run the fixture tests with the default interpreter flags.", file=sys.stderr)
        raise SystemExit(2)
    unittest.main(verbosity=2)
