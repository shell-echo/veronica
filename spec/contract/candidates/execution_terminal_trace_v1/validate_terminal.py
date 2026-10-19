"""Selected terminal consumer predicates; protected inputs remain premises."""
import ast
import copy
import hashlib
import json
import re
import run as launcher

ROOT, REPO = launcher.ROOT, launcher.REPO
helper = launcher.load_helpers()
native, fixture = helper.native, helper.fixture
Invalid, need = helper.Invalid, helper.need
NATIVE = 'spec/contract/candidates/execution_v1/validate_execution.py'
TESTS = 'spec/contract/candidates/execution_terminal_trace_v1/tests/test_terminal.py'
COVERAGE = 'selected-normalized-terminal-consumer-predicates'

# Each quote selects a constraint, not proof of every meaning in its source clause.
# The first four consume protected normalized statuses, not real producer truth.
DEFINITIONS = (
 ('p01-effects', 'all owned invocation/dispatch outcomes reconciled',
  'Require current satisfied BP04 effects status; actual invocation reconciliation remains a premise.',
  ['Machine._proofs', 'required_roles'], ['run.close', 'wo.close']),
 ('p02-cleanup', 'Known failed cleanup also blocks closure until its owning authority establishes the required safe convergence.',
  'Require current satisfied BP04 cleanup status, including after an earlier failure; no physical release is performed.',
  ['Machine._proofs', 'required_roles'], ['run.close', 'wo.close']),
 ('p03-results', 'exact result source cuts (or explicit no-result branch)',
  'Require current request-bound results status; this does not validate actual result content or its source cut.',
  ['Machine._proofs', 'required_roles'], ['run.close', 'wo.close']),
 ('p04-handling', 'Pure convergence is limited to execution metadata and already governed evidence that BP03 still permits this authority to consume.',
  'Require current satisfied handling status without inventing a fresh business grant for metadata closure.',
  ['Machine._proofs', 'required_roles'], ['run.close', 'wo.close']),
 ('p05-descendants', 'every descendant closed',
  'Reject closure while any admitted descendant is not closed, including optional-result children and grandchildren.',
  ['Machine._descendants', 'branch:run.close'], ['run.close']),
 ('p06-required-success', 'otherwise choose succeeded only when every immutable required criterion is proven satisfied.',
  'Success needs every declared required child present and succeeded; an absent optional child is allowed.',
  ['branch:run.close'], ['run.close', 'run.spawn']),
 ('p07-required-failure', 'an independent required failure remains visible and takes precedence.',
  'A failed required child defeats parent cancellation; an optional failure stays visible without becoming a required failure.',
  ['branch:run.close'], ['run.close']),
 ('p08-inherited-cancel', 'A child cancelled solely by the same ancestor cancellation is not on that fact alone a conclusive failure;',
  'A required child cancelled solely by the same ancestor restriction does not alone make the parent failed.',
  ['Machine._cancellation_origin', 'branch:run.close'], ['run.request-stop', 'run.close']),
 ('p09-independent-cancel', 'an independent required failure remains visible and takes precedence.',
  'An independently cancelled required child defeats the parent result obligation, unlike same-origin cancellation.',
  ['Machine._cancellation_origin', 'branch:run.close'], ['run.request-stop', 'run.close']),
 ('p10-local-failure', 'choose failed when an authoritative failure conclusively defeats a required criterion;',
  'A retained local conclusive failure or current satisfied failure predicate wins over cancellation/completion.',
  ['branch:run.close', 'Machine._transition'], ['run.request-stop', 'run.record-drain', 'run.close']),
 ('p11-cancel-priority', 'otherwise choose cancelled when a current applicable cancellation restriction was committed before that comparison;',
  'Previously committed applicable cancellation wins over otherwise proven completion.',
  ['branch:run.close'], ['run.request-stop', 'run.record-drain', 'run.close']),
 ('p12-unknown', 'Missing knowledge yields no terminal revision.',
  'Unknown failure without retained conclusive failure, or unproven criteria without failure/cancellation, cannot close.',
  ['branch:run.close'], ['run.close']),
 ('p13-no-result', 'allowed explicit no-Artifact result',
  'Successful no-result is permitted only by immutable criteria; failure/cancellation may explicitly have no result.',
  ['branch:run.close', 'Machine._criteria'], ['wo.create', 'run.close']),
 ('p14-monotone-cancel', 'adds the non-removable cancellation restriction. It never removes an established failure or an earlier restriction.',
  'Stopping cancellation via governed record-drain is monotone across later drain/failure updates.',
  ['branch:run.record-drain', 'branch:run.close'], ['run.record-drain', 'run.close']),
 ('p15-race', 'Cancellation and close compare the same current run/WorkOrder key, so exactly one wins;',
  'Both race orders reject the stale loser without a successor; fresh decisions re-evaluate the new boundary.',
  ['Machine.apply', 'Machine._transition'], ['wo.request-cancel', 'run.close']),
 ('p16-closed', 'Cancellation of a closed run is a no-transition denial, not a new cancelled revision.',
  'Fresh cancellation and active-state attempts cannot rewrite a closed run; its immutable history remains unchanged.',
  ['Machine._transition', 'Machine.apply'], ['wo.request-cancel', 'run.activate', 'run.close']),
 ('p17-root-outcome', 'exact root outcome is propagated;',
  'WorkOrder close requires the closed tree and propagates the committed root outcome; contradictory late failure blocks it.',
  ['branch:wo.close'], ['wo.close']),
 ('p18-root-atomic', 'For root request-stop, the same transaction moves an open WorkOrder to closing',
  'Root termination atomically publishes root stopping plus WorkOrder closing/no-new-work; missing phase members reject.',
  ['Machine._transition', 'Machine._publish'], ['run.request-stop', 'wo.begin-termination', 'wo.request-cancel']),
 ('p19-criteria', 'required versus optional result obligations cannot be changed after results.',
  'No progress/drain/close payload can relax criteria or child requiredness after observation.',
  ['Machine.apply', 'Machine._criteria'], ['run.record-progress', 'run.record-drain', 'run.close']),
 ('p20-current-publication', 'consume expected-current and publish one immutable terminal result.',
  'Terminal application compares the complete current tree cut, writes one immutable successor/publication, and replays without allocation.',
  ['Machine.apply', 'Machine._publish', 'branch:run.close'], ['run.close']),
 ('p21-denial', 'A declined/refused operation request is not itself proof that the execution failed.',
  'A refused request leaves public execution unchanged; later fresh lawful closure can still succeed.',
  ['Machine.apply', 'branch:run.close'], ['run.close']),
 ('p22-nonauthority', 'Execution closure is not Accounting finalization, Artifact eligibility/delivery, Gate success, production approval or proof of zero usage.',
  'Closure returns no operation/platform grant and observations do not mutate execution; other owner outcomes remain unproved.',
  ['Machine.observation', 'Machine.apply'], ['run.close', 'wo.close']),
)


