"""Untrusted exact-OAD read applicability; no OAD payload, head, key or authority."""
SCOPE = ('operation', 'requested', 'actor', 'workorder', 'root', 'parent', 'parent_current',
         'parent_grants', 'child', 'child_request_digest', 'proposal', 'context',
         'grant_request_digest', 'spawn_basis_digest')
KNOWN = ('reported_current', 'reported_noncurrent')


def scope_digest(value, c):
    return c.digest(c.common.canonical_json({k: value[k] for k in SCOPE}))


def check(value, kind, c):
    ref = value['requested']
    c.native._source_ref(ref, c)
    c.need(ref['type'] == 'OperationAuthorizationDecision', 'spawn-authorization-requested-kind')
    c.proposals._parent_ref(value['parent_current'], value['parent'], c)
    proposal = value['proposal']
    c.native._source_ref(proposal, c)
    c.need(proposal['type'] == 'ExecutionCreationProposal' and 'revision' in proposal['identity']
           and proposal['authority'] == 'BP01 Execution Authority', 'spawn-authorization-proposal-kind-owner')
    c.need(value['actor']['lineage'] == value['context']['reader']['lineage'], 'spawn-authorization-reader-lineage')
    chain = value['parent_grants']
    c._chain({'workorder': value['workorder']}, chain)
    c.need(chain[1]['target'] == value['root'] and chain[-1]['target'] == value['parent'], 'spawn-authorization-parent-chain')
    c.need(value['child'] not in [x['target'] for x in chain], 'spawn-authorization-future-child')
    if kind == 'SpawnAuthorizationReadQuery':
        return
    cut = value['cut']
    if cut is not None:
        c.need(cut['requested'] == ref and cut['scope_digest'] == scope_digest(value, c), 'spawn-authorization-cut-binding')
    if value['read_access'] != 'reported_allowed':
        c.need(cut is None, 'spawn-authorization-cut-without-access')
    if value['currentness'] in KNOWN:
        c.need(cut is not None and value['read_access'] == 'reported_allowed', 'spawn-authorization-current-cut-required')
    c._unique_ordered(value['gaps'], 'spawn-authorization-gap-order')


def _scope(value, query, query_raw, body, proposal, proposal_raw, basis, basis_raw, c):
    c.need(value['actor'] == body['actor'], 'spawn-authorization-actor-binding')
    c.need(value['workorder'] == body['key']['workorder'] and value['root'] == body['root']
           and value['parent'] == body['direct_parent'] and value['child'] == body['target'], 'spawn-authorization-target-binding')
    c.need(value['parent_grants'] == body['ancestors'], 'spawn-authorization-chain-binding')
    c.need(value['context'] == query['context'], 'spawn-authorization-read-context-binding')
    c.need(value['grant_request_digest'] == c.digest(query_raw), 'spawn-authorization-grant-request-binding')
    target = dict(identity=body['target'], purpose=body['purpose'], operation_boundary=body['operation_boundary'],
                  bounds=body['bounds'], comparison='expected_absence')
    c.need(value['child_request_digest'] == c.digest(c.common.canonical_json(target)), 'spawn-authorization-child-request-binding')
    gap = c.proposals._compare(value['proposal'], body['sources']['proposal'], 'spawn-authorization-declared-proposal-binding', c)
    if proposal is not None:
        c.need(value['proposal'] == c.native.content_reference(proposal, proposal_raw, c), 'spawn-authorization-proposal-reference-binding')
        gap |= c.proposals._compare(value['parent_current'], proposal['expected_parent_current'], 'spawn-authorization-proposed-parent-binding', c)
    if basis is not None:
        c.need(value['spawn_basis_digest'] == c.digest(basis_raw), 'spawn-authorization-basis-digest-binding')
        gap |= c.proposals._compare(value['requested'], basis['expected_spawn_authorization'], 'spawn-authorization-reference-binding', c)
        gap |= c.proposals._compare(value['parent_current'], basis['expected_parent_current'], 'spawn-authorization-parent-reference-binding', c)
    gap |= c.proposals._membership(body['sources']['authorization_inputs'], [value['requested']], 'spawn-authorization-read-source-membership', c)
    gap |= c.proposals._membership(body['sources']['lineage_inputs'], [value['parent_current']], 'spawn-authorization-parent-source-membership', c)
    return gap


def bind(query, query_raw, body, proposal, proposal_raw, basis, basis_raw, request_raw, response_raw, c):
    applicable = (body['relationship'] == 'child_run' and body['creation_lineage']['kind'] == 'planned'
                  and body['derivation']['comparison'] == 'expected_absence')
    if not applicable:
        c.need(request_raw is None and response_raw is None, 'unexpected-spawn-authorization-read-input')
        return None, ()
    request = c.decode(request_raw, 'SpawnAuthorizationReadQuery') if request_raw is not None else None
    response = c.decode(response_raw, 'SpawnAuthorizationReadCandidate') if response_raw is not None else None
    gap = False
    for value in (request, response):
        if value is not None:
            gap |= _scope(value, query, query_raw, body, proposal, proposal_raw, basis, basis_raw, c)
    if request is not None and response is not None:
        c.need(response['request_digest'] == c.digest(request_raw), 'spawn-authorization-read-request-binding')
        c.need(all(response[k] == request[k] for k in SCOPE), 'spawn-authorization-read-scope-binding')
    selections = tuple(v['parent_current'] for v in (request, response) if v is not None)
    return _assessment(request, response, proposal, basis, gap, c), selections


def _assessment(request, response, proposal, basis, gap, c):
    if request is None:
        return 'unresolved', 'missing-spawn-authorization-read-query'
    if response is None:
        return 'unresolved', 'missing-spawn-authorization-current-read'
    if (proposal is None or basis is None or c.native.is_gap(basis['expected_spawn_authorization'])
            or c.native.is_gap(basis['expected_parent_current'])):
        return 'unresolved', 'spawn-authorization-read-context-incomplete'
    if response['read_access'] == 'denied':
        return 'blocked', 'reported-spawn-authorization-read-denied'
    if response['currentness'] == 'reported_noncurrent':
        return 'blocked', 'reported-spawn-authorization-noncurrent'
    if response['read_access'] == 'unknown':
        return 'unresolved', 'spawn-authorization-read-access-unknown'
    if response['currentness'] != 'reported_current':
        return 'unresolved', 'spawn-authorization-current-knowledge-incomplete'
    if gap or response['gaps']:
        return 'unresolved', 'spawn-authorization-read-source-gap'
    return 'unresolved', 'spawn-authorization-native-content-authentication-currentness-unproven'
