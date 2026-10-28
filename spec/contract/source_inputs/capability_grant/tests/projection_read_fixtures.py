"""Explicit independent caller read choices, fixed before source payload mutations."""
import copy
from fixtures import c, source, identity

QUERY = 'CommercialProjectionReadQuery'
REPORT = 'CommercialProjectionReadCandidate'
ACCESS = 'ProjectionReadAccessBasis'
HANDLING = 'ProjectionHandlingContent'
HANDLING_EXPECTATION = 'ProjectionHandlingExpectation'


def install_handling(f):
    """Select original fixture requests and separate expectations before mutations."""
    bodies, expectations, raws = {}, {}, {}
    for role, basis in f['projection_access_bases'].items():
        own = dict(identity('DataHandlingDecision', 'original-handling-'+role), revision='handling-candidate-rev')
        predecessor = dict(type='DataHandlingDecision', authority='Data Handling Authority',
                           identity=dict(own, revision='original-predecessor-rev'), digest=c.digest(b'original predecessor'))
        request = {k:copy.deepcopy(basis[k]) for k in c.handling.FIELDS}
        request.update(policy=source('fixture-handling-policy','original-handling-policy'),
            idempotency_identity='original-handle-'+role, expected_current_predecessor=predecessor,
            coverage=[dict(source=copy.deepcopy(basis['source']), representation='native_projection_jcs',
                classifications=[dict(decision=source('DataClassificationDecision','classified-'+role,'Data Classification Authority'),
                    outputs=[identity('fixture-governed-class','class-zeta','fixture-class-namespace'),
                             identity('fixture-governed-class','class-alpha','fixture-class-namespace')])])],
            predicates={k:dict(applicability='required',rule=source('fixture-original-applicability-rule','original-'+k),
                               sources=[source('fixture-original-'+k+'-predicate','original-predicate-'+k)])
                        for k in ('privacy','lifecycle','export','content_safety')})
        body=dict(encoding='veronica-projection-handling-content-jcs-v1',type='DataHandlingDecision',
            authority='Data Handling Authority',identity=own,request=request,outcome='allowed',reason='offline-original-handling-candidate')
        raw=c.encode(body,HANDLING);ref=c.native.content_reference(body,raw,c)
        basis['handling']=copy.deepcopy(ref)
        expectations[role]=dict(encoding='veronica-projection-handling-expectation-jcs-v1',role=role,
            read_query_digest=basis['read_query_digest'],requested=copy.deepcopy(ref),request=copy.deepcopy(request))
        bodies[role],raws[role]=body,raw
    f.update(handling_bodies=bodies,handling_expectations=expectations,handling_raws=raws,
             handling_expectation_raws=[c.encode(v,HANDLING_EXPECTATION) for v in expectations.values()])
    return f


def shared_handling(f):
    """Explicitly select one Handling and common destination for both sources."""
    f=copy.deepcopy(f);first,second=('commercial_grant','issuer_status')
    access=copy.deepcopy(f['projection_queries'][first]['access'])
    for role in (first,second):
        query=f['projection_queries'][role];query['access']=copy.deepcopy(access)
        raw=c.encode(query,QUERY);report=f['projection_reports'][role]
        report.update(access=copy.deepcopy(access),request_digest=c.digest(raw))
        scope={k:copy.deepcopy(query[k]) for k in ('authorization','authorization_scope_digest',
            'grant_request_digest','context','selections','issuer_source','role','requested','access')}
        report['cut']['scope_digest']=c.digest(c.common.canonical_json(scope))
        f['projection_access_bases'][role].update(**copy.deepcopy(access),read_query_digest=c.digest(raw))
    f['projection_query_raws']=[c.encode(v,QUERY) for v in f['projection_queries'].values()]
    f['projection_read_raws']=[c.encode(v,REPORT) for v in f['projection_reports'].values()]
    install_handling(f)
    body=copy.deepcopy(f['handling_bodies'][first]);body['request']['coverage']+=copy.deepcopy(f['handling_bodies'][second]['request']['coverage'])
    raw=c.encode(body,HANDLING);ref=c.native.content_reference(body,raw,c)
    for role in (first,second):
        f['projection_access_bases'][role]['handling']=copy.deepcopy(ref)
        f['handling_bodies'][role]=copy.deepcopy(body);f['handling_raws'][role]=raw
        f['handling_expectations'][role].update(requested=copy.deepcopy(ref),request=copy.deepcopy(body['request']))
    f['handling_expectation_raws']=[c.encode(v,HANDLING_EXPECTATION) for v in f['handling_expectations'].values()]
    f['projection_access_raws']=[c.encode(v,ACCESS) for v in f['projection_access_bases'].values()]
    return f


