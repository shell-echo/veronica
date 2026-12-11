"""Machine-verifiable C4 integrity checks for the 110 legacy candidates and source_inputs inventory."""

from __future__ import annotations

import ast
import csv
from pathlib import Path
import re
import unittest


REPO_ROOT = Path(__file__).resolve().parents[4]
CANDIDATES_DIR = REPO_ROOT / 'spec/contract/candidates'
SOURCE_INPUTS_DIR = REPO_ROOT / 'spec/contract/source_inputs'
CANDIDATE_DISPOSITION_MD = REPO_ROOT / 'plans/contract_foundation/CANDIDATE_DISPOSITION.md'
CANDIDATE_SELECTION_CSV = REPO_ROOT / 'plans/contract_foundation/traceability/r36_c4_candidate_selection.csv'
SOURCE_INVENTORY_CSV = REPO_ROOT / 'plans/contract_foundation/traceability/r36_c4_source_inputs_inventory.csv'

VALID_C4_STATUSES = frozenset((
    'migrated_r36_core',
    'migrated_r36_partial',
    'pending_c4_r36_migration',
    'reference_only',
    'excluded',
))
VALID_SOURCE_TIERS = frozenset((
    'r36_canonical',
    'r36_superseded_reference',
    'r34_superseded_reference',
    'r34_unique_pending_r36_upgrade',
))


