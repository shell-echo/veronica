"""CT73 complete two-Module evidence context; owns no policy or Gate result."""
import copy
import sys
from shared import base

f,k,g,s,e,trust=base.l.a.f,base.l.a.k,base.l.a.g,base.l.a.s,base.l.a.e,base.l.a.trust
need,digest=g.need,trust.digest
PROFILE='ct73.shared-evidence-group-v1'


def check_binding(binding):
    need(type(binding) is dict and set(binding)=={'profile','subjects','gates','dependencies','frames','context'} and binding['profile']==PROFILE,'group-binding-shape')
    need(type(binding['subjects']) is list and len(binding['subjects'])==2 and binding['subjects']==g.ordered(binding['subjects']),'group-binding-subjects')
    need(len({digest(x) for x in binding['subjects']})==2,'group-binding-distinct')
    need(type(binding['gates']) is list and len(binding['gates'])==2 and binding['gates']==sorted(set(binding['gates'])),'group-binding-gates')
    need(type(binding['frames']) is list and len(binding['frames'])==2 and binding['frames']==g.ordered(binding['frames']),'group-binding-frames')
    for frame in binding['frames']:
        need(type(frame) is dict and set(frame)=={'subject','gate','result','definition','manifest','bundle'},'group-binding-frame')
        need(frame['subject'] in binding['subjects'] and frame['gate'] in binding['gates'],'group-binding-frame-member')
    need(g.ordered([row['subject'] for row in binding['frames']])==binding['subjects'] and sorted(row['gate'] for row in binding['frames'])==binding['gates'],'group-binding-frame-closure')


def policy_knowledge(cuts,prior=None):
    """Exact same-read shared cuts plus a monotone cross-member high-water."""
    known=copy.deepcopy({} if prior is None else prior);current={}
    for proof in cuts:
        need(type(proof) is dict,'group-policy-proof')
        for name,cut in proof.items():
            label=name[6:] if name.startswith('group:') else name
            if not label.startswith('policy:'):continue
            need(type(cut) is dict and set(cut)=={'config','journal'} and type(cut['journal']) is list and 1<=len(cut['journal'])<=48,'group-policy-cut')
            need(label not in current or current[label]==cut,'group-shared-policy-cut')
            old=known.get(label)
            need(old is None or old['config']==cut['config'] and len(cut['journal'])>=len(old['journal']) and cut['journal'][:len(old['journal'])]==old['journal'],'group-policy-rollback')
            current[label]=copy.deepcopy(cut)
    known.update(current);return known


