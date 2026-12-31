"""CI synchronization and governance boundary checks for Veronica platform extension foundation."""

from __future__ import annotations

from dataclasses import fields as dataclass_fields
from html.parser import HTMLParser
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest
import zipfile

from veronica.adapters.rbac_boundary import ALL_PLATFORM_PERMISSIONS, ALL_RBAC_PERMISSIONS
from veronica.artifact_bundle import (
    MAX_BUNDLE_ITEMS,
    MAX_COMPANION_TEXT_BYTES,
    MAX_OUTPUT_ZIP_BYTES,
    MAX_SINGLE_FILE_BYTES,
    MAX_TOTAL_UNCOMPRESSED_BYTES,
)
from veronica.capability_policy import TenantCapabilityEntitlement
from veronica.external_skills import (
    EXTERNAL_CATALOG_FORMAT,
    MAX_EXTERNAL_SKILLS,
    MAX_PACKAGE_FILE_BYTES,
    MAX_REGISTRY_BYTES,
)
from veronica.media_handoff import (
    DEFAULT_HANDOFF_TTL_SECONDS,
    MAX_ACTIVE_HANDOFFS_PER_TENANT,
    MAX_HANDOFF_SLOTS,
    MAX_HANDOFF_TTL_SECONDS,
    MAX_PLAIN_TEXT_CHARS,
    MAX_PREPARES_PER_HANDOFF,
    MAX_SINGLE_SLOT_BYTES,
    MAX_SLOT_FETCHES,
    MAX_TITLE_CHARS,
    MAX_TOTAL_EGRESS_CAP_BYTES,
    MAX_TOTAL_SOURCE_BYTES,
    MEDIA_CAP_MAX_TTL_SECONDS,
    MIN_HANDOFF_TTL_SECONDS,
)
from veronica.openapi_schema import build_openapi_schema
from veronica.sandbox_contract import SANDBOX_CAPABILITY_CATALOG
from veronica.session_actions import (
    ACTION_ALL_STATES,
    DEFAULT_ACTION_TTL_SECONDS,
    MAX_ACTION_PAYLOAD_BYTES,
    MAX_ACTION_TTL_SECONDS,
    MAX_ACTIONS_PER_SESSION,
    MAX_DOCUMENT_PAYLOAD_BYTES,
    MAX_DOCUMENTS_PER_SESSION,
    MAX_IDEMPOTENCY_RECORDS_PER_SESSION,
    MAX_JSON_DEPTH,
    MIN_ACTION_TTL_SECONDS,
    SENSITIVE_ACTION_PREFIXES,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = REPO_ROOT / 'tools' / 'platform_foundation_registry.py'
FOUNDATION_DOC_PATH = REPO_ROOT / 'docs' / 'PLATFORM_EXTENSION_FOUNDATION.md'
FOUNDATION_DOC_ZH_PATH = REPO_ROOT / 'docs' / 'PLATFORM_EXTENSION_FOUNDATION.zh-CN.md'
INTAKE_DOC_PATH = REPO_ROOT / 'docs' / 'PLATFORM_REQUIREMENT_INTAKE.md'
INTAKE_DOC_ZH_PATH = REPO_ROOT / 'docs' / 'PLATFORM_REQUIREMENT_INTAKE.zh-CN.md'
SDK_DOC_PATH = REPO_ROOT / 'docs' / 'EXTENSION_SDK_GUIDE.md'
SDK_DOC_ZH_PATH = REPO_ROOT / 'docs' / 'EXTENSION_SDK_GUIDE.zh-CN.md'
WEB_DEV_GUIDE_PATH = REPO_ROOT / 'docs' / 'WEB_DEVELOPER_GUIDE.md'
WEB_DEV_GUIDE_ZH_PATH = REPO_ROOT / 'docs' / 'WEB_DEVELOPER_GUIDE.zh-CN.md'
BROWSER_CONNECTOR_DOC_PATH = REPO_ROOT / 'docs' / 'BROWSER_CONNECTOR_ARCHITECTURE.md'
BROWSER_CONNECTOR_DOC_ZH_PATH = REPO_ROOT / 'docs' / 'BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md'
MINIMAL_TEMPLATE_DIR = REPO_ROOT / 'apps' / 'web' / 'templates' / 'minimal-app'
MINIMAL_TEMPLATE_README_PATH = MINIMAL_TEMPLATE_DIR / 'README.md'
MINIMAL_TEMPLATE_README_ZH_PATH = MINIMAL_TEMPLATE_DIR / 'README.zh-CN.md'

_CAP_ID_RE = re.compile(r'^CAP-\d{2}\Z')
_DOC_CAP_ROW_RE = re.compile(r'^\|\s*`(CAP-\d{2})`\s*\|\s*[^|]+\|\s*`([a-z_]+)`\s*\|', re.MULTILINE)
_HEX40_OR_64_RE = re.compile(r'\b(?:sha256:)?(?:[0-9a-f]{64}|[0-9a-f]{40})\b', re.IGNORECASE)
_ABS_PATH_RE = re.compile(
    r'(?:/Users/|/home/|/root/|/private/var/|/var/folders/|[A-Za-z]:[\\/]+Users[\\/])'
)
_DISALLOWED_TOOL_NAMES_RE = re.compile(
    r'(?i:\b(?:'
    + '|'.join(('antigravity', 'claude', 'codex', 'copilot', 'windsurf', 'aider', 'cline'))
    + r')\b|\bcursor(?:\s+(?:ide|editor|ai|agent|composer|rules)|\.sh|\.com)\b)'
    + r'|(?<![a-z0-9_-])Cursor(?![a-z0-9_-])',
)
_INTERNAL_JARGON_RE = re.compile(
    r'\b(?:BP0[1-9](?:R\d+)?|B0[78]|CT\d{2,3}|Track[- ]?2|Wave\s*\d+[A-Za-z]?|P[0-2]-\d{2})\b'
)
_V1_PATH_RE = re.compile(r'(/v1/[A-Za-z0-9_{}/.*-]+)')
_METHOD_AND_V1_ROUTE_RE = re.compile(
    r'`((?:GET|POST|PUT|PATCH|DELETE|HEAD)(?:\\?\|(?:GET|POST|PUT|PATCH|DELETE|HEAD))*)\s+(/v1/[A-Za-z0-9_{}/.*-]+)`'
)
_CAP03_TABLE_ROUTE_RE = re.compile(
    r'^\|\s*`(GET|POST|PUT|PATCH|DELETE|HEAD)\s+([^`\s]+)`\s*\|',
    re.MULTILINE,
)
_MERMAID_EDGE_RE = re.compile(r'^\s*(\[\*\]|[A-Za-z0-9_]+)\s*-->\s*(\[\*\]|[A-Za-z0-9_]+)(?:\s*:\s*(.*?))?\s*$')
_OPEN_FENCE_RE = re.compile(r'^[ ]{0,3}(`{3,}|~{3,})([^\n]*)$')
_INLINE_CODE_SPAN_RE = re.compile(r'(`+)(?!`)(?:(?!\n[ \t]*\n).)*?(?<!`)\1(?!`)', re.DOTALL)
_TS_BLOCK_COMMENT_RE = re.compile(r'/\*.*?\*/', re.DOTALL)
_TS_LINE_COMMENT_RE = re.compile(r'(?m)//[^\n]*$')
_NEXT_IMPORT_RE = re.compile(
    r"""(?m)^[ \t]*(?:import|export)\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]next(?:/[^'"]*)?['"]"""
    r"""|(?<![A-Za-z0-9_$.])(?:import|require)\(\s*['"]next(?:/[^'"]*)?['"]\s*\)"""
)
_REACT_IMPORT_RE = re.compile(
    r"""(?m)^[ \t]*(?:import|export)\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]react(?:-dom|-router)?(?:/[^'"]*)?['"]"""
    r"""|(?<![A-Za-z0-9_$.])(?:import|require)\(\s*['"]react(?:-dom|-router)?(?:/[^'"]*)?['"]\s*\)"""
)

_CAP03_SESSION_PREFIX = '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/'
_EXPECTED_CAP03_MERMAID_EDGES: frozenset[tuple[str, str]] = frozenset(
    (
        ('[*]', 'awaiting_approval'),
        ('[*]', 'approved'),
        ('awaiting_approval', 'approved'),
        ('awaiting_approval', 'rejected'),
        ('awaiting_approval', 'cancelled'),
        ('awaiting_approval', 'expired'),
        ('approved', 'consumed'),
        ('consumed', 'execution_failed'),
        ('approved', 'cancelled'),
        ('approved', 'expired'),
    )
)


class _AnchorExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[tuple[str, str]] = []
        self._current_href: str | None = None
        self._current_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != 'a':
            return
        for key, val in attrs:
            if key.lower() == 'href' and val:
                self._current_href = val
                self._current_text = []
                break

    def handle_data(self, data: str) -> None:
        if self._current_href is not None:
            self._current_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == 'a' and self._current_href is not None:
            self.anchors.append((self._current_href, ''.join(self._current_text).strip()))
            self._current_href = None
            self._current_text = []


def _strip_fenced_code_blocks(text: str) -> str:
    """CommonMark-compliant fenced code stripper preserving original line count."""
    out_lines: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines(keepends=True):
        raw = line.rstrip('\r\n')
        newline = line[len(raw) :]
        if fence_char is None:
            m = _OPEN_FENCE_RE.match(raw)
            if m:
                marker, info = m.group(1), m.group(2)
                if not (marker[0] == '`' and '`' in info):
                    fence_char = marker[0]
                    fence_len = len(marker)
                    out_lines.append(newline)
                    continue
            out_lines.append(line)
        else:
            out_lines.append(newline)
            if re.match(rf'^[ ]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$', raw):
                fence_char = None
                fence_len = 0
    return ''.join(out_lines)


def _strip_code_spans_and_fences(text: str) -> str:
    """Strip fenced code blocks and inline code spans across the FULL document while preserving line numbers."""
    without_fences = _strip_fenced_code_blocks(text)
    return _INLINE_CODE_SPAN_RE.sub(lambda m: '\n' * m.group(0).count('\n'), without_fences)


def _validate_human_doc_no_internal_jargon(text: str, *, doc_label: str) -> list[str]:
    """Reject internal blueprint/contract/remediation/wave jargon in human-facing Markdown prose."""
    prose = _strip_code_spans_and_fences(text)
    errors: list[str] = []
    for m in _INTERNAL_JARGON_RE.finditer(prose):
        line_no = prose.count('\n', 0, m.start()) + 1
        errors.append(
            f'{doc_label}:{line_no}: internal jargon {m.group(0)!r} found in human-facing prose'
        )
    return errors


def _extract_mermaid_state_blocks(text: str) -> list[str]:
    """Extract `mermaid` `stateDiagram-v2` block bodies using strict CommonMark closing-fence rules."""
    blocks: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    is_mermaid = False
    buf: list[str] = []
    for line in text.splitlines():
        if fence_char is None:
            m = _OPEN_FENCE_RE.match(line)
            if m:
                marker, info = m.group(1), m.group(2)
                if not (marker[0] == '`' and '`' in info):
                    fence_char = marker[0]
                    fence_len = len(marker)
                    is_mermaid = info.strip().split()[:1] == ['mermaid']
                    buf = []
        else:
            if re.match(rf'^[ ]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$', line):
                if is_mermaid:
                    non_empty = [ln for ln in buf if ln.strip()]
                    if non_empty and non_empty[0].strip() == 'stateDiagram-v2':
                        first_idx = buf.index(non_empty[0])
                        blocks.append('\n'.join(buf[first_idx + 1 :]))
                fence_char = None
                fence_len = 0
                is_mermaid = False
                buf = []
            elif is_mermaid:
                buf.append(line)
    # Unclosed mermaid fence at EOF still yields its content per CommonMark so extra lines are never skipped
    if fence_char is not None and is_mermaid:
        non_empty = [ln for ln in buf if ln.strip()]
        if non_empty and non_empty[0].strip() == 'stateDiagram-v2':
            first_idx = buf.index(non_empty[0])
            blocks.append('\n'.join(buf[first_idx + 1 :]))
    return blocks


def _strip_ts_comments(src: str) -> str:
    return _TS_LINE_COMMENT_RE.sub('', _TS_BLOCK_COMMENT_RE.sub('', src))


def _extract_html_anchors(text: str) -> list[tuple[str, str]]:
    parser = _AnchorExtractor()
    parser.feed(_strip_code_spans_and_fences(text))
    parser.close()
    return parser.anchors


def _extract_html_anchor_hrefs(text: str) -> list[str]:
    return [href for href, _ in _extract_html_anchors(text)]


def _extract_markdown_links(text: str) -> list[str]:
    """Extract Markdown link destinations outside fenced/inline code, supporting balanced parens & apostrophes."""
    cleaned = _strip_code_spans_and_fences(text)
    links: list[str] = []
    idx = 0
    n = len(cleaned)
    while idx < n:
        bracket = cleaned.find('](', idx)
        if bracket == -1:
            break
        line_start = cleaned.rfind('\n', 0, bracket) + 1
        open_bracket = cleaned.rfind('[', line_start, bracket)
        if open_bracket == -1:
            idx = bracket + 2
            continue
        pos = bracket + 2
        depth = 1
        in_title_quote: str | None = None
        while pos < n and depth > 0:
            ch = cleaned[pos]
            if in_title_quote:
                if ch == in_title_quote and cleaned[pos - 1] != '\\':
                    in_title_quote = None
            elif ch in ('"', "'") and pos > bracket + 2 and cleaned[pos - 1].isspace():
                # Only treat quotes preceded by whitespace as Markdown link title delimiters;
                # apostrophes inside paths (e.g. `it's.md`) stay part of the destination.
                in_title_quote = ch
            elif ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
            elif ch == '\n':
                break
            pos += 1
        if depth == 0:
            raw_dest = cleaned[bracket + 2 : pos - 1].strip()
            if raw_dest.startswith('<') and '>' in raw_dest:
                dest = raw_dest[1 : raw_dest.index('>')].strip()
            else:
                dest = re.split(r'\s+(?:["\'])', raw_dest, maxsplit=1)[0].strip()
            if dest:
                links.append(dest)
            idx = pos
        else:
            idx = bracket + 2
    return links


def _split_numbered_sections(text: str) -> dict[str, str]:
    """Split Markdown document by `## <N>. ...` top-level numbered sections."""
    matches = list(re.finditer(r'(?m)^##\s+(\d+)\.\s+[^\n]+$', text))
    sections: dict[str, str] = {}
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[m.group(1)] = text[start:end]
    return sections


def _openapi_methods_by_path() -> dict[str, set[str]]:
    raw_paths = build_openapi_schema()['paths']
    return {
        path: {method.upper() for method in ops.keys() if method.lower() in {'get', 'post', 'put', 'patch', 'delete', 'head'}}
        for path, ops in raw_paths.items()
    }


def _validate_language_switcher(
    text: str,
    *,
    self_filename: str,
    companion_filename: str,
    expect_companion_is_zh: bool,
    doc_label: str,
) -> list[str]:
    """Verify bilingual switcher links in the top header point cleanly to the opposite-language companion."""
    errors: list[str] = []
    # Strip fenced blocks & inline code spans across the FULL document first (preserving line numbers)
    # so a multi-line code span crossing line 35 cannot hide a wrapped switcher anchor.
    stripped_full = _strip_code_spans_and_fences(text)
    header = '\n'.join(stripped_full.splitlines()[:35])
    parser = _AnchorExtractor()
    parser.feed(header)
    parser.close()
    anchors = parser.anchors
    if not anchors:
        return [f'{doc_label}: missing bilingual switcher HTML anchors in header']

    found_companion = False
    for href, label in anchors:
        clean_href = href.strip()
        is_zh_label = ('中文' in label) or ('简体' in label)
        is_en_label = 'english' in label.lower()
        if expect_companion_is_zh and is_zh_label:
            if clean_href == self_filename:
                errors.append(
                    f'{doc_label}: Chinese switcher points to self ({self_filename}) instead of {companion_filename}'
                )
            elif clean_href == companion_filename:
                found_companion = True
        if (not expect_companion_is_zh) and is_en_label:
            if clean_href == self_filename:
                errors.append(
                    f'{doc_label}: English switcher points to self ({self_filename}) instead of {companion_filename}'
                )
            elif clean_href == companion_filename:
                found_companion = True

    if not found_companion:
        errors.append(f'{doc_label}: missing valid opposite-language switcher link to {companion_filename}')
    return errors


def _validate_sdk_doc_protocol_facts(
    text: str,
    *,
    doc_label: str,
    openapi_methods: dict[str, set[str]],
) -> list[str]:
    """Section-scoped, source-driven validation of routes, methods, state edges, limits, and error codes."""
    errors: list[str] = []
    sections = _split_numbered_sections(text)
    for sec_num in ('1', '2', '3', '4', '5', '6', '7', '8'):
        if sec_num not in sections:
            errors.append(f'{doc_label}: missing numbered section ## {sec_num}.')
    if errors:
        return errors

    sec3 = sections['3']
    sec6 = sections['6']
    sec7 = sections['7']

    # 1a. Verify EVERY concrete `/v1/...` path mentioned anywhere exists in OpenAPI
    for raw in _V1_PATH_RE.findall(text):
        path = raw.rstrip('.,;:)`"\'')
        if path.endswith('/*') or path.endswith('/'):
            continue
        norm = path.replace('{tid}', '{tenant_id}').replace('{sid}', '{session_id}')
        if norm not in openapi_methods:
            errors.append(f'{doc_label}: documented backend route not found in OpenAPI schema: {norm}')

    # 1b. Verify EVERY explicit `<METHOD> /v1/...` pair matches real OpenAPI methods for that path
    documented_method_paths: set[tuple[str, str]] = set()
    for method_spec, raw_path in _METHOD_AND_V1_ROUTE_RE.findall(text):
        if raw_path.endswith('/*') or raw_path.endswith('/'):
            continue
        norm = raw_path.replace('{tid}', '{tenant_id}').replace('{sid}', '{session_id}')
        allowed_methods = openapi_methods.get(norm)
        for method in re.split(r'\\?\|', method_spec):
            documented_method_paths.add((method, norm))
            if allowed_methods is None:
                errors.append(f'{doc_label}: route not in OpenAPI schema: {method} {norm}')
            elif method not in allowed_methods:
                errors.append(
                    f'{doc_label}: HTTP method mismatch for {norm}: doc has {method}, OpenAPI allows {sorted(allowed_methods)}'
                )

    # 1c. Verify ALL 10 relative CAP-03 table routes (`<METHOD> documents...` / `actions...`) against OpenAPI
    cap03_table_routes: set[tuple[str, str]] = set()
    for method, rel_subpath in _CAP03_TABLE_ROUTE_RE.findall(sec3):
        full_path = _CAP03_SESSION_PREFIX + rel_subpath.lstrip('/')
        cap03_table_routes.add((method, full_path))
        allowed_methods = openapi_methods.get(full_path)
        if allowed_methods is None:
            errors.append(f'{doc_label}: CAP-03 table route not in OpenAPI schema: {method} {full_path}')
        elif method not in allowed_methods:
            errors.append(
                f'{doc_label}: CAP-03 table method mismatch for {full_path}: doc has {method}, OpenAPI allows {sorted(allowed_methods)}'
            )

    expected_cap03_routes = {
        (method, path)
        for path, methods in openapi_methods.items()
        if path.startswith(_CAP03_SESSION_PREFIX + 'documents')
        or path.startswith(_CAP03_SESSION_PREFIX + 'actions')
        for method in methods
    }
    missing_cap03 = expected_cap03_routes - cap03_table_routes
    if missing_cap03:
        errors.append(f'{doc_label}: CAP-03 table missing OpenAPI route(s): {sorted(missing_cap03)}')

    required_cap14_method_paths = (
        ('POST', '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip'),
        ('GET', '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs'),
        ('POST', '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs'),
        ('POST', '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs/{handoff_id}/revoke'),
        ('POST', '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs/{handoff_id}/confirm'),
        ('GET', '/v1/public/handoff/{token}'),
        ('POST', '/v1/public/handoff/{token}/prepare'),
        ('GET', '/v1/public/handoff/media/{cap}/{filename}'),
        ('HEAD', '/v1/public/handoff/media/{cap}/{filename}'),
    )
    for pair in required_cap14_method_paths:
        if pair not in documented_method_paths:
            errors.append(f'{doc_label}: missing required CAP-14 route+method documentation: {pair[0]} {pair[1]}')

    # 2. Verify FULL CAP-03 Mermaid state machine edge set (strict CommonMark fence) and SoD guards
    mermaid_blocks = _extract_mermaid_state_blocks(sec3)
    if not mermaid_blocks:
        errors.append(f'{doc_label}: section 3 missing Mermaid stateDiagram-v2 block')
    else:
        edge_map: dict[tuple[str, str], str] = {}
        for raw_line in mermaid_blocks[0].splitlines():
            stripped_line = raw_line.strip()
            if not stripped_line or stripped_line.startswith('%%'):
                continue
            em = _MERMAID_EDGE_RE.match(raw_line)
            if not em:
                errors.append(f'{doc_label}: unrecognized line in CAP-03 Mermaid stateDiagram-v2: {stripped_line!r}')
                continue
            edge_key = (em.group(1), em.group(2))
            if edge_key in edge_map:
                errors.append(f'{doc_label}: duplicate Mermaid edge in CAP-03 stateDiagram-v2: {edge_key}')
            edge_map[edge_key] = (em.group(3) or '').strip()
        if set(edge_map.keys()) != _EXPECTED_CAP03_MERMAID_EDGES:
            missing_edges = sorted(_EXPECTED_CAP03_MERMAID_EDGES - set(edge_map.keys()))
            extra_edges = sorted(set(edge_map.keys()) - _EXPECTED_CAP03_MERMAID_EDGES)
            errors.append(
                f'{doc_label}: CAP-03 Mermaid edge mismatch (missing={missing_edges}, extra={extra_edges})'
            )
        awaiting_label = edge_map.get(('[*]', 'awaiting_approval'), '')
        approved_label = edge_map.get(('[*]', 'approved'), '')
        if 'enforce_sod=true' not in awaiting_label:
            errors.append(f'{doc_label}: Mermaid `[*] --> awaiting_approval` must specify `enforce_sod=true`')
        if 'enforce_sod=false' not in approved_label:
            errors.append(f'{doc_label}: Mermaid `[*] --> approved` must specify `enforce_sod=false`')

    if "openInspectorTab('approvals')" in text or 'openInspectorTab("approvals")' in text:
        errors.append(f'{doc_label}: references non-existent built-in `approvals` inspector tab')

    # 3. Section 3 (CAP-03) field-bound limits, states, prefixes, and digest payloads
    for state in sorted(ACTION_ALL_STATES):
        if state not in sec3:
            errors.append(f'{doc_label}: section 3 missing CAP-03 action state `{state}`')
    for prefix in SENSITIVE_ACTION_PREFIXES:
        if f'`{prefix}`' not in sec3:
            errors.append(f'{doc_label}: section 3 missing CAP-03 sensitive action prefix `{prefix}`')

    sec3_patterns = (
        (
            'document payload cap',
            rf'(?:Document|文档)\s+`payload`[^;\n]*`<= {MAX_DOCUMENT_PAYLOAD_BYTES // 1024} KiB`',
        ),
        (
            'action payload cap',
            rf'(?:action|动作)\s+`payload`[^;\n]*`<= {MAX_ACTION_PAYLOAD_BYTES // 1024} KiB`',
        ),
        (
            'JSON max depth',
            rf'(?:max JSON nesting depth|JSON 最大嵌套深度)\s*`{MAX_JSON_DEPTH}`',
        ),
        (
            'max documents per session',
            rf'(?:max|最多)\s*`{MAX_DOCUMENTS_PER_SESSION}`\s*(?:documents|个文档)',
        ),
        (
            'max actions per session',
            rf'(?:max|与)\s*`{MAX_ACTIONS_PER_SESSION}`\s*(?:actions|条动作)',
        ),
        (
            'SQLite idempotency retention',
            rf'SQLite[^\n]*`{MAX_IDEMPOTENCY_RECORDS_PER_SESSION}`',
        ),
        (
            'action TTL bounds',
            rf'TTL[：:]\s*`{MIN_ACTION_TTL_SECONDS}`–`{MAX_ACTION_TTL_SECONDS}`[^\n]*`{DEFAULT_ACTION_TTL_SECONDS}`',
        ),
        (
            'turn.execute canonical digest fields',
            r'`\{ model, work_order_id, message_sha256, allowed_tools \}`',
        ),
        (
            'turn.execute prose message_sha256 explanation',
            r'`message_sha256`[^\n]*`effective_user_message`',
        ),
        (
            'handoff.create canonical digest fields',
            r'`\{ revision_ids, title, plain_text, ttl_seconds \}`',
        ),
    )
    for desc, pat in sec3_patterns:
        if not re.search(pat, sec3):
            errors.append(f'{doc_label}: section 3 failed field-bound check for {desc}')
    for bogus_msg_field in re.findall(r'`(message_(?!sha256`)[a-z0-9_]+)`', sec3):
        errors.append(f'{doc_label}: section 3 documents unexpected turn digest field `{bogus_msg_field}`')

    # 4. Section 6 (CAP-08) field-bound limits and backtick-exact error codes (all must exist in external_skills.py)
    external_skills_src = (REPO_ROOT / 'src' / 'veronica' / 'external_skills.py').read_text(encoding='utf-8')
    real_external_skill_codes = set(re.findall(r"'(external-skill-[a-z0-9-]+)'", external_skills_src))
    for doc_code in re.findall(r'`(external-skill-[a-z0-9-]+)`', sec6):
        if doc_code not in real_external_skill_codes:
            errors.append(f'{doc_label}: section 6 documents unknown CAP-08 error code `{doc_code}`')

    sec6_exact_tokens = (
        f'`{EXTERNAL_CATALOG_FORMAT}`',
        f'`registry.json <= {MAX_REGISTRY_BYTES // 1024} KiB`',
        f'`<= {MAX_PACKAGE_FILE_BYTES // (1024 * 1024)} MiB`',
        f'`{MAX_EXTERNAL_SKILLS}`',
        '`external-skill-catalog-digest-required`',
        '`untrusted-external-skill-registry`',
        '`skill-digest-mismatch`',
        '`external-skill-catalog-drift`',
        '`external-skill-revision-drift`',
        '`external-skill-revision-revoked`',
        '`unexpected-skill-output`',
    )
    for tok in sec6_exact_tokens:
        if tok not in sec6:
            errors.append(f'{doc_label}: section 6 missing exact CAP-08 token {tok}')

    # 5. Section 7 (CAP-14) field-bound ZIP and public media handoff limits & error codes
    handoff_srcs = '\n'.join(
        (REPO_ROOT / rel).read_text(encoding='utf-8')
        for rel in (
            'src/veronica/media_handoff.py',
            'src/veronica/adapters/media_handoff_store.py',
            'src/veronica/wave2_runtime_mixin.py',
        )
    )
    real_handoff_codes = set(re.findall(r"'(handoff-[a-z0-9-]+)'", handoff_srcs))
    for doc_code in re.findall(r'`(?:[0-9]{3}\s+)?(handoff-[a-z0-9-]+)`', sec7):
        if doc_code not in real_handoff_codes:
            errors.append(f'{doc_label}: section 7 documents unknown CAP-14 handoff error code `{doc_code}`')

    bundle_src = (REPO_ROOT / 'src' / 'veronica' / 'artifact_bundle.py').read_text(encoding='utf-8')
    real_bundle_codes = set(re.findall(r"'(artifact-bundle-[a-z0-9-]+)(?::\{rev\})?'", bundle_src))
    for raw_bundle_tok in re.findall(r'`(artifact-bundle-[a-z0-9_.*:<>-]+)`', sec7):
        if raw_bundle_tok.endswith('-*'):
            prefix = raw_bundle_tok[:-1]
            if not any(code.startswith(prefix) for code in real_bundle_codes):
                errors.append(f'{doc_label}: section 7 documents unknown CAP-14 bundle error prefix `{raw_bundle_tok}`')
        else:
            base_code = raw_bundle_tok.split(':', 1)[0]
            if base_code not in real_bundle_codes:
                errors.append(f'{doc_label}: section 7 documents unknown CAP-14 bundle error code `{raw_bundle_tok}`')

    sec7_patterns = (
        (
            'ZIP revision count cap',
            rf'`1`–`{MAX_BUNDLE_ITEMS}`\s*(?:revision IDs|个修订版)',
        ),
        (
            'ZIP single file cap',
            rf'(?:`<= {MAX_SINGLE_FILE_BYTES // (1024 * 1024)} MiB`\s*per file|单文件\s*`<= {MAX_SINGLE_FILE_BYTES // (1024 * 1024)} MiB`)',
        ),
        (
            'ZIP uncompressed total cap',
            rf'(?:`<= {MAX_TOTAL_UNCOMPRESSED_BYTES // (1024 * 1024)} MiB`\s*uncompressed total|未压缩总量\s*`<= {MAX_TOTAL_UNCOMPRESSED_BYTES // (1024 * 1024)} MiB`)',
        ),
        (
            'ZIP output cap',
            rf'(?:`<= {MAX_OUTPUT_ZIP_BYTES // (1024 * 1024)} MiB`\s*final ZIP output|最终 ZIP 产物\s*`<= {MAX_OUTPUT_ZIP_BYTES // (1024 * 1024)} MiB`)',
        ),
        (
            'ZIP companion text cap',
            rf'`companion_text <= {MAX_COMPANION_TEXT_BYTES // 1024} KiB`',
        ),
        (
            'handoff slot count cap',
            rf'`1`–`{MAX_HANDOFF_SLOTS}`\s*(?:slots|个槽位)',
        ),
        (
            'handoff single slot cap',
            rf'(?:`<= {MAX_SINGLE_SLOT_BYTES // (1024 * 1024)} MiB`\s*per slot|单槽\s*`<= {MAX_SINGLE_SLOT_BYTES // (1024 * 1024)} MiB`)',
        ),
        (
            'handoff total source cap',
            rf'(?:`<= {MAX_TOTAL_SOURCE_BYTES // (1024 * 1024)} MiB`\s*total source bytes|源文件总量\s*`<= {MAX_TOTAL_SOURCE_BYTES // (1024 * 1024)} MiB`)',
        ),
        (
            'handoff total egress cap',
            rf'(?:`<= {MAX_TOTAL_EGRESS_CAP_BYTES // (1024 * 1024)} MiB`\s*total egress cap|总外发流量\s*`<= {MAX_TOTAL_EGRESS_CAP_BYTES // (1024 * 1024)} MiB`)',
        ),
        (
            'handoff slot fetch budget',
            rf'(?:max `{MAX_SLOT_FETCHES}` GET fetches per slot|单槽最多 `{MAX_SLOT_FETCHES}` 次 GET 拉取)',
        ),
        (
            'handoff prepare budget',
            rf'(?:max `{MAX_PREPARES_PER_HANDOFF}` prepares per handoff|单交接最多 `{MAX_PREPARES_PER_HANDOFF}` 次 `prepare`)',
        ),
        (
            'handoff TTL bounds',
            rf'TTL `{MIN_HANDOFF_TTL_SECONDS}`–`{MAX_HANDOFF_TTL_SECONDS}s`[^\n]*`{DEFAULT_HANDOFF_TTL_SECONDS}s`[^\n]*`<= {MEDIA_CAP_MAX_TTL_SECONDS}s`',
        ),
        (
            'handoff active quota ceiling',
            rf'`{MAX_ACTIVE_HANDOFFS_PER_TENANT}`\s*(?:active external share/handoff|个活跃对外分享/交接)',
        ),
        (
            'handoff title and plain_text caps',
            rf'`title <= {MAX_TITLE_CHARS}`[^\n]*`plain_text <= {MAX_PLAIN_TEXT_CHARS}`',
        ),
        (
            'handoff live size policy errors',
            r'`403 handoff-policy-file-size-exceeded`[^\n]*`403 handoff-policy-total-size-exceeded`',
        ),
        (
            'handoff public access header',
            r'`X-Veronica-Handoff-Access: public`',
        ),
    )
    for desc, pat in sec7_patterns:
        if not re.search(pat, sec7):
            errors.append(f'{doc_label}: section 7 failed field-bound check for {desc}')

    return errors


def _validate_status_doc_metadata(
    text: str,
    *,
    is_zh: bool,
    openapi_count: int,
    partial_nums: list[str],
    planned_ids: list[str],
    doc_label: str,
) -> list[str]:
    """Row-scoped validation of OpenAPI path count and CAP partial/planned summary in STATUS*.md."""
    errors: list[str] = []
    cp_prefix = '| 企业控制平面与 Web Studio 模板 |' if is_zh else '| Enterprise Control Plane & Web Studio |'
    pef_prefix = '| 平台扩展底座与插件体系 |' if is_zh else '| Platform Extension Foundation |'

    cp_row = next((ln for ln in text.splitlines() if ln.startswith(cp_prefix)), None)
    pef_row = next((ln for ln in text.splitlines() if ln.startswith(pef_prefix)), None)
    if cp_row is None:
        errors.append(f'{doc_label}: missing Control Plane status row')
    else:
        cp_pat = (
            rf'(?<!\d){openapi_count}\s+个\s+OpenAPI\s+路径'
            if is_zh
            else rf'(?<!\d){openapi_count}\s+OpenAPI\s+paths\b'
        )
        if not re.search(cp_pat, cp_row):
            errors.append(f'{doc_label}: Control Plane row OpenAPI count does not match exact {openapi_count}')

    if pef_row is None:
        errors.append(f'{doc_label}: missing Platform Extension Foundation status row')
    else:
        cols = [c.strip() for c in pef_row.strip().strip('|').split('|')]
        status_cell = cols[1] if len(cols) >= 2 else ''
        partial_expr = '`CAP-' + '`/`'.join(partial_nums) + '`'
        partial_pat = (
            rf'{re.escape(partial_expr)}\s*为\s*`partial`'
            if is_zh
            else rf'{re.escape(partial_expr)}\s+`partial`'
        )
        if not re.search(partial_pat, status_cell):
            errors.append(f'{doc_label}: status cell missing exact partial list {partial_expr} marked `partial`')
        for pid in planned_ids:
            planned_pat = rf'`{re.escape(pid)}`\s*为\s*`planned`' if is_zh else rf'`{re.escape(pid)}`\s+`planned`'
            if not re.search(planned_pat, status_cell):
                errors.append(f'{doc_label}: status cell missing `{pid}` marked `planned`')

    return errors


def _validate_runtime_readme_lockfiles(
    readme_text: str,
    *,
    a2_lock: dict,
    a3_lock: dict,
) -> list[str]:
    """Row-scoped validation of tools/runtime/README.md against requirements.a2/a3.lock.json."""
    errors: list[str] = []
    for lock_name, label, lock_doc in (
        ('requirements.a2.lock.json', 'Option A2', a2_lock),
        ('requirements.a3.lock.json', 'Option A3', a3_lock),
    ):
        row = next((ln for ln in readme_text.splitlines() if ln.startswith(f'| [{lock_name}]')), None)
        if row is None:
            errors.append(f'tools/runtime/README.md: missing table row for {lock_name}')
            continue
        pkg_count = len(lock_doc['packages'])
        if not re.search(rf'(?<!\d){pkg_count}-package {re.escape(label)}\b', row):
            errors.append(f'tools/runtime/README.md: {lock_name} row package count drifted from {pkg_count}')
        py_target = str(lock_doc['target_python'])
        if not re.search(rf'\bCPython {re.escape(py_target)}\b', row):
            errors.append(f'tools/runtime/README.md: {lock_name} row Python target drifted from {py_target}')
        documented_plats = set(re.findall(r'`((?:linux|darwin)/[a-z0-9_]+)`', row))
        expected_plats = set(lock_doc['target_platforms'])
        if documented_plats != expected_plats:
            errors.append(
                f'tools/runtime/README.md: {lock_name} row platforms {sorted(documented_plats)} != {sorted(expected_plats)}'
            )
    return errors


def _validate_ts_exports(ts_sources_by_rel: dict[str, str]) -> list[str]:
    """Verify real (comment-stripped) TypeScript export declarations for documented SDK symbols."""
    checks: tuple[tuple[str, str], ...] = (
        ('apps/web/lib/workspace/structuredDocumentReducer.ts', r'(?m)^\s*export\s+function\s+reduceStructuredDocumentSnapshots\b'),
        ('apps/web/lib/workspace/structuredDocumentReducer.ts', r'(?m)^\s*export\s+function\s+computeStructuredDocumentScopeKey\b'),
        ('apps/web/lib/workspace/followups.ts', r'(?m)^\s*export\s+function\s+extractFollowUpsFromContent\b'),
        ('apps/web/lib/workspace/followups.ts', r'(?m)^\s*export\s+function\s+stripFollowUpFences\b'),
        ('apps/web/lib/workspace/svgTextLayout.ts', r'(?m)^\s*export\s+function\s+layoutSvgText\b'),
        ('apps/web/lib/workspace/liveJsonlView.ts', r'(?m)^\s*export\s+function\s+projectActiveJsonlSource\b'),
        ('apps/web/lib/workspace/staticSvgPolicy.ts', r'(?m)^\s*export\s+function\s+prepareSafeSvgForRasterization\b'),
        ('apps/web/lib/workspace/storeZip.ts', r'(?m)^\s*export\s+function\s+buildStoreZipBytes\b'),
        ('apps/web/lib/workspace/asyncExportGuard.ts', r'(?m)^\s*export\s+class\s+AsyncExportGenerationController\b'),
        ('apps/web/lib/workspace/compilerOutputGuard.ts', r'(?m)^\s*export\s+function\s+verifyCompiledFragmentInBrowserDom\b'),
        ('apps/web/lib/workspace/compilerOutputGuard.ts', r'(?m)^\s*export\s+const\s+CONSERVATIVE_SCRIPTLESS_POLICY\b'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*export\s+interface\s+StudioPluginHost\b'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*export\s+interface\s+StudioWorkspaceClient\b'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*saveDocument\s*:'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*prefillComposer\s*:'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*openInspectorTab\s*:'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*selectArtifact\s*:'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*openExtensionPage\s*:'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*requestAction\?\s*:'),
        ('apps/web/lib/workspace/studioPluginHost.ts', r'(?m)^\s*cancelAction\?\s*:'),
        ('apps/web/lib/workspace/qrSvg.ts', r'(?m)^\s*export\s+function\s+encodeQrMatrix\b'),
        ('apps/web/lib/workspace/qrSvg.ts', r'(?m)^\s*export\s+function\s+renderQrSvgString\b'),
        ('apps/web/lib/workspace/qrSvg.ts', r'(?m)^\s*export\s+function\s+isPrivateOrLocalHandoffHost\b'),
        ('apps/web/components/workspace/LiveCodeStreamPane.tsx', r'(?m)^\s*export\s+function\s+LiveCodeStreamPane\b'),
        ('apps/web/components/workspace/LiveStudioSplitPane.tsx', r'(?m)^\s*export\s+function\s+LiveStudioSplitPane\b'),
        ('apps/web/components/workspace/PresentationStageChrome.tsx', r'(?m)^\s*export\s+function\s+PresentationStageChrome\b'),
        ('apps/web/components/workspace/LocalQrHandoffModal.tsx', r'(?m)^\s*export\s+function\s+LocalQrHandoffModal\b'),
        ('apps/web/components/ui/stability.tsx', r'(?m)^\s*export\s+const\s+ScrollViewport\b'),
        ('apps/web/components/ui/stability.tsx', r'(?m)^\s*export\s+function\s+PageCanvas\b'),
        ('apps/web/components/ui/stability.tsx', r'(?m)^\s*export\s+function\s+CardGrid\b'),
        ('apps/web/components/ui/stability.tsx', r'(?m)^\s*export\s+function\s+MetricValue\b'),
    )
    errors: list[str] = []
    for rel_src, pattern in checks:
        stripped = _strip_ts_comments(ts_sources_by_rel[rel_src])
        if not re.search(pattern, stripped):
            errors.append(f'Expected active TS export missing from {rel_src}: {pattern}')
    return errors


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
        for foundation_path in (FOUNDATION_DOC_PATH, FOUNDATION_DOC_ZH_PATH):
            self.assertTrue(
                foundation_path.is_file(),
                msg=f'Missing foundation ledger doc: {foundation_path.relative_to(REPO_ROOT)}',
            )
            doc_text = foundation_path.read_text(encoding='utf-8')
            raw_doc_rows = _DOC_CAP_ROW_RE.findall(doc_text)
            self.assertEqual(
                len(raw_doc_rows),
                len({cap_id for cap_id, _ in raw_doc_rows}),
                msg=f'Duplicate CAP ID row found in {foundation_path.relative_to(REPO_ROOT)}',
            )
            doc_rows = dict(raw_doc_rows)
            self.assertEqual(
                set(doc_rows.keys()),
                set(cap_by_id.keys()),
                msg=f'CAP ID set mismatch in {foundation_path.relative_to(REPO_ROOT)}',
            )
            for cap_id, doc_status in doc_rows.items():
                self.assertEqual(
                    doc_status,
                    cap_by_id[cap_id].status,
                    msg=(
                        f'Status mismatch for {cap_id} in {foundation_path.relative_to(REPO_ROOT)}: '
                        f'doc={doc_status} ledger={cap_by_id[cap_id].status}'
                    ),
                )

        # Verify bilingual switcher directions on all paired EN <-> zh-CN docs
        bilingual_pairs = (
            (FOUNDATION_DOC_PATH, FOUNDATION_DOC_ZH_PATH),
            (INTAKE_DOC_PATH, INTAKE_DOC_ZH_PATH),
            (SDK_DOC_PATH, SDK_DOC_ZH_PATH),
            (WEB_DEV_GUIDE_PATH, WEB_DEV_GUIDE_ZH_PATH),
            (BROWSER_CONNECTOR_DOC_PATH, BROWSER_CONNECTOR_DOC_ZH_PATH),
            (MINIMAL_TEMPLATE_README_PATH, MINIMAL_TEMPLATE_README_ZH_PATH),
            (REPO_ROOT / 'docs' / 'DEPLOYMENT.md', REPO_ROOT / 'docs' / 'DEPLOYMENT.zh-CN.md'),
            (REPO_ROOT / 'docs' / 'EXAMPLES.md', REPO_ROOT / 'docs' / 'EXAMPLES.zh-CN.md'),
            (REPO_ROOT / 'docs' / 'README.md', REPO_ROOT / 'docs' / 'README.zh-CN.md'),
            (REPO_ROOT / 'README.md', REPO_ROOT / 'README.zh-CN.md'),
            (REPO_ROOT / 'STATUS.md', REPO_ROOT / 'STATUS.zh-CN.md'),
        )
        for en_path, zh_path in bilingual_pairs:
            en_errs = _validate_language_switcher(
                en_path.read_text(encoding='utf-8'),
                self_filename=en_path.name,
                companion_filename=zh_path.name,
                expect_companion_is_zh=True,
                doc_label=str(en_path.relative_to(REPO_ROOT)),
            )
            self.assertEqual(en_errs, [], msg='\n'.join(en_errs))
            zh_errs = _validate_language_switcher(
                zh_path.read_text(encoding='utf-8'),
                self_filename=zh_path.name,
                companion_filename=en_path.name,
                expect_companion_is_zh=False,
                doc_label=str(zh_path.relative_to(REPO_ROOT)),
            )
            self.assertEqual(zh_errs, [], msg='\n'.join(zh_errs))

        docs_to_check = (
            FOUNDATION_DOC_PATH,
            FOUNDATION_DOC_ZH_PATH,
            INTAKE_DOC_PATH,
            INTAKE_DOC_ZH_PATH,
            SDK_DOC_PATH,
            SDK_DOC_ZH_PATH,
            WEB_DEV_GUIDE_PATH,
            WEB_DEV_GUIDE_ZH_PATH,
            BROWSER_CONNECTOR_DOC_PATH,
            BROWSER_CONNECTOR_DOC_ZH_PATH,
            MINIMAL_TEMPLATE_README_PATH,
            MINIMAL_TEMPLATE_README_ZH_PATH,
            REPO_ROOT / 'docs' / 'DEPLOYMENT.md',
            REPO_ROOT / 'docs' / 'DEPLOYMENT.zh-CN.md',
            REPO_ROOT / 'docs' / 'EXAMPLES.md',
            REPO_ROOT / 'docs' / 'EXAMPLES.zh-CN.md',
            REPO_ROOT / 'docs' / 'BUSINESS_DEVELOPMENT_GUIDE.md',
            REPO_ROOT / 'docs' / 'PLUGIN_AND_SANDBOX_GUIDE.md',
            REPO_ROOT / 'docs' / 'CAPABILITY_HUB.zh-CN.md',
            REPO_ROOT / 'docs' / 'PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md',
            REPO_ROOT / 'docs' / 'SANDBOX_PROVIDERS.zh-CN.md',
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.md',
            REPO_ROOT / 'docs' / 'README.md',
            REPO_ROOT / 'docs' / 'README.zh-CN.md',
            REPO_ROOT / 'apps' / 'web' / 'extensions' / 'README.md',
            REPO_ROOT / 'apps' / 'web' / 'plugins' / 'packs' / 'README.md',
            REPO_ROOT / 'apps' / 'web' / 'README.md',
            REPO_ROOT / 'extensions' / 'README.md',
            REPO_ROOT / 'tools' / 'runtime' / 'README.md',
            REPO_ROOT / 'README.md',
            REPO_ROOT / 'README.zh-CN.md',
            REPO_ROOT / 'STATUS.md',
            REPO_ROOT / 'STATUS.zh-CN.md',
            REPO_ROOT / 'AGENTS.md',
        )
        for doc_path in docs_to_check:
            self.assertTrue(
                doc_path.is_file(),
                msg=f'Missing expected documentation file: {doc_path.relative_to(REPO_ROOT)}',
            )
            text = doc_path.read_text(encoding='utf-8')
            all_links = _extract_markdown_links(text) + _extract_html_anchor_hrefs(text)
            for raw_link in all_links:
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
            FOUNDATION_DOC_ZH_PATH,
            INTAKE_DOC_PATH,
            INTAKE_DOC_ZH_PATH,
            SDK_DOC_PATH,
            SDK_DOC_ZH_PATH,
            WEB_DEV_GUIDE_PATH,
            WEB_DEV_GUIDE_ZH_PATH,
            BROWSER_CONNECTOR_DOC_PATH,
            BROWSER_CONNECTOR_DOC_ZH_PATH,
            MINIMAL_TEMPLATE_README_PATH,
            MINIMAL_TEMPLATE_README_ZH_PATH,
            REPO_ROOT / 'docs' / 'ARCHITECTURE.md',
            REPO_ROOT / 'docs' / 'ARCHITECTURE.zh-CN.md',
            REPO_ROOT / 'docs' / 'QUICKSTART.md',
            REPO_ROOT / 'docs' / 'QUICKSTART.zh-CN.md',
            REPO_ROOT / 'docs' / 'ROADMAP.md',
            REPO_ROOT / 'docs' / 'ROADMAP.zh-CN.md',
            REPO_ROOT / 'docs' / 'VERIFICATION.md',
            REPO_ROOT / 'docs' / 'VERIFICATION.zh-CN.md',
            REPO_ROOT / 'docs' / 'REFERENCES.md',
            REPO_ROOT / 'docs' / 'REFERENCES.zh-CN.md',
            REPO_ROOT / 'docs' / 'TERMINOLOGY.md',
            REPO_ROOT / 'docs' / 'TERMINOLOGY.zh-CN.md',
            REPO_ROOT / 'docs' / 'DEPLOYMENT.md',
            REPO_ROOT / 'docs' / 'DEPLOYMENT.zh-CN.md',
            REPO_ROOT / 'docs' / 'EXAMPLES.md',
            REPO_ROOT / 'docs' / 'EXAMPLES.zh-CN.md',
            REPO_ROOT / 'docs' / 'BUSINESS_DEVELOPMENT_GUIDE.md',
            REPO_ROOT / 'docs' / 'PLUGIN_AND_SANDBOX_GUIDE.md',
            REPO_ROOT / 'docs' / 'CAPABILITY_HUB.zh-CN.md',
            REPO_ROOT / 'docs' / 'PREVIEW_SYSTEM_ARCHITECTURE.zh-CN.md',
            REPO_ROOT / 'docs' / 'SANDBOX_PROVIDERS.zh-CN.md',
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.md',
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md',
            REPO_ROOT / 'docs' / 'README.md',
            REPO_ROOT / 'docs' / 'README.zh-CN.md',
            REPO_ROOT / 'apps' / 'web' / 'extensions' / 'README.md',
            REPO_ROOT / 'apps' / 'web' / 'plugins' / 'packs' / 'README.md',
            REPO_ROOT / 'apps' / 'web' / 'README.md',
            REPO_ROOT / 'examples' / 'README.md',
            REPO_ROOT / 'extensions' / 'README.md',
            REPO_ROOT / 'modules' / 'README.md',
            REPO_ROOT / 'modules' / 'README.zh-CN.md',
            REPO_ROOT / 'tools' / 'runtime' / 'README.md',
            REPO_ROOT / 'tools' / 'witness_go' / 'README.md',
            REPO_ROOT / 'tools' / 'witness_go' / 'README.zh-CN.md',
            REPO_ROOT / 'README.md',
            REPO_ROOT / 'README.zh-CN.md',
            REPO_ROOT / 'SECURITY.md',
            REPO_ROOT / 'SECURITY.zh-CN.md',
            REPO_ROOT / 'STATUS.md',
            REPO_ROOT / 'STATUS.zh-CN.md',
            REPO_ROOT / 'AGENTS.md',
        )
        jargon_errors: list[str] = []
        for doc_path in human_docs:
            text = doc_path.read_text(encoding='utf-8')
            rel = doc_path.relative_to(REPO_ROOT)
            self.assertIsNone(_HEX40_OR_64_RE.search(text), msg=f'Raw 40/64-hex hash found in {rel}')
            self.assertIsNone(_ABS_PATH_RE.search(text), msg=f'Local absolute path found in {rel}')
            self.assertIsNone(_DISALLOWED_TOOL_NAMES_RE.search(text), msg=f'Tool-specific name found in {rel}')
            jargon_errors.extend(_validate_human_doc_no_internal_jargon(text, doc_label=str(rel)))
        self.assertEqual(jargon_errors, [], msg='\n'.join(jargon_errors))

    def test_source_driven_protocol_and_metadata_sync(self) -> None:
        openapi_methods = _openapi_methods_by_path()
        openapi_count = len(openapi_methods)

        # 1. Both EN and ZH SDK docs match real OpenAPI routes+methods, state machine, and Python contract constants
        for sdk_path in (SDK_DOC_PATH, SDK_DOC_ZH_PATH):
            errs = _validate_sdk_doc_protocol_facts(
                sdk_path.read_text(encoding='utf-8'),
                doc_label=str(sdk_path.relative_to(REPO_ROOT)),
                openapi_methods=openapi_methods,
            )
            self.assertEqual(errs, [], msg='\n'.join(errs))

        # 2. STATUS.md and STATUS.zh-CN.md row-scoped OpenAPI count & partial/planned CAP lists
        reg = _load_registry_module()
        partial_nums = [
            entry.cap_id.split('-', 1)[1]
            for entry in reg.PLATFORM_CAPABILITIES
            if entry.status == 'partial'
        ]
        planned_ids = [entry.cap_id for entry in reg.PLATFORM_CAPABILITIES if entry.status == 'planned']
        for rel_status, is_zh in (('STATUS.md', False), ('STATUS.zh-CN.md', True)):
            st_errs = _validate_status_doc_metadata(
                (REPO_ROOT / rel_status).read_text(encoding='utf-8'),
                is_zh=is_zh,
                openapi_count=openapi_count,
                partial_nums=partial_nums,
                planned_ids=planned_ids,
                doc_label=rel_status,
            )
            self.assertEqual(st_errs, [], msg='\n'.join(st_errs))

        # 3. tools/runtime/README.md row-scoped lockfile parity
        runtime_readme = (REPO_ROOT / 'tools' / 'runtime' / 'README.md').read_text(encoding='utf-8')
        a2_lock = json.loads((REPO_ROOT / 'tools' / 'runtime' / 'requirements.a2.lock.json').read_text(encoding='utf-8'))
        a3_lock = json.loads((REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json').read_text(encoding='utf-8'))
        rt_errs = _validate_runtime_readme_lockfiles(runtime_readme, a2_lock=a2_lock, a3_lock=a3_lock)
        self.assertEqual(rt_errs, [], msg='\n'.join(rt_errs))

        # 4. Comment-stripped real TypeScript export verification
        ts_rels = (
            'apps/web/lib/workspace/structuredDocumentReducer.ts',
            'apps/web/lib/workspace/followups.ts',
            'apps/web/lib/workspace/svgTextLayout.ts',
            'apps/web/lib/workspace/liveJsonlView.ts',
            'apps/web/lib/workspace/staticSvgPolicy.ts',
            'apps/web/lib/workspace/storeZip.ts',
            'apps/web/lib/workspace/asyncExportGuard.ts',
            'apps/web/lib/workspace/compilerOutputGuard.ts',
            'apps/web/lib/workspace/studioPluginHost.ts',
            'apps/web/lib/workspace/qrSvg.ts',
            'apps/web/components/workspace/LiveCodeStreamPane.tsx',
            'apps/web/components/workspace/LiveStudioSplitPane.tsx',
            'apps/web/components/workspace/PresentationStageChrome.tsx',
            'apps/web/components/workspace/LocalQrHandoffModal.tsx',
            'apps/web/components/ui/stability.tsx',
        )
        ts_sources = {rel: (REPO_ROOT / rel).read_text(encoding='utf-8') for rel in ts_rels}
        ts_errs = _validate_ts_exports(ts_sources)
        self.assertEqual(ts_errs, [], msg='\n'.join(ts_errs))

    def test_doc_protocol_validators_reject_drift_counterexamples(self) -> None:
        """Negative in-memory counterexamples proving CI rejects protocol, metadata, parser, and TS drift."""
        openapi_methods = _openapi_methods_by_path()
        base_sdk = SDK_DOC_PATH.read_text(encoding='utf-8')

        sdk_mutations: tuple[tuple[str, str, str], ...] = (
            ('TTL max drift', '`30`–`3600`', '`30`–`36000`'),
            ('public route typo', '/v1/public/handoff/{token}', '/v1/public/missing'),
            ('CAP-03 relative route typo', '`POST actions/{action_id}/consume`', '`POST actions/{action_id}/bogus`'),
            ('CAP-14 HTTP method mismatch', '`POST /v1/public/handoff/{token}/prepare`', '`DELETE /v1/public/handoff/{token}/prepare`'),
            ('state machine edge drift', 'approved --> consumed:', 'approved --> rejected:'),
            ('invalid failure transition', 'consumed --> execution_failed:', 'approved --> execution_failed:'),
            ('SoD guard drift', 'enforce_sod=true, or sensitive prefix', 'enforce_sod=false, or sensitive prefix'),
            ('action cap drift', 'max `256` actions', 'max `500` actions'),
            ('single slot cap drift', '`<= 16 MiB` per slot', '`<= 99 MiB` per slot'),
            ('digest field drift', 'message_sha256', 'message_md5'),
            ('prose digest field drift', '`message_sha256`', '`message_md5`'),
            ('unlabeled extra Mermaid edge', 'approved --> expired: TTL elapsed', 'approved --> expired: TTL elapsed\n    approved --> rejected'),
            ('fake Mermaid closing fence bypass', 'approved --> expired: TTL elapsed', 'approved --> expired: TTL elapsed\n```oops\n    approved --> rejected'),
            ('CAP-08 error suffix drift', '`external-skill-revision-revoked`', '`external-skill-revision-revoked-extra`'),
            ('CAP-14 bundle suffix drift', '`artifact-bundle-revision-unavailable:<rev>`', '`artifact-bundle-revision-unavailable-extra:<rev>`'),
            ('CAP-14 bundle wildcard prefix drift', '`artifact-bundle-invalid-*`', '`artifact-bundle-bogus-*`'),
        )
        for label, old, new in sdk_mutations:
            mutated = base_sdk.replace(old, new, 1)
            self.assertNotEqual(mutated, base_sdk, msg=f'Mutation setup failed for {label}')
            errs = _validate_sdk_doc_protocol_facts(mutated, doc_label=label, openapi_methods=openapi_methods)
            self.assertTrue(errs, msg=f'Counterexample unexpectedly passed: {label}')

        # Broken switcher (self-pointing, single-line backtick, AND cross-line backtick) must fail
        for label, old, new in (
            (
                'self-pointing switcher',
                '<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>',
                '<a href="EXTENSION_SDK_GUIDE.md">简体中文</a>',
            ),
            (
                'backtick-wrapped switcher',
                '<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>',
                '`<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>`',
            ),
            (
                'cross-line backtick-wrapped switcher',
                '<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>',
                '`\n<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>\n`',
            ),
            (
                'cross-line backtick switcher spanning past line 35',
                '<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>',
                '`\n<a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a>\n' + ('filler\n' * 35) + '`',
            ),
        ):
            mutated = base_sdk.replace(old, new, 1)
            self.assertNotEqual(mutated, base_sdk)
            errs = _validate_language_switcher(
                mutated,
                self_filename='EXTENSION_SDK_GUIDE.md',
                companion_filename='EXTENSION_SDK_GUIDE.zh-CN.md',
                expect_companion_is_zh=True,
                doc_label=label,
            )
            self.assertTrue(errs, msg=f'Counterexample unexpectedly passed: {label}')

        # Markdown / HTML parser edge cases (indented fences, longer closing tilde fence, multiline inline code, apostrophe paths)
        sample_md = (
            "  ```md\n"
            "  [ignored](nonexistent.md)\n"
            "  ```\n"
            "~~~\n"
            "[ignored-tilde](bad.md)\n"
            "~~~~\n"
            "Inline `<a href=\"ignored.md\">x</a>` and `\n<a href=\"ignored2.md\">y</a>\n` and [valid](it's/doc.md \"quoted title\").\n"
        )
        self.assertEqual(_extract_markdown_links(sample_md), ["it's/doc.md"])
        self.assertEqual(_extract_html_anchor_hrefs(sample_md), [])

        # STATUS.md row-scoped counterexamples (1182 paths, partial/planned -> ready)
        reg = _load_registry_module()
        partial_nums = [e.cap_id.split('-', 1)[1] for e in reg.PLATFORM_CAPABILITIES if e.status == 'partial']
        planned_ids = [e.cap_id for e in reg.PLATFORM_CAPABILITIES if e.status == 'planned']
        status_en = (REPO_ROOT / 'STATUS.md').read_text(encoding='utf-8')
        openapi_count = len(openapi_methods)
        for label, old, new in (
            ('STATUS OpenAPI 1182', f'{openapi_count} OpenAPI paths', f'1{openapi_count} OpenAPI paths'),
            ('STATUS partial->ready', '`partial`', '`ready`'),
            ('STATUS planned->ready', '`planned`', '`ready`'),
        ):
            mutated = status_en.replace(old, new, 1)
            self.assertNotEqual(mutated, status_en)
            errs = _validate_status_doc_metadata(
                mutated,
                is_zh=False,
                openapi_count=openapi_count,
                partial_nums=partial_nums,
                planned_ids=planned_ids,
                doc_label=label,
            )
            self.assertTrue(errs, msg=f'Counterexample unexpectedly passed: {label}')

        # tools/runtime/README.md row-scoped counterexamples (A2 Python 3.13 & wrong platform)
        runtime_readme = (REPO_ROOT / 'tools' / 'runtime' / 'README.md').read_text(encoding='utf-8')
        a2_lock = json.loads((REPO_ROOT / 'tools' / 'runtime' / 'requirements.a2.lock.json').read_text(encoding='utf-8'))
        a3_lock = json.loads((REPO_ROOT / 'tools' / 'runtime' / 'requirements.a3.lock.json').read_text(encoding='utf-8'))
        for label, old, new in (
            ('A2 Python 3.13', 'CPython 3.14', 'CPython 3.13'),
            ('A2 wrong platform', '`darwin/arm64`', '`linux/riscv64`'),
        ):
            mutated = runtime_readme.replace(old, new, 1)
            self.assertNotEqual(mutated, runtime_readme)
            errs = _validate_runtime_readme_lockfiles(mutated, a2_lock=a2_lock, a3_lock=a3_lock)
            self.assertTrue(errs, msg=f'Counterexample unexpectedly passed: {label}')

        # Commented-out TS export must fail
        ts_rels = (
            'apps/web/lib/workspace/structuredDocumentReducer.ts',
            'apps/web/lib/workspace/followups.ts',
            'apps/web/lib/workspace/svgTextLayout.ts',
            'apps/web/lib/workspace/liveJsonlView.ts',
            'apps/web/lib/workspace/staticSvgPolicy.ts',
            'apps/web/lib/workspace/storeZip.ts',
            'apps/web/lib/workspace/asyncExportGuard.ts',
            'apps/web/lib/workspace/compilerOutputGuard.ts',
            'apps/web/lib/workspace/studioPluginHost.ts',
            'apps/web/lib/workspace/qrSvg.ts',
            'apps/web/components/workspace/LiveCodeStreamPane.tsx',
            'apps/web/components/workspace/LiveStudioSplitPane.tsx',
            'apps/web/components/workspace/PresentationStageChrome.tsx',
            'apps/web/components/workspace/LocalQrHandoffModal.tsx',
            'apps/web/components/ui/stability.tsx',
        )
        ts_sources = {rel: (REPO_ROOT / rel).read_text(encoding='utf-8') for rel in ts_rels}
        ts_sources['apps/web/lib/workspace/qrSvg.ts'] = ts_sources['apps/web/lib/workspace/qrSvg.ts'].replace(
            'export function encodeQrMatrix', '// export function encodeQrMatrix', 1
        )
        ts_errs = _validate_ts_exports(ts_sources)
        self.assertTrue(any('encodeQrMatrix' in e for e in ts_errs), msg=f'Expected commented TS export failure, got: {ts_errs}')

        # Internal jargon guard must reject cryptic internal codes in prose while allowing code spans/fences & CAP-xx IDs
        for bad_sample in (
            'This guide relies on BP01 state authority.',
            'Enforces BP03R2 erasure and BP03R3 scanning.',
            'Registers a custom B08 module and B07 skill catalog.',
            'Configure CT42 routing rules in the console.',
            'Use Track 2 or Track-2 scriptless framing.',
            'Delivered in Wave 3 and tracked as P0-01 / P1-12.',
            'Split across lines:\nWave\n2 rollout.',
        ):
            errs = _validate_human_doc_no_internal_jargon(bad_sample, doc_label='counterexample.md')
            self.assertTrue(errs, msg=f'Jargon counterexample unexpectedly passed: {bad_sample!r}')

        clean_sample = (
            'Veronica enforces verified session erasure (`CAP-03`, `CAP-14`) and compiler-scoped scriptless preview (`CAP-05`).\n'
            'Exact wire error codes like `share-item-bp03r3-blocked`, `b08_module`, and `WECHAT_TRACK2_POLICY` live in code spans.\n'
            '```json\n'
            '{"error": "BP03R2", "source": "B08", "route": "CT42", "wave": "Wave 2"}\n'
            '```\n'
        )
        self.assertEqual(
            _validate_human_doc_no_internal_jargon(clean_sample, doc_label='clean.md'),
            [],
        )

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
            'apps/web/lib/workspace/followups.ts',
            'apps/web/lib/workspace/svgTextLayout.ts',
            'apps/web/lib/workspace/liveJsonlView.ts',
            'apps/web/lib/workspace/staticSvgPolicy.ts',
            'apps/web/lib/workspace/storeZip.ts',
            'apps/web/lib/workspace/asyncExportGuard.ts',
            'apps/web/lib/workspace/svgRasterize.browser.ts',
            'apps/web/lib/workspace/studioPluginHost.ts',
            'apps/web/lib/workspace/qrSvg.ts',
            'apps/web/components/workspace/LiveCanvasShell.tsx',
            'apps/web/components/workspace/LiveCodeStreamPane.tsx',
            'apps/web/components/workspace/LiveStudioSplitPane.tsx',
            'apps/web/components/workspace/useStudioTransientState.ts',
            'apps/web/components/workspace/PresentationStageChrome.tsx',
            'apps/web/components/workspace/LocalQrHandoffModal.tsx',
            'apps/web/sdk/index.ts',
            'apps/web/components/ui/stability.tsx',
            'apps/web/lib/capabilities/uiCapabilityManifest.ts',
            'apps/web/server/standalone/router.ts',
            'apps/web/server/standalone/runtimeConfig.ts',
            'apps/web/server/standalone/securityHeaders.ts',
            'apps/web/server/standalone/connectorChannel.ts',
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

        # Verify SDK documentation (EN + ZH) matches actual exported starter IDs and Wave 1/2 APIs
        starter_src = (REPO_ROOT / 'apps' / 'web' / 'plugins' / 'starterTemplates.tsx').read_text(encoding='utf-8')
        self.assertIn("id: 'skill.template.deck'", starter_src)
        required_sdk_symbols = (
            'skill.template.deck',
            'reduceStructuredDocumentSnapshots',
            'computeStructuredDocumentScopeKey',
            'extractFollowUpsFromContent',
            'stripFollowUpFences',
            'layoutSvgText',
            'prepareSafeSvgForRasterization',
            'buildStoreZipBytes',
            'LiveCodeStreamPane',
            'LiveStudioSplitPane',
            'prefillComposer',
            'openInspectorTab',
            'selectArtifact',
            'openExtensionPage',
            'verifyCompiledFragmentInBrowserDom',
            'CONSERVATIVE_SCRIPTLESS_POLICY',
            'saveDocument',
            'requestAction',
            'cancelAction',
            'encodeQrMatrix',
            'renderQrSvgString',
            'isPrivateOrLocalHandoffHost',
            'PresentationStageChrome',
            'LocalQrHandoffModal',
            'VERONICA_EXTRA_SKILLS_CATALOG_DIGEST',
            'VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS',
            'VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL',
        )
        for sdk_path in (SDK_DOC_PATH, SDK_DOC_ZH_PATH):
            sdk_text = sdk_path.read_text(encoding='utf-8')
            rel = sdk_path.relative_to(REPO_ROOT)
            self.assertNotIn('skill.deck.creator', sdk_text, msg=f'Stale starter skill ID in {rel}')
            for real_symbol in required_sdk_symbols:
                self.assertIn(real_symbol, sdk_text, msg=f'{rel} missing real exported symbol: {real_symbol}')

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

        imported_dir_by_symbol: dict[str, str] = {}
        for m in re.finditer(
            r"(?m)^\s*import\s+(?!type\b)((?:(?!\bfrom\b)[^;])+?)\s+from\s+['\"]\.\./([a-zA-Z0-9_-]+)/[^'\"]+['\"]",
            catalog_src,
            re.DOTALL,
        ):
            clause = m.group(1).strip()
            pack_dir_name = m.group(2)
            named_match = re.search(r'\{([^}]+)\}', clause)
            if named_match:
                for raw_sym in named_match.group(1).split(','):
                    clean = re.sub(r'^type\s+', '', raw_sym.strip())
                    if not clean:
                        continue
                    sym = clean.split()[-1]
                    imported_dir_by_symbol[sym] = pack_dir_name
            ns_match = re.search(r'\*\s+as\s+([A-Za-z_$][A-Za-z0-9_$]*)', clause)
            if ns_match:
                imported_dir_by_symbol[ns_match.group(1)] = pack_dir_name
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
                jargon_errs = _validate_human_doc_no_internal_jargon(text, doc_label=str(rel))
                self.assertEqual(jargon_errs, [], msg='\n'.join(jargon_errs))

                all_links = _extract_markdown_links(text) + _extract_html_anchor_hrefs(text)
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
        self.assertIn('gemini_generate', cap13.summary)
        self.assertIn('input_cache_read', cap13.summary)
        self.assertIn('Langfuse v4', cap13.deferred_notes)
        self.assertIn('test_langfuse_live_smoke.py', cap13.deferred_notes)
        self.assertIn('BP03R2', cap13.deferred_notes)

        for dialect in ('standard', 'langfuse_v3', 'langfuse_v4'):
            self.assertEqual(build_otlp_projector(dialect).dialect_name, dialect)

        for foundation_path in (FOUNDATION_DOC_PATH, FOUNDATION_DOC_ZH_PATH):
            foundation_text = foundation_path.read_text(encoding='utf-8')
            self.assertIn('Langfuse v4', foundation_text, msg=f'Missing Langfuse v4 in {foundation_path.name}')
            self.assertIn('tests/integration/test_langfuse_live_smoke.py', foundation_text)
        self.assertIn('`CAP-13` (`partial`)', FOUNDATION_DOC_PATH.read_text(encoding='utf-8'))

        obs_docs = (
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.md',
            REPO_ROOT / 'docs' / 'OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md',
        )
        for obs_path in obs_docs:
            self.assertTrue(obs_path.is_file(), msg=f'Missing bilingual observability guide: {obs_path.name}')
            obs_doc = obs_path.read_text(encoding='utf-8')
            self.assertIn('4.107.0', obs_doc)
            self.assertIn('26.3.87.14', obs_doc)
            self.assertIn('langfuse_v4', obs_doc)
            self.assertIn('langfuse_v3', obs_doc)
            self.assertIn('x-langfuse-ingestion-version: 4', obs_doc)
            self.assertIn('observability.otlp.yaml', obs_doc)
            self.assertIn('governed_otlp_langfuse_demo.py', obs_doc)
            self.assertIsNone(_HEX40_OR_64_RE.search(obs_doc), msg=f'Raw SHA hash found in {obs_path.name}')
            self.assertIsNone(_ABS_PATH_RE.search(obs_doc), msg=f'Local absolute path found in {obs_path.name}')
            self.assertIsNone(_DISALLOWED_TOOL_NAMES_RE.search(obs_doc), msg=f'Tool name found in {obs_path.name}')
            for raw_link in _extract_markdown_links(obs_doc) + _extract_html_anchor_hrefs(obs_doc):
                link = raw_link.strip()
                if not link or link.startswith(('http://', 'https://', 'mailto:', '#')):
                    continue
                target_part = link.split('#', 1)[0]
                if target_part:
                    self.assertTrue(
                        (obs_path.parent / target_part).resolve().exists(),
                        msg=f'Broken relative link in {obs_path.name}: {raw_link}',
                    )

        compose_text = (REPO_ROOT / 'deploy' / 'compose' / 'observability.langfuse.yaml').read_text(encoding='utf-8')
        self.assertIn('docker.io/langfuse/langfuse:4.107.0', compose_text)
        self.assertIn('docker.io/langfuse/langfuse-worker:4.107.0', compose_text)
        self.assertIn('docker.io/clickhouse/clickhouse-server:26.3.87.14', compose_text)
        self.assertIn('VERONICA_OTLP_PROJECTION: ${VERONICA_OTLP_PROJECTION:-langfuse_v4}', compose_text)
        self.assertIn('VERONICA_LANGFUSE_INGESTION_VERSION: ${VERONICA_LANGFUSE_INGESTION_VERSION:-}', compose_text)
        self.assertNotIn('VERONICA_LANGFUSE_INGESTION_VERSION: ${VERONICA_LANGFUSE_INGESTION_VERSION:-4}', compose_text)
        self.assertIn(
            'VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS: ${VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS:-${LANGFUSE_EGRESS_SUBNET:-172.30.240.0/24}}',
            compose_text,
        )
        self.assertEqual(compose_text.count('ports:'), 1, msg='Only langfuse-web may publish a host port')

        ext_compose_path = REPO_ROOT / 'deploy' / 'compose' / 'observability.otlp.yaml'
        self.assertTrue(ext_compose_path.is_file(), msg='Missing backend-free external OTLP overlay')
        ext_compose_text = ext_compose_path.read_text(encoding='utf-8')
        self.assertEqual(ext_compose_text.count('ports:'), 0, msg='External OTLP overlay must not publish host ports')
        self.assertIn('VERONICA_OTLP_ENDPOINT: ${VERONICA_OTLP_ENDPOINT:-}', ext_compose_text)
        self.assertIn('VERONICA_OTLP_ALLOW_PUBLIC_HTTPS: ${VERONICA_OTLP_ALLOW_PUBLIC_HTTPS:-}', ext_compose_text)
        self.assertNotIn('VERONICA_OTLP_ALLOW_PUBLIC_HTTPS: ${VERONICA_OTLP_ALLOW_PUBLIC_HTTPS:-true}', ext_compose_text)

        demo_path = REPO_ROOT / 'examples' / 'governed_otlp_langfuse_demo.py'
        self.assertTrue(demo_path.is_file(), msg='Missing runnable OTLP/Langfuse demo script')

        ci_text = (REPO_ROOT / '.github' / 'workflows' / 'veronica-ci.yml').read_text(encoding='utf-8')
        self.assertIn('tests.unit.test_telemetry_otlp', ci_text)
        self.assertIn('tests.integration.test_telemetry_trace_e2e', ci_text)

    def test_pure_vite_spa_and_standalone_bff_architecture_sync(self) -> None:
        """Enforce zero-Next.js cutover, 3-SPA separation, standalone BFF, minimal template, and ops alignment."""
        web_root = REPO_ROOT / 'apps' / 'web'

        # 1. Zero Next.js dependencies or legacy Next.js files in apps/web
        web_pkg = json.loads((web_root / 'package.json').read_text(encoding='utf-8'))
        all_deps = {**web_pkg.get('dependencies', {}), **web_pkg.get('devDependencies', {})}
        for forbidden_dep in ('next', 'eslint-config-next', '@tailwindcss/postcss'):
            self.assertNotIn(forbidden_dep, all_deps, msg=f'Legacy dependency must be removed from apps/web/package.json: {forbidden_dep}')
        for required_dep in ('vite', 'react-router', '@vitejs/plugin-react', '@tailwindcss/vite'):
            self.assertIn(required_dep, all_deps, msg=f'Expected pure Vite SPA dependency missing: {required_dep}')
        self.assertIn('server/standalone/cli.ts', web_pkg.get('scripts', {}).get('start', ''))

        for forbidden_path in (
            web_root / 'app',
            web_root / 'next.config.ts',
            web_root / 'next.config.mjs',
            web_root / 'next.config.js',
            web_root / 'next-env.d.ts',
        ):
            self.assertFalse(
                forbidden_path.exists(),
                msg=f'Legacy Next.js artifact must not exist: {forbidden_path.relative_to(REPO_ROOT)}',
            )

        # 2. Scan all JS/TS sources under apps/web/ for zero next/* imports
        skip_dirs = {'node_modules', 'dist', '.next', 'vendor'}
        code_suffixes = {'.ts', '.tsx', '.mts', '.mjs', '.js', '.jsx', '.cjs'}
        for path in web_root.rglob('*'):
            if not path.is_file() or path.suffix not in code_suffixes:
                continue
            rel_parts = path.relative_to(web_root).parts
            if any(part in skip_dirs for part in rel_parts):
                continue
            stripped = _strip_ts_comments(path.read_text(encoding='utf-8'))
            self.assertIsNone(
                _NEXT_IMPORT_RE.search(stripped),
                msg=f'Forbidden next/* import found in {path.relative_to(REPO_ROOT)}',
            )

        # 3. Verify 4 independent SPA entrypoints, Vite configs, standalone BFF, API docs, and SDK/stability primitives
        required_web_files = (
            'vite.shared.ts',
            'vite.studio.config.ts',
            'vite.tenant-console.config.ts',
            'vite.control-plane.config.ts',
            'vite.public-surfaces.config.ts',
            'spa/studio/index.html',
            'spa/studio/main.tsx',
            'spa/studio/App.tsx',
            'spa/tenant-console/index.html',
            'spa/tenant-console/main.tsx',
            'spa/tenant-console/App.tsx',
            'spa/control-plane/index.html',
            'spa/control-plane/main.tsx',
            'spa/control-plane/App.tsx',
            'spa/public-surfaces/index.html',
            'spa/public-surfaces/main.tsx',
            'spa/public-surfaces/App.tsx',
            'sdk/index.ts',
            'components/ui/stability.tsx',
            'components/shared/ApiReferencePanel.tsx',
            'components/tenant/TenantConsoleClient.tsx',
            'components/extensions/ExtensionSlugClient.tsx',
            'components/handoff/PublicHandoffClient.tsx',
            'lib/capabilities/uiCapabilityManifest.ts',
            'styles/globals.css',
            'scripts/prepare-assets.mjs',
            'scripts/generate-ui-manifest.mjs',
            'scripts/dev.mjs',
            'scripts/bootstrap.mjs',
            'server/standalone/router.ts',
            'server/standalone/server.ts',
            'server/standalone/cli.ts',
            'server/standalone/runtimeConfig.ts',
            'server/standalone/securityHeaders.ts',
            'server/standalone/tsAliasLoader.ts',
            'server/standalone/connectorChannel.ts',
            'server/standalone/index.ts',
            'server/api/auth/session/route.ts',
            'server/api/config/route.ts',
            'server/api/config/ui-capabilities/route.ts',
            'server/api/dev/openapi/route.ts',
            'server/api/tenant/[...path]/route.ts',
            'server/api/platform/[...path]/route.ts',
            'server/api/stream/[...path]/route.ts',
            'server/api/share/[token]/[[...path]]/route.ts',
            'server/api/handoff/[token]/route.ts',
            'server/api/handoff/[token]/prepare/route.ts',
            'server/api/handoff/media/[cap]/[filename]/route.ts',
        )
        for rel in required_web_files:
            self.assertTrue((web_root / rel).is_file(), msg=f'Missing required pure-SPA/BFF file: apps/web/{rel}')

        sdk_src = _strip_ts_comments((web_root / 'sdk' / 'index.ts').read_text(encoding='utf-8'))
        self.assertIsNone(_REACT_IMPORT_RE.search(sdk_src), msg='apps/web/sdk/index.ts must stay React/Router-free')

        # 4. Verify copyable minimal-app starter structure, zero Next dependency, and bilingual README quality
        template_files = (
            'README.md',
            'README.zh-CN.md',
            'package.json',
            'vite.config.ts',
            'tsconfig.json',
            'index.html',
            'src/main.tsx',
            'src/App.tsx',
            'src/styles.css',
            'src/veronicaClient.ts',
        )
        for rel in template_files:
            self.assertTrue(
                (MINIMAL_TEMPLATE_DIR / rel).is_file(),
                msg=f'Missing minimal-app template file: apps/web/templates/minimal-app/{rel}',
            )
        tpl_pkg = json.loads((MINIMAL_TEMPLATE_DIR / 'package.json').read_text(encoding='utf-8'))
        tpl_deps = {**tpl_pkg.get('dependencies', {}), **tpl_pkg.get('devDependencies', {})}
        self.assertNotIn('next', tpl_deps)
        self.assertIn('vite', tpl_deps)
        for tpl_readme in (MINIMAL_TEMPLATE_README_PATH, MINIMAL_TEMPLATE_README_ZH_PATH):
            text = tpl_readme.read_text(encoding='utf-8')
            rel = tpl_readme.relative_to(REPO_ROOT)
            self.assertRegex(text, r'(?m)^#[ \t]+\S', msg=f'Minimal template README missing H1: {rel}')
            self.assertGreaterEqual(len(re.findall(r'(?m)^##[ \t]+\S', text)), 2, msg=f'Too few sections in {rel}')

        # 5. Verify Compose overlays and CI workflow align with Vite SPA + standalone BFF + runtime /api/config
        ci_text = (REPO_ROOT / '.github' / 'workflows' / 'veronica-ci.yml').read_text(encoding='utf-8')
        self.assertNotIn('.next/standalone', ci_text)
        self.assertIn('server/standalone/cli.ts', ci_text)
        self.assertIn('VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note', ci_text)
        self.assertIn('/healthz', ci_text)

        for compose_rel in (
            'deploy/compose/studio.yaml',
            'deploy/compose/preview-isolated.yaml',
            'deploy/compose/preview-minimal.yaml',
        ):
            compose_text = (REPO_ROOT / compose_rel).read_text(encoding='utf-8')
            self.assertNotIn('NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN', compose_text, msg=f'Stale build-time Next env in {compose_rel}')
            self.assertIn('VERONICA_ISOLATED_PREVIEW_ORIGIN', compose_text, msg=f'Missing runtime preview origin env in {compose_rel}')
            self.assertIn('/healthz', compose_text, msg=f'Missing standalone BFF /healthz healthcheck in {compose_rel}')

    def test_store_zip_cross_language_python_zipfile_roundtrip(self) -> None:
        """Verify pure-TS Store ZIP archives (CAP-05) unpack cleanly with Python stdlib zipfile."""

        def _parse_node_version(raw: str) -> tuple[int, int] | None:
            m = re.search(r'v?(\d+)\.(\d+)', raw)
            if not m:
                return None
            return (int(m.group(1)), int(m.group(2)))

        def _resolve_ts_capable_node_cmd() -> list[str] | None:
            node_bin = shutil.which('node')
            if node_bin:
                try:
                    probe = subprocess.run([node_bin, '--version'], capture_output=True, timeout=10)
                    if probe.returncode == 0:
                        ver = _parse_node_version(probe.stdout.decode('utf-8', errors='replace'))
                        if ver is not None and ver >= (22, 6):
                            return [node_bin]
                except OSError:
                    pass
            mise_bin = shutil.which('mise')
            if mise_bin:
                try:
                    ls_proc = subprocess.run([mise_bin, 'ls', '--installed', 'node'], capture_output=True, timeout=10)
                    if ls_proc.returncode == 0:
                        candidates: list[tuple[tuple[int, int], str]] = []
                        for line in ls_proc.stdout.decode('utf-8', errors='replace').splitlines():
                            parts = line.split()
                            if len(parts) >= 2 and parts[0] == 'node':
                                ver = _parse_node_version(parts[1])
                                if ver is not None and ver >= (22, 6):
                                    candidates.append((ver, parts[1]))
                        if candidates:
                            candidates.sort(key=lambda item: item[0])
                            return [mise_bin, 'exec', f'node@{candidates[-1][1]}', '--', 'node']
                except OSError:
                    pass
            return None

        node_cmd = _resolve_ts_capable_node_cmd()
        if not node_cmd:
            self.skipTest('Node >= 22.6 runtime not available in this Python-only test environment')

        script = (
            "import { buildStoreZipBytes } from './lib/workspace/storeZip.ts';\n"
            "const png = new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a,1,2,3,4]);\n"
            "const sub = png.subarray(2, 10);\n"
            "const zip = buildStoreZipBytes([\n"
            "  { filename: '01-cover.png', data: png },\n"
            "  { filename: '01-COVER.png', data: sub },\n"
            "  { filename: 'CON .txt', data: 'reserved-space' },\n"
            "  { filename: 'LPT\\u00b9.tar.png', data: 'reserved-superscript' },\n"
            "  { filename: '中文-caption.txt', data: '小红书标题\\n\\n正文内容 #干货' },\n"
            "]);\n"
            "process.stdout.write(Buffer.from(zip.bytes));\n"
        )
        proc = subprocess.run(
            [*node_cmd, '--input-type=module', '--experimental-strip-types', '-e', script],
            cwd=str(REPO_ROOT / 'apps' / 'web'),
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f'Node storeZip generator failed ({proc.returncode}): {proc.stderr.decode("utf-8", errors="replace")}',
        )
        zf = zipfile.ZipFile(io.BytesIO(proc.stdout), 'r')
        self.assertIsNone(zf.testzip(), msg='Python zipfile CRC32/structural integrity check failed')
        self.assertEqual(
            zf.namelist(),
            ['01-cover.png', '01-COVER-2.png', '_CON.txt', '_LPT¹.tar.png', '中文-caption.txt'],
        )
        self.assertEqual(zf.read('01-cover.png'), bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 1, 2, 3, 4]))
        self.assertEqual(zf.read('01-COVER-2.png'), bytes([0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 1, 2]))
        self.assertEqual(zf.read('_CON.txt').decode('utf-8'), 'reserved-space')
        self.assertEqual(zf.read('_LPT¹.tar.png').decode('utf-8'), 'reserved-superscript')
        self.assertEqual(zf.read('中文-caption.txt').decode('utf-8'), '小红书标题\n\n正文内容 #干货')


if __name__ == '__main__':
    unittest.main()
