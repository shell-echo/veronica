"""Comprehensive unit & adversarial regression tests for Wave 1B Harness upgrades.

Covers:
1. High-bandwidth sandbox file tools: line-numbered `sandbox_read_file`, symlink-safe
   `sandbox_glob` and `sandbox_grep`, server-mapped short `file_version` (`fv_...`)
   optimistic concurrency handles, and atomic non-overlapping batch `edits`.
2. Tool result store upgrades: `query` search mode & `start_line`/`end_line` inspection,
   `projection_truncated` vs `source_truncated`, `SqliteSharedToolResultStore` isolation/erasure,
   and `PostgresToolResultStore` multi-replica SQL/quota/tombstone contract.
3. Deterministic multi-format artifact verifier (`sandbox_verify_artifact`): PPTX EMU overlap
   & canvas overflow detection, XLSX formula error detection, DOCX placeholder/table checks,
   HTML inline JS syntax & CDN detection, CSV/JSON/Markdown citation & Python syntax checks.
4. Verify-Critique-Refine closed loop + Completion Gate blocking unrepaired verification defects.
5. Skill validation flexibility (multi-column CSV, Markdown links in deep-research, custom PPTX
   filename & title text shapes) and persistent skill activation summary.
"""

from __future__ import annotations

import base64
from contextlib import asynccontextmanager
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shlex
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from veronica import skills
from veronica.adapters.artifact_verifier_worker import verify_artifact
from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmToolCall,
    _build_normalized_response,
)
from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
from veronica.adapters.sandbox_file_ops import execute_file_op, prepare_request
from veronica.adapters.sandbox_file_worker import operate
from veronica.adapters.sandbox_search_worker import operate_search
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
from veronica.adapters.store_boundary import SqliteAgentStoreBundle
from veronica.adapters.tool_result_store import (
    PostgresToolResultStore,
    SqliteSharedToolResultStore,
    ToolResultStore,
)
from veronica.agent_tool_loop import evaluate_completion_gate
from veronica.tenant_runtime import MultiTenantPlatformRuntime


def _make_pptx_bytes(slides_xml: list[str], *, cx: int = 9144000, cy: int = 5143500) -> bytes:
    buf = BytesIO()
    with ZipFile(buf, 'w') as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            '</Relationships>',
        )
        rels_items = ''.join(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
            for i in range(1, len(slides_xml) + 1)
        )
        sld_ids = ''.join(
            f'<p:sldId id="{255 + i}" r:id="rId{i}"/>'
            for i in range(1, len(slides_xml) + 1)
        )
        zf.writestr(
            'ppt/_rels/presentation.xml.rels',
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels_items}</Relationships>',
        )
        zf.writestr(
            'ppt/presentation.xml',
            f'<?xml version="1.0" encoding="UTF-8"?>'
            f'<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<p:sldIdLst>{sld_ids}</p:sldIdLst><p:sldSz cx="{cx}" cy="{cy}"/></p:presentation>',
        )
        for i, sxml in enumerate(slides_xml, 1):
            zf.writestr(f'ppt/slides/slide{i}.xml', sxml)
    return buf.getvalue()


def _make_xlsx_bytes(sheet_xml: str) -> bytes:
    buf = BytesIO()
    with ZipFile(buf, 'w') as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/workbook.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheets><sheet name="Summary" sheetId="1" r:id="rId1" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/></sheets></workbook>',
        )
        zf.writestr(
            'xl/_rels/workbook.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>',
        )
        zf.writestr('xl/worksheets/sheet1.xml', sheet_xml)
    return buf.getvalue()


def _make_docx_bytes(body_xml: str) -> bytes:
    buf = BytesIO()
    with ZipFile(buf, 'w') as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>',
        )
        zf.writestr(
            'word/document.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>{body_xml}</w:body></w:document>',
        )
    return buf.getvalue()


def _make_wave1b_fake_sandbox(sb_root: Path) -> ShellEchoSandboxAdapter:
    (sb_root / 'workspace').mkdir(parents=True, exist_ok=True)
    (sb_root / 'outputs').mkdir(parents=True, exist_ok=True)
    sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

    def fake_exec(ws_id: str, command: str, **kw):
        tokens = shlex.split(command)
        if tokens and 'python3' in tokens:
            try:
                req = json.loads(base64.b64decode(tokens[-1]))
                if isinstance(req, dict) and 'operation' in req:
                    op = req['operation']
                    if op in ('glob', 'grep'):
                        return {'result': {'exit_code': 0, 'stdout': json.dumps(operate_search(req, str(sb_root))), 'stderr': ''}}
                    if op == 'verify_artifact':
                        return {'result': {'exit_code': 0, 'stdout': json.dumps(verify_artifact(req, str(sb_root))), 'stderr': ''}}
                    return {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, str(sb_root))), 'stderr': ''}}
            except Exception:
                pass
        return {'result': {'exit_code': 0, 'stdout': f'ok: {command}\n', 'stderr': ''}}

    def fake_list_files(ws_id: str, *, path='/mnt/user-data/workspace'):
        rel = path.replace('/mnt/user-data/', '').strip('/')
        target = sb_root / rel
        entries = []
        if target.is_dir():
            for p in sorted(target.iterdir()):
                entries.append({
                    'name': p.name,
                    'path': f'/mnt/user-data/{rel}/{p.name}',
                    'is_dir': p.is_dir(),
                    'size': p.stat().st_size if p.is_file() else 0,
                })
        return {'path': path, 'exists': target.exists(), 'is_dir': target.is_dir(), 'entries': entries, 'truncated': False}

    sb.exec_in_workspace = fake_exec  # type: ignore[method-assign]
    sb.list_workspace_files = fake_list_files  # type: ignore[method-assign]
    sb.list_capabilities = lambda: [{'id': 'base', 'enabled': True}]  # type: ignore[method-assign]
    return sb


class TestHighBandwidthFileTools(unittest.TestCase):
    def test_line_read_glob_grep_file_version_and_atomic_batch_edits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / 'workspace'
            (ws / 'src').mkdir(parents=True)
            (ws / '.git').mkdir()
            (ws / 'node_modules').mkdir()
            (ws / '.git' / 'config.py').write_text('should_skip = True\n', encoding='utf-8')
            (ws / 'node_modules' / 'dep.py').write_text('should_skip = True\n', encoding='utf-8')
            (ws / 'src' / 'app.py').write_text(
                'ALPHA = 1\nBETA = 2\nGAMMA = 3\nDELTA = 4\n',
                encoding='utf-8',
            )
            (ws / 'src' / 'bin.dat').write_bytes(b'\x00\x01\x02ALPHA\x00')
            # Symlink pointing outside workspace MUST never be listed or searched
            outside = root / 'secret_outside.py'
            outside.write_text('ALPHA = "SECRET_LEAK"\n', encoding='utf-8')
            (ws / 'src' / 'escape.py').symlink_to(outside)

            ledger = SqliteAgentStoreBundle(root / 'ledger')
            self.addCleanup(ledger.close)

            def _file_op(req, call_id):
                try:
                    if req['operation'] in ('glob', 'grep'):
                        return operate_search(req, str(root))
                    return operate(req, str(root))
                except ValueError as err:
                    return {'ok': False, 'error': 'sandbox-file-' + str(err), 'conflict': True}

            dispatch = build_autonomous_tool_dispatcher(
                sandbox_ops={'file_op': _file_op},
                enable_sandbox=True,
                on_plan_update=dict,
                fallback_executor=self.fail,
            )

            # 1. sandbox_glob skips .git, node_modules, and symlinks
            g_res = dispatch('sandbox_glob', {'pattern': '**/*.py'})
            self.assertTrue(g_res['ok'])
            g_paths = [m['path'] for m in g_res['matches']]
            self.assertEqual(g_paths, ['/mnt/user-data/workspace/src/app.py'])

            # 2. sandbox_grep finds literal match with line number, skips binary & symlinks
            s_res = dispatch('sandbox_grep', {'query': 'ALPHA'})
            self.assertTrue(s_res['ok'])
            self.assertEqual(len(s_res['matches']), 1)
            self.assertEqual(s_res['matches'][0]['path'], '/mnt/user-data/workspace/src/app.py')
            self.assertEqual(s_res['matches'][0]['line'], 1)
            self.assertNotIn('SECRET_LEAK', json.dumps(s_res))

            # 3. sandbox_read_file line mode returns 1-indexed lines + short file_version handle
            r_res = dispatch('sandbox_read_file', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'start_line': 2,
                'end_line': 3,
            })
            self.assertTrue(r_res['ok'])
            self.assertEqual(r_res['mode'], 'lines')
            self.assertEqual(r_res['content'], '2: BETA = 2\n3: GAMMA = 3')
            self.assertEqual(r_res['total_lines'], 4)
            self.assertTrue(r_res['has_more'])
            fv1 = r_res['file_version']
            self.assertTrue(fv1.startswith('fv_'))

            # Mixing byte and line params MUST fail
            bad_mix = dispatch('sandbox_read_file', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'start_line': 1,
                'offset': 0,
            })
            self.assertFalse(bad_mix['ok'])

            # 4. Atomic batch edits via short `base_version` handle
            e_res = dispatch('sandbox_str_replace', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'base_version': fv1,
                'edits': [
                    {'old_str': 'BETA = 2', 'new_str': 'BETA = 20'},
                    {'old_str': 'DELTA = 4', 'new_str': 'DELTA = 40'},
                ],
            })
            self.assertTrue(e_res['ok'])
            self.assertEqual(e_res['edits_applied'], 2)
            fv2 = e_res['file_version']
            self.assertNotEqual(fv2, fv1)
            self.assertEqual(
                (ws / 'src' / 'app.py').read_text(encoding='utf-8'),
                'ALPHA = 1\nBETA = 20\nGAMMA = 3\nDELTA = 40\n',
            )

            # 5. Stale base_version MUST fail closed (optimistic concurrency preserved!)
            stale = dispatch('sandbox_str_replace', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'base_version': fv1,
                'old_str': 'ALPHA = 1',
                'new_str': 'ALPHA = 99',
            })
            self.assertFalse(stale['ok'])
            self.assertEqual(stale['error'], 'sandbox-file-source-changed')

            # 6. Unknown fabricated base_version MUST fail closed
            unknown = dispatch('sandbox_str_replace', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'base_version': 'fv_000000000000',
                'old_str': 'ALPHA = 1',
                'new_str': 'ALPHA = 99',
            })
            self.assertFalse(unknown['ok'])
            self.assertEqual(unknown['error'], 'sandbox-file-unknown-version')

            # 7. Overlapping batch edits OR partially failing batch MUST leave file untouched!
            overlap = dispatch('sandbox_str_replace', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'base_version': fv2,
                'edits': [
                    {'old_str': 'ALPHA = 1\nBETA', 'new_str': 'X'},
                    {'old_str': 'BETA = 20', 'new_str': 'Y'},
                ],
            })
            self.assertFalse(overlap['ok'])
            self.assertEqual(overlap['error'], 'sandbox-file-overlapping-edits')
            partial_bad = dispatch('sandbox_str_replace', {
                'path': '/mnt/user-data/workspace/src/app.py',
                'base_version': fv2,
                'edits': [
                    {'old_str': 'ALPHA = 1', 'new_str': 'ALPHA = 999'},
                    {'old_str': 'NON_EXISTENT', 'new_str': 'Z'},
                ],
            })
            self.assertFalse(partial_bad['ok'])
            self.assertEqual(
                (ws / 'src' / 'app.py').read_text(encoding='utf-8'),
                'ALPHA = 1\nBETA = 20\nGAMMA = 3\nDELTA = 40\n',
            )


class TestToolResultStoreSearchAndSharedBackends(unittest.TestCase):
    def test_query_search_line_window_and_shared_sqlite_isolation_erasure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'tool_results.sqlite'
            store = SqliteSharedToolResultStore(db)
            self.addCleanup(store.close)
            ref_a = store.session('acme', 'alice', 'sess-1')
            ref_b = store.session('acme', 'bob', 'sess-1')
            ref_other_sess = store.session('acme', 'alice', 'sess-2')

            big_log = '\n'.join(f'line-{i}: ok' for i in range(1, 300)) + '\nline-300: AssertionError: total mismatch 42 != 41\n'
            captured = ref_a.capture({'ok': False, 'exit_code': 1, 'stdout': big_log}, source_truncated=False, limit=3800)
            self.assertTrue(captured['truncated'])
            self.assertTrue(captured['projection_truncated'])
            self.assertFalse(captured['source_truncated'])
            rid = captured['result_ref']
            self.assertTrue(rid.startswith('tr_'))

            # Search mode jumps straight to matching line without paging 20 chunks
            search_res = ref_a.read(rid, query='AssertionError')
            self.assertTrue(search_res['ok'])
            self.assertEqual(search_res['mode'], 'search')
            self.assertEqual(len(search_res['matches']), 1)
            self.assertEqual(search_res['matches'][0]['field'], 'stdout')
            self.assertEqual(search_res['matches'][0]['line'], 300)

            # Line-window mode reads exact lines around 298..300
            line_res = ref_a.read(rid, start_line=298, end_line=300, field='stdout')
            self.assertTrue(line_res['ok'])
            self.assertEqual(line_res['mode'], 'lines')
            self.assertIn('300: line-300: AssertionError', line_res['content'])

            # Strict cross-principal & cross-session isolation
            with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
                ref_b.read(rid, query='AssertionError')
            with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
                ref_other_sess.read(rid, query='AssertionError')

            # Session erasure wipes stored rows and tombstones future reads/captures
            store.erase('acme', 'sess-1')
            with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
                ref_a.read(rid, query='AssertionError')
            with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
                ref_a.capture({'ok': True, 'stdout': 'x' * 5000})

    def test_postgres_tool_result_store_contract_with_fake_pool(self) -> None:
        rows: dict = {}
        erased_set: set = set()
        advisory_locks: list = []
        in_tx = {'active': False}

        class _FakeConn:
            @asynccontextmanager
            async def transaction(self):
                in_tx['active'] = True
                try:
                    yield
                finally:
                    in_tx['active'] = False

            async def execute(self, sql: str, *args):
                s = sql.strip().upper()
                if 'PG_ADVISORY_XACT_LOCK' in s:
                    if not in_tx['active']:
                        raise AssertionError('advisory lock must run inside transaction')
                    advisory_locks.append(args[0])
                    return 'OK'
                if s.startswith('CREATE TABLE'):
                    return 'OK'
                if s.startswith('INSERT INTO VERONICA_TOOL_RESULTS_ERASED'):
                    erased_set.add((args[0], args[1]))
                    return 'OK'
                if s.startswith('DELETE FROM VERONICA_TOOL_RESULTS'):
                    for k in [k for k in rows if k[0] == args[0] and k[2] == args[1]]:
                        rows.pop(k, None)
                    return 'OK'
                if s.startswith('INSERT INTO VERONICA_TOOL_RESULTS'):
                    rows[(args[0], args[1], args[2], args[3])] = bytes(args[4])
                    return 'OK'
                return 'OK'

            async def fetchval(self, sql: str, *args):
                s = sql.strip().upper()
                if 'SELECT R.PAYLOAD_BYTES' in s:
                    if (args[0], args[2]) in erased_set:
                        return None
                    return rows.get((args[0], args[1], args[2], args[3]))
                if 'FROM VERONICA_TOOL_RESULTS_ERASED' in s:
                    return 1 if (args[0], args[1]) in erased_set else None
                if 'SUM(BYTE_LENGTH)' in s:
                    return sum(len(v) for k, v in rows.items() if k[:3] == (args[0], args[1], args[2]))
                return None

        class _FakePool:
            @asynccontextmanager
            async def acquire(self):
                yield _FakeConn()

            async def close(self):
                pass

        async def _pool_factory(_dsn: str):
            return _FakePool()

        pg_store = PostgresToolResultStore(
            'postgresql://user:pass@127.0.0.1:5432/veronica',
            pool_factory=_pool_factory,
        )
        self.addCleanup(pg_store.close)
        s_ref = pg_store.session('t1', 'alice', 's-pg')
        cap = s_ref.capture({'ok': True, 'stdout': 'hello-pg\n' * 800})
        rid = cap['result_ref']
        self.assertTrue(rid.startswith('tr_'))
        hit = s_ref.read(rid, query='hello-pg', max_matches=3)
        self.assertEqual(len(hit['matches']), 3)
        # Cross-principal read denied
        with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
            pg_store.session('t1', 'bob', 's-pg').read(rid, query='hello-pg')
        # Erase wipes rows and tombstones session using the exact same advisory lock key as capture
        pg_store.erase('t1', 's-pg')
        self.assertEqual(len(advisory_locks), 2)
        self.assertEqual(advisory_locks[0], advisory_locks[1])
        self.assertEqual(len(rows), 0)
        with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
            s_ref.read(rid, query='hello-pg')


