"""CT57 bounded, bidirectional foundation trace. This never issues a Contract or Gate.

The graph is a checked declaration, not an authority source. All inventories are
reconstructed from the selected local bytes before comparison with trace.json.
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import stat
from pathlib import Path
from pins import SOURCES, UPSTREAM

HERE = Path(__file__).absolute().parent
REPO = HERE.parents[3]
BP = 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/'
CT = 'spec/contract/candidates/'
MAX_BYTES = 1_048_576
MAX_TRACE_BYTES = 4_194_304
FORMAT = 'ct57-foundation-bidirectional-trace-v1'

FAMILIES = {
    'ct01': ('identity_v1', 'validate.py', ('canonical_payload.json', 'identity.json', 'reference.json'),
             ('fixture.schema.json', 'identity.schema.json', 'reference.schema.json')),
    'ct02': ('lineage_v1', 'validate_lineage.py', ('actors.json', 'lineage.json', 'scopes.json'),
             ('actor.schema.json', 'context.schema.json', 'fixture.schema.json', 'scope.schema.json')),
    'ct03': ('surface_v1', 'validate_surface.py', ('boundaries.json',),
             ('fixture.schema.json', 'surface.schema.json')),
    'ct04': ('composition_v1', 'validate_composition.py', ('boundaries.json',),
             ('composition.schema.json', 'fixture.schema.json')),
    'ct05': ('applicability_v1', 'validate_applicability.py', ('boundaries.json',),
             ('applicability.schema.json', 'fixture.schema.json')),
}

SOURCE_FILES = {
    'm00': BP + '00_ARCHITECTURE_BASELINE.md',
    'm01': BP + '01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md',
    'm03': BP + '03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md',
    'm04': BP + '04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md',
    'm09': BP + '09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md',
    'm10': BP + '10_KERNEL_WITNESS_AND_EVALUATION.md',
    'm11': BP + '11_ARCHITECTURE_ACCEPTANCE.md',
    'adr': BP + 'DECISIONS.md',
}

# CT05's thirteen real selected regions. Their unchanged text is source
# preservation only; it is not a claim of r27 semantic execution coverage.
CT05_REGIONS = (
    ('eligibility', 'm00', '## Eligibility and applicability', '## Contract stability boundary'),
    ('witness', 'm01', '## Kernel v1 WitnessScenarioRevision boundary', '## Technology Feasibility Track interface'),
    ('feasibility', 'm01', '## Technology Feasibility Track interface', None),
    ('classification', 'm03', '## Classification non-grant boundary', '## Capability scope binding'),
    ('scope', 'm03', '## Capability scope binding', '## Lifecycle checkpoints'),
    ('checkpoints', 'm03', '## Lifecycle checkpoints', '## Provider definition external service and binding references'),
    ('targets', 'm09', '## Explicit initial public-target baseline', '## Required architecture consistency cases'),
    ('scenario', 'm10', '## Authority and scope', '## Obligation applicability and coverage'),
    ('coverage', 'm10', '## Obligation applicability and coverage', '## Independence and replacement proof'),
    ('independence', 'm10', '## Independence and replacement proof', '## Execution and result integrity'),
    ('execution', 'm10', '## Execution and result integrity', '## Post-freeze scenario and product Evaluation'),
    ('negatives', 'm10', '## Required negative architecture cases', None),
    ('feasibility_adr', 'adr', '<!-- ADR-CANONICAL-START:ADR-BP00-005-R2 -->',
     '<!-- ADR-CANONICAL-END:ADR-BP00-005-R2 -->'),
)
OTHER_REGIONS = (
    ('m04-commercial-projection', 'm04', '## Commercial source facts and verified projections', '## WorkOrder admission', 'BP03 Authorization Authority'),
    ('m04-workorder-admission', 'm04', '## WorkOrder admission', '## Authorization lineage and contraction', 'BP03 Authorization Authority'),
    ('m04-authorization-lineage', 'm04', '## Authorization lineage and contraction', '## Approval and control boundary', 'BP03 Authorization Authority'),
    ('m11-acceptance', 'm11', '## Blueprint acceptance versus platform maturity', '## Closed Gate subject branches', 'Architecture Authority'),
    ('m11-contract-content', 'm11', '## Closed Gate subject branches', '## Assessment environment ownership and exact matching', 'Contract Revision Authority'),
    ('m11-contract-gate', 'm11', '## Closed Gate catalog and directed dependencies', '## Runtime composition and architecture-completeness disposition', 'BP05 Gate Authority'),
)

TOPIC = {
    'identity': {'owner': 'BP00 identity-space authority', 'checks': ('ct01.identity.admit', 'ct01.identity.claim', 'ct01.reference'), 'gap': 'Existing CT01 checks cover finite declared identities/references, not a live namespace.'},
    'lineage': {'owner': 'Lineage Authority', 'checks': ('ct02.context', 'ct02.scope', 'ct02.actor', 'ct02.contraction', 'ct02.preservation'), 'gap': 'CT02 snapshot and authentication are finite declarations, not live lineage or permission.'},
    'surface': {'owner': 'Architecture authority for surface classification', 'checks': ('ct03.audit', 'ct03.admission', 'ct03.use', 'ct03.promotion', 'ct03.reuse', 'ct03.durable', 'ct03.boundary'), 'gap': 'Selected source category and tier projections do not promote a runtime surface.'},
    'ownership': {'owner': 'Original fact authority named by each row', 'checks': ('ct04.rule', 'ct04.publication', 'ct04.inbox', 'ct04.audit', 'ct04.recording', 'ct04.event', 'ct04.probe'), 'gap': 'CT04 still checks r26 three-context writers; r27 Admission and Execution require the separate CT57 adapter and downstream owners.'},
    'applicability': {'owner': 'Applicability authority selected by source', 'checks': ('ct05.source', 'ct05.witness', 'ct05.checkpoint', 'ct05.baseline', 'ct05.pair', 'ct05.probe'), 'gap': 'CT05 selected-source preservation/finite predicates do not establish r27 global Witness or Gate conformance.'},
    'encoding': {'owner': 'Contract Revision Authority', 'checks': ('ct01.identity.encode', 'ct01.identity.decode', 'ct01.json.canonical', 'ct01.payload.digest', 'ct02.scope.encode', 'ct02.actor.encode', 'ct01.shape.reference'), 'gap': 'Canonical bytes and shape checks do not establish domain authorization.'},
    'architecture': {'owner': 'Architecture Authority', 'checks': (), 'gap': 'Exact accepted text is preserved; no CT01–05 semantic execution is claimed for this unit.'},
    'admission': {'owner': 'BP03 Authorization Authority (admission role)', 'checks': (), 'gap': 'r27 immutable admission decision and BP01 atomic consumption are downstream CT14/CT06 and new bridge obligations, not CT04 r26 owner coverage.'},
    'execution': {'owner': 'BP01 Execution Authority', 'checks': (), 'gap': 'r27 WorkOrder/AgentRun creation and current admission consumption are downstream BP01 obligations.'},
    'evidence': {'owner': 'BP05 Gate/Evidence Authority', 'checks': (), 'gap': 'Foundation source selection does not issue ContractArtifactGate or any maturity decision.'},
}

CHECK_TOPIC = {
    'ct01': {'identity.encode': 'encoding', 'identity.decode': 'encoding', 'identity.admit': 'identity',
             'identity.claim': 'identity', 'reference': 'identity', 'shape.reference': 'encoding',
             'json.canonical': 'encoding', 'payload.digest': 'encoding'},
    'ct02': {'context': 'lineage', 'scope': 'lineage', 'scope.encode': 'encoding', 'actor': 'lineage',
             'actor.encode': 'encoding', 'contraction': 'lineage', 'without-authorization': 'lineage', 'preservation': 'lineage'},
    'ct03': {x: 'surface' for x in ('audit', 'admission', 'use', 'promotion', 'reuse', 'durable', 'boundary')},
    'ct04': {x: 'ownership' for x in ('rule', 'publication', 'inbox', 'audit', 'recording', 'event', 'probe')},
    'ct05': {x: 'applicability' for x in ('source', 'witness', 'checkpoint', 'baseline', 'pair', 'probe')},
}
SOURCE_ONLY = {'ct01.shape.reference', 'ct02.scope.encode', 'ct02.actor.encode', 'ct04.rule', 'ct05.source'}
NEGATIVE_ONLY = {'ct02.without-authorization', 'ct04.probe', 'ct05.probe'}

# These are deliberately selected obligation spans, not an entire-topic join.
# Every check below must resolve to at least one actual, pinned source unit.
CHECK_SPANS = {
    'ct01.identity.encode': ('m00:127-127', 'm00:129-129'),
    'ct01.identity.decode': ('m00:127-127', 'm00:129-129'),
    'ct01.identity.admit': ('m00:123-123', 'm00:127-127', 'm00:129-129', 'm00:133-133', 'm00:135-135'),
    'ct01.identity.claim': ('m00:129-129', 'm00:135-135', 'm00:141-141'),
    'ct01.reference': ('m00:74-74', 'm00:75-75', 'm00:83-83', 'm00:129-129'),
    'ct01.shape.reference': ('m00:74-74', 'm00:75-75'),
    'ct01.json.canonical': ('m00:127-127',),
    'ct01.payload.digest': ('m00:127-127', 'm00:74-74'),
    'ct02.context': ('m00:67-67', 'm00:69-69', 'm00:70-70', 'm00:154-154'),
    'ct02.scope': ('m00:81-81', 'm00:156-156', 'm00:166-166'),
    'ct02.scope.encode': ('m00:156-156', 'm00:127-127'),
    'ct02.actor': ('m00:82-82', 'm00:158-158', 'm00:165-165'),
    'ct02.actor.encode': ('m00:158-158', 'm00:127-127'),
    'ct02.contraction': ('m00:156-156', 'm00:166-166'),
    'ct02.without-authorization': ('m00:123-123', 'm00:168-168'),
    'ct02.preservation': ('m00:154-154', 'm00:167-167'),
    'ct03.audit': ('m00:53-53', 'm00:55-55', 'm00:56-56', 'm00:57-57', 'm00:58-58', 'm00:59-59'),
    'ct03.admission': ('m01:94-94', 'm01:96-96', 'm01:97-97', 'm01:98-98', 'm01:99-99', 'm01:101-101'),
    'ct03.use': ('m00:196-196', 'm01:124-124'),
    'ct03.promotion': ('m00:198-198', 'm01:101-101'),
    'ct03.reuse': ('m00:198-198', 'm01:101-101'),
    'ct03.durable': ('m00:196-196', 'm01:124-124'),
    'ct03.boundary': ('m00:119-119', 'm01:132-132', 'm01:138-138'),
    'ct04.rule': ('m01:21-21', 'm01:22-22', 'm01:25-25',
                  'm01:26-26', 'm01:27-27', 'm01:28-28', 'm01:29-29', 'm01:30-30',
                  'm01:31-31', 'm01:32-32', 'm01:33-33', 'm01:34-34', 'm01:35-35'),
    'ct04.publication': ('m01:50-50', 'm01:63-63'),
    'ct04.inbox': ('m01:51-51', 'm01:64-64'),
    'ct04.audit': ('m01:32-32', 'm01:40-40', 'm01:79-79', 'm01:89-89'),
    'ct04.recording': ('m01:33-33', 'm01:40-40', 'm01:80-80', 'm01:87-87'),
    'ct04.event': ('m01:40-40', 'm01:50-50', 'm01:78-78'),
    'ct04.probe': ('m01:39-39', 'm01:40-40', 'm01:41-41', 'm01:42-42', 'm01:43-43', 'm01:44-44'),
    'ct05.source': ('m00:172-172',),
    'ct05.witness': ('m01:156-156', 'm01:167-167'),
    'ct05.checkpoint': ('m01:169-169',),
    'ct05.baseline': ('m01:146-146',),
    'ct05.pair': ('m01:126-126',),
    'ct05.probe': ('m01:144-144', 'm01:145-145', 'm01:146-146', 'm01:147-147', 'm01:148-148'),
}


def _need(ok: bool, code: str) -> None:
    if not ok:
        raise ValueError(code)


def _hash(raw: bytes) -> str:
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _read_bytes(relative: str) -> bytes:
    _need(type(relative) is str and relative and not relative.startswith('/') and '..' not in Path(relative).parts,
          'trace-path')
    parts = Path(relative).parts
    limit = MAX_TRACE_BYTES if relative == str((HERE / 'trace.json').relative_to(REPO)) else MAX_BYTES
    directory = os.open(REPO, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for component in parts[:-1]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        # FIFO/device candidates must not block before fstat can reject them.
        leaf = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            st = os.fstat(leaf)
            _need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= limit, 'trace-file')
            with os.fdopen(os.dup(leaf), 'rb') as stream:
                raw = stream.read(limit + 1)
            again = os.fstat(leaf)
            _need(len(raw) <= limit and len(raw) == st.st_size and
                  (st.st_dev, st.st_ino, st.st_mtime_ns) == (again.st_dev, again.st_ino, again.st_mtime_ns), 'trace-file-drift')
            return raw
        finally:
            os.close(leaf)
    except OSError as exc:
        raise ValueError('trace-file-or-symlink') from exc
    finally:
        os.close(directory)


def _object_pairs(pairs):
    result = {}
    for key, value in pairs:
        _need(key not in result, 'trace-duplicate-key')
        result[key] = value
    return result


def _json(relative: str):
    try:
        return json.loads(_read_bytes(relative).decode('utf-8'), object_pairs_hook=_object_pairs,
                          parse_constant=lambda _: _need(False, 'trace-number'))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('trace-json') from exc


def _span(lines: list[str], begin: int, end: int) -> str:
    return ''.join(lines[begin - 1:end])


def _region(text: str, start: str, end: str | None) -> tuple[int, int, str]:
    _need(text.count(start) == 1 and (end is None or text.count(end) == 1), 'trace-source-marker')
    first = text.index(start)
    last = text.index(end, first + len(start)) if end else len(text)
    _need(last > first, 'trace-source-order')
    selected = text[first:last]
    last_line = text.count('\n', 0, last) if end else len(text.splitlines())
    return text.count('\n', 0, first) + 1, last_line, selected


def _topic_for(file: str, heading: str, text: str) -> str:
    if file == 'm00':
        if heading in ('Identity spaces',): return 'identity'
        if heading == 'Lineage, scope, and actor foundation': return 'lineage'
        if heading in ('Eligibility and applicability',): return 'applicability'
        if heading in ('Contract stability boundary',): return 'surface'
        if heading in ('Project concept audit',): return 'surface'
    if file == 'm01':
        if heading == 'Logical context and fact authority matrix':
            if text.startswith('| Admission |'): return 'admission'
            if text.startswith('| Execution |'): return 'execution'
            return 'ownership'
        if heading in ('Cross-context consistency patterns', 'Failure convergence matrix', 'Information layers'): return 'ownership'
        if heading == 'Kernel Admission Matrix': return 'surface'
        if heading in ('Kernel v1 WitnessScenarioRevision boundary', 'Technology Feasibility Track interface'): return 'applicability'
    return 'architecture'


def _units(file: str, raw: bytes) -> list[dict]:
    lines = raw.decode('utf-8').splitlines(keepends=True)
    result = []
    heading = ''
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line.startswith('## '):
            heading = line[3:]
            i += 1
            continue
        if not line or line.startswith('#') or line.startswith('<!--'):
            i += 1
            continue
        if line.startswith('|') and (re.fullmatch(r'[|:\- ]+', line) or
                                    (i + 1 < len(lines) and re.fullmatch(r'[|:\- ]+', lines[i + 1].strip()))):
            i += 1
            continue
        first = i
        kind = 'table-row' if line.startswith('|') else 'bullet' if re.match(r'^(?:[-*] |\d+\. )', line) else 'paragraph'
        if line.startswith('```'):
            kind = 'code'
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                i += 1
            i = min(i + 1, len(lines))
        elif kind == 'table-row':
            i += 1
        else:
            i += 1
            while i < len(lines):
                next_line = lines[i].strip()
                if not next_line or next_line.startswith('#') or next_line.startswith('|') or next_line.startswith('```') or re.match(r'^(?:[-*] |\d+\. )', next_line):
                    break
                i += 1
        content = _span(lines, first + 1, i)
        topic = _topic_for(file, heading, content.strip())
        rule = TOPIC[topic]
        owner = rule['owner']
        if file == 'm01' and heading == 'Logical context and fact authority matrix' and kind == 'table-row':
            cells = [x.strip() for x in content.strip().strip('|').split('|')]
            if len(cells) == 5:
                owner = cells[2]
        row_disposition = None
        if file == 'm00' and heading == 'Project concept audit' and kind == 'table-row':
            cells = [x.strip() for x in content.strip().strip('|').split('|')]
            if len(cells) == 3:
                row_disposition = cells[1]
        result.append({'id': f'{file}:{first + 1}-{i}', 'source': SOURCE_FILES[file], 'start': first + 1,
                       'end': i, 'kind': kind, 'section': heading, 'digest': _hash(content.encode('utf-8')),
                       'topic': topic, 'owner': owner, 'disposition': 'downstream-owned' if topic in ('admission', 'execution') else 'source-projection',
                       'source_disposition': row_disposition,
                       'consumer': 'foundation_bridge_v1/validate_trace.py:_build_expected',
                       'gap': rule['gap'], '_text': content, 'parent': None})
    return result


def _children(parent: str, file: str, text: str, begin: int, end: int,
              topic: str, owner: str, disposition: str, consumer: str, gap: str) -> list[dict]:
    lines = text.splitlines(keepends=True)
    _need(1 <= begin <= end <= len(lines), 'trace-selected-span')
    subset = ''.join(lines[begin - 1:end]).encode('utf-8')
    result = []
    for child in _units(file, subset):
        child['start'] += begin - 1
        child['end'] += begin - 1
        child['id'] = f"{parent}:{child['start']}-{child['end']}"
        child.update(parent=parent, topic=topic, owner=owner, disposition=disposition,
                     source_disposition=None, consumer=consumer, gap=gap)
        result.append(child)
    _need(result, 'trace-selected-empty')
    return result


def _adr_units(text: str) -> tuple[list[dict], list[dict]]:
    children, selections = [], []
    ids = [f'ADR-BP00-{n:03d}-R{4 if n == 8 else 1 if n == 9 else 2}' for n in range(1, 10)] + ['ADR-BP01-009-R1']
    for name in ids:
        start = f'<!-- ADR-CANONICAL-START:{name} -->'
        end = f'<!-- ADR-CANONICAL-END:{name} -->'
        begin, prior_line, _ = _region(text, start, end)
        last = prior_line + 1
        parent = 'adr:' + name
        owner = 'BP01 Execution Authority' if name.startswith('ADR-BP01') else 'Architecture Authority'
        topic = 'execution' if name.startswith('ADR-BP01') else 'architecture'
        gap = 'BP01-009 execution semantics belong to the BP01 owner.' if name.startswith('ADR-BP01') else 'ADR bytes are selected; downstream meaning is not automatically covered.'
        content = _span(text.splitlines(keepends=True), begin, last)
        selections.append({'id': parent, 'source': SOURCE_FILES['adr'], 'start': begin, 'end': last,
                           'digest': _hash(content.encode()), 'owner': owner, 'disposition': 'downstream-owned' if topic == 'execution' else 'source-projection'})
        children += _children(parent, 'adr', text, begin, last, topic, owner,
                              selections[-1]['disposition'],
                              'foundation_bridge_v1/validate_trace.py:_build_expected', gap)
    return children, selections


def _selected_units(texts: dict[str, str]) -> tuple[list[dict], list[dict]]:
    children, selections = [], []
    for name, file, start, end in CT05_REGIONS:
        begin, last, content = _region(texts[file], start, end)
        parent = 'ct05-region:' + name
        owner = TOPIC['applicability']['owner']
        selections.append({'id': parent, 'source': SOURCE_FILES[file], 'start': begin, 'end': last,
                           'digest': _hash(content.encode()), 'owner': owner, 'disposition': 'source-projection'})
        children += _children(parent, file, texts[file], begin, last, 'applicability', owner,
                              'source-projection', 'applicability_v1/validate_applicability.py:expected_catalog',
                              'Exact selected text alone is not r27 semantic conformance.')
    for name, file, start, end, owner in OTHER_REGIONS:
        begin, last, content = _region(texts[file], start, end)
        topic = 'admission' if file == 'm04' else 'encoding' if name == 'm11-contract-content' else 'evidence'
        parent = 'selected:' + name
        selections.append({'id': parent, 'source': SOURCE_FILES[file], 'start': begin, 'end': last,
                           'digest': _hash(content.encode()), 'owner': owner, 'disposition': 'downstream-owned'})
        children += _children(parent, file, texts[file], begin, last, topic, owner,
                              'downstream-owned',
                              'foundation_bridge_v1/validate_trace.py:_build_expected', TOPIC[topic]['gap'])
    return children, selections


def _pointer_escape(value: str) -> str:
    return value.replace('~', '~0').replace('/', '~1')


def _schema_pointers(data, pointer=''):
    result = []
    if isinstance(data, dict):
        for group in ('properties', '$defs'):
            section = data.get(group)
            if isinstance(section, dict):
                for key in section:
                    result.append(pointer + '/' + _pointer_escape(group) + '/' + _pointer_escape(key))
        for key, value in data.items():
            result.extend(_schema_pointers(value, pointer + '/' + _pointer_escape(key)))
    elif isinstance(data, list):
        for i, value in enumerate(data):
            result.extend(_schema_pointers(value, pointer + '/' + str(i)))
    return sorted(set(result))


def _dispatch(source: bytes) -> list[str]:
    tree = ast.parse(source.decode('utf-8'))
    checks = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Compare) or len(node.ops) != 1 or not isinstance(node.left, ast.Name) or node.left.id != 'check':
            continue
        value = node.comparators[0]
        if isinstance(node.ops[0], ast.Eq) and isinstance(value, ast.Constant) and isinstance(value.value, str):
            checks.add(value.value)
        if isinstance(node.ops[0], ast.In) and isinstance(value, (ast.Tuple, ast.List)):
            checks.update(v.value for v in value.elts if isinstance(v, ast.Constant) and isinstance(v.value, str))
    return sorted(checks)


def _artifact_paths() -> list[str]:
    result = []
    for family, (directory, validator, fixtures, schemas) in FAMILIES.items():
        base = CT + directory + '/'
        result.append(base + validator)
        if family != 'ct01': result.append(base + 'run.py')
        if family in ('ct03', 'ct04', 'ct05'): result.append(base + 'catalog.json')
        result.extend(base + 'fixtures/' + x for x in fixtures)
        result.extend(base + 'schemas/' + x for x in schemas)
        result.append(base + 'tests/test_' + {'ct01': 'identity', 'ct02': 'lineage', 'ct03': 'surface',
                                              'ct04': 'composition', 'ct05': 'applicability'}[family] + '_contract.py')
        for sub, expected in (('fixtures', fixtures), ('schemas', schemas)):
            actual = {x.name for x in (REPO / base / sub).iterdir()}
            _need(actual == set(expected), 'trace-artifact-closure')
    return sorted(result)


def _source_links(check: str, units: list[dict]) -> list[str]:
    ids = {row['id'] for row in units}
    selected = set(CHECK_SPANS[check])
    _need(selected <= ids, 'trace-check-source-span')
    family = check.split('.')[0]
    # An accepted ADR is selected/pinned but its many paragraphs are not
    # automatically evidence for every check in a family.
    if check == 'ct03.audit':
        # The source concept audit is a closed table; CT03 checks every row.
        selected.update(row['id'] for row in units if row['id'].startswith('m00:') and
                        row['section'] == 'Project concept audit' and row['kind'] == 'table-row')
    if check == 'ct03.admission':
        selected.update(row['id'] for row in units if row['id'].startswith('m01:') and
                        row['section'] == 'Kernel Admission Matrix' and row['kind'] == 'table-row')
    if check == 'ct01.identity.admit':
        selected.update(row['id'] for row in units if row['id'].startswith('m00:') and
                        row['section'] == 'Identity spaces' and row['kind'] == 'table-row')
    if family == 'ct05':
        region = {'source': None, 'witness': 'witness', 'checkpoint': 'checkpoints',
                  'baseline': 'targets', 'pair': 'independence', 'probe': 'negatives'}[check.split('.')[1]]
        if region is None:
            selected.update(row['id'] for row in units if (row['parent'] or '').startswith('ct05-region:'))
        else:
            selected.update(row['id'] for row in units if row['parent'] == 'ct05-region:' + region)
    return sorted(selected)


def _resolve_pointer(document, pointer: str):
    _need(pointer == '' or pointer.startswith('/'), 'trace-schema-pointer')
    node = document
    for piece in pointer.split('/')[1:] if pointer else ():
        piece = piece.replace('~1', '/').replace('~0', '~')
        node = node[int(piece)] if type(node) is list else node[piece]
    return node


def _reachable(document, start: str) -> set[str]:
    """Actual local JSON Schema reachability, including referenced shared defs."""
    reached, walked = set(), set()

    def walk(pointer):
        if pointer in walked: return
        walked.add(pointer)
        node = _resolve_pointer(document, pointer)
        if '/properties/' in pointer or '/$defs/' in pointer:
            reached.add(pointer)
        if type(node) is dict:
            ref = node.get('$ref')
            if type(ref) is str and ref.startswith('#/'):
                walk(ref[1:])
            for key, value in node.items():
                # $defs declares possible targets; it does not validate an
                # instance unless a local $ref or explicit start reaches one.
                if key not in ('$ref', '$defs', 'definitions'):
                    walk_child(value, pointer + '/' + _pointer_escape(key))
        elif type(node) is list:
            for i, value in enumerate(node): walk_child(value, pointer + '/' + str(i))

    def walk_child(node, pointer):
        if type(node) in (dict, list): walk(pointer)

    walk(start)
    return reached


def _schema_uses(family: str, filename: str, document) -> dict[str, list[str]]:
    """Check dispatch roots are the literal Schemas.check calls in CT01–05."""
    related = {}
    if filename == 'fixture.schema.json':
        # CT02 evaluate explicitly validates contraction against this named
        # fixture definition. Other fixture fields are harness shape only.
        if family == 'ct02':
            _need('contraction' in document['$defs'], 'trace-schema-contraction-root')
            for pointer in _reachable(document, '/$defs/contraction'):
                related.setdefault(pointer, []).append('ct02.contraction')
        return related
    if family in ('ct03', 'ct04', 'ct05'):
        for check in CHECK_TOPIC[family]:
            root = '/$defs/' + _pointer_escape(check)
            _need(check in document['$defs'], 'trace-schema-check-root')
            for pointer in _reachable(document, root): related.setdefault(pointer, []).append(family + '.' + check)
    else:
        check_roots = {
            ('ct01', 'identity.schema.json'): ('identity.admit',),
            ('ct01', 'reference.schema.json'): ('reference', 'shape.reference'),
            ('ct02', 'actor.schema.json'): ('actor',),
            ('ct02', 'scope.schema.json'): ('scope', 'contraction'),
            ('ct02', 'context.schema.json'): ('context',),
        }
        for check in check_roots.get((family, filename), ()):
            for pointer in _reachable(document, ''): related.setdefault(pointer, []).append(family + '.' + check)
    return {pointer: sorted(set(checks)) for pointer, checks in related.items()}


def _test_methods(raw: bytes, family: str, path: str) -> list[dict]:
    tree = ast.parse(raw.decode('utf-8'))
    result = []
    lines = raw.decode('utf-8').splitlines(keepends=True)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_'):
            content = _span(lines, node.lineno, node.end_lineno)
            result.append({'id': family + ':' + node.name, 'path': path,
                           'start': node.lineno, 'end': node.end_lineno,
                           'digest': _hash(content.encode('utf-8')),
                           'claim': 'original-unit-test-only'})
    return sorted(result, key=lambda row: row['id'])


CT04_PROBE_SOURCE = {
    'recording_overrides_execution': ('m01:87-87',),
    'telemetry_finalizes_possibly_dispatched': ('m01:88-88',),
    'audit_after_image_creates_state': ('m01:89-89',),
    'revoked_projection_restores_authority': ('m01:90-90',),
    'provider_observation_writes_state': ('m01:40-40',),
    'gateway_owns_decision': ('m01:43-43',),
    'reconciler_owns_decision': ('m01:42-42',),
    'timeout_means_not_dispatched': ('m01:65-65',),
    'artifact_exists_means_deliverable': ('m01:69-69',),
    'telemetry_export_failure_changes_state': ('m01:72-72',),
    'partial_recording_changes_state': ('m01:80-80',),
    # Retention/deletion rows live outside this selected foundation source
    # corpus. Their old negative cases are inventoried but claim no selected
    # source-unit proof here.
}

CT05_PROBE_SOURCE = {
    'missing_rule_is_not_applicable': ('m00:182-182',),
    'unknown_profile_is_not_applicable': ('m00:182-182',),
    'self_declared_not_applicable': ('m00:182-182', 'ct05-region:eligibility:191-191'),
    'profile_modality_inherited': ('ct05-region:coverage:25-34',),
    'empty_targets_waive_t7': ('ct05-region:targets:293-299', 'm01:146-146'),
    'classification_grants_execution': ('ct05-region:checkpoints:143-147',),
    'scope_grants_execution': ('ct05-region:checkpoints:143-147',),
    'visible_implies_resolvable': ('ct05-region:eligibility:188-188',),
    'resolved_implies_dispatchable': ('ct05-region:eligibility:189-189',),
    'dispatchable_implies_success': ('ct05-region:eligibility:178-178',),
    'cache_implies_current': ('ct05-region:eligibility:180-180',),
    'narrow_report_satisfies_hypothesis': ('ct05-region:feasibility_adr:380-380',),
    'veto_bypassed': ('ct05-region:feasibility_adr:381-381',),
    'missing_report_closes_bp05': ('ct05-region:feasibility_adr:382-382',),
    'stale_report_closes_bp05': ('ct05-region:feasibility_adr:374-374',),
    'inconclusive_report_is_pass': ('ct05-region:feasibility_adr:374-374',),
    'report_selects_framework': ('ct05-region:feasibility_adr:383-383',),
    'repository_review_is_platform_gate': ('ct05-region:feasibility_adr:384-384',),
    'criteria_changed_after_result': ('ct05-region:feasibility_adr:372-372',),
    'text_only_universal': ('ct05-region:witness:189-189',),
    'fixed_model_universal': ('ct05-region:witness:189-189',),
    'private_context_is_authority': ('ct05-region:witness:189-189',),
    'private_provider_id_is_identity': ('ct05-region:witness:189-189',),
    'product_ui_required': ('ct05-region:witness:189-189',),
    'aggregate_hides_failed_branch': ('ct05-region:execution:90-96',),
    'missing_execution_is_pass': ('ct05-region:execution:90-96',),
    'cleanup_unknown_is_pass': ('ct05-region:execution:90-96',),
    'score_replaces_security': ('ct05-region:execution:107-109',),
    'test_authority_is_formal': ('ct05-region:execution:107-109',),
    'evaluation_blocks_kernel_freeze': ('ct05-region:execution:98-105',),
}


def _table_case(units: list[dict], section: str, key: str, file: str) -> list[str]:
    found = []
    for row in units:
        if (row['id'].startswith(file + ':') and row['kind'] == 'table-row' and
                row['section'] == section):
            first = row['_text'].strip().strip('|').split('|', 1)[0].strip()
            if first == key: found.append(row['id'])
    return sorted(found)


def _case_sources(family: str, case: dict, units: list[dict], links: dict) -> tuple[list[str], str]:
    """Exercised obligation, never the whole check's applicability inventory."""
    check = case['check']
    data = case.get('input')
    selected = []
    claim = 'bounded-general-rule'
    layer = case['expected'].get('layer')
    if layer in ('shape', 'parse', 'canonical', 'resource'):
        selected = ['m00:127-127'] if family in ('ct01', 'ct02') and layer in ('parse', 'canonical', 'resource') else []
        return selected, 'encoding-or-resource-only' if selected else 'shape-only-no-domain-evidence'
    if family == 'ct01' and check == 'shape.reference':
        return [], 'shape-only-no-domain-evidence'
    if family == 'ct03' and check in ('audit', 'admission') and type(data) is dict:
        selected = _table_case(units, 'Project concept audit' if check == 'audit' else 'Kernel Admission Matrix',
                               data.get('candidate' if check == 'audit' else 'audit_set'),
                               'm00' if check == 'audit' else 'm01')
        claim = 'exact-source-table-row' if selected else 'unknown-row-or-shape-rejection'
    elif family == 'ct04' and check == 'rule' and type(data) is dict:
        section = {'owners': 'Logical context and fact authority matrix',
                   'patterns': 'Cross-context consistency patterns',
                   'failures': 'Failure convergence matrix', 'layers': 'Information layers',
                   'negative_layers': 'Information layers'}.get(data.get('table'))
        selected = _table_case(units, section, data.get('key'), 'm01') if section else []
        claim = 'exact-source-table-row' if selected else 'unknown-row-or-shape-rejection'
    elif family == 'ct04' and check == 'probe' and type(data) is dict:
        selected = list(CT04_PROBE_SOURCE.get(data.get('kind'), ()))
        claim = 'exact-negative-source' if selected else 'source-outside-selected-scope'
    elif family == 'ct05' and check == 'source' and type(data) is dict:
        parent = 'ct05-region:' + str(data.get('id'))
        selected = sorted(row['id'] for row in units if row['parent'] == parent)
        claim = 'exact-selected-region' if selected else 'unknown-region-or-shape-rejection'
    elif family == 'ct05' and check == 'probe' and type(data) is dict:
        selected = list(CT05_PROBE_SOURCE.get(data.get('kind'), ()))
        claim = 'exact-negative-source' if selected else 'unknown-probe-or-shape-rejection'
    elif family == 'ct05' and check == 'checkpoint' and type(data) is dict:
        row = {'Discoverability': ('ct05-region:eligibility:176-176', 'ct05-region:checkpoints:133-134'),
               'Resolvability': ('ct05-region:eligibility:177-177', 'ct05-region:checkpoints:135-137'),
               'Dispatchability': ('ct05-region:eligibility:178-178', 'ct05-region:checkpoints:138-141')}.get(data.get('checkpoint'))
        selected = list(row or ())
        claim = 'exact-checkpoint-source' if selected else 'unknown-checkpoint-or-shape-rejection'
    elif family == 'ct05' and check == 'witness':
        selected = (['ct05-region:witness:175-175'] if case['id'] == 'witness-omits-output' else
                    [row['id'] for row in units if row['parent'] == 'ct05-region:witness' and
                     row['kind'] in ('bullet', 'table-row')])
        claim = 'exact-witness-input-output' if selected else 'unknown-witness-shape'
    elif family == 'ct05' and check == 'baseline':
        code = case['expected'].get('code') if case['expected']['outcome'] == 'reject' else None
        if code in ('target-declaration-binding', 'unselected-public-target'):
            selected = ['ct05-region:targets:282-291']
        elif code in ('kernel-obligation-closure', 'kernel-obligation-waiver'):
            selected = ['ct05-region:targets:293-299', 'm01:146-146']
        elif code == 'applicability-unresolved':
            selected = ['m00:182-182']
        else:
            _need(case['expected']['outcome'] == 'pass', 'trace-baseline-case-code')
            selected = ['ct05-region:targets:282-291', 'ct05-region:targets:293-299']
        claim = 'exact-applicability-rule' if code == 'applicability-unresolved' else 'exact-target-boundary'
    elif family == 'ct05' and check == 'pair':
        selected = ['ct05-region:independence:70-79']
        claim = 'exact-independent-pair-rule'
    elif family == 'ct01':
        if check == 'reference':
            selected = ['m00:75-75' if type(data) is dict and data.get('kind') == 'PlannedTargetRef' else 'm00:74-74']
            if case['id'] == 'wrong-type-space': selected.append('m00:129-129')
        else:
            selected = [sid for sid in links[family + '.' + check] if sid in
                        ('m00:123-123', 'm00:127-127', 'm00:129-129', 'm00:141-141')]
            if check == 'identity.admit' and case['id'] == 'admit-ordinary': selected.append('m00:135-135')
    elif family == 'ct02':
        selected = [sid for sid in links[family + '.' + check] if sid in
                    ('m00:123-123', 'm00:127-127', 'm00:145-145', 'm00:154-154',
                     'm00:156-156', 'm00:158-158', 'm00:168-168')]
    elif family == 'ct03' and check == 'boundary' and type(data) is dict:
        selected = list({'private_identity_substitution': ('m01:144-144',),
                         'core_from_telemetry': ('m01:147-147',),
                         'empty_extension_targets': ('m01:146-146',),
                         'mandatory_plan': ('m01:118-118',)}.get(data.get('kind'), ()))
        claim = 'exact-negative-source' if selected else 'unknown-boundary-or-shape-rejection'
    else:
        # One genuinely shared rule (not an entire closed table) per case.
        narrow = {'ct03': {'use': 'm00:196-196', 'promotion': 'm00:198-198',
                           'reuse': 'm00:198-198', 'durable': 'm00:196-196',
                           },
                  'ct04': {'publication': 'm01:50-50', 'inbox': 'm01:51-51',
                           'audit': 'm01:32-32', 'recording': 'm01:33-33',
                           'event': 'm00:97-97'}}
        sid = narrow.get(family, {}).get(check)
        selected = [sid] if sid else []
    ids = {row['id'] for row in units}
    _need(set(selected) <= ids, 'trace-case-source-span')
    return sorted(set(selected)), claim if selected or claim == 'source-outside-selected-scope' else 'source-unmapped-or-shape-only'


