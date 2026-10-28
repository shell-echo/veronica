"""Finite source/shape/routing trace; never an exhaustive obligation verdict."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys
import run as launcher

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
NATIVE = ROOT.parent / 'execution_v1'
BP = 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027/'
MEMBER = BP + '02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md'
DECISIONS = BP + 'DECISIONS.md'
COVERAGE = 'matrix-routing-and-common-application-only'


class Invalid(ValueError):
    pass


def need(value, code):
    if not value:
        raise Invalid(code)


def source(relative):
    need(relative in launcher.pins.FILES, 'unbound-source')
    data = launcher.read(REPO / relative)
    need(hashlib.sha256(data).hexdigest() == launcher.pins.FILES[relative], 'source-drift')
    return data.decode('utf-8')


def span(relative, first, last):
    lines = source(relative).splitlines(keepends=True)
    need(1 <= first <= last <= len(lines), 'source-span')
    text = ''.join(lines[first - 1:last])
    return dict(file=relative, first=first, last=last,
                sha256=hashlib.sha256(text.encode()).hexdigest(), text=text)


def location(relative, first, last):
    result = span(relative, first, last)
    result.pop('text')
    return result


def region(relative, opening, closing):
    lines = source(relative).splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip() == opening]
    need(len(starts) == 1, 'region-start')
    first = starts[0]
    ends = [i for i in range(first + 1, len(lines)) if lines[i].rstrip() == closing]
    need(len(ends) == 1, 'region-end')
    return first + 1, ends[0]


def units(relative, first, last):
    lines = source(relative).splitlines()
    result = []
    index = first
    while index <= last:
        if not lines[index - 1].strip():
            index += 1
            continue
        end = index
        if not lines[index - 1].startswith(('#', '|', '<!--')):
            while end < last and lines[end].strip() and not lines[end].startswith(('#', '|', '<!--')):
                end += 1
        result.append(dict(id=relative + ':' + str(index) + '-' + str(end),
                           source=span(relative, index, end), owner='BP01',
                           coverage='source-inventory-only',
                           gap='Not decomposed into or proven as exhaustive atomic predicates; independent BP02/BP03/BP04 owners remain.'))
        index = end + 1
    return result


def code_index():
    relative = 'spec/contract/candidates/execution_v1/validate_execution.py'
    tree = ast.parse(source(relative))
    index = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            index[node.name] = location(relative, node.lineno, node.end_lineno)
        if isinstance(node, ast.ClassDef):
            for fn in node.body:
                if isinstance(fn, ast.FunctionDef):
                    index[node.name + '.' + fn.name] = location(relative, fn.lineno, fn.end_lineno)
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('WO_EDGES', 'RUN_EDGES'):
            for key, value in zip(node.value.keys, node.value.values):
                index[node.targets[0].id + '.' + ast.literal_eval(key)] = location(relative, key.lineno, value.end_lineno)
    return index


def test_index():
    relative = 'spec/contract/candidates/execution_v1/tests/test_execution_contract.py'
    tree = ast.parse(source(relative))
    return {fn.name: location(relative, fn.lineno, fn.end_lineno)
            for cls in tree.body if isinstance(cls, ast.ClassDef) and cls.name == 'ExecutionTests'
            for fn in cls.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith('test_')}


def pointer(document, path):
    need(path.startswith('#/'), 'pointer-shape')
    current = document
    try:
        for token in path[2:].split('/'):
            token = token.replace('~1', '/').replace('~0', '~')
            current = current[int(token)] if type(current) is list else current[token]
    except (KeyError, IndexError, ValueError, TypeError) as error:
        raise Invalid('dangling-schema-pointer') from error
    return current


def expected_graph():
    launcher.verify_sources()
    first, last = region(MEMBER, '## Closed execution-state semantics', '## Cross-slice boundaries')
    inventory = units(MEMBER, first, last)
    for adr in ('ADR-BP01-002-R1', 'ADR-BP01-009-R1'):
        a, b = region(DECISIONS, '<!-- ADR-CANONICAL-START:' + adr + ' -->', '<!-- ADR-CANONICAL-END:' + adr + ' -->')
        inventory.extend(units(DECISIONS, a, b))
    schema_path = 'spec/contract/candidates/execution_v1/schemas/execution.schema.json'
    schema = json.loads(source(schema_path))
    fixture_path = 'spec/contract/candidates/execution_v1/fixtures/traces.json'
    fixtures = json.loads(source(fixture_path))['traces']
    code, tests = code_index(), test_index()
    need(len(tests) == 41, 'upstream-test-inventory')
    rows, family, fields, used_code = [], None, {}, set()
    for unit in inventory:
        text = unit['source']['text'].strip()
        if text == '### WorkOrder transition matrix': family = 'wo'
        elif text == '### AgentRun transition matrix': family = 'run'
        elif text.startswith('### ') or text.startswith('## '): family = None
        if family is None or not text.startswith('| ') or text.startswith('| Operation'):
            continue
        cells = [part.strip() for part in text.strip('|').split('|')]
        if len(cells) != 4 or cells[0].startswith('-'): continue
        op = family + '.' + cells[0]
        need(op not in [row['operation'] for row in rows], 'duplicate-source-row')
        enums = schema['$defs']['request']['properties']['operation']['enum']
        need(enums.count(op) == 1, 'schema-operation')
        branches = [(i, row) for i, row in enumerate(schema['$defs']['request']['allOf'])
                    if row['if']['properties']['operation']['const'] == op]
        need(len(branches) == 1, 'schema-branch')
        i, branch = branches[0]
        paths = ['#/$defs/request/properties/operation/enum/' + str(enums.index(op)),
                 '#/$defs/request/allOf/' + str(i) + '/then/properties/data']
        paths += ['#/$defs/request/properties/' + name for name in schema['$defs']['request']['properties']]
        refs = []
        for trace in fixtures:
            for j, step in enumerate(trace['steps']):
                if step['op'] == op:
                    refs.append(dict(fixture=fixture_path, trace=trace['id'], step=j,
                                     expected=copy.deepcopy(step['expect'])))
        need(refs and any(r['expected']['disposition'] == ('denied' if op == 'run.create-root' else 'applied') for r in refs), 'missing-row-fixture')
        unit['coverage'] = COVERAGE
        unit['gap'] = 'Additional row predicates and their real owner services are not exhaustively proven by this routing trace.'
        methods = ['test_all_matrix_operations_have_literal_oracle_requirements']
        methods += (['test_creation_is_one_pair_and_admission_replay_cannot_create_second_root']
                    if op == 'run.create-root' else ['test_every_positive_row_common_binding_decision_race_and_replay_negatives',
                                                  'test_missing_or_stale_authority_and_each_predicate_fail_for_every_operation'])
        edge = ('WO_EDGES.' if family == 'wo' else 'RUN_EDGES.') + cells[0]
        for p in paths:
            fields[p] = dict(file=schema_path, value=copy.deepcopy(pointer(schema, p)), evidence='shape-only')
        consumers = ['Machine.apply', 'Machine._transition', 'required_roles']
        used_code.update([edge, *consumers])
        rows.append(dict(operation=op, source_unit=unit['id'], cells=cells,
                         coverage=COVERAGE, schema=paths, declaration=edge,
                         consumers=consumers, tests=methods, fixtures=refs,
                         external_inputs='Protected fixture BP03/BP04/BP02 oracles, not authenticated live producers.'))
    need(len(rows) == 18 and sum(r['operation'].startswith('wo.') for r in rows) == 5, 'row-inventory')
    need({r['operation'] for r in rows} == set(schema['$defs']['request']['properties']['operation']['enum']), 'reverse-operation-closure')
    return dict(encoding='veronica-ct75-execution-matrix-trace-v1', blueprint_revision=fixture.launcher.REVISION,
                coverage=COVERAGE, full_contract=False, whole_row_predicates_complete=False,
                source_units=inventory, rows=rows,
                schema_fields=fields, code_symbols={name:code[name] for name in sorted(used_code)},
                upstream_tests=[dict(method=name, source=value, coverage='upstream-regression-not-atomic-obligation-proof')
                                for name, value in sorted(tests.items())],
                gaps=['Narrative/ADR atomic obligation decomposition and additional row predicates.',
                      'Real owner-current consumption in CT58-64 is not selected or proved here.',
                      'Context/Conversation/Workspace, full F01-F11 trace, compatibility and formal Conformance remain open.'])


def bounded(value):
    pending = [(value, 0)]
    nodes = characters = 0
    while pending:
        item, depth = pending.pop(); nodes += 1
        need(nodes <= 100000 and depth <= 64, 'graph-resource')
        need(type(item) in (dict, list, str, int, bool, type(None)), 'graph-type')
        if type(item) is dict:
            need(all(type(k) is str for k in item), 'graph-key')
            characters += sum(len(k) for k in item)
            need(nodes + len(pending) + len(item) <= 100000 and characters <= 1048576, 'graph-resource')
            pending.extend((v, depth + 1) for v in item.values())
        elif type(item) is list:
            need(nodes + len(pending) + len(item) <= 100000, 'graph-resource')
            pending.extend((v, depth + 1) for v in item)
        elif type(item) is str: characters += len(item)
        elif type(item) is int: need(abs(item) <= 9007199254740991, 'graph-integer')
        need(characters <= 1048576, 'graph-string-budget')


def same(first, second):
    pending = [(first, second)]
    while pending:
        a, b = pending.pop()
        if type(a) is not type(b): return False
        if type(a) is dict:
            if a.keys() != b.keys(): return False
            pending.extend((a[k], b[k]) for k in a)
        elif type(a) is list:
            if len(a) != len(b): return False
            pending.extend(zip(a, b))
        elif a != b: return False
    return True


def validate_trace(document):
    bounded(document)
    need(same(document, expected_graph()), 'trace-link-or-coverage-drift')
    return dict(matrix_rows=18, independent_applications=17, source_units=len(document['source_units']),
                coverage=COVERAGE, full_contract=False, operation_authorized=False, platform_gate=False)


def load_trace():
    data = launcher.read(ROOT / 'trace.json')
    try: text = data.decode('utf-8')
    except UnicodeError as error: raise Invalid('graph-utf8') from error
    depth = 0; quoted = False; escaped = False
    for char in text:
        if quoted:
            if escaped: escaped = False
            elif char == '\\': escaped = True
            elif char == '"': quoted = False
        elif char == '"': quoted = True
        elif char in '[{': depth += 1; need(depth <= 64, 'graph-depth')
        elif char in ']}': depth -= 1; need(depth >= 0, 'graph-depth')
    def pairs(items):
        need(len({k for k, _ in items}) == len(items), 'duplicate-key')
        return dict(items)
    def invalid_number(value): raise Invalid('graph-number')
    def integer(value):
        need(len(value.lstrip('-')) <= 16, 'graph-integer')
        parsed = int(value); need(abs(parsed) <= 9007199254740991, 'graph-integer')
        return parsed
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_int=integer,
                           parse_float=invalid_number, parse_constant=invalid_number)
    except json.JSONDecodeError as error: raise Invalid('graph-json') from error
    validate_trace(value)
    return value


def load_native():
    original = launcher.original_launcher()
    previous = {name: sys.modules.get(name) for name in ('run', 'validate_execution')}
    paths = list(sys.path)
    try:
        sys.modules['run'] = original
        relative = 'spec/contract/candidates/execution_v1/validate_execution.py'
        native = launcher.load('validate_execution', REPO / relative, launcher.pins.FILES[relative])
        relative = 'spec/contract/candidates/execution_v1/tests/test_execution_contract.py'
        fixture = launcher.load('_ct75_native_fixture', REPO / relative, launcher.pins.FILES[relative])
        need(fixture.v is native and fixture.launcher is original, 'native-namespace')
        return native, fixture
    finally:
        sys.path[:] = paths
        for name, old in previous.items():
            if old is None: sys.modules.pop(name, None)
            else: sys.modules[name] = old


native, fixture = load_native()


def check_edges(graph):
    for row in graph['rows']:
        op = row['operation']
        edge = (native.WO_EDGES if op.startswith('wo.') else native.RUN_EDGES)[op.split('.')[1]]
        source_from, source_to = row['cells'][1:3]
        parent_from = ('running',) if op == 'run.handoff' else tuple(source_from.split('/'))
        parent_to = 'waiting' if op == 'run.handoff' else 'same' if source_to == 'same phase' else source_to
        need(tuple(edge[0]) == parent_from and edge[1] == parent_to, 'actual-source-edge')


def exercise_matrix():
    graph = load_trace()
    check_edges(graph)
    positives = fixture.positive_cases()
    need(set(positives) == {row['operation'] for row in graph['rows']} - {'run.create-root'}, 'actual-positive-closure')
    results = {}
    for row in graph['rows']:
        op = row['operation']
        if op == 'run.create-root':
            for model, code in ((native.Machine(), 'workorder-binding'),
                                (fixture.machine_at(), 'root-only-inside-create')):
                before = model.snapshot()
                denied = model.apply(fixture.oracle(fixture.request(model, op, run='other-root')))
                need(denied['path'] == 'B' and denied['code'] == code and model.snapshot() == before, 'standalone-root')
            results[op] = ['inside-wo.create-only', 'absent-workorder-refused', 'standalone-refused']
            continue
        model, envelope = positives[op]
        checks = []
        for case in ('missing', 'binding', 'stale', 'refuse', 'unknown', 'expected-current', 'digest'):
            m, env = copy.deepcopy(model), copy.deepcopy(envelope)
            before = m.snapshot()
            if case == 'missing': env.pop('decision')
            elif case == 'binding': env['request']['run'] = 'wrong-run'
            elif case == 'stale': env['decision']['current'] = False; fixture.seal_decision(env)
            elif case in ('refuse', 'unknown'): env['decision']['disposition'] = case; fixture.seal_decision(env)
            elif case == 'expected-current':
                req = copy.deepcopy(env['request'])
                if req['expected']: req['expected'].pop()
                else: req['expected'].append(fixture.entity('workorder', 'missing'))
                env = fixture.oracle(req)
            else: env['decision']['ref']['digest'] = 'sha256:' + '0' * 64
            if case in ('digest', 'missing'):
                try: m.apply(env)
                except native.Rejection as error: need(error.code == ('decision-digest' if case == 'digest' else 'schema'), 'actual-typed-code')
                else: raise Invalid('actual-digest-accepted')
            else:
                result = m.apply(env)
                codes = dict(binding='decision-request-binding', stale='stale-decision', refuse='decision-refuse',
                             unknown='decision-unknown', **{'expected-current': 'expected-current'})
                need(result['path'] == 'B' and result['code'] == codes[case] and result['successors'] == [], 'actual-negative')
                need(not result['operation_authorized'] and not result['platform_gate'], 'negative-grant')
            need(m.snapshot() == before, 'negative-state')
            checks.append(case)
        m = copy.deepcopy(model); result = m.apply(copy.deepcopy(envelope)); after = m.snapshot()
        need(result['path'] == 'A' and len(result['successors']) == len(envelope['request']['result_phases']), 'actual-positive')
        for phase in envelope['request']['result_phases']:
            state = after['workorder'] if phase['kind'] == 'workorder' else after['runs'][phase['id']]
            need(state['phase'] == phase['phase'], 'actual-phase')
        if op == 'wo.create':
            need(after['workorder']['root'] in after['runs'] and len(after['runs']) == 1 and after['admission_claim'] is not None, 'atomic-root')
            need(len(after['publications']) == 2 and len({p['transaction'] for p in after['publications']}) == 1, 'atomic-publication')
        if op == 'run.handoff':
            req = envelope['request']; before = model.snapshot()
            need(before['runs'][req['run']]['phase'] == 'running' and before['runs'][req['peer']]['phase'] == 'ready', 'handoff-source-phases')
            need(after['runs'][req['run']]['phase'] == 'waiting' and after['runs'][req['peer']]['phase'] == 'running', 'handoff-target-phases')
        need(not result['operation_authorized'] and not result['platform_gate'], 'positive-grant')
        need(m.apply(copy.deepcopy(envelope)) == result and m.snapshot() == after, 'actual-replay')
        changed = copy.deepcopy(envelope); changed['request']['actor'] = 'changed'
        try: m.apply(changed)
        except native.Rejection as error: need(error.code == 'idempotency-payload-conflict', 'actual-conflict-code')
        else: raise Invalid('actual-conflict-accepted')
        need(m.snapshot() == after, 'conflict-state')
        results[op] = ['positive', 'phase-members', *checks, 'exact-replay', 'payload-conflict']
    return dict(rows=results, full_contract=False, operation_authorized=False, platform_gate=False)
