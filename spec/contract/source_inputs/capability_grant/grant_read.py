"""Unissued exact-reference/read binding; never authenticates or issues a Grant."""
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import importlib.util
from pathlib import Path
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
# Fixed local module, independent of another component's `run` in sys.modules.
_spec = importlib.util.spec_from_file_location('_capability_grant_launcher', ROOT / 'run.py')
launcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launcher)
_b = launcher.binding()
common = launcher.load_checked('_capability_grant_json', launcher.REPO / 'spec/contract/candidates/identity_v1/validate.py', _b['codec_sha256'])
Rejection = common.Rejection
_content_spec = importlib.util.spec_from_file_location('_capability_grant_content', ROOT / 'grant_content.py')
native = importlib.util.module_from_spec(_content_spec)
_content_spec.loader.exec_module(native)
_value_spec = importlib.util.spec_from_file_location('_capability_grant_values', ROOT / 'grant_values.py')
values = importlib.util.module_from_spec(_value_spec)
_value_spec.loader.exec_module(values)
_proposal_spec = importlib.util.spec_from_file_location('_capability_grant_proposal', ROOT / 'grant_proposal.py')
proposals = importlib.util.module_from_spec(_proposal_spec)
_proposal_spec.loader.exec_module(proposals)
_parent_spec = importlib.util.spec_from_file_location('_capability_parent_read', ROOT / 'parent_read.py')
parent_reader = importlib.util.module_from_spec(_parent_spec)
_parent_spec.loader.exec_module(parent_reader)
_parent_content_spec = importlib.util.spec_from_file_location('_capability_parent_content', ROOT / 'parent_content.py')
parent_native = importlib.util.module_from_spec(_parent_content_spec)
_parent_content_spec.loader.exec_module(parent_native)
_authorization_spec = importlib.util.spec_from_file_location('_capability_spawn_authorization_read', ROOT / 'spawn_authorization_read.py')
spawn_authorization_reader = importlib.util.module_from_spec(_authorization_spec)
_authorization_spec.loader.exec_module(spawn_authorization_reader)
_authorization_content_spec = importlib.util.spec_from_file_location('_capability_spawn_authorization_content', ROOT / 'spawn_authorization_content.py')
spawn_authorization_native = importlib.util.module_from_spec(_authorization_content_spec)
_authorization_content_spec.loader.exec_module(spawn_authorization_native)
_commercial_spec = importlib.util.spec_from_file_location('_capability_commercial_grant', ROOT / 'commercial_grant.py')
commercial = importlib.util.module_from_spec(_commercial_spec)
_commercial_spec.loader.exec_module(commercial)
_projection_read_spec = importlib.util.spec_from_file_location('_capability_commercial_projection_read', ROOT / 'commercial_projection_read.py')
projection_reader = importlib.util.module_from_spec(_projection_read_spec)
_projection_read_spec.loader.exec_module(projection_reader)
_handling_spec = importlib.util.spec_from_file_location('_capability_projection_handling', ROOT / 'projection_handling.py')
handling = importlib.util.module_from_spec(_handling_spec)
_handling_spec.loader.exec_module(handling)
_read_authorization_spec = importlib.util.spec_from_file_location('_capability_projection_read_authorization', ROOT / 'projection_read_authorization.py')
read_authorization = importlib.util.module_from_spec(_read_authorization_spec)
_read_authorization_spec.loader.exec_module(read_authorization)
KINDS = ('GrantRef', 'GrantReadQuery', 'GrantReadCandidate', 'GrantContent',
         'TimeWindow', 'UseLimit', 'GrantValueExpectation', 'ExecutionCreationProposal', 'SpawnProposalBasis', 'ParentReadQuery', 'ParentReadCandidate', 'ParentRunContent', 'SpawnAuthorizationReadQuery', 'SpawnAuthorizationReadCandidate', 'SpawnAuthorizationRequest', 'SpawnAuthorizationContent', 'SpawnAuthorizationExpectation', *commercial.KINDS, *projection_reader.KINDS, *handling.KINDS, *read_authorization.KINDS)
GRANT_FOR = {'WorkOrder': 'WorkOrderCapabilityGrant', 'AgentRun': 'AgentRunCapabilityGrant'}


def need(condition, code):
    if not condition:
        raise Rejection('grant-source-interface', code)


def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def identity_key(identity):
    return tuple(identity[k] for k in ('space', 'namespace_owner', 'local_identity'))


