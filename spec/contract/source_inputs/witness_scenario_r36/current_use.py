"""Bind actual-use declarations to original DHD/OAD current verification tasks.

No Scenario current fact exists. These tasks neither authenticate current views
nor establish lawful acquisition, trusted time, original governance or use.
"""
from dataclasses import dataclass, field

import read_binding as r

q, n, s, c = r.q, r.n, r.s, r.c
_, w = n.relations()
PROFILE = 'scenario-original-decision-current-ed25519-jcs-v1'
OWNERS = {'handling': r.HANDLER, 'authorization': r.AUTHORIZER}
DISPOSITIONS = ('current', 'denied', 'unknown', 'revoked', 'expired', 'superseded')


@dataclass(frozen=True)
class Binding:
    role: str
    source_boundary: q.Anchor
    authority_context: q.Anchor
    slot: str
    governance_policy: q.Anchor
    governance_epoch: str
    material_revision: q.Anchor
    material_epoch: str
    public_key: object
    mechanism_artifact: object


@dataclass(frozen=True)
class Response:
    binding: Binding
    fact: q.Anchor
    source_cut: q.Anchor
    read_payload_digest: str
    use: w.Use
    disposition: str
    restrictions: tuple


@dataclass(frozen=True)
class Task:
    role: str
    fact: q.Anchor
    verification: q.VerificationTask


@dataclass(frozen=True)
class Plan:
    read: r.Binding
    window: w.Relation
    tasks: tuple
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
    unproven: tuple = field(default=(
        'independent_original_owner_governance_and_context_slot_continuity',
        'original_material_and_governance_current_nonrevocation',
        'approved_mechanism_and_actual_signature_verification',
        'lawful_current_read_and_actual_use_boundary',
        'governed_time_authenticity_and_freshness',
        'all_other_original_current_policy_grant_environment_and_predicate_inputs'), init=False)


def need(value, code):
    s.need(value, 'scenario-current-use-' + code)


def _binding(value, role):
    need(type(value) is Binding and type(value.role) is str and value.role == role, 'binding-role')
    owner = OWNERS[role]
    for anchor in (value.source_boundary, value.authority_context, value.governance_policy, value.material_revision):
        q._anchor(anchor)
    need(value.source_boundary.owner == owner and value.authority_context.owner == owner, 'original-owner-context')
    for text in (value.slot, value.governance_epoch, value.material_epoch):
        s._text(text)
    if value.public_key is not None:
        need(type(value.public_key) is bytes and len(value.public_key) == 32, 'public-key')
    if value.mechanism_artifact is not None:
        q._anchor(value.mechanism_artifact)


def _binding_wire(value):
    # Never serialize executable code, path discovery or response-selected keys.
    return dict(role=value.role, source_boundary=q._anchor_wire(value.source_boundary),
                authority_context=q._anchor_wire(value.authority_context), slot=value.slot,
                governance_policy=q._anchor_wire(value.governance_policy), governance_epoch=value.governance_epoch,
                material_revision=q._anchor_wire(value.material_revision), material_epoch=value.material_epoch,
                public_key_digest=None if value.public_key is None else q._digest(value.public_key),
                mechanism_artifact=None if value.mechanism_artifact is None else q._anchor_wire(value.mechanism_artifact))


def _map(value, *, complete=False):
    need(type(value) is dict and len(value) <= 2 and all(type(key) is str for key in value) and set(value) <= set(OWNERS), 'role-map')
    need(not complete or set(value) == set(OWNERS), 'required-role-map')


def _facts(read_inputs, role):
    # Only whole-body references from validated actual/expected declarations can
    # choose the subject. A response never supplies its own expected fact.
    values = (read_inputs['actual_' + role], getattr(read_inputs['expected'], role))
    result = []
    for value in values:
        if value is None:
            continue
        if role == 'handling':
            reference = r.handling_ref(value)
        else:
            reference = q.Anchor(r.AUTHORIZER, value.identity.identity, value.identity.revision,
                                 q._digest(r._authorization(value)))
        if reference not in result:
            result.append(reference)
    need(len(result) <= 1, 'independent-whole-decision')
    return result[0] if result else None


