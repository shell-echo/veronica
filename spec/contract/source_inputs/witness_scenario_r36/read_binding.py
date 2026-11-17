"""Complete finite read declarations, never authentication or ordinary read admission.

All inputs, including independently selected expectations, are claims. This
private profile connects their full content; it neither issues decisions nor
executes the original predicates, source reads or currentness verification.
"""
from dataclasses import dataclass, field, fields, is_dataclass

import source as q

n, s, c = q.n, q.s, q.n.n.c
PROFILE = 'scenario-native-read-binding-v1'
REPRESENTATION = 'scenario-native-closure-jcs-v1'
CLASSIFIER = 'Data Classification Authority'
HANDLER = 'Data Handling Authority'
AUTHORIZER = 'BP03 Authorization Authority'
PREDICATES = ('privacy', 'lifecycle', 'export', 'content_safety')
UNPROVEN = ('lawful_acquisition_of_all_validation_inputs',
            'actual_operation_actor_branch_identity_and_lineage',
            'independently_governed_selection_policy_registry_and_canonical_order',
            'original_source_authentication_currentness_and_disclosure',
            'actual_classification_and_original_predicate_evaluation',
            'complete_grants_approval_credential_and_current_decisions',
            'actual_boundary_ordering_and_revalidation',
            'original_current_inputs_window_and_semantic_use')


@dataclass(frozen=True)
class Issued:
    owner: str
    identity: str
    revision: str


@dataclass(frozen=True)
class Read:
    scenario: s.Ref
    scope: q.Request
    source_cut: q.Anchor
    closure_digest: str


@dataclass(frozen=True)
class Evidence:
    reference: q.Anchor
    issuer: q.Anchor
    subject: q.Anchor
    source: s.Ref
    representation: str


@dataclass(frozen=True)
class ClassificationRequest:
    subject: q.Anchor
    source: s.Ref
    source_cut: q.Anchor
    lineage: tuple
    owner: q.Anchor
    provenance: tuple
    representation: str
    classifier_policy: q.Anchor
    registry: q.Anchor
    evidence: tuple
    coverage: tuple
    idempotency: str
    comparison: str
    predecessor: object


@dataclass(frozen=True)
class Classification:
    identity: Issued
    request: ClassificationRequest
    outcome: str
    outputs: tuple
    reason: str


@dataclass(frozen=True)
class Classified:
    decision: q.Anchor
    outputs: tuple


@dataclass(frozen=True)
class Coverage:
    source: s.Ref
    representation: str
    classifications: tuple


@dataclass(frozen=True)
class Predicate:
    kind: str
    applicability: str
    rule: q.Anchor
    sources: tuple
    coverage: tuple
    outcome: str


@dataclass(frozen=True)
class HandlingRequest:
    read: Read
    policy: q.Anchor
    idempotency: str
    comparison: str
    predecessor: object
    coverage: tuple
    predicates: tuple


@dataclass(frozen=True)
class Handling:
    identity: Issued
    request: HandlingRequest
    outcome: str
    reason: str


@dataclass(frozen=True)
class AuthorizationContext:
    workorder: q.Anchor
    agent_run: q.Anchor
    grants: tuple
    policy: q.Anchor
    handling: q.Anchor
    operation_boundary: q.Anchor
    sources: tuple
    bounds: q.Anchor
    capability_port: q.Anchor
    capability_profile: q.Anchor
    lifecycle_inputs: tuple
    approval_inputs: tuple
    credential_inputs: tuple
    idempotency: str
    comparison: str
    predecessor: object


@dataclass(frozen=True)
class AuthorizationRequest:
    read: Read
    payload_digest: str
    context: AuthorizationContext


@dataclass(frozen=True)
class Authorization:
    identity: Issued
    request: AuthorizationRequest
    outcome: str
    reason: str


@dataclass(frozen=True)
class Disclosure:
    owner: str
    read: Read
    policy: q.Anchor
    restrictions: tuple
    outcome: str