def own_location(first, last):
    text = ''.join(launcher.read(REPO / TESTS).decode().splitlines(keepends=True)[first - 1:last])
    return dict(file=TESTS, first=first, last=last, sha256=hashlib.sha256(text.encode()).hexdigest())


def case_index():
    tree = ast.parse(launcher.read(REPO / TESTS).decode())
    result = {}
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef) or cls.name != 'NativeTests':
            continue
        for fn in cls.body:
            if not isinstance(fn, ast.FunctionDef) or not fn.name.startswith('test_'):
                continue
            calls = [node for node in ast.walk(fn) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                     and node.func.value.id == 'v' and node.func.attr == 'record']
            need(len(calls) == 1 and len(calls[0].args) == 1, 'case-record-shape')
            key = ast.literal_eval(calls[0].args[0])
            need(type(key) is str and key not in result, 'case-duplicate')
            need(fn.name == 'test_' + key.replace('-', '_'), 'case-method-binding')
            result[key] = dict(method='test_terminal.NativeTests.' + fn.name,
                               source=own_location(fn.lineno, fn.end_lineno))
    need(len(result) == 22, 'case-inventory')
    return result


def native_index():
    result = helper.code_index()
    tree = ast.parse(helper.source(NATIVE))
    for node in ast.walk(tree):
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
            continue
        test = node.test
        if (isinstance(test.left, ast.Name) and test.left.id == 'op' and len(test.ops) == 1
                and isinstance(test.ops[0], ast.Eq) and isinstance(test.comparators[0], ast.Constant)
                and test.comparators[0].value in ('run.close', 'wo.close', 'run.record-drain')):
            key = 'branch:' + test.comparators[0].value
            need(key not in result, 'native-branch-duplicate')
            # ast.If.end_lineno includes the entire elif chain: select only this body.
            result[key] = helper.location(NATIVE, node.lineno, node.body[-1].end_lineno)
    return result


def fragment(units, quote):
    quote = ' '.join(quote.split())
    hits = []
    for unit in units:
        text = unit['source']['text']
        tokens = list(re.finditer(r'\S+', text))
        normalized, offsets = '', []
        for token in tokens:
            if normalized:
                normalized += ' '; offsets.append(token.start() - 1)
            normalized += token.group(); offsets.extend(range(token.start(), token.end()))
        index = normalized.find(quote)
        while index >= 0:
            start, end = offsets[index], offsets[index + len(quote) - 1] + 1
            raw = text[start:end]
            hits.append(dict(unit=unit['id'], start=start, end=end, text=raw,
                             sha256=hashlib.sha256(raw.encode()).hexdigest()))
            index = normalized.find(quote, index + 1)
    need(len(hits) == 1, 'source-fragment-not-unique')
    return hits[0]


