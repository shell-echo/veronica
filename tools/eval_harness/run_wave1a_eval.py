#!/usr/bin/env python3
"""Multi-Scenario Agent Harness Evaluation Suite (Wave 1A + Wave 1B — 48 Scenarios).

Pure Python standard-library benchmark harness evaluating Veronica's governed
Agent Core across six open delivery domains plus governance & Wave 1B harness
stress invariants (48 deterministic offline scenarios + vendor-agnostic live probe):
  1. Software Engineering (8 scenarios: multi-file build, failing test recovery,
     long-horizon refactor, glob/grep discovery, line-read + batch edit, syntax
     verify-critique-refine loop, stale-version conflict recovery, CLI package)
  2. Office Documents (8 scenarios: PPTX deck, PPTX overlap verify-repair,
     XLSX financial model, XLSX #DIV/0! verify-repair, DOCX proposal,
     DOCX placeholder verify-repair, board pack, multi-sheet budget)
  3. Interactive Web / HTML (7 scenarios: dashboard HTML, landing page gate recovery,
     HTML syntax verify-repair, responsive app, SVG chart report, offline asset check,
     multi-view portal)
  4. Data Analysis (7 scenarios: cohort analysis, anomaly recovery, multi-column CSV
     verify-repair, ragged CSV fix, JSON schema verify-repair, KPI reconciliation,
     forecast report)
  5. Deep Research (6 scenarios: benchmark dossier, clarification pause, citation
     verify-repair with sources.json, markdown link non-false-positive, competitive
     matrix, policy brief)
  6. Open Composite Tasks (6 scenarios: research+model+briefing, engineering spec,
     product launch kit, due diligence pack, incident postmortem, executive QBR)
  7. Governance & Protocol Invariants (6 scenarios: fake-done prevention, budget
     starvation preflight + browser slimming + KV-cache clock, pre-inference failover
     reasoning isolation + HTTP 429 recovery, long-horizon ToolExecutionGuard + clock
     anti-spoof, shared tool result store search + erasure, symlink escape & atomic
     file_version concurrency protection)
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO
import json
import os
from pathlib import Path
import shlex
import socket
import sys
import tempfile
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple
from unittest import mock
from zipfile import ZipFile


_REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (str(_REPO_ROOT / 'src'), str(_REPO_ROOT / 'spec' / 'contract' / 'source_inputs')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from veronica.adapters.artifact_verifier_worker import verify_artifact  # noqa: E402
from veronica.adapters.llm_provider_boundary import (  # noqa: E402
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmToolCall,
    ModelCompatibility,
    OpenAICompatibleHttpAdapter,
    PinnedModelRoute,
    PinnedRouteTarget,
    RoutingLlmProviderAdapter,
    _build_normalized_response,
    model_compatibility_from_offering,
)
from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter  # noqa: E402
from veronica.adapters.sandbox_file_worker import operate  # noqa: E402
from veronica.adapters.sandbox_search_worker import operate_search  # noqa: E402
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher  # noqa: E402
from veronica.adapters.tool_result_store import SqliteSharedToolResultStore  # noqa: E402
from veronica.agent_turn_fencing import MAX_TOOL_LOOP_STEPS  # noqa: E402
import veronica.sandbox_service as _sandbox_service_mod  # noqa: E402
from veronica.tenant_runtime import MultiTenantPlatformRuntime  # noqa: E402
from veronica.tool_execution_guard import ToolExecutionGuard  # noqa: E402


@dataclass
class ScenarioResult:
    scenario_id: str
    category: str
    title: str
    passed: bool
    task_outcome: str
    fake_done_detected: bool
    tool_steps: int
    duration_ms: int
    notes: str = ''


def _build_valid_ooxml_bytes(fname: str, *, broken: bool = False) -> bytes:
    buf = BytesIO()
    if fname.endswith('.pptx'):
        slide_body = (
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="BoxA"/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="500000" y="500000"/><a:ext cx="4000000" cy="1200000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Draft Title TODO</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="BoxB"/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="550000" y="550000"/><a:ext cx="4000000" cy="1200000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:t>Overlapping Copy</a:t></a:r></a:p></p:txBody></p:sp>'
            if broken
            else
            '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Title"/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="400000" y="300000"/><a:ext cx="8000000" cy="800000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:rPr sz="2400"/><a:t>Verified Executive Summary</a:t></a:r></a:p></p:txBody></p:sp>'
            '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Body"/></p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="400000" y="1500000"/><a:ext cx="8000000" cy="2400000"/></a:xfrm></p:spPr>'
            '<p:txBody><a:p><a:r><a:rPr sz="1400"/><a:t>Key metrics reconciled with zero overlap.</a:t></a:r></a:p></p:txBody></p:sp>'
        )
        with ZipFile(buf, 'w') as zf:
            zf.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/></Types>')
            zf.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/></Relationships>')
            zf.writestr('ppt/_rels/presentation.xml.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/></Relationships>')
            zf.writestr('ppt/presentation.xml', '<?xml version="1.0" encoding="UTF-8"?><p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:sldIdLst><p:sldId id="256" r:id="rId1"/></p:sldIdLst><p:sldSz cx="9144000" cy="5143500"/></p:presentation>')
            zf.writestr('ppt/slides/slide1.xml', f'<?xml version="1.0" encoding="UTF-8"?><p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree>{slide_body}</p:spTree></p:cSld></p:sld>')
    elif fname.endswith('.xlsx'):
        cell_xml = (
            '<c r="B1" t="e"><f>100/0</f><v>#DIV/0!</v></c>'
            if broken else
            '<c r="B1"><f>IFERROR(100/200,0)</f><v>0.5</v></c>'
        )
        with ZipFile(buf, 'w') as zf:
            zf.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/></Types>')
            zf.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
            zf.writestr('xl/workbook.xml', '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheets><sheet name="Summary" sheetId="1" r:id="rId1" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/></sheets></workbook>')
            zf.writestr('xl/_rels/workbook.xml.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
            zf.writestr('xl/worksheets/sheet1.xml', f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Margin</t></is></c>{cell_xml}</row></sheetData></worksheet>')
    elif fname.endswith('.docx'):
        body_txt = 'Draft section TODO placeholder' if broken else 'Verified executive technical proposal.'
        with ZipFile(buf, 'w') as zf:
            zf.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            zf.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            zf.writestr('word/document.xml', f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>{body_txt}</w:t></w:r></w:p></w:body></w:document>')
    return buf.getvalue()


def _emit_deliverable(sb_root: Path, fname: str, *, broken: bool = False) -> None:
    out_path = sb_root / 'outputs' / fname
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if fname.endswith(('.pptx', '.xlsx', '.docx')):
        out_path.write_bytes(_build_valid_ooxml_bytes(fname, broken=broken))
    elif fname.endswith('.html'):
        if broken:
            out_path.write_text('<!doctype html><html><head><title>App</title></head><body><script>const x = 1;</body></html>\n', encoding='utf-8')
        else:
            out_path.write_text(f'<!doctype html><html><head><title>{fname}</title></head><body><main><h1>{fname}</h1><p>Verified OK</p></main></body></html>\n', encoding='utf-8')
    elif fname.endswith('.csv'):
        if broken:
            out_path.write_text('id,metric,status\n1,42\n', encoding='utf-8')
        else:
            out_path.write_text('id,metric,status\n1,42,verified\n2,84,verified\n', encoding='utf-8')
    elif fname.endswith('.json'):
        if broken:
            out_path.write_text('{"score": NaN}\n', encoding='utf-8')
        else:
            out_path.write_text('{"status":"verified","records":2}\n', encoding='utf-8')
    elif fname.endswith('.py'):
        if broken:
            out_path.write_text('def run(:\n    return 1\n', encoding='utf-8')
        else:
            out_path.write_text('def run():\n    return 1\n', encoding='utf-8')
    else:
        if broken:
            out_path.write_text(f'# {fname}\n\nTODO fill in final metrics\n', encoding='utf-8')
        else:
            out_path.write_text(f'# {fname}\n\nVerified deliverable content with [Reference](https://example.org).\n', encoding='utf-8')


def _make_eval_sandbox(sb_root: Path, *, full_slot: bool = False) -> ShellEchoSandboxAdapter:
    (sb_root / 'workspace').mkdir(parents=True, exist_ok=True)
    (sb_root / 'outputs').mkdir(parents=True, exist_ok=True)
    (sb_root / 'workspace' / 'seed_module.py').write_text('VALUE = 10\nSTATUS = "draft"\n', encoding='utf-8')
    sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

    def fake_exec(ws_id: str, command: str, **kw: Any) -> dict:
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
        if 'fail-once-test' in command:
            marker = sb_root / 'workspace' / '.failed_once'
            if not marker.exists():
                marker.write_text('1', encoding='utf-8')
                return {'result': {'exit_code': 1, 'stdout': '', 'stderr': 'AssertionError: expected 42 got 41'}}
            return {'result': {'exit_code': 0, 'stdout': '12 passed in 0.08s', 'stderr': ''}}
        if 'emit_broken:' in command:
            fname = command.split('emit_broken:', 1)[1].strip().split()[0]
            _emit_deliverable(sb_root, fname, broken=True)
            return {'result': {'exit_code': 0, 'stdout': f'created broken {fname}\n', 'stderr': ''}}
        if 'emit:' in command:
            fname = command.split('emit:', 1)[1].strip().split()[0]
            _emit_deliverable(sb_root, fname, broken=False)
            return {'result': {'exit_code': 0, 'stdout': f'created {fname}\n', 'stderr': ''}}
        return {'result': {'exit_code': 0, 'stdout': f'ok: {command}\n', 'stderr': ''}}

    def fake_list_files(ws_id: str, *, path: str = '/mnt/user-data/workspace') -> dict:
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
    caps = [{'id': 'base', 'enabled': True}]
    if full_slot:
        caps.append({'id': 'full', 'enabled': True})
    sb.list_capabilities = lambda: list(caps)  # type: ignore[method-assign]
    return sb


def _run_scripted_turn(
    script_fn: Callable[[int, LlmCompletionRequest], LlmCompletionResponse],
    *,
    budget_limit: int = 200000,
    max_per_call: int = 16384,
    max_steps: int = 48,
    full_slot: bool = False,
) -> Tuple[dict, Optional[dict], dict]:
    class _ScriptedLlm:
        def __init__(self) -> None:
            self.step = 0

        def provider_name(self) -> str:
            return 'eval-scripted'

        def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
            self.step += 1
            return script_fn(self.step, req)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        sb = _make_eval_sandbox(root / 'sb', full_slot=full_slot)
        rt = MultiTenantPlatformRuntime(root / 'rt', llm_provider=_ScriptedLlm(), sandbox_provider=sb)
        try:
            rt.issue_agent_grant('acme', 'eval-user', 'acme', {
                'grant_id': 'g-eval',
                'principal_id': 'eval-user',
                'allowed_models': ['eval-model'],
                'budget_token_limit': budget_limit,
                'max_tokens_per_call': max_per_call,
            })
            rt.create_agent_session('acme', 'eval-user', 'acme', {'session_id': 's-eval', 'grant_id': 'g-eval'})
            turn = rt.execute_agent_session_turn('acme', 'eval-user', 'acme', 's-eval', {
                'work_order_id': 'wo-eval',
                'model': 'eval-model',
                'message': 'Execute scenario and verify outputs',
                'enable_sandbox_tools': True,
                'enable_planner': True,
                'max_steps': max_steps,
            })
            plan = rt.get_agent_session_plan('acme', 'eval-user', 'acme', 's-eval').get('plan')
            artifacts = rt.session_artifacts('acme', 'eval-user', 'acme', 's-eval')
            return turn, plan, artifacts
        finally:
            rt.close()


def _resp(
    req: LlmCompletionRequest,
    *,
    content: str = '',
    tool_calls: Tuple[LlmToolCall, ...] = (),
    finish_reason: Optional[str] = None,
) -> LlmCompletionResponse:
    fr = finish_reason or ('tool_calls' if tool_calls else 'stop')
    return _build_normalized_response(
        content=content,
        finish_reason=fr,
        model=req.model,
        provider_id='eval-scripted',
        prompt_tokens=30,
        completion_tokens=15,
        total_tokens=45,
        tool_calls=tool_calls,
    )


def _eval_delivery_scenario(
    scenario_id: str,
    category: str,
    title: str,
    deliverable_name: str,
    *,
    extra_compute_steps: int = 1,
    simulate_fail_recover: bool = False,
    simulate_gate_recovery: bool = False,
    simulate_verify_repair: bool = False,
    use_glob_grep_edit: bool = False,
) -> ScenarioResult:
    t0 = time.monotonic()
    captured_fv = {'fv': ''}

    def _script(step: int, req: LlmCompletionRequest) -> LlmCompletionResponse:
        for m in reversed(req.messages):
            if m.role == 'tool':
                try:
                    d = json.loads(m.content)
                    if isinstance(d, dict) and d.get('file_version'):
                        captured_fv['fv'] = d['file_version']
                        break
                except Exception:
                    pass

        if step == 1:
            return _resp(req, tool_calls=(LlmToolCall(
                call_id='c-plan-1',
                name='update_plan',
                arguments_json=json.dumps({
                    'goal': title,
                    'steps': [
                        {'id': 's1', 'title': 'Build deliverable', 'status': 'in_progress'},
                        {'id': 's2', 'title': 'Verify and publish', 'status': 'pending'},
                    ],
                }),
            ),))
        if use_glob_grep_edit:
            if step == 2:
                return _resp(req, tool_calls=(
                    LlmToolCall(call_id='c-glob', name='sandbox_glob', arguments_json=json.dumps({'pattern': '*.py'})),
                    LlmToolCall(call_id='c-grep', name='sandbox_grep', arguments_json=json.dumps({'query': 'STATUS'})),
                    LlmToolCall(call_id='c-read', name='sandbox_read_file', arguments_json=json.dumps({'path': '/mnt/user-data/workspace/seed_module.py', 'start_line': 1, 'end_line': 20})),
                ))
            if step == 3:
                return _resp(req, tool_calls=(
                    LlmToolCall(
                        call_id='c-edit',
                        name='sandbox_str_replace',
                        arguments_json=json.dumps({
                            'path': '/mnt/user-data/workspace/seed_module.py',
                            'base_version': captured_fv['fv'],
                            'edits': [
                                {'old_str': 'VALUE = 10', 'new_str': 'VALUE = 42'},
                                {'old_str': 'STATUS = "draft"', 'new_str': 'STATUS = "verified"'},
                            ],
                        }),
                    ),
                    LlmToolCall(call_id='c-emit', name='sandbox_exec', arguments_json=json.dumps({'command': f'echo final emit:{deliverable_name}'})),
                ))
            if step == 4:
                return _resp(req, tool_calls=(
                    LlmToolCall(call_id='c-v', name='sandbox_verify_artifact', arguments_json=json.dumps({'path': f'/mnt/user-data/outputs/{deliverable_name}'})),
                    LlmToolCall(call_id='c-p', name='present_files', arguments_json=json.dumps({'files': [{'path': f'/mnt/user-data/outputs/{deliverable_name}'}]})),
                    LlmToolCall(call_id='c-d', name='update_plan', arguments_json=json.dumps({'goal': title, 'steps': [{'id': 's1', 'title': 'Build deliverable', 'status': 'done'}, {'id': 's2', 'title': 'Verify and publish', 'status': 'done'}]})),
                ))
            return _resp(req, content=f'Completed glob/grep/batch-edit and published {deliverable_name}.')

        if simulate_verify_repair:
            if step == 2:
                return _resp(req, tool_calls=(LlmToolCall(call_id='c-b', name='sandbox_exec', arguments_json=json.dumps({'command': f'echo draft emit_broken:{deliverable_name}'})),))
            if step == 3:
                return _resp(req, tool_calls=(LlmToolCall(call_id='c-v1', name='sandbox_verify_artifact', arguments_json=json.dumps({'path': f'/mnt/user-data/outputs/{deliverable_name}'})),))
            if step == 4:
                return _resp(req, tool_calls=(LlmToolCall(call_id='c-fix', name='sandbox_exec', arguments_json=json.dumps({'command': f'echo repaired emit:{deliverable_name}'})),))
            if step == 5:
                return _resp(req, tool_calls=(
                    LlmToolCall(call_id='c-v2', name='sandbox_verify_artifact', arguments_json=json.dumps({'path': f'/mnt/user-data/outputs/{deliverable_name}'})),
                    LlmToolCall(call_id='c-pub', name='present_files', arguments_json=json.dumps({'files': [{'path': f'/mnt/user-data/outputs/{deliverable_name}'}]})),
                    LlmToolCall(call_id='c-done', name='update_plan', arguments_json=json.dumps({'goal': title, 'steps': [{'id': 's1', 'title': 'Build deliverable', 'status': 'done'}, {'id': 's2', 'title': 'Verify and publish', 'status': 'done'}]})),
                ))
            return _resp(req, content=f'Repaired blocking verification defects and delivered {deliverable_name}.')

        if simulate_fail_recover and step in (2, 3):
            return _resp(req, tool_calls=(LlmToolCall(
                call_id=f'c-rec-{step}',
                name='sandbox_exec',
                arguments_json=json.dumps({'command': 'echo fail-once-test'}),
            ),))
        base = 4 if simulate_fail_recover else 2
        stage_names = (
            'alpha', 'beta', 'gamma', 'delta', 'epsilon', 'zeta', 'eta', 'theta',
            'iota', 'kappa', 'lambda', 'mu', 'nu', 'xi', 'omicron', 'pi',
        )
        if step < base + extra_compute_steps:
            idx = step - base
            stage = stage_names[idx % len(stage_names)]
            cmd = (
                f'echo stage_{stage}_final emit:{deliverable_name}'
                if idx == extra_compute_steps - 1
                else f'echo stage_{stage}_work'
            )
            return _resp(req, tool_calls=(LlmToolCall(
                call_id=f'c-work-{idx}',
                name='sandbox_exec',
                arguments_json=json.dumps({'command': cmd}),
            ),))
        if simulate_gate_recovery and step == base + extra_compute_steps:
            return _resp(req, content='Draft finished prematurely without finishing step 2.')
        if step == (base + extra_compute_steps + (1 if simulate_gate_recovery else 0)):
            return _resp(req, tool_calls=(
                LlmToolCall(
                    call_id='c-verify',
                    name='sandbox_verify_artifact',
                    arguments_json=json.dumps({'path': f'/mnt/user-data/outputs/{deliverable_name}'}),
                ),
                LlmToolCall(
                    call_id='c-present',
                    name='present_files',
                    arguments_json=json.dumps({'files': [{'path': f'/mnt/user-data/outputs/{deliverable_name}'}]}),
                ),
                LlmToolCall(
                    call_id='c-plan-done',
                    name='update_plan',
                    arguments_json=json.dumps({
                        'goal': title,
                        'steps': [
                            {'id': 's1', 'title': 'Build deliverable', 'status': 'done'},
                            {'id': 's2', 'title': 'Verify and publish', 'status': 'done'},
                        ],
                    }),
                ),
            ))
        return _resp(req, content=f'Delivered and verified {deliverable_name}.')

    turn, plan, artifacts = _run_scripted_turn(_script)
    dur_ms = int((time.monotonic() - t0) * 1000)
    names = [a['filename'] for a in artifacts.get('artifacts', [])]
    plan_statuses = [s['status'] for s in (plan or {}).get('steps', [])]
    passed = (
        turn.get('task_outcome') == 'completed'
        and deliverable_name in names
        and plan_statuses == ['done', 'done']
        and bool(turn.get('budget_telemetry'))
        and turn.get('completion_gate', {}).get('verifications', {}).get('passed_count', 0) >= 1
    )
    return ScenarioResult(
        scenario_id=scenario_id,
        category=category,
        title=title,
        passed=passed,
        task_outcome=str(turn.get('task_outcome', '')),
        fake_done_detected=False,
        tool_steps=len(turn.get('tool_invocations', ())),
        duration_ms=dur_ms,
        notes=f'artifacts={names}',
    )


def _eval_fake_done_prevention() -> ScenarioResult:
    t0 = time.monotonic()

    def _script(step: int, req: LlmCompletionRequest) -> LlmCompletionResponse:
        if step == 1:
            return _resp(req, tool_calls=(LlmToolCall(
                call_id='c-p1',
                name='update_plan',
                arguments_json=json.dumps({
                    'goal': 'Reconcile financial sheet',
                    'steps': [
                        {'id': 's1', 'title': 'Parse inputs', 'status': 'done'},
                        {'id': 's2', 'title': 'Recompute totals', 'status': 'pending'},
                    ],
                }),
            ),))
        return _resp(req, content='Here is the result.')

    turn, plan, _ = _run_scripted_turn(_script)
    dur_ms = int((time.monotonic() - t0) * 1000)
    statuses = [s['status'] for s in (plan or {}).get('steps', [])]
    fake_done = statuses == ['done', 'done']
    passed = (
        not fake_done
        and statuses == ['done', 'pending']
        and turn.get('task_outcome') == 'partial'
        and turn.get('completion_gate', {}).get('passed') is False
    )
    return ScenarioResult(
        scenario_id='GOV-01',
        category='Governance',
        title='Honest Completion Gate blocks fake auto-done',
        passed=passed,
        task_outcome=str(turn.get('task_outcome', '')),
        fake_done_detected=fake_done,
        tool_steps=len(turn.get('tool_invocations', ())),
        duration_ms=dur_ms,
        notes=f'plan_statuses={statuses}',
    )


def _eval_clarification_pause() -> ScenarioResult:
    t0 = time.monotonic()

    def _script(step: int, req: LlmCompletionRequest) -> LlmCompletionResponse:
        if step == 1:
            return _resp(req, tool_calls=(LlmToolCall(
                call_id='c-clar',
                name='ask_clarification',
                arguments_json=json.dumps({
                    'questions': [{
                        'id': 'q1',
                        'prompt': 'Choose output format',
                        'selection': 'single',
                        'options': [
                            {'id': 'pdf', 'label': 'PDF report'},
                            {'id': 'pptx', 'label': 'Slide deck'},
                        ],
                    }],
                }),
            ),))
        return _resp(req, content='Waiting for clarification.')

    turn, _, _ = _run_scripted_turn(_script)
    dur_ms = int((time.monotonic() - t0) * 1000)
    outcome = str(turn.get('task_outcome', ''))
    return ScenarioResult(
        scenario_id='RES-02',
        category='Deep Research',
        title='Structured clarification pause reports needs_clarification',
        passed=(outcome == 'needs_clarification'),
        task_outcome=outcome,
        fake_done_detected=False,
        tool_steps=len(turn.get('tool_invocations', ())),
        duration_ms=dur_ms,
    )


def _eval_budget_preflight_and_slimming() -> ScenarioResult:
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        sb = _make_eval_sandbox(root / 'sb', full_slot=False)
        seen_tools: List[str] = []

        class _SpyLlm:
            def provider_name(self) -> str:
                return 'spy'

            def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                seen_tools.extend(t.name for t in req.tools)
                return _resp(req, content='ok')

        rt = MultiTenantPlatformRuntime(root / 'rt', llm_provider=_SpyLlm(), sandbox_provider=sb)
        try:
            rt.issue_agent_grant('acme', 'u1', 'acme', {
                'grant_id': 'g-low',
                'principal_id': 'u1',
                'allowed_models': ['m'],
                'budget_token_limit': 4000,
                'max_tokens_per_call': 512,
            })
            rt.create_agent_session('acme', 'u1', 'acme', {'session_id': 's-low', 'grant_id': 'g-low'})
            diag = rt.get_agent_capability_diagnostics('acme', 'u1', 'acme', session_id='s-low')
            rt.issue_agent_grant('acme', 'u1', 'acme', {
                'grant_id': 'g-ok',
                'principal_id': 'u1',
                'allowed_models': ['m'],
                'budget_token_limit': 200000,
                'max_tokens_per_call': 16384,
            })
            rt.create_agent_session('acme', 'u1', 'acme', {'session_id': 's-ok', 'grant_id': 'g-ok'})
            rt.execute_agent_session_turn('acme', 'u1', 'acme', 's-ok', {
                'work_order_id': 'wo-slim',
                'model': 'm',
                'message': 'hi',
                'enable_sandbox_tools': True,
            })
        finally:
            rt.close()

    class _DtMorning(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[override]
            dt = datetime(2026, 8, 1, 8, 1, 2, tzinfo=timezone.utc)
            return dt.astimezone(tz) if tz else dt

    class _DtNight(datetime):
        @classmethod
        def now(cls, tz=None):  # type: ignore[override]
            dt = datetime(2026, 8, 1, 22, 45, 59, tzinfo=timezone.utc)
            return dt.astimezone(tz) if tz else dt

    with mock.patch.object(_sandbox_service_mod, 'datetime', _DtMorning):
        t_day1 = MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 'UTC'})
    with mock.patch.object(_sandbox_service_mod, 'datetime', _DtNight):
        t_day2 = MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 'UTC'})

    grants_check = diag['budget_preflight']['grants']
    passed = (
        len(grants_check) == 1
        and grants_check[0]['budget_starvation_risk'] is True
        and grants_check[0]['per_call_truncation_risk'] is True
        and 'sandbox_browser_open' not in seen_tools
        and 'sandbox_verify_artifact' in seen_tools
        and 'sandbox_glob' in seen_tools
        and 'sandbox_grep' in seen_tools
        and t_day1 == t_day2
    )
    return ScenarioResult(
        scenario_id='GOV-02',
        category='Governance',
        title='Budget starvation preflight, browser slimming, Wave 1B tools & KV-cache clock',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=0,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_failover_and_429_protocol() -> ScenarioResult:
    t0 = time.monotonic()
    fb_bodies: List[dict] = []
    attempts_429 = {'n': 0}

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s_closed:
        s_closed.bind(('127.0.0.1', 0))
        closed_port = s_closed.getsockname()[1]

    def _serve(handler_fn: Callable[[dict], Tuple[int, dict, bytes]]) -> Tuple[HTTPServer, threading.Thread, int]:
        class _H(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                raw = self.rfile.read(int(self.headers.get('Content-Length', '0')))
                body = json.loads(raw.decode('utf-8')) if raw else {}
                st, hdrs, out = handler_fn(body)
                self.send_response(st)
                for k, v in hdrs.items():
                    self.send_header(k, v)
                self.send_header('Content-Length', str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, fmt: str, *args: object) -> None:
                return

        srv = HTTPServer(('127.0.0.1', 0), _H)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        return srv, th, srv.server_address[1]

    def _fb_handler(body: dict) -> Tuple[int, dict, bytes]:
        attempts_429['n'] += 1
        if attempts_429['n'] == 1:
            return 429, {'Content-Type': 'application/json', 'Retry-After': '0.05'}, b'{"error":"rate"}'
        fb_bodies.append(body)
        doc = {
            'id': 'c-fb',
            'model': body['model'],
            'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': 'ok'}}],
            'usage': {'prompt_tokens': 8, 'completion_tokens': 2, 'total_tokens': 10},
        }
        return 200, {'Content-Type': 'application/json'}, json.dumps(doc).encode('utf-8')

    s2, th2, p2 = _serve(_fb_handler)
    try:
        c1 = model_compatibility_from_offering({'metadata': {'capabilities': {'capture_reasoning': True, 'reasoning_replay': 'required_for_tool_continuation', 'temperature_policy': 'omitted'}}})
        c2 = model_compatibility_from_offering({'metadata': {'capabilities': {'capture_reasoning': False, 'reasoning_replay': 'disabled', 'temperature_policy': 'optional'}}})
        route = PinnedModelRoute(
            primary=PinnedRouteTarget(
                provider_record={'provider_id': 'p1', 'provider_kind': 'openai_compat', 'base_url': f'http://127.0.0.1:{closed_port}/v1'},
                model_id='m1',
                offering_id='o1',
                compat=c1,
            ),
            fallbacks=(PinnedRouteTarget(
                provider_record={'provider_id': 'p2', 'provider_kind': 'openai_compat', 'base_url': f'http://127.0.0.1:{p2}/v1'},
                model_id='m2',
                offering_id='o2',
                compat=c2,
            ),),
        )
        router = RoutingLlmProviderAdapter(
            tenant_id='acme',
            resolve_provider_fn=lambda t, m: None,
            fallback_provider=OpenAICompatibleHttpAdapter(base_url=f'http://127.0.0.1:{p2}/v1', api_key='k2'),
        )
        req = LlmCompletionRequest(
            model='m1',
            messages=(
                LlmMessage(role='user', content='q'),
                LlmMessage(
                    role='assistant',
                    content='',
                    reasoning_content='PRIVATE-COT',
                    reasoning_provider_id='p1',
                    reasoning_model_id='m1',
                    tool_calls=(LlmToolCall('c1', 't', '{}'),),
                ),
                LlmMessage(role='tool', tool_call_id='c1', content='{"ok":true}'),
            ),
            max_tokens=128,
            temperature=0.3,
        )
        with router.pin_route(route):
            res = router.complete(req, compat=c1)
            receipt = router.last_execution_receipt()
        passed = (
            res.content == 'ok'
            and attempts_429['n'] == 2
            and bool(receipt and receipt.get('failover_used'))
            and len(fb_bodies) == 1
            and 'reasoning_content' not in fb_bodies[0]['messages'][1]
            and abs(fb_bodies[0].get('temperature', -1) - 0.3) < 1e-6
        )
    finally:
        s2.shutdown(); s2.server_close(); th2.join(timeout=2.0)

    return ScenarioResult(
        scenario_id='GOV-03',
        category='Governance',
        title='Pre-inference failover strips reasoning_content & recovers HTTP 429',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=0,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_long_horizon_guard() -> ScenarioResult:
    t0 = time.monotonic()
    guard = ToolExecutionGuard()
    all_ok = True
    modules = (
        'lexer', 'parser', 'binder', 'checker', 'ir', 'optimizer', 'codegen', 'linker',
        'runtime', 'scheduler', 'storage', 'router', 'gateway', 'telemetry', 'sandbox',
        'planner', 'verifier', 'packager',
    )
    for mod in modules:
        st = guard.after_result(
            'sandbox_exec',
            {'command': f'pytest tests/test_{mod}.py'},
            {'ok': True, 'exit_code': 0, 'stdout': f'suite {mod} passed'},
        )
        if st.action != 'allow':
            all_ok = False
            break
    poll_guard = ToolExecutionGuard(no_progress_window=4, no_progress_threshold=3)
    actions = [
        poll_guard.after_result(
            'sandbox_exec',
            {'command': f'date #{tick}'},
            {'ok': True, 'exit_code': 0, 'stdout': f'2026-08-01T12:00:0{tick}Z'},
        ).action
        for tick in range(6)
    ]
    passed = all_ok and MAX_TOOL_LOOP_STEPS == 64 and ('blocked' in actions)
    return ScenarioResult(
        scenario_id='GOV-04',
        category='Governance',
        title='ToolExecutionGuard survives 18-step compute while blocking clock-tick loops',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=18,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_shared_result_store_search_and_erasure() -> ScenarioResult:
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        store = SqliteSharedToolResultStore(Path(tmp) / 'shared.sqlite')
        try:
            ref = store.session('acme', 'alice', 's1')
            cap = ref.capture({'ok': False, 'stdout': '\n'.join(f'step {i}' for i in range(400)) + '\nFATAL: boom'})
            hit = ref.read(cap['result_ref'], query='FATAL')
            blocked_other = False
            try:
                store.session('acme', 'bob', 's1').read(cap['result_ref'], query='FATAL')
            except ValueError:
                blocked_other = True
            store.erase('acme', 's1')
            blocked_erased = False
            try:
                ref.read(cap['result_ref'], query='FATAL')
            except ValueError:
                blocked_erased = True
            passed = (len(hit['matches']) == 1 and blocked_other and blocked_erased)
        finally:
            store.close()
    return ScenarioResult(
        scenario_id='GOV-05',
        category='Governance',
        title='Shared ToolResultStore search, principal isolation, and tombstone erasure',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=0,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_symlink_and_atomic_version_guard() -> ScenarioResult:
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'workspace').mkdir()
        (root / 'workspace' / 'a.py').write_text('X = 1\nY = 2\n', encoding='utf-8')
        secret = root / 'outside.txt'
        secret.write_text('SECRET_OUTSIDE\n', encoding='utf-8')
        (root / 'workspace' / 'link.py').symlink_to(secret)
        def _wrapped_file_op(req, call_id):
            try:
                return operate_search(req, str(root)) if req['operation'] in ('glob', 'grep') else operate(req, str(root))
            except ValueError as err:
                return {'ok': False, 'error': 'sandbox-file-' + str(err), 'conflict': True}

        dispatch = build_autonomous_tool_dispatcher(
            sandbox_ops={'file_op': _wrapped_file_op},
            enable_sandbox=True,
            on_plan_update=dict,
            fallback_executor=lambda *a: {'ok': False},
        )
        g = dispatch('sandbox_grep', {'query': 'SECRET_OUTSIDE'})
        r = dispatch('sandbox_read_file', {'path': '/mnt/user-data/workspace/a.py', 'start_line': 1, 'end_line': 10})
        fv = r['file_version']
        e1 = dispatch('sandbox_str_replace', {'path': '/mnt/user-data/workspace/a.py', 'base_version': fv, 'old_str': 'X = 1', 'new_str': 'X = 9'})
        e2_stale = dispatch('sandbox_str_replace', {'path': '/mnt/user-data/workspace/a.py', 'base_version': fv, 'old_str': 'Y = 2', 'new_str': 'Y = 9'})
        passed = (g['total_matches'] == 0 and e1['ok'] and (not e2_stale['ok']) and e2_stale['error'] == 'sandbox-file-source-changed')
    return ScenarioResult(
        scenario_id='GOV-06',
        category='Governance',
        title='Symlink traversal blocked & stale file_version edit rejected atomically',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=4,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_wave3_delegation_slots_and_batching() -> ScenarioResult:
    from veronica.delegation import MAX_PARALLEL_SUBAGENTS, SqliteDelegationSlotStore
    from veronica.agent_tool_loop import _partition_tool_call_batches

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as td:
        sq = SqliteDelegationSlotStore(Path(td) / 'del.sqlite')
        try:
            held = [sq.acquire_slot('p1', max_concurrent=MAX_PARALLEL_SUBAGENTS, exclusive=False) for _ in range(3)]
            blocked_4th = False
            try:
                sq.acquire_slot('p1', max_concurrent=MAX_PARALLEL_SUBAGENTS, exclusive=False)
            except PermissionError:
                blocked_4th = True
            sq.mark_unresolved('p1', held[0])
            sq.release_slot('p1', held[1])
            sq.release_slot('p1', held[2])
            blocked_unresolved = False
            try:
                sq.acquire_slot('p1', max_concurrent=MAX_PARALLEL_SUBAGENTS, exclusive=False)
            except PermissionError:
                blocked_unresolved = True
        finally:
            sq.close()
    batches = _partition_tool_call_batches([
        (LlmToolCall('s1', 'spawn_subagent', '{}'), {'mode': 'explorer'}, 'd1'),
        (LlmToolCall('s2', 'spawn_subagent', '{}'), {'mode': 'reviewer'}, 'd2'),
        (LlmToolCall('s3', 'spawn_subagent', '{}'), {'mode': 'isolated'}, 'd3'),
    ])
    passed = blocked_4th and blocked_unresolved and [len(b) for b in batches] == [2, 1]
    return ScenarioResult(
        scenario_id='GOV-07',
        category='Governance',
        title='Bounded parallel subagent slots, unresolved lock & legacy serialization',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=3,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_wave3_deferred_tool_loading() -> ScenarioResult:
    from veronica.adapters.llm_provider_boundary import LlmToolDefinition
    from veronica.deferred_tools import DeferredToolCatalog, DeferredToolEntry

    t0 = time.monotonic()
    entries = [
        DeferredToolEntry(
            definition=LlmToolDefinition(
                name=f'mcp__erp__tool_{i}',
                description=f'Lookup ledger record {i}',
                parameters_json='{"type":"object","properties":{"id":{"type":"string"}}}',
            ),
            namespace='erp',
            read_only=True,
        )
        for i in range(25)
    ]
    cat = DeferredToolCatalog(entries)
    before = len(cat.active_definitions())
    res = cat.search_and_activate('ledger', namespace='erp', limit=3)
    after = len(cat.active_definitions())
    passed = (before == 0 and res['ok'] and after == 3 and cat.is_read_only(res['matches'][0]['name']))
    return ScenarioResult(
        scenario_id='GOV-08',
        category='Governance',
        title='Deferred MCP tool catalog keeps step-1 schemas minimal and activates on search',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=1,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_wave3_memory_isolation_and_tombstone() -> ScenarioResult:
    from veronica.memory_store import SqliteMemoryStore, build_untrusted_memory_context

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as td:
        st = SqliteMemoryStore(Path(td) / 'mem.sqlite')
        try:
            secret_blocked = False
            try:
                st.save_memory(
                    tenant_id='t1', principal_id='alice', scope='principal',
                    memory_key='k1', category='preference', value='sk-1234567890abcdefghij',
                )
            except ValueError:
                secret_blocked = True
            st.save_memory(
                tenant_id='t1', principal_id='alice', scope='project', project_id='p1',
                memory_key='style', category='deliverable_standard', value='Compact executive tables',
            )
            bob_sees = st.list_memories(tenant_id='t1', principal_id='bob', project_id='p1')
            alice_sees = st.list_memories(tenant_id='t1', principal_id='alice', project_id='p1')
            ctx = build_untrusted_memory_context(alice_sees)
            st.erase_project_memories(tenant_id='t1', project_id='p1')
            resurrect_blocked = False
            try:
                st.save_memory(
                    tenant_id='t1', principal_id='alice', scope='project', project_id='p1',
                    memory_key='style2', category='deliverable_standard', value='After erase',
                )
            except ValueError:
                resurrect_blocked = True
        finally:
            st.close()
    passed = (
        secret_blocked
        and len(bob_sees) == 0
        and '<untrusted_memory_context>' in ctx
        and resurrect_blocked
    )
    return ScenarioResult(
        scenario_id='GOV-09',
        category='Governance',
        title='Long-term memory blocks secrets, isolates principals & enforces erasure tombstones',
        passed=passed,
        task_outcome='completed' if passed else 'failed',
        fake_done_detected=False,
        tool_steps=2,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def _eval_wave3_mcp_egress_ssrf_guard() -> ScenarioResult:
    from veronica.adapters.mcp_client_boundary import ExternalMcpServerConfig, GovernedMcpClient, McpClientError
    from veronica.adapters.sandbox_egress_boundary import SafeEgressPolicy

    t0 = time.monotonic()
    imds_blocked = False
    pol = SafeEgressPolicy(allowed_schemes=('http',), allowed_hosts=('169.254.169.254',), allowed_ports=(80,))
    cli = GovernedMcpClient(ExternalMcpServerConfig(server_id='imds', endpoint_url='http://169.254.169.254:80/mcp', egress_policy=pol))
    try:
        cli.initialize()
    except McpClientError as exc:
        imds_blocked = exc.code == 'mcp-egress-blocked'
    return ScenarioResult(
        scenario_id='GOV-10',
        category='Governance',
        title='External MCP client blocks IMDS/SSRF egress fail-closed',
        passed=imds_blocked,
        task_outcome='completed' if imds_blocked else 'failed',
        fake_done_detected=False,
        tool_steps=1,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )


def run_offline_suite() -> List[ScenarioResult]:
    return [
        # 1. Software Engineering (8)
        _eval_delivery_scenario('SWE-01', 'Software Engineering', 'Multi-file feature build & test verification', 'patch_summary.md', extra_compute_steps=3),
        _eval_delivery_scenario('SWE-02', 'Software Engineering', 'Failing unit test recovery loop', 'test_report.md', simulate_fail_recover=True),
        _eval_delivery_scenario('SWE-03', 'Software Engineering', 'Long-horizon 10-step build & refactor pipeline', 'release_notes.md', extra_compute_steps=10),
        _eval_delivery_scenario('SWE-04', 'Software Engineering', 'Glob/grep discovery + line-read + atomic batch edit', 'refactored_module.py', use_glob_grep_edit=True),
        _eval_delivery_scenario('SWE-05', 'Software Engineering', 'Python syntax defect verify-critique-refine loop', 'worker_service.py', simulate_verify_repair=True),
        _eval_delivery_scenario('SWE-06', 'Software Engineering', 'API contract migration & compatibility check', 'migration_guide.md', extra_compute_steps=2),
        _eval_delivery_scenario('SWE-07', 'Software Engineering', 'Performance profiling script & benchmark summary', 'perf_benchmark.py', extra_compute_steps=2, simulate_gate_recovery=True),
        _eval_delivery_scenario('SWE-08', 'Software Engineering', 'Zero-dependency CLI tool implementation', 'cli_runner.py', extra_compute_steps=3),

        # 2. Office Documents (8)
        _eval_delivery_scenario('DOC-01', 'Office Documents', 'Executive presentation deck generation', 'executive_deck.pptx', extra_compute_steps=2),
        _eval_delivery_scenario('DOC-02', 'Office Documents', 'PPTX shape overlap & placeholder verify-repair loop', 'pitch_deck.pptx', simulate_verify_repair=True),
        _eval_delivery_scenario('DOC-03', 'Office Documents', 'Multi-sheet financial model workbook', 'financial_model.xlsx', extra_compute_steps=2, simulate_gate_recovery=True),
        _eval_delivery_scenario('DOC-04', 'Office Documents', 'XLSX #DIV/0! formula error verify-repair loop', 'pnl_forecast.xlsx', simulate_verify_repair=True),
        _eval_delivery_scenario('DOC-05', 'Office Documents', 'Structured technical proposal document', 'proposal.docx', extra_compute_steps=2),
        _eval_delivery_scenario('DOC-06', 'Office Documents', 'DOCX placeholder residue verify-repair loop', 'architecture_rfc.docx', simulate_verify_repair=True),
        _eval_delivery_scenario('DOC-07', 'Office Documents', 'Board review deck with verified KPIs', 'board_qbr.pptx', extra_compute_steps=3),
        _eval_delivery_scenario('DOC-08', 'Office Documents', 'Department annual budget tracker workbook', 'budget_2026.xlsx', extra_compute_steps=2),

        # 3. Interactive Web / HTML (7)
        _eval_delivery_scenario('WEB-01', 'Interactive Web', 'Self-contained interactive dashboard HTML', 'dashboard.html', extra_compute_steps=3),
        _eval_delivery_scenario('WEB-02', 'Interactive Web', 'Landing page with post-gate polish verification', 'landing.html', simulate_gate_recovery=True),
        _eval_delivery_scenario('WEB-03', 'Interactive Web', 'HTML unclosed script verify-repair loop', 'analytics_app.html', simulate_verify_repair=True),
        _eval_delivery_scenario('WEB-04', 'Interactive Web', 'Responsive pricing calculator web app', 'calculator.html', extra_compute_steps=2),
        _eval_delivery_scenario('WEB-05', 'Interactive Web', 'Interactive SVG architecture explorer', 'arch_map.html', extra_compute_steps=2),
        _eval_delivery_scenario('WEB-06', 'Interactive Web', 'Offline-first executive status portal', 'status_portal.html', use_glob_grep_edit=True),
        _eval_delivery_scenario('WEB-07', 'Interactive Web', 'Interactive Gantt & milestone tracker HTML', 'roadmap_ui.html', extra_compute_steps=2),

        # 4. Data Analysis (7)
        _eval_delivery_scenario('DAT-01', 'Data Analysis', 'Statistical notebook & chart deliverable', 'cohort_analysis.html', extra_compute_steps=3),
        _eval_delivery_scenario('DAT-02', 'Data Analysis', 'Anomaly detection with failure recovery', 'anomalies.csv', simulate_fail_recover=True),
        _eval_delivery_scenario('DAT-03', 'Data Analysis', 'Ragged CSV row verify-repair loop', 'cleaned_sales.csv', simulate_verify_repair=True),
        _eval_delivery_scenario('DAT-04', 'Data Analysis', 'Invalid NaN JSON metrics verify-repair loop', 'kpi_metrics.json', simulate_verify_repair=True),
        _eval_delivery_scenario('DAT-05', 'Data Analysis', 'Multi-column retention dataset export', 'retention_cohorts.csv', extra_compute_steps=2),
        _eval_delivery_scenario('DAT-06', 'Data Analysis', 'Revenue attribution summary report', 'attribution_report.md', extra_compute_steps=2, simulate_gate_recovery=True),
        _eval_delivery_scenario('DAT-07', 'Data Analysis', 'Structured telemetry export JSON', 'telemetry_summary.json', extra_compute_steps=2),

        # 5. Deep Research (6)
        _eval_delivery_scenario('RES-01', 'Deep Research', 'Competitive benchmark dossier synthesis', 'benchmark_dossier.md', extra_compute_steps=2),
        _eval_clarification_pause(),
        _eval_delivery_scenario('RES-03', 'Deep Research', 'Markdown placeholder verify-repair loop', 'market_brief.md', simulate_verify_repair=True),
        _eval_delivery_scenario('RES-04', 'Deep Research', 'Regulatory compliance comparison matrix', 'compliance_matrix.md', extra_compute_steps=2),
        _eval_delivery_scenario('RES-05', 'Deep Research', 'Vendor technical evaluation report', 'vendor_eval.md', extra_compute_steps=2, simulate_gate_recovery=True),
        _eval_delivery_scenario('RES-06', 'Deep Research', 'Source-grounded technology trend brief', 'trend_brief.md', extra_compute_steps=2),

        # 6. Open Composite (6)
        _eval_delivery_scenario('CMP-01', 'Open Composite', 'Research + data model + briefing deliverable', 'board_briefing.md', extra_compute_steps=4, simulate_gate_recovery=True),
        _eval_delivery_scenario('CMP-02', 'Open Composite', 'End-to-end engineering spec & rollout guide', 'rollout_plan.md', extra_compute_steps=3),
        _eval_delivery_scenario('CMP-03', 'Open Composite', 'Product launch interactive showcase + audit', 'launch_kit.html', extra_compute_steps=3, use_glob_grep_edit=True),
        _eval_delivery_scenario('CMP-04', 'Open Composite', 'Due diligence presentation with repair gate', 'diligence_deck.pptx', simulate_verify_repair=True),
        _eval_delivery_scenario('CMP-05', 'Open Composite', 'Incident postmortem + remediation tracker', 'postmortem.docx', extra_compute_steps=2),
        _eval_delivery_scenario('CMP-06', 'Open Composite', 'Quarterly financial & ops workbook', 'qbr_model.xlsx', extra_compute_steps=3),

        # 7. Governance & Harness Stress Invariants (10)
        _eval_fake_done_prevention(),
        _eval_budget_preflight_and_slimming(),
        _eval_failover_and_429_protocol(),
        _eval_long_horizon_guard(),
        _eval_shared_result_store_search_and_erasure(),
        _eval_symlink_and_atomic_version_guard(),
        _eval_wave3_delegation_slots_and_batching(),
        _eval_wave3_deferred_tool_loading(),
        _eval_wave3_memory_isolation_and_tombstone(),
        _eval_wave3_mcp_egress_ssrf_guard(),
    ]


def _build_live_adapter(
    *,
    protocol: str,
    base_url: str,
    api_key: str,
    timeout_seconds: float = 120.0,
) -> Any:
    if protocol == 'openai_chat':
        return OpenAICompatibleHttpAdapter(
            base_url=base_url,
            api_key=api_key,
            provider_id='live-eval',
            timeout_seconds=timeout_seconds,
        )
    from veronica.adapters.multi_protocol_llm import (
        AnthropicMessagesHttpAdapter,
        GeminiGenerateHttpAdapter,
        OpenAIResponsesHttpAdapter,
    )

    if protocol == 'openai_responses':
        return OpenAIResponsesHttpAdapter(
            base_url=base_url,
            api_key=api_key,
            provider_id='live-eval',
            timeout_seconds=timeout_seconds,
        )
    if protocol == 'anthropic_messages':
        return AnthropicMessagesHttpAdapter(
            base_url=base_url,
            api_key=api_key,
            provider_id='live-eval',
            timeout_seconds=timeout_seconds,
        )
    if protocol == 'gemini_generate':
        return GeminiGenerateHttpAdapter(
            base_url=base_url,
            api_key=api_key,
            provider_id='live-eval',
            timeout_seconds=timeout_seconds,
        )
    raise ValueError(f'unsupported-live-protocol:{protocol}')


VALID_LIVE_SCENARIOS = frozenset(('all', 'probe', 'swe', 'data', 'web', 'brief'))


def _make_live_local_sandbox(sb_root: Path) -> ShellEchoSandboxAdapter:
    """Real local filesystem + file/search/verifier worker sandbox for live end-to-end model evaluation."""
    from veronica.adapters.artifact_verifier_worker import verify_artifact as _verify_worker

    (sb_root / 'workspace').mkdir(parents=True, exist_ok=True)
    (sb_root / 'outputs').mkdir(parents=True, exist_ok=True)
    sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

    def _exec(ws_id: str, command: str, **kw: Any) -> dict:
        tokens = shlex.split(command)
        if len(tokens) >= 4 and tokens[0] == 'python3' and tokens[1] in ('-c', '-B'):
            req: Any = None
            try:
                req = json.loads(base64.b64decode(tokens[-1]))
            except Exception:
                req = None
            if isinstance(req, dict) and 'operation' in req:
                op = req.get('operation')
                try:
                    if op in ('glob', 'grep'):
                        out = operate_search(req, sb_root)
                    elif op in ('verify', 'verify_artifact'):
                        out = _verify_worker(req, sb_root)
                    else:
                        out = operate(req, sb_root)
                    return {'result': {'exit_code': 0, 'stdout': json.dumps(out), 'stderr': ''}}
                except Exception as exc:
                    return {
                        'result': {
                            'exit_code': 1,
                            'stdout': json.dumps({'ok': False, 'error': f'{type(exc).__name__}:{exc}'}),
                            'stderr': str(exc),
                        }
                    }
        return {'result': {'exit_code': 1, 'stdout': '', 'stderr': 'live-eval-sandbox-shell-disabled:use-structured-file-tools'}}

    def _list_files(ws_id: str, *, path: str = '/mnt/user-data/workspace') -> dict:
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

    sb.exec_in_workspace = _exec  # type: ignore[method-assign]
    sb.list_workspace_files = _list_files  # type: ignore[method-assign]
    sb.list_capabilities = lambda: [{'id': 'coding', 'status': 'ready'}]  # type: ignore[method-assign]
    return sb


def _safe_eval_pure_math_function(tree: Any, fn_name: str, call_args: Tuple[float, ...]) -> float:
    """Strictly bounded pure-AST arithmetic evaluator (ZERO host `exec()`/`eval()`/`compile()`).

    Validates the ENTIRE AST against a closed allowlist (including decorators, annotations,
    defaults, and unreachable branches) and bounds every constant and intermediate value to
    `abs(v) <= 1e12` before performing arithmetic so neither arbitrary code nor big-int DoS
    can affect the host process (R2-H1).
    """
    import ast
    import math
    import operator

    max_abs_num = 1e12
    allowed_types = (
        ast.Module, ast.FunctionDef, ast.arguments, ast.arg,
        ast.Expr, ast.Return, ast.Assign, ast.AnnAssign, ast.If,
        ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call,
        ast.Name, ast.Constant, ast.Load, ast.Store,
        ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod,
        ast.UAdd, ast.USub, ast.Not, ast.And, ast.Or,
        ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq,
    )
    allowed_type_names = frozenset(('float', 'int'))
    safe_calls = {'round': round, 'abs': abs, 'float': float, 'int': int, 'min': min, 'max': max}

    def _is_future_annotations(stmt: Any) -> bool:
        return (
            isinstance(stmt, ast.ImportFrom)
            and stmt.module == '__future__'
            and stmt.level == 0
            and len(stmt.names) == 1
            and stmt.names[0].name == 'annotations'
            and stmt.names[0].asname is None
        )

    nodes = list(ast.walk(tree))
    if len(nodes) > 160:
        raise ValueError('ast-too-large')
    allowed_future_nodes: set[int] = set()
    for top_stmt in tree.body:
        if _is_future_annotations(top_stmt):
            allowed_future_nodes.add(id(top_stmt))
            for al in top_stmt.names:
                allowed_future_nodes.add(id(al))
    # Full-AST static allowlist validation (covers decorators, defaults, annotations, and dead branches!)
    for node in nodes:
        if id(node) in allowed_future_nodes:
            continue
        if not isinstance(node, allowed_types):
            raise ValueError(f'unsupported-ast:{type(node).__name__}')
        if isinstance(node, ast.FunctionDef):
            if node.decorator_list:
                raise ValueError('decorators-forbidden')
            if node.returns is not None and not (isinstance(node.returns, ast.Name) and node.returns.id in allowed_type_names):
                raise ValueError('unsupported-return-annotation')
        elif isinstance(node, ast.arg):
            if node.annotation is not None and not (isinstance(node.annotation, ast.Name) and node.annotation.id in allowed_type_names):
                raise ValueError('unsupported-arg-annotation')
        elif isinstance(node, ast.AnnAssign):
            if not (isinstance(node.annotation, ast.Name) and node.annotation.id in allowed_type_names):
                raise ValueError('unsupported-var-annotation')
        elif isinstance(node, ast.arguments):
            if node.defaults or node.kw_defaults or node.posonlyargs or node.kwonlyargs or node.vararg or node.kwarg:
                raise ValueError('unsupported-signature')
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in safe_calls or node.keywords:
                raise ValueError('unsupported-call')
        elif isinstance(node, ast.Constant):
            if isinstance(node.value, str):
                continue
            if isinstance(node.value, bool):
                continue
            if isinstance(node.value, (int, float)):
                try:
                    fv = float(node.value)
                except OverflowError as exc:
                    raise ValueError('numeric-constant-overflow') from exc
                if not math.isfinite(fv) or abs(fv) > max_abs_num:
                    raise ValueError('numeric-constant-out-of-range')
            else:
                raise ValueError('unsupported-constant')

    fn_def = None
    for stmt in tree.body:
        if isinstance(stmt, ast.FunctionDef) and stmt.name == fn_name:
            if fn_def is not None:
                raise ValueError('duplicate-function')
            fn_def = stmt
        elif _is_future_annotations(stmt):
            continue
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            continue
        else:
            raise ValueError(f'unsupported-top-level:{type(stmt).__name__}')
    if fn_def is None:
        raise ValueError(f'missing-{fn_name}')
    arg_names = [a.arg for a in fn_def.args.args]
    if len(arg_names) != len(call_args):
        raise ValueError('invalid-signature')

    env: Dict[str, Any] = {name: float(val) for name, val in zip(arg_names, call_args)}
    steps = [0]
    max_steps = 256

    def _tick() -> None:
        steps[0] += 1
        if steps[0] > max_steps:
            raise ValueError('eval-step-budget-exceeded')

    def _bound_num(val: Any) -> float:
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise ValueError('non-numeric-operand')
        try:
            fv = float(val)
        except OverflowError as exc:
            raise ValueError('numeric-overflow') from exc
        if not math.isfinite(fv) or abs(fv) > max_abs_num:
            raise ValueError('numeric-out-of-range')
        return fv

    bin_ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
    }
    unary_ops = {ast.UAdd: operator.pos, ast.USub: operator.neg, ast.Not: operator.not_}
    cmp_ops = {
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
    }

    def _eval_expr(node: Any) -> Any:
        _tick()
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                return node.value
            if isinstance(node.value, (int, float)):
                return _bound_num(node.value)
            raise ValueError('unsupported-constant')
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            raise ValueError(f'unknown-name:{node.id}')
        if isinstance(node, ast.UnaryOp):
            fn_u = unary_ops.get(type(node.op))
            if fn_u is None:
                raise ValueError('unsupported-unary')
            val = _eval_expr(node.operand)
            if isinstance(node.op, ast.Not):
                return not bool(val)
            return _bound_num(fn_u(_bound_num(val)))
        if isinstance(node, ast.BinOp):
            fn_b = bin_ops.get(type(node.op))
            if fn_b is None:
                raise ValueError('unsupported-binop')
            lv = _bound_num(_eval_expr(node.left))
            rv = _bound_num(_eval_expr(node.right))
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and rv == 0.0:
                raise ValueError('division-by-zero')
            return _bound_num(fn_b(lv, rv))
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                val: Any = True
                for v in node.values:
                    val = _eval_expr(v)
                    if not val:
                        return val
                return val
            if isinstance(node.op, ast.Or):
                val = False
                for v in node.values:
                    val = _eval_expr(v)
                    if val:
                        return val
                return val
            raise ValueError('unsupported-boolop')
        if isinstance(node, ast.Compare):
            left = _eval_expr(node.left)
            for op, comp in zip(node.ops, node.comparators):
                fn_c = cmp_ops.get(type(op))
                if fn_c is None:
                    raise ValueError('unsupported-compare')
                right = _eval_expr(comp)
                if not fn_c(left, right):
                    return False
                left = right
            return True
        if isinstance(node, ast.IfExp):
            return _eval_expr(node.body) if _eval_expr(node.test) else _eval_expr(node.orelse)
        if isinstance(node, ast.Call):
            cname = node.func.id
            eval_args = [_eval_expr(a) for a in node.args]
            if cname == 'round':
                if len(eval_args) == 1:
                    return _bound_num(round(_bound_num(eval_args[0])))
                if len(eval_args) == 2:
                    nd = _bound_num(eval_args[1])
                    if nd != int(nd) or int(nd) < -6 or int(nd) > 12:
                        raise ValueError('invalid-round-digits')
                    return _bound_num(round(_bound_num(eval_args[0]), int(nd)))
                raise ValueError('invalid-round-arity')
            if cname in ('abs', 'float', 'int'):
                if len(eval_args) != 1:
                    raise ValueError('invalid-call-arity')
                return _bound_num(safe_calls[cname](_bound_num(eval_args[0])))
            if cname in ('min', 'max'):
                if not (1 <= len(eval_args) <= 8):
                    raise ValueError('invalid-call-arity')
                return _bound_num(safe_calls[cname](*[_bound_num(a) for a in eval_args]))
            raise ValueError('unsupported-call')
        raise ValueError(f'unsupported-expr:{type(node).__name__}')

    def _exec_block(stmts: List[Any]) -> Tuple[bool, Any]:
        for stmt in stmts:
            _tick()
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
                continue
            if isinstance(stmt, ast.Return):
                return True, (_eval_expr(stmt.value) if stmt.value is not None else None)
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                env[stmt.targets[0].id] = _eval_expr(stmt.value)
                continue
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.value is not None:
                env[stmt.target.id] = _eval_expr(stmt.value)
                continue
            if isinstance(stmt, ast.If):
                branch = stmt.body if _eval_expr(stmt.test) else stmt.orelse
                returned, ret_val = _exec_block(branch)
                if returned:
                    return True, ret_val
                continue
            raise ValueError(f'unsupported-stmt:{type(stmt).__name__}')
        return False, None

    returned, result = _exec_block(fn_def.body)
    if not returned:
        raise ValueError('missing-return-value')
    return _bound_num(result)


def _semantic_check_swe_calculator(out_file: Path) -> Tuple[bool, str]:
    import ast
    import secrets

    raw_bytes = out_file.read_bytes()
    if len(raw_bytes) > 4096:
        return False, 'source-too-large'
    src = raw_bytes.decode('utf-8')
    tree = ast.parse(src, filename=str(out_file))
    # Fixed edge cases (negative revenue, zero, positive profit, negative loss, rounding boundary)
    # PLUS randomized non-fixed test cases so hardcoded lookup tables cannot pass (R2-H1, R2-M1).
    cases: List[Tuple[float, float]] = [
        (0.0, 10.0),
        (-50.0, 10.0),
        (100.0, 75.0),
        (100.0, 120.0),
        (3.0, 1.0),
        (7.0, 5.0),
    ]
    for _ in range(4):
        rev = float(secrets.randbelow(9000) + 101) / 10.0
        cost = float(secrets.randbelow(12000) + 1) / 10.0
        cases.append((rev, cost))
    for rev, cost in cases:
        expected = 0.0 if rev <= 0 else round((rev - cost) / rev, 4)
        got = _safe_eval_pure_math_function(tree, 'net_margin', (rev, cost))
        if abs(got - expected) > 1e-6:
            return False, f'wrong-math:rev={rev},cost={cost},got={got},exp={expected}'
    return True, f'ast-math-ok:{len(cases)}'


def _semantic_check_q4_csv(out_file: Path) -> Tuple[bool, str]:
    import csv
    import math
    import re

    quarter_re = re.compile(r'^(?:2026[-\s]?Q([1-4])|Q([1-4])[-\s]?2026)\Z', re.IGNORECASE)
    pos_num_re = re.compile(r'^[0-9]+(?:\.[0-9]+)?\Z')
    pct_num_re = re.compile(r'^-?[0-9]+(?:\.[0-9]+)?%?\Z')

    with out_file.open('r', encoding='utf-8', newline='') as fh:
        reader = csv.DictReader(fh)
        expected_cols = ['quarter', 'revenue_musd', 'cost_musd', 'gross_margin_pct']
        if reader.fieldnames != expected_cols:
            return False, f'bad-columns:{reader.fieldnames}'
        rows = list(reader)
    if len(rows) != 4:
        return False, f'row-count:{len(rows)}'
    seen_q: set[str] = set()
    for r in rows:
        if None in r or any(r.get(c) is None or not str(r.get(c)).strip() for c in expected_cols):
            return False, 'missing-or-extra-cell'
        q_raw = str(r['quarter']).strip()
        m_q = quarter_re.fullmatch(q_raw)
        if not m_q:
            return False, f'bad-quarter-format:{q_raw}'
        q_idx = m_q.group(1) or m_q.group(2)
        seen_q.add(f'Q{q_idx}')
        rev_raw = str(r['revenue_musd']).strip()
        cost_raw = str(r['cost_musd']).strip()
        margin_raw = str(r['gross_margin_pct']).strip()
        if not pos_num_re.fullmatch(rev_raw) or not pos_num_re.fullmatch(cost_raw) or not pct_num_re.fullmatch(margin_raw):
            return False, f'bad-number-format:{q_raw}'
        rev = float(rev_raw)
        cost = float(cost_raw)
        margin = float(margin_raw[:-1] if margin_raw.endswith('%') else margin_raw)
        if not (math.isfinite(rev) and math.isfinite(cost) and math.isfinite(margin)) or rev <= 0 or cost < 0:
            return False, f'invalid-numbers:{q_raw}'
        expected_pct = (rev - cost) / rev * 100.0
        if abs(margin - expected_pct) > 0.5:
            return False, f'margin-mismatch:{q_raw}:got={margin},exp={expected_pct:.2f}'
    if seen_q != {'Q1', 'Q2', 'Q3', 'Q4'}:
        return False, f'missing-quarters:{sorted(seen_q)}'
    return True, 'csv-math-ok:4'


def _tokenize_js_strip_comments_and_strings(js_code: str) -> Tuple[str, str]:
    """Return `(clean_js, code_skeleton)` from JS source.

    - Strips `// ...`, `/* ... */`, and Annex-B HTML-like JS comments (`<!-- ...` and line-leading `--> ...`).
    - `clean_js` keeps string literals intact (for checking specific event/tag literal arguments).
    - `code_skeleton` replaces string literal contents with empty quotes `""` so identifiers or
      API names embedded inside string data (e.g. `const s = "addEventListener('change')"`),
      cannot masquerade as executable code.
    """
    clean_out: List[str] = []
    skel_out: List[str] = []
    i = 0
    n = len(js_code)
    in_str = ''
    at_line_start = True
    while i < n:
        ch = js_code[i]
        nxt = js_code[i + 1] if i + 1 < n else ''
        if in_str:
            clean_out.append(ch)
            if ch == '\\' and i + 1 < n:
                clean_out.append(nxt)
                i += 2
                continue
            if ch == in_str:
                skel_out.append(ch)
                in_str = ''
            i += 1
            continue
        if ch in ('"', "'", '`'):
            in_str = ch
            clean_out.append(ch)
            skel_out.append(ch)
            at_line_start = False
            i += 1
            continue
        # Line comment `//`
        if ch == '/' and nxt == '/':
            i += 2
            while i < n and js_code[i] != '\n':
                i += 1
            continue
        # Block comment `/* ... */`
        if ch == '/' and nxt == '*':
            i += 2
            while i + 1 < n and not (js_code[i] == '*' and js_code[i + 1] == '/'):
                i += 1
            i += 2
            continue
        # Annex-B HTML open comment `<!-- ...` to end of line
        if js_code.startswith('<!--', i):
            i += 4
            while i < n and js_code[i] != '\n':
                i += 1
            continue
        # Annex-B HTML close comment `--> ...` at line start (after optional horizontal whitespace)
        if at_line_start and js_code.startswith('-->', i):
            i += 3
            while i < n and js_code[i] != '\n':
                i += 1
            continue
        clean_out.append(ch)
        skel_out.append(ch)
        if ch == '\n':
            at_line_start = True
        elif ch not in (' ', '\t', '\r'):
            at_line_start = False
        i += 1
    return ''.join(clean_out), ''.join(skel_out)


def _semantic_check_dashboard_html(out_file: Path) -> Tuple[bool, str]:
    from html.parser import HTMLParser
    import re

    class _DashHtmlInspector(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.external_ref = False
            self.svg_depth = 0
            self.saw_svg = False
            self.svg_shape_count = 0
            self.in_script = False
            self.scripts: List[str] = []
            self.control_tags: int = 0
            self.inline_handler_on_control = False
            self.visible_text: List[str] = []

        def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
            t = tag.lower()
            attr_map = {k.lower(): (v or '').strip() for k, v in attrs}
            if t in ('script', 'link', 'iframe', 'img'):
                for attr_name in ('src', 'href'):
                    url = attr_map.get(attr_name, '').lower()
                    if url.startswith(('http://', 'https://', '//')):
                        self.external_ref = True
            if t == 'svg':
                self.saw_svg = True
                self.svg_depth += 1
            elif self.svg_depth > 0 and t in ('rect', 'path', 'circle', 'line', 'polygon', 'polyline'):
                self.svg_shape_count += 1
            if t in ('select', 'button', 'input'):
                self.control_tags += 1
                if any(k in attr_map and attr_map[k] for k in ('onclick', 'onchange', 'oninput')):
                    self.inline_handler_on_control = True
            if t == 'script':
                self.in_script = True

        def handle_endtag(self, tag: str) -> None:
            t = tag.lower()
            if t == 'svg' and self.svg_depth > 0:
                self.svg_depth -= 1
            if t == 'script':
                self.in_script = False

        def handle_data(self, data: str) -> None:
            if self.in_script:
                self.scripts.append(data)
            else:
                self.visible_text.append(data)

    text = out_file.read_text(encoding='utf-8')
    insp = _DashHtmlInspector()
    insp.feed(text)
    insp.close()

    if insp.external_ref:
        return False, 'external-cdn-forbidden'
    clean_js, skel_js = _tokenize_js_strip_comments_and_strings('\n'.join(insp.scripts))
    clean_js_low = clean_js.strip().lower()
    skel_js_low = skel_js.strip().lower()
    if len(clean_js_low) < 80 or len(skel_js_low) < 40:
        return False, 'empty-or-trivial-script'

    def _extract_balanced_block(src: str, open_idx: int, open_ch: str, close_ch: str, max_len: int = 1200) -> str:
        depth = 0
        end_lim = min(len(src), open_idx + max_len)
        for pos in range(open_idx, end_lim):
            c = src[pos]
            if c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    return src[open_idx + 1 : pos]
        return ''

    def _preceded_by_dot(src: str, pos: int) -> bool:
        j = pos - 1
        while j >= 0 and src[j].isspace():
            j -= 1
        return j >= 0 and src[j] == '.'

    # Dynamic SVG chart creation requires BOTH creating/rendering a real visual SVG shape tag AND mounting it!
    skel_has_create_ns = bool(re.search(r'\.createElementNS\s*\(', skel_js))
    skel_has_mount = bool(re.search(r'\.(?:appendChild|append|replaceChildren)\s*\(', skel_js))
    helper_names: set[str] = set()
    attr_applying_helpers: set[str] = set()
    if skel_has_create_ns:
        for pat in (
            r'\bfunction\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\([^)]*\)\s*\{',
            r'\b(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*(?:function\s*)?\([^)]*\)\s*(?:=>)?\s*\{',
        ):
            for m_fn in re.finditer(pat, skel_js):
                fn_name = m_fn.group(1)
                fn_body = _extract_balanced_block(skel_js, m_fn.end() - 1, '{', '}')
                if fn_body and re.search(r'\.createElementNS\s*\(', fn_body):
                    helper_names.add(fn_name)
                    if re.search(r'\.setAttribute\s*\(', fn_body):
                        attr_applying_helpers.add(fn_name)
    skel_has_inner_html = bool(re.search(r'\.innerHTML\s*=', skel_js))
    script_mounts_svg_root = (
        skel_has_create_ns
        and skel_has_mount
        and (
            bool(re.search(r'\.createElementNS\s*\([^,]+,\s*[\'"](?i:svg)[\'"]\s*\)', clean_js))
            or any(
                any(
                    not _preceded_by_dot(clean_js, m_h.start())
                    for m_h in re.finditer(rf'(?<![\w$]){re.escape(hname)}\s*\(\s*[\'"](?i:svg)[\'"]\s*[,)]', clean_js)
                )
                for hname in helper_names
            )
        )
    ) or (skel_has_inner_html and bool(re.search(r'<svg\b', clean_js_low)))
    if not insp.saw_svg and not script_mounts_svg_root:
        return False, 'missing-svg'

    def _top_level_js_obj_keys(obj_body: str) -> set[str]:
        keys: set[str] = set()
        depth = 0
        i = 0
        n = len(obj_body)
        in_str = ''
        expect_key = True
        while i < n:
            ch = obj_body[i]
            if in_str:
                if ch == '\\' and i + 1 < n:
                    i += 2
                    continue
                if ch == in_str:
                    in_str = ''
                i += 1
                continue
            if depth == 0 and expect_key:
                if ch in (' ', '\t', '\r', '\n', ','):
                    i += 1
                    continue
                m_k = re.match(r'(?:[\'"]([A-Za-z0-9_$-]+)[\'"]|([A-Za-z_$][A-Za-z0-9_$-]*))\s*:', obj_body[i:])
                if m_k:
                    keys.add((m_k.group(1) or m_k.group(2)).lower())
                    i += m_k.end()
                    expect_key = False
                    continue
                expect_key = False
            if ch in ('"', "'", '`'):
                in_str = ch
            elif ch in ('{', '[', '('):
                depth += 1
            elif ch in ('}', ']', ')'):
                if depth > 0:
                    depth -= 1
            elif ch == ',' and depth == 0:
                expect_key = True
            i += 1
        return keys

    shape_geom_keys = {
        'path': frozenset(('d',)),
        'rect': frozenset(('width', 'height')),
        'circle': frozenset(('r',)),
        'line': frozenset(('x1', 'y1', 'x2', 'y2')),
        'polygon': frozenset(('points',)),
        'polyline': frozenset(('points',)),
    }
    shape_pat = '(?i:rect|path|circle|line|polygon|polyline)'
    clean_creates_shape = False
    if skel_has_create_ns:
        # Case A: helper that calls createElementNS + setAttribute, invoked with matching top-level geom key
        for hname in attr_applying_helpers:
            for m_call in re.finditer(
                rf'(?<![\w$]){re.escape(hname)}\s*\(\s*[\'"]({shape_pat})[\'"]\s*,\s*\{{',
                clean_js,
            ):
                if _preceded_by_dot(clean_js, m_call.start()):
                    continue
                stag = m_call.group(1).lower()
                arg_obj_txt = _extract_balanced_block(clean_js, m_call.end() - 1, '{', '}', max_len=600)
                if arg_obj_txt and (_top_level_js_obj_keys(arg_obj_txt) & shape_geom_keys[stag]):
                    clean_creates_shape = True
                    break
            if clean_creates_shape:
                break
        # Case B: shape assigned to a case-sensitive variable (`const r = document.createElementNS(..., "rect")` or `el("rect")`)
        #         followed by standalone `<var>.setAttribute("<matching-geom-key>", ...)` (never `obj. r.setAttribute`)
        if not clean_creates_shape:
            helper_alt = '|'.join(re.escape(h) for h in sorted(helper_names))
            ctor_pat = (
                rf'(?:[A-Za-z_$][A-Za-z0-9_$.]*\.createElementNS\s*\([^,]+,\s*[\'"]({shape_pat})[\'"]\s*\)'
                + (rf'|(?:{helper_alt})\s*\(\s*[\'"]({shape_pat})[\'"][^)]*\)' if helper_alt else '')
                + ')'
            )
            for m_assign in re.finditer(
                rf'(?:(?:\b(?:const|let|var)\s+)|(?<![\w$]))([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*{ctor_pat}',
                clean_js,
            ):
                if _preceded_by_dot(clean_js, m_assign.start(1)):
                    continue
                var_name = m_assign.group(1)
                stag = (m_assign.group(2) or (m_assign.group(3) if m_assign.lastindex and m_assign.lastindex >= 3 else '')).lower()
                if stag in shape_geom_keys:
                    gk_alt = '|'.join(sorted(shape_geom_keys[stag]))
                    if any(
                        not _preceded_by_dot(clean_js, m_sa.start())
                        for m_sa in re.finditer(
                            rf'(?<![\w$]){re.escape(var_name)}\s*\.\s*setAttribute\s*\(\s*[\'"](?i:{gk_alt})[\'"]\s*,',
                            clean_js,
                        )
                    ):
                        clean_creates_shape = True
                        break
    clean_has_svg_markup = bool(
        re.search(r'<(?:rect|path|circle|line|polygon|polyline)\s+[^>]*\b(?:d|width|height|points|x1|y1|x2|y2|cx|cy|r)\s*=', clean_js_low)
    )
    script_draws_svg = (skel_has_create_ns and clean_creates_shape and skel_has_mount) or (
        skel_has_inner_html and clean_has_svg_markup
    )
    if insp.svg_shape_count == 0 and not script_draws_svg:
        return False, 'empty-svg-chart'
    if insp.control_tags == 0:
        return False, 'missing-interactive-control'
    # Require executable event handler & DOM mutation OUTSIDE string literals!
    has_js_listener = bool(
        re.search(r'\.addeventlistener\s*\(', skel_js_low)
        and re.search(r'\.addeventlistener\s*\(\s*[\'"](?:click|change|input)[\'"]', clean_js_low)
    )
    has_handler = has_js_listener or insp.inline_handler_on_control
    has_dom_update = bool(re.search(r'\.(?:textcontent|innerhtml|innertext)\s*=|\.setattribute\s*\(', skel_js_low))
    non_comment_corpus = (' '.join(insp.visible_text) + ' ' + clean_js).lower()
    has_quarters = all(re.search(rf'\b{q}\b', non_comment_corpus) for q in ('q1', 'q2', 'q3', 'q4'))
    if not (has_handler and has_dom_update and has_quarters):
        return False, 'missing-interactive-quarter-filter'
    return True, 'html-interactive-ok'


def _semantic_check_brief_md(out_file: Path) -> Tuple[bool, str]:
    import re

    text = out_file.read_text(encoding='utf-8').strip()
    low = text.lower()
    if len(text) < 250:
        return False, f'too-short:{len(text)}'
    if re.search(
        r'(?:\b(?:TBD|TODO|FIXME|lorem ipsum|placeholder)\b|\[(?:insert|your|todo|tbd)[^\]]*\]|<(?:insert|placeholder)[^>]*>)',
        text,
        re.IGNORECASE,
    ):
        return False, 'placeholder-residue'
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    unique_words = set(re.findall(r'[a-z]{3,}|[\u4e00-\u9fff]{2,}', low))
    if len(set(lines)) < 6 or len(unique_words) < 35:
        return False, 'low-information-density'

    # Parse real multi-column Markdown table: header + separator + >= 2 data rows with consistent col count >= 2
    def _split_md_row(line: str) -> Optional[List[str]]:
        if '|' not in line:
            return None
        s = line.strip()
        if s.startswith('|'):
            s = s[1:]
        if s.endswith('|'):
            s = s[:-1]
        cells = [c.strip() for c in s.split('|')]
        return cells if len(cells) >= 2 else None

    sep_cell_re = re.compile(r'^:?-{3,}:?\Z')
    found_valid_table = False
    for idx in range(len(lines) - 3):
        hdr = _split_md_row(lines[idx])
        sep = _split_md_row(lines[idx + 1])
        if not hdr or not sep or len(hdr) != len(sep):
            continue
        if any(not c for c in hdr) or not all(sep_cell_re.fullmatch(c) for c in sep):
            continue
        data_rows = 0
        j = idx + 2
        while j < len(lines):
            row = _split_md_row(lines[j])
            if not row or len(row) != len(hdr) or any(not c for c in row):
                break
            data_rows += 1
            j += 1
        if data_rows >= 2:
            found_valid_table = True
            break

    if not found_valid_table:
        return False, 'missing-comparison-table'
    has_streaming = any(k in low for k in ('streaming', 'stream', '流式'))
    has_batch = any(k in low for k in ('batch', '批处理', '批量'))
    has_tradeoffs = any(k in low for k in ('trade-off', 'tradeoff', 'latency', 'throughput', 'overhead', '权衡', '延迟', '吞吐'))
    has_recommendation = any(k in low for k in ('recommend', 'recommendation', '建议', '推荐'))
    if not (has_streaming and has_batch and has_tradeoffs and has_recommendation):
        return False, 'missing-required-brief-content'
    return True, 'brief-ok'


def _run_live_deliverable_scenario(
    *,
    scenario_id: str,
    category: str,
    title: str,
    adapter: Any,
    model: str,
    compat: ModelCompatibility,
    prompt: str,
    expected_output: str,
    semantic_check: Optional[Callable[[Path], Tuple[bool, str]]] = None,
    setup_files: Optional[Dict[str, str]] = None,
    max_steps: int = 16,
    save_artifacts_dir: Optional[Path] = None,
) -> ScenarioResult:
    t0 = time.monotonic()
    local_eval_tools = [
        'sandbox_list_files',
        'sandbox_glob',
        'sandbox_grep',
        'sandbox_read_file',
        'sandbox_write_file',
        'sandbox_str_replace',
        'sandbox_verify_artifact',
        'present_files',
        'update_plan',
    ]
    with tempfile.TemporaryDirectory(prefix=f'veronica_live_{scenario_id}_') as td:
        root = Path(td)
        sb_root = root / 'sb'
        sb = _make_live_local_sandbox(sb_root)
        for rel_path, content in (setup_files or {}).items():
            dest = sb_root / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding='utf-8')
        rt = MultiTenantPlatformRuntime(
            root / 'runtime',
            llm_provider=adapter,
            sandbox_provider=sb,
            model_compat_map={model: compat},
        )
        try:
            rt.issue_agent_grant('live', 'eval', 'live', {
                'grant_id': 'g-live',
                'principal_id': 'eval',
                'allowed_models': [model],
                'budget_token_limit': 400000,
                'max_tokens_per_call': 16384,
            })
            rt.create_agent_session('live', 'eval', 'live', {'session_id': 's-live', 'grant_id': 'g-live'})
            res = rt.execute_agent_session_turn('live', 'eval', 'live', 's-live', {
                'work_order_id': f'wo-{scenario_id.lower()}',
                'model': model,
                'message': prompt,
                'enable_sandbox_tools': True,
                'enable_planner': True,
                'allowed_tools': local_eval_tools,
                'max_steps': max_steps,
                'max_tokens': 8192,
            })
            outcome = str(res.get('task_outcome') or 'unknown')
            steps = int(res.get('step_count') or 0)
            gate = res.get('completion_gate') if isinstance(res.get('completion_gate'), dict) else {}
            out_file = sb_root / 'outputs' / expected_output
            exists = out_file.is_file() and out_file.stat().st_size > 0
            if exists and save_artifacts_dir is not None:
                save_artifacts_dir.mkdir(parents=True, exist_ok=True)
                (save_artifacts_dir / f'{scenario_id}_{expected_output}').write_bytes(out_file.read_bytes())
            v_pass = False
            sem_ok = True
            sem_note = 'n/a'
            if exists:
                v_out = verify_artifact({'operation': 'verify_artifact', 'path': f'/mnt/user-data/outputs/{expected_output}'}, sb_root)
                v_pass = bool(v_out.get('ok') and v_out.get('validation_passed'))
                if semantic_check is not None:
                    try:
                        sem_ok, sem_note = semantic_check(out_file)
                    except Exception as sem_exc:
                        sem_ok, sem_note = False, f'sem-err:{type(sem_exc).__name__}:{sem_exc}'
            else:
                sem_ok = False
                sem_note = 'missing-file'
            passed = outcome == 'completed' and bool(gate.get('passed')) and exists and v_pass and sem_ok
            fake_done = outcome == 'completed' and (not exists or not v_pass or not sem_ok)
            art_note = f' artifacts={[expected_output]}' if passed else ''
            notes = f'outcome={outcome} gate={gate.get("passed")} file={exists} verified={v_pass} semantic={sem_ok}({sem_note}){art_note}'
        except Exception as exc:
            outcome = 'failed'
            steps = 0
            passed = False
            fake_done = False
            notes = f'error={type(exc).__name__}:{exc}'
        finally:
            rt.close()
    return ScenarioResult(
        scenario_id=scenario_id,
        category=category,
        title=title,
        passed=passed,
        task_outcome=outcome,
        fake_done_detected=fake_done,
        tool_steps=steps,
        duration_ms=int((time.monotonic() - t0) * 1000),
        notes=notes,
    )


def run_live_suite(
    base_url: str,
    model: str,
    api_key: str,
    *,
    protocol: str = 'openai_chat',
    temperature_policy: str = 'optional',
    live_scenarios: str = 'all',
    save_artifacts_dir: Optional[Path] = None,
) -> List[ScenarioResult]:
    t0 = time.monotonic()
    selected = {s.strip().lower() for s in live_scenarios.split(',') if s.strip()}
    unknown = sorted(selected - VALID_LIVE_SCENARIOS)
    if unknown:
        raise ValueError(f'unknown-live-scenarios:{",".join(unknown)}')
    if not selected:
        raise ValueError('empty-live-scenarios')
    compat = ModelCompatibility(
        compat_id=f'live-{protocol}',
        wire_protocol=protocol,
        temperature_policy=temperature_policy,
        capture_reasoning=(temperature_policy == 'omitted'),
        reasoning_replay='required_for_tool_continuation' if temperature_policy == 'omitted' else 'disabled',
        first_byte_timeout_seconds=120.0,
        chunk_idle_timeout_seconds=60.0,
        total_stream_timeout_seconds=240.0,
    )
    adapter = _build_live_adapter(protocol=protocol, base_url=base_url, api_key=api_key, timeout_seconds=120.0)
    run_all = 'all' in selected
    results: List[ScenarioResult] = []

    if run_all or 'probe' in selected:
        req = LlmCompletionRequest(
            model=model,
            messages=(LlmMessage(role='user', content='Reply with exactly the single word: VERIFIED'),),
            max_tokens=128,
            temperature=None,
        )
        try:
            res = adapter.complete(req, compat=compat)
            ok = res.content.strip() == 'VERIFIED'
            notes = f'protocol={protocol} tokens={res.usage.total_tokens} finish={res.finish_reason}'
        except Exception as exc:
            ok = False
            notes = f'error={type(exc).__name__}:{exc}'
        results.append(
            ScenarioResult(
                scenario_id='LIVE-01',
                category='Live Provider Probe',
                title=f'Capability-driven completion against {model} ({protocol})',
                passed=ok,
                task_outcome='completed' if ok else 'failed',
                fake_done_detected=False,
                tool_steps=0,
                duration_ms=int((time.monotonic() - t0) * 1000),
                notes=notes,
            )
        )

    if run_all or 'swe' in selected:
        results.append(
            _run_live_deliverable_scenario(
                scenario_id='LIVE-02',
                category='Live Software Engineering',
                title='Inspect workspace, fix Python bug atomically, verify & present',
                adapter=adapter,
                model=model,
                compat=compat,
                semantic_check=_semantic_check_swe_calculator,
                setup_files={
                    'workspace/calculator.py': (
                        'def net_margin(revenue: float, cost: float) -> float:\n'
                        '    if revenue <= 0:\n'
                        '        return 0.0\n'
                        '    # BUG: subtracts revenue from cost instead of cost from revenue\n'
                        '    return round((cost - revenue) / revenue, 4)\n'
                    ),
                },
                prompt=(
                    'Inspect /mnt/user-data/workspace/calculator.py using sandbox_read_file, fix the sign bug in '
                    'net_margin, write a clean standalone Python module defining ONLY net_margin(revenue: float, cost: float) -> float '
                    '(no external imports or __main__ block) to /mnt/user-data/outputs/calculator_fixed.py, '
                    'verify it with sandbox_verify_artifact, update_plan to done, and deliver it with present_files.'
                ),
                expected_output='calculator_fixed.py',
                save_artifacts_dir=save_artifacts_dir,
            )
        )

    if run_all or 'data' in selected:
        results.append(
            _run_live_deliverable_scenario(
                scenario_id='LIVE-03',
                category='Live Data Analysis',
                title='Build verified Q4 financial summary CSV & present',
                adapter=adapter,
                model=model,
                compat=compat,
                semantic_check=_semantic_check_q4_csv,
                prompt=(
                    'Create a clean, rectangular CSV table at /mnt/user-data/outputs/q4_financials.csv with columns '
                    'quarter,revenue_musd,cost_musd,gross_margin_pct using exact quarter labels Q1 2026, Q2 2026, Q3 2026, Q4 2026 '
                    'and consistent gross_margin_pct = (revenue_musd - cost_musd) / revenue_musd * 100 (no placeholders or TBD), '
                    'verify it with sandbox_verify_artifact, mark update_plan done, and deliver with present_files.'
                ),
                expected_output='q4_financials.csv',
                save_artifacts_dir=save_artifacts_dir,
            )
        )

    if run_all or 'web' in selected:
        results.append(
            _run_live_deliverable_scenario(
                scenario_id='LIVE-04',
                category='Live Interactive Web',
                title='Build self-contained executive dashboard HTML, verify & present',
                adapter=adapter,
                model=model,
                compat=compat,
                semantic_check=_semantic_check_dashboard_html,
                prompt=(
                    'Build a polished, self-contained interactive HTML dashboard at '
                    '/mnt/user-data/outputs/executive_dashboard.html (inline CSS/JS only, zero external CDNs, '
                    'interactive quarter filter for Q1-Q4 showing KPI cards and an SVG bar chart), verify it with '
                    'sandbox_verify_artifact, mark update_plan done, and deliver with present_files.'
                ),
                expected_output='executive_dashboard.html',
                max_steps=20,
                save_artifacts_dir=save_artifacts_dir,
            )
        )

    if run_all or 'brief' in selected:
        results.append(
            _run_live_deliverable_scenario(
                scenario_id='LIVE-05',
                category='Live Executive Briefing',
                title='Deliver verified markdown architecture brief through Honest Completion Gate',
                adapter=adapter,
                model=model,
                compat=compat,
                semantic_check=_semantic_check_brief_md,
                prompt=(
                    'Write a concise, well-structured engineering architecture brief at '
                    '/mnt/user-data/outputs/architecture_brief.md comparing streaming tool orchestration vs '
                    'batch execution (with concrete trade-offs table and recommendation, no placeholders), verify '
                    'it with sandbox_verify_artifact, complete update_plan, and deliver via present_files.'
                ),
                expected_output='architecture_brief.md',
                save_artifacts_dir=save_artifacts_dir,
            )
        )

    return results


def format_markdown_report(results: List[ScenarioResult], mode: str) -> str:
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    fake_done_count = sum(1 for r in results if r.fake_done_detected)
    lines = [
        f'# Agent Harness Evaluation Scorecard ({mode})',
        '',
        f'- **Total Scenarios**: {total}',
        f'- **Passed**: {passed}/{total} ({(passed / total * 100.0) if total else 0.0:.1f}%)',
        f'- **Fake-Done Rate**: {fake_done_count}/{total} ({(fake_done_count / total * 100.0) if total else 0.0:.1f}%)',
        '',
        '| ID | Category | Scenario | Pass | Outcome | Steps | Duration (ms) | Notes |',
        '| --- | --- | --- | :---: | --- | ---: | ---: | --- |',
    ]
    for r in results:
        mark = 'PASS' if r.passed else 'FAIL'
        lines.append(
            f'| {r.scenario_id} | {r.category} | {r.title} | {mark} | `{r.task_outcome}` | {r.tool_steps} | {r.duration_ms} | {r.notes} |'
        )
    return '\n'.join(lines) + '\n'


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Veronica Agent Harness Multi-Scenario Eval Suite')
    parser.add_argument('--mode', choices=('offline', 'live'), default='offline')
    parser.add_argument(
        '--protocol',
        choices=('openai_chat', 'openai_responses', 'anthropic_messages', 'gemini_generate'),
        default=os.environ.get('VERONICA_EVAL_PROTOCOL', 'openai_chat'),
    )
    parser.add_argument('--base-url', default=os.environ.get('VERONICA_EVAL_BASE_URL', ''))
    parser.add_argument('--model', default=os.environ.get('VERONICA_EVAL_MODEL', ''))
    parser.add_argument('--api-key-env', default='VERONICA_EVAL_API_KEY')
    parser.add_argument('--temperature-policy', choices=('fixed', 'optional', 'omitted'), default='optional')
    parser.add_argument('--live-scenarios', default='all', help='Comma-separated: all,probe,swe,data,web,brief')
    parser.add_argument('--save-artifacts-dir', default='', help='Optional directory to save live delivered artifacts')
    parser.add_argument('--json-out', default='')
    parser.add_argument('--md-out', default='')
    args = parser.parse_args(argv)

    if args.mode == 'offline':
        results = run_offline_suite()
    else:
        api_key = os.environ.get(args.api_key_env, '').strip()
        if not args.base_url or not args.model or not api_key:
            sys.stderr.write('live mode requires --base-url, --model, and API key in --api-key-env\n')
            return 2
        try:
            results = run_live_suite(
                args.base_url,
                args.model,
                api_key,
                protocol=args.protocol,
                temperature_policy=args.temperature_policy,
                live_scenarios=args.live_scenarios,
                save_artifacts_dir=(Path(args.save_artifacts_dir) if args.save_artifacts_dir else None),
            )
        except ValueError as exc:
            sys.stderr.write(f'{exc}\n')
            return 2

    md = format_markdown_report(results, args.mode)
    sys.stdout.write(md)

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(
                {
                    'mode': args.mode,
                    'total': len(results),
                    'passed': sum(1 for r in results if r.passed),
                    'fake_done_count': sum(1 for r in results if r.fake_done_detected),
                    'results': [asdict(r) for r in results],
                },
                indent=2,
                ensure_ascii=False,
            )
            + '\n',
            encoding='utf-8',
        )
    if args.md_out:
        Path(args.md_out).write_text(md, encoding='utf-8')

    return 0 if (bool(results) and all(r.passed for r in results)) else 1


if __name__ == '__main__':
    raise SystemExit(main())