@dataclass(frozen=True)
class Selection:
    read: Read
    classifications: object
    handling: object
    authorization: object
    disclosure: object


@dataclass(frozen=True)
class Binding:
    scenario: s.Ref
    payload_digest: str
    classification_digests: tuple
    handling_digest: object
    authorization_digest: object
    missing: tuple
    blocked_by: tuple
    unresolved: bool = field(default=True, init=False)
    source_authenticated: bool = field(default=False, init=False)
    source_current: bool = field(default=False, init=False)
    read_authorized: bool = field(default=False, init=False)
    use_authorized: bool = field(default=False, init=False)
    witness_execution: bool = field(default=False, init=False)
    witness_passed: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)
    unproven: tuple = field(default=UNPROVEN, init=False)


def need(value, code):
    s.need(value, 'scenario-read-' + code)


def _wire(value):
    if is_dataclass(value):
        return {item.name: _wire(getattr(value, item.name)) for item in fields(value)}
    if type(value) is tuple:
        return [_wire(item) for item in value]
    need(value is None or type(value) is str, 'wire-value')
    return value


def _raw(kind, value):
    envelope = dict(profile=PROFILE, kind=kind, content=_wire(value))
    if kind in ('DataClassificationDecision', 'DataHandlingDecision'):
        envelope['request_payload_digest'] = q._digest(c.canonical_json(_wire(value.request)))
    raw = c.canonical_json(envelope)
    need(len(raw) <= 65536, 'frame-budget')
    return raw


def _digest(value):
    need(type(value) is str, 'digest-type')
    s._ref(s.Ref('WitnessScenarioRevision', s.AUTHORITY,
                s.Identity('shape', s.AUTHORITY, 'shape'), 'shape', value))


def _tuple(value, checker, *, maximum=16, nonempty=False):
    need(type(value) is tuple and (1 if nonempty else 0) <= len(value) <= maximum, 'tuple-domain')
    for item in value:
        checker(item)


def _anchors(value, *, nonempty=False):
    _tuple(value, q._anchor, nonempty=nonempty)
    need(len(set(value)) == len(value), 'duplicate-reference')


def _labels(value, *, nonempty=False):
    _tuple(value, s._text, nonempty=nonempty)
    need(len(set(value)) == len(value), 'duplicate-label')


def _issued(value, owner):
    need(type(value) is Issued and value.owner == owner, 'decision-owner')
    s._text(value.identity)
    s._text(value.revision)


def _comparison(comparison, predecessor, owner):
    need(type(comparison) is str and comparison in ('expected_absence', 'expected_current'), 'comparison')
    if comparison == 'expected_absence':
        need(predecessor is None, 'absence-predecessor')
    else:
        q._anchor(predecessor)
        need(predecessor.owner == owner, 'predecessor-owner')


def _read(value):
    need(type(value) is Read, 'read-type')
    s._ref(value.scenario)
    q._request(value.scope)
    need(value.scope.action == 'read' and value.scope.representation == REPRESENTATION, 'ordinary-native-read-only')
    q._anchor(value.source_cut)
    need(value.source_cut.owner == s.AUTHORITY, 'source-cut-owner')
    _digest(value.closure_digest)
    _raw('read', value)


def payload(read):
    _read(read)
    return _raw('read', read)


def closure_digest(native_inputs):
    # Call only after native.compare has checked both complete closures.
    return q._digest(c.canonical_json(dict(root=q._digest(native_inputs['raw']),
        branches=[q._digest(raw) for raw in native_inputs['branch_contents']],
        rows=[q._digest(raw) for raw in native_inputs['row_contents']])))


