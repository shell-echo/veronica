"""One real Kernel/freeze, two real Module Gates/admissions and lifecycle chains."""
import atexit
import copy
import sys
import time
import graph as v
import upstream
import lifecycle_fixture
import group
from evidence_fixture import bind_group

_SHARED=None
_FAILED=None

class Pair:
    def __init__(self):
        self.began=time.monotonic();self.modules=[]
        try:
            leaf=upstream.Harness('leaf');self.modules.append(leaf)
            root=upstream.Harness('root',base=leaf,target=leaf);self.modules.append(root)
            self.group=bind_group([leaf,root])
            self.leaf=lifecycle_fixture.Harness(leaf)
            self.stage('leaf actual formal admission ready')
            self.root=lifecycle_fixture.Harness(root)
            self.stage('two actual formal admissions ready')
            for name,member in (('leaf',self.leaf),('root',self.root)):
                member.install();self.stage(name+' installed')
                member.enable_and_consume();self.stage(name+' enabled and usable')
                member.configure();self.stage(name+' Provider configured')
                member.activate()
                self.stage(name+' actual lifecycle current')
            self.now=leaf.now
            self.projections=sorted([v.member_projection(x.mod,x.provider) for x in (self.leaf,self.root)],key=lambda x:v.c.common.canonical_json(x['instance']))
            self.stage('detached original member projections ready')
        except BaseException:self.close();raise
    def stage(self,label):print('ct73 chain '+label+' %.1fs'%(time.monotonic()-self.began),file=sys.stderr,flush=True)
    def close(self):
        for member in reversed(self.modules):member.close()


def shared():
    global _SHARED,_FAILED
    if _FAILED is not None:raise RuntimeError('CT73 shared construction already failed; no automatic rebuild') from _FAILED
    if _SHARED is None:
        try:_SHARED=Pair()
        except BaseException as error:_FAILED=error;raise
        atexit.register(_SHARED.close)
    return Harness(_SHARED)


class Harness:
    def __init__(self,pair):
        self.pair=pair;cfg=pair.leaf.mod.config['native']
        self.config=dict(owner_id=v.owner_id('two-member-set'),actor=copy.deepcopy(cfg['actor']),scope=copy.deepcopy(cfg['scope']),lineage=copy.deepcopy(cfg['lineage']),capability=copy.deepcopy(cfg['capability']),policy=upstream.formal_fixture.ext('formal-admission-policy'),clock=copy.deepcopy(cfg['clock']),epoch=cfg['epoch'],inputs=v.f.contract_inputs())
        self.model=v.Model(self.config)
        self.builder=upstream.formal_fixture.Builder.__new__(upstream.formal_fixture.Builder)
        self.builder.config=self.config;self.builder.model=self.model.native();self.builder.seq=0
    def proposal(self,revision='1',**changes):
        native=self.pair.leaf.formal.model
        subject=native.resolve(native.resolve(self.pair.leaf.admission)['subject'])
        members=copy.deepcopy(self.pair.projections)
        body=dict(scope=copy.deepcopy(self.config['scope']),kernel=copy.deepcopy(subject['kernel']),contract=copy.deepcopy(subject['contract']),freeze=copy.deepcopy(subject['freeze']),environment=v.environment(self.pair.leaf.mod.config['native']['environment']),application_closure=upstream.formal_fixture.ext('application-kernel-closure'),requirements=upstream.formal_fixture.ext('activation-requirements'),required_instances=[x['instance'] for x in members],members=members,expires_at=1000)
        body.update(changes)
        return v.c.record('formal-activation-set-proposal',self.config['owner_id'],body,revision)
    def envelope(self,action='assemble',*,proposal=None,source_revisions=None,**options):
        self.builder.model=self.model.native()
        known=self.model._members;revisions=dict(source_revisions or {})
        for role in v.f.roles(action):
            seen=[x['_heads'].get('set.'+role) for x in known.values()]
            seen=[x for x in seen if x is not None]
            if role not in revisions and seen:revisions[role]=max(int(x['revision']) for x in seen)+1
        data=dict(proposal=proposal or self.proposal(),previous=self.builder.model._proposal) if action=='assemble' else dict(proposal=proposal or self.builder.model._proposal)
        return self.builder.envelope(action,data=data,module=None,now=self.pair.now,source_revisions=revisions,**options)
    def bundles(self,envelope,*,leaf=None,root=None,missing=()):
        rows=[]
        for name,member in (('leaf',leaf or self.pair.leaf),('root',root or self.pair.root)):
            if name in missing:continue
            # A routing label is not a fresh positive projection. The group
            # reader independently validates this original instance against
            # the actual supplied owners, including a now-disabled member.
            package=(self.pair.leaf if name=='leaf' else self.pair.root).formal.native_package['ref']
            instance=next(x['instance'] for x in self.pair.projections if x['package']==package)
            probe=v.formal_probe(member.mod,envelope['request']['now'])
            formal=member._formal_bundle('module',member.mod.config['native'],probe)
            inspections=[]
            for owner,api in ((member.mod,v.m),(member.provider,v.p)):
                roles=set(api.roles('consume') if api is v.m else api.roles('activate','package'))-{'admission','module'}
                if api is v.m:roles.update(('physical','fencing'))
                for role in sorted(roles):
                    native=owner._owner;original=native._resolve(native._guard_heads[role])
                    inspections.append(v.inspection(owner,role,native._sources[role],original['outcome'],self.config,envelope,envelope['request']['now']))
            rows.append(dict(instance=instance,module=member.mod,provider=member.provider,formal=formal,inspections=inspections))
        return sorted(rows,key=lambda x:v.c.common.canonical_json(x['instance']))
    def enact(self,action='assemble',*,members=None,fail_at=None,**options):
        q=self.envelope(action,**options);members=self.bundles(q) if members is None else members
        o=self.model.observe(q,members=members)
        r=self.model.apply(q,o['ref'],members=members,fail_at=fail_at)
        return q,o,r
