"""CI synchronization and governance boundary checks for Veronica platform extension foundation."""

from __future__ import annotations

from dataclasses import fields as dataclass_fields
from html.parser import HTMLParser
import importlib.util
from pathlib import Path
import re
import sys
import unittest

from veronica.adapters.rbac_boundary import ALL_PLATFORM_PERMISSIONS, ALL_RBAC_PERMISSIONS
from veronica.capability_policy import TenantCapabilityEntitlement
from veronica.sandbox_contract import SANDBOX_CAPABILITY_CATALOG


REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = REPO_ROOT / 'tools' / 'platform_foundation_registry.py'
FOUNDATION_DOC_PATH = REPO_ROOT / 'docs' / 'PLATFORM_EXTENSION_FOUNDATION.md'
INTAKE_DOC_PATH = REPO_ROOT / 'docs' / 'PLATFORM_REQUIREMENT_INTAKE.md'
SDK_DOC_PATH = REPO_ROOT / 'docs' / 'EXTENSION_SDK_GUIDE.md'

_CAP_ID_RE = re.compile(r'^CAP-\d{2}\Z')
_DOC_CAP_ROW_RE = re.compile(r'^\|\s*`(CAP-\d{2})`\s*\|\s*[^|]+\|\s*`([a-z_]+)`\s*\|', re.MULTILINE)
_MD_LINK_RE = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
_HEX64_RE = re.compile(r'\b(?:sha256:)?[0-9a-f]{64}\b', re.IGNORECASE)
_HEX40_OR_64_RE = re.compile(r'\b(?:sha256:)?(?:[0-9a-f]{64}|[0-9a-f]{40})\b', re.IGNORECASE)
_ABS_PATH_RE = re.compile(r'(?:/Users/|/home/|[A-Za-z]:\\Users\\)')
_DISALLOWED_TOOL_NAMES_RE = re.compile(
    r'(?i:\b(?:'
    + '|'.join(('antigravity', 'claude', 'codex', 'copilot', 'windsurf', 'aider', 'cline'))
    + r')\b|\bcursor(?:\s+(?:ide|editor|ai|agent|composer|rules)|\.sh|\.com)\b)'
    + r'|(?<![a-z0-9_-])Cursor(?![a-z0-9_-])',
)


class _AnchorHrefExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != 'a':
            return
        for key, val in attrs:
            if key.lower() == 'href' and val:
                self.hrefs.append(val)


def _extract_html_anchor_hrefs(text: str) -> list[str]:
    parser = _AnchorHrefExtractor()
    parser.feed(text)
    parser.close()
    return parser.hrefs


