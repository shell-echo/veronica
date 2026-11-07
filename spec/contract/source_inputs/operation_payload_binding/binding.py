"""Original payload/OAD/consumer content binding. Never read or effect admission."""
from dataclasses import dataclass, field
from functools import lru_cache
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('_operation_payload_launcher', ROOT / 'run.py')
launcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher)
c = launcher.backend()
Rejection = c.Rejection
PAYLOAD_FIELDS = ('operation', 'target', 'purpose', 'representation', 'destination', 'environment')
CONTEXT_FIELDS = ('lineage', 'actor', 'workorder', 'agent_run', 'grants', 'handling',
                  'operation_boundary', 'source_cut', 'sources', 'bounds',
                  'idempotency_identity', 'expected_current_predecessor')
PAYLOAD = 'OriginalProjectionReadOperationPayload'
CONSUMER = 'ConsumerRequest'
SELECTION = 'Selection'
HANDLING_SELECTION = 'HandlingSelection'
NATIVE = 'ProjectionReadAuthorizationContent'
UNPROVEN = ('profile_applicability_and_actual_identity_existence',
            'independent_selection_provenance',
            'actor_and_original_source_authentication',
            'current_policy_handling_grant_and_oad_proofs',
            'approval_credential_and_other_predicate_requirements',
            'accepted_boundary_ordering_and_atomic_use',
            'real_read_admission_and_effect')
HANDLING_UNPROVEN = UNPROVEN + ('complete_classification_evidence_order_and_predicate_proofs',
                               'lawful_handling_content_access')


def need(condition, code):
    if not condition:
        raise Rejection('operation-payload-binding', code)