def _check_consumer_symbols(family: str, raw: bytes) -> None:
    """Resolve named fixture and predicate consumers in the pinned source AST."""
    tree = ast.parse(raw.decode('utf-8'))
    functions = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    classes = {node.name: {child.name for child in node.body if isinstance(child, ast.FunctionDef)}
               for node in tree.body if isinstance(node, ast.ClassDef)}
    _need('run_fixtures' in functions, 'trace-consumer-runner')
    if family in ('ct01', 'ct02'):
        _need('evaluate' in functions, 'trace-consumer-evaluate')
    else:
        _need('evaluate' in classes.get('Snapshot', set()), 'trace-consumer-evaluate')
    if family != 'ct01':
        _need('__init__' in classes.get('Snapshot', set()), 'trace-consumer-constructor')
    if family == 'ct05':
        _need('expected_catalog' in functions, 'trace-consumer-source-catalog')


def _build_expected() -> dict:
    source_raw = {name: _read_bytes(path) for name, path in SOURCE_FILES.items()}
    for name, raw in source_raw.items():
        pinned = SOURCES.get(SOURCE_FILES[name].split('spec/blueprint/revisions/', 1)[1])
        _need(pinned is not None and _hash(raw) == 'sha256:' + pinned, 'trace-fixed-source-pin')
    texts = {name: raw.decode('utf-8') for name, raw in source_raw.items()}
    units = _units('m00', source_raw['m00']) + _units('m01', source_raw['m01'])
    adr_children, adr_selections = _adr_units(texts['adr'])
    selected_children, selected_selections = _selected_units(texts)
    units += adr_children + selected_children
    selections = adr_selections + selected_selections
    for row in units:
        if row['id'] in ('m01:23-23', 'm01:24-24'):
            row['consumer'] = 'CT57 bridge overlay:CompositionSnapshot.writer + admission_consumer'
            row['gap'] = ('Original CT04 r26 catalog and rule check do not validate this r27 row; '
                          'the separate CT57 overlay/CT14-to-CT06 consumer must be assessed independently.')
    _need(len({u['id'] for u in units}) == len(units), 'trace-source-id')
    topic_ids = {topic: sorted(u['id'] for u in units if u['topic'] == topic) for topic in TOPIC}
    _need(all(topic_ids.values()), 'trace-topic-empty')
    artifacts = []
    for path in _artifact_paths():
        raw = _read_bytes(path)
        pinned = UPSTREAM.get(path.split(CT, 1)[1])
        _need(pinned is not None and _hash(raw) == 'sha256:' + pinned, 'trace-fixed-artifact-pin')
        artifacts.append({'path': path, 'digest': _hash(raw)})
    fields = []
    fixtures = []
    checks = []
    methods = []
    links = {name: _source_links(name, units) for name in CHECK_SPANS}
    for family, (directory, validator, names, schemas) in FAMILIES.items():
        base = CT + directory + '/'
        test_path = base + 'tests/test_' + {'ct01': 'identity', 'ct02': 'lineage', 'ct03': 'surface',
                                            'ct04': 'composition', 'ct05': 'applicability'}[family] + '_contract.py'
        methods += _test_methods(_read_bytes(test_path), family, test_path)
        cases = []
        for name in names:
            path = base + 'fixtures/' + name
            data = _json(path)
            _need(type(data) is dict and type(data.get('cases')) is list, 'trace-fixture-shape')
            for case in data['cases']:
                _need(type(case) is dict and type(case.get('id')) is str and type(case.get('check')) is str and
                      type(case.get('source')) is str and type(case.get('expected')) is dict, 'trace-case-shape')
                cases.append((name, case))
        _need(len({case['id'] for _, case in cases}) == len(cases), 'trace-fixture-duplicate')
        validator_raw = _read_bytes(base + validator)
        _check_consumer_symbols(family, validator_raw)
        code_checks = _dispatch(validator_raw)
        _need(code_checks == sorted(CHECK_TOPIC[family]), 'trace-check-dispatch')
        _need({case['check'] for _, case in cases} == set(code_checks), 'trace-fixture-dispatch')
        # Pass one derives each case's exercised evidence from the reviewed
        # original applicability map. Pass two extends check applicability to
        # cover those exact units; it never copies the union back into cases.
        original_links = {key: list(value) for key, value in links.items()}
        case_evidence = {}
        for _, case in cases:
            evidence, claim = _case_sources(family, case, units, original_links)
            case_evidence[case['id']] = (evidence, claim)
            check_id = family + '.' + case['check']
            links[check_id] = sorted(set(links[check_id]) | set(evidence))
        for name, case in cases:
            topic = CHECK_TOPIC[family][case['check']]
            evidence, evidence_claim = case_evidence[case['id']]
            _need(set(evidence) <= set(links[family + '.' + case['check']]), 'trace-case-check-source-closure')
            consumer = directory + '/' + validator + (':evaluate' if family in ('ct01', 'ct02') else ':Snapshot.evaluate')
            evidence_gap = (None if evidence else
                            'BP03 retention/deletion source is outside the selected CT57 foundation spans.'
                            if evidence_claim == 'source-outside-selected-scope' else
                            'Only Schema/parse shape is exercised; no selected domain-source proof.'
                            if evidence_claim == 'shape-only-no-domain-evidence' else
                            'No exact selected source unit can be bound to this fixture input.')
            fixtures.append({'id': family + ':' + case['id'], 'path': base + 'fixtures/' + name,
                             'check': family + '.' + case['check'], 'source': case['source'],
                             'outcome': case['expected'].get('outcome'),
                             'digest': _hash(json.dumps(case, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()),
                             'topic': topic, 'source_units': evidence,
                             'applicability_source_units': links[family + '.' + case['check']],
                             'evidence_claim': evidence_claim,
                             'evidence_gap': evidence_gap,
                             'consumer': consumer})
        for name in schemas:
            path = base + 'schemas/' + name
            data = _json(path)
            pointers = _schema_pointers(data)
            used = _schema_uses(family, name, data)
            constructor = _reachable(data, '')
            for pointer in pointers:
                topic = 'encoding' if name == 'fixture.schema.json' else {'ct01': 'identity', 'ct02': 'lineage', 'ct03': 'surface',
                                                                           'ct04': 'ownership', 'ct05': 'applicability'}[family]
                related = used.get(pointer, [])
                source_ids = sorted({sid for check in related for sid in links[check]})
                if not related and pointer in constructor and name != 'fixture.schema.json':
                    source_ids = [{'ct01': 'm00:127-127', 'ct02': 'm00:154-154',
                                   'ct03': 'm00:53-53', 'ct04': 'm01:44-44',
                                   'ct05': 'm00:172-172'}[family]]
                disposition = ('predicate-linked-shape' if related else
                               'fixture-loader-shape-only' if name == 'fixture.schema.json' else
                               'constructor-shape-only' if pointer in constructor else 'declared-unused-shape')
                fields.append({'id': path + '#' + pointer, 'topic': topic,
                               'disposition': disposition,
                               'checks': related, 'source_units': source_ids,
                               'consumer': directory + '/' + validator + (':run_fixtures' if name == 'fixture.schema.json' and not related else
                                                                          ':Snapshot.__init__' if not related and pointer in constructor else
                                                                          ':Schemas.check'),
                               'gap': 'Reachable Schema shape plus named finite predicate only; no live owner or r27 Gate claim.' if related
                                      else 'No dispatch predicate is claimed for this exact Schema pointer.'})
        for check in code_checks:
            name = family + '.' + check
            topic = CHECK_TOPIC[family][check]
            positives = sorted(family + ':' + case['id'] for _, case in cases if case['check'] == check and case['expected']['outcome'] == 'pass')
            negatives = sorted(family + ':' + case['id'] for _, case in cases if case['check'] == check and case['expected']['outcome'] == 'reject')
            kind = 'negative-only' if name in NEGATIVE_ONLY else 'source-preservation-or-encoding' if name in SOURCE_ONLY else 'bounded-executable'
            if kind == 'bounded-executable': _need(bool(positives) and bool(negatives), 'trace-semantic-case-pair')
            if kind == 'negative-only': _need(bool(negatives) and not positives, 'trace-negative-only')
            checks.append({'id': name, 'topic': topic,
                           'positive_cases': positives, 'negative_cases': negatives, 'claim': kind,
                           'source_units': links[name], 'schema_fields': sorted(row['id'] for row in fields if name in row['checks']),
                           'consumer': directory + '/' + validator +
                           (':evaluate' if family in ('ct01', 'ct02') else ':Snapshot.evaluate'),
                           'gap': TOPIC[topic]['gap']})
    _need(len(fixtures) == 304, 'trace-fixture-total')
    _need(len({row['id'] for row in methods}) == len(methods), 'trace-test-method-identity')
    reverse = {row['id']: {'checks': [], 'fields': [], 'cases': []} for row in units}
    for row in checks:
        for sid in row['source_units']: reverse[sid]['checks'].append(row['id'])
    for row in fields:
        for sid in row['source_units']: reverse[sid]['fields'].append(row['id'])
    for row in fixtures:
        for sid in row['source_units']: reverse[sid]['cases'].append(row['id'])
    for row in units:
        row.pop('_text')
        row.update({kind: sorted(values) for kind, values in reverse[row['id']].items()})
        if not row['checks']:
            row['gap'] = row['gap'] + ' No CT01–05 predicate is claimed for this exact source unit.'
    return {'format': FORMAT, 'scope': 'CT01-CT05 r27 foundation source/old r26 finite artifact comparison; unissued',
            'complete_contract': False, 'platform_gate': False,
            'sources': [{'path': SOURCE_FILES[k], 'digest': _hash(v)} for k, v in sorted(source_raw.items())],
            'artifacts': artifacts, 'selections': sorted(selections, key=lambda x: x['id']),
            'source_units': sorted(units, key=lambda x: x['id']),
            'schema_fields': sorted(fields, key=lambda x: x['id']),
            'checks': sorted(checks, key=lambda x: x['id']),
            'fixtures': sorted(fixtures, key=lambda x: x['id']),
            'test_methods': methods}


def load_trace() -> dict:
    """Return detached declaration data, with duplicate-key and file checks."""
    return _plain_graph(_json(str((HERE / 'trace.json').relative_to(REPO))))


def _plain_graph(value) -> dict:
    """Bound caller input before copying or comparing it; invoke no caller methods."""
    active = set()
    budget = [0]

    def walk(item, depth):
        _need(depth <= 64, 'trace-graph-depth')
        kind = type(item)
        _need(kind in (dict, list, str, int, bool, type(None)), 'trace-graph-type')
        budget[0] += 1
        _need(budget[0] <= MAX_TRACE_BYTES, 'trace-graph-size')
        if kind is str:
            try:
                size = len(item.encode('utf-8'))
            except UnicodeError as exc:
                raise ValueError('trace-graph-unicode') from exc
            _need(size <= MAX_BYTES, 'trace-graph-string')
            budget[0] += size
        elif kind is int:
            _need(item.bit_length() <= 64, 'trace-graph-number')
        elif kind in (dict, list):
            _need(id(item) not in active, 'trace-graph-cycle')
            active.add(id(item))
            _need(len(item) <= 20_000, 'trace-graph-width')
            if kind is dict:
                for key, child in item.items():
                    _need(type(key) is str, 'trace-graph-key')
                    walk(key, depth + 1)
                    walk(child, depth + 1)
            else:
                for child in item: walk(child, depth + 1)
            active.remove(id(item))
        _need(budget[0] <= MAX_TRACE_BYTES, 'trace-graph-size')

    walk(value, 0)
    _need(type(value) is dict, 'trace-graph-root')
    return json.loads(json.dumps(value, ensure_ascii=False, separators=(',', ':')))


def validate_trace(graph: dict | None = None) -> dict:
    """Rebuild every finite inventory and reject missing/rebound/overclaimed edges."""
    actual = _plain_graph(load_trace() if graph is None else graph)
    expected = _build_expected()
    encode = lambda value: json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    _need(encode(actual) == encode(expected), 'trace-closure-or-binding')
    return {'result': 'foundation-trace-validated', 'source_units': len(expected['source_units']),
            'source_files': len(expected['sources']), 'artifacts': len(expected['artifacts']),
            'schema_fields': len(expected['schema_fields']), 'checks': len(expected['checks']),
            'fixtures': len(expected['fixtures']), 'complete_contract': False, 'platform_gate': False}
