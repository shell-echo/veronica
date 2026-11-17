"""Finite source-verification payloads; no cryptography, trust root or source read.

The caller must obtain expected bindings independently and lawfully. All incoming
values, including those expected bindings, remain claims to this content adapter.
It emits a verification TASK, never a verification result or permission.
"""
from dataclasses import dataclass, field
import hashlib
import re

import native as n

s, _ = n.relations()
PROFILE = 'scenario-source-ed25519-jcs-v1'
PENDING = ('independent_governance_provisioning_and_current_nonrevocation',
           'approved_mechanism_and_actual_signature_verification',
           'original_source_cut_completeness_and_actual_boundary',
           'reader_identity_lineage_and_ordinary_handling_final_oad_disclosure',
           'original_inputs_currentness_and_actual_semantic_use')


@dataclass(frozen=True)
class Anchor:
    owner: str
    identity: str
    revision: str
    digest: str


@dataclass(frozen=True)
class Binding:
    profile: str
    scenario_key: s.AuthorityKey
    source_boundary: Anchor
    trust_policy: Anchor
    governance_epoch: str
    material_revision: Anchor
    material_epoch: str
    public_key: object  # exact 32-byte Ed25519 public material or unknown None
    mechanism_artifact: object  # independently selected exact Anchor or unknown None


@dataclass(frozen=True)
class Request:
    actor: Anchor
    lineage: tuple  # ordered business/client/tenant/principal declarations
    query: str
    consumer: str
    occurrence: str
    action: str
    purpose: str
    representation: str
    destination: str
    environment: Anchor


@dataclass(frozen=True)
class Response:
    binding: Binding
    request: Request
    scenario: s.Ref
    source_cut: Anchor
    restrictions: tuple
    gaps: tuple


@dataclass(frozen=True)
class VerificationTask:
    mechanism_artifact: Anchor
    algorithm: str
    public_key: bytes
    message: bytes
    signature: bytes


@dataclass(frozen=True)
class Plan:
    selection: s.Comparison
    message: bytes
    task: object
    missing: tuple
    unresolved: bool = field(default=True, init=False)
    source_authenticated: bool = field(default=False, init=False)
    source_current: bool = field(default=False, init=False)
    read_authorized: bool = field(default=False, init=False)
    use_authorized: bool = field(default=False, init=False)
    witness_execution: bool = field(default=False, init=False)
    witness_passed: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)
    unproven: tuple = field(default=PENDING, init=False)


def _digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _anchor(value):
    s.need(type(value) is Anchor, 'source-anchor-type')
    for text in (value.owner, value.identity, value.revision):
        s._text(text)
    s.need(type(value.digest) is str and re.fullmatch(r'sha256:[0-9a-f]{64}', value.digest) is not None,
           'source-anchor-digest')


def _anchor_wire(value):
    return {key: getattr(value, key) for key in ('owner', 'identity', 'revision', 'digest')}


def _key_wire(value):
    return dict(authority=value.authority, identity={key: getattr(value.identity, key)
                for key in ('space', 'namespace_owner', 'local_identity')})


def _ref_wire(value):
    return dict(type=value.type, issuer=value.issuer,
                identity={key: getattr(value.identity, key) for key in ('space', 'namespace_owner', 'local_identity')},
                revision=value.revision, digest=value.digest)


def _binding(value):
    s.need(type(value) is Binding and type(value.profile) is str and value.profile == PROFILE, 'source-profile')
    s._key(value.scenario_key)
    for anchor in (value.source_boundary, value.trust_policy, value.material_revision):
        _anchor(anchor)
    s.need(value.source_boundary.owner == s.AUTHORITY, 'source-original-owner')
    for epoch in (value.governance_epoch, value.material_epoch):
        s._text(epoch)
    if value.public_key is not None:
        s.need(type(value.public_key) is bytes and len(value.public_key) == 32, 'source-public-material')
    if value.mechanism_artifact is not None:
        _anchor(value.mechanism_artifact)