def _classification(value):
    need(type(value) is Classification, 'classification-type')
    _issued(value.identity, CLASSIFIER)
    r = value.request
    need(type(r) is ClassificationRequest, 'classification-request')
    for anchor in (r.subject, r.source_cut, r.owner, r.classifier_policy, r.registry):
        q._anchor(anchor)
    s._ref(r.source)
    need(r.source_cut.owner == s.AUTHORITY and r.representation == REPRESENTATION, 'classification-source')
    _anchors(r.lineage, nonempty=True)
    need(len(r.lineage) == 4, 'data-lineage')
    _anchors(r.provenance)
    _labels(r.coverage, nonempty=True)
    s._text(r.idempotency)
    _comparison(r.comparison, r.predecessor, CLASSIFIER)
    _tuple(r.evidence, lambda item: need(type(item) is Evidence, 'evidence-type'))
    seen = set()
    for item in r.evidence:
        for anchor in (item.reference, item.issuer, item.subject):
            q._anchor(anchor)
        s._ref(item.source)
        need(item.subject == r.subject and item.source == r.source and item.representation == r.representation,
             'evidence-subject-source-representation')
        identity = (item.reference.owner, item.reference.identity)
        need(identity not in seen, 'duplicate-evidence-identity')
        seen.add(identity)
    need(type(value.outcome) is str and value.outcome in ('classified', 'unresolved'), 'classification-outcome')
    _anchors(value.outputs)
    need(bool(value.outputs) == (value.outcome == 'classified'), 'classification-output-disposition')
    s._text(value.reason)
    return _raw('DataClassificationDecision', value)


def classification_ref(value):
    raw = _classification(value)
    return q.Anchor(CLASSIFIER, value.identity.identity, value.identity.revision, q._digest(raw))


def _coverage(value):
    need(type(value) is Coverage, 'coverage-type')
    s._ref(value.source)
    need(value.representation == REPRESENTATION, 'coverage-representation')
    _tuple(value.classifications, lambda item: need(type(item) is Classified, 'classified-binding'), nonempty=True)
    for item in value.classifications:
        q._anchor(item.decision)
        need(item.decision.owner == CLASSIFIER, 'classification-reference-owner')
        _anchors(item.outputs)
    need(len({(item.decision.owner, item.decision.identity) for item in value.classifications}) == len(value.classifications),
         'duplicate-classification-identity')


def _handling(value):
    need(type(value) is Handling, 'handling-type')
    _issued(value.identity, HANDLER)
    r = value.request
    need(type(r) is HandlingRequest, 'handling-request')
    _read(r.read)
    q._anchor(r.policy)
    s._text(r.idempotency)
    _comparison(r.comparison, r.predecessor, HANDLER)
    _tuple(r.coverage, _coverage, nonempty=True)
    need(len({(item.source, item.representation) for item in r.coverage}) == len(r.coverage), 'duplicate-source-coverage')
    need(any(item.source == r.read.scenario for item in r.coverage), 'read-coverage-missing')
    _tuple(r.predicates, lambda item: need(type(item) is Predicate, 'predicate-type'), maximum=4, nonempty=True)
    need(tuple(item.kind for item in r.predicates) == PREDICATES, 'complete-predicate-sequence')
    for item in r.predicates:
        need(type(item.applicability) is str and item.applicability in ('applicable', 'inapplicable', 'unresolved'), 'predicate-applicability')
        q._anchor(item.rule)
        _anchors(item.sources, nonempty=True)
        _tuple(item.coverage, _coverage, nonempty=True)
        need(item.coverage == r.coverage, 'predicate-complete-classification-coverage')
        need(item.outcome != 'allowed' or all(binding.outputs for coverage in item.coverage for binding in coverage.classifications),
             'allowed-predicate-empty-classification-output')
        need(type(item.outcome) is str and item.outcome in ('allowed', 'denied', 'unresolved'), 'predicate-outcome')
        need(item.applicability != 'unresolved' or item.outcome != 'allowed', 'unknown-predicate-not-allowed')
    need(type(value.outcome) is str and value.outcome in ('allowed', 'denied', 'unresolved'), 'handling-outcome')
    need(value.outcome != 'allowed' or all(item.outcome == 'allowed' for item in r.predicates), 'allowed-handling-predicate-conflict')
    need(value.outcome != 'allowed' or all(binding.outputs for coverage in r.coverage for binding in coverage.classifications),
         'allowed-handling-empty-classification-output')
    s._text(value.reason)
    return _raw('DataHandlingDecision', value)


