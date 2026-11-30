"""Compare selected inputs for one ContractArtifactGate fixture."""

from dataclasses import asdict, dataclass
import json

from evidence_trust_r36.model import Ref, Result, _ref, _window

from .member_references import compare_member_references
from .subject import BRANCH, BlueprintSelection, _valid_selection, digest_bytes


GATE = 'ContractArtifactGate'
DEFINITION_OWNER = 'BP05 Gate Definition Authority'
APPLICABILITY_OWNER = 'BP05 Gate Applicability Authority'
AREAS = (
    'accepted-blueprint-adr', 'owner-traceability', 'machine-encoding',
    'positive-conformance', 'negative-conformance', 'surface-compatibility',
)


@dataclass(frozen=True)
class Obligation:
    area: str
    predicate: Ref
    evidence_rule: Ref


@dataclass(frozen=True)
class Definition:
    reference: Ref
    gate: str
    branch: str
    blueprint: BlueprintSelection
    contract: Ref
    predecessors: tuple
    obligations: tuple
    evaluator: Ref
    fixture: Ref
    policy: Ref
    profile: Ref
    applicability_rules: Ref
    validity: Ref
    revocation: Ref
    timeout_unknown: Ref
    result_issuer: Ref


@dataclass(frozen=True)
class Applicability:
    reference: Ref
    definition: Ref
    subject: Ref
    rules: Ref
    observed_at: int
    expires_at: int
    outcome: str


def content_digest(record):
    """Compute the separate fixture Digest for a definition or applicability record."""
    profile = ('r36-contract-artifact-definition-fixture-v1' if type(record) is Definition
               else 'r36-contract-artifact-applicability-fixture-v1')
    content = asdict(record)
    del content['reference']['digest']
    raw = json.dumps({'profile': profile, 'content': content}, sort_keys=True, separators=(',', ':')).encode('ascii')
    return digest_bytes(raw)


def _definition(value):
    return (type(value) is Definition and _ref(value.reference) and value.reference.owner == DEFINITION_OWNER
            and type(value.gate) is str and type(value.branch) is str and _valid_selection(value.blueprint)
            and type(value.predecessors) is tuple and all(_ref(ref) for ref in value.predecessors)
            and type(value.obligations) is tuple and len(value.obligations) <= len(AREAS)
            and all(type(item) is Obligation and type(item.area) is str and _ref(item.predicate)
                    and _ref(item.evidence_rule) for item in value.obligations)
            and all(_ref(ref) for ref in (value.contract, value.evaluator, value.fixture, value.policy, value.profile,
                                         value.applicability_rules, value.validity, value.revocation,
                                         value.timeout_unknown, value.result_issuer)))


def _applicability(value):
    return (type(value) is Applicability and _ref(value.reference) and value.reference.owner == APPLICABILITY_OWNER
            and all(_ref(ref) for ref in (value.definition, value.subject, value.rules))
            and _window(value.observed_at, value.expires_at) and value.expires_at < 2**63
            and type(value.outcome) is str and value.outcome in ('required', 'not-applicable', 'unresolved'))


def compare_inputs(selected_definition, definition, selected_applicability, applicability,
                   selected_contract, contract, payloads, *, now, root):
    """Compare only the selected upstream inputs for the fixture gate."""
    if not _definition(selected_definition) or not _definition(definition):
        return Result('unresolved', 'artifact-gate-definition-input')
    if not _applicability(selected_applicability) or not _applicability(applicability):
        return Result('unresolved', 'artifact-gate-applicability-input')
    if selected_definition != definition or selected_applicability != applicability:
        return Result('unresolved', 'artifact-gate-input-selection')
    if (definition.reference.digest != content_digest(definition)
            or applicability.reference.digest != content_digest(applicability)):
        return Result('unresolved', 'artifact-gate-input-integrity')
    if (definition.gate != GATE or definition.branch != BRANCH or definition.predecessors
            or tuple(item.area for item in definition.obligations) != AREAS):
        return Result('unresolved', 'artifact-gate-catalog')

    checked = compare_member_references(selected_contract, contract, payloads, root=root)
    if checked.state != 'revalidated':
        return Result('unresolved', checked.reason)
    contract_checkpoint = Ref(contract.owner, contract.identity, contract.revision, checked.checkpoint)
    if definition.blueprint != contract.blueprint or definition.contract != contract_checkpoint:
        return Result('unresolved', 'artifact-gate-contract-binding')
    if (applicability.definition, applicability.subject, applicability.rules) != (
            definition.reference, contract_checkpoint, definition.applicability_rules):
        return Result('unresolved', 'artifact-gate-applicability-binding')
    if type(now) is not int or now != applicability.observed_at or applicability.outcome != 'required':
        return Result('unresolved', 'artifact-gate-applicability-unresolved')
    return Result('revalidated', 'contract-artifact-gate-inputs-fixture-only')