def install(f):
    # The original OAD read request is independently selected fixture context.
    original_scope = {k: copy.deepcopy(f['aq'][k]) for k in (
        'operation', 'requested', 'actor', 'workorder', 'root', 'parent', 'parent_current',
        'parent_grants', 'child', 'child_request_digest', 'proposal', 'context',
        'grant_request_digest', 'spawn_basis_digest')}
    selection = copy.deepcopy(f['ac']['request']['sources'])
    selected = {k: selection[k] for k in ('commercial_grant', 'issuer_status')}
    requests, reports, access_bases = {}, {}, {}
    for role in ('commercial_grant', 'issuer_status'):
        request = dict(encoding='veronica-bp03-commercial-projection-read-query-jcs-v1',
            authority='BP03 Authorization Authority', authorization=copy.deepcopy(f['e']['requested']),
            authorization_scope_digest=c.digest(c.common.canonical_json(original_scope)),
            grant_request_digest=c.digest(c.encode(f['q'], 'GrantReadQuery')), context=copy.deepcopy(f['q']['context']),
            selections=copy.deepcopy(selected), issuer_source=copy.deepcopy(f['ce']['issuer_source']),
            role=role, requested=copy.deepcopy(selected[role]), access=dict(action='read', representation='native_projection_jcs',
                destination=source('fixture-read-destination', 'independent-destination-'+role),
                environment=source('fixture-action-environment', 'independent-action-environment')))
        raw = c.encode(request, QUERY)
        scope = {k: copy.deepcopy(request[k]) for k in ('authorization', 'authorization_scope_digest',
            'grant_request_digest', 'context', 'selections', 'issuer_source', 'role', 'requested', 'access')}
        response = dict(request, encoding='veronica-bp03-commercial-projection-read-candidate-jcs-v1',
            request_digest=c.digest(raw), read_access='reported_allowed', currentness='reported_current',
            cut=dict(encoding='veronica-bp03-commercial-projection-read-cut-v1', authority='BP03 Authorization Authority',
                role=role, requested=copy.deepcopy(selected[role]), scope_digest=c.digest(c.common.canonical_json(scope)),
                token='independent-fixture-read-'+role), gaps=[])
        requests[role], reports[role] = request, response
        access_bases[role] = dict(encoding='veronica-projection-read-access-basis-jcs-v1', role=role,
            read_query_digest=c.digest(raw), source=copy.deepcopy(selected[role]), actor=copy.deepcopy(request['context']['reader']),
            phase='protected_source_read', purpose=request['context']['purpose'], **copy.deepcopy(request['access']),
            read_authorization=source('OperationAuthorizationDecision','independent-final-read-oad-'+role,'BP03 Authorization Authority'),
            authentication_sources={k:source('fixture-original-authentication-source','original-'+k+'-'+role) for k in
                                    ('reader','handling_issuer','authorization_issuer','source_issuer')})
    f.update(projection_queries=requests, projection_reports=reports,
             projection_query_raws=[c.encode(x, QUERY) for x in requests.values()],
             projection_read_raws=[c.encode(x, REPORT) for x in reports.values()],
             projection_access_bases=access_bases)
    install_handling(f)
    f['projection_access_raws']=[c.encode(x, ACCESS) for x in access_bases.values()]
    return f
