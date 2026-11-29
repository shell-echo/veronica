"""Verify only the local fixture labels using the standard library."""

import sys
import unittest

from model import FixtureShape


LABELS = {
    "package_label": ' package-example ',
    "adr_label": 'adr-example',
    "fixture_label": 'fixture-example',
}


class FixtureShapeTests(unittest.TestCase):
    def test_package_label(self):
        self.assertEqual(FixtureShape(**LABELS).package_label, ' package-example ')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, package_label=invalid)
                with self.assertRaisesRegex(ValueError, "^package_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_adr_label(self):
        self.assertEqual(FixtureShape(**LABELS).adr_label, 'adr-example')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, adr_label=invalid)
                with self.assertRaisesRegex(ValueError, "^adr_label must be a non-blank string$"):
                    FixtureShape(**labels)

    def test_fixture_label(self):
        self.assertEqual(FixtureShape(**LABELS).fixture_label, 'fixture-example')
        for invalid in (None, False, 1, "", " \t"):
            with self.subTest(value=invalid):
                labels = dict(LABELS, fixture_label=invalid)
                with self.assertRaisesRegex(ValueError, "^fixture_label must be a non-blank string$"):
                    FixtureShape(**labels)


if __name__ == "__main__":
    if sys.flags.optimize:
        raise SystemExit("Run the fixture tests with the default interpreter flags.")
    unittest.main(verbosity=2)