def handling_ref(value):
    raw = _handling(value)
    return q.Anchor(HANDLER, value.identity.identity, value.identity.revision, q._digest(raw))


def _authorization(value):
    need(type(value) is Authorization, 'authorization-type')
    _issued(value.identity, AUTHORIZER)
    r = value.request
    need(type(r) is AuthorizationRequest, 'authorization-request')
    _read(r.read)
    _digest(r.payload_digest)
    need(r.payload_digest == q._digest(payload(r.read)), 'original-read-payload-digest')
    x = r.context
    need(type(x) is AuthorizationContext, 'authorization-context')
    for anchor in (x.workorder, x.agent_run, x.policy, x.handling, x.operation_boundary, x.bounds, x.capability_port, x.capability_profile):
        q._anchor(anchor)
    need(x.handling.owner == HANDLER, 'authorization-handling-owner')
    _anchors(x.grants, nonempty=True)
    _anchors(x.lifecycle_inputs, nonempty=True)
    _anchors(x.sources, nonempty=True)
    _anchors(x.approval_inputs)
    _anchors(x.credential_inputs)
    s._text(x.idempotency)
    _comparison(x.comparison, x.predecessor, AUTHORIZER)
    need(type(value.outcome) is str and value.outcome in ('authorized', 'denied', 'unresolved'), 'authorization-outcome')
    s._text(value.reason)
    return _raw('OperationAuthorizationDecision', value)


def _disclosure(value):
    need(type(value) is Disclosure and value.owner == s.AUTHORITY, 'disclosure-original-owner')
    _read(value.read)
    q._anchor(value.policy)
    _labels(value.restrictions)
    need(type(value.outcome) is str and value.outcome in ('allowed', 'denied', 'unresolved'), 'disclosure-outcome')
    return _raw('source-disclosure', value)


def _known_anchor_forks(values):
    seen = {}
    def visit(value):
        if type(value) is q.Anchor:
            key = (value.owner, value.identity, value.revision)
            need(key not in seen or seen[key] == value.digest, 'known-source-version-fork')
            seen[key] = value.digest
        elif is_dataclass(value):
            for item in fields(value):
                visit(getattr(value, item.name))
        elif type(value) is tuple:
            for item in value:
                visit(item)
    visit(values)