def _strings(value, *, identity_tokens=True):
    if type(value) is str:
        need(value == unicodedata.normalize('NFC', value), 'noncanonical-unicode')
    elif type(value) is dict:
        if identity_tokens and set(value) in ({'space', 'namespace_owner', 'local_identity'},
                          {'space', 'namespace_owner', 'local_identity', 'revision'}):
            need(all(type(v) is str and v not in ('*', 'latest', 'current') and v == v.strip()
                     for v in value.values()), 'implicit-identity')
        for k, v in value.items():
            _strings(k, identity_tokens=identity_tokens)
            _strings(v, identity_tokens=identity_tokens)
    elif type(value) is list:
        for v in value:
            _strings(v, identity_tokens=identity_tokens)


@lru_cache(maxsize=1)
def _validators():
    # Cache owned immutable schema only; requests/reads/heads never enter this cache.
    schemas = [common.parse_json(launcher.checked(ROOT / name)) for name in
               ('protocol.schema.json', 'commercial_projection_read.schema.json')]
    registry = common.Registry(retrieve=common.no_retrieve)
    for schema in schemas:
        common.Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema['$id'], common.Resource.from_contents(schema))
    return {kind: common.Draft202012Validator(
                {'$ref': (schemas[1] if kind in (*projection_reader.KINDS, *handling.KINDS, *read_authorization.KINDS) else schemas[0])['$id'] + '#/$defs/' + kind}, registry=registry)
            for kind in KINDS}


def _grant_ref(value):
    need(value['type'] == value['identity']['space'], 'grant-reference-kind')


def _chain(key, bindings):
    """Check declared slots/order only, never infer actual parentage or existence."""
    targets = set()
    grants = set()
    for binding in bindings:
        target, grant = binding['target'], binding['grant']
        _grant_ref(grant)
        need(grant['type'] == GRANT_FOR[target['space']], 'grant-slot-kind')
        if target['space'] == 'WorkOrder':
            need(target == key['workorder'], 'grant-workorder-key')
        target_key, grant_key = identity_key(target), identity_key(grant['identity'])
        need(target_key not in targets, 'duplicate-target-slot')
        need(grant_key not in grants, 'reused-grant-identity')
        targets.add(target_key)
        grants.add(grant_key)
    if bindings[-1]['target']['space'] == 'WorkOrder':
        need(len(bindings) == 1, 'workorder-ancestor-list')
    else:
        need(len(bindings) >= 2 and bindings[0]['target'] == key['workorder'], 'run-workorder-ancestor')
        need(all(x['target']['space'] == 'AgentRun' for x in bindings[1:]), 'ancestor-kind-order')


def _unique_ordered(values, code):
    encoded = [common.canonical_json(x) for x in values]
    need(encoded == sorted(encoded) and len(encoded) == len(set(encoded)), code)


def _candidate(value):
    observations = value['observations']
    _chain(value['key'], [x['binding'] for x in observations])
    cut = value['cut']
    if cut is not None:
        need(cut['key'] == value['key'], 'cut-key-binding')
    if cut is None or value['read_access'] != 'reported_allowed':
        need(all(x['head'] is None for x in observations) and not value['restrictions'], 'knowledge-without-readable-cut')
    if value['read_access'] != 'reported_allowed':
        need(cut is None, 'access-cut-conflict')
    versions = {}
    sources = []
    for observation in observations:
        requested = observation['binding']['grant']
        head, status = observation['head'], observation['status']
        sources.append(requested)
        if status in ('reported_current', 'reported_noncurrent'):
            need(head is not None and cut is not None, 'head-cut-required')
            _grant_ref(head)
            need(identity_key(head['identity']) == identity_key(requested['identity']), 'head-logical-identity')
            need((head == requested) == (status == 'reported_current'), 'head-status-binding')
            sources.append(head)
        else:
            need(head is None, 'unknown-head-winner')
    for source in sources:
        version = (*identity_key(source['identity']), source['identity']['revision'])
        need(version not in versions or versions[version] == source, 'version-digest-conflict')
        versions[version] = source
    for restriction in value['restrictions']:
        _grant_ref(restriction['source'])
        need(restriction['source'] in sources, 'restriction-source-binding')
    _unique_ordered(value['restrictions'], 'restriction-order')
    _unique_ordered(value['gaps'], 'gap-order')


