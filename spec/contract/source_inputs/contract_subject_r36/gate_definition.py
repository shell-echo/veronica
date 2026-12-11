"""Compare one definition against the r36 Gate catalog and selected Contract inputs."""

from dataclasses import asdict, dataclass
import json

from evidence_trust_r36.model import Ref, Result, _ref, _token

from .gate_inputs import AREAS, DEFINITION_OWNER
from .member_references import compare_member_references
from .subject import OWNER, BlueprintSelection, _valid_selection, digest_bytes


@dataclass(frozen=True)
class Predecessor:
    gate: str
    branch: str
    subject_binding: str
    condition: str = 'required'


@dataclass(frozen=True)
class Obligation:
    identity: str
    area: str
    predicate: Ref
    evidence_rule: Ref
    exclusion: str = 'none'


@dataclass(frozen=True)
class Rules:
    obligations: tuple[Obligation, ...]
    evaluator: Ref
    fixture: Ref
    policy: Ref
    profile: Ref
    evidence: Ref
    applicability: Ref
    validity: Ref
    revocation: Ref
    timeout_unknown: Ref
    result_issuer: Ref
    timeout_outcome: str
    unknown_outcome: str


@dataclass(frozen=True)
class SelectedRules:
    gate: str
    contract: Ref
    rules: Rules


@dataclass(frozen=True)
class Definition:
    reference: Ref
    gate: str
    branch: str
    blueprint: BlueprintSelection
    contract: Ref
    predecessors: tuple[Predecessor, ...]
    rules: Rules


_CONTRACT = Predecessor('ContractArtifactGate', 'ContractRevision', 'contract')
_LOCK = Predecessor('ApplicationDependencyLockGate', 'ApplicationDependencyLockRevision', 'dependency-lock')
_BASELINE = Predecessor('ApplicationBaselineGate', 'ApplicationBaselineRevision', 'baseline')
_INTEGRATION = Predecessor('PlatformIntegrationGate', 'PlatformIntegrationRevision', 'integration')
_EXTENSIONS = Predecessor('ExtensionFreezeGate', 'ExtensionQualificationSubjectRevision', 'extension-qualification')
_FREEZE_INPUTS = (
    _CONTRACT, _LOCK, _BASELINE, _INTEGRATION, _EXTENSIONS,
    Predecessor('ReliabilityGate', 'KernelBaselineRevision', 'same-kernel'),
    Predecessor('SecurityGate', 'KernelBaselineRevision', 'same-kernel'),
    Predecessor('CompatibilityEvolutionGate', 'KernelBaselineRevision', 'same-kernel'),
)

# The areas name the bounded fixture's obligation groups. Each group can have several
# independently selected predicates. The catalog rules come from member11 and member12.
_CATALOG = {
    'ContractArtifactGate': ('ContractRevision', (), AREAS),
    'ApplicationDependencyLockGate': (
        'ApplicationDependencyLockRevision', (_CONTRACT,),
        ('source', 'license', 'supply-chain', 'security', 'upgrade-exit'),
    ),
    'ApplicationBaselineGate': (
        'ApplicationBaselineRevision', (_CONTRACT, _LOCK),
        ('components', 'resources-errors-cleanup', 'dependency-consumption'),
    ),
    'PlatformIntegrationGate': (
        'PlatformIntegrationRevision',
        (Predecessor('ContractArtifactGate', 'ContractRevision', 'baseline.contract'),
         Predecessor('ApplicationDependencyLockGate', 'ApplicationDependencyLockRevision', 'baseline.dependency-lock'),
         _BASELINE),
        ('kernel-witness', 'cross-owner-composition'),
    ),
    'ExtensionFreezeGate': (
        'ExtensionQualificationSubjectRevision',
        (Predecessor('ApplicationBaselineGate', 'ApplicationBaselineRevision', 'test.baseline', 'test-depends-on-input'),
         Predecessor('PlatformIntegrationGate', 'PlatformIntegrationRevision', 'test.integration',
                     'test-depends-on-input')),
        ('target-declaration', 'qualified-pairs', 'target-witness'),
    ),
    'ReliabilityGate': (
        'KernelBaselineRevision', (_INTEGRATION,),
        ('reliability-profile', 'recovery-operability', 'repeated-failure', 'resource-cleanup'),
    ),
    'SecurityGate': (
        'KernelBaselineRevision', (_INTEGRATION,),
        ('security-data-authorization', 'cross-lineage-content-credential'),
    ),
    'CompatibilityEvolutionGate': (
        'KernelBaselineRevision', (_INTEGRATION,),
        ('identity-encoding', 'negative-evolution', 'support-rollback', 'predecessor-migration'),
    ),
    'KernelFreezeGate': (
        'KernelBaselineRevision', _FREEZE_INPUTS, ('target-support-upgrade', 'evidence-closure'),
    ),
    'ModuleAdmissionGate': (
        'ModulePackageRevision', (),
        ('frozen-kernel-contract', 'target-compatibility', 'source-license-security-isolation', 'upgrade', 'admitted-tests'),
    ),
    'DeploymentQualificationGate': (
        'DeploymentRevision',
        (Predecessor('ModuleAdmissionGate', 'ModulePackageRevision', 'formal-activation.module',
                     'each-applicable-module'),),
        ('frozen-kernel', 'formal-activation', 'environment-operations', 'capacity-failure-backup-rollback'),
    ),
    'EvaluationGate': (
        'EvaluationSubjectRevision',
        (Predecessor('DeploymentQualificationGate', 'DeploymentRevision', 'deployment'),),
        ('activation-profile', 'quality-correctness', 'latency-cost', 'intervention-operability'),
    ),
    'ProductionReadinessGate': (
        'DeploymentRevision',
        (Predecessor('DeploymentQualificationGate', 'DeploymentRevision', 'same-deployment'),
         Predecessor('EvaluationGate', 'EvaluationSubjectRevision', 'evaluation-for-deployment')),
        ('evaluation-satisfied', 'formal-activation', 'reliability-security', 'operations', 'rollback-recovery'),
    ),
}