def _load_registry_module():
    spec = importlib.util.spec_from_file_location('veronica_platform_foundation_registry', REGISTRY_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class TestPlatformFoundationSync(unittest.TestCase):
    def test_capability_ledger_integrity_and_symbol_references(self) -> None:
        reg = _load_registry_module()
        entries = reg.PLATFORM_CAPABILITIES
        self.assertGreaterEqual(len(entries), 12)

        all_perms = ALL_RBAC_PERMISSIONS | ALL_PLATFORM_PERMISSIONS
        entitlement_fields = {f.name for f in dataclass_fields(TenantCapabilityEntitlement)}
        sandbox_profiles = set(SANDBOX_CAPABILITY_CATALOG.keys())

        seen_ids: set[str] = set()
        for entry in entries:
            self.assertRegex(entry.cap_id, _CAP_ID_RE)
            self.assertNotIn(entry.cap_id, seen_ids, msg=f'duplicate CAP ID {entry.cap_id}')
            seen_ids.add(entry.cap_id)
            self.assertIn(entry.status, reg.VALID_CAPABILITY_STATUSES)
            self.assertIn(entry.layer, reg.VALID_CAPABILITY_LAYERS)
            self.assertIn(entry.owner_scope, reg.VALID_OWNER_SCOPES)
            self.assertTrue(entry.name.strip())
            self.assertTrue(entry.summary.strip())

            if entry.status in ('ready', 'partial'):
                self.assertTrue(
                    entry.code_refs,
                    msg=f'{entry.cap_id} ({entry.status}) must declare at least one real code_ref',
                )
            for rel_path in entry.code_refs:
                target = (REPO_ROOT / rel_path).resolve()
                self.assertTrue(target.is_file(), msg=f'{entry.cap_id} missing code_ref: {rel_path}')
            for rel_path in entry.verification_refs:
                target = (REPO_ROOT / rel_path).resolve()
                self.assertTrue(target.is_file(), msg=f'{entry.cap_id} missing verification_ref: {rel_path}')
            for perm in entry.rbac_refs:
                self.assertIn(perm, all_perms, msg=f'{entry.cap_id} unknown RBAC permission: {perm}')
            for prof in entry.sandbox_profile_refs:
                self.assertIn(prof, sandbox_profiles, msg=f'{entry.cap_id} unknown sandbox profile: {prof}')
            for ent_field in entry.entitlement_refs:
                self.assertIn(ent_field, entitlement_fields, msg=f'{entry.cap_id} unknown entitlement field: {ent_field}')

        expected_ids = {f'CAP-{i:02d}' for i in range(1, 15)}
        self.assertEqual(seen_ids, expected_ids)

    def test_foundation_doc_matches_ledger_and_links_resolve(self) -> None:
        reg = _load_registry_module()
        cap_by_id = reg.capability_map()
        doc_text = FOUNDATION_DOC_PATH.read_text(encoding='utf-8')
        raw_doc_rows = _DOC_CAP_ROW_RE.findall(doc_text)
        self.assertEqual(
            len(raw_doc_rows),
            len({cap_id for cap_id, _ in raw_doc_rows}),
            msg='Duplicate CAP ID row found in docs/PLATFORM_EXTENSION_FOUNDATION.md',
        )
        doc_rows = dict(raw_doc_rows)
        self.assertEqual(set(doc_rows.keys()), set(cap_by_id.keys()))
        for cap_id, doc_status in doc_rows.items():
            self.assertEqual(
                doc_status,
                cap_by_id[cap_id].status,
                msg=f'Status mismatch for {cap_id}: doc={doc_status} ledger={cap_by_id[cap_id].status}',
            )

        docs_to_check = (
            FOUNDATION_DOC_PATH,
            INTAKE_DOC_PATH,
            SDK_DOC_PATH,
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.md',
            REPO_ROOT / 'docs' / 'README.md',
            REPO_ROOT / 'docs' / 'README.zh-CN.md',
        )
        for doc_path in docs_to_check:
            text = doc_path.read_text(encoding='utf-8')
            for raw_link in _MD_LINK_RE.findall(text):
                link = raw_link.strip()
                if (
                    not link
                    or link.startswith(('http://', 'https://', 'mailto:', '#'))
                ):
                    continue
                target_part = link.split('#', 1)[0]
                if not target_part:
                    continue
                resolved = (doc_path.parent / target_part).resolve()
                self.assertTrue(
                    resolved.exists(),
                    msg=f'Broken relative link in {doc_path.relative_to(REPO_ROOT)}: {raw_link}',
                )

    def test_long_lived_human_docs_hygiene(self) -> None:
        human_docs = (
            FOUNDATION_DOC_PATH,
            INTAKE_DOC_PATH,
            SDK_DOC_PATH,
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.md',
            REPO_ROOT / 'docs' / 'README.md',
            REPO_ROOT / 'docs' / 'README.zh-CN.md',
            REPO_ROOT / 'STATUS.md',
            REPO_ROOT / 'STATUS.zh-CN.md',
            REPO_ROOT / 'AGENTS.md',
        )
        for doc_path in human_docs:
            text = doc_path.read_text(encoding='utf-8')
            rel = doc_path.relative_to(REPO_ROOT)
            self.assertIsNone(_HEX40_OR_64_RE.search(text), msg=f'Raw 40/64-hex hash found in {rel}')
            self.assertIsNone(_ABS_PATH_RE.search(text), msg=f'Local absolute path found in {rel}')
            self.assertIsNone(_DISALLOWED_TOOL_NAMES_RE.search(text), msg=f'Tool-specific name found in {rel}')

    def test_domain_neutral_core_plugin_registration_and_empty_upstream_stubs(self) -> None:
        studio_cfg = (REPO_ROOT / 'apps' / 'web' / 'studio.config.ts').read_text(encoding='utf-8')
        self.assertNotIn('wechatArticlePlugin', studio_cfg)
        self.assertIn('corePlugins: [builtinGovernancePlugin]', studio_cfg)
        self.assertIn('resolveEnabledOfficialPluginPacks()', studio_cfg)

        ext_index = (REPO_ROOT / 'apps' / 'web' / 'extensions' / 'index.ts').read_text(encoding='utf-8')
        self.assertIn('defineStudioExtension({', ext_index)
        self.assertIn('plugins: [],', ext_index)
        self.assertIn('pages: [],', ext_index)
        ext_policy = (REPO_ROOT / 'apps' / 'web' / 'extensions' / 'policy.ts').read_text(encoding='utf-8')
        self.assertIn('EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [];', ext_policy)

        builtin_modules = (
            'echo_governed_module',
            'audit_summary_module',
            'workspace_search_module',
            'json_policy_eval_module',
        )
        for mod_dir in builtin_modules:
            mf = REPO_ROOT / 'modules' / mod_dir / 'manifest.json'
            self.assertTrue(mf.is_file(), msg=f'Missing built-in manifest: {mod_dir}')

        # Verify domain-neutral platform primitives do not contain vertical domain policies
        for neutral_rel in (
            'apps/web/lib/workspace/compilerOutputGuard.ts',
            'apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx',
            'apps/web/lib/workspace/structuredStream.ts',
            'apps/web/lib/workspace/structuredDocumentReducer.ts',
            'apps/web/lib/workspace/studioPluginHost.ts',
            'apps/web/lib/workspace/qrSvg.ts',
            'apps/web/components/workspace/PresentationStageChrome.tsx',
            'apps/web/components/workspace/LocalQrHandoffModal.tsx',
            'src/veronica/session_actions.py',
            'src/veronica/artifact_bundle.py',
            'src/veronica/media_handoff.py',
            'src/veronica/external_skills.py',
        ):
            src = (REPO_ROOT / neutral_rel).read_text(encoding='utf-8')
            self.assertIsNone(
                re.search(
                    r'\bwechat\b|\bxiaohongshu\b|\bredbook\b|DEFAULT_WECHAT_|requireClickWithTouchstart|spec-1\.7',
                    src,
                    re.IGNORECASE,
                ),
                msg=f'Vertical domain policy or term leaked into platform primitive: {neutral_rel}',
            )

        # Verify SDK documentation matches actual exported starter IDs and Host/Reducer APIs
        sdk_text = SDK_DOC_PATH.read_text(encoding='utf-8')
        starter_src = (REPO_ROOT / 'apps' / 'web' / 'plugins' / 'starterTemplates.tsx').read_text(encoding='utf-8')
        self.assertIn("id: 'skill.template.deck'", starter_src)
        self.assertIn('skill.template.deck', sdk_text)
        self.assertNotIn('skill.deck.creator', sdk_text)
        for real_symbol in (
            'reduceStructuredDocumentSnapshots',
            'prefillComposer',
            'openInspectorTab',
            'selectArtifact',
            'openExtensionPage',
            'verifyCompiledFragmentInBrowserDom',
            'CONSERVATIVE_SCRIPTLESS_POLICY',
        ):
            self.assertIn(real_symbol, sdk_text, msg=f'SDK doc missing real exported symbol: {real_symbol}')

    def test_official_plugin_packs_require_clean_readme_docs(self) -> None:
        plugins_root = REPO_ROOT / 'apps' / 'web' / 'plugins'
        selection_src = (plugins_root / 'packs' / 'selection.ts').read_text(encoding='utf-8')
        catalog_src = (plugins_root / 'packs' / 'catalog.ts').read_text(encoding='utf-8')

        ids_match = re.search(
            r'OFFICIAL_PLUGIN_PACK_IDS\s*=\s*\[([^\]]*)\]\s*as\s+const',
            selection_src,
            re.DOTALL,
        )
        self.assertIsNotNone(ids_match, msg='Could not parse OFFICIAL_PLUGIN_PACK_IDS in selection.ts')
        ids_body = re.sub(r'//[^\n]*|/\*.*?\*/', '', ids_match.group(1), flags=re.DOTALL).strip()
        declared_pack_ids = set(re.findall(r"['\"]([a-z0-9][a-z0-9._-]*)['\"]", ids_body))
        if ids_body:
            # Fail closed on unparsed tokens (e.g. template literals or computed expressions)
            self.assertTrue(
                declared_pack_ids,
                msg='OFFICIAL_PLUGIN_PACK_IDS body is non-empty but contains no literal pack IDs',
            )
            remaining_ids = re.sub(r"['\"][a-z0-9][a-z0-9._-]*['\"]|,|\s+", '', ids_body)
            self.assertEqual(
                remaining_ids,
                '',
                msg=f'Unrecognized syntax in OFFICIAL_PLUGIN_PACK_IDS: {remaining_ids!r}',
            )

        catalog_obj_match = re.search(
            r'OFFICIAL_PLUGIN_PACK_CATALOG[^=]*=\s*\{([^}]*)\}',
            catalog_src,
            re.DOTALL,
        )
        self.assertIsNotNone(catalog_obj_match, msg='Could not parse OFFICIAL_PLUGIN_PACK_CATALOG in catalog.ts')
        catalog_body = re.sub(r'//[^\n]*|/\*.*?\*/', '', catalog_obj_match.group(1), flags=re.DOTALL).strip()
        catalog_entries = re.findall(
            r"['\"]([a-z0-9][a-z0-9._-]*)['\"]\s*:\s*([A-Za-z_$][A-Za-z0-9_$]*)",
            catalog_body,
        )
        if catalog_body:
            self.assertTrue(
                catalog_entries,
                msg='OFFICIAL_PLUGIN_PACK_CATALOG body is non-empty but contains no static key:symbol entries',
            )
            remaining_catalog = re.sub(
                r"['\"][a-z0-9][a-z0-9._-]*['\"]\s*:\s*[A-Za-z_$][A-Za-z0-9_$]*|,|\s+",
                '',
                catalog_body,
            )
            self.assertEqual(
                remaining_catalog,
                '',
                msg=f'Unrecognized syntax in OFFICIAL_PLUGIN_PACK_CATALOG: {remaining_catalog!r}',
            )
        self.assertEqual(
            {pack_id for pack_id, _ in catalog_entries},
            declared_pack_ids,
            msg='OFFICIAL_PLUGIN_PACK_CATALOG keys must match OFFICIAL_PLUGIN_PACK_IDS exactly',
        )

        # Support named imports (single/multi-line), default imports, and namespace imports
        # without ever crossing statement boundaries or earlier `from` clauses
        imported_dir_by_symbol: dict[str, str] = {}
        for m in re.finditer(
            r"(?m)^\s*import\s+(?!type\b)((?:(?!\bfrom\b)[^;])+?)\s+from\s+['\"]\.\./([a-zA-Z0-9_-]+)/[^'\"]+['\"]",
            catalog_src,
            re.DOTALL,
        ):
            clause = m.group(1).strip()
            pack_dir_name = m.group(2)
            # Named import braces `{ a, b as c }`
            named_match = re.search(r'\{([^}]+)\}', clause)
            if named_match:
                for raw_sym in named_match.group(1).split(','):
                    clean = re.sub(r'^type\s+', '', raw_sym.strip())
                    if not clean:
                        continue
                    sym = clean.split()[-1]
                    imported_dir_by_symbol[sym] = pack_dir_name
            # Namespace import `* as ns`
            ns_match = re.search(r'\*\s+as\s+([A-Za-z_$][A-Za-z0-9_$]*)', clause)
            if ns_match:
                imported_dir_by_symbol[ns_match.group(1)] = pack_dir_name
            # Default import `foo` or `foo, { ... }`
            default_part = re.sub(r'\{[^}]*\}|\*\s+as\s+[A-Za-z_$][A-Za-z0-9_$]*', '', clause).strip(' ,')
            if default_part and re.fullmatch(r'[A-Za-z_$][A-Za-z0-9_$]*', default_part):
                imported_dir_by_symbol[default_part] = pack_dir_name

        catalog_plugin_dirs: set[str] = set()
        for pack_id, sym in catalog_entries:
            self.assertIn(
                sym,
                imported_dir_by_symbol,
                msg=f'Catalog pack {pack_id!r} symbol {sym!r} must be imported from its own apps/web/plugins/<pack>/ directory',
            )
            catalog_plugin_dirs.add(imported_dir_by_symbol[sym])

        # Recursively check every subdirectory under apps/web/plugins/ (other than packs/)
        # containing .ts/.tsx modules at any depth so nested `src/plugin.ts` cannot bypass README checks
        discovered_plugin_dirs = {
            d.name
            for d in plugins_root.iterdir()
            if d.is_dir()
            and d.name != 'packs'
            and any(
                f.is_file() and f.suffix in ('.ts', '.tsx')
                for f in d.rglob('*')
            )
        }
        for pack_dir_name in sorted(catalog_plugin_dirs | discovered_plugin_dirs):
            pack_dir = plugins_root / pack_dir_name
            readme_en = pack_dir / 'README.md'
            self.assertTrue(
                readme_en.is_file(),
                msg=f'Official plugin pack directory apps/web/plugins/{pack_dir_name}/ is missing required README.md',
            )
            docs_to_validate = [readme_en]
            readme_zh = pack_dir / 'README.zh-CN.md'
            if readme_zh.is_file():
                docs_to_validate.append(readme_zh)

            for doc_path in docs_to_validate:
                text = doc_path.read_text(encoding='utf-8')
                rel = doc_path.relative_to(REPO_ROOT)
                self.assertRegex(text, r'(?m)^#[ \t]+\S', msg=f'Plugin README missing top-level heading: {rel}')
                section_headings = re.findall(r'(?m)^##[ \t]+\S', text)
                self.assertGreaterEqual(
                    len(section_headings),
                    2,
                    msg=f'Plugin README must include at least 2 level-2 sections (## ...): {rel}',
                )
                body_lines = [
                    ln.strip()
                    for ln in text.splitlines()
                    if ln.strip() and not ln.strip().startswith(('#', '<p '))
                ]
                self.assertGreaterEqual(
                    len(body_lines),
                    5,
                    msg=f'Plugin README body is too sparse/boilerplate: {rel}',
                )
                self.assertIsNone(_HEX40_OR_64_RE.search(text), msg=f'Raw 40/64-hex SHA hash found in {rel}')
                self.assertIsNone(_ABS_PATH_RE.search(text), msg=f'Local absolute path found in {rel}')
                self.assertIsNone(_DISALLOWED_TOOL_NAMES_RE.search(text), msg=f'Tool-specific name found in {rel}')

                all_links = list(_MD_LINK_RE.findall(text)) + _extract_html_anchor_hrefs(text)
                for raw_link in all_links:
                    link = raw_link.strip()
                    if not link or link.startswith(('http://', 'https://', 'mailto:', '#')):
                        continue
                    target_part = link.split('#', 1)[0]
                    if not target_part:
                        continue
                    resolved = (doc_path.parent / target_part).resolve()
                    self.assertTrue(
                        resolved.exists(),
                        msg=f'Broken relative link in {rel}: {raw_link}',
                    )

    def test_cap13_observability_sync_and_compose_alignment(self) -> None:
        from veronica.adapters.langfuse_projection import build_otlp_projector

        reg = _load_registry_module()
        cap13 = reg.capability_map()['CAP-13']
        self.assertEqual(cap13.status, 'partial')
        self.assertIn('langfuse_v3', cap13.summary)
        self.assertIn('langfuse_v4', cap13.summary)
        self.assertIn('Langfuse v4', cap13.summary)
        self.assertIn('Langfuse v4', cap13.deferred_notes)
        self.assertIn('test_langfuse_live_smoke.py', cap13.deferred_notes)
        self.assertIn('BP03R2', cap13.deferred_notes)

        for dialect in ('standard', 'langfuse_v3', 'langfuse_v4'):
            self.assertEqual(build_otlp_projector(dialect).dialect_name, dialect)

        foundation_text = FOUNDATION_DOC_PATH.read_text(encoding='utf-8')
        self.assertIn('`CAP-13` (`partial`)', foundation_text)
        self.assertIn('Langfuse v4', foundation_text)
        self.assertIn('tests/integration/test_langfuse_live_smoke.py', foundation_text)

        obs_doc = (REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.md').read_text(encoding='utf-8')
        self.assertIn('4.107.0', obs_doc)
        self.assertIn('26.3.87.14', obs_doc)
        self.assertIn('langfuse_v4', obs_doc)
        self.assertIn('langfuse_v3', obs_doc)
        self.assertIn('x-langfuse-ingestion-version: 4', obs_doc)

        compose_text = (REPO_ROOT / 'deploy' / 'compose' / 'observability.langfuse.yaml').read_text(encoding='utf-8')
        self.assertIn('docker.io/langfuse/langfuse:4.107.0', compose_text)
        self.assertIn('docker.io/langfuse/langfuse-worker:4.107.0', compose_text)
        self.assertIn('docker.io/clickhouse/clickhouse-server:26.3.87.14', compose_text)
        self.assertIn('VERONICA_OTLP_PROJECTION: ${VERONICA_OTLP_PROJECTION:-langfuse_v4}', compose_text)
        self.assertIn('VERONICA_LANGFUSE_INGESTION_VERSION: ${VERONICA_LANGFUSE_INGESTION_VERSION:-}', compose_text)
        self.assertNotIn('VERONICA_LANGFUSE_INGESTION_VERSION: ${VERONICA_LANGFUSE_INGESTION_VERSION:-4}', compose_text)
        self.assertEqual(compose_text.count('ports:'), 1, msg='Only langfuse-web may publish a host port')


if __name__ == '__main__':
    unittest.main()
