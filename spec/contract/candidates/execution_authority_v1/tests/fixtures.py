"""Protected finite owner inputs; expected transitions use the old independent oracle."""
import copy
import sys
from unittest.mock import patch
import validate_consumption as v

prior = {name: sys.modules.get(name) for name in ('validate_authorization', 'validate_execution')}
try:
    sys.modules['validate_authorization'] = v.a
    sys.modules['validate_execution'] = v.e
    t = v.launcher.load_checked('_ct58_auth_fixtures', v.ROOT.parent / 'authorization_v1/tests/test_authorization_contract.py',
                                v.UPSTREAM['authorization_v1/tests/test_authorization_contract.py'])
    x = v.launcher.load_checked('_ct58_execution_fixtures', v.ROOT.parent / 'execution_v1/tests/test_execution_contract.py',
                                v.UPSTREAM['execution_v1/tests/test_execution_contract.py'])
finally:
    for name, old in prior.items():
        if old is None: sys.modules.pop(name, None)
        else: sys.modules[name] = old
c = v.c


def normalize(request):
    request['actor'] = c.digest(t.actor())
    request['lineage'] = [c.digest(t.scope()[k]) for k in ('business_application','client_application','tenant','principal')]
    return request


def base_history(phase='ready', children=False, spawn_slot=False):
    machine = v.e.Machine(); history = []
    def step(op, **kwargs):
        req = normalize(x.request(machine, op, **kwargs)); env = x.oracle(req)
        result = machine.apply(env); assert result['path'] == 'A', result
        history.append(env)
    step('wo.create', data={'criteria': x.criteria(roles=None if children or spawn_slot else [])})
    if phase == 'ready' and not children: return machine, history
    step('run.activate')
    if children: step('run.spawn', run='child', peer='root')
    if phase == 'waiting': step('run.await')
    if phase in ('suspending','suspended'):
        step('run.request-suspend',data={'mode':'protective'})
        if phase == 'suspended': step('run.confirm-suspend')
    if phase in ('stopping','closed','workorder-closed'):
        step('run.request-stop')
        if phase in ('closed','workorder-closed'): step('run.close')
        if phase == 'workorder-closed': step('wo.close')
    return machine, history


def projections(state):
    rows, refs = [], {}
    fact=state['workorder']; source=state['current']['workorder:'+fact['id']]
    body=dict(issuer='BP01',scope=t.scope(),state=fact['phase'],execution_source=source,valid_from=0,expires_at=100)
    row=c.record('execution-workorder',fact['id'],body,source['revision']);rows.append(row);refs[fact['id']]=row['ref']
    pending=list(state['runs'])
    while pending:
        for identity in pending[:]:
            fact=state['runs'][identity]
            if fact['parent'] is not None and fact['parent'] not in refs: continue
            source=state['current']['run:'+identity]
            body=dict(issuer='BP01',scope=t.scope(),state=fact['phase'],execution_source=source,
                      workorder=refs[fact['workorder']],parent=refs.get(fact['parent']),valid_from=0,expires_at=100)
            row=c.record('execution-run',identity,body,source['revision']);rows.append(row);refs[identity]=row['ref'];pending.remove(identity)
    return rows,refs


