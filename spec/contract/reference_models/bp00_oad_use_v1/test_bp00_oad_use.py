"""Verify only the local fixture labels using the standard library."""

import sys
import unittest

from model import FixtureShape


LABELS = {
    "request_label": ' request-example ',
    "decision_label": ' decision-example ',
    "use_label": ' use-example ',
}


class FixtureShapeTests(unittest.TestCase):
    def test_request_label(self):
        self.assertEqual(FixtureShape(**LABELS).request_label, ' request-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, request_label=invalid)
                with self.assertRaisesRegex(ValueError, "^request_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_decision_label(self):
        self.assertEqual(FixtureShape(**LABELS).decision_label, ' decision-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, decision_label=invalid)
                with self.assertRaisesRegex(ValueError, "^decision_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_use_label(self):
        self.assertEqual(FixtureShape(**LABELS).use_label, ' use-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, use_label=invalid)
                with self.assertRaisesRegex(ValueError, "^use_label must be a non-blank string$"):
                    FixtureShape(**labels)


if __name__ == "__main__":
    if sys.flags.optimize:
        print("Run the fixture tests with the default interpreter flags.", file=sys.stderr)
        raise SystemExit(2)
    unittest.main(verbosity=2)
