"""Explicit synthetic authorization bindings, never real grants or applicable policy."""
import copy
import contract as c
from test_contract import ref,identity
import handling_fixtures as handling

def authority_inputs():
    selected={'execution_grant':('ExecutionGrantSnapshot','BP03 Authorization Authority'),
              'execution_grant_status':('ExecutionGrantStatusSnapshot','BP03 Authorization Authority'),
              'work_order_grant':('WorkOrderCapabilityGrant','unselected-work-order-grant-issuer'),
              'agent_run_grant':('AgentRunCapabilityGrant','unselected-agent-run-grant-issuer'),
              'approval':('ApprovalUseReservation','unselected-approval-use-owner'),
              'credential':('CredentialRevision','unselected-credential-source-issuer')}
    inputs={}
    for role in ('actor_authentication','execution_grant','execution_grant_status','work_order_grant','agent_run_grant','applicability','capability_route','lifecycle','policy','approval','credential','time_boundary','use_boundary'):
        kind,owner=selected.get(role,('fixture.authorization-'+role,'unselected-'+role+'-issuer'))
        inputs[role]=dict(reference=ref(kind,owner,'synthetic-'+role),status='reported_current',applicability='reported_required',cut_token='unverified-'+role+'-cut')
        if role in ('approval','work_order_grant','agent_run_grant'):del inputs[role]['reference']['identity']['revision']
    return inputs

def request_for_source(q,context,source,handling_ref):
    return c.decode(c.authorization_request(c.encode(q,'Query'),source,handling_ref,read_context_raw=context,
                    execution_scope=dict(work_order=identity('WorkOrder','synthetic-work'),agent_run=identity('AgentRun','synthetic-run')),
                    authority_inputs=authority_inputs()),'AuthorizationRequest')

def decision(request,outcome='authorized'):
    name='authorization-'+request['consumption']['read_query']['source']['identity']['local_identity']
    return dict(encoding='veronica-operation-authorization-decision-candidate-jcs-v1',type='OperationAuthorizationDecision',authority='BP03 Authorization Authority',
                identity=identity('OperationAuthorizationDecision',name,'2'),request=copy.deepcopy(request),idempotency='synthetic-'+name,
                reason='unverified candidate, no operation permission',predecessor=ref('OperationAuthorizationDecision','BP03 Authorization Authority',name,revision='1'),
                payload_digest=c.digest(c.encode(request,'AuthorizationRequest')),outcome=outcome)

def current(request,decision,status='reported_current'):
    reference=c.authorization_ref(c.encode(decision,'AuthorizationDecision'))
    query=c.authorization_read_query(c.encode(request,'AuthorizationRequest'),reference)
    return dict(encoding='veronica-operation-authorization-read-candidate-jcs-v1',issuer='BP03 Authorization Authority',request_digest=c.digest(query),
                source=copy.deepcopy(request['consumption']['read_query']['source']),handling=copy.deepcopy(request['handling']),decision=reference,status=status,
                current_head=copy.deepcopy(reference) if status=='reported_current' else None,cut_token='unverified-authorization-current-cut' if status=='reported_current' else None)

def for_handling(q,context,decisions):
    requests=[];authorizations=[];reads=[]
    if context is not None:
        for raw in decisions:
            h=c.decode(raw,'HandlingDecision');source=h['basis']['request']['read_query']['source']
            if source not in q['required_sources']:continue
            expected=request_for_source(q,context,source,c.handling_ref(raw));a=decision(expected);r=current(expected,a)
            requests.append(c.encode(expected,'AuthorizationRequest'));authorizations.append(c.encode(a,'AuthorizationDecision'));reads.append(c.encode(r,'AuthorizationReadCandidate'))
    return dict(authorization_requests=tuple(requests),authorization_decisions=tuple(authorizations),authorization_reads=tuple(reads))

def inputs(q,declaration,context):
    values=handling.inputs(q,declaration,context)
    return dict(**values,**for_handling(q,context,values['handling_decisions']))