@lru_cache(maxsize=1)
def validators():
    schemas = [c.common.parse_json(launcher.checked(ROOT / 'protocol.schema.json', launcher.EXPECTED['schema_sha256']))]
    for name in ('protocol.schema.json', 'commercial_projection_read.schema.json'):
        schemas.append(c.common.parse_json(launcher.checked(c.ROOT / name, launcher.EXPECTED['codec_files_sha256'][name])))
    registry = c.common.Registry(retrieve=c.common.no_retrieve)
    for schema in schemas:
        c.common.Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema['$id'], c.common.Resource.from_contents(schema))
    return {kind: c.common.Draft202012Validator({'$ref': schemas[0]['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in (PAYLOAD, CONSUMER, SELECTION, HANDLING_SELECTION)}


def request(payload, context, payload_digest):
    """Explicit field mapping; no policy/predecessor is folded into payload bytes."""
    return {**{k: payload[k] for k in PAYLOAD_FIELDS},
            **{k: context[k] for k in CONTEXT_FIELDS}, 'payload_digest': payload_digest}


def check_request(value, own):
    # The pinned codec's native relationship checker is reused behind this adapter.
    # New closed schemas have already checked the exact request/reference shapes.
    c.read_authorization.check({'request': value, 'requested': own}, c.read_authorization.EXPECTATION, c)


def _check(value, kind):
    c.common.json_value(value)
    c._strings(value)
    need(type(kind) is str and kind in validators(), 'kind')
    need(next(validators()[kind].iter_errors(value), None) is None, 'closed-shape')
    c.native.declared_sources({'value': value}, c)
    if kind == HANDLING_SELECTION:
        # The new envelope supplies no fictitious old read-query digest or role.
        c.handling.check({'request': value['expected_request'], 'requested': value['expected_handling']},
                         c.handling.EXPECTATION, c)
        return value
    payload = value if kind == PAYLOAD else value['payload'] if kind == CONSUMER else value['expected_payload']
    c.read_authorization._projection(payload['target'], c)
    if kind == CONSUMER:
        check_request(request(payload, value['authorization_context'], c.digest(c.common.canonical_json(payload))), value['oad'])
    elif kind == SELECTION:
        expected = value['expected_request']
        check_request(expected, value['expected_oad'])
        # Gaps remain in the supplied selection. This comparison never fills them.
        mapped = request(payload, expected, c.digest(c.common.canonical_json(payload)))
        c.read_authorization._compare(mapped, expected, c)
    return value


def encode(kind, value):
    _check(value, kind)
    raw = c.common.canonical_json(value)
    need(len(raw) <= 65536, 'frame-limit')
    return raw


def decode(kind, raw):
    need(type(raw) is bytes and len(raw) <= 65536, 'frame-bytes-limit')
    value = c.common.parse_json(raw)
    need(encode(kind, value) == raw, 'noncanonical-bytes')
    return value


def declared_gaps(value, path):
    if c.native.is_gap(value):
        return (path,)
    if value is None:
        return (path,)
    if type(value) is dict:
        return tuple(p for k, v in value.items() for p in declared_gaps(v, path + '.' + k))
    if type(value) is list:
        return tuple(p for i, v in enumerate(value) for p in declared_gaps(v, path + '[' + str(i) + ']'))
    return ()


@dataclass(frozen=True)
class ContentBinding:
    payload_digest: str
    decision_digest: str
    native_outcome: str
    declared_gaps: tuple
    remaining_proofs: tuple = field(default=UNPROVEN, init=False)

    @property
    def content_matches(self):
        return not self.declared_gaps


def _bind_operation(payload_raw, decision_raw, consumer_raw, *, selection_raw):
    """Consume four independent byte frames. Known conflicts reject before any result.

    A matching result is only a content relation, including for native denied or
    unresolved content. It offers no permission/currentness or operation execution.
    """
    frames = (payload_raw, decision_raw, consumer_raw, selection_raw)
    need(all(type(raw) is bytes and len(raw) <= 65536 for raw in frames)
         and sum(map(len, frames)) <= 262144, 'input-bytes-limit')
    payload = decode(PAYLOAD, payload_raw)
    decision = c.decode(decision_raw, NATIVE)
    consumer = decode(CONSUMER, consumer_raw)
    selected = decode(SELECTION, selection_raw)
    own = c.native.content_reference(decision, decision_raw, c)
    c.native.declared_sources(dict(payload=payload, decision=decision, consumer=consumer,
                                   selection=selected, decision_reference=own), c)
    need(own == selected['expected_oad'] == consumer['oad'], 'complete-oad-reference-binding')
    need(payload == selected['expected_payload'] == consumer['payload'], 'original-payload-selection-consumer-binding')
    payload_digest = c.digest(payload_raw)
    actual = request(payload, consumer['authorization_context'], payload_digest)
    # No early return on an unrelated gap: each comparison visits all known fields.
    c.read_authorization._compare(actual, decision['request'], c)
    c.read_authorization._compare(actual, selected['expected_request'], c)
    c.read_authorization._compare(decision['request'], selected['expected_request'], c)
    gaps = tuple(sorted(set(declared_gaps(decision['request'], 'decision.request')
                            + declared_gaps(consumer['authorization_context'], 'consumer.authorization_context')
                            + declared_gaps(selected['expected_request'], 'selection.expected_request'))))
    result = ContentBinding(payload_digest, own['digest'], decision['outcome'], gaps)
    return result, payload, decision, consumer, selected, own


def bind(payload_raw, decision_raw, consumer_raw, *, selection_raw):
    """Original four-frame content relation; no read or effect admission."""
    return _bind_operation(payload_raw, decision_raw, consumer_raw, selection_raw=selection_raw)[0]


@dataclass(frozen=True)
class HandlingContentBinding:
    payload_digest: str
    decision_digest: str
    handling_digest: str
    native_outcome: str
    handling_outcome: str
    declared_gaps: tuple
    remaining_proofs: tuple = field(default=HANDLING_UNPROVEN, init=False)

    @property
    def content_matches(self):
        return not self.declared_gaps


def bind_with_handling(payload_raw, decision_raw, consumer_raw, *, selection_raw,
                       handling_raw, handling_selection_raw):
    """Bind full Handling declarations to the original operation and OAD content.

    All outcomes remain declarations, not permission. A declared authorized OAD
    with its exact denied/unresolved Handling contradicts the reduction direction.
    """
    frames = (payload_raw, decision_raw, consumer_raw, selection_raw, handling_raw, handling_selection_raw)
    need(all(type(raw) is bytes and len(raw) <= 65536 for raw in frames)
         and sum(map(len, frames)) <= 393216, 'handling-input-bytes-limit')
    base, payload, decision, consumer, selected, own = _bind_operation(
        payload_raw, decision_raw, consumer_raw, selection_raw=selection_raw)
    handling = c.decode(handling_raw, c.handling.CONTENT)
    expected = decode(HANDLING_SELECTION, handling_selection_raw)
    handling_ref = c.native.content_reference(handling, handling_raw, c)
    c.native.declared_sources(dict(payload=payload, decision=decision, consumer=consumer,
        selection=selected, decision_reference=own, handling=handling,
        handling_selection=expected, handling_reference=handling_ref), c)
    need(handling_ref == expected['expected_handling'], 'complete-handling-reference-binding')
    for reference in (decision['request']['handling'], consumer['authorization_context']['handling'],
                      selected['expected_request']['handling']):
        c.handling.compare(handling_ref, reference, 'handling-operation-reference-binding', c)
    actual_request = handling['request']
    expected_request = expected['expected_request']
    # Full coverage/classification sequences are retained, including another
    # covered projection. No target-based filtering or forced single coverage.
    c.handling._classification_bindings([actual_request, expected_request], c)
    c.handling.compare(actual_request, expected_request, 'handling-operation-expectation-binding', c)
    scope = dict(actor=consumer['authorization_context']['actor'], action=payload['operation'],
                 **{k: payload[k] for k in ('purpose', 'representation', 'destination', 'environment')})
    c.handling._scope(actual_request, scope, payload['target'], c)
    c.handling._scope(expected_request, scope, payload['target'], c)
    need(decision['outcome'] != 'authorized' or handling['outcome'] == 'allowed',
         'authorized-oad-with-nonallowed-handling')
    gaps = tuple(sorted(set(base.declared_gaps + declared_gaps(actual_request, 'handling.request')
                            + declared_gaps(expected_request, 'handling_selection.expected_request'))))
    return HandlingContentBinding(base.payload_digest, base.decision_digest, handling_ref['digest'],
                                  decision['outcome'], handling['outcome'], gaps)