def definition_digest(definition):
    content = asdict(definition)
    del content['reference']['digest']
    raw = json.dumps({'profile': 'r36-gate-definition-catalog-fixture-v1', 'content': content},
                     sort_keys=True, separators=(',', ':')).encode('ascii')
    return digest_bytes(raw)


def _rules(value):
    if (type(value) is not Rules or type(value.obligations) is not tuple or not value.obligations
            or not all(_ref(reference) for reference in (
                value.evaluator, value.fixture, value.policy, value.profile, value.evidence, value.applicability,
                value.validity, value.revocation, value.timeout_unknown, value.result_issuer))
            or type(value.timeout_outcome) is not str or type(value.unknown_outcome) is not str):
        return False
    return all(type(row) is Obligation and _token(row.identity) and _token(row.area)
               and _ref(row.predicate) and _ref(row.evidence_rule) and type(row.exclusion) is str
               for row in value.obligations)


def _definition(value):
    return (type(value) is Definition and _ref(value.reference) and value.reference.owner == DEFINITION_OWNER
            and type(value.gate) is str and type(value.branch) is str and _valid_selection(value.blueprint)
            and _ref(value.contract) and value.contract.owner == OWNER and type(value.predecessors) is tuple
            and all(type(row) is Predecessor and all(type(field) is str for field in (
                row.gate, row.branch, row.subject_binding, row.condition)) for row in value.predecessors)
            and _rules(value.rules))


def compare_definition(selected_definition, definition, selected_rules, expected_contract, contract, payloads, *, root):
    """Check typed definition inputs without evaluating applicability or issuing a result."""
    if not _definition(selected_definition) or not _definition(definition):
        return Result('unresolved', 'gate-definition-input')
    if selected_definition != definition or definition.reference.digest != definition_digest(definition):
        return Result('unresolved', 'gate-definition-selection')
    catalog_row = _CATALOG.get(definition.gate)
    if catalog_row is None:
        return Result('unresolved', 'gate-definition-catalog')
    branch, predecessors, areas = catalog_row
    if (definition.branch, definition.predecessors) != (branch, predecessors):
        return Result('unresolved', 'gate-definition-catalog')
    if (type(selected_rules) is not SelectedRules or type(selected_rules.gate) is not str
            or not _ref(selected_rules.contract) or not _rules(selected_rules.rules)
            or (selected_rules.gate, selected_rules.contract, selected_rules.rules) != (
                definition.gate, definition.contract, definition.rules)):
        return Result('unresolved', 'gate-definition-rules-selection')
    obligations = definition.rules.obligations
    if ({row.area for row in obligations} != set(areas)
            or len({row.identity for row in obligations}) != len(obligations)):
        return Result('unresolved', 'gate-definition-obligations')
    for row in obligations:
        migration = definition.gate == 'CompatibilityEvolutionGate' and row.area == 'predecessor-migration'
        if row.exclusion != ('first-baseline' if migration else 'none'):
            return Result('unresolved', 'gate-definition-obligation-exclusion')
    if (definition.rules.timeout_outcome, definition.rules.unknown_outcome) != ('unresolved', 'unresolved'):
        return Result('unresolved', 'gate-definition-unknown-policy')

    checked = compare_member_references(expected_contract, contract, payloads, root=root)
    if checked.state != 'revalidated':
        return Result('unresolved', checked.reason)
    checkpoint = Ref(contract.owner, contract.identity, contract.revision, checked.checkpoint)
    if definition.blueprint != contract.blueprint or definition.contract != checkpoint:
        return Result('unresolved', 'gate-definition-contract-binding')
    return Result('revalidated', 'gate-definition-catalog-fixture-only')
