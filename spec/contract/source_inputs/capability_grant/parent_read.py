"""Unissued BP01 own-cut read knowledge; distinct from immutable AgentRun candidate bytes."""
SCOPE = ('key', 'root', 'parent', 'requested', 'context', 'grant_request_digest',
         'spawn_basis_digest', 'proposal_digest')
KNOWN = ('reported_current', 'reported_noncurrent')


def check(value, kind, c):
    c.proposals._parent_ref(value['requested'], value['parent'], c)
    c.need(value['context']['reader']['lineage'] == value['key']['lineage'], 'parent-reader-lineage')
    if kind == 'ParentReadQuery':
        return
    cut, head, phase = value['cut'], value['head'], value['reported_head_phase']
    if cut is not None:
        c.need(cut['key'] == value['key'], 'parent-cut-key-binding')
    if value['read_access'] != 'reported_allowed':
        c.need(cut is None and head is None and phase is None, 'parent-knowledge-without-access')
    if value['status'] in KNOWN:
        c.need(cut is not None and head is not None and value['read_access'] == 'reported_allowed', 'parent-head-cut-required')
        c.proposals._parent_ref(head, value['parent'], c)
        requested = value['requested']
        c.need((head == requested) == (value['status'] == 'reported_current'), 'parent-head-status-binding')
        c.need(head['identity']['revision'] != requested['identity']['revision'] or head == requested, 'parent-version-digest-conflict')
    else:
        c.need(head is None and phase is None, 'parent-unknown-head-winner')
    c._unique_ordered(value['gaps'], 'parent-gap-order')


def _scope(value, query, query_raw, body, proposal, proposal_raw, basis, basis_raw, c):
    key = value['key']
    c.need(key['lineage'] == query['key']['lineage'] and key['workorder'] == query['key']['workorder'], 'parent-execution-key-binding')
    c.need(value['root'] == body['root'] and value['parent'] == body['direct_parent'], 'parent-read-target-binding')
    c.need(value['context'] == query['context'], 'parent-read-context-binding')
    c.need(value['grant_request_digest'] == c.digest(query_raw), 'parent-grant-request-binding')
    if proposal_raw is not None:
        c.need(value['proposal_digest'] == c.digest(proposal_raw), 'parent-proposal-digest-binding')
    declared = body['sources']['proposal']
    if not c.native.is_gap(declared):
        c.need(value['proposal_digest'] == declared['digest'], 'parent-declared-proposal-binding')
    if basis_raw is not None:
        c.need(value['spawn_basis_digest'] == c.digest(basis_raw), 'parent-basis-digest-binding')
    known = []
    if basis is not None:
        known.append(basis['expected_parent_current'])
    if proposal is not None:
        known.append(proposal['expected_parent_current'])
    for ref in known:
        if not c.native.is_gap(ref):
            c.need(value['requested'] == ref, 'parent-requested-reference-binding')
    return c.proposals._membership(body['sources']['lineage_inputs'], [value['requested']], 'parent-read-source-membership', c)


def bind(query, query_raw, body, proposal, proposal_raw, basis, basis_raw, request_raw, response_raw, content_raw, c, *, expected_parents=()):
    applicable = (body['relationship'] == 'child_run' and body['creation_lineage']['kind'] == 'planned'
                  and body['derivation']['comparison'] == 'expected_absence')
    if not applicable:
        c.need(request_raw is None and response_raw is None and content_raw is None, 'unexpected-parent-read-input')
        return None
    request = c.decode(request_raw, 'ParentReadQuery') if request_raw is not None else None
    response = c.decode(response_raw, 'ParentReadCandidate') if response_raw is not None else None
    source_gap = False
    for value in (request, response):
        if value is not None:
            source_gap |= _scope(value, query, query_raw, body, proposal, proposal_raw, basis, basis_raw, c)
            c.need(all(value['requested'] == ref for ref in expected_parents), 'parent-spawn-authorization-reference-binding')
    if request is not None and response is not None:
        c.need(response['request_digest'] == c.digest(request_raw), 'parent-read-request-binding')
        c.need(all(response[field] == request[field] for field in SCOPE), 'parent-read-scope-binding')
    # Every supplied native candidate is checked before missing/negative read results.
    content_gap = c.parent_native.bind(query, body, proposal, basis, request, response, content_raw, c, expected_parents=expected_parents)
    if request is None:
        return 'unresolved', 'missing-parent-read-query'
    if response is None:
        return 'unresolved', 'missing-parent-current-read'
    # A negative report must apply to the exact independently selected parent version.
    if proposal is None or basis is None or c.native.is_gap(basis['expected_parent_current']):
        return 'unresolved', 'parent-spawn-context-incomplete'
    if response['read_access'] == 'denied':
        return 'blocked', 'reported-parent-read-denied'
    if response['status'] == 'reported_noncurrent':
        return 'blocked', 'reported-parent-noncurrent'
    if response['read_access'] == 'unknown':
        return 'unresolved', 'parent-read-access-unknown'
    if response['status'] != 'reported_current':
        return 'unresolved', 'parent-current-knowledge-incomplete'
    if response['reported_head_phase'] is None:
        return 'unresolved', 'parent-phase-unknown'
    if response['reported_head_phase'] != 'running':
        return 'blocked', 'reported-parent-not-running'
    if source_gap or response['gaps']:
        return 'unresolved', 'parent-read-source-gap'
    if content_gap is not None:
        return 'unresolved', content_gap
    # Exact native candidate bytes still do not authenticate the original source/currentness.
    return 'unresolved', 'parent-source-authentication-currentness-unproven'