def bind(*, native_inputs, actual_read, actual_classifications, actual_handling,
         actual_authorization, actual_disclosure, expected):
    """Compare full private declarations, not grant a read or trust a verdict.

    Empty approval/credential lists are merely undeclared inputs; they cannot
    establish inapplicability. Predicate applicability/rule/source and outcomes
    are also claims. Missing expected or actual decisions remain explicit gaps.
    """
    need(type(native_inputs) is dict, 'native-inputs')
    selection = n.compare(**native_inputs)
    need(type(expected) is Selection, 'independent-selection')
    for read in (actual_read, expected.read):
        _read(read)
        need(read.scenario == selection.ref and read.closure_digest == closure_digest(native_inputs), 'complete-native-read-binding')
    need(actual_read == expected.read, 'independent-read-selection')
    missing, digests = [], []
    sides = ((actual_classifications, actual_handling, actual_authorization, actual_disclosure),
             (expected.classifications, expected.handling, expected.authorization, expected.disclosure))
    for side, values in zip(('actual', 'expected'), sides):
        classifications, handling, authorization, disclosure = values
        for name, value, checker in zip(('classifications', 'handling', 'authorization', 'disclosure'), values,
                                       (None, _handling, _authorization, _disclosure)):
            if value is None:
                missing.append(side + '-' + name)
            elif checker:
                checker(value)
        if classifications is not None:
            _tuple(classifications, _classification, nonempty=True)
            refs = tuple(classification_ref(value) for value in classifications)
            need(len({(ref.owner, ref.identity) for ref in refs}) == len(refs), 'duplicate-classification-content')
            for value in classifications:
                need(value.request.source == actual_read.scenario and value.request.source_cut == actual_read.source_cut
                     and value.request.representation == actual_read.scope.representation, 'classification-read-source-binding')
            if side == 'actual':
                digests = [ref.digest for ref in refs]
        if handling is not None:
            need(handling.request.read == actual_read, 'handling-exact-read')
            # This finite profile covers one Scenario representation, and keeps
            # every classification in the independently selected original order.
            need(len(handling.request.coverage) == 1, 'finite-single-source-coverage')
            if classifications is not None:
                mapped = (Coverage(actual_read.scenario, REPRESENTATION,
                           tuple(Classified(classification_ref(value), value.outputs) for value in classifications)),)
                need(handling.request.coverage == mapped, 'complete-classification-content-binding')
                need(handling.outcome != 'allowed' or all(value.outcome == 'classified' for value in classifications),
                     'unresolved-classification-not-allowed')
        if authorization is not None:
            need(authorization.request.read == actual_read, 'authorization-exact-read')
            if handling is not None:
                need(authorization.request.context.handling == handling_ref(handling), 'authorization-complete-handling')
                need(authorization.outcome != 'authorized' or handling.outcome == 'allowed', 'authorized-with-nonallowed-handling')
        if disclosure is not None:
            need(disclosure.read == actual_read, 'disclosure-exact-read')
    for name, actual, selected in zip(('classifications', 'handling', 'authorization', 'disclosure'), *sides):
        if actual is not None and selected is not None:
            need(actual == selected, 'independent-' + name)
    # Compare all known cross-side edges even if the corresponding member on
    # either side is missing. A missing expectation must not hide a known fork.
    known_classes = tuple(side[0] for side in sides if side[0] is not None)
    known_handling = tuple(side[1] for side in sides if side[1] is not None)
    known_authorization = tuple(side[2] for side in sides if side[2] is not None)
    for classifications in known_classes:
        mapped = (Coverage(actual_read.scenario, REPRESENTATION,
                  tuple(Classified(classification_ref(value), value.outputs) for value in classifications)),)
        for handling in known_handling:
            need(handling.request.coverage == mapped, 'cross-side-classification-content-binding')
            need(handling.outcome != 'allowed' or all(value.outcome == 'classified' for value in classifications),
                 'cross-side-unresolved-classification-not-allowed')
    for handling in known_handling:
        for authorization in known_authorization:
            need(authorization.request.context.handling == handling_ref(handling), 'cross-side-complete-handling')
            need(authorization.outcome != 'authorized' or handling.outcome == 'allowed', 'cross-side-nonallowed-handling')
    derived = tuple(classification_ref(value) for group in known_classes for value in group) + tuple(handling_ref(value) for value in known_handling)
    _known_anchor_forks((actual_read, sides, derived))
    blocked = []
    for side, values in zip(('actual', 'expected'), sides):
        classifications, handling, authorization, disclosure = values
        if classifications is not None and any(value.outcome != 'classified' for value in classifications):
            blocked.append(side + '-classification-unresolved')
        for name, value, positive in (('handling', handling, 'allowed'), ('authorization', authorization, 'authorized'),
                                      ('disclosure', disclosure, 'allowed')):
            if value is not None and value.outcome != positive:
                blocked.append(side + '-' + name + '-' + value.outcome)
    return Binding(selection.ref, q._digest(payload(actual_read)), tuple(digests),
                   None if actual_handling is None else handling_ref(actual_handling).digest,
                   None if actual_authorization is None else q._digest(_authorization(actual_authorization)), tuple(missing), tuple(blocked))
