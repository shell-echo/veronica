"""Explicit independent caller read choices, fixed before source payload mutations."""
import copy
import json
import re
from functools import lru_cache
from fixtures import c, source, identity, bound

QUERY = 'CommercialProjectionReadQuery'
REPORT = 'CommercialProjectionReadCandidate'
ACCESS = 'ProjectionReadAccessBasis'
HANDLING = 'ProjectionHandlingContent'
HANDLING_EXPECTATION = 'ProjectionHandlingExpectation'
READ_AUTHORIZATION = 'ProjectionReadAuthorizationContent'
READ_AUTHORIZATION_EXPECTATION = 'ProjectionReadAuthorizationExpectation'
AUTHORIZATION_READ_QUERY = 'ProjectionReadAuthorizationReadQuery'
AUTHORIZATION_READ_REPORT = 'ProjectionReadAuthorizationReadCandidate'


def install_authorization_reads(f):
    """Select independent OAD read context before submitted content mutations."""
    requests, reports = {}, {}
    for role, expected in f['read_authorization_expectations'].items():
        original = expected['request']
        value = dict(encoding='veronica-projection-read-authorization-read-query-jcs-v1',
            authority='BP03 Authorization Authority', operation='read', role=role,
            requested=copy.deepcopy(expected['requested']), projection=copy.deepcopy(f['projection_access_bases'][role]['source']),
            handling=copy.deepcopy(f['projection_access_bases'][role]['handling']),
            operation_request_digest=c.digest(c.common.canonical_json(original)),
            projection_read_query_digest=expected['read_query_digest'],
            grant_request_digest=c.digest(c.encode(f['q'],'GrantReadQuery')),context=copy.deepcopy(f['q']['context']),
            workorder=copy.deepcopy(original['workorder']),agent_run=copy.deepcopy(original['agent_run']),
            grants=copy.deepcopy(f['bodies'][-1]['ancestors']))
        raw=c.encode(value,AUTHORIZATION_READ_QUERY)
        report=dict(copy.deepcopy(value),encoding='veronica-projection-read-authorization-read-candidate-jcs-v1',
            request_digest=c.digest(raw),read_access='reported_allowed',currentness='reported_current',
            cut=dict(encoding='veronica-projection-read-authorization-read-cut-v1',authority='BP03 Authorization Authority',
                requested=copy.deepcopy(value['requested']),role=role,
                scope_digest=c.read_authorization.read_scope_digest(value,c),token='independent-oad-read-'+role),gaps=[])
        requests[role],reports[role]=value,report
    f.update(authorization_read_queries=requests,authorization_read_reports=reports,
        authorization_read_query_raws=[c.encode(v,AUTHORIZATION_READ_QUERY) for v in requests.values()],
        authorization_read_raws=[c.encode(v,AUTHORIZATION_READ_REPORT) for v in reports.values()])
    return f