class Group:
    """Protected live readers for one finite exact group, never current verdicts."""
    def __init__(self,members,sources):
        need(type(members) is list and len(members)==2,'group-member-count')
        self.members=list(members);self.sources=sources
        self._binding=self._describe();check_binding(self._binding)
        policies=[source['policy_model'] for source in sources.values()]
        need(len(policies)==2 and all(p is policies[0] for p in policies),'group-single-policy-owner')
        self.policy=policies[0]
        self.owners()

    def _describe(self):
        subjects=[];configs=[];owner_slots=[];dependencies=[];frames=[];common=None
        for member in self.members:
            need(type(member) is dict and set(member)=={'model','receipt','live'},'group-member-shape')
            model=member['model'];need(type(model) is g.Model,'group-native-gate-type')
            cfg=model.config;need(cfg['gate']=='ModuleAdmissionGate','group-module-gate')
            owner_slots.append((cfg['owner'],cfg['owner_id']))
            need(len(owner_slots)==len(set(owner_slots)),'group-distinct-gate-owners')
            need(model._data is not None and model._result is not None,'group-issued-gate-required')
            data=model._data;need(data['predecessors']==[],'group-leaf-gate-frames')
            docs=g.documents(data['documents'],cfg['subject'],model.schemas)
            document=docs[g.key(cfg['subject'])];body=document['content']
            need(body['public_profiles']==[],'group-internal-modules')
            context={name:cfg[name] for name in ('actor','scope','purpose')}
            context.update({name:body[name] for name in ('kernel','contract','freeze')})
            need(common is None or context==common,'group-exact-context');common=context
            subjects.append(copy.deepcopy(cfg['subject']));configs.append(digest(cfg))
            dependencies.append(dict(subject=copy.deepcopy(cfg['subject']),dependencies=copy.deepcopy(body['dependencies'])))
            frames.append(dict(subject=copy.deepcopy(cfg['subject']),gate=digest(cfg),result=copy.deepcopy(model._result),
                definition=copy.deepcopy(data['definition']['ref']),manifest=copy.deepcopy(data['manifest']),bundle=copy.deepcopy(data['bundle'])))
        need(len({digest(x) for x in subjects})==len(set(configs))==2,'group-distinct-members')
        need(sum(len(x['dependencies']) for x in dependencies)<=1,'group-dependency-limit')
        for row in dependencies:
            need(all(target in subjects and target!=row['subject'] for target in row['dependencies']),'group-exact-dependency')
        return dict(profile=PROFILE,subjects=g.ordered(subjects),gates=sorted(configs),
                    dependencies=g.ordered(dependencies),frames=g.ordered(frames),context=common)

    def binding(self):
        need(self._describe()==self._binding,'group-membership-drift')
        return copy.deepcopy(self._binding)

    def owners(self):
        self.binding();need(type(self.sources) is dict and len(self.sources)==2,'group-source-count')
        rows=[]
        for member in self.members:
            model=member['model'];label=digest(model.config['subject'])
            rows.append(('gate:'+label,model))
            live=member['live'];need(type(live) is dict,'group-live-shape')
            for environment,receipt in live.get('test_environments',()):
                need(type(environment) is e.Model,'group-environment-type')
                rows.append(('environment:'+digest(environment.config),environment))
        for source in self.sources.values():
            need(type(source) is dict and 'policy_model' in source,'group-source-shape')
            policy=source['policy_model']
            need(type(policy) is getattr(sys.modules.get('policy'),'PolicyModel',None) and policy is self.policy,'group-single-policy-owner')
            rows.append(('policy:'+digest({name:policy.config[name] for name in ('gate','scope','purpose')}),policy))
        return rows

    def cuts(self):
        result={}
        for name,model in self.owners():
            row=dict(config=digest(model.config),journal=[digest(x) for x in model.history()])
            need(name not in result or result[name]==row,'group-owner-cut-conflict');result[name]=row
        return result

    def consume(self,model,receipt,now,sources,live):
        before=self.cuts();matches=[row for row in self.members if row['model'] is model]
        need(len(matches)==1,'group-requested-member');selected=matches[0]
        need(receipt==selected['receipt'] and live==selected['live'],'group-member-consumption-binding')
        need(type(sources) is dict and len(sources)==2,'group-exact-source-set')
        frames=[];visited=set();policy_receipt=None;declared=None
        for member in self.members:
            owner=member['model'];owner._integrity();data=owner._data
            identity=data['manifest']['digest'];need(identity not in visited and identity in sources,'group-missing-evidence')
            visited.add(identity);source=sources[identity]
            need(type(source) is dict and source.get('policy_model') is self.policy,'group-single-policy-owner')
            cfg=self.policy.config
            need(cfg['gate']=='ModuleAdmissionGate' and all(cfg[name]==owner.config[name] for name in ('actor','scope','purpose')),'group-policy-context')
            if policy_receipt is None:
                policy_receipt=source['policy_receipt'];declared=source.get('inspection_extra')
            need(source['policy_receipt']==policy_receipt and source.get('inspection_extra')==declared,'group-current-inspection')
            expected,own=trust.resolve_evidence(data=data,now=now,**source)
            need(expected==data['evidence'],'fresh-evidence-check');frames.append(own)
        need(visited==set(sources)==set(self.sources),'group-extra-evidence')
        need(declared==trust.source_refs(dict(frames=frames)),'group-exact-evidence-closure')
        results=[member['model'].consume(member['receipt'],now,**member['live']) for member in self.members]
        need(before==self.cuts(),'group-reader-race')
        # An adverse sibling never rewrites the requested immutable GateResult.
        # Unknown shared currentness dominates; conclusive failures stay with
        # their own Gate and formal admission owner, then the complete set.
        result=copy.deepcopy(results[self.members.index(selected)])
        if any(row['status']=='unresolved' for row in results):result['status']='unresolved'
        return result


class GroupAdapter:
    def __init__(self,group,model):
        need(type(group) is Group and type(model) is g.Model,'group-adapter-type')
        need(sum(row['model'] is model for row in group.members)==1,'group-requested-member')
        self.group=group;self.model=model

    def consume(self,receipt,now,sources,**live):
        return self.group.consume(self.model,receipt,now,sources,live)