class TestDeterministicArtifactVerifierAndRefineLoop(unittest.TestCase):
    def test_multiformat_defect_detection_and_clean_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / 'outputs'
            out.mkdir()

            # 1. PPTX: overlapping text shapes + canvas overflow + TODO + small font
            bad_slide = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<p:cSld><p:spTree>'
                '<p:sp><p:nvSpPr><p:cNvPr id="2" name="TitleBox"/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="500000" y="500000"/><a:ext cx="4000000" cy="1200000"/></a:xfrm></p:spPr>'
                '<p:txBody><a:p><a:r><a:rPr sz="800"/><a:t>Executive Summary TODO</a:t></a:r></a:p></p:txBody></p:sp>'
                '<p:sp><p:nvSpPr><p:cNvPr id="3" name="BodyBox"/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="600000" y="600000"/><a:ext cx="4000000" cy="1200000"/></a:xfrm></p:spPr>'
                '<p:txBody><a:p><a:r><a:rPr sz="1400"/><a:t>Overlapping body copy</a:t></a:r></a:p></p:txBody></p:sp>'
                '<p:sp><p:nvSpPr><p:cNvPr id="4" name="OverflowBox"/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="8000000" y="500000"/><a:ext cx="3000000" cy="1000000"/></a:xfrm></p:spPr>'
                '<p:txBody><a:p><a:r><a:t>Pushed off canvas</a:t></a:r></a:p></p:txBody></p:sp>'
                '</p:spTree></p:cSld></p:sld>'
            )
            (out / 'bad.pptx').write_bytes(_make_pptx_bytes([bad_slide]))
            r_pptx_bad = verify_artifact({'path': '/mnt/user-data/outputs/bad.pptx'}, str(root))
            self.assertFalse(r_pptx_bad['validation_passed'])
            codes = {d['code'] for d in r_pptx_bad['defects']}
            self.assertIn('pptx_shape_overlap', codes)
            self.assertIn('pptx_canvas_overflow', codes)
            self.assertIn('placeholder_residue', codes)
            self.assertIn('pptx_small_font', codes)

            good_slide = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<p:cSld><p:spTree>'
                '<p:sp><p:nvSpPr><p:cNvPr id="2" name="TitleBox"/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="400000" y="300000"/><a:ext cx="8000000" cy="800000"/></a:xfrm></p:spPr>'
                '<p:txBody><a:p><a:r><a:rPr sz="2400"/><a:t>Revenue grew 28% YoY in Q3</a:t></a:r></a:p></p:txBody></p:sp>'
                '<p:sp><p:nvSpPr><p:cNvPr id="3" name="BodyBox"/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="400000" y="1400000"/><a:ext cx="8000000" cy="2500000"/></a:xfrm></p:spPr>'
                '<p:txBody><a:p><a:r><a:rPr sz="1400"/><a:t>Enterprise retention reached 118%.</a:t></a:r></a:p></p:txBody></p:sp>'
                '</p:spTree></p:cSld></p:sld>'
            )
            (out / 'good.pptx').write_bytes(_make_pptx_bytes([good_slide]))
            r_pptx_ok = verify_artifact({'path': '/mnt/user-data/outputs/good.pptx'}, str(root))
            self.assertTrue(r_pptx_ok['validation_passed'])
            self.assertEqual(r_pptx_ok['blocking_defect_count'], 0)

            # 2. XLSX: detects #DIV/0! error cell, passes after fix
            bad_sheet = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                '<row r="1"><c r="A1" t="inlineStr"><is><t>Margin</t></is></c>'
                '<c r="B1" t="e"><f>100/0</f><v>#DIV/0!</v></c></row>'
                '</sheetData></worksheet>'
            )
            (out / 'bad.xlsx').write_bytes(_make_xlsx_bytes(bad_sheet))
            r_xlsx_bad = verify_artifact({'path': '/mnt/user-data/outputs/bad.xlsx'}, str(root))
            self.assertFalse(r_xlsx_bad['validation_passed'])
            self.assertEqual(r_xlsx_bad['defects'][0]['code'], 'xlsx_formula_error')
            self.assertEqual(r_xlsx_bad['defects'][0]['location'], 'Summary!B1')

            good_sheet = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                '<row r="1"><c r="A1" t="inlineStr"><is><t>Margin</t></is></c>'
                '<c r="B1"><f>IFERROR(100/200,0)</f><v>0.5</v></c></row>'
                '</sheetData></worksheet>'
            )
            (out / 'good.xlsx').write_bytes(_make_xlsx_bytes(good_sheet))
            r_xlsx_ok = verify_artifact({'path': '/mnt/user-data/outputs/good.xlsx'}, str(root))
            self.assertTrue(r_xlsx_ok['validation_passed'])

            # 3. DOCX: detects placeholder residue, passes when clean
            (out / 'bad.docx').write_bytes(_make_docx_bytes('<w:p><w:r><w:t>Section 1: Lorem ipsum TBD</w:t></w:r></w:p>'))
            self.assertFalse(verify_artifact({'path': '/mnt/user-data/outputs/bad.docx'}, str(root))['validation_passed'])
            (out / 'good.docx').write_bytes(_make_docx_bytes('<w:p><w:r><w:t>Verified architecture summary.</w:t></w:r></w:p>'))
            self.assertTrue(verify_artifact({'path': '/mnt/user-data/outputs/good.docx'}, str(root))['validation_passed'])

            # 4. HTML: detects inline JS syntax error (when node available) & external CDN warning
            (out / 'bad.html').write_text(
                '<!doctype html><html><head><title>App</title>'
                '<script src="https://cdn.jsdelivr.net/npm/chart.js"></script></head>'
                '<body><h1>Dashboard</h1><script>function broken( { return 1; </script></body></html>',
                encoding='utf-8',
            )
            r_html_bad = verify_artifact({'path': '/mnt/user-data/outputs/bad.html'}, str(root))
            html_codes = {d['code'] for d in r_html_bad['defects']}
            self.assertIn('html_external_cdn_dependency', html_codes)
            from veronica.adapters.artifact_verifier_worker import _resolve_working_node
            if _resolve_working_node():
                self.assertIn('html_inline_js_syntax_error', html_codes)
            else:
                self.assertIn('html_inline_js_syntax:missing_node', r_html_bad['checks_skipped'])
            self.assertFalse(r_html_bad['validation_passed'])

            # 5. Markdown + sources.json: allows normal Markdown links, catches unregistered [s99]
            (out / 'sources.json').write_text(
                json.dumps([{'source_id': 's1', 'title': 'Filing', 'url': 'https://example.org/filing'}]),
                encoding='utf-8',
            )
            (out / 'report.md').write_text(
                '# Report\n\nSee [Official Site](https://example.org) and `[not_cite]`. Verified [s1] and bad [s99].\n',
                encoding='utf-8',
            )
            r_md_bad = verify_artifact({'path': '/mnt/user-data/outputs/report.md'}, str(root))
            self.assertFalse(r_md_bad['validation_passed'])
            self.assertEqual(r_md_bad['defects'][0]['code'], 'md_unregistered_citation')

            # 6. Python syntax check
            (out / 'broken.py').write_text('def f(:\n    pass\n', encoding='utf-8')
            r_py_bad = verify_artifact({'path': '/mnt/user-data/outputs/broken.py'}, str(root))
            self.assertFalse(r_py_bad['validation_passed'])
            self.assertEqual(r_py_bad['defects'][0]['code'], 'code_syntax_error')

    def test_verify_critique_refine_end_to_end_and_completion_gate_block(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb = _make_wave1b_fake_sandbox(root / 'sb')

            class _RefineLlm:
                def __init__(self) -> None:
                    self.step = 0
                    self.saw_verify_nudge = False
                    self.fv = ''

                def provider_name(self) -> str:
                    return 'refine-stub'

                def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                    self.step += 1
                    for m in reversed(req.messages):
                        if m.role == 'tool':
                            try:
                                doc = json.loads(m.content)
                                if isinstance(doc, dict) and doc.get('file_version'):
                                    self.fv = doc['file_version']
                                    break
                            except Exception:
                                pass
                    if 'unrepaired' in req.messages[-1].content.lower() or 'Blocking verification defects' in req.messages[-1].content:
                        self.saw_verify_nudge = True

                    if self.step == 1:
                        # Write buggy Python script with SyntaxError
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='refine-stub', prompt_tokens=20, completion_tokens=10, total_tokens=30,
                            tool_calls=(LlmToolCall(
                                call_id='c-w1', name='sandbox_write_file',
                                arguments_json=json.dumps({
                                    'path': '/mnt/user-data/outputs/calc.py',
                                    'content': 'def total(:\n    return 42\n',
                                }),
                            ),),
                        )
                    if self.step == 2:
                        # Verify detects syntax error
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='refine-stub', prompt_tokens=20, completion_tokens=10, total_tokens=30,
                            tool_calls=(LlmToolCall(
                                call_id='c-v1', name='sandbox_verify_artifact',
                                arguments_json=json.dumps({'path': '/mnt/user-data/outputs/calc.py'}),
                            ),),
                        )
                    if self.step == 3:
                        # Premature attempt to conclude with unrepaired blocking defect -> Completion Gate MUST nudge!
                        return _build_normalized_response(
                            content='Here is calc.py.', finish_reason='stop', model=req.model,
                            provider_id='refine-stub', prompt_tokens=20, completion_tokens=10, total_tokens=30,
                        )
                    if self.step == 4:
                        # Repairs using short base_version handle, re-verifies, and publishes!
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='refine-stub', prompt_tokens=25, completion_tokens=15, total_tokens=40,
                            tool_calls=(
                                LlmToolCall(
                                    call_id='c-fix', name='sandbox_str_replace',
                                    arguments_json=json.dumps({
                                        'path': '/mnt/user-data/outputs/calc.py',
                                        'base_version': self.fv,
                                        'old_str': 'def total(:',
                                        'new_str': 'def total():',
                                    }),
                                ),
                                LlmToolCall(
                                    call_id='c-v2', name='sandbox_verify_artifact',
                                    arguments_json=json.dumps({'path': '/mnt/user-data/outputs/calc.py'}),
                                ),
                                LlmToolCall(
                                    call_id='c-pub', name='present_files',
                                    arguments_json=json.dumps({'files': [{'path': '/mnt/user-data/outputs/calc.py'}]}),
                                ),
                            ),
                        )
                    return _build_normalized_response(
                        content='Fixed syntax error in calc.py, re-verified cleanly, and published.',
                        finish_reason='stop', model=req.model,
                        provider_id='refine-stub', prompt_tokens=30, completion_tokens=15, total_tokens=45,
                    )

            llm = _RefineLlm()
            rt = MultiTenantPlatformRuntime(root / 'rt', llm_provider=llm, sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-vcr', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 100000, 'max_tokens_per_call': 4096,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-vcr', 'grant_id': 'g-vcr'})
            res = rt.execute_agent_session_turn('acme', 'alice', 'acme', 's-vcr', {
                'work_order_id': 'wo-vcr', 'model': 'm', 'message': 'Create and verify calc.py',
                'enable_sandbox_tools': True, 'enable_planner': True, 'max_steps': 16,
            })
            self.assertTrue(llm.saw_verify_nudge)
            self.assertEqual(res['task_outcome'], 'completed')
            self.assertTrue(res['completion_gate']['passed'])
            self.assertEqual(res['completion_gate']['verifications']['passed_count'], 1)
            self.assertEqual(res['completion_gate']['verifications']['failed_paths'], [])