def prepare(*, read_inputs, expected_use, actual_use, time_claim,
            expected_bindings, expected_cuts, responses, signatures):
    """Re-evaluate complete declarations before preparing two bounded tasks.

    Context and slot must come from independent original governance. Their exact
    equality is not authority assignment, continuity, currentness or authenticity.
    DHD/OAD current views retain their original semantics; no Scenario head or
    universal current service is introduced. Other current inputs remain open.
    """
    required_read = {'native_inputs', 'actual_read', 'actual_classifications', 'actual_handling',
                     'actual_authorization', 'actual_disclosure', 'expected'}
    need(type(read_inputs) is dict and len(read_inputs) == 7 and set(read_inputs) == required_read, 'read-inputs')
    read = r.bind(**read_inputs)
    native_inputs = read_inputs['native_inputs']
    window = n.assess(**native_inputs, expected_use=expected_use, actual_use=actual_use, time_claim=time_claim)
    scope = read_inputs['actual_read'].scope
    need(actual_use.consumer == scope.consumer and actual_use.occurrence == scope.occurrence, 'actual-read-use-consumer-occurrence')
    for value, complete in ((expected_bindings, True), (expected_cuts, True), (responses, False), (signatures, False)):
        _map(value, complete=complete)
    missing = list(read.missing)
    blocked = list(read.blocked_by)
    if window.new_use_window_block:
        blocked.append('new-use-' + window.window_relation)
    tasks = []
    facts = {role: _facts(read_inputs, role) for role in OWNERS}
    for role in OWNERS:
        owner = OWNERS[role]
        binding = expected_bindings[role]
        _binding(binding, role)
        fact = facts[role]
        if fact is None:
            missing.append(role + '-independent-whole-decision')
        cut = expected_cuts[role]
        if cut is not None:
            q._anchor(cut)
            need(cut.owner == owner, 'cut-original-owner')
        response = responses.get(role)
        signature = signatures.get(role)
        if signature is not None:
            need(type(signature) is bytes and len(signature) == 64, 'signature-shape')
        if response is None:
            missing.append(role + '-response')
        else:
            need(type(response) is Response, 'response-type')
            _binding(response.binding, role)
            need(response.binding == binding, 'independent-governance-binding')
            q._anchor(response.fact)
            need(response.fact.owner == owner and (fact is None or response.fact == fact), 'exact-original-decision')
            q._anchor(response.source_cut)
            need(response.source_cut.owner == owner and (cut is None or response.source_cut == cut), 'independent-current-cut')
            r._digest(response.read_payload_digest)
            need(response.read_payload_digest == read.payload_digest, 'current-read-payload')
            w._use(response.use)
            need(response.use == actual_use, 'current-actual-use')
            need(type(response.disposition) is str and response.disposition in DISPOSITIONS, 'current-disposition')
            r._labels(response.restrictions)
            if response.disposition != 'current':
                blocked.append(role + '-' + response.disposition)
        absent = tuple(name for name, value in (('independent-cut', cut), ('public-key', binding.public_key),
                         ('mechanism-artifact', binding.mechanism_artifact), ('signature', signature)) if value is None)
        missing.extend(role + '-' + name for name in absent)
        if fact is not None and response is not None and not absent:
            message = c.canonical_json(dict(profile=PROFILE, binding=_binding_wire(binding),
                fact=q._anchor_wire(fact), source_cut=q._anchor_wire(response.source_cut),
                read_payload_digest=read.payload_digest, use=r._wire(actual_use),
                time_tick=None if time_claim is None else time_claim.tick,
                disposition=response.disposition, restrictions=list(response.restrictions)))
            need(len(message) <= 65536, 'current-message-budget')
            tasks.append(Task(role, fact, q.VerificationTask(binding.mechanism_artifact, 'Ed25519', binding.public_key, message, signature)))
    # Derived whole-body refs are known even without a response or complete
    # task. Include every actual and selected declaration so a missing partner
    # cannot hide a governance/source fork across these input families.
    derived = tuple(fact for fact in facts.values() if fact is not None)
    for group in (read_inputs['actual_classifications'], read_inputs['expected'].classifications):
        if group is not None:
            derived += tuple(r.classification_ref(value) for value in group)
    known_read = tuple(read_inputs[name] for name in ('actual_read', 'actual_classifications',
                       'actual_handling', 'actual_authorization', 'actual_disclosure', 'expected'))
    r._known_anchor_forks((tuple(expected_bindings.values()), tuple(expected_cuts.values()),
                           tuple(responses.values()), tuple(tasks), known_read, derived))
    return Plan(read, window, tuple(tasks), tuple(missing), tuple(blocked))