def _binding_wire(value):
    return dict(profile=value.profile, scenario_key=_key_wire(value.scenario_key),
                source_boundary=_anchor_wire(value.source_boundary), trust_policy=_anchor_wire(value.trust_policy),
                governance_epoch=value.governance_epoch, material_revision=_anchor_wire(value.material_revision),
                material_epoch=value.material_epoch,
                public_key_digest=None if value.public_key is None else _digest(value.public_key),
                mechanism_artifact=None if value.mechanism_artifact is None else _anchor_wire(value.mechanism_artifact))


def _request(value):
    s.need(type(value) is Request, 'source-request-type')
    _anchor(value.actor)
    s.need(type(value.lineage) is tuple and len(value.lineage) == 4, 'source-lineage-shape')
    for anchor in value.lineage:
        _anchor(anchor)
    _anchor(value.environment)
    for text in (value.query, value.consumer, value.occurrence, value.action, value.purpose,
                 value.representation, value.destination):
        s._text(text)


def _request_wire(value):
    return dict(actor=_anchor_wire(value.actor), lineage=[_anchor_wire(anchor) for anchor in value.lineage],
                environment=_anchor_wire(value.environment), **{key: getattr(value, key)
                for key in ('query', 'consumer', 'occurrence', 'action', 'purpose', 'representation', 'destination')})


def _labels(value):
    s.need(type(value) is tuple and len(value) <= 16, 'source-label-budget')
    for text in value:
        s._text(text)
    s.need(len(set(value)) == len(value), 'source-duplicate-label')


def prepare(*, native_inputs, expected_binding, actual_binding, expected_request, actual_request,
            expected_cut, response, signature):
    """Check complete native inputs and independently selected source bindings.

    native_inputs uses native.compare's exact named arguments. No callback, code
    path, signer-selected key discovery, network fetch or verified flag is accepted.
    expected_cut may be unknown; known disagreement still rejects before missing
    material/signature can hide it. Cuts do not create Scenario own-current facts.
    """
    s.need(type(native_inputs) is dict, 'native-inputs-type')
    selection = n.compare(**native_inputs)
    for binding in (expected_binding, actual_binding):
        _binding(binding)
        s.need(binding.scenario_key == native_inputs['expected_key'], 'source-scenario-key')
    s.need(actual_binding == expected_binding, 'independent-source-binding')
    for request in (expected_request, actual_request):
        _request(request)
    s.need(actual_request == expected_request, 'independent-source-request')
    if expected_cut is not None:
        _anchor(expected_cut)
        s.need(expected_cut.owner == s.AUTHORITY, 'expected-cut-original-owner')
    s.need(type(response) is Response, 'source-response-type')
    _binding(response.binding)
    _request(response.request)
    s._ref(response.scenario)
    _anchor(response.source_cut)
    _labels(response.restrictions)
    _labels(response.gaps)
    s.need(response.binding == expected_binding and response.request == expected_request,
           'source-response-context')
    s.need(response.scenario == selection.ref, 'source-response-exact-scenario')
    s.need(response.source_cut.owner == s.AUTHORITY, 'source-cut-original-owner')
    s.need(expected_cut is None or response.source_cut == expected_cut, 'independent-source-cut')
    if signature is not None:
        s.need(type(signature) is bytes and len(signature) == 64, 'source-signature-shape')
    # Only local, already validated native bytes participate. Ordered member
    # Digests bind the whole closure as well as its root's own member commitments.
    message_value = dict(profile=PROFILE, binding=_binding_wire(expected_binding),
                         request=_request_wire(expected_request), scenario=_ref_wire(selection.ref),
                         source_cut=_anchor_wire(response.source_cut), restrictions=list(response.restrictions),
                         gaps=list(response.gaps), native=dict(root=selection.ref.digest,
                         branches=[_digest(raw) for raw in native_inputs['branch_contents']],
                         rows=[_digest(raw) for raw in native_inputs['row_contents']]))
    message = n.n.c.canonical_json(message_value)
    s.need(len(message) <= 65536, 'source-message-budget')
    missing = tuple(name for name, value in (('independent-source-cut', expected_cut),
                    ('public-key', expected_binding.public_key), ('mechanism-artifact', expected_binding.mechanism_artifact),
                    ('signature', signature)) if value is None)
    task = None
    if not missing:
        task = VerificationTask(expected_binding.mechanism_artifact, 'Ed25519', expected_binding.public_key, message, signature)
    return Plan(selection, message, task, missing)