@lru_cache(maxsize=32)
def _read_authorization_template(role, choices_raw):
    # Only immutable, explicitly selected fixture inputs are memoized, never reads.
    choices=json.loads(choices_raw);basis=choices['basis']
    own=dict(identity('OperationAuthorizationDecision','original-projection-read-'+role),revision='read-decision-rev')
    scope={k:copy.deepcopy(basis[k]) for k in ('actor','purpose','representation','destination','environment')}
    operation_payload=dict(operation='read',target=copy.deepcopy(basis['source']),handling=copy.deepcopy(basis['handling']),**scope)
    request=dict(operation='read',lineage=copy.deepcopy(basis['actor']['lineage']),**scope,
        workorder=choices['workorder'],agent_run=choices['parent'],grants=choices['grants'],target=copy.deepcopy(basis['source']),
        handling=copy.deepcopy(basis['handling']),operation_boundary='original-projection-read-boundary',source_cut=choices['cut'],
        sources={k:([source('fixture-original-read-'+k,'original-read-'+k)] if k.endswith('_inputs') else
                     source('fixture-original-read-'+k,'original-read-'+k)) for k in
                 ('actor_source','capability_port','capability_profile','lifecycle_inputs','policy_inputs','authorization_inputs')},
        bounds=dict(time=bound('original-read-time',dict(not_before='2026-01-01T00:00:00Z',not_after='2027-01-01T00:00:00Z')),
                    use=bound('original-read-use',dict(maximum_uses=1))),
        idempotency_identity='original-read-idempotency-'+role,payload_digest=c.digest(c.common.canonical_json(operation_payload)),
        expected_current_predecessor=dict(type='OperationAuthorizationDecision',authority='BP03 Authorization Authority',
            identity=dict(own,revision='read-predecessor-rev'),digest=c.digest(b'original read predecessor')))
    value=dict(encoding='veronica-projection-read-authorization-content-jcs-v1',type='OperationAuthorizationDecision',
        authority='BP03 Authorization Authority',identity=own,request=request,outcome='authorized',reason='offline-final-read-authorization')
    raw=c.encode(value,READ_AUTHORIZATION);ref=c.native.content_reference(value,raw,c)
    expectation=dict(encoding='veronica-projection-read-authorization-expectation-jcs-v1',role=role,
        read_query_digest=basis['read_query_digest'],requested=copy.deepcopy(ref),request=copy.deepcopy(request))
    return value,raw,ref,expectation,c.encode(expectation,READ_AUTHORIZATION_EXPECTATION)


def install_read_authorizations(f):
    """Fix independent fixture choices before mutations; return isolated templates."""
    bodies,expectations,raws,expected_raws={},{},{},[]
    for role,basis in f['projection_access_bases'].items():
        profile=c.commercial.GRANT if role=='commercial_grant' else c.commercial.STATUS
        native_cuts=f['ac']['source_cuts']
        cuts=[] if c.native.is_gap(native_cuts) else [v for v in native_cuts if v['source']==basis['source']
                and v['encoding']==profile['cut_encoding'] and type(v['locator']) is str and re.fullmatch(r'sha256:[0-9a-f]{64}',v['locator'])]
        if not cuts:
            original_raw=f.get('ccraw' if role=='commercial_grant' else 'straw')
            if original_raw is not None:
                cuts=[dict(source=copy.deepcopy(basis['source']),encoding=profile['cut_encoding'],locator=c.digest(original_raw))]
        selected={k:basis[k] for k in ('source','actor','purpose','representation','destination','environment','handling','read_query_digest')}
        choices=dict(basis=selected,workorder=f['q']['key']['workorder'],parent=f['bodies'][-1]['direct_parent'],
                     grants=f['bodies'][-1]['ancestors'],cut=cuts[0] if cuts else {'gap':'original typed source cut unselected'})
        value,raw,ref,expectation,eraw=copy.deepcopy(_read_authorization_template(role,c.common.canonical_json(choices)))
        basis['read_authorization']=copy.deepcopy(ref);bodies[role],raws[role],expectations[role]=value,raw,expectation;expected_raws.append(eraw)
    f.update(read_authorization_bodies=bodies,read_authorization_raws=raws,read_authorization_expectations=expectations,
             read_authorization_expectation_raws=expected_raws)
    return install_authorization_reads(f)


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
    install_read_authorizations(f)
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
            authentication_sources={k:source('fixture-original-authentication-source','original-'+k+'-'+role) for k in
                                    ('reader','handling_issuer','authorization_issuer','source_issuer')})
    f.update(projection_queries=requests, projection_reports=reports,
             projection_query_raws=[c.encode(x, QUERY) for x in requests.values()],
             projection_read_raws=[c.encode(x, REPORT) for x in reports.values()],
             projection_access_bases=access_bases)
    install_handling(f)
    install_read_authorizations(f)
    f['projection_access_raws']=[c.encode(x, ACCESS) for x in access_bases.values()]
    return f