class Builder:
    def __init__(self, operation='run.activate', phase='ready', mode=None, children=False, run='root', peer=None,
                 approval=False, data=None, preceding=None):
        machine,self.execution_history=base_history(phase,children,operation=='run.spawn')
        base_state=machine.snapshot(); preceding_envelope=None
        if preceding:
            preceding_envelope=x.oracle(normalize(x.request(machine,preceding)))
            assert machine.apply(preceding_envelope)['path']=='A'
        self.request=normalize(x.request(machine,operation,run=run,peer=peer,data=data))
        if mode is not None:self.request['data']['mode']=mode
        if self.request['data'].get('mode') != 'control':self.request['control']=None
        rows,refs=projections(base_state)
        self.command=None;authority=None
        if self.request['data'].get('mode')=='control':
            action='pause' if operation=='run.request-suspend' else 'cancel'
            authority=c.record('control-authority','authority',dict(issuer='BP01',scope=t.scope(),actor=t.actor(),
                workorder=refs['work'],actions=[action],valid_from=0,expires_at=100))
            self.request['control']=dict(authority=c.digest(authority['ref']),sequence='1')
            self.command=dict(issuer='BP01',scope=t.scope(),actor=t.actor(),workorder=refs['work'],run=refs[run],
                action=action,resource=v.transition_ref(self.request),authority=authority['ref'],sequence=1,
                idempotency=self.request['idempotency'],valid_from=0,expires_at=100)
        action=self.command['action'] if self.command else operation
        payload=c.digest(self.command) if self.command else v.e.digest(self.request)
        self.ceiling=dict(t.boundary(),actions=[action],targets=[v.transition_ref(self.request)],payload_digests=[payload])
        limits={k:self.ceiling[k] for k in t.limits()}
        with patch.object(t,'limits',return_value=limits):self.b=t.Builder()
        self.b.records=rows;self.b.current=[r['ref'] for r in rows]
        self.b.wo=refs['work'];self.b.root=refs['root'];self.b.child=refs.get('child')
        acting=peer if operation=='run.spawn' else run
        self.b.op=self.b.add('requested-operation','operation',dict(issuer='BP02',scope=t.scope(),actor=t.actor(),
            workorder=self.b.wo,run=refs[acting],action=action,target=v.transition_ref(self.request),payload_digest=payload,
            purpose='admitted-purpose',capability=t.caps()[0],source_cut=t.ext('source-cut'),units=1,
            approval_required=approval,credential_required=False,state='proposed',valid_from=5,expires_at=80))
        self.source=self.b.source.history()
        self.m=v.Model(self.execution_history,t.scope(),t.actor(),self.source)
        self.records,self.current,self.sequence=[],[],0
        self.approval=approval;self.approval_request=self.grant=self.watermark=self.reservation=self.intervention=self.command_ref=None
        if authority:self.add('control-authority',authority['ref']['id'],authority['payload'])
        if v.MANAGED & set(v.e.required_roles(self.request)):
            self.b.wo_grant=self.issue('workorder-grant',boundary=self.ceiling)
            self.b.root_grant=self.issue('run-grant',boundary=self.ceiling)
            if children:
                child=self.issue('run-grant',run=self.b.child,parent=self.b.root_grant,boundary=self.ceiling)
                if acting=='child':self.b.root_grant=child
        if preceding_envelope:
            result=self.m.apply(dict(kind='transition',execution=preceding_envelope,database=None,
                                    decision=None,command=None,now=self.b.now))
            assert result['path']=='A',result
            self.refresh_projections()

    def refresh_projections(self):
        state=self.m.snapshot()['execution']
        for anchor in (self.b.wo,self.b.root,self.b.child):
            if anchor is None:continue
            kind='workorder' if anchor['kind']=='execution-workorder' else 'run'
            fact=state['workorder'] if kind=='workorder' else state['runs'][anchor['id']]
            source=state['current'][kind+':'+anchor['id']]
            old=self.b.body(anchor)
            if source != old['execution_source']:
                self.b.advance(anchor,state=fact['phase'],execution_source=source)

    def issue(self,op,**fields):
        event=self.b.envelope(op,**fields)
        result=self.m.apply(dict(kind='authority',owner='authorization',event=event));ref=result['grant']
        parent=event['request']['parent']
        self.b.chains[c.key(ref)]=[ref]+([self.b.projection,self.b.source_grant] if op=='workorder-grant' else self.b.chains[c.key(parent)])
        return ref

    def add(self,kind,name,payload):
        revision=1+max([int(r['ref']['revision']) for r in self.records if c.slot(r['ref'])==(kind,name)] or [0])
        row=c.record(kind,name,payload,str(revision));self.records.append(row)
        self.current=[r for r in self.current if c.slot(r)!=c.slot(row['ref'])]+[row['ref']]
        return row['ref']
    def body(self,ref):return copy.deepcopy(next(r['payload'] for r in self.records if r['ref']==ref))
    def advance(self,ref,**fields):return self.add(ref['kind'],ref['id'],dict(self.body(ref),**fields))
    def db(self):return copy.deepcopy(dict(records=self.records,current=self.current,authorization=self.b.db()))

    def approval_event(self,op,**fields):
        self.sequence+=1
        q=dict(operation=op,issuer='BP03',idempotency='approval-'+str(self.sequence),scope=self.b.scope,
               actor=self.b.actor,now=self.b.now,source_base=self.m._authority._base)
        if op=='authorize':
            auth_changes=fields.pop('auth_changes',{})
            changes=dict(idempotency=q['idempotency'],now=q['now'])
            if self.approval:changes.update(approval=self.reservation,policy_changes={'approval_mode':'required'})
            changes.update(auth_changes)
            q.update(authorization=self.b.envelope('authorize',**changes)['request'],expected_use=self.watermark)
        elif op=='request-approval':
            q.update(parent=self.b.root_grant,operations=[self.b.op],max_uses=1,valid_from=10,expires_at=70,expected=None)
        elif op=='decide':q.update(request=self.approval_request,expected=None)
        elif op=='reserve':q.update(grant=self.grant,subject=self.b.op,expected_use=self.watermark)
        elif op=='release':q.update(reservation=self.reservation,expected_use=self.watermark)
        elif op=='intervene':q.update(target=self.b.root_grant,action='pause',boundary=None,expected=self.intervention)
        q.update(fields)
        if op=='request-approval':
            key=c.digest(v.p.semantic(q));q['policy']=self.add('approval-policy',key,dict(issuer='BP03-Approval-Control',request_digest=key,
                approver=self.b.actor,effect='allow',reason='protected fixture approval policy',valid_from=0,expires_at=100))
        elif op=='decide':
            q['response']=self.add('approval-response',c.digest(q['request']),dict(issuer='protected-approver',request=q['request'],actor=self.b.actor,
                response='approve',reason='protected fixture response',valid_from=0,expires_at=100))
        elif op=='intervene':
            key=c.digest(v.p.semantic(q));q['rule']=self.add('control-rule',key,dict(issuer='BP03-Approval-Control',request_digest=key,
                actor=self.b.actor,scope=self.b.scope,effect='allow',reason='protected reduction rule',valid_from=0,expires_at=100))
        db=self.db();q['input_cut']=v.p.input_cut(db,q['source_base'])
        return dict(kind='authority',owner='approval',event=dict(database=db,request=q,payload_digest=c.digest(q)))

    def act(self,op,**fields):
        result=self.m.apply(self.approval_event(op,**fields))
        if op=='request-approval':self.approval_request=result['request']
        for key in ('grant','watermark','reservation'):
            if key in result:setattr(self,key,result[key])
        if op=='authorize':self.b.decision=result['authorization']['decision']
        if op=='intervene':self.intervention=result['decision']
        return result

    def authorize(self):
        if self.request['data'].get('mode')=='intervention':
            return self.act('intervene',action='pause' if self.request['operation']=='run.request-suspend' else 'revoke')
        if self.approval:
            self.act('request-approval');self.act('decide');self.act('reserve')
        result=self.act('authorize')
        if self.command:self.command_ref=self.add('control-command','command',dict(self.command,subject=self.b.op,authorization=self.b.decision))
        return result

    def transition(self):
        env=x.oracle(self.request)
        refs={'authorization':self.b.decision,'grant':self.b.root_grant,'control':self.command_ref,'intervention':self.intervention}
        for i,proof in enumerate(env['proofs']):
            if proof['role'] in v.MANAGED:env['proofs'][i]=v.mapped_proof(proof['role'],refs[proof['role']],self.request)
        env['decision']['inputs']=[p['ref'] for p in env['proofs']];x.seal_decision(env)
        needed=bool(set(v.e.required_roles(self.request)) & v.MANAGED)
        return dict(kind='transition',execution=env,database=self.db() if needed else None,
                    decision=(self.intervention or self.b.decision) if needed else None,command=self.command_ref,now=self.b.now)

    def recover(self):return v.Model(self.execution_history,t.scope(),t.actor(),self.source,self.m.history())
