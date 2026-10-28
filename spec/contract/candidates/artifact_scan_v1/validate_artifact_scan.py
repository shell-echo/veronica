#!/usr/bin/env python3
"""Finite Artifact Scan Authority over real CT11 identities and protected observations."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'artifact_v1/schemas/artifact.schema.json','4907386d235ca39690c144044b7acb8c470c20aa8beddfdf18e09d18147f54ae')
a = launcher.load_checked('_ct29_artifact',ROOT.parent / 'artifact_v1/validate_artifact.py','96267cd3810c43b0b5c3969d00c17066a7c111b20b860274299eca626ecb7564')
c,common,need,Rejection,ordered = a.c,a.common,a.need,a.Rejection,a.ordered
NO_GRANTS = dict(a.NO_GRANTS,artifact_identity=False,promotion=False,eligibility=False,
    transformation_completion=False,data_handling=False,dispatch=False,execution=False,contract_issued=False)
ROLES = {
    'content-safety-decision':('BP03R3-ContentSafety','satisfied'),
    'content-interpretation-safety-decision':('BP03R3-InterpretationSafety','allowed'),
    'data-classification':('BP03R2-Classification','classified'),
    'privacy-access-decision':('BP03R2-Privacy','permitted'),
    'data-lifecycle-decision':('BP03R2-Lifecycle','permitted'),
    'data-export-decision':('BP03R2-Export','permitted')}
DOMAIN_GAPS = frozenset(('input-missing','input-stale','input-expired','input-inactive',
    'source-not-current','policy-coverage','scope-coverage','closure-incomplete',
    'representation-coverage','evidence-coverage','evidence-input-drift','evidence-incomplete',
    'upstream-coverage','interpretation-mode-coverage'))


def sequence(values):
    need(values == ordered(values) and len({c.digest(x) for x in values}) == len(values),'noncanonical-sequence')


def refs(values):
    sequence(values); need(len({c.slot(x) for x in values}) == len(values),'duplicate-logical-reference')


def input_cut(db,base):
    return c.digest(dict(base=base,records=sorted(r['ref']['digest'] for r in db['records']),
                         current=ordered(db['current']),artifact=a.input_cut(db['artifact'])))


def bounded(value,definition):
    if definition not in ('envelope','database'): common.json_value(value); return 0
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x); total += len(common.canonical_json(x))
    if definition == 'envelope':
        need(type(value) is dict and set(value) == {'database','request','payload_digest'},'container-shape')
        # A nested CT11 command retains its original segmented budget.
        q = value['request']
        if type(q) is dict and 'artifact_envelope' in q:
            a.bounded(q['artifact_envelope'],'envelope')
            total += a.envelope_size(q['artifact_envelope'])
            charge({k:v for k,v in q.items() if k != 'artifact_envelope'})
        else: charge(q)
        charge(value['payload_digest']); value = value['database']
    need(type(value) is dict and set(value) == {'records','current','artifact'},'container-shape')
    need(type(value['records']) is list and len(value['records']) <= 96,'record-count')
    for row in value['records']: charge(row)
    charge(value['current']); a.bounded(value['artifact'],'database')
    for x in (value['artifact']['current'],value['artifact']['lineage'],*value['artifact']['records']): charge(x)
    need(total <= 1024*1024,'envelope-size'); return total


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/artifact_scan.schema.json')
        need(data.get('$id') == 'urn:veronica:ct29:unissued:artifact-scan' and data.get('$schema') == common.DIALECT,'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')),'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'],'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data,registry=registry)

    def check(self,value,definition='envelope'):
        bounded(value,definition); need(definition in self.validator.schema['$defs'],'schema-definition')
        v = self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(v.iter_errors(value),None) is None,'schema')
        def labels(x):
            if type(x) is str: common.identity_parts(['ct29.label','value',x])
            elif type(x) is dict:
                for key,child in x.items():
                    if key != 'content_hex': labels(child)
            elif type(x) is list:
                for child in x: labels(child)
        labels(value)


class Model:
    def __init__(self,artifact_history=(),history=(),schemas=None):
        self.schemas = schemas or Schemas(); self._artifact = a.Model(artifact_history)
        self._base = c.digest(['ct29',[e['payload_digest'] for e in artifact_history]])
        self._records,self._heads,self._bindings,self._replays = {},{},dict(self._artifact._bindings),{}
        self._observed,self._slots,self._identities,self._attestations = {},{},{},{}
        self._history,self._now,self._bytes = [],0,0
        need(type(history) in (list,tuple) and len(history) <= 32,'history-limit')
        need(sum(bounded(e,'envelope') for e in history) <= 8*1024*1024,'history-size')
        for e in history:
            self.schemas.check(e)
            need((e['request']['issuer'],e['request']['idempotency']) not in self._replays,'duplicate-history-event')
            self.apply(e)

    def history(self): return copy.deepcopy(self._history)
    def snapshot(self): return copy.deepcopy(dict(records=list(self._records.values()),heads=self._heads,now=self._now,source_base=self._base,artifact=self._artifact.snapshot()))

    def resolve(self,ref,kind):
        row = self._records.get(c.key(ref))
        need(ref['kind'] == kind and row is not None and row['ref'] == ref and c.record(kind,ref['id'],row['payload'],ref['revision']) == row,'unresolved-scan-record')
        return copy.deepcopy(row['payload'])

    def _current(self,db,ref,kind,q):
        need(ref['kind'] == kind,'input-kind'); need(c.key(ref) in db.records,'input-missing')
        p = db.resolve(ref,kind)
        high = max(int(r['ref']['revision']) for r in db.data['records'] if c.slot(r['ref']) == c.slot(ref))
        need(db.current.get(c.slot(ref)) == ref and int(ref['revision']) >= max(high,self._observed.get(c.slot(ref),0)),'input-stale')
        need((p['scope'],p['actor']) == (q['scope'],q['actor']),'input-lineage')
        need(p['valid_from'] <= q['now'] < p['expires_at'],'input-expired')
        return p

    def _decode(self,envelope):
        self.schemas.check(envelope); e = copy.deepcopy(envelope); q = e['request']
        db = c.Database(e['database'],self.schemas); adb = a.Database(e['database']['artifact'],self._artifact.schemas)
        need(q['source_base'] == self._base and q['input_cut'] == input_cut(e['database'],self._base),'input-cut')
        need(e['payload_digest'] == c.digest(q),'payload-digest')
        adb.lineage.scope(q['scope']); adb.lineage.actor(q['actor'])
        scope = adb.lineage.actor_scope(q['actor'])
        need(all(scope[k] == q['scope'][k] for k in scope if k != 'kind' and k in q['scope']),'actor-lineage')
        return e,q,db,adb

    def _prepare(self,e,q,db,adb):
        self._artifact.continuity(adb)
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            key = c.key(ref); need(key not in bindings or bindings[key] == ref['digest'],'reference-rebind'); bindings[key] = ref['digest']
        for row in adb.data['records']:
            if row['ref']['kind'] == 'source':
                p = row['payload']; key = c.key(p['source']); body = {k:v for k,v in p.items() if k != 'previous'}
                need(key not in self._artifact._source_bindings or self._artifact._source_bindings[key] == body,'source-content-rebind')
        identities,slots,attestations = copy.deepcopy(self._identities),dict(self._slots),copy.deepcopy(self._attestations)
        for row in db.data['records']:
            ref,p = row['ref'],row['payload']; kind = ref['kind']; slot = c.slot(ref)
            adb.lineage.scope(p['scope']); adb.lineage.actor(p['actor'])
            if kind == 'scan-context':
                for values in p['intent']['scopes'].values(): refs(values)
                permanent = [p['scope'],p['actor'],p['subject'],p['intent']]
                need(c.slot(ref) not in identities or identities[c.slot(ref)] == permanent,'context-recycle')
                identities[c.slot(ref)] = permanent; slot = kind,c.digest(permanent)
            else:
                if kind == 'scan-closure':
                    slot = kind,c.slot(p['context']); sequence(p['nodes'])
                    refs(ordered([n['subject'] for n in p['nodes']]))
                    for n in p['nodes']:
                        key = ('content',)+c.key(n['subject']); body = [n['content_digest'],n['byte_length']]
                        need(key not in identities or identities[key] == body,'content-rebind'); identities[key] = body
                if kind == 'scan-policy':
                    slot = kind,c.slot(p['context'])
                    for name in ('evidence','upstream','rules'): refs(p[name])
                    for name in ('modes','representations','allowed_severities'): sequence(p[name])
                    for values in p['scopes'].values(): refs(values)
                if kind == 'scan-evidence':
                    for name in ('coverage','rules'): refs(p[name])
                    for name in ('regions','findings','uncertainties'): sequence(p[name])
                    refs(ordered([n['subject'] for n in p['regions']]))
                    need((p['outcome'] == 'findings') == bool(p['findings']) or p['outcome'] == 'unknown','finding-contradiction')
                    key = c.key(p['attestation']); need(key not in attestations or attestations[key] == p,'attestation-rebind'); attestations[key] = p
                if kind == 'scan-prerequisite':
                    refs(p['coverage']); refs(p['dependencies']); slot = kind,c.slot(p['context']),c.slot(p['decision'])
            need(slot not in slots or slots[slot] == c.slot(ref),'semantic-slot-conflict'); slots[slot] = c.slot(ref)
        return bindings,identities,slots,attestations

    def _owned(self,ref,kind):
        p = self._artifact.resolve(ref,kind)
        need(c.record(kind,ref['id'],p,ref['revision'])['ref'] == ref,'damaged-artifact-record')
        return p

    def _owner(self,db,adb,q):
        ctx = self._current(db,q['context'],'scan-context',q); subject = ctx['subject']
        version = self._owned(subject,'artifact-revision'); artifact = self._owned(version['artifact'],'artifact')
        identity = a.artifact_id(artifact['scope'],artifact['name'])
        need(version['artifact']['id'] == identity and self._artifact._artifacts.get(identity) == version['artifact'],'artifact-identity')
        rows = [r for r in self._artifact._records.values() if r['ref']['kind'] == 'artifact-revision' and r['payload']['artifact'] == version['artifact']]
        previous = None
        for number,row in enumerate(sorted(rows,key=lambda r:r['payload']['number']),1):
            ref = row['ref']; p = self._owned(ref,'artifact-revision'); creation = self._owned(p['creation_decision'],'promotion'); request = creation['request']
            need(p['number'] == number and p['previous'] == previous and ref['revision'] == '1' and
                 ref['id'] == common.canonical_json(['ct11.artifact-revision',identity,str(number)]).decode(),'damaged-artifact-chain')
            need((request['operation'],request['source'],request['scope'],request['target'],request['expected']) ==
                 ('promote',p['source'],artifact['scope'],artifact['name'],previous),'artifact-creation-binding')
            previous = ref
        need(previous == self._artifact._versions.get(identity) and any(r['ref'] == subject for r in rows),'damaged-artifact-chain')
        creation = self._owned(version['creation_decision'],'promotion')['request']
        need((artifact['scope'],creation['actor']) == (q['scope'],q['actor']),'artifact-owner-binding')
        actual,_,source = self._artifact.source_for(adb,subject,q['scope'],False)
        need(actual == version and all(version[k] == source[k] for k in ('content_digest','content_length','declared_media','observed_media','lineage','producer')) and version['source_reference'] == source['source'],'artifact-source-binding')
        destination = ctx['intent']['destination']; adb.lineage.scope(destination['scope']); adb.lineage.actor(destination['actor'])
        need((destination['scope'],destination['actor']) == (q['scope'],q['actor']),'destination-lineage')
        return ctx,version

    def _available(self,db,ref,kind,q):
        if c.key(ref) not in db.records: return None
        p = db.resolve(ref,kind)
        need((p['scope'],p['actor'],p['context']) == (q['scope'],q['actor'],q['context']),'input-binding')
        return p

    def _closure(self,p,ctx,version):
        need(p['subject'] == ctx['subject'],'closure-subject')
        nodes = {c.slot(n['subject']):n for n in p['nodes']}; roots = [n for n in p['nodes'] if n['parent'] is None]
        need(len(roots) == 1 and roots[0]['subject'] == ctx['subject'] and roots[0]['relation'] == 'root','closure-root')
        root = roots[0]
        need((root['content_digest'],root['byte_length'],root['declared_media']) == (version['content_digest'],version['content_length'],version['declared_media']),'closure-root-bytes')
        need(version['observed_media'] is None or root['observed_media'] == version['observed_media'],'closure-root-representation')
        def visit(node,trail):
            key = c.slot(node['subject']); need(key not in trail,'closure-cycle')
            if node['parent'] is None: return
            parent = nodes.get(c.slot(node['parent']))
            need(node['relation'] != 'root' and node['subject']['kind'] == 'scan-content' and parent is not None and parent['subject'] == node['parent'],'closure-parent')
            visit(parent,trail | {key})
        for node in p['nodes']: visit(node,set())
        return ordered([n['subject'] for n in p['nodes']])

    def _graph(self,db,q,ctx,coverage,structural=False):
        nodes = {}
        for ref in q['upstream']:
            p = self._available(db,ref,'scan-prerequisite',q) if structural else self._current(db,ref,'scan-prerequisite',q)
            if p is None: continue
            intent = ctx['intent']; kind = p['decision']['kind']; issuer,positive = ROLES[kind]
            need((p['context'],p['artifact'],p['action'],p['purpose'],p['destination']) == (q['context'],ctx['subject'],intent['action'],intent['purpose'],intent['destination']),'upstream-binding')
            need(p['issuer'] == issuer and p['outcome'] in (positive,'denied','failed','unresolved'),'upstream-owner')
            if coverage is not None:
                need(p['subject'] in coverage and all(x in coverage for x in p['coverage']),'upstream-subject')
                if p['subject'] != ctx['subject']: need(p['coverage'] == [p['subject']],'upstream-subject')
            key = c.slot(p['decision']); need(key not in nodes,'duplicate-upstream'); nodes[key] = p
        done = set()
        def visit(ref,trail):
            key = c.slot(ref); need(ref['kind'] != 'artifact-scan-decision','governance-cycle'); need(key not in trail,'upstream-cycle')
            p = nodes.get(key)
            if structural and (p is None or p['decision'] != ref): return
            need(p is not None and p['decision'] == ref,'upstream-coverage')
            if key in done: return
            for child in p['dependencies']: visit(child,trail | {key})
            done.add(key)
        for p in nodes.values(): visit(p['decision'],set())
        return list(nodes.values())

    def _structural(self,db,q,ctx,version):
        for name in ('evidence','upstream','coverage'): refs(q[name])
        policy = self._available(db,q['policy'],'scan-policy',q)
        if policy is not None: need(all(policy[k] == q[k] for k in ('closure','evidence','upstream')),'policy-set-binding')
        closure = self._available(db,q['closure'],'scan-closure',q)
        coverage = self._closure(closure,ctx,version) if closure is not None else None
        self._graph(db,q,ctx,coverage,True)
        for ref in q['evidence']:
            ev = self._available(db,ref,'scan-evidence',q)
            if ev is not None and policy is not None: need(ev['authority'] == policy['evidence_authority'],'evidence-authority')

    def _inputs(self,db,adb,q,ctx,version):
        need(ctx['state'] == 'active','input-inactive')
        need(adb.current.get(c.slot(version['source'])) == version['source'],'source-not-current')
        self._artifact.source_for(adb,ctx['subject'],q['scope'],True)
        policy = self._current(db,q['policy'],'scan-policy',q); closure = self._current(db,q['closure'],'scan-closure',q)
        need(policy['state'] == 'active','input-inactive'); coverage = self._closure(closure,ctx,version); intent = ctx['intent']
        need(intent['mode'] in policy['modes'],'interpretation-mode-coverage')
        need(all(all(x in policy['scopes'][k] for x in values) for k,values in intent['scopes'].items()),'scope-coverage')
        need(closure['state'] == 'complete' and all(n['state'] == 'complete' for n in closure['nodes']),'closure-incomplete')
        need(all(n['observed_media'] is not None and {k:n[k] for k in ('declared_media','observed_media')} in policy['representations'] for n in closure['nodes']),'representation-coverage')
        need(q['coverage'] == coverage,'evidence-coverage')
        ev = self._current(db,q['evidence'][0],'scan-evidence',q)
        need(ev['context'] == q['context'] and ev['authority'] == policy['evidence_authority'],'evidence-authority')
        need(ev['closure'] == q['closure'] and ev['closure_digest'] == c.digest(closure['nodes']) and all(ev[k] == policy[k] for k in ('rule_set','rules','profile','engine_input','scanner')),'evidence-input-drift')
        need(ev['coverage'] == coverage and ordered([r['subject'] for r in ev['regions']]) == coverage,'evidence-coverage')
        need(all(r['status'] == 'complete' for r in ev['regions']) and ev['state'] == 'complete','evidence-incomplete')
        need(all(f['subject'] in coverage and f['rule'] in policy['rules'] for f in ev['findings']),'finding-binding')
        upstream = self._graph(db,q,ctx,coverage)
        for kind in ROLES:
            selected = [p for p in upstream if p['decision']['kind'] == kind]
            need(selected and ordered([r for p in selected for r in p['coverage']]) == coverage,'upstream-coverage')
        for p in upstream:
            need(p['state'] == 'active','input-inactive')
            if p['decision']['kind'] == 'content-interpretation-safety-decision': need(p['mode'] == intent['mode'],'interpretation-mode-coverage')
            else: need(p['mode'] is None,'upstream-mode-binding')
        if policy['effect'] == 'deny' or ev['revocation'] == 'revoked' or any(f['severity'] not in policy['allowed_severities'] for f in ev['findings']) or any(p['outcome'] in ('denied','failed') for p in upstream): return 'failed'
        if policy['effect'] == 'unknown' or ev['outcome'] == 'unknown' or ev['revocation'] == 'unknown' or ev['uncertainties'] or any(p['outcome'] == 'unresolved' for p in upstream): return 'unresolved'
        return 'passed'

    def _head(self,key):
        ref = self._heads.get(key); rows = [r for r in self._records.values() if r['ref']['kind'] == 'artifact-scan-decision' and c.slot(r['payload']['request']['context']) == key]
        previous = None
        for number,row in enumerate(sorted(rows,key=lambda r:int(r['ref']['revision'])),1):
            r,p = row['ref'],row['payload']
            need(r['id'] == c.digest(['ct29.decision',list(key)]) and r['revision'] == str(number) and p['previous'] == previous and c.record(r['kind'],r['id'],p,r['revision']) == row,'damaged-scan-head'); previous = r
        need(ref == previous,'damaged-scan-head'); return ref

    def _decide(self,db,adb,q,event,fresh):
        ctx,version = self._owner(db,adb,q); self._structural(db,q,ctx,version)
        old = self._head(c.slot(q['context'])); need(q['expected'] == old,'scan-expected-current'); need(q['expires_at'] > q['now'],'scan-expiry')
        try: outcome = self._inputs(db,adb,q,ctx,version); reason = 'exact-current-inputs-'+outcome
        except Rejection as error:
            if error.code not in DOMAIN_GAPS: raise
            outcome,reason = 'unresolved',error.code
        body = dict(issuer=q['issuer'],request=q,artifact=ctx['subject'],version=version,intent=ctx['intent'],previous=old,outcome=outcome,reason=reason,event=event)
        row = c.record('artifact-scan-decision',c.digest(['ct29.decision',list(c.slot(q['context']))]),body,str(int(old['revision'])+1) if old else '1')
        fresh.append(row); self._heads[c.slot(q['context'])] = row['ref']; return dict(decision=row['ref'],outcome=outcome)

    def _consume(self,db,adb,q):
        body = self.resolve(q['decision'],'artifact-scan-decision'); original = body['request']; intent = body['intent']
        need(self._head(c.slot(q['context'])) == q['decision'] and body['outcome'] == 'passed','scan-not-current-positive')
        need(all(q[k] == original[k] for k in ('context','scope','actor')) and q['subject'] == body['artifact'] and all(q[k] == intent[k] for k in ('action','purpose','destination','mode')),'scan-consumer-binding')
        need(q['now'] < original['expires_at'],'scan-expired'); current = dict(original,now=q['now'])
        ctx,version = self._owner(db,adb,current); self._structural(db,current,ctx,version)
        need(self._inputs(db,adb,current,ctx,version) == 'passed','scan-input-drift')
        return dict(decision=q['decision'],fixture_scan_passed=True)

    def _apply(self,e,q,db,adb,knowledge):
        event = c.record('scan-event',c.digest(['ct29.event',q['issuer'],q['idempotency']]),dict(request=q,payload_digest=e['payload_digest'],source_base=self._base)); fresh = [event]
        if q['operation'] == 'decide': result = self._decide(db,adb,q,event['ref'],fresh)
        elif q['operation'] == 'consume': result = self._consume(db,adb,q)
        else:
            inner = q['artifact_envelope']; iq = inner['request']
            need(inner['database'] == adb.data and iq['operation'] == 'promote' and (iq['scope'],iq['actor']) == (q['scope'],q['actor']),'artifact-request-binding')
            need(iq['idempotency'] not in self._artifact._replays,'historical-source-not-fresh')
            result = dict(artifact_result=self._artifact.apply(inner))
        fresh.append(c.record('scan-publication-intent',c.digest(['ct29.publication',q['issuer'],q['idempotency']]),dict(issuer='BP03R3-ArtifactScan',event=event['ref'],facts=[r['ref'] for r in fresh[1:]])))
        bindings,identities,slots,attestations = knowledge
        for key,digest in self._artifact._bindings.items(): need(key not in bindings or bindings[key] == digest,'artifact-reference-rebind'); bindings[key] = digest
        for row in fresh:
            bounded(row,'record')
            for ref in c.walk_refs(row): need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'],'owned-reference-rebind'); bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        self._bindings,self._identities,self._slots,self._attestations = bindings,identities,slots,attestations
        for row in db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref),0),int(ref['revision']))
        for row in adb.data['records']:
            if row['ref']['kind'] == 'source':
                ref,p = row['ref'],row['payload']; prior = self._artifact._source_heads.get(c.slot(ref))
                if prior is None or int(prior['revision']) < int(ref['revision']): self._artifact._source_heads[c.slot(ref)] = ref
                self._artifact._source_bindings[c.key(p['source'])] = {k:copy.deepcopy(v) for k,v in p.items() if k != 'previous'}
        for ref in c.walk_refs(adb.data): self._artifact._bindings[c.key(ref)] = ref['digest']
        self._artifact._lineage = adb.lineage
        self._history.append(e); self._now = q['now']; self._bytes += bounded(e,'envelope')
        result.update(fixture_conformant=True,records=fresh,**NO_GRANTS)
        self._replays[(q['issuer'],q['idempotency'])] = e['payload_digest'],copy.deepcopy(result); return copy.deepcopy(result)

    def apply(self,envelope):
        e,q,db,adb = self._decode(envelope); replay = self._replays.get((q['issuer'],q['idempotency']))
        if replay is not None: need(replay[0] == e['payload_digest'],'idempotency-conflict'); return copy.deepcopy(replay[1])
        knowledge = self._prepare(e,q,db,adb)
        need(q['now'] >= self._now,'time-rollback'); need(len(self._history) < 32 and self._bytes+bounded(e,'envelope') <= 8*1024*1024,'history-limit')
        schemas = (self.schemas,self._artifact.schemas,self._artifact.schemas.lineage)
        staged = copy.deepcopy(self,{id(x):x for x in schemas}); result = staged._apply(e,q,db,adb,knowledge)
        self.__dict__ = staged.__dict__; return result


SOURCE_SPEC = (
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Scope and authority','## Content safety and confused-deputy boundary'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Artifact scan predicate',None),
    ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP03R3-004-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP03R3-004-R1 -->'))


def check_source():
    expected = []
    for name,sha,start,end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT/name,sha).decode();tail = text.split(start,1)[1]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=start+(tail.split(end,1)[0] if end else tail)))
    need(common.read_json(ROOT/'catalog.json') == {'revision':launcher.REVISION,'sources':expected},'source-projection-drift'); a.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true',required=True);parser.parse_args()
    check_source();sys.path.insert(0,str(ROOT/'tests'));from test_artifact_scan_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
