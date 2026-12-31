"""Unit tests for backend capability catalog i18n metadata and structured `note_code`."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from veronica import external_skills
from veronica.module_host import (
    MODULE_MANIFEST_FORMAT,
    GovernedModuleHost,
    _canonical_digest,
)
from veronica.sandbox_service import _extract_optional_catalog_i18n_fields
from veronica.tenant_runtime import MultiTenantPlatformRuntime


REPO_ROOT = Path(__file__).resolve().parents[2]


def _write_module(
    root: Path,
    dir_name: str,
    *,
    module_id: str | None = None,
    extra_manifest: dict | None = None,
) -> Path:
    mod_dir = root / dir_name
    mod_dir.mkdir(parents=True, exist_ok=True)
    ep_src = (
        'def handle(payload: dict) -> dict:\n'
        '    return {"ok": True, "echo": payload}\n'
    ).encode('utf-8')
    ep_path = mod_dir / 'module.py'
    ep_path.write_bytes(ep_src)
    body: dict = {
        'format': MODULE_MANIFEST_FORMAT,
        'module_id': module_id or dir_name.replace('_', '-'),
        'version': '0.1.0',
        'prototype_only': True,
        'entrypoint': 'module.py',
        'entrypoint_sha256': 'sha256:' + hashlib.sha256(ep_src).hexdigest(),
        'capabilities': ['custom.demo'],
        'dependency_ids': [],
    }
    if extra_manifest:
        body.update(extra_manifest)
    manifest = {**body, 'manifest_digest': _canonical_digest(body)}
    (mod_dir / 'manifest.json').write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + '\n',
        encoding='utf-8',
    )
    return mod_dir


def _build_external_skill_dir(root: Path, skill_name: str, extra_spec: dict | None = None) -> str:
    pkg_dir = root / skill_name
    pkg_dir.mkdir(parents=True, exist_ok=True)
    files_content = {
        'manifest.json': json.dumps({'outputs': ['result.md']}).encode('utf-8'),
        'SKILL.md': b'# Custom Skill\nFollow structured verification.\n',
        'template.md': b'# Template\n',
    }
    files_meta = {}
    for fname, raw in files_content.items():
        (pkg_dir / fname).write_bytes(raw)
        files_meta[fname] = [len(raw), hashlib.sha256(raw).hexdigest()]
    spec: dict = {
        'version': '1.0.0',
        'description': 'Run a bounded custom workflow.',
        'requires': ['present_files'],
        'files': files_meta,
    }
    if extra_spec:
        spec.update(extra_spec)
    reg_doc = {
        'format': external_skills.EXTERNAL_CATALOG_FORMAT,
        'revoked_revisions': [],
        'skills': {skill_name: spec},
    }
    raw_reg = json.dumps(reg_doc, indent=2, sort_keys=True, ensure_ascii=False).encode('utf-8')
    (root / 'registry.json').write_bytes(raw_reg)
    return hashlib.sha256(raw_reg).hexdigest()


class TestCatalogI18nBackend(unittest.TestCase):
    def test_default_provider_summary_emits_note_code_and_preserves_note(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(data_dir=Path(td))
            self.addCleanup(rt.close)
            catalog = rt.get_tenant_capabilities_catalog('acme', 'admin', 'acme')
            default_provider = catalog['sections']['sandboxes']['default_provider']
            self.assertIsNotNone(default_provider)
            self.assertEqual(default_provider['note_code'], 'local_projection_async_probe')
            self.assertIsInstance(default_provider['note'], str)
            self.assertTrue(default_provider['note'].strip())

            # Unlocalized built-in modules and skill packages continue to work with zero synthetic i18n keys
            mod_entries = {e['id']: e for e in catalog['sections']['tools_and_integrations']['entries']}
            self.assertIn('echo_governed_module', mod_entries)
            self.assertNotIn('display_name', mod_entries['echo_governed_module'])
            self.assertNotIn('display_name_i18n', mod_entries['echo_governed_module'])
            self.assertNotIn('description_i18n', mod_entries['echo_governed_module'])

            skill_entries = {e['name']: e for e in catalog['sections']['skills']['governed_packages']}
            self.assertIn('deep-research', skill_entries)
            self.assertNotIn('display_name', skill_entries['deep-research'])
            self.assertNotIn('display_name_i18n', skill_entries['deep-research'])
            self.assertNotIn('description_i18n', skill_entries['deep-research'])

    def test_module_manifest_optional_i18n_passthrough_and_fail_closed_validation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ext_mods = root / 'extra_modules'
            _write_module(
                ext_mods,
                'custom_ledger_module',
                extra_manifest={
                    'display_name': 'Ledger Audit Helper',
                    'display_name_i18n': {
                        'en': 'Ledger Audit Helper',
                        'zh-CN': '账本审计助手',
                    },
                    'description': 'Inspect ledger consistency.',
                    'description_i18n': {
                        'en': 'Inspect ledger consistency deterministically.',
                        'zh-CN': '确定性核查账本一致性记录。',
                    },
                },
            )
            _write_module(ext_mods, 'plain_unlocalized_module')

            rt = MultiTenantPlatformRuntime(
                data_dir=root / 'data',
                extra_modules_roots=[ext_mods],
            )
            self.addCleanup(rt.close)
            catalog = rt.get_tenant_capabilities_catalog('acme', 'admin', 'acme')
            entries = {e['id']: e for e in catalog['sections']['tools_and_integrations']['entries']}

            loc = entries['custom_ledger_module']
            self.assertEqual(loc['display_name'], 'Ledger Audit Helper')
            self.assertEqual(
                loc['display_name_i18n'],
                {'en': 'Ledger Audit Helper', 'zh-CN': '账本审计助手'},
            )
            self.assertEqual(loc['description'], 'Inspect ledger consistency.')
            self.assertEqual(
                loc['description_i18n'],
                {
                    'en': 'Inspect ledger consistency deterministically.',
                    'zh-CN': '确定性核查账本一致性记录。',
                },
            )

            plain = entries['plain_unlocalized_module']
            self.assertEqual(plain['id'], 'plain_unlocalized_module')
            self.assertNotIn('display_name', plain)
            self.assertNotIn('display_name_i18n', plain)
            self.assertNotIn('description_i18n', plain)

            # Malformed i18n fields in module manifests must fail closed on load_manifest
            bad_cases = [
                ('bad_dn_ctrl', {'display_name': 'Bad\x00Name'}, 'module-manifest-display-name-invalid'),
                ('bad_dn_newline', {'display_name': 'Line1\nLine2'}, 'module-manifest-display-name-invalid'),
                ('bad_dn_empty', {'display_name': '   '}, 'module-manifest-display-name-invalid'),
                ('bad_dn_len', {'display_name': 'x' * 161}, 'module-manifest-display-name-invalid'),
                ('bad_dn_type', {'display_name': 123}, 'module-manifest-display-name-invalid'),
                ('bad_i18n_empty', {'display_name_i18n': {}}, 'module-manifest-display-name-i18n-invalid'),
                (
                    'bad_i18n_locale',
                    {'display_name_i18n': {'../evil': 'Nope'}},
                    'module-manifest-display-name-i18n-invalid',
                ),
                (
                    'bad_i18n_proto',
                    {'display_name_i18n': {'__proto__': 'Nope'}},
                    'module-manifest-display-name-i18n-invalid',
                ),
                (
                    'bad_i18n_dup_case',
                    {'display_name_i18n': {'en': 'A', 'EN': 'B'}},
                    'module-manifest-display-name-i18n-invalid',
                ),
                (
                    'bad_i18n_ctrl',
                    {'display_name_i18n': {'en': 'Clean\x1b'}},
                    'module-manifest-display-name-i18n-invalid',
                ),
                (
                    'bad_i18n_many',
                    {'display_name_i18n': {f'en-{i}': f'Name {i}' for i in range(17)}},
                    'module-manifest-display-name-i18n-invalid',
                ),
                (
                    'bad_desc_i18n_len',
                    {'description_i18n': {'en': 'd' * 513}},
                    'module-manifest-description-i18n-invalid',
                ),
            ]
            for name, extra, expected_err in bad_cases:
                bad_root = root / f'bad_{name}'
                _write_module(bad_root, f'mod_{name}', extra_manifest=extra)
                host = GovernedModuleHost(root / f'host_{name}', REPO_ROOT / 'modules', extra_modules_roots=[bad_root])
                try:
                    with self.assertRaisesRegex(ValueError, expected_err):
                        host.load_manifest(f'mod_{name}')
                finally:
                    host.close()

    def test_skill_catalog_optional_i18n_passthrough_and_malformed_field_filtering(self) -> None:
        fake_catalog = {
            'localized-skill': {
                'version': '1.0.0',
                'description': 'Default English description.',
                'requires': ['present_files'],
                'display_name': 'Localized Skill',
                'display_name_i18n': {'en': 'Localized Skill', 'zh-CN': '多语言技能'},
                'description_i18n': {'en': 'Localized description.', 'zh-CN': '多语言技能描述。'},
            },
            'malformed-skill': {
                'version': '1.0.0',
                'description': 'Safe fallback description.',
                'requires': ['present_files'],
                'display_name': 'Bad\x00Control',
                'display_name_i18n': {'en': 'Valid', '../bad': 'Inject'},
                'description_i18n': {'zh-CN': 'x' * 513},
            },
            'plain-skill': {
                'version': '1.0.0',
                'description': 'Plain skill without i18n.',
                'requires': ['present_files'],
            },
        }
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(data_dir=Path(td))
            self.addCleanup(rt.close)
            with patch('veronica.skills.catalog', return_value=fake_catalog):
                catalog = rt.get_tenant_capabilities_catalog('acme', 'admin', 'acme')
            pkgs = {p['name']: p for p in catalog['sections']['skills']['governed_packages']}

            loc = pkgs['localized-skill']
            self.assertEqual(loc['display_name'], 'Localized Skill')
            self.assertEqual(loc['display_name_i18n'], {'en': 'Localized Skill', 'zh-CN': '多语言技能'})
            self.assertEqual(
                loc['description_i18n'],
                {'en': 'Localized description.', 'zh-CN': '多语言技能描述。'},
            )

            # Malformed optional i18n fields are dropped fail-closed without breaking catalog reads
            mal = pkgs['malformed-skill']
            self.assertEqual(mal['description'], 'Safe fallback description.')
            self.assertNotIn('display_name', mal)
            self.assertNotIn('display_name_i18n', mal)
            self.assertNotIn('description_i18n', mal)

            # Unlocalized skills remain backward-compatible
            plain = pkgs['plain-skill']
            self.assertEqual(plain['description'], 'Plain skill without i18n.')
            self.assertNotIn('display_name', plain)
            self.assertNotIn('display_name_i18n', plain)
            self.assertNotIn('description_i18n', plain)

        # Direct helper sanity checks (including `default` locale key and bounded strings)
        self.assertEqual(
            _extract_optional_catalog_i18n_fields({
                'display_name': {'default': 'Fallback', 'zh-CN': '中文名'},
                'description_i18n': {'en': 'English', 'ja-JP': '日本語'},
            }),
            {
                'display_name': {'default': 'Fallback', 'zh-CN': '中文名'},
                'description_i18n': {'en': 'English', 'ja-JP': '日本語'},
            },
        )
        self.assertEqual(
            _extract_optional_catalog_i18n_fields({
                'display_name': 'a' * 161,
                'display_name_i18n': {'__proto__': 'pollute'},
                'description_i18n': {'en': 'line1\r\nline2'},
            }),
            {},
        )

    def test_external_skill_registry_validates_and_projects_optional_i18n(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ok_root = Path(td) / 'ext_ok'
            ok_dig = _build_external_skill_dir(
                ok_root,
                'ext.acme.report',
                extra_spec={
                    'display_name': 'Acme Report Builder',
                    'display_name_i18n': {'en': 'Acme Report Builder', 'zh-CN': 'Acme 报告生成器'},
                    'description_i18n': {'en': 'Build structured reports.', 'zh-CN': '生成结构化报告。'},
                },
            )
            discovered = external_skills.discover_external_skills(
                {'present_files'},
                builtin_names=(),
                allowed=('ext.acme.report',),
                extra_dir=ok_root,
                expected_digest=ok_dig,
            )
            self.assertEqual(len(discovered), 1)
            self.assertEqual(discovered[0]['display_name'], 'Acme Report Builder')
            self.assertEqual(
                discovered[0]['display_name_i18n'],
                {'en': 'Acme Report Builder', 'zh-CN': 'Acme 报告生成器'},
            )
            self.assertEqual(
                discovered[0]['description_i18n'],
                {'en': 'Build structured reports.', 'zh-CN': '生成结构化报告。'},
            )

            # Malformed i18n field in external registry must fail closed
            bad_root = Path(td) / 'ext_bad'
            bad_dig = _build_external_skill_dir(
                bad_root,
                'ext.acme.bad',
                extra_spec={'display_name_i18n': {'bad_locale!': 'Oops'}},
            )
            with self.assertRaisesRegex(PermissionError, 'external-skill-spec-invalid'):
                external_skills.discover_external_skills(
                    {'present_files'},
                    builtin_names=(),
                    allowed=('ext.acme.bad',),
                    extra_dir=bad_root,
                    expected_digest=bad_dig,
                )


if __name__ == '__main__':
    unittest.main()