def _load_csv(path: Path):
    with path.open('r', encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def _parse_candidate_disposition_md():
    text = CANDIDATE_DISPOSITION_MD.read_text(encoding='utf-8')
    parsed = {}
    for line in text.splitlines():
        match = re.match(
            r'^\| \[([a-z0-9_]+)\]\([^)]+\) \| ([^|]+) \| (B\d\d) \| ([^|]+) \| ([^|]+) \|$',
            line,
        )
        if match:
            parsed[match.group(1)] = (
                match.group(2).strip(),
                match.group(3).strip(),
                match.group(4).strip().split()[0],
            )
    return parsed


class C4SelectionIntegrityTest(unittest.TestCase):
    def test_110_candidates_match_filesystem_and_disposition(self):
        actual_dirs = sorted(p.name for p in CANDIDATES_DIR.iterdir() if p.is_dir())
        self.assertEqual(len(actual_dirs), 110)

        disp_map = _parse_candidate_disposition_md()
        self.assertEqual(sorted(disp_map.keys()), actual_dirs)

        rows = _load_csv(CANDIDATE_SELECTION_CSV)
        csv_names = [row['candidate'] for row in rows]
        self.assertEqual(len(csv_names), len(set(csv_names)))
        self.assertEqual(sorted(csv_names), actual_dirs)

        src_rows = {row['module']: row for row in _load_csv(SOURCE_INVENTORY_CSV)}
        canonical_r36 = {name for name, row in src_rows.items() if row['tier'] == 'r36_canonical'}

        disp_counts = {}
        for row in rows:
            name = row['candidate']
            disp, bucket, code = disp_map[name]
            self.assertEqual(row['c1_disposition'], disp, name)
            self.assertEqual(row['target_bucket'], bucket, name)
            self.assertEqual(row['legacy_input_code'], code, name)
            self.assertIn(row['c4_status'], VALID_C4_STATUSES, name)
            disp_counts[disp] = disp_counts.get(disp, 0) + 1

            selected = [m for m in row['selected_r36_module'].split(';') if m]
            if disp == '排除':
                self.assertEqual(row['c4_status'], 'excluded', name)
                self.assertEqual(selected, [], name)
            elif disp == '验证参考':
                self.assertEqual(row['c4_status'], 'reference_only', name)
                self.assertEqual(selected, [], name)
            elif row['c4_status'] == 'pending_c4_r36_migration':
                self.assertEqual(selected, [], name)
            else:
                self.assertIn(row['c4_status'], ('migrated_r36_core', 'migrated_r36_partial'), name)
                self.assertTrue(len(selected) >= 1, name)
                for mod in selected:
                    self.assertIn(mod, canonical_r36, f'{name} -> {mod}')

        self.assertEqual(disp_counts, {'选用改编': 55, '归并': 46, '验证参考': 7, '排除': 2})

    def test_source_inputs_inventory_and_dependency_isolation(self):
        actual_srcs = sorted(p.name for p in SOURCE_INPUTS_DIR.iterdir() if p.is_dir())
        rows = _load_csv(SOURCE_INVENTORY_CSV)
        csv_names = [row['module'] for row in rows]
        self.assertEqual(len(csv_names), len(set(csv_names)))
        self.assertEqual(sorted(csv_names), actual_srcs)

        tiers = {}
        for row in rows:
            self.assertIn(row['tier'], VALID_SOURCE_TIERS, row['module'])
            tiers[row['module']] = row['tier']

        canonical_r36 = {name for name, tier in tiers.items() if tier == 'r36_canonical'}
        non_canonical = set(actual_srcs) - canonical_r36
        self.assertEqual(len(canonical_r36), 31)

        pkg_set = set(actual_srcs)
        for row in rows:
            pkg = row['module']
            pkg_dir = SOURCE_INPUTS_DIR / pkg
            pys = list(pkg_dir.rglob('*.py'))
            tests = [f for f in pys if f.name.startswith('test_')]
            prods = [f for f in pys if not f.name.startswith('test_')]
            self.assertEqual(int(row['prod_py_count']), len(prods), pkg)
            self.assertEqual(int(row['test_py_count']), len(tests), pkg)

            actual_deps = set()
            for py_file in pys:
                tree = ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            parts = alias.name.split('.')
                            self.assertNotIn('candidates', parts, f'{py_file} imports candidates')
                            top = parts[0]
                            if top in pkg_set and top != pkg:
                                actual_deps.add(top)
                    elif isinstance(node, ast.ImportFrom):
                        self.assertLessEqual(node.level, 1, f'{py_file} uses cross-package relative import')
                        if node.level == 0 and node.module:
                            parts = node.module.split('.')
                            self.assertNotIn('candidates', parts, f'{py_file} imports candidates')
                            top = parts[0]
                            if top in pkg_set and top != pkg:
                                actual_deps.add(top)

            expected_deps = {d for d in row['internal_deps'].split(';') if d}
            self.assertEqual(actual_deps, expected_deps, pkg)
            if pkg in canonical_r36:
                self.assertEqual(actual_deps & non_canonical, set(), f'{pkg} depends on non-r36 {actual_deps & non_canonical}')

    def test_canonical_r36_packages_have_zero_python310_only_syntax(self):
        rows = _load_csv(SOURCE_INVENTORY_CSV)
        canonical_r36 = [row['module'] for row in rows if row['tier'] == 'r36_canonical']
        issues = []
        for pkg in canonical_r36:
            for py_file in (SOURCE_INPUTS_DIR / pkg).rglob('*.py'):
                source = py_file.read_text(encoding='utf-8')
                tree = ast.parse(source, filename=str(py_file))
                has_future_annotations = any(
                    isinstance(node, ast.ImportFrom)
                    and node.module == '__future__'
                    and any(alias.name == 'annotations' for alias in node.names)
                    for node in tree.body
                )
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'zip':
                        if any(kw.arg == 'strict' for kw in node.keywords):
                            issues.append(f'{py_file}: zip(..., strict=...)')
                if not has_future_annotations:
                    for node in ast.walk(tree):
                        anns = []
                        if isinstance(node, ast.arg) and node.annotation is not None:
                            anns.append(node.annotation)
                        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None:
                            anns.append(node.returns)
                        elif isinstance(node, ast.AnnAssign) and node.annotation is not None:
                            anns.append(node.annotation)
                        for ann in anns:
                            for sub in ast.walk(ann):
                                if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.BitOr):
                                    issues.append(f'{py_file}: PEP604 union annotation without future annotations')
        self.assertEqual(issues, [])

    def test_canonical_r36_packages_have_no_raw_sqlite_begin(self):
        rows = _load_csv(SOURCE_INVENTORY_CSV)
        canonical_r36 = [row['module'] for row in rows if row['tier'] == 'r36_canonical']
        allowed = (SOURCE_INPUTS_DIR / 'shared_store_r36/sqlite_tx.py').resolve()
        violations = []
        for pkg in canonical_r36:
            for py_file in (SOURCE_INPUTS_DIR / pkg).rglob('*.py'):
                if py_file.name.startswith('test_') or py_file.resolve() == allowed:
                    continue
                tree = ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
                for node in ast.walk(tree):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr in ('execute', 'executescript')
                        and node.args
                    ):
                        for sub in ast.walk(node.args[0]):
                            if isinstance(sub, ast.Constant) and type(sub.value) is str:
                                sql = sub.value.strip().upper()
                                if node.func.attr == 'executescript':
                                    if re.search(r'\bBEGIN\b', sql):
                                        violations.append(f'{py_file}:L{node.lineno}: {sub.value!r}')
                                elif re.match(r'^BEGIN(?:\s|;|$)', sql):
                                    violations.append(f'{py_file}:L{node.lineno}: {sub.value!r}')
        self.assertEqual(violations, [])


if __name__ == '__main__':
    unittest.main()