class TestSkillFlexibilityUpgrades(unittest.TestCase):
    def test_flexible_data_csv_deep_research_links_and_custom_pptx(self) -> None:
        # 1. data-analysis-viz accepts real-world multi-column CSV (not locked to category,value,unit)
        data_rev = skills.package('data-analysis-viz', '1.0.0')
        parts_data = {
            'quarterly_metrics.csv': b'quarter,revenue_usd,margin_pct\nQ1,1200000,42.5\nQ2,1450000,44.0\n',
            'revenue_chart.png': b'png-bytes',
            'analysis.md': b'# Findings\n\n|quarter|revenue_usd|margin_pct|\n|---|---|---|\n|Q1|1200000|42.5|\n|Q2|1450000|44.0|\n',
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (parts_data[p], 'v')):
            self.assertEqual(len(skills.validate_set(data_rev, [{'path': k} for k in parts_data], None)), 3)

        # 2. deep-research ignores Markdown links [Docs](url) & inline code `[foo]` while strictly checking [s1]
        res_rev = skills.package('deep-research', '1.0.0')
        parts_res = {
            'dossier.md': b'# Summary\n\nSee [Reference Guide](https://example.org/docs) and `[debug]`. Growth was 18% [s1].\n',
            'sources.json': b'[{"source_id":"s1","title":"Annual Report","url":"https://example.org/report"}]',
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (parts_res[p], 'v')):
            self.assertEqual(len(skills.validate_set(res_rev, [{'path': k} for k in parts_res], None)), 2)

        # 3. data-analysis-viz rejects short rows & reports lacking a matching Markdown reconciliation table
        bad_short_row = {
            'quarterly_metrics.csv': b'quarter,revenue_usd,margin_pct\nQ1,1200000\n',
            'revenue_chart.png': b'png-bytes',
            'analysis.md': b'# Findings\n\n|quarter|revenue_usd|margin_pct|\n|---|---|---|\n|Q1|1200000||\n',
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (bad_short_row[p], 'v')):
            with self.assertRaisesRegex(ValueError, 'data-report-mismatch'):
                skills.validate_set(data_rev, [{'path': k} for k in bad_short_row], None)

        bad_no_table = {
            'quarterly_metrics.csv': b'quarter,revenue_usd,margin_pct\nQ1,1200000,42.5\n',
            'revenue_chart.png': b'png-bytes',
            'analysis.md': b'# Findings\n\nNo reconciliation table at all.\n',
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (bad_no_table[p], 'v')):
            with self.assertRaisesRegex(ValueError, 'invalid-report-table'):
                skills.validate_set(data_rev, [{'path': k} for k in bad_no_table], None)

        # 4. ppt-generation accepts custom filename + verifiable custom title box,
        # while rejecting plain small bottom body text masquerading as a slide title
        ppt_rev = skills.package('ppt-generation', '1.0.0')
        slide_custom_titled = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree><p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Title"/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="400000" y="300000"/><a:ext cx="8000000" cy="800000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:rPr sz="2400"/><a:t>Q4 Strategic Roadmap</a:t></a:r></a:p></p:txBody></p:sp>'
            '</p:spTree></p:cSld></p:sld>'
        )
        pptx_bytes = _make_pptx_bytes([slide_custom_titled])
        prev_bytes = b'preview-png-bytes'
        parts_ppt_ok = {'roadmap_q4.pptx': pptx_bytes, 'slide1_preview.png': prev_bytes}
        render_out = {
            'source': hashlib.sha256(pptx_bytes).hexdigest(),
            'pages': 1,
            'preview': hashlib.sha256(prev_bytes).hexdigest(),
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (parts_ppt_ok[p], 'v')):
            res = skills.validate_set(
                ppt_rev,
                [{'path': k} for k in parts_ppt_ok],
                lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(render_out)}}},
            )
            self.assertEqual(len(res), 2)

        body_only_slide = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            '<p:cSld><p:spTree><p:sp><p:nvSpPr><p:cNvPr id="2" name="BodyCopy"/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="400000" y="3000000"/><a:ext cx="6000000" cy="1000000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:rPr sz="1200"/><a:t>Just small bottom body prose</a:t></a:r></a:p></p:txBody>'
            '</p:sp></p:spTree></p:cSld></p:sld>'
        )
        ppt_parts = {
            'deck.pptx': _make_pptx_bytes([body_only_slide]),
            'preview.png': b'\x89PNG\r\n\x1a\n' + b'\x00' * 32,
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (ppt_parts[p], 'v')):
            with patch('veronica.adapters.artifact_scan_boundary.inspect_content') as mock_scan:
                mock_scan.return_value = type('R', (), {'outcome': 'passed'})()
                with self.assertRaisesRegex(ValueError, 'missing-slide-title'):
                    skills.validate_set(ppt_rev, [{'path': k} for k in ppt_parts], lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': '{}'}}})


class TestWave1BSecurityAndGovernanceHardening(unittest.TestCase):
    def test_dual_connection_sqlite_concurrent_erasure_and_quota(self) -> None:
        import sqlite3
        import threading
        from veronica.adapters.tool_result_store import SqliteSharedToolResultStore

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / 'concurrent.sqlite'
            store_a = SqliteSharedToolResultStore(db_path)
            store_b = SqliteSharedToolResultStore(db_path)
            self.addCleanup(store_a.close)
            self.addCleanup(store_b.close)

            # L2: Deterministic barrier-synchronized concurrent writer vs eraser across TWO SQLite connections
            ref_a = store_a.session('acme', 'alice', 's-race')
            barrier = threading.Barrier(2)
            thread_errors: list = []

            def writer(ref, n: int) -> None:
                try:
                    barrier.wait(timeout=5.0)
                    for i in range(n):
                        try:
                            ref.capture({'ok': True, 'stdout': f'payload-{i}-' + ('x' * 5000)})
                        except ValueError as exc:
                            if str(exc) != 'tool-result-unavailable':
                                thread_errors.append(f'writer-unexpected:{exc}')
                except Exception as exc:
                    thread_errors.append(f'writer-exc:{type(exc).__name__}:{exc}')

            def eraser() -> None:
                try:
                    barrier.wait(timeout=5.0)
                    store_b.erase('acme', 's-race')
                except Exception as exc:
                    thread_errors.append(f'eraser-exc:{type(exc).__name__}:{exc}')

            t1 = threading.Thread(target=writer, args=(ref_a, 30))
            t2 = threading.Thread(target=eraser)
            t1.start()
            t2.start()
            t1.join(timeout=10.0)
            t2.join(timeout=10.0)
            self.assertFalse(t1.is_alive() or t2.is_alive())
            self.assertEqual(thread_errors, [])

            # After erasure completes, ZERO physical rows may remain in veronica_tool_results
            chk = sqlite3.connect(str(db_path))
            self.addCleanup(chk.close)
            physical_rows = chk.execute(
                'SELECT COUNT(*) FROM veronica_tool_results WHERE tenant_id = ? AND session_id = ?',
                ('acme', 's-race'),
            ).fetchone()[0]
            self.assertEqual(physical_rows, 0)

            # L2: Deterministic barrier-synchronized quota serialization across two connections
            # Each serialized payload is ~9025 bytes, so exactly 3 fit inside 32768 bytes (27075 <= 32768 < 36100).
            with patch('veronica.adapters.tool_result_store._MAX_SESSION_SPILL_BYTES', 32 * 1024):
                q_a = store_a.session('acme', 'alice', 's-quota')
                q_b = store_b.session('acme', 'alice', 's-quota')
                q_barrier = threading.Barrier(2)
                ok_count = {'n': 0}
                quota_rejects = {'n': 0}
                q_errors: list = []
                q_lock = threading.Lock()

                def quota_writer(ref) -> None:
                    try:
                        q_barrier.wait(timeout=5.0)
                        for _ in range(4):
                            try:
                                ref.capture({'ok': True, 'stdout': 'z' * 9000})
                                with q_lock:
                                    ok_count['n'] += 1
                            except ValueError as exc:
                                if str(exc) == 'tool-result-session-quota':
                                    with q_lock:
                                        quota_rejects['n'] += 1
                                else:
                                    q_errors.append(f'quota-unexpected:{exc}')
                    except Exception as exc:
                        q_errors.append(f'quota-exc:{type(exc).__name__}:{exc}')

                qt1 = threading.Thread(target=quota_writer, args=(q_a,))
                qt2 = threading.Thread(target=quota_writer, args=(q_b,))
                qt1.start()
                qt2.start()
                qt1.join(timeout=10.0)
                qt2.join(timeout=10.0)
                self.assertEqual(q_errors, [])
                total_stored = chk.execute(
                    'SELECT COALESCE(SUM(byte_length), 0) FROM veronica_tool_results WHERE session_id = ?',
                    ('s-quota',),
                ).fetchone()[0]
                self.assertLessEqual(total_stored, 32 * 1024)
                self.assertEqual(ok_count['n'], 3)
                self.assertEqual(quota_rejects['n'], 5)

            # M2: erase() on a closed shared store MUST raise ValueError('tool-result-unavailable')
            store_closed = SqliteSharedToolResultStore(Path(tmp) / 'closed.sqlite')
            store_closed.close()
            with self.assertRaisesRegex(ValueError, 'tool-result-unavailable'):
                store_closed.erase('acme', 's-1')

    def test_redos_rejection_bounded_glob_and_first_line_byte_caps(self) -> None:
        import time
        from veronica.adapters.sandbox_file_worker import MAX_LINE_READ_BYTES, operate
        from veronica.adapters.sandbox_search_worker import _match_glob, operate_search
        from veronica.adapters.tool_result_store import ToolResultStore

        # 1. H1 + M7: Host ToolResultStore uses Thompson NFA linear-time regex:
        #    - Rejects non-regular backrefs/lookarounds & excessive state explosion fail-closed
        #    - Executes classic backtracking bombs `(a+)+b`, `(a|aa)+b`, `((a|aa)+)+b` in < 0.05s!
        #    - Preserves exact `^` / `$` line anchor semantics across long lines (no chunk slicing corruption!)
        #    - Caps cumulative NFA step budget cleanly with truncated=True
        store = ToolResultStore()
        ref = store.session('t', 'p', 's')
        big_line = 'x' + ('a' * 5000) + 'y'
        cap = ref.capture({'ok': True, 'stdout': big_line + '\n' + ('A' * 65536)})
        rid = cap['result_ref']
        for non_regular in (r'(\w+)\1+', '(?=a)b', '(a{32}){32}'):
            with self.assertRaisesRegex(ValueError, 'tool-result-unsafe-regex'):
                ref.read(rid, query=non_regular, regex=True)

        # Classic catastrophic backtracking regexes run in strict O(states * len) linear time!
        t0 = time.monotonic()
        for bomb in ('(a+)+b', '(a|aa)+b', '((a|aa)+)+b', '.*a.*b.*c'):
            res_b = ref.read(rid, query=bomb, regex=True)
            self.assertEqual(res_b['matches'], [])
        self.assertLess(time.monotonic() - t0, 10.0)

        # M7: Line anchor `^y` MUST NOT match interior 'y' of a 5002-char line starting with 'x'!
        anchor_miss = ref.read(rid, query='^y', regex=True, case_sensitive=True)
        self.assertEqual(anchor_miss['matches'], [])
        anchor_hit = ref.read(rid, query='^xa+y$', regex=True, case_sensitive=True)
        self.assertEqual(len(anchor_hit['matches']), 1)

        # Hard step budget stops cleanly with truncated=True
        with patch('veronica.adapters.tool_result_store._MAX_REGEX_STEP_BUDGET', 100):
            budget_hit = ref.read(rid, query='zzzz', regex=True)
            self.assertTrue(budget_hit['truncated'])

        # First line byte cap under 12 KiB on line 2 (65536 chars)
        line_res = ref.read(rid, start_line=2, end_line=5, field='stdout')
        self.assertTrue(line_res['line_truncated'])
        self.assertTrue(line_res['has_more'])
        self.assertFalse(line_res['eof'])
        self.assertLessEqual(len(line_res['content'].encode('utf-8')), 12 * 1024)
        self.assertEqual(line_res['line_total_bytes'], 65536)

        # 2. Sandbox file worker also caps giant single first line under 48 KiB
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / 'workspace'
            ws.mkdir()
            (ws / 'huge_line.txt').write_text('B' * 90000, encoding='utf-8')
            (ws / 'anchored.txt').write_text('x' + ('a' * 4500) + 'y\n', encoding='utf-8')
            r_big = operate(
                {'operation': 'read', 'path': '/mnt/user-data/workspace/huge_line.txt', 'start_line': 1, 'end_line': 5},
                str(root),
            )
            self.assertTrue(r_big['line_truncated'])
            self.assertTrue(r_big['truncated_by_bytes'])
            self.assertTrue(r_big['has_more'])
            self.assertLessEqual(len(r_big['content'].encode('utf-8')), MAX_LINE_READ_BYTES)

            # 3. Sandbox search worker: non-regular rejected, backtracking bomb runs linear-time,
            #    `^y` respects real line start (no interior chunk spoofing), deep ** glob runs in <0.05s
            with self.assertRaisesRegex(ValueError, 'unsafe-regex'):
                operate_search({'operation': 'grep', 'path': '/mnt/user-data/workspace', 'query': r'(\w+)\1+', 'regex': True}, str(root))

            t_grep = time.monotonic()
            g_bomb = operate_search(
                {'operation': 'grep', 'path': '/mnt/user-data/workspace', 'query': '((a|aa)+)+b', 'regex': True, 'glob': 'anchored.txt'},
                str(root),
            )
            self.assertEqual(g_bomb['matches'], [])
            self.assertLess(time.monotonic() - t_grep, 2.0)

            g_anchor = operate_search(
                {'operation': 'grep', 'path': '/mnt/user-data/workspace', 'query': '^y', 'regex': True, 'glob': 'anchored.txt'},
                str(root),
            )
            self.assertEqual(g_anchor['matches'], [])

            deep_path = '/'.join(['a'] * 40) + '/z.py'
            t0 = time.monotonic()
            self.assertFalse(_match_glob(deep_path, 'a/**/a/**/a/**/a/**/a/**/x.py'))
            self.assertTrue(_match_glob(deep_path, 'a/**/a/**/z.py'))
            self.assertLess(time.monotonic() - t0, 0.05)

            # Walk truncation sets truncated=True
            for idx in range(15):
                (ws / f'f_{idx}.txt').write_text('hello', encoding='utf-8')
            with patch('veronica.adapters.sandbox_search_worker.MAX_WALK_ENTRIES', 5):
                g_trunc = operate_search({'operation': 'glob', 'path': '/mnt/user-data/workspace', 'pattern': '*.txt'}, str(root))
                self.assertTrue(g_trunc['truncated'])

    def test_office_verifier_strict_xml_doctype_after_4kb_and_status_honesty(self) -> None:
        from veronica.artifact_verifier import verify_command
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / 'outputs'
            out.mkdir()

            # 1. DOCX with DOCTYPE hidden AFTER byte 4096 MUST be rejected!
            padding = '<!-- ' + ('p' * 5000) + ' -->'
            evil_doc = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                + padding
                + '<!DOCTYPE foo [<!ENTITY xxe "boom">]>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Hello</w:t></w:r></w:p></w:body></w:document>'
            )
            buf = BytesIO()
            with ZipFile(buf, 'w') as zf:
                zf.writestr('word/document.xml', evil_doc.encode('utf-8'))
            (out / 'late_doctype.docx').write_bytes(buf.getvalue())
            r_doc = verify_artifact({'path': '/mnt/user-data/outputs/late_doctype.docx'}, str(root))
            self.assertFalse(r_doc['validation_passed'])
            self.assertEqual(r_doc['verification_status'], 'failed')
            self.assertEqual(r_doc['defects'][0]['code'], 'docx_corrupt_xml')

            # 2. Unsupported binary format must NOT claim validation_passed=True
            (out / 'archive.bin').write_bytes(b'\x00\x01\x02\x03')
            r_bin = verify_artifact({'path': '/mnt/user-data/outputs/archive.bin'}, str(root))
            self.assertFalse(r_bin['validation_passed'])
            self.assertEqual(r_bin['verification_status'], 'unsupported')

            # 3. Missing required checker marks verification_status='skipped' and validation_passed=False
            (out / 'app.js').write_text('const x = 1;\n', encoding='utf-8')
            with patch('veronica.adapters.artifact_verifier_worker.shutil.which', return_value=None):
                r_skip = verify_artifact({'path': '/mnt/user-data/outputs/app.js'}, str(root))
                self.assertFalse(r_skip['validation_passed'])
                self.assertEqual(r_skip['verification_status'], 'skipped')
                self.assertTrue(r_skip['checks_skipped'])

            # 4. Real zlib-compressed verify_command executes cleanly in subprocess under 32 KiB
            (out / 'ok.json').write_text('{"a": 1}\n', encoding='utf-8')
            cmd = verify_command({'path': '/mnt/user-data/outputs/ok.json'})
            self.assertLessEqual(len(cmd.encode('utf-8')), 32 * 1024)
            # Extract and execute the real compressed loader + base64 payload with root overridden for host temp dir
            tokens = shlex.split(cmd)
            self.assertEqual(tokens[:4], ['python3', '-B', '-I', '-c'])
            loader_code = tokens[4].replace(
                "exec(zlib.decompress(base64.b64decode(",
                "src = zlib.decompress(base64.b64decode(",
            )
            self.assertIn('zlib.decompress', tokens[4])
            # Execute real decompressed worker script directly via `-I` (zero PYTHONPATH dependency!)
            run_script = (
                "import base64, sys, zlib\n"
                "ns = {'__name__': '__worker__'}\n"
                "exec(zlib.decompress(base64.b64decode(sys.argv[1])).decode(), ns)\n"
                "import json\n"
                "print(json.dumps(ns['verify_artifact'](json.loads(base64.b64decode(sys.argv[2])), sys.argv[3])))\n"
            )
            z_b64 = tokens[4].split("base64.b64decode('", 1)[1].split("')", 1)[0]
            proc = subprocess.run(
                [sys.executable, '-B', '-I', '-c', run_script, z_b64, tokens[5], str(root)],
                capture_output=True, text=True, check=True,
            )
            parsed = json.loads(proc.stdout)
            self.assertTrue(parsed['validation_passed'])
            self.assertEqual(parsed['verification_status'], 'passed')

            # 5. H4: Auxiliary theme XML containing DOCTYPE MUST be caught BEFORE rendering
            theme_buf = BytesIO()
            with ZipFile(theme_buf, 'w') as zf:
                zf.writestr('ppt/presentation.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<p:sldSz cx="9144000" cy="5143500"/>'
                    '<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst></p:presentation>'
                ))
                zf.writestr('ppt/_rels/presentation.xml.rels', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Target="slides/slide1.xml"/></Relationships>'
                ))
                zf.writestr('ppt/slides/slide1.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Clean</a:t></a:r></a:p></p:txBody></p:sp>'
                    '</p:spTree></p:cSld></p:sld>'
                ))
                zf.writestr('ppt/theme/theme1.xml', '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><t/>')
            (out / 'evil_theme.pptx').write_bytes(theme_buf.getvalue())
            r_theme = verify_artifact({'path': '/mnt/user-data/outputs/evil_theme.pptx', 'render_check': True}, str(root))
            self.assertFalse(r_theme['validation_passed'])
            self.assertEqual(r_theme['defects'][0]['code'], 'pptx_invalid_archive')

            # 6. H5: Duplicate r:id, duplicate rel Id, and non-slide target XML MUST all be rejected!
            dup_buf = BytesIO()
            with ZipFile(dup_buf, 'w') as zf:
                zf.writestr('ppt/presentation.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<p:sldSz cx="9144000" cy="5143500"/>'
                    '<p:sldIdLst>'
                    '<p:sldId id="256" r:id="rId1"/>'
                    '<p:sldId id="257" r:id="rId1"/>'
                    '</p:sldIdLst></p:presentation>'
                ))
                zf.writestr('ppt/_rels/presentation.xml.rels', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/></Relationships>'
                ))
                zf.writestr('ppt/slides/slide1.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                    '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Hello</a:t></a:r></a:p></p:txBody></p:sp>'
                    '</p:spTree></p:cSld></p:sld>'
                ))
            (out / 'dup_slide.pptx').write_bytes(dup_buf.getvalue())
            r_dup = verify_artifact({'path': '/mnt/user-data/outputs/dup_slide.pptx'}, str(root))
            self.assertFalse(r_dup['validation_passed'])
            self.assertEqual(r_dup['defects'][0]['code'], 'pptx_duplicate_slide_ref')

            # Duplicate rel Id in presentation.xml.rels
            dup_rel_buf = BytesIO()
            with ZipFile(dup_rel_buf, 'w') as zf:
                zf.writestr('ppt/presentation.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst></p:presentation>'
                ))
                zf.writestr('ppt/_rels/presentation.xml.rels', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/>'
                    '</Relationships>'
                ))
                zf.writestr('ppt/slides/slide1.xml', '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody><a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:r><a:t>A</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
                zf.writestr('ppt/slides/slide2.xml', '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody><a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:r><a:t>B</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
            (out / 'dup_rel.pptx').write_bytes(dup_rel_buf.getvalue())
            r_duprel = verify_artifact({'path': '/mnt/user-data/outputs/dup_rel.pptx'}, str(root))
            self.assertFalse(r_duprel['validation_passed'])
            self.assertEqual(r_duprel['defects'][0]['code'], 'pptx_duplicate_rel_id')

            # Duplicate rel Id even when the 2nd entry omits Target MUST still fail as duplicate_rel_id
            dup_rel_notgt_buf = BytesIO()
            with ZipFile(dup_rel_notgt_buf, 'w') as zf:
                zf.writestr('ppt/presentation.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst></p:presentation>'
                ))
                zf.writestr('ppt/_rels/presentation.xml.rels', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/>'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"/>'
                    '</Relationships>'
                ))
                zf.writestr('ppt/slides/slide1.xml', '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody><a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:r><a:t>A</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
            (out / 'dup_rel_notgt.pptx').write_bytes(dup_rel_notgt_buf.getvalue())
            r_duprel2 = verify_artifact({'path': '/mnt/user-data/outputs/dup_rel_notgt.pptx'}, str(root))
            self.assertFalse(r_duprel2['validation_passed'])
            self.assertEqual(r_duprel2['defects'][0]['code'], 'pptx_duplicate_rel_id')

            # Slide ref pointing to theme XML instead of <p:sld>
            theme_tgt_buf = BytesIO()
            with ZipFile(theme_tgt_buf, 'w') as zf:
                zf.writestr('ppt/presentation.xml', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst></p:presentation>'
                ))
                zf.writestr('ppt/_rels/presentation.xml.rels', (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="theme/theme1.xml"/>'
                    '</Relationships>'
                ))
                zf.writestr('ppt/theme/theme1.xml', '<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:t>FakeText</a:t></a:theme>')
            (out / 'theme_as_slide.pptx').write_bytes(theme_tgt_buf.getvalue())
            r_themetgt = verify_artifact({'path': '/mnt/user-data/outputs/theme_as_slide.pptx'}, str(root))
            self.assertFalse(r_themetgt['validation_passed'])
            self.assertEqual(r_themetgt['defects'][0]['code'], 'pptx_invalid_slide_target')

            # 7. M5: XLSX > 128 sheets INCLUDING non-standard custom filename (`summary.xml`) MUST be counted & skipped!
            many_buf = BytesIO()
            with ZipFile(many_buf, 'w') as zf:
                sh_nodes = []
                rel_nodes = []
                for si in range(1, 129):
                    sh_nodes.append(f'<sheet name="S{si}" sheetId="{si}" r:id="rId{si}"/>')
                    rel_nodes.append(f'<Relationship Id="rId{si}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{si}.xml"/>')
                    zf.writestr(
                        f'xl/worksheets/sheet{si}.xml',
                        '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1"><v>1</v></c></row></sheetData></worksheet>',
                    )
                sh_nodes.append('<sheet name="Summary" sheetId="129" r:id="rId129"/>')
                rel_nodes.append('<Relationship Id="rId129" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/summary.xml"/>')
                zf.writestr(
                    'xl/worksheets/summary.xml',
                    '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1"><v>2</v></c></row></sheetData></worksheet>',
                )
                zf.writestr(
                    'xl/workbook.xml',
                    f'<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{"".join(sh_nodes)}</sheets></workbook>',
                )
                zf.writestr(
                    'xl/_rels/workbook.xml.rels',
                    f'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(rel_nodes)}</Relationships>',
                )
            (out / 'many_sheets.xlsx').write_bytes(many_buf.getvalue())
            r_many = verify_artifact({'path': '/mnt/user-data/outputs/many_sheets.xlsx'}, str(root))
            self.assertFalse(r_many['validation_passed'])
            self.assertEqual(r_many['verification_status'], 'skipped')
            self.assertEqual(r_many['metrics']['sheet_count'], 129)
            self.assertTrue(r_many['checks_skipped'])

            # M5 edge case: 128 worksheets + 1 chartsheet = 129 total sheets -> MUST also be skipped!
            chart_many_buf = BytesIO()
            with ZipFile(chart_many_buf, 'w') as zf:
                sh_c = []
                rel_c = []
                for si in range(1, 129):
                    sh_c.append(f'<sheet name="S{si}" sheetId="{si}" r:id="rId{si}"/>')
                    rel_c.append(f'<Relationship Id="rId{si}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{si}.xml"/>')
                    zf.writestr(f'xl/worksheets/sheet{si}.xml', '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1"><v>1</v></c></row></sheetData></worksheet>')
                sh_c.append('<sheet name="Chart1" sheetId="129" r:id="rId129"/>')
                rel_c.append('<Relationship Id="rId129" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chartsheet" Target="chartsheets/sheet129.xml"/>')
                zf.writestr('xl/chartsheets/sheet129.xml', '<?xml version="1.0"?><chartsheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>')
                zf.writestr('xl/workbook.xml', f'<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{"".join(sh_c)}</sheets></workbook>')
                zf.writestr('xl/_rels/workbook.xml.rels', f'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(rel_c)}</Relationships>')
            (out / 'many_with_chart.xlsx').write_bytes(chart_many_buf.getvalue())
            r_chartmany = verify_artifact({'path': '/mnt/user-data/outputs/many_with_chart.xlsx'}, str(root))
            self.assertFalse(r_chartmany['validation_passed'])
            self.assertEqual(r_chartmany['verification_status'], 'skipped')
            self.assertEqual(r_chartmany['metrics']['sheet_count'], 129)

            # 8. H3: execute_verify_artifact rejects malformed credentials missing verification_status or valid sha256
            from veronica.artifact_verifier import execute_verify_artifact
            with self.assertRaisesRegex(ValueError, 'sandbox-verify-invalid-result'):
                execute_verify_artifact(
                    {'path': '/mnt/user-data/outputs/ok.json'},
                    lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps({
                        'ok': True, 'path': '/mnt/user-data/outputs/ok.json', 'sha256': 'not-a-sha',
                        'validation_passed': True, 'blocking_defect_count': 0,
                    })}}},
                )

    def test_completion_gate_rejects_stale_verification_and_unverified_skill_deliverables(self) -> None:
        from veronica.agent_tool_loop import evaluate_completion_gate

        sha_a = 'a' * 64
        sha_b = 'b' * 64
        # Case 1: Verify passed (sha_a) -> modified via sandbox_write_file (sha_b) -> MUST be partial (`stale_verification_evidence`)
        entries_stale_write = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/a.py'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/a.py', 'sha256': sha_a,
                'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0,
            })},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'sandbox_write_file', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/a.py'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/a.py', 'sha256': sha_b,
            })},
            {'role': 'assistant', 'content': 'Done.', 'tool_calls': []},
        ]
        g1 = evaluate_completion_gate(entries_stale_write, None, asked_clarification=False, waiting_clarification=False, turn_status='completed')
        self.assertEqual(g1['task_outcome'], 'partial')
        self.assertIn('stale_verification_evidence', g1['unmet_reasons'])

        # Case 2: Verify passed (sha_a) -> modified via script -> present_files delivers sha_b -> MUST be partial
        entries_stale_pub = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/deck.pptx'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': sha_a,
                'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0,
            })},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'present_files', 'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/deck.pptx'}]})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'files': [{'filename': 'deck.pptx', 'status': 'available', 'sha256': sha_b}],
            })},
            {'role': 'assistant', 'content': 'Published.', 'tool_calls': []},
        ]
        g2 = evaluate_completion_gate(entries_stale_pub, None, asked_clarification=False, waiting_clarification=False, turn_status='completed')
        self.assertEqual(g2['task_outcome'], 'partial')
        self.assertIn('stale_verification_evidence', g2['unmet_reasons'])

        # Case 3: Mandatory skill activated -> published without calling sandbox_verify_artifact -> MUST be partial
        entries_unverified_skill = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c1', 'name': 'activate_skill', 'arguments_json': json.dumps({'name': 'ppt-generation', 'version': '1.0.0'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({'ok': True, 'name': 'ppt-generation'})},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'present_files', 'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/deck.pptx'}]})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'files': [{'filename': 'deck.pptx', 'status': 'available', 'sha256': sha_a}],
            })},
            {'role': 'assistant', 'content': 'Published.', 'tool_calls': []},
        ]
        g3 = evaluate_completion_gate(entries_unverified_skill, None, asked_clarification=False, waiting_clarification=False, turn_status='completed')
        self.assertEqual(g3['task_outcome'], 'partial')
        self.assertIn('unverified_skill_deliverable', g3['unmet_reasons'])

        # Case 4 (H2): Cross-turn bound skill (no activate_skill in current turn!) + unverified publish -> MUST be partial
        entries_cross_turn = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'present_files', 'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/deck.pptx'}]})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'files': [{'filename': 'deck.pptx', 'status': 'available', 'sha256': sha_a}],
            })},
            {'role': 'assistant', 'content': 'Published.', 'tool_calls': []},
        ]
        g4 = evaluate_completion_gate(
            entries_cross_turn, None, asked_clarification=False, waiting_clarification=False,
            turn_status='completed', bound_skills=(('ppt-generation', '1.0.0', 'rev1'),),
        )
        self.assertEqual(g4['task_outcome'], 'partial')
        self.assertIn('unverified_skill_deliverable', g4['unmet_reasons'])

        # Case 5 (H3): Missing `verification_status` or missing published `sha256` MUST fail closed!
        entries_missing_vs = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/deck.pptx'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': sha_a,
                'validation_passed': True, 'blocking_defect_count': 0,
            })},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'present_files', 'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/deck.pptx'}]})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'files': [{'filename': 'deck.pptx', 'status': 'available', 'sha256': sha_a}],
            })},
            {'role': 'assistant', 'content': 'Published.', 'tool_calls': []},
        ]
        g5 = evaluate_completion_gate(
            entries_missing_vs, None, asked_clarification=False, waiting_clarification=False,
            turn_status='completed', bound_skills=('ppt-generation',),
        )
        self.assertEqual(g5['task_outcome'], 'partial')
        self.assertIn('unverified_skill_deliverable', g5['unmet_reasons'])

        entries_missing_pub_sha = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/deck.pptx'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': sha_a,
                'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0,
            })},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'present_files', 'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/deck.pptx'}]})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'files': [{'filename': 'deck.pptx', 'status': 'available'}],
            })},
            {'role': 'assistant', 'content': 'Published.', 'tool_calls': []},
        ]
        g6 = evaluate_completion_gate(
            entries_missing_pub_sha, None, asked_clarification=False, waiting_clarification=False,
            turn_status='completed', bound_skills=('ppt-generation',),
        )
        self.assertEqual(g6['task_outcome'], 'partial')
        self.assertIn('unverified_skill_deliverable', g6['unmet_reasons'])

        # H3 strict raw-type credential checks: int SHA, whitespace-padded SHA, and `" PASSED "` MUST fail closed!
        num_sha = '1' * 64
        v_ok = {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': num_sha, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0}
        base_ver_entries = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/deck.pptx'})}]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps(v_ok)},
            {'role': 'assistant', 'content': 'Done.', 'tool_calls': []},
        ]
        for bad_sha in (int(num_sha), ' ' + num_sha, num_sha.upper() + ' ', None):
            g_bad = evaluate_completion_gate(
                base_ver_entries, None, asked_clarification=False, waiting_clarification=False,
                turn_status='completed', bound_skills=('ppt-generation',),
                harvested_items=[{'path': '/mnt/user-data/outputs/deck.pptx', 'status': 'available', 'sha256': bad_sha}],
            )
            self.assertEqual(g_bad['task_outcome'], 'partial')
            self.assertIn('unverified_skill_deliverable', g_bad['unmet_reasons'])

        v_padded_status = dict(v_ok, verification_status=' PASSED ')
        g_pad = evaluate_completion_gate(
            [
                {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/deck.pptx'})}]},
                {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps(v_padded_status)},
                {'role': 'assistant', 'content': 'Done.', 'tool_calls': []},
            ],
            None, asked_clarification=False, waiting_clarification=False,
            turn_status='completed', bound_skills=('ppt-generation',),
            harvested_items=[{'path': '/mnt/user-data/outputs/deck.pptx', 'status': 'available', 'sha256': num_sha}],
        )
        self.assertEqual(g_pad['task_outcome'], 'partial')
        self.assertIn('unverified_skill_deliverable', g_pad['unmet_reasons'])

        # H3 edge case: successful write/replace returning non-canonical/missing sha256 MUST still invalidate prior verification!
        for wtool in ('sandbox_write_file', 'sandbox_str_replace'):
            for weird_sha in (' ' + sha_b, sha_b.upper(), None, int('1' * 64)):
                g_w = evaluate_completion_gate(
                    [
                        {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c1', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/a.py'})}]},
                        {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({'ok': True, 'path': '/mnt/user-data/outputs/a.py', 'sha256': sha_a, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0})},
                        {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c2', 'name': wtool, 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/a.py'})}]},
                        {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({'ok': True, 'path': '/mnt/user-data/outputs/a.py', 'sha256': weird_sha})},
                        {'role': 'assistant', 'content': 'Done.', 'tool_calls': []},
                    ],
                    None, asked_clarification=False, waiting_clarification=False, turn_status='completed',
                )
                self.assertEqual(g_w['task_outcome'], 'partial')
                self.assertIn('stale_verification_evidence', g_w['unmet_reasons'])

        # Case 6 (M3): Write A -> script produces B -> verify B (passed) -> publish B -> MUST be `completed` (not falsely stale!)
        entries_seq_ok = [
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c1', 'name': 'sandbox_write_file', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/report.md'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/report.md', 'sha256': sha_a,
            })},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c2', 'name': 'sandbox_verify_artifact', 'arguments_json': json.dumps({'path': '/mnt/user-data/outputs/report.md'})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c2', 'content': json.dumps({
                'ok': True, 'path': '/mnt/user-data/outputs/report.md', 'sha256': sha_b,
                'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0,
            })},
            {'role': 'assistant', 'content': '', 'tool_calls': [
                {'call_id': 'c3', 'name': 'present_files', 'arguments_json': json.dumps({'files': [{'path': '/mnt/user-data/outputs/report.md'}]})},
            ]},
            {'role': 'tool', 'tool_call_id': 'c3', 'content': json.dumps({
                'ok': True, 'files': [{'filename': 'report.md', 'status': 'available', 'sha256': sha_b}],
            })},
            {'role': 'assistant', 'content': 'Done.', 'tool_calls': []},
        ]
        g7 = evaluate_completion_gate(
            entries_seq_ok, None, asked_clarification=False, waiting_clarification=False,
            turn_status='completed', bound_skills=('deep-research',),
        )
        self.assertEqual(g7['task_outcome'], 'completed')
        self.assertTrue(g7['passed'])

    def test_tool_execution_guard_empty_grep_stagnates_and_runtime_erasure_outbox(self) -> None:
        from veronica.tool_execution_guard import ToolExecutionGuard

        guard = ToolExecutionGuard()
        # 12 empty grep queries with different strings must NOT keep resetting stagnation!
        decisions = []
        for i in range(12):
            decisions.append(
                guard.after_result(
                    'sandbox_grep',
                    {'path': '/mnt/user-data/workspace', 'query': f'nonexistent_{i}'},
                    {'ok': True, 'root': '/mnt/user-data/workspace', 'query': f'nonexistent_{i}', 'matches': [], 'total_matches': 0},
                )
            )
        self.assertGreaterEqual(guard._stagnant, 11)
        self.assertLessEqual(len(guard._progress), 1)
        self.assertTrue(any(d.action in ('warning', 'blocked') for d in decisions))

        # Runtime PG erasure failure must NOT mark cleanup outbox completed and must surface failure honestly
        with tempfile.TemporaryDirectory() as tmp:
            rt = MultiTenantPlatformRuntime(Path(tmp) / 'rt')
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-del', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 10000, 'max_tokens_per_call': 1024,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-del', 'grant_id': 'g-del'})

            completed_calls: list = []
            pending_calls: list = []
            with patch.object(rt, '_erase_session_tool_results', return_value='pg_erase_failed:RuntimeError'):
                with patch.object(rt, '_mark_session_cleanup_outbox_completed', side_effect=lambda *a, **kw: completed_calls.append(a)):
                    with patch.object(rt, '_mark_session_cleanup_outbox_pending', side_effect=lambda *a, **kw: pending_calls.append((a, kw))):
                        del_res = rt.delete_agent_session('acme', 'alice', 'acme', 's-del')
            self.assertEqual(del_res['tool_result_erasure'], 'pg_erase_failed:RuntimeError')
            self.assertEqual(completed_calls, [])
            self.assertEqual(len(pending_calls), 1)
            # And teardown override used by outbox maintenance worker also refuses to report clean teardown on erasure error
            with patch.object(rt, '_erase_session_tool_results', return_value='pg_init_failed'):
                td_status = rt._teardown_session_sandbox_best_effort('acme', 's-del')
            self.assertEqual(td_status, 'tool_result_erasure_failed:pg_init_failed')

            # M1: Even if base-class teardown throws on local erase, PG erasure still runs and outbox stays pending!
            erasure_called = {'n': 0}
            pending_calls2: list = []
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-del2', 'grant_id': 'g-del'})
            with patch('veronica.sandbox_service.SandboxServiceMixin._teardown_session_sandbox_with_handoff', side_effect=RuntimeError('local-disk-err')):
                with patch.object(rt, '_erase_session_tool_results', side_effect=lambda *a: (erasure_called.__setitem__('n', erasure_called['n'] + 1) or 'erased')):
                    with patch.object(rt, '_mark_session_cleanup_outbox_pending', side_effect=lambda *a, **kw: pending_calls2.append((a, kw))):
                        del2 = rt.delete_agent_session('acme', 'alice', 'acme', 's-del2')
            self.assertEqual(erasure_called['n'], 1)
            self.assertEqual(del2['sandbox_teardown'], 'sandbox_teardown_failed:RuntimeError')
            self.assertEqual(len(pending_calls2), 1)

        # M4: 15,000-byte and 16,200-byte ASCII writes transparently chunk below 32 KiB command budget!
        from veronica.adapters.sandbox_file_ops import execute_file_op
        from veronica.adapters.sandbox_file_worker import operate
        with tempfile.TemporaryDirectory() as tmp:
            sb_root = Path(tmp)
            (sb_root / 'workspace').mkdir()
            recorded_cmds: list = []

            def _exec_real_cmd(*, command: str, **kw):
                recorded_cmds.append(len(command.encode('utf-8')))
                toks = shlex.split(command)
                req_d = json.loads(base64.b64decode(toks[-1]))
                return {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req_d, str(sb_root))), 'stderr': ''}}}

            class _MemLedger:
                def claim_tool_call_execution(self, **kw):
                    return {'claimed': True}
                def complete_tool_call_execution(self, **kw):
                    return None

            disp = build_autonomous_tool_dispatcher(
                sandbox_ops={'file_op': lambda *, req, call_id: execute_file_op(req, _exec_real_cmd, ledger=_MemLedger(), session=('t', 's'), call_id=call_id)},
                on_plan_update=dict,
                fallback_executor=lambda n, a: {'ok': False},
                enable_sandbox=True,
            )
            for size in (15000, 16200):
                payload_txt = 'A' * size
                wres = disp('sandbox_write_file', {'path': f'/mnt/user-data/workspace/w_{size}.txt', 'content': payload_txt}, tool_call_id=f'cid-{size}')
                self.assertTrue(wres['ok'])
                self.assertEqual((sb_root / 'workspace' / f'w_{size}.txt').read_text(), payload_txt)
            self.assertTrue(all(clen <= 32 * 1024 for clen in recorded_cmds))

        # M6 + L1: data-analysis-viz rejects NaN% after normalization AND accepts multi-table reports where 2nd table matches!
        data_rev = skills.package('data-analysis-viz', '1.0.0')
        nan_pct_parts = {
            'metrics.csv': b'region,rev,growth\nUS,100,NaN%\n',
            'chart.png': b'png',
            'report.md': b'|region|rev|growth|\n|---|---|---|\n|US|100|NaN%|\n',
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (nan_pct_parts[p], 'v')):
            with self.assertRaisesRegex(ValueError, 'invalid-number'):
                skills.validate_set(data_rev, [{'path': k} for k in nan_pct_parts], None)

        multi_tbl_parts = {
            'metrics.csv': b'region,rev\nUS,100\nEU,200\n',
            'chart.png': b'png',
            'report.md': (
                b'# Summary\n\n|region|rev|\n|---|---|\n|Total|300|\n\n'
                b'## Detail\n\n|region|rev|\n|---|---|\n|US|100|\n|EU|200|\n'
            ),
        }
        with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (multi_tbl_parts[p], 'v')):
            self.assertEqual(len(skills.validate_set(data_rev, [{'path': k} for k in multi_tbl_parts], None)), 3)

    def test_live_acceptance_fixes_raw_exec_undeclared_tool_recovery_and_html_verifier(self) -> None:
        from veronica.adapters.artifact_verifier_worker import verify_artifact
        from veronica.adapters.llm_provider_boundary import (
            LlmCompletionRequest,
            LlmCompletionResponse,
            LlmMessage,
            LlmStreamEvent,
            LlmToolCall,
            LlmToolDefinition,
            LlmUsageRecord,
        )
        from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
        from veronica.agent_tool_loop import _MAX_UNDECLARED_TOOL_RECOVERIES_PER_TURN
        from veronica.tenant_runtime import MultiTenantPlatformRuntime
        from tools.eval_harness.run_wave1a_eval import (
            _semantic_check_dashboard_html,
            _semantic_check_swe_calculator,
        )

        _d1 = 'sha256:' + ('a' * 64)
        _d2 = 'sha256:' + ('b' * 64)

        # 1. sandbox_verify_artifact inside MultiTenantPlatformRuntime routes via raw_exec (NO TMPDIR shell wrapper)
        observed_cmds: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb_root = root / 'sb'
            (sb_root / 'outputs').mkdir(parents=True)
            (sb_root / 'outputs' / 'ok.py').write_text('def f(x: int) -> int:\n    return x + 1\n', encoding='utf-8')
            sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

            def _mock_exec(ws_id: str, command: str, **kw):
                observed_cmds.append(command)
                toks = shlex.split(command)
                self.assertEqual(toks[0], 'python3')
                self.assertEqual(toks[1], '-B')
                self.assertEqual(toks[2], '-I')
                req = json.loads(base64.b64decode(toks[-1]))
                out = verify_artifact(req, sb_root)
                return {'result': {'exit_code': 0, 'stdout': json.dumps(out), 'stderr': ''}}

            sb.exec_in_workspace = _mock_exec  # type: ignore[method-assign]
            sb.list_capabilities = lambda: [{'id': 'coding', 'status': 'ready'}]  # type: ignore[method-assign]

            class _VerifyLlm:
                def __init__(self) -> None:
                    self.step = 0

                def complete(self, req: LlmCompletionRequest, **kw) -> LlmCompletionResponse:
                    self.step += 1
                    u = LlmUsageRecord(prompt_tokens=20, completion_tokens=15, total_tokens=35, provider_id='mock', model=req.model)
                    if self.step == 1:
                        return LlmCompletionResponse(
                            content='',
                            model=req.model,
                            provider_id='mock',
                            response_digest=_d1,
                            finish_reason='tool_calls',
                            usage=u,
                            tool_calls=(
                                LlmToolCall(
                                    call_id='tc-verify-1',
                                    name='sandbox_verify_artifact',
                                    arguments_json='{"path":"/mnt/user-data/outputs/ok.py"}',
                                ),
                            ),
                        )
                    return LlmCompletionResponse(
                        content='Verified clean.',
                        model=req.model,
                        provider_id='mock',
                        response_digest=_d2,
                        finish_reason='stop',
                        usage=u,
                    )

            rt = MultiTenantPlatformRuntime(root / 'rt', llm_provider=_VerifyLlm(), sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-v', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 1024,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-v', 'grant_id': 'g-v'})
            res = rt.execute_agent_session_turn('acme', 'alice', 'acme', 's-v', {
                'work_order_id': 'wo-v',
                'model': 'm',
                'message': 'verify ok.py',
                'enable_sandbox_tools': True,
                'enable_planner': False,
                'allowed_tools': ['sandbox_verify_artifact'],
                'max_steps': 4,
                'max_tokens': 256,
            })
            self.assertEqual(res['task_outcome'], 'completed')
            self.assertEqual(len(observed_cmds), 1)
            self.assertTrue(observed_cmds[0].startswith('python3 -B -I -c '))
            self.assertNotIn('TMPDIR', observed_cmds[0])

        # 2. Undeclared hallucinated tool recovery (sync + stream) NEVER invokes tool_executor,
        #    while declared-but-disallowed tools & cap overflow remain strictly fail-closed PermissionError!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dispatched: list[str] = []

            class _RecoverableLlm:
                def __init__(self, mode: str) -> None:
                    self.mode = mode
                    self.step = 0

                def complete(self, req: LlmCompletionRequest, **kw) -> LlmCompletionResponse:
                    self.step += 1
                    u = LlmUsageRecord(prompt_tokens=20, completion_tokens=15, total_tokens=35, provider_id='mock', model=req.model)
                    if self.mode == 'recover':
                        if self.step == 1:
                            return LlmCompletionResponse(
                                content='',
                                model=req.model,
                                provider_id='mock',
                                response_digest=_d1,
                                finish_reason='tool_calls',
                                usage=u,
                                tool_calls=(LlmToolCall(call_id='tc-bad', name='sandbox_update_plan', arguments_json='{}'),),
                            )
                        if self.step == 2:
                            last_tool_msg = [m for m in req.messages if m.role == 'tool'][-1].content
                            parsed_err = json.loads(last_tool_msg)
                            if parsed_err.get('error') != 'tool-not-available' or 'update_plan' not in parsed_err.get('available_tools', []):
                                raise AssertionError(f'unexpected recovery payload: {parsed_err}')
                            return LlmCompletionResponse(
                                content='',
                                model=req.model,
                                provider_id='mock',
                                response_digest=_d1,
                                finish_reason='tool_calls',
                                usage=u,
                                tool_calls=(LlmToolCall(call_id='tc-good', name='update_plan', arguments_json='{"goal":"done","steps":[{"title":"Step 1","status":"done"}]}'),),
                            )
                        return LlmCompletionResponse(
                            content='Recovered cleanly.',
                            model=req.model,
                            provider_id='mock',
                            response_digest=_d1,
                            finish_reason='stop',
                            usage=u,
                        )
                    if self.mode == 'declared_denied':
                        return LlmCompletionResponse(
                            content='',
                            model=req.model,
                            provider_id='mock',
                            response_digest=_d1,
                            finish_reason='tool_calls',
                            usage=u,
                            tool_calls=(LlmToolCall(call_id='tc-deny', name='danger_tool', arguments_json='{}'),),
                        )
                    # cap_exceeded: keep hallucinating distinct undeclared tool names
                    return LlmCompletionResponse(
                        content='',
                        model=req.model,
                        provider_id='mock',
                        response_digest=_d1,
                        finish_reason='tool_calls',
                        usage=u,
                        tool_calls=(LlmToolCall(call_id=f'tc-cap-{self.step}', name=f'ghost_tool_{self.step}', arguments_json='{}'),),
                    )

                def stream_complete(self, req: LlmCompletionRequest, **kw):
                    resp = self.complete(req, **kw)
                    if resp.tool_calls:
                        tc = resp.tool_calls[0]
                        yield LlmStreamEvent(event_type='tool_call_delta', tool_call_index=0, tool_call_id=tc.call_id, tool_name=tc.name, tool_arguments_delta=tc.arguments_json)
                    elif resp.content:
                        yield LlmStreamEvent(event_type='text_delta', text=resp.content)
                    yield LlmStreamEvent(event_type='done', finish_reason=resp.finish_reason, usage=resp.usage)

            from veronica.governed_agent_runner import GovernedAgentLlmRunner

            t_plan = LlmToolDefinition(name='update_plan', description='plan', parameters_json='{"type":"object","properties":{"goal":{"type":"string"}}}')
            t_danger = LlmToolDefinition(name='danger_tool', description='danger', parameters_json='{"type":"object","properties":{}}')

            # 2a. Sync recovery
            runner = GovernedAgentLlmRunner(root / 'sync_rec', 't1', _RecoverableLlm('recover'))
            self.addCleanup(runner.close)
            runner.issue_grant(grant_id='g1', principal_id='p1', allowed_models=['m'], budget_token_limit=50000, max_tokens_per_call=512)
            out_sync = runner.execute_tool_loop(
                caller_tenant_id='t1', caller_principal_id='p1', grant_id='g1', work_order_id='wo-1',
                model='m', messages=(LlmMessage(role='user', content='hi'),),
                tools=(t_plan,), tool_executor=lambda n, a: (dispatched.append(n) or {'ok': True}),
                max_steps=6, max_tokens=256,
            )
            self.assertEqual(out_sync['status'], 'completed')
            self.assertEqual(dispatched, ['update_plan'])
            self.assertEqual(out_sync['tool_invocations'][0]['result']['error'], 'tool-not-available')
            self.assertIn('update_plan', out_sync['tool_invocations'][0]['result']['hint'])

            # 2b. Declared tool forbidden by allowed_tools STILL raises PermissionError fail-closed
            runner_deny = GovernedAgentLlmRunner(root / 'sync_deny', 't1', _RecoverableLlm('declared_denied'))
            self.addCleanup(runner_deny.close)
            runner_deny.issue_grant(grant_id='g1', principal_id='p1', allowed_models=['m'], budget_token_limit=50000, max_tokens_per_call=512)
            dispatched.clear()
            with self.assertRaisesRegex(PermissionError, 'agent-tool-not-allowed:danger_tool'):
                runner_deny.execute_tool_loop(
                    caller_tenant_id='t1', caller_principal_id='p1', grant_id='g1', work_order_id='wo-2',
                    model='m', messages=(LlmMessage(role='user', content='hi'),),
                    tools=(t_plan, t_danger), tool_executor=lambda n, a: (dispatched.append(n) or {'ok': True}),
                    allowed_tools=['update_plan'], max_steps=6, max_tokens=256,
                )
            self.assertEqual(dispatched, [])

            # 2c. Exceeding _MAX_UNDECLARED_TOOL_RECOVERIES_PER_TURN raises PermissionError fail-closed
            runner_cap = GovernedAgentLlmRunner(root / 'sync_cap', 't1', _RecoverableLlm('cap_exceeded'))
            self.addCleanup(runner_cap.close)
            runner_cap.issue_grant(grant_id='g1', principal_id='p1', allowed_models=['m'], budget_token_limit=50000, max_tokens_per_call=512)
            with self.assertRaisesRegex(PermissionError, f'agent-tool-not-allowed:ghost_tool_{_MAX_UNDECLARED_TOOL_RECOVERIES_PER_TURN + 1}'):
                runner_cap.execute_tool_loop(
                    caller_tenant_id='t1', caller_principal_id='p1', grant_id='g1', work_order_id='wo-3',
                    model='m', messages=(LlmMessage(role='user', content='hi'),),
                    tools=(t_plan,), tool_executor=lambda n, a: (dispatched.append(n) or {'ok': True}),
                    max_steps=10, max_tokens=256,
                )
            self.assertEqual(dispatched, [])

            # 2d. Streaming parity: undeclared tool recovers cleanly with ok=False tool_result event
            rt_s = MultiTenantPlatformRuntime(root / 'rt_stream', llm_provider=_RecoverableLlm('recover'))
            self.addCleanup(rt_s.close)
            rt_s.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'gs', 'principal_id': 'alice',
                'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 512,
            })
            rt_s.create_agent_session('acme', 'alice', 'acme', {'session_id': 'ss', 'grant_id': 'gs'})
            first_chunk, rest_iter = rt_s.open_agent_session_turn_stream('acme', 'alice', 'acme', 'ss', {
                'work_order_id': 'wo-s1',
                'model': 'm',
                'message': 'plan and recover',
                'enable_sandbox_tools': False,
                'enable_planner': True,
                'max_steps': 6,
                'max_tokens': 256,
            })
            raw_chunks = (first_chunk + b''.join(rest_iter)).decode('utf-8')
            sse_events: list[tuple[str, dict]] = []
            for block in raw_chunks.split('\n\n'):
                ev_name = ''
                data_lines: list[str] = []
                for ln in block.splitlines():
                    if ln.startswith('event:'):
                        ev_name = ln.split(':', 1)[1].strip()
                    elif ln.startswith('data:'):
                        data_lines.append(ln.split(':', 1)[1].strip())
                if ev_name and data_lines and data_lines[0] != '[DONE]':
                    parsed_ev = json.loads('\n'.join(data_lines))
                    sse_events.append((ev_name, parsed_ev.get('payload', parsed_ev)))
            tr_events = [p for n, p in sse_events if n == 'tool_result']
            self.assertEqual(len(tr_events), 2)
            self.assertFalse(tr_events[0]['ok'])
            self.assertEqual(tr_events[0]['output']['error'], 'tool-not-available')
            self.assertTrue(tr_events[1]['ok'])
            end_evs = [p for n, p in sse_events if n == 'agent_end']
            self.assertEqual(len(end_evs), 1)
            self.assertEqual(end_evs[0]['status'], 'completed')

        # 3. HTML inline JS verifier: broken node shim degrades cleanly to checks_skipped,
        #    and real JS syntax error maps back to exact HTML line number!
        with tempfile.TemporaryDirectory() as tmp:
            sb_root = Path(tmp)
            (sb_root / 'outputs').mkdir()
            valid_html = (
                '<!doctype html><html><head><title>Dash</title></head>\n'
                '<body><h1>OK</h1>\n'
                '<script>\n'
                'const x = 1;\n'
                'const y = x + 2;\n'
                '</script></body></html>\n'
            )
            (sb_root / 'outputs' / 'valid.html').write_text(valid_html, encoding='utf-8')
            broken_shim_proc = type('P', (), {'returncode': 1, 'stdout': '', 'stderr': 'mise ERROR No version is set for shim: node'})()
            with patch('shutil.which', return_value='/fake/mise/shims/node'), patch('subprocess.run', return_value=broken_shim_proc):
                v_shim = verify_artifact({'operation': 'verify_artifact', 'path': '/mnt/user-data/outputs/valid.html'}, sb_root)
            self.assertEqual(v_shim['verification_status'], 'skipped')
            self.assertFalse(v_shim['validation_passed'])
            self.assertEqual(v_shim['defect_count'], 0)
            self.assertIn('html_inline_js_syntax:missing_node', v_shim['checks_skipped'])

            bad_html = (
                '<!doctype html><html><head><title>Dash</title></head>\n'
                '<body><h1>Bad</h1>\n'
                '<script>\n'
                'const a = 1;\n'
                'function f(v){return (v>0?"+"":"")+v}\n'
                '</script></body></html>\n'
            )
            (sb_root / 'outputs' / 'bad.html').write_text(bad_html, encoding='utf-8')
            ok_ver = type('P', (), {'returncode': 0, 'stdout': 'v22.0.0\n', 'stderr': ''})()
            syn_err = type('P', (), {'returncode': 1, 'stdout': '', 'stderr': 'inline_1.js:2\nSyntaxError: Unexpected string'})()
            with patch('shutil.which', return_value='node'), patch('subprocess.run', side_effect=[ok_ver, syn_err]):
                v_bad = verify_artifact({'operation': 'verify_artifact', 'path': '/mnt/user-data/outputs/bad.html'}, sb_root)
            self.assertFalse(v_bad['validation_passed'])
            self.assertEqual(v_bad['defects'][0]['code'], 'html_inline_js_syntax_error')
            self.assertIn('HTML line 5', v_bad['defects'][0]['location'])

            # 4. Eval semantic validators: allow PEP 563 future annotations (reject os import)
            #    and allow clean SVG createElementNS helper wrappers (reject fake string-only code)!
            py_future = sb_root / 'outputs' / 'calc_future.py'
            py_future.write_text(
                'from __future__ import annotations\n\ndef net_margin(revenue: float, cost: float) -> float:\n'
                '    if revenue <= 0:\n        return 0.0\n    return round((revenue - cost) / revenue, 4)\n',
                encoding='utf-8',
            )
            ok_f, note_f = _semantic_check_swe_calculator(py_future)
            self.assertTrue(ok_f, note_f)

            py_evil = sb_root / 'outputs' / 'calc_evil.py'
            py_evil.write_text('from os import system\ndef net_margin(revenue, cost):\n    return 0.0\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'unsupported-ast:ImportFrom'):
                _semantic_check_swe_calculator(py_evil)

            html_helper = sb_root / 'outputs' / 'dash_helper.html'
            html_helper.write_text(
                '<!doctype html><html><head><title>D</title></head><body>'
                '<button id="b">Q1 Q2 Q3 Q4</button><div id="s"></div>'
                '<script\n  type="text/javascript">\n'
                'var NS="http://www.w3.org/2000/svg";\n'
                'function el(tag,a){var n=document.createElementNS(NS,tag);for(var k in a){n.setAttribute(k,a[k]);}return n;}\n'
                'function draw(){var s=document.getElementById("s");s.innerHTML="";var g=el("svg",{viewBox:"0 0 100 50"});g.appendChild(el("path",{d:"M0 0 L10 10"}));s.appendChild(g);}\n'
                'document.getElementById("b").addEventListener("click",function(){draw();document.getElementById("b").textContent="Q4";});\n'
                '</script></body></html>',
                encoding='utf-8',
            )
            ok_h, note_h = _semantic_check_dashboard_html(html_helper)
            self.assertTrue(ok_h, note_h)

            # Empty geometry shape without attributes must fail across root/nested/case/member-access bypasses (M3)
            for idx_neg, bad_snippet in enumerate((
                'var g=el("svg",{width:200});g.appendChild(el("path",{}));',
                'var g=el("svg",{});g.setAttribute("width",200);g.appendChild(el("path",{}));',
                'var g=el("svg",{});g.appendChild(el("path",{meta:{d:1}}));',
                'var g=el("svg",{});const R=el("rect");const r=g;r.setAttribute("width",200);g.appendChild(R);',
                'var g=el("svg",{});const r=el("rect");const obj={r:g};obj.r.setAttribute("width",200);g.appendChild(r);',
                'var g=el("svg",{});const r=el("rect");const obj={r:g};obj. r.setAttribute("width",200);g.appendChild(r);',
                'var g=el("svg",{});const obj={el:function(){return g;}};const r=obj.el("rect");r.setAttribute("width",200);g.appendChild(el("path",{}));',
                'var g=el("svg",{});const obj={el:function(){return g;}};const r=obj. el("rect");r.setAttribute("width",200);g.appendChild(el("path",{}));',
                'var g=el("svg",{});const obj={el:function(){return g;}};const r=obj?.el("rect");r.setAttribute("width",200);g.appendChild(el("path",{}));',
            )):
                html_empty_shape = sb_root / 'outputs' / f'dash_empty_{idx_neg}.html'
                html_empty_shape.write_text(
                    '<!doctype html><html><head><title>D</title></head><body>'
                    '<button id="b">Q1 Q2 Q3 Q4</button><div id="s"></div>'
                    '<script>'
                    'var NS="http://www.w3.org/2000/svg";'
                    'function el(tag,a){var n=document.createElementNS(NS,tag);for(var k in a){n.setAttribute(k,a[k]);}return n;}'
                    'document.getElementById("b").addEventListener("click",function(){' + bad_snippet + 'document.getElementById("s").appendChild(g);document.getElementById("b").textContent="Q4";});'
                    '</script></body></html>',
                    encoding='utf-8',
                )
                ok_empty, note_empty = _semantic_check_dashboard_html(html_empty_shape)
                self.assertFalse(ok_empty, f'neg#{idx_neg}:{note_empty}')

            # L2: Surrogate UTF-16 codepoints and oversized tool arguments fail closed with ValueError before json.loads
            with self.assertRaisesRegex(ValueError, 'llm-tool-call-invalid-arguments-encoding'):
                LlmToolCall(call_id='c-surr', name='t', arguments_json='{"x":"' + chr(0xD800) + '"}')
            with self.assertRaisesRegex(ValueError, 'llm-provider-tool-args-too-large'):
                LlmToolCall(call_id='c-big', name='t', arguments_json='{"x":"' + ('a' * 300000) + '"}')

            # Multiline <script> start tag maps inline JS line 2 accurately (L1)
            multiline_bad = (
                '<!doctype html><html><head><title>M</title></head><body><h1>B</h1>\n'
                '<script\n'
                '  type="text/javascript">\n'
                'const a = 1;\n'
                'const b = ;\n'
                '</script></body></html>\n'
            )
            (sb_root / 'outputs' / 'multi_bad.html').write_text(multiline_bad, encoding='utf-8')
            with patch('shutil.which', return_value='node'), patch('subprocess.run', side_effect=[ok_ver, syn_err]):
                v_multi = verify_artifact({'operation': 'verify_artifact', 'path': '/mnt/user-data/outputs/multi_bad.html'}, sb_root)
            self.assertFalse(v_multi['validation_passed'])
            self.assertIn('HTML line 5', v_multi['defects'][0]['location'])

            # P0 Office Verifier Hardening: PPTX p:pic overlap + tighter 0.05-in overflow + XLSX ### truncation + chart series titles
            slide_pic_bad = (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
                'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
                '<p:cSld><p:spTree>'
                '<p:pic><p:nvPicPr><p:cNvPr id="3" name="ChartImg"/></p:nvPicPr>'
                '<p:spPr><a:xfrm><a:off x="800000" y="3400000"/><a:ext cx="6500000" cy="3636000"/></a:xfrm></p:spPr></p:pic>'
                '<p:sp><p:nvSpPr><p:cNvPr id="4" name="FooterBox"/></p:nvSpPr>'
                '<p:spPr><a:xfrm><a:off x="700000" y="6400000"/><a:ext cx="8000000" cy="240000"/></a:xfrm></p:spPr>'
                '<p:txBody><a:p><a:r><a:rPr sz="1100"/><a:t>Board Review Footer</a:t></a:r></a:p></p:txBody></p:sp>'
                '</p:spTree></p:cSld></p:sld>'
            )
            (sb_root / 'outputs' / 'pic_overlap.pptx').write_bytes(_make_pptx_bytes([slide_pic_bad]))
            v_pic = verify_artifact({'operation': 'verify_artifact', 'path': '/mnt/user-data/outputs/pic_overlap.pptx'}, sb_root)
            self.assertFalse(v_pic['validation_passed'])
            pic_codes = {d['code'] for d in v_pic['defects']}
            self.assertIn('pptx_canvas_overflow', pic_codes)
            self.assertIn('pptx_picture_text_overlap', pic_codes)

            # XLSX narrow column truncation (width 9 vs $144,730,612) + chart missing <c:tx>
            import io as _io
            import zipfile as _zipfile
            buf_narrow = _io.BytesIO()
            with _zipfile.ZipFile(buf_narrow, 'w', compression=_zipfile.ZIP_DEFLATED) as zf:
                zf.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
                zf.writestr('xl/workbook.xml', (
                    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    '<sheets><sheet name="Regional_Mix" sheetId="1" r:id="rId1"/></sheets></workbook>'
                ))
                zf.writestr('xl/_rels/workbook.xml.rels', (
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
                    '</Relationships>'
                ))
                zf.writestr('xl/styles.xml', (
                    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<numFmts count="1"><numFmt numFmtId="164" formatCode="$#,##0"/></numFmts>'
                    '<cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="164"/></cellXfs>'
                    '</styleSheet>'
                ))
                zf.writestr('xl/worksheets/sheet1.xml', (
                    '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                    '<cols><col min="5" max="5" width="9" customWidth="1"/></cols>'
                    '<sheetData><row r="14"><c r="E14" s="1"><v>144730612</v></c></row></sheetData>'
                    '</worksheet>'
                ))
                zf.writestr('xl/charts/chart1.xml', (
                    '<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">'
                    '<c:chart><c:plotArea><c:barChart><c:ser><c:idx val="0"/></c:ser></c:barChart></c:plotArea></c:chart>'
                    '</c:chartSpace>'
                ))
            (sb_root / 'outputs' / 'narrow_col.xlsx').write_bytes(buf_narrow.getvalue())
            v_narrow = verify_artifact({'operation': 'verify_artifact', 'path': '/mnt/user-data/outputs/narrow_col.xlsx'}, sb_root)
            self.assertFalse(v_narrow['validation_passed'])
            narrow_codes = {d['code'] for d in v_narrow['defects']}
            self.assertIn('xlsx_column_truncation_hashes', narrow_codes)
            self.assertIn('xlsx_chart_missing_series_title', narrow_codes)
            trunc_d = [d for d in v_narrow['defects'] if d['code'] == 'xlsx_column_truncation_hashes'][0]
            self.assertEqual(trunc_d['location'], 'Regional_Mix!E14')

            # Registration-time HTTPS SSRF fail-closed check for external MCP servers (IMDS/loopback/internal hosts)
            from veronica.adapters.mcp_client_boundary import ExternalMcpServerConfig, GovernedMcpClient

            # Non-canonical IPv4 literals (short-form, decimal, hex, octal) MUST ALSO fail closed at registration!
            for bad_mcp_url, exp_err in (
                ('https://169.254.169.254/latest/meta-data', 'mcp-endpoint-private-ip-forbidden'),
                ('https://[::ffff:169.254.169.254]/rpc', 'mcp-endpoint-private-ip-forbidden'),
                ('https://127.0.0.1/rpc', 'mcp-endpoint-private-ip-forbidden'),
                ('https://127.1/rpc', 'mcp-endpoint-private-ip-forbidden'),
                ('https://2130706433/rpc', 'mcp-endpoint-private-ip-forbidden'),
                ('https://0x7f000001/rpc', 'mcp-endpoint-private-ip-forbidden'),
                ('https://0177.0.0.1/rpc', 'mcp-endpoint-private-ip-forbidden'),
                ('https://2852039166/latest/meta-data/', 'mcp-endpoint-private-ip-forbidden'),
                ('https://0x08080808/rpc', 'mcp-endpoint-noncanonical-ip-forbidden'),
                ('https://metadata.google.internal/computeMetadata/v1/', 'mcp-endpoint-private-host-forbidden'),
                ('https://localhost/rpc', 'mcp-endpoint-private-host-forbidden'),
            ):
                with self.assertRaisesRegex(ValueError, exp_err):
                    GovernedMcpClient(ExternalMcpServerConfig(server_id='bad-ssrf', endpoint_url=bad_mcp_url))

            # H1 + H2: Rejected undeclared sandbox_exec does NOT trigger auto-harvest in sync turn,
            # and rejected undeclared update_plan STILL fails evaluate_completion_gate!
            from veronica.agent_tool_loop import evaluate_completion_gate

            gate_undec_plan = evaluate_completion_gate(
                [
                    {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c1', 'name': 'update_plan', 'arguments_json': '{}'}]},
                    {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({'ok': False, 'error': 'tool-not-available', 'requested_tool': 'update_plan'})},
                    {'role': 'assistant', 'content': 'Done.', 'tool_calls': []},
                ],
                None,
            )
            self.assertFalse(gate_undec_plan['passed'])
            self.assertIn('trailing_tool_failure', gate_undec_plan['unmet_reasons'])

            # Sync turn: rejected undeclared sandbox_exec MUST NOT set ran_sandbox_mutation -> NO harvest_outputs!
            harvest_called = {'n': 0}

            class _UndecExecLlm:
                def __init__(self) -> None:
                    self.step = 0

                def complete(self, req: LlmCompletionRequest, **kw) -> LlmCompletionResponse:
                    self.step += 1
                    u = LlmUsageRecord(prompt_tokens=20, completion_tokens=15, total_tokens=35, provider_id='mock', model=req.model)
                    if self.step == 1:
                        return LlmCompletionResponse(
                            content='', model=req.model, provider_id='mock', response_digest=_d1,
                            finish_reason='tool_calls', usage=u,
                            tool_calls=(LlmToolCall(call_id='tc-uexec', name='sandbox_exec', arguments_json='{"command":"ls"}'),),
                        )
                    return LlmCompletionResponse(
                        content='Cannot run shell.', model=req.model, provider_id='mock', response_digest=_d2,
                        finish_reason='stop', usage=u,
                    )

            runner_h1 = GovernedAgentLlmRunner(root / 'sync_h1', 't1', _UndecExecLlm())
            self.addCleanup(runner_h1.close)
            runner_h1.issue_grant(grant_id='g1', principal_id='p1', allowed_models=['m'], budget_token_limit=50000, max_tokens_per_call=512)
            runner_h1.create_session(caller_tenant_id='t1', caller_principal_id='p1', session_id='s-h1', grant_id='g1')

            from veronica.agent_tool_loop import _try_auto_harvest_outputs

            def _exec_h1(name, args):
                return {'ok': True}

            _exec_h1.harvest_outputs = lambda **kw: (harvest_called.__setitem__('n', harvest_called['n'] + 1) or [])
            _exec_h1.list_sandbox_summary = lambda: {'outputs': ['/mnt/user-data/outputs/preexisting.txt'], 'workspace': []}
            res_h1 = runner_h1.execute_session_turn(
                caller_tenant_id='t1', caller_principal_id='p1', session_id='s-h1', work_order_id='wo-h1',
                model='m', user_message='try shell', tools=(t_plan,), tool_executor=_exec_h1,
                max_steps=4, max_tokens=256,
            )
            self.assertEqual(harvest_called['n'], 0)
            self.assertNotEqual(res_h1['task_outcome'], 'completed')
            # Positive control: when ran_sandbox_mutation=True, the exact same harvest_outputs mock IS invoked!
            _try_auto_harvest_outputs(
                [{'role': 'assistant', 'content': 'Done.'}],
                tool_executor=_exec_h1,
                model='m',
                turn_id='t-pos',
                execution_id='e-pos',
                ran_sandbox_mutation=True,
            )
            self.assertEqual(harvest_called['n'], 1)

    def test_ooxml_png_standard_metadata_scan_boundary(self) -> None:
        import struct
        import zlib
        from veronica.adapters.artifact_scan_boundary import inspect_content, valid_image

        def _chunk(tag: bytes, payload: bytes) -> bytes:
            return (
                struct.pack('>I', len(payload))
                + tag
                + payload
                + struct.pack('>I', zlib.crc32(tag + payload) & 0xFFFFFFFF)
            )

        def _make_png(extra_pre: list[tuple[bytes, bytes]] = (), extra_post: list[tuple[bytes, bytes]] = ()) -> bytes:
            ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0)
            idat = zlib.compress(b'\x00\x11\x22\x33\xff')
            chunks = [b'\x89PNG\r\n\x1a\n', _chunk(b'IHDR', ihdr)]
            for t, p in extra_pre:
                chunks.append(_chunk(t, p))
            chunks.append(_chunk(b'IDAT', idat))
            for t, p in extra_post:
                chunks.append(_chunk(t, p))
            chunks.append(_chunk(b'IEND', b''))
            return b''.join(chunks)

        # Standard matplotlib PNG: tEXt (Software) + pHYs before IDAT
        mpl_png = _make_png(extra_pre=[
            (b'tEXt', b'Software\x00Matplotlib version 3.10.0, https://matplotlib.org/'),
            (b'pHYs', struct.pack('>IIB', 5905, 5905, 1)),
            (b'tIME', struct.pack('>HBBBBB', 2026, 12, 30, 10, 0, 0)),
        ])
        # Strict standalone BP03R3 gate (allow_standard_meta=False) stays unchanged & rejects tEXt
        self.assertFalse(valid_image(mpl_png, 'png', allow_standard_meta=False))
        # OOXML embedded media gate (allow_standard_meta=True) accepts bounded passive metadata
        self.assertTrue(valid_image(mpl_png, 'png', allow_standard_meta=True))

        # Verify PPTX embedding matplotlib PNG passes inspect_content
        buf = BytesIO()
        with ZipFile(buf, 'w') as zf:
            zf.writestr('[Content_Types].xml', '<Types/>')
            zf.writestr('_rels/.rels', '<Relationships><Relationship Target="ppt/presentation.xml"/></Relationships>')
            zf.writestr('ppt/presentation.xml', '<presentation/>')
            zf.writestr('ppt/media/chart1.png', mpl_png)
        self.assertEqual(inspect_content(buf.getvalue(), 'ooxml-pptx', subject='mpl-pptx').outcome, 'passed')

        # Compressed iTXt accepted when benign & bounded; arbitrary iCCP binary profiles are rejected fail-closed.
        itxt_png = _make_png(
            extra_post=[(b'iTXt', b'Description\x00\x01\x00en-US\x00Desc\x00' + zlib.compress('Quarterly Revenue'.encode('utf-8')))],
        )
        self.assertTrue(valid_image(itxt_png, 'png', allow_standard_meta=True))

        # Security negatives MUST ALL fail closed even with allow_standard_meta=True!
        bad_cases = [
            # Secret leaked inside tEXt
            _make_png(extra_pre=[(b'tEXt', b'Comment\x00Bearer ' + b'a' * 32)]),
            # Secret smuggled inside compressed iTXt
            _make_png(extra_post=[(b'iTXt', b'Note\x00\x01\x00\x00\x00' + zlib.compress(b'AKIA1234567890ABCDEF'))]),
            # Malformed non-UTF-8 translated keyword inside iTXt MUST be rejected
            _make_png(extra_post=[(b'iTXt', b'Note\x00\x00\x00en\x00\xff\xfe\x00Hello')]),
            # Unicode C1 control (U+0085) in iTXt translated_kw or text MUST be rejected
            _make_png(extra_post=[(b'iTXt', b'Note\x00\x00\x00en\x00' + 'kw\u0085'.encode('utf-8') + b'\x00Hello')]),
            _make_png(extra_post=[(b'iTXt', b'Note\x00\x00\x00en\x00\x00' + 'hello\u0085world'.encode('utf-8'))]),
            # Malformed non-ASCII language tag inside iTXt MUST be rejected
            _make_png(extra_post=[(b'iTXt', b'Note\x00\x00\x00en/../../\x00\x00Hello')]),
            # Compressed binary iCCP profiles rejected fail-closed (use 1-byte sRGB chunk instead)
            _make_png(extra_pre=[(b'iCCP', b'sRGB\x00\x00' + zlib.compress(b'NOT_AN_ICC_PROFILE'))]),
            # Binary control bytes inside tEXt forbidden
            _make_png(extra_pre=[(b'tEXt', b'Software\x00bad\x01\x02bytes')]),
            # Oversized metadata > 8192 bytes forbidden
            _make_png(extra_pre=[(b'tEXt', b'Software\x00' + b'A' * 8200)]),
            # Unknown/private chunk forbidden
            _make_png(extra_pre=[(b'eXIf', b'Exif\x00\x00MM\x00*')]),
            # pHYs after IDAT forbidden
            _make_png(extra_post=[(b'pHYs', struct.pack('>IIB', 5905, 5905, 1))]),
            # Trailing bytes after IEND forbidden
            mpl_png + b'PK\x03\x04',
        ]
        for idx, bad_png in enumerate(bad_cases):
            self.assertFalse(valid_image(bad_png, 'png', allow_standard_meta=True), f'bad_case[{idx}] unexpectedly passed')

    def test_xlsx_scaled_to_zero_format_and_delivery_phase_lock(self) -> None:
        from veronica.adapters.artifact_verifier_worker import verify_artifact
        from veronica.adapters.llm_provider_boundary import (
            LlmCompletionRequest,
            LlmCompletionResponse,
            LlmToolCall,
            LlmToolDefinition,
            _build_normalized_response,
        )
        from veronica.agent_tool_loop import _DELIVERY_FINALIZATION_TOOL_NAMES
        from veronica.governed_agent_runner import GovernedAgentLlmRunner

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / 'outputs'
            out.mkdir(parents=True, exist_ok=True)
            # Double-scaled millions format `"$#,##0.0,,\"M\""` applied to value 128.4 displays as $0.0M -> blocking!
            bad_buf = BytesIO()
            with ZipFile(bad_buf, 'w') as zf:
                zf.writestr('xl/workbook.xml', '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Assumptions" sheetId="1" r:id="rId1"/></sheets></workbook>')
                zf.writestr('xl/_rels/workbook.xml.rels', '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
                zf.writestr('xl/styles.xml', '<?xml version="1.0"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><numFmts count="7"><numFmt numFmtId="164" formatCode="$#,##0.0,,&quot;M&quot;"/><numFmt numFmtId="165" formatCode="$#,##0.0&quot;M&quot;"/><numFmt numFmtId="166" formatCode="$#,##0,,&quot;M&quot;"/><numFmt numFmtId="167" formatCode="$#,##0.00,,&quot;M&quot;"/><numFmt numFmtId="168" formatCode="$#,##0.0,,&quot;M&quot;;-$#,##0.0&quot;M&quot;"/><numFmt numFmtId="169" formatCode="0.0&quot;;&quot;;-0.0,,&quot;M&quot;;0"/><numFmt numFmtId="170" formatCode="0.0\\;;-0.0,,&quot;M&quot;;0"/></numFmts><cellXfs count="8"><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="165"/><xf numFmtId="166"/><xf numFmtId="167"/><xf numFmtId="168"/><xf numFmtId="169"/><xf numFmtId="170"/></cellXfs></styleSheet>')
                zf.writestr('xl/worksheets/sheet1.xml', '<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cols><col min="1" max="8" width="18" customWidth="1"/></cols><sheetData><row r="1"><c r="A1" s="1"><v>128.4</v></c><c r="B1" s="1"><v>128400000</v></c><c r="C1" s="2"><v>128.4</v></c><c r="D1" s="3"><v>200000</v></c><c r="E1" s="4"><v>40000</v></c><c r="F1" s="5"><v>-128.4</v></c><c r="G1" s="6"><v>-128.4</v></c><c r="H1" s="7"><v>-128.4</v></c></row></sheetData></worksheet>')
                # Mismatched chart series (4 category cells vs 2 value cells) AND misaligned title (row 10 vs row 7 values) MUST be blocking!
                zf.writestr('xl/charts/chart1.xml', '<?xml version="1.0"?><c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart><c:plotArea><c:barChart><c:ser><c:tx><c:v>Rev</c:v></c:tx><c:cat><c:strRef><c:f>Assumptions!$A$2:$A$5</c:f></c:strRef></c:cat><c:val><c:numRef><c:f>Assumptions!$B$1:$C$1</c:f></c:numRef></c:val></c:ser><c:ser><c:tx><c:strRef><c:f>Assumptions!$A$10</c:f></c:strRef></c:tx><c:cat><c:strRef><c:f>Assumptions!$B$5:$E$5</c:f></c:strRef></c:cat><c:val><c:numRef><c:f>Assumptions!$B$7:$E$7</c:f></c:numRef></c:val></c:ser></c:barChart></c:plotArea></c:chart></c:chartSpace>')
            (out / 'scaled_zero.xlsx').write_bytes(bad_buf.getvalue())
            res = verify_artifact({'path': '/mnt/user-data/outputs/scaled_zero.xlsx'}, str(root))
            self.assertFalse(res['validation_passed'])
            codes = [(d['code'], d['location']) for d in res['defects']]
            self.assertIn(('xlsx_scaled_to_zero_format', 'Assumptions!A1'), codes)
            # Integer millions format `$#,##0,,"M"` on 200000 displays as $0M -> caught!
            self.assertIn(('xlsx_scaled_to_zero_format', 'Assumptions!D1'), codes)
            # 2-decimal millions format `$#,##0.00,,"M"` on 40000 displays as $0.04M -> NOT false-flagged!
            self.assertNotIn(('xlsx_scaled_to_zero_format', 'Assumptions!E1'), codes)
            # Multi-section format with unscaled negative section (`-$#,##0.0"M"`) on -128.4 (F1) -> NOT false-flagged!
            self.assertNotIn(('xlsx_scaled_to_zero_format', 'Assumptions!F1'), codes)
            # Quoted `";"` and escaped `\;` semicolons inside section 1 MUST NOT break selection of section 2 (G1, H1)!
            self.assertIn(('xlsx_scaled_to_zero_format', 'Assumptions!G1'), codes)
            self.assertIn(('xlsx_scaled_to_zero_format', 'Assumptions!H1'), codes)
            # Full-unit 128400000 with ,, format (B1) and unscaled format on 128.4 (C1) MUST NOT flag!
            self.assertNotIn(('xlsx_scaled_to_zero_format', 'Assumptions!B1'), codes)
            self.assertNotIn(('xlsx_scaled_to_zero_format', 'Assumptions!C1'), codes)
            # Mismatched chart range (4 cats vs 2 vals) AND misaligned title (row 10 vs row 7) MUST flag blocking!
            self.assertIn(('xlsx_chart_range_mismatch', 'xl/charts/chart1.xml:ser1'), codes)
            self.assertIn(('xlsx_chart_title_data_misaligned', 'xl/charts/chart1.xml:ser2'), codes)

        # Verify mechanical delivery phase tool narrowing AND dispatch enforcement (both sync & streaming!)
        # Even if an LLM ignores narrowed req.tools and tries to invoke hidden sandbox_write_file during
        # the final 2 delivery steps, tool_executor MUST NEVER execute it!
        seen_tools_by_step: list[tuple[int, tuple[str, ...]]] = []
        dispatched_during_lock: list[str] = []

        class _DeliveryPhaseLlm:
            def __init__(self, *, attempt_hidden_call: bool = False) -> None:
                self.step = 0
                self.attempt_hidden_call = attempt_hidden_call
                self.tried_hidden = False

            def complete(self, req: LlmCompletionRequest, **kw) -> LlmCompletionResponse:
                self.step += 1
                t_names = tuple(t.name for t in req.tools)
                seen_tools_by_step.append((self.step, t_names))
                if not req.tools:
                    return _build_normalized_response(
                        content='Delivered cleanly.', finish_reason='stop', model=req.model,
                        provider_id='mock', prompt_tokens=20, completion_tokens=15, total_tokens=35,
                    )
                if 'sandbox_write_file' in t_names:
                    return _build_normalized_response(
                        content='', finish_reason='tool_calls', model=req.model,
                        provider_id='mock', prompt_tokens=20, completion_tokens=15, total_tokens=35,
                        tool_calls=(LlmToolCall(
                            call_id=f'tc-w-{self.step}', name='sandbox_write_file',
                            arguments_json=json.dumps({'path': f'/mnt/user-data/workspace/s{self.step}.txt', 'content': f'v{self.step}'}),
                        ),),
                    )
                if self.attempt_hidden_call and not self.tried_hidden:
                    self.tried_hidden = True
                    # Attempt to sneak a hidden editing tool call past the delivery lock!
                    return _build_normalized_response(
                        content='', finish_reason='tool_calls', model=req.model,
                        provider_id='mock', prompt_tokens=20, completion_tokens=15, total_tokens=35,
                        tool_calls=(LlmToolCall(
                            call_id=f'tc-hidden-{self.step}', name='sandbox_write_file',
                            arguments_json=json.dumps({'path': '/mnt/user-data/workspace/sneaky.txt', 'content': 'no'}),
                        ),),
                    )
                # Once editing tools are locked (or after hidden attempt rejected), call present_files!
                return _build_normalized_response(
                    content='', finish_reason='tool_calls', model=req.model,
                    provider_id='mock', prompt_tokens=20, completion_tokens=15, total_tokens=35,
                    tool_calls=(LlmToolCall(
                        call_id=f'tc-pf-{self.step}', name='present_files',
                        arguments_json=json.dumps({'files': [{'path': '/mnt/user-data/outputs/out.xlsx'}]}),
                    ),),
                )

        with tempfile.TemporaryDirectory() as tmp2:
            tools = (
                LlmToolDefinition(name='sandbox_write_file', description='w', parameters_json='{"type":"object","properties":{"path":{"type":"string"},"content":{"type":"string"}}}'),
                LlmToolDefinition(name='sandbox_verify_artifact', description='v', parameters_json='{"type":"object","properties":{"path":{"type":"string"}}}'),
                LlmToolDefinition(name='present_files', description='p', parameters_json='{"type":"object","properties":{"files":{"type":"array"}}}'),
                LlmToolDefinition(name='update_plan', description='u', parameters_json='{"type":"object","properties":{"steps":{"type":"array"}}}'),
            )

            def _exec_dp(name: str, args: dict) -> dict:
                if name == 'sandbox_write_file' and args.get('path') == '/mnt/user-data/workspace/sneaky.txt':
                    dispatched_during_lock.append(name)
                if name == 'sandbox_write_file':
                    return {'ok': True, 'path': args['path'], 'sha256': f'{hash(args["path"]) & 0xFFFFFFFF:064x}', 'size': 4}
                if name == 'present_files':
                    return {'ok': True, 'accepted_count': 1, 'files': [{'path': '/mnt/user-data/outputs/out.xlsx', 'status': 'available'}]}
                return {'ok': True}

            # 1. Sync path: attempt hidden sandbox_write_file during delivery lock -> MUST NOT dispatch!
            runner_sync = GovernedAgentLlmRunner(Path(tmp2) / 'dp_sync', 't1', _DeliveryPhaseLlm(attempt_hidden_call=True))
            self.addCleanup(runner_sync.close)
            runner_sync.issue_grant(grant_id='g1', principal_id='p1', allowed_models=['m'], budget_token_limit=200000, max_tokens_per_call=512)
            runner_sync.create_session(caller_tenant_id='t1', caller_principal_id='p1', session_id='s-dp', grant_id='g1')
            res_dp = runner_sync.execute_session_turn(
                caller_tenant_id='t1', caller_principal_id='p1', session_id='s-dp', work_order_id='wo-dp',
                model='m', user_message='Build and deliver', tools=tools, tool_executor=_exec_dp,
                max_steps=26, max_tokens=256,
            )
            locked_steps = [s for s, tn in seen_tools_by_step if tn and set(tn) <= set(_DELIVERY_FINALIZATION_TOOL_NAMES)]
            self.assertTrue(locked_steps, f'expected delivery lock step, saw: {seen_tools_by_step[-5:]}')
            self.assertEqual(dispatched_during_lock, [], 'hidden editing tool MUST NOT execute during delivery lock (sync)')
            self.assertTrue(
                any((inv.get('result') or {}).get('error') == 'tool-locked-for-delivery-phase' for inv in res_dp.get('tool_invocations') or []),
                'expected tool-locked-for-delivery-phase error on sync path',
            )
            self.assertEqual(res_dp['task_outcome'], 'completed')

            # 2. Streaming path: attempt hidden sandbox_write_file during delivery lock -> MUST NOT dispatch!
            runner_sse = GovernedAgentLlmRunner(Path(tmp2) / 'dp_sse', 't1', _DeliveryPhaseLlm(attempt_hidden_call=True))
            self.addCleanup(runner_sse.close)
            runner_sse.issue_grant(grant_id='g1', principal_id='p1', allowed_models=['m'], budget_token_limit=200000, max_tokens_per_call=512)
            runner_sse.create_session(caller_tenant_id='t1', caller_principal_id='p1', session_id='s-dp-sse', grant_id='g1')
            evts = list(runner_sse.stream_session_turn(
                caller_tenant_id='t1', caller_principal_id='p1', session_id='s-dp-sse', work_order_id='wo-dp-sse',
                model='m', user_message='Build and deliver SSE', tools=tools, tool_executor=_exec_dp,
                max_steps=26, max_tokens=256,
            ))
            self.assertEqual(dispatched_during_lock, [], 'hidden editing tool MUST NOT execute during delivery lock (streaming)')
            self.assertTrue(
                any(
                    ev.event_type == 'tool_result' and (ev.payload.get('output') or {}).get('error') == 'tool-locked-for-delivery-phase'
                    for ev in evts
                ),
                'expected tool-locked-for-delivery-phase error on streaming path',
            )
            end_evts = [ev for ev in evts if ev.event_type == 'agent_end']
            self.assertTrue(end_evts and end_evts[-1].payload.get('task_outcome') == 'completed')

    def test_cached_prompt_tokens_extraction_and_sprawl_efficiency_guards(self) -> None:
        from veronica.adapters.llm_wire_core import LlmUsageRecord, _extract_cached_prompt_tokens
        from veronica.tool_execution_guard import ToolExecutionGuard

        # Provider-agnostic strict KV cache token extraction (DeepSeek, OpenAI, Anthropic, Gemini)
        from veronica.adapters.llm_wire_core import LlmProviderError
        self.assertEqual(_extract_cached_prompt_tokens({'prompt_cache_hit_tokens': 8200}, 10000), 8200)
        self.assertEqual(_extract_cached_prompt_tokens({'prompt_tokens_details': {'cached_tokens': 6400}}, 10000), 6400)
        self.assertEqual(_extract_cached_prompt_tokens({'cache_read_input_tokens': 5000}, 10000), 5000)
        self.assertEqual(_extract_cached_prompt_tokens({'cachedContentTokenCount': 4000}, 10000), 4000)
        self.assertEqual(_extract_cached_prompt_tokens({'prompt_cache_hit_tokens': 0}, 10000), 0)
        self.assertEqual(_extract_cached_prompt_tokens({}, 10000), 0)
        # Malformed or overflowing cache counts MUST fail closed (including when prompt_tokens == 0)!
        self.assertEqual(_extract_cached_prompt_tokens({'cachedContentTokenCount': 0}, 0), 0)
        self.assertEqual(_extract_cached_prompt_tokens({}, 0), 0)
        for bad_usage, pt_val in (
            ({'prompt_cache_hit_tokens': True}, 10000),
            ({'prompt_cache_hit_tokens': -5}, 10000),
            ({'prompt_cache_hit_tokens': '80'}, 10000),
            ({'cachedContentTokenCount': 99999}, 10000),
            ({'prompt_tokens_details': 'not-a-dict'}, 10000),
            ({'prompt_tokens_details': {'cached_tokens': -1}}, 10000),
            ({'cachedContentTokenCount': 1}, 0),
            ({'cachedContentTokenCount': True}, 0),
            ({'cachedContentTokenCount': -1}, 0),
            ({'cachedContentTokenCount': 'bad'}, 0),
            ({'prompt_tokens_details': {'cached_tokens': 1}}, 0),
            ({'prompt_tokens_details': 'not-a-dict'}, 0),
        ):
            with self.assertRaisesRegex(LlmProviderError, 'cached_prompt_tokens'):
                _extract_cached_prompt_tokens(bad_usage, pt_val)

        u0 = LlmUsageRecord(prompt_tokens=100, completion_tokens=20, total_tokens=120, provider_id='p', model='m')
        self.assertNotIn('cached_prompt_tokens', u0.to_accounting_dict())
        u1 = LlmUsageRecord(prompt_tokens=100, completion_tokens=20, total_tokens=120, provider_id='p', model='m', cached_prompt_tokens=80)
        self.assertEqual(u1.to_accounting_dict()['cached_prompt_tokens'], 80)

        # Micro-append sprawl warning fires at 3 consecutive small appends on same path
        g = ToolExecutionGuard()
        for idx in range(3):
            dec = g.after_result(
                'sandbox_write_file',
                {'path': '/mnt/user-data/workspace/gen.py', 'append': True, 'content': f'# line {idx}\n'},
                {'ok': True, 'path': '/mnt/user-data/workspace/gen.py', 'sha256': f'{idx:064x}', 'size': 20 * (idx + 1)},
            )
        self.assertEqual(dec.action, 'warning')
        self.assertEqual(dec.reason, 'micro-append-sprawl')

        # Pure compute/test loops without file authoring MUST NOT trip exec-sprawl (preserves 15-step pytest runs)
        g_pure = ToolExecutionGuard()
        for idx in range(6):
            dec_p = g_pure.after_result(
                'sandbox_exec',
                {'command': f'pytest tests/mod_{idx}.py'},
                {'ok': True, 'exit_code': 0, 'stdout': f'mod_{idx}: 3 passed\n'},
            )
            self.assertEqual(dec_p.action, 'allow')

        # Post-authoring shell/python sprawl warning fires at 4 consecutive calls after writing a file
        g2 = ToolExecutionGuard()
        g2.after_result(
            'sandbox_write_file',
            {'path': '/mnt/user-data/workspace/gen.py', 'content': 'print(1)\n'},
            {'ok': True, 'path': '/mnt/user-data/workspace/gen.py', 'sha256': 'a' * 64, 'size': 9},
        )
        for idx in range(4):
            dec2 = g2.after_result(
                'sandbox_exec',
                {'command': f'echo step_{idx}'},
                {'ok': True, 'exit_code': 0, 'stdout': f'step_{idx}\n'},
            )
        self.assertEqual(dec2.action, 'warning')
        self.assertEqual(dec2.reason, 'exec-sprawl')

        # Verify-churn warning fires on 3rd failing verification of same path and resets on pass
        g3 = ToolExecutionGuard()
        for idx in range(3):
            dec3 = g3.after_result(
                'sandbox_verify_artifact',
                {'path': '/mnt/user-data/outputs/deck.pptx'},
                {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'validation_passed': False, 'blocking_defect_count': 3 - idx},
            )
        self.assertEqual(dec3.action, 'warning')
        self.assertEqual(dec3.reason, 'verify-churn')
        dec3_pass = g3.after_result(
            'sandbox_verify_artifact',
            {'path': '/mnt/user-data/outputs/deck.pptx'},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'validation_passed': True, 'blocking_defect_count': 0},
        )
        self.assertEqual(dec3_pass.action, 'allow')

        # Verifier batch-fix repair_guidance attached when blocking_defect_count > 0, omitted when passed
        from veronica.artifact_verifier import execute_verify_artifact

        def _fake_verify_exec(*, command: str, capability: str, timeout_seconds: int) -> dict:
            return {
                'exec': {
                    'result': {
                        'exit_code': 0,
                        'truncated': False,
                        'stdout': json.dumps({
                            'ok': True,
                            'path': '/mnt/user-data/outputs/deck.pptx',
                            'sha256': 'b' * 64,
                            'verification_status': 'failed',
                            'validation_passed': False,
                            'defect_count': 3,
                            'blocking_defect_count': 3,
                            'warning_defect_count': 0,
                            'defects': [{'severity': 'blocking', 'code': 'pptx_shape_overlap'}],
                        }),
                    }
                }
            }

        v_fail = execute_verify_artifact({'path': '/mnt/user-data/outputs/deck.pptx'}, _fake_verify_exec)
        self.assertIn('Fix ALL 3 blocking defects together', v_fail.get('repair_guidance', ''))

        # Verifier fail-closed validation rejects missing, null, malformed, or inconsistent defect/warning counts
        for bad_payload in (
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'warning_defect_count': 0},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'defect_count': None, 'warning_defect_count': 0},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'defect_count': 0},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'defect_count': 0, 'warning_defect_count': None},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'defect_count': 'oops', 'warning_defect_count': 0},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'defect_count': True, 'warning_defect_count': 0},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'failed', 'validation_passed': False, 'blocking_defect_count': 2, 'defect_count': 1, 'warning_defect_count': 0},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'failed', 'validation_passed': False, 'blocking_defect_count': 1, 'defect_count': 1, 'warning_defect_count': 1},
            {'ok': True, 'path': '/mnt/user-data/outputs/deck.pptx', 'sha256': 'b' * 64, 'verification_status': 'passed', 'validation_passed': True, 'blocking_defect_count': 0, 'defect_count': 0, 'warning_defect_count': -1},
        ):
            with self.assertRaisesRegex(ValueError, 'sandbox-verify-invalid-result'):
                execute_verify_artifact(
                    {'path': '/mnt/user-data/outputs/deck.pptx'},
                    lambda *, command, capability, timeout_seconds, _p=bad_payload: {
                        'exec': {'result': {'exit_code': 0, 'truncated': False, 'stdout': json.dumps(_p)}}
                    },
                )

        # Model-facing JSON slimming strips null/empty/false boilerplate while preserving gate/sha256/defects keys
        from veronica.agent_tool_loop import _build_token_usage_summary, _model_tool_output, _slim_tool_json_for_model

        raw_py = json.dumps({
            'ok': True, 'stdout': 'done\n', 'stderr': '', 'result': None, 'error': None,
            'truncated': False, 'timed_out': False, 'kernel_restarted': False, 'exit_code': 0, 'context_id': '',
        })
        slim_py = _slim_tool_json_for_model('sandbox_python', raw_py)
        self.assertLess(len(slim_py), len(raw_py))
        parsed_py = json.loads(slim_py)
        self.assertEqual(parsed_py, {'ok': True, 'stdout': 'done\n', 'exit_code': 0})

        raw_v_ok = json.dumps({
            'ok': True, 'path': '/mnt/user-data/outputs/a.pptx', 'sha256': 'c' * 64, 'file_version': 'fv_cccccccccccc',
            'verification_status': 'passed', 'validation_passed': True, 'defect_count': 0, 'blocking_defect_count': 0,
            'warning_defect_count': 0, 'defects': [], 'checks_skipped': [], 'preview_images': [],
        })
        parsed_v_ok = json.loads(_slim_tool_json_for_model('sandbox_verify_artifact', raw_v_ok))
        self.assertEqual(parsed_v_ok['sha256'], 'c' * 64)
        self.assertEqual(parsed_v_ok['file_version'], 'fv_cccccccccccc')
        self.assertNotIn('preview_images', parsed_v_ok)
        self.assertNotIn('defects', parsed_v_ok)

        # Malformed defect_count in raw verify JSON must NOT crash _slim_tool_json_for_model and must keep defects intact
        bad_verify_raw = json.dumps({
            'ok': True, 'path': '/mnt/user-data/outputs/a.pptx', 'sha256': 'c' * 64,
            'verification_status': 'passed', 'validation_passed': True, 'defect_count': 'oops',
            'blocking_defect_count': 0, 'defects': [{'code': 'odd'}],
        })
        parsed_bad_v = json.loads(_slim_tool_json_for_model('sandbox_verify_artifact', bad_verify_raw))
        self.assertEqual(parsed_bad_v['defects'], [{'code': 'odd'}])

        # Lossless boilerplate slimming MUST NOT emit ERROR / TOOL_OUTPUT_DESTRUCTIVELY_TRUNCATED telemetry,
        # while genuine destructive slicing (proj_b < slim_b without result_ref) MUST still emit it with slimmed_utf8_bytes!
        recorded_spans: list[dict] = []

        class _FakeTraceHandle:
            sampled = True

            def now_unix_nano(self) -> int:
                return 123456789

        class _FakeTelemetryPipeline:
            enabled = True

            def record_span(self, _th, **kwargs) -> None:
                recorded_spans.append(kwargs)

        with (
            patch('veronica.telemetry.context.current_telemetry_pipeline', return_value=_FakeTelemetryPipeline()),
            patch('veronica.telemetry.context.current_trace_handle', return_value=_FakeTraceHandle()),
        ):
            out_lossless = _model_tool_output('sandbox_python', raw_py)
            self.assertEqual(out_lossless, slim_py)
            self.assertEqual(recorded_spans, [])

            huge_raw = json.dumps({
                'ok': True, 'stdout': 'X' * 50000, 'stderr': '', 'result': None, 'error': None,
                'truncated': False, 'timed_out': False, 'exit_code': 0,
            })
            _model_tool_output('sandbox_python', huge_raw)
            self.assertEqual(len(recorded_spans), 1)
            self.assertEqual(recorded_spans[0]['status_code'], 'error')
            self.assertEqual(recorded_spans[0]['anomaly_code'], 'TOOL_OUTPUT_DESTRUCTIVELY_TRUNCATED')
            self.assertIn('veronica.tool_proj.slimmed_utf8_bytes', recorded_spans[0]['attrs'])
            self.assertLess(
                recorded_spans[0]['attrs']['veronica.tool_proj.projected_utf8_bytes'],
                recorded_spans[0]['attrs']['veronica.tool_proj.slimmed_utf8_bytes'],
            )

        tsum = _build_token_usage_summary(100000, 90000, 5000, 105000)
        self.assertEqual(tsum['uncached_prompt_tokens'], 10000)
        self.assertEqual(tsum['estimated_effective_input_tokens'], 19000)
        self.assertNotIn('effective_input_tokens', tsum)
        self.assertEqual(tsum['cache_hit_ratio'], 0.9)

        # Deferred heavy sandbox tools: non-browser turn saves >1,200 schema tokens, keeps browser serial,
        # activates via tool_search, executes activated tool, and fails closed on SandboxBoundaryError or policy deny!
        from veronica.adapters.sandbox_boundary import SandboxBoundaryError, ShellEchoSandboxAdapter
        from veronica.agent_tool_loop import _partition_tool_call_batches
        from veronica.capability_policy import EffectiveCapabilityPolicy
        from veronica.context_compaction import estimate_tool_schema_tokens
        from veronica.tenant_runtime import MultiTenantPlatformRuntime

        class _StubSb(ShellEchoSandboxAdapter):
            def __init__(self, *, fail_caps: bool = False) -> None:
                super().__init__('http://127.0.0.1:1')
                self._fail_caps = fail_caps

            def list_capabilities(self):
                if self._fail_caps:
                    raise SandboxBoundaryError(503, 'sandbox-control-plane-unreachable')
                return [{'id': 'coding', 'status': 'ready'}, {'id': 'full', 'status': 'ready'}]

        with tempfile.TemporaryDirectory() as tmp_d:
            rt = MultiTenantPlatformRuntime(Path(tmp_d), sandbox_provider=_StubSb())
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-def', 'principal_id': 'alice', 'allowed_models': ['m'],
                'budget_token_limit': 100000, 'max_tokens_per_call': 512,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-def', 'grant_id': 'g-def'})
            td_def, _, disp_def = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's-def',
                {'work_order_id': 'wo-1', 'enable_sandbox_tools': True, 'message': 'Build FY2026 Excel financial model'},
            )
            td_eager, _, _ = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's-def',
                {'work_order_id': 'wo-2', 'enable_sandbox_tools': True, 'defer_heavy_sandbox_tools': False, 'message': 'Build FY2026 Excel financial model'},
            )
            td_web, _, _ = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's-def',
                {'work_order_id': 'wo-3', 'enable_sandbox_tools': True, 'message': 'Open https://example.com in browser and take a screenshot'},
            )
            def_names = {t.name for t in td_def}
            eager_names = {t.name for t in td_eager}
            web_names = {t.name for t in td_web}
            self.assertIn('tool_search', def_names)
            self.assertNotIn('sandbox_browser_action', def_names)
            self.assertNotIn('sandbox_list_capabilities', def_names)
            self.assertIn('sandbox_browser_action', eager_names)
            self.assertIn('sandbox_browser_action', web_names)
            tok_saved = estimate_tool_schema_tokens(td_eager) - estimate_tool_schema_tokens(td_def)
            self.assertGreater(tok_saved, 1200, f'expected >1200 tokens saved, got {tok_saved}')

            # Calling tool_search dynamically activates deferred browser tools on demand,
            # and ALL browser tools (including sandbox_browser_snapshot) stay serial in real batch partitioning!
            sr = disp_def('tool_search', {'query': 'browser'})
            self.assertTrue(sr['ok'])
            act_names = {t.name for t in disp_def.active_deferred_tools()}
            self.assertIn('sandbox_browser_open', act_names)
            self.assertIn('sandbox_browser_action', act_names)
            self.assertIn('sandbox_browser_snapshot', act_names)
            self.assertFalse(disp_def.is_readonly_deferred_tool('sandbox_browser_snapshot'))
            self.assertFalse(disp_def.is_readonly_deferred_tool('sandbox_browser_open'))
            snap_batches = _partition_tool_call_batches(
                [
                    (LlmToolCall('b1', 'sandbox_browser_snapshot', '{"include_screenshot":false}'), {'include_screenshot': False}, 'd1'),
                    (LlmToolCall('b2', 'sandbox_browser_snapshot', '{"include_screenshot":true}'), {'include_screenshot': True}, 'd2'),
                ],
                is_readonly_fn=disp_def.is_readonly_deferred_tool,
            )
            self.assertEqual([[c[0].call_id for c in b] for b in snap_batches], [['b1'], ['b2']])

            # Activate and execute deferred sandbox_list_capabilities end-to-end (read-only batches in parallel)!
            sr_cap = disp_def('tool_search', {'query': 'capabilities'})
            self.assertTrue(sr_cap['ok'])
            self.assertTrue(disp_def.is_readonly_deferred_tool('sandbox_list_capabilities'))
            cap_batches = _partition_tool_call_batches(
                [
                    (LlmToolCall('r1', 'sandbox_list_capabilities', '{}'), {}, 'c1'),
                    (LlmToolCall('r2', 'sandbox_read_file', '{"path":"/mnt/user-data/workspace/a.txt"}'), {'path': '/mnt/user-data/workspace/a.txt'}, 'c2'),
                ],
                is_readonly_fn=disp_def.is_readonly_deferred_tool,
            )
            self.assertEqual([[c[0].call_id for c in b] for b in cap_batches], [['r1', 'r2']])
            cap_res = disp_def('sandbox_list_capabilities', {})
            self.assertTrue(cap_res['ok'])
            self.assertIn('capabilities', cap_res)

            # Policy allowlist excluding browser tools MUST exclude them from eager tools & allowed_tools
            td_restricted, allowed_restricted, disp_restricted = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's-def',
                {
                    'work_order_id': 'wo-restrict',
                    'enable_sandbox_tools': True,
                    'allowed_tools': ['sandbox_exec', 'tool_search'],
                    'message': 'Build FY2026 Excel financial model',
                },
            )
            self.assertNotIn('sandbox_browser_open', {t.name for t in td_restricted})
            self.assertNotIn('sandbox_browser_open', set(allowed_restricted or ()))
            self.assertFalse(hasattr(disp_restricted, 'active_deferred_tools'))

            # Enforced tenant capability policy denying 'browser' profile keeps deferred catalog active
            # (for sandbox_list_capabilities) while strictly excluding ALL browser tools from eager & tool_search!
            no_browser_policy = EffectiveCapabilityPolicy(
                tenant_id='acme',
                entitlement_version=1,
                enforced=True,
                sandbox_enabled=True,
                allowed_sandbox_profiles=('exec', 'code_interpreter', 'files'),
                max_sandbox_connections=1,
                allowed_skill_packages=(),
                allowed_module_ids=(),
                allow_tenant_custom_modules=False,
                allowed_ui_skills=(),
                allowed_ui_extensions=(),
            )
            with patch.object(rt, '_resolve_effective_capability_policy', return_value=no_browser_policy):
                td_pol, _, disp_pol = rt._resolve_session_tools_and_executor(
                    'acme', 'alice', 'acme', 's-def',
                    {'work_order_id': 'wo-pol', 'enable_sandbox_tools': True, 'message': 'Open https://example.com in browser'},
                )
            self.assertFalse(any(t.name.startswith('sandbox_browser_') for t in td_pol))
            self.assertTrue(hasattr(disp_pol, 'active_deferred_tools'))
            sr_pol = disp_pol('tool_search', {'query': 'browser'})
            self.assertFalse(any(m.get('name', '').startswith('sandbox_browser_') for m in sr_pol.get('matches', [])))
            self.assertFalse(any(t.name.startswith('sandbox_browser_') for t in disp_pol.active_deferred_tools()))

        # Real SandboxBoundaryError during capability lookup MUST fail closed (browser_slot_ready=False -> browser tools omitted)
        with tempfile.TemporaryDirectory() as tmp_fail:
            rt_fail = MultiTenantPlatformRuntime(Path(tmp_fail), sandbox_provider=_StubSb(fail_caps=True))
            self.addCleanup(rt_fail.close)
            rt_fail.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-fail', 'principal_id': 'alice', 'allowed_models': ['m'],
                'budget_token_limit': 100000, 'max_tokens_per_call': 512,
            })
            rt_fail.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-fail', 'grant_id': 'g-fail'})
            td_fail, _, disp_fail = rt_fail._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's-fail',
                {'work_order_id': 'wo-fail', 'enable_sandbox_tools': True, 'message': 'Open https://example.com in browser'},
            )
            self.assertFalse(any(t.name.startswith('sandbox_browser_') for t in td_fail))
            # Capability tools remain deferred so catalog is unconditionally active — verify zero browser tools in catalog!
            self.assertTrue(hasattr(disp_fail, 'active_deferred_tools'))
            sr_fail = disp_fail('tool_search', {'query': 'browser'})
            self.assertFalse(any(m.get('name', '').startswith('sandbox_browser_') for m in sr_fail.get('matches', [])))
            self.assertFalse(any(t.name.startswith('sandbox_browser_') for t in disp_fail.active_deferred_tools()))

        # Sync vs Streaming cached_prompt_tokens & cap-synthesis token_usage_summary parity!
        from veronica.adapters.llm_provider_boundary import (
            LlmStreamEvent,
            LlmToolDefinition,
            LlmUsageRecord,
            _build_normalized_response,
        )

        class _CapAndCacheLlm:
            def __init__(self) -> None:
                self.calls = 0

            def provider_name(self) -> str:
                return 'cap-cache'

            def complete(self, req):
                self.calls += 1
                if self.calls <= 4:
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='cap-cache',
                        prompt_tokens=1000,
                        completion_tokens=40,
                        total_tokens=1040,
                        cached_prompt_tokens=600,
                        tool_calls=(LlmToolCall(f'call_{self.calls}', 'echo_tool', json.dumps({'n': self.calls})),),
                    )
                assert req.tools == (), f'expected tool-less cap synthesis call, got {req.tools}'
                return _build_normalized_response(
                    content='Synthesized final answer.',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='cap-cache',
                    prompt_tokens=1200,
                    completion_tokens=60,
                    total_tokens=1260,
                    cached_prompt_tokens=900,
                )

            def stream(self, req, **_kwargs):
                res = self.complete(req)
                if res.tool_calls:
                    for idx, tc in enumerate(res.tool_calls):
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            tool_call_index=idx,
                            tool_call_id=tc.call_id,
                            tool_name=tc.name,
                            arguments_delta=tc.arguments_json,
                            model=res.model,
                            provider_id=res.provider_id,
                            stream_mode='incremental',
                        )
                elif res.content:
                    yield LlmStreamEvent(
                        event_type='text_delta',
                        text_delta=res.content,
                        model=res.model,
                        provider_id=res.provider_id,
                        stream_mode='incremental',
                    )
                yield LlmStreamEvent(
                    event_type='usage',
                    usage=LlmUsageRecord(
                        prompt_tokens=res.usage.prompt_tokens,
                        completion_tokens=res.usage.completion_tokens,
                        total_tokens=res.usage.total_tokens,
                        provider_id=res.provider_id,
                        model=res.model,
                        cached_prompt_tokens=res.usage.cached_prompt_tokens,
                    ),
                    model=res.model,
                    provider_id=res.provider_id,
                    stream_mode='incremental',
                )
                yield LlmStreamEvent(
                    event_type='completed',
                    content=res.content,
                    response_digest=res.response_digest,
                    tool_calls=res.tool_calls,
                    finish_reason=res.finish_reason,
                    usage=res.usage,
                    model=res.model,
                    provider_id=res.provider_id,
                    stream_mode='incremental',
                )

        echo_td = (LlmToolDefinition(
            name='echo_tool',
            description='Echo',
            parameters_json=json.dumps({
                'type': 'object',
                'properties': {'n': {'type': 'integer'}},
                'required': ['n'],
                'additionalProperties': False,
            }),
        ),)
        with tempfile.TemporaryDirectory() as tmp_par:
            from veronica.governed_agent_runner import GovernedAgentLlmRunner

            llm_sync = _CapAndCacheLlm()
            runner_sync = GovernedAgentLlmRunner(Path(tmp_par) / 'sync', 'acme', llm_sync)
            self.addCleanup(runner_sync.close)
            runner_sync.issue_grant(
                grant_id='g-p', principal_id='alice', allowed_models=['m'],
                budget_token_limit=100000, max_tokens_per_call=512,
            )
            runner_sync.create_session(caller_tenant_id='acme', caller_principal_id='alice', session_id='s-p', grant_id='g-p')
            sync_out = runner_sync.execute_session_turn(
                caller_tenant_id='acme',
                caller_principal_id='alice',
                session_id='s-p',
                work_order_id='wo-sync-cap',
                model='m',
                user_message='Run steps until cap synthesis',
                max_tokens=256,
                tools=echo_td,
                allowed_tools=['echo_tool'],
                tool_executor=lambda _n, a: {'ok': True, 'value': a.get('n')},
                max_steps=4,
            )

            llm_stream = _CapAndCacheLlm()
            runner_stream = GovernedAgentLlmRunner(Path(tmp_par) / 'stream', 'acme', llm_stream)
            self.addCleanup(runner_stream.close)
            runner_stream.issue_grant(
                grant_id='g-p', principal_id='alice', allowed_models=['m'],
                budget_token_limit=100000, max_tokens_per_call=512,
            )
            runner_stream.create_session(caller_tenant_id='acme', caller_principal_id='alice', session_id='s-p', grant_id='g-p')
            stream_events = list(runner_stream.stream_session_turn(
                caller_tenant_id='acme',
                caller_principal_id='alice',
                session_id='s-p',
                work_order_id='wo-stream-cap',
                model='m',
                user_message='Run steps until cap synthesis',
                max_tokens=256,
                tools=echo_td,
                allowed_tools=['echo_tool'],
                tool_executor=lambda _n, a: {'ok': True, 'value': a.get('n')},
                max_steps=4,
            ))
            end_ev = next(ev for ev in stream_events if ev.event_type == 'agent_end')
            expected_summary = {
                'prompt_tokens': 5200,
                'cached_prompt_tokens': 3300,
                'uncached_prompt_tokens': 1900,
                'estimated_effective_input_tokens': 2230,
                'completion_tokens': 220,
                'total_tokens': 5420,
                'cache_hit_ratio': round(3300 / 5200, 4),
            }
            self.assertEqual(llm_sync.calls, 5)
            self.assertEqual(llm_stream.calls, 5)
            self.assertEqual(sync_out['token_usage_summary'], expected_summary)
            self.assertEqual(end_ev.payload['token_usage_summary'], expected_summary)
            self.assertEqual(
                sync_out['final_response']['response_digest'],
                end_ev.payload['turn_result']['response']['response_digest'],
            )
            self.assertEqual(
                sync_out['final_response']['usage']['cached_prompt_tokens'],
                900,
            )
            self.assertEqual(
                end_ev.payload['turn_result']['response']['usage']['cached_prompt_tokens'],
                900,
            )

    def test_length_recovery_modular_guidance_and_delivery_lock_cobatch_sync_and_stream(self) -> None:
        from veronica.adapters.llm_provider_boundary import (
            LlmStreamEvent,
            LlmToolDefinition,
            LlmUsageRecord,
            _build_normalized_response,
        )
        from veronica.agent_tool_loop import (
            _DELIVERY_LOCK_LENGTH_RECOVERY_NOTE,
            _LENGTH_RECOVERY_NOTE,
            _build_length_recovery_note,
            _build_undeclared_tool_error_result,
            _build_urgent_delivery_note,
        )
        from veronica.governed_agent_runner import GovernedAgentLlmRunner

        # 1. Delivery-lock error, urgent nudge, and delivery-lock length recovery all avoid editing tools
        #    and explicitly instruct co-batching present_files + update_plan
        lock_err = _build_undeclared_tool_error_result(
            'sandbox_write_file',
            ['sandbox_verify_artifact', 'present_files', 'update_plan'],
            locked_delivery=True,
        )
        self.assertEqual(lock_err['error'], 'tool-locked-for-delivery-phase')
        self.assertIn('batch present_files AND update_plan', lock_err['hint'])
        self.assertIn('unfinished_plan_steps', lock_err['hint'])

        urg_locked = _build_urgent_delivery_note(2, force_delivery_phase=True)
        self.assertIn('Editing tools are now locked', urg_locked)
        self.assertIn('batch present_files AND update_plan', urg_locked)
        self.assertIn('unfinished_plan_steps', urg_locked)

        self.assertEqual(_build_length_recovery_note(force_delivery_phase=False), _LENGTH_RECOVERY_NOTE)
        len_locked = _build_length_recovery_note(force_delivery_phase=True)
        self.assertEqual(len_locked, _DELIVERY_LOCK_LENGTH_RECOVERY_NOTE)
        self.assertNotIn('sandbox_write_file', len_locked)
        self.assertIn('Editing tools remain locked', len_locked)
        self.assertIn('batch `present_files` AND `update_plan`', len_locked)

        # 2. Both sync and stream finish_reason='length' recoveries inject the modular 2-file note when unlocked,
        #    AND inject the delivery-lock note (never mentioning sandbox_write_file!) when force_delivery_phase=True!
        class _LengthOnceLlm:
            def __init__(self) -> None:
                self.calls = 0
                self.seen_user_messages: list[str] = []

            def provider_name(self) -> str:
                return 'len-once'

            def complete(self, req):
                self.calls += 1
                self.seen_user_messages.append('\n'.join(m.content for m in req.messages if m.role == 'user'))
                if self.calls == 1:
                    return _build_normalized_response(
                        content='',
                        finish_reason='length',
                        model=req.model,
                        provider_id='len-once',
                        prompt_tokens=200,
                        completion_tokens=100,
                        total_tokens=300,
                    )
                return _build_normalized_response(
                    content='Recovered cleanly.',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='len-once',
                    prompt_tokens=250,
                    completion_tokens=30,
                    total_tokens=280,
                )

            def stream(self, req, **_kwargs):
                res = self.complete(req)
                if res.content:
                    yield LlmStreamEvent(
                        event_type='text_delta',
                        text_delta=res.content,
                        model=res.model,
                        provider_id=res.provider_id,
                        stream_mode='incremental',
                    )
                yield LlmStreamEvent(
                    event_type='usage',
                    usage=LlmUsageRecord(
                        prompt_tokens=res.usage.prompt_tokens,
                        completion_tokens=res.usage.completion_tokens,
                        total_tokens=res.usage.total_tokens,
                        provider_id=res.provider_id,
                        model=res.model,
                    ),
                    model=res.model,
                    provider_id=res.provider_id,
                    stream_mode='incremental',
                )
                yield LlmStreamEvent(
                    event_type='completed',
                    content=res.content,
                    response_digest=res.response_digest,
                    tool_calls=res.tool_calls,
                    finish_reason=res.finish_reason,
                    usage=res.usage,
                    model=res.model,
                    provider_id=res.provider_id,
                    stream_mode='incremental',
                )

        class _LockedLengthLlm:
            """Reaches force_delivery_phase (step 22 of max_steps=24), hits finish_reason='length', then completes."""

            def __init__(self) -> None:
                self.calls = 0
                self.seen_user_messages: list[str] = []

            def provider_name(self) -> str:
                return 'locked-len'

            def complete(self, req):
                self.calls += 1
                self.seen_user_messages.append('\n'.join(m.content for m in req.messages if m.role == 'user'))
                declared = {t.name for t in (req.tools or ())}
                if 'sandbox_write_file' in declared:
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='locked-len',
                        prompt_tokens=100,
                        completion_tokens=20,
                        total_tokens=120,
                        tool_calls=(LlmToolCall(
                            f'w_{self.calls}',
                            'sandbox_write_file',
                            json.dumps({'path': f'/mnt/user-data/workspace/f_{self.calls}.txt', 'content': f'v{self.calls}'}),
                        ),),
                    )
                if not hasattr(self, '_emitted_length'):
                    self._emitted_length = True
                    return _build_normalized_response(
                        content='',
                        finish_reason='length',
                        model=req.model,
                        provider_id='locked-len',
                        prompt_tokens=120,
                        completion_tokens=40,
                        total_tokens=160,
                    )
                if 'present_files' in declared and not hasattr(self, '_presented'):
                    self._presented = True
                    return _build_normalized_response(
                        content='',
                        finish_reason='tool_calls',
                        model=req.model,
                        provider_id='locked-len',
                        prompt_tokens=130,
                        completion_tokens=25,
                        total_tokens=155,
                        tool_calls=(LlmToolCall(
                            'pf_1',
                            'present_files',
                            json.dumps({'files': [{'path': '/mnt/user-data/outputs/out.xlsx'}]}),
                        ),),
                    )
                return _build_normalized_response(
                    content='Delivered cleanly after locked length recovery.',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='locked-len',
                    prompt_tokens=140,
                    completion_tokens=20,
                    total_tokens=160,
                )

            def stream(self, req, **_kwargs):
                res = self.complete(req)
                if res.tool_calls:
                    for idx, tc in enumerate(res.tool_calls):
                        yield LlmStreamEvent(
                            event_type='tool_call_delta',
                            tool_call_index=idx,
                            tool_call_id=tc.call_id,
                            tool_name=tc.name,
                            arguments_delta=tc.arguments_json,
                            model=res.model,
                            provider_id=res.provider_id,
                            stream_mode='incremental',
                        )
                elif res.content:
                    yield LlmStreamEvent(
                        event_type='text_delta',
                        text_delta=res.content,
                        model=res.model,
                        provider_id=res.provider_id,
                        stream_mode='incremental',
                    )
                yield LlmStreamEvent(
                    event_type='usage',
                    usage=LlmUsageRecord(
                        prompt_tokens=res.usage.prompt_tokens,
                        completion_tokens=res.usage.completion_tokens,
                        total_tokens=res.usage.total_tokens,
                        provider_id=res.provider_id,
                        model=res.model,
                    ),
                    model=res.model,
                    provider_id=res.provider_id,
                    stream_mode='incremental',
                )
                yield LlmStreamEvent(
                    event_type='completed',
                    content=res.content,
                    response_digest=res.response_digest,
                    tool_calls=res.tool_calls,
                    finish_reason=res.finish_reason,
                    usage=res.usage,
                    model=res.model,
                    provider_id=res.provider_id,
                    stream_mode='incremental',
                )

        write_td = (LlmToolDefinition(
            name='sandbox_write_file',
            description='Write file',
            parameters_json=json.dumps({
                'type': 'object',
                'properties': {'path': {'type': 'string'}, 'content': {'type': 'string'}},
                'required': ['path', 'content'],
                'additionalProperties': False,
            }),
        ),)
        lock_tds = write_td + (
            LlmToolDefinition(
                name='present_files',
                description='Present files',
                parameters_json=json.dumps({
                    'type': 'object',
                    'properties': {'files': {'type': 'array', 'items': {'type': 'object'}}},
                    'required': ['files'],
                    'additionalProperties': False,
                }),
            ),
        )
        with tempfile.TemporaryDirectory() as tmp_l:
            llm_s = _LengthOnceLlm()
            r_sync = GovernedAgentLlmRunner(Path(tmp_l) / 's', 'acme', llm_s)
            self.addCleanup(r_sync.close)
            r_sync.issue_grant(grant_id='g1', principal_id='alice', allowed_models=['m'], budget_token_limit=50000, max_tokens_per_call=512)
            r_sync.create_session(caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', grant_id='g1')
            out_s = r_sync.execute_session_turn(
                caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', work_order_id='wo-ls',
                model='m', user_message='Build script', max_tokens=256,
                tools=write_td, allowed_tools=['sandbox_write_file'],
                tool_executor=lambda _n, _a: {'ok': True}, max_steps=6,
            )
            self.assertEqual(llm_s.calls, 2)
            self.assertEqual(out_s['final_response']['content'], 'Recovered cleanly.')
            self.assertIn(_LENGTH_RECOVERY_NOTE, llm_s.seen_user_messages[1])
            self.assertIn('2 compact modular files', llm_s.seen_user_messages[1])
            self.assertIn('4+ fragile `append=True` chunks', llm_s.seen_user_messages[1])

            llm_st = _LengthOnceLlm()
            r_stream = GovernedAgentLlmRunner(Path(tmp_l) / 'st', 'acme', llm_st)
            self.addCleanup(r_stream.close)
            r_stream.issue_grant(grant_id='g1', principal_id='alice', allowed_models=['m'], budget_token_limit=50000, max_tokens_per_call=512)
            r_stream.create_session(caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', grant_id='g1')
            evts = list(r_stream.stream_session_turn(
                caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', work_order_id='wo-lst',
                model='m', user_message='Build script', max_tokens=256,
                tools=write_td, allowed_tools=['sandbox_write_file'],
                tool_executor=lambda _n, _a: {'ok': True}, max_steps=6,
            ))
            self.assertEqual(llm_st.calls, 2)
            self.assertTrue(any(ev.event_type == 'tool_call_recovered' for ev in evts))
            self.assertIn(_LENGTH_RECOVERY_NOTE, llm_st.seen_user_messages[1])

            # Delivery-lock length recovery on BOTH sync and streaming paths MUST NOT suggest sandbox_write_file!
            def _lock_exec(name: str, args: dict) -> dict:
                if name == 'present_files':
                    return {'ok': True, 'accepted_count': 1, 'files': [{'path': '/mnt/user-data/outputs/out.xlsx', 'status': 'available'}]}
                return {'ok': True, 'path': args.get('path'), 'sha256': f'{hash(args.get("path")) & 0xFFFFFFFF:064x}', 'size': 4}

            llm_lk_sync = _LockedLengthLlm()
            r_lk_sync = GovernedAgentLlmRunner(Path(tmp_l) / 'lks', 'acme', llm_lk_sync)
            self.addCleanup(r_lk_sync.close)
            r_lk_sync.issue_grant(grant_id='g1', principal_id='alice', allowed_models=['m'], budget_token_limit=200000, max_tokens_per_call=512)
            r_lk_sync.create_session(caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', grant_id='g1')
            r_lk_sync.execute_session_turn(
                caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', work_order_id='wo-lks',
                model='m', user_message='Build and deliver', max_tokens=256,
                tools=lock_tds, allowed_tools=['sandbox_write_file', 'present_files'],
                tool_executor=_lock_exec, max_steps=24,
            )
            self.assertTrue(any(_DELIVERY_LOCK_LENGTH_RECOVERY_NOTE in u for u in llm_lk_sync.seen_user_messages))
            self.assertFalse(any(_LENGTH_RECOVERY_NOTE in u for u in llm_lk_sync.seen_user_messages))

            llm_lk_stream = _LockedLengthLlm()
            r_lk_stream = GovernedAgentLlmRunner(Path(tmp_l) / 'lkst', 'acme', llm_lk_stream)
            self.addCleanup(r_lk_stream.close)
            r_lk_stream.issue_grant(grant_id='g1', principal_id='alice', allowed_models=['m'], budget_token_limit=200000, max_tokens_per_call=512)
            r_lk_stream.create_session(caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', grant_id='g1')
            list(r_lk_stream.stream_session_turn(
                caller_tenant_id='acme', caller_principal_id='alice', session_id='s1', work_order_id='wo-lkst',
                model='m', user_message='Build and deliver', max_tokens=256,
                tools=lock_tds, allowed_tools=['sandbox_write_file', 'present_files'],
                tool_executor=_lock_exec, max_steps=24,
            ))
            self.assertTrue(any(_DELIVERY_LOCK_LENGTH_RECOVERY_NOTE in u for u in llm_lk_stream.seen_user_messages))
            self.assertFalse(any(_LENGTH_RECOVERY_NOTE in u for u in llm_lk_stream.seen_user_messages))


if __name__ == '__main__':
    unittest.main()