def _check(value, kind):
    common.json_value(value)
    _strings(value)
    need(next(_validators()[kind].iter_errors(value), None) is None, 'closed-shape')
    if kind == 'GrantRef':
        _grant_ref(value)
    elif kind == 'GrantReadQuery':
        _chain(value['key'], value['expected_ancestors'] + [value['requested']])
        need(value['context']['reader']['lineage'] == value['key']['lineage'], 'reader-lineage-binding')
    elif kind == 'GrantReadCandidate':
        _candidate(value)
    elif kind == 'GrantContent':
        native.check_content(value, sys.modules[__name__])
    elif kind == 'ExecutionCreationProposal':
        proposals.check(value, sys.modules[__name__])
    elif kind == 'SpawnProposalBasis':
        proposals.check_basis(value, sys.modules[__name__])
    elif kind == 'ParentRunContent':
        parent_native.check(value, sys.modules[__name__])
    elif kind in projection_reader.KINDS:
        projection_reader.check(value, kind, sys.modules[__name__])
    elif kind in handling.KINDS:
        handling.check(value, kind, sys.modules[__name__])
    elif kind in read_authorization.KINDS:
        read_authorization.check(value, kind, sys.modules[__name__])
    elif kind in commercial.KINDS:
        commercial.check(value, kind, sys.modules[__name__])
    elif kind in ('SpawnAuthorizationRequest', 'SpawnAuthorizationContent', 'SpawnAuthorizationExpectation'):
        spawn_authorization_native.check(value, kind, sys.modules[__name__])
    elif kind in ('SpawnAuthorizationReadQuery', 'SpawnAuthorizationReadCandidate'):
        spawn_authorization_reader.check(value, kind, sys.modules[__name__])
    elif kind in ('ParentReadQuery', 'ParentReadCandidate'):
        parent_reader.check(value, kind, sys.modules[__name__])
    else:
        values.check(value, kind, sys.modules[__name__])
    return value


def encode(value, kind):
    need(kind in KINDS, 'message-kind')
    _check(value, kind)
    return common.canonical_json(value)


def decode(raw, kind):
    need(kind in KINDS, 'message-kind')
    need(type(raw) is bytes, 'wire-bytes-required')
    value = common.parse_json(raw)
    _check(value, kind)
    need(common.canonical_json(value) == raw, 'wire-not-canonical')
    return value


UNPROVEN = (
    'authenticate the BP03 issuer, namespace registration and protected reader',
    'authenticate actual immutable Grant content and the original declared source bindings',
    'prove actual required ancestor closure and BP01 proposal/creation relations for the applicable stage',
    'verify original commercial issuer-current, lineage, actor, lifecycle and policy sources independently',
    'verify lawful current read/handling and applicable final operation authorization',
    'verify current Grant/ancestor restrictions, contraction, time/use bounds and source applicability',
    'prove ordering at the actual consumer boundary; own read cut is not a cross-owner transaction or fence',
)


@dataclass(frozen=True)
class GrantReadCheck:
    wire_outcome: str
    reason: str
    assurance: str = 'unverified_source_candidate'
    remaining_proofs: tuple = UNPROVEN


def content_ref(raw):
    """Exact reference to canonical unissued candidate bytes, never issuance/sealing."""
    value = decode(raw, 'GrantContent')
    return native.content_reference(value, raw, sys.modules[__name__])


def proposal_ref(raw):
    """Reference canonical unissued request bytes; no identity claim or execution fact."""
    value = decode(raw, 'ExecutionCreationProposal')
    return native.content_reference(value, raw, sys.modules[__name__])


def authorization_content_ref(raw):
    """Canonical unissued OAD candidate bytes, never issuance or a Ref from a report."""
    value = decode(raw, 'SpawnAuthorizationContent')
    return native.content_reference(value, raw, sys.modules[__name__])


