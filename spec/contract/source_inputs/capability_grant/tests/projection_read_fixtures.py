"""Explicit independent caller read choices, fixed before source payload mutations."""
import copy
from fixtures import c

QUERY = 'CommercialProjectionReadQuery'
REPORT = 'CommercialProjectionReadCandidate'


def install(f):
    # The original OAD read request is independently selected fixture context.
    original_scope = {k: copy.deepcopy(f['aq'][k]) for k in (
        'operation', 'requested', 'actor', 'workorder', 'root', 'parent', 'parent_current',
        'parent_grants', 'child', 'child_request_digest', 'proposal', 'context',
        'grant_request_digest', 'spawn_basis_digest')}
    selection = copy.deepcopy(f['ac']['request']['sources'])
    selected = {k: selection[k] for k in ('commercial_grant', 'issuer_status')}
    requests, reports = {}, {}
    for role in ('commercial_grant', 'issuer_status'):
        request = dict(encoding='veronica-bp03-commercial-projection-read-query-jcs-v1',
            authority='BP03 Authorization Authority', authorization=copy.deepcopy(f['e']['requested']),
            authorization_scope_digest=c.digest(c.common.canonical_json(original_scope)),
            grant_request_digest=c.digest(c.encode(f['q'], 'GrantReadQuery')), context=copy.deepcopy(f['q']['context']),
            selections=copy.deepcopy(selected), issuer_source=copy.deepcopy(f['ce']['issuer_source']),
            role=role, requested=copy.deepcopy(selected[role]))
        raw = c.encode(request, QUERY)
        scope = {k: copy.deepcopy(request[k]) for k in ('authorization', 'authorization_scope_digest',
            'grant_request_digest', 'context', 'selections', 'issuer_source', 'role', 'requested')}
        response = dict(request, encoding='veronica-bp03-commercial-projection-read-candidate-jcs-v1',
            request_digest=c.digest(raw), read_access='reported_allowed', currentness='reported_current',
            cut=dict(encoding='veronica-bp03-commercial-projection-read-cut-v1', authority='BP03 Authorization Authority',
                role=role, requested=copy.deepcopy(selected[role]), scope_digest=c.digest(c.common.canonical_json(scope)),
                token='independent-fixture-read-'+role), gaps=[])
        requests[role], reports[role] = request, response
    f.update(projection_queries=requests, projection_reports=reports,
             projection_query_raws=[c.encode(x, QUERY) for x in requests.values()],
             projection_read_raws=[c.encode(x, REPORT) for x in reports.values()])
    return f
