"""Whole DCD declaration/independent expectation/Handling content relations only."""
from dataclasses import dataclass, field
from functools import lru_cache
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('_classification_launcher', ROOT / 'run.py')
launcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher)
b = launcher.backend()
c = b.c
Rejection = b.Rejection
CONTENT = 'ProjectionClassificationContent'
SELECTION = 'ClassificationSelection'
HANDLING = 'ProjectionHandlingContentV2'
HANDLING_SELECTION = 'HandlingSelectionV2'
OWNER = 'Data Classification Authority'
MAX_DECISIONS = 32
MAX_TOTAL = (6 + 2 * MAX_DECISIONS) * 65536
UNPROVEN = b.HANDLING_UNPROVEN + ('data_side_subject_lineage_owner_and_source_mapping',)


def need(condition, code):
    if not condition:
        raise Rejection('projection-classification-binding', code)


@lru_cache(maxsize=1)
def validators():
    schemas = [c.common.parse_json(launcher.checked(ROOT / 'protocol.schema.json', launcher.EXPECTED['schema_sha256']))]
    for path, sha in ((launcher.OPERATION / 'protocol.schema.json', b.launcher.EXPECTED['schema_sha256']),
                      *((c.ROOT / name, b.launcher.EXPECTED['codec_files_sha256'][name])
                        for name in ('protocol.schema.json', 'commercial_projection_read.schema.json'))):
        schemas.append(c.common.parse_json(launcher.checked(path, sha)))
    registry = c.common.Registry(retrieve=c.common.no_retrieve)
    for schema in schemas:
        c.common.Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema['$id'], c.common.Resource.from_contents(schema))
    return {kind: c.common.Draft202012Validator({'$ref': schemas[0]['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in (CONTENT, SELECTION, HANDLING, HANDLING_SELECTION)}


def _reference(value):
    c.native._source_ref(value, c)
    need(value['type'] == 'DataClassificationDecision' and value['authority'] == OWNER
         and 'revision' in value['identity'], 'classification-reference-owner-version')


def reference(content, raw):
    return c.native.content_reference(content, raw, c)


def _unique(values, code):
    if not c.native.is_gap(values):
        encoded = [c.common.canonical_json(x) for x in values]
        need(len(encoded) == len(set(encoded)), code)


def _evidence_bindings(requests):
    declarations = {}
    for request in requests:
        evidence = request['evidence']
        for item in [] if c.native.is_gap(evidence) else evidence:
            key = c.common.canonical_json(item['reference'])
            # A first gap is not an authoritative exemplar: compare every prior
            # declaration so later conflicting known values still reject.
            for known in declarations.get(key, []):
                c.handling.compare(known, item, 'classification-evidence-ref-conflict', c)
            declarations.setdefault(key, []).append(item)


def _request(value, own, outcome, outputs):
    refs = c.native.declared_sources(value, c)
    profile = c.commercial.GRANT if value['source']['type'] == 'ExecutionGrantSnapshot' else c.commercial.STATUS
    c.commercial._projection(value['source'], c, profile)
    predecessor = value['expected_current_predecessor']
    initial = value['comparison'] == 'expected_absence'
    need((predecessor is None) == initial, 'classification-predecessor-comparison')
    if not initial and not c.native.is_gap(predecessor):
        _reference(predecessor)
        need(c.identity_key(predecessor['identity']) == c.identity_key(own['identity'])
             and predecessor['identity']['revision'] != own['identity']['revision'], 'classification-predecessor-identity')
    for ref in refs:
        if c.identity_key(ref['identity']) == c.identity_key(own['identity']):
            need(ref == predecessor, 'classification-self-source')
        need(ref['type'] not in ('DataHandlingDecision', 'OperationAuthorizationDecision', 'CredentialGrant',
                                'WorkOrderCapabilityGrant', 'AgentRunCapabilityGrant'), 'classification-downstream-source')
    for field in ('provenance', 'coverage'):
        _unique(value[field], 'classification-duplicate-' + field)
    _unique(outputs, 'classification-duplicate-output')
    need(bool(outputs) == (outcome == 'classified'), 'classification-outcome-outputs')
    evidence = value['evidence']
    seen = set()
    for item in [] if c.native.is_gap(evidence) else evidence:
        ref = item['reference']
        key = (ref['authority'], c.identity_key(ref['identity']))
        need(key not in seen, 'classification-duplicate-evidence-identity')
        seen.add(key)
        # Data-side fields stay independent of the operation reader's context.
        c.handling.compare(item['subject'], value['subject'], 'classification-evidence-subject', c)
        c.handling.compare(item['source'], value['source'], 'classification-evidence-source', c)
        c.handling.compare(item['representation'], value['representation'], 'classification-evidence-representation', c)
    if outcome == 'classified':
        for field in ('evidence', 'coverage', 'provenance'):
            need(c.native.is_gap(value[field]) or bool(value[field]), 'classification-known-empty-' + field)


def check(value, kind):
    c.common.json_value(value)
    c._strings(value)
    need(type(kind) is str and kind in validators(), 'kind')
    need(next(validators()[kind].iter_errors(value), None) is None, 'closed-shape')
    c.native.declared_sources({'value': value}, c)
    if kind == HANDLING:
        c.handling.check(value, c.handling.CONTENT, c)
        return value
    if kind == HANDLING_SELECTION:
        c.handling.check({'request': value['expected_request'], 'requested': value['expected_handling']},
                         c.handling.EXPECTATION, c)
        return value
    if kind == CONTENT:
        own = reference(value, c.common.canonical_json(value))
        request, outcome, outputs = value['request'], value['outcome'], value['outputs']
    else:
        own = value['expected_ref']
        request, outcome, outputs = value['expected_request'], value['expected_outcome'], value['expected_outputs']
    _reference(own)
    _request(request, own, outcome, outputs)
    return value


def encode(kind, value):
    check(value, kind)
    raw = c.common.canonical_json(value)
    need(len(raw) <= 65536, 'frame-limit')
    return raw


def decode(kind, raw):
    need(type(raw) is bytes and len(raw) <= 65536, 'frame-bytes-limit')
    value = c.common.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def declared_gaps(request, path):
    fields = dict(request)
    if request['comparison'] == 'expected_absence':
        # Explicit first-issuance absence is known, rather than an unknown slot.
        fields.pop('expected_current_predecessor')
    return b.declared_gaps(fields, path)


@dataclass(frozen=True)
class ClassificationContentBinding:
    handling: b.HandlingContentBinding
    classifications: tuple
    declared_gaps: tuple
    remaining_proofs: tuple = field(default=UNPROVEN, init=False)

    @property
    def content_matches(self):
        return not self.declared_gaps


def _bind_handling(payload_raw, decision_raw, consumer_raw, *, selection_raw, handling_raw, handling_selection_raw):
    # An explicit v2 representation is necessary for unresolved DCD empty outputs.
    # Reuse the fixed original-operation relation and native Handling primitives;
    # do not manufacture a v1 gap body with different bytes or references.
    original, payload, decision, consumer, selected, own = b._bind_operation(
        payload_raw, decision_raw, consumer_raw, selection_raw=selection_raw)
    handling = decode(HANDLING, handling_raw)
    expected = decode(HANDLING_SELECTION, handling_selection_raw)
    own_handling = reference(handling, handling_raw)
    parsed = dict(payload=payload, decision=decision, consumer=consumer, selection=selected, decision_reference=own)
    c.native.declared_sources(dict(**parsed, handling=handling, handling_selection=expected,
                                  handling_reference=own_handling), c)
    need(own_handling == expected['expected_handling'], 'complete-handling-reference-binding')
    for ref in (decision['request']['handling'], consumer['authorization_context']['handling'], selected['expected_request']['handling']):
        c.handling.compare(own_handling, ref, 'handling-operation-reference-binding', c)
    actual_request, expected_request = handling['request'], expected['expected_request']
    c.handling._classification_bindings([actual_request, expected_request], c)
    c.handling.compare(actual_request, expected_request, 'handling-operation-expectation-binding', c)
    scope = dict(actor=consumer['authorization_context']['actor'], action=payload['operation'],
                 **{k: payload[k] for k in ('purpose', 'representation', 'destination', 'environment')})
    c.handling._scope(actual_request, scope, payload['target'], c)
    c.handling._scope(expected_request, scope, payload['target'], c)
    need(decision['outcome'] != 'authorized' or handling['outcome'] == 'allowed', 'authorized-oad-with-nonallowed-handling')
    gaps = tuple(sorted(set(original.declared_gaps + b.declared_gaps(actual_request, 'handling.request')
                            + b.declared_gaps(expected_request, 'handling_selection.expected_request'))))
    result = b.HandlingContentBinding(original.payload_digest, original.decision_digest, own_handling['digest'],
                                    decision['outcome'], handling['outcome'], gaps)
    return result, parsed, handling, expected


def bind(payload_raw, decision_raw, consumer_raw, *, selection_raw, handling_raw,
         handling_selection_raw, classification_raws, classification_selection_raws):
    """Resolve complete declared DCD content for both full Handling declarations.

    The transport collections are exact-reference indexed sets, not governing
    classification order. Every known entry still binds its original position.
    """
    need(type(classification_raws) in (tuple, list) and type(classification_selection_raws) in (tuple, list),
         'classification-collections')
    need(len(classification_raws) == len(classification_selection_raws) <= MAX_DECISIONS, 'classification-count')
    frames = (payload_raw, decision_raw, consumer_raw, selection_raw, handling_raw, handling_selection_raw,
              *classification_raws, *classification_selection_raws)
    need(all(type(raw) is bytes and len(raw) <= 65536 for raw in frames)
         and sum(map(len, frames)) <= MAX_TOTAL, 'classification-input-bytes-limit')
    base, parsed_original, handling, selected_handling = _bind_handling(
        payload_raw, decision_raw, consumer_raw, selection_raw=selection_raw,
        handling_raw=handling_raw, handling_selection_raw=handling_selection_raw)
    decisions, expected, indexed, gaps = [], [], {}, list(base.declared_gaps)
    for raw, expected_raw in zip(classification_raws, classification_selection_raws):
        content = decode(CONTENT, raw)
        selected = decode(SELECTION, expected_raw)
        own = reference(content, raw)
        need(own == selected['expected_ref'], 'complete-classification-reference-binding')
        for name in ('request', 'outcome', 'outputs', 'reason'):
            c.handling.compare(content[name], selected['expected_' + name], 'classification-complete-expectation', c)
        key = c.common.canonical_json(own)
        need(key not in indexed, 'classification-duplicate-body')
        indexed[key] = content
        decisions.append(content); expected.append(selected)
        label = own['digest']
        gaps.extend(declared_gaps(content['request'], 'classification[' + label + '].request'))
        gaps.extend(declared_gaps(selected['expected_request'], 'classification_selection[' + label + '].expected_request'))
    c.native.declared_sources(dict(**parsed_original, handling=handling, handling_selection=selected_handling,
                                   classifications=decisions, classification_selections=expected), c)
    _evidence_bindings([value['request'] for value in decisions]
                       + [value['expected_request'] for value in expected])
    required, order = set(), []
    for native, request in ((True, handling['request']), (False, selected_handling['expected_request'])):
        coverage = request['coverage']
        for item in [] if c.native.is_gap(coverage) else coverage:
            entries = item['classifications']
            for entry in [] if c.native.is_gap(entries) else entries:
                if c.native.is_gap(entry['decision']):
                    continue  # The original gap remains; no supplied body may select it.
                key = c.common.canonical_json(entry['decision'])
                if key not in required:
                    required.add(key); order.append(key)
                need(key in indexed, 'classification-missing-body')
                content = indexed[key]
                c.handling.compare(content['request']['source'], item['source'], 'classification-handling-source', c)
                c.handling.compare(content['request']['representation'], item['representation'],
                                   'classification-handling-representation', c)
                c.handling.compare(content['outputs'], entry['outputs'], 'classification-handling-outputs', c)
                if native and handling['outcome'] == 'allowed':
                    need(content['outcome'] == 'classified', 'allowed-handling-with-unresolved-classification')
    need(required == set(indexed), 'classification-extra-body')
    results = tuple((key.decode('utf8'), indexed[key]['outcome']) for key in order)
    return ClassificationContentBinding(base, results, tuple(sorted(set(gaps))))