def assess(query_raw, candidate_raw=None, *, source_contents=(), value_expectations=(), creation_proposal=None, spawn_basis=None,
           parent_read_query=None, parent_read=None, parent_content=None,
           spawn_authorization_read_query=None, spawn_authorization_read=None,
           spawn_authorization_content=None, spawn_authorization_expectation=None,
           commercial_grant_content=None, commercial_grant_cut=None, commercial_grant_expectation=None,
           issuer_status_content=None, issuer_status_cut=None, issuer_status_expectation=None,
           projection_read_queries=(), projection_reads=(), projection_read_access_bases=(),
           projection_handling_contents=None, projection_handling_expectations=(),
           projection_read_authorization_contents=None, projection_read_authorization_expectations=(),
           projection_authorization_read_queries=(), projection_authorization_reads=()):
    """Compare against caller-supplied expected query; no source fetch or authority."""
    query = decode(query_raw, 'GrantReadQuery')
    if candidate_raw is None:
        return GrantReadCheck('unresolved', 'missing-grant-source-read')
    candidate = decode(candidate_raw, 'GrantReadCandidate')
    need(candidate['request_digest'] == digest(query_raw), 'read-request-binding')
    need(candidate['key'] == query['key'], 'read-key-binding')
    expected = query['expected_ancestors'] + [query['requested']]
    need([x['binding'] for x in candidate['observations']] == expected, 'read-observation-binding')
    if candidate['read_access'] == 'denied':
        return GrantReadCheck('blocked', 'reported-source-read-denied')
    if any(x['status'] == 'reported_noncurrent' for x in candidate['observations']):
        return GrantReadCheck('blocked', 'reported-grant-noncurrent')
    if candidate['read_access'] == 'unknown':
        return GrantReadCheck('unresolved', 'source-read-access-unknown')
    if any(x['status'] != 'reported_current' for x in candidate['observations']):
        return GrantReadCheck('unresolved', 'grant-current-knowledge-incomplete')
    if candidate['restrictions']:
        return GrantReadCheck('unresolved', 'reported-grant-restriction')
    if candidate['gaps']:
        return GrantReadCheck('unresolved', 'explicit-source-gap')
    contents = native.bind_contents(query, source_contents, sys.modules[__name__])
    if contents is None:
        return GrantReadCheck('unresolved', 'missing-grant-content')
    gap = values.bind(query, query_raw, contents, value_expectations, sys.modules[__name__])
    if gap is not None:
        return GrantReadCheck('unresolved', gap)
    gap, proposal, basis = proposals.bind(query_raw, contents, creation_proposal, spawn_basis, sys.modules[__name__])
    authorization, parent_selections, authorization_reads = spawn_authorization_reader.bind(query, query_raw, contents[len(contents) - 1],
                proposal, creation_proposal, basis, spawn_basis, spawn_authorization_read_query,
                spawn_authorization_read, sys.modules[__name__])
    native_authorization = spawn_authorization_native.bind(query, query_raw, contents[len(contents) - 1],
                proposal, basis, authorization_reads, authorization, spawn_authorization_content,
                spawn_authorization_expectation, sys.modules[__name__],
                commercial_content_raw=commercial_grant_content, commercial_cut_raw=commercial_grant_cut,
                commercial_expectation_raw=commercial_grant_expectation,
                status_content_raw=issuer_status_content, status_cut_raw=issuer_status_cut,
                status_expectation_raw=issuer_status_expectation,
                projection_query_raws=projection_read_queries, projection_read_raws=projection_reads,
                projection_access_raws=projection_read_access_bases,
                handling_content_raws=projection_handling_contents, handling_expectation_raws=projection_handling_expectations,
                read_authorization_content_raws=projection_read_authorization_contents,
                read_authorization_expectation_raws=projection_read_authorization_expectations,
                authorization_read_query_raws=projection_authorization_read_queries,
                authorization_read_raws=projection_authorization_reads)
    parent = parent_reader.bind(query, query_raw, contents[len(contents) - 1], proposal, creation_proposal,
                                basis, spawn_basis, parent_read_query, parent_read, parent_content, sys.modules[__name__],
                                expected_parents=parent_selections)
    if parent is not None and parent[0] == 'blocked':
        return GrantReadCheck(*parent)
    if authorization is not None and authorization[0] == 'blocked':
        return GrantReadCheck(*authorization)
    if native_authorization is not None and native_authorization[0] == 'blocked':
        return GrantReadCheck(*native_authorization)
    if gap is not None:
        return GrantReadCheck('unresolved', gap)
    if parent is not None and parent[1] != 'parent-source-authentication-currentness-unproven':
        return GrantReadCheck(*parent)
    if native_authorization is not None:
        return GrantReadCheck(*native_authorization)
    if authorization is not None:
        return GrantReadCheck(*authorization)
    if parent is not None:
        return GrantReadCheck(*parent)
    return GrantReadCheck('unresolved', 'grant-source-authentication-currentness-unproven')
