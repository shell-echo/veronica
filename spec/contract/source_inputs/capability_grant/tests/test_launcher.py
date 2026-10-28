"""Source/tool selection boundaries; no installed files or source services changed."""
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
import grant_read as c

launch = c.launcher


class LauncherTests(unittest.TestCase):
    def test_complete_r30_and_explicit_independent_trust_are_selected(self):
        self.assertEqual(launch.binding(), launch.EXPECTED)
        inputs = launch.accepted_inputs()
        self.assertEqual(inputs['revision'], 'veronica-blueprint-kernel-v1-revision-0030')
        self.assertEqual(len(inputs['decisions']), 60)
        self.assertIn('ADR-BP03-001-R2', [x['revision'] for x in inputs['decisions']])
        self.assertNotIn('ADR-BP03-001-R1', [x['revision'] for x in inputs['decisions']])

    def test_source_binding_cannot_select_r29_other_trust_or_other_generic_code(self):
        for key in (*launch.EXPECTED, 'extra'):
            value = copy.deepcopy(launch.EXPECTED)
            value[key] = 'veronica-blueprint-kernel-v1-revision-0029' if key == 'blueprint_revision' else 'changed'
            with self.subTest(key=key), patch.object(launch, 'checked', return_value=json.dumps(value).encode()):
                with self.assertRaisesRegex(ValueError, 'exact Grant r30 source selection'):
                    launch.binding()

    def test_hash_drift_is_rejected_before_source_execution(self):
        with self.assertRaisesRegex(ValueError, 'Grant source bytes'):
            launch.load_checked('_grant_test_never_execute', launch.ROOT / 'run.py', '0' * 64)
        self.assertNotIn('_grant_test_never_execute', sys.modules)

    def test_oversized_generic_code_is_bounded(self):
        with patch.object(Path, 'open', return_value=io.BytesIO(b'x' * 1048577)):
            with self.assertRaisesRegex(ValueError, 'Grant source bytes'):
                launch.checked(launch.ROOT / 'run.py')

    def test_other_component_run_module_cannot_select_this_binding(self):
        site = Path(sys.modules['jsonschema'].__file__).parents[1]
        code = ("import sys,types;sys.path.extend(sys.argv[1:3]);"
                "sys.modules['run']=types.ModuleType('run');import grant_read as g;"
                "assert g.launcher.binding()['blueprint_revision']=='veronica-blueprint-kernel-v1-revision-0030'")
        result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code, str(site), str(launch.ROOT)],
                                cwd=launch.REPO, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'},
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])

    def test_nonisolated_launcher_stops_before_tools_or_tests(self):
        result = subprocess.run([sys.executable, '-S', '-B', str(launch.ROOT / 'run.py')], cwd=launch.REPO,
                                env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'},
                                capture_output=True, text=True, timeout=20)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Run with admitted Python -I -S -B', result.stderr)


if __name__ == '__main__':
    unittest.main()