def expected_graph():
    launcher.verify_sources()
    base = helper.expected_graph()
    inventory = [dict(id=u['id'], source=copy.deepcopy(u['source']), selected_predicates=[])
                 for u in base['source_units']]
    cases, code = case_index(), native_index()
    schema_path = 'spec/contract/candidates/execution_v1/schemas/execution.schema.json'
    schema = json.loads(helper.source(schema_path))
    fields, consumers, predicates = {}, {}, []
    need(len(DEFINITIONS) == len({d[0] for d in DEFINITIONS}) == 22, 'predicate-inventory')
    for key, quote, claim, symbols, operations in DEFINITIONS:
        origin = fragment(inventory, quote)
        next(u for u in inventory if u['id'] == origin['unit'])['selected_predicates'].append(key)
        need(key in cases, 'case-link')
        paths = ['#/$defs/request/properties/expected', '#/$defs/request/properties/result_phases',
                 '#/$defs/proof', '#/$defs/decision']
        for operation in operations:
            rows = schema['$defs']['request']['allOf']
            indexes = [i for i, row in enumerate(rows) if row['if']['properties']['operation']['const'] == operation]
            need(len(indexes) == 1, 'operation-shape')
            paths.append('#/$defs/request/allOf/' + str(indexes[0]) + '/then/properties/data')
        for path in paths:
            fields[path] = dict(file=schema_path, value=copy.deepcopy(helper.pointer(schema, path)), evidence='shape-only')
        for symbol in symbols:
            need(symbol in code, 'consumer-link')
            consumers[symbol] = code[symbol]
        predicates.append(dict(id=key, claim=claim, source=origin, case=key,
                               consumers=symbols, schema=paths, operations=operations,
                               coverage=COVERAGE, whole_source_clause_proven=False,
                               input_boundary='Protected normalized predicate/reference inputs; not authenticated real services.'))
    need(set(cases) == {p['id'] for p in predicates}, 'reverse-case-closure')
    return dict(encoding='veronica-ct76-terminal-predicate-trace-v1',
                blueprint_revision=fixture.launcher.REVISION, coverage=COVERAGE,
                full_contract=False, whole_terminal_semantics_complete=False,
                source_units=inventory, predicates=predicates, cases=cases,
                consumers=consumers, schema_fields=fields,
                gaps=['Unselected narrative/ADR and row predicates are not proven by this finite profile.',
                      'Actual result content and exact source-cut production/verification remain absent.',
                      'Real BP04 invocation reconciliation, cleanup/release and current source authentication remain premises.',
                      'Late conflicting observations only request recheck; persistent future-consumption blocking is absent.',
                      'CT58-64 joins, real durable serialization, full F01/Contract and Application are not selected.'])


def validate_graph(value):
    helper.bounded(value)
    need(helper.same(value, expected_graph()), 'predicate-link-or-coverage-drift')
    return dict(predicates=22, coverage=COVERAGE, full_contract=False,
                operation_authorized=False, platform_gate=False)


def parse_graph(data):
    need(type(data) is bytes and len(data) <= 1048576, 'graph-byte-budget')
    try:
        text = data.decode('utf-8')
    except UnicodeError as error:
        raise Invalid('graph-utf8') from error
    depth, quoted, escaped = 0, False, False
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
    def no_number(value): raise Invalid('graph-number')
    def integer(value):
        need(len(value.lstrip('-')) <= 16, 'graph-integer')
        value = int(value); need(abs(value) <= 9007199254740991, 'graph-integer')
        return value
    try:
        value = json.loads(text, object_pairs_hook=pairs, parse_int=integer,
                           parse_float=no_number, parse_constant=no_number)
    except json.JSONDecodeError as error:
        raise Invalid('graph-json') from error
    validate_graph(value)
    return value


def load_graph():
    return parse_graph(launcher.read(ROOT / 'trace.json'))


EXECUTED = set()


def record(case):
    need(type(case) is str and case in {d[0] for d in DEFINITIONS} and case not in EXECUTED, 'case-execution-closure')
    EXECUTED.add(case)


def execution_summary():
    graph = load_graph()
    need(EXECUTED == set(graph['cases']), 'missing-case-execution')
    return dict(executed_native_groups=sorted(EXECUTED), unique_groups=22,
                full_contract=False, operation_authorized=False, platform_gate=False)
