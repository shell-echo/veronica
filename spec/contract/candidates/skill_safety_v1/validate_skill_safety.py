#!/usr/bin/env python3
"""Finite Skill Safety owner; actual CT13 classification, protected upstream projections."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'skill_v1/schemas/skill.schema.json', 'd525b1c65f083ba38587d9d4069eea39e03a06cb49f322f48cd9226065fb5fb1')
s = launcher.load_checked('_ct28_skill', ROOT.parent / 'skill_v1/validate_skill.py', 'd1f8934232e1fe9a31de925734c3e07f5bff048b39ecb89bcf07e30a9252f7ef')
c, common, need, Rejection, ordered = s.c, s.common, s.need, s.Rejection, s.ordered
NO_GRANTS = dict(s.NO_GRANTS, data_handling=False, artifact_scan=False, interpretation=False, promotion=False)
ROLES = {
    'content-safety-decision': ('BP03R3-ContentSafety', 'satisfied'),
    'content-interpretation-safety-decision': ('BP03R3-InterpretationSafety', 'allowed'),
    'artifact-scan-decision': ('BP03R3-ArtifactScan', 'passed'),
    'data-classification': ('BP03R2-Classification', 'classified'),
    'privacy-access-decision': ('BP03R2-Privacy', 'permitted'),
    'data-lifecycle-decision': ('BP03R2-Lifecycle', 'permitted'),
    'data-export-decision': ('BP03R2-Export', 'permitted')}
DOMAIN_GAPS = frozenset(('input-missing', 'input-stale', 'input-expired', 'input-inactive',
    'classification-not-current', 'classification-input-drift', 'classification-reassessment', 'input-cut',
    'classification-unresolved', 'policy-coverage', 'evidence-coverage', 'evidence-incomplete', 'evidence-dependency-coverage',
    'dependency-coverage', 'dependency-not-immutable', 'dynamic-load-outside-closure',
    'source-conflict', 'signer-conflict', 'scope-coverage', 'upstream-coverage', 'upstream-not-positive',
    'mapping-missing', 'mapping-inactive', 'interpretation-mode-coverage'))


def sequence(values):
    need(values == ordered(values) and len({c.digest(x) for x in values}) == len(values), 'noncanonical-sequence')


def refs(values):
    sequence(values)
    need(len({c.slot(x) for x in values}) == len(values), 'duplicate-logical-reference')


def input_cut(db, base):
    return c.digest(dict(base=base, records=sorted(row['ref']['digest'] for row in db['records']),
                         current=ordered(db['current']), skill=s.input_cut(db['skill'])))


def bounded(value, definition):
    if definition not in ('envelope','database'):
        common.json_value(value); return 0
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x); total += len(common.canonical_json(x))
    if definition == 'envelope':
        need(type(value) is dict and set(value) == {'database','request','payload_digest'}, 'container-shape')
        charge(value['request']); charge(value['payload_digest']); value = value['database']
    need(type(value) is dict and set(value) == {'records','current','skill'}, 'container-shape')
    need(type(value['records']) is list and len(value['records']) <= 96, 'record-count')
    for row in value['records']: charge(row)
    charge(value['current']); total += s.bounded(value['skill'],'database')
    need(total <= 1024 * 1024, 'envelope-size'); return total


class Schemas(s.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/skill_safety.schema.json')
        need(data.get('$id') == 'urn:veronica:ct28:unissued:skill-safety' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format','$dynamicRef','$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'],c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data,registry=registry)

    def check(self,value,definition='envelope'):
        bounded(value,definition)
        need(definition in self.validator.schema['$defs'],'schema-definition')
        validator = self.validator.evolve(schema={'$ref':self.validator.schema['$id']+'#/$defs/'+definition})
        need(next(validator.iter_errors(value),None) is None,'schema')
        def labels(x):
            if type(x) is str: common.identity_parts(['ct28.label','value',x])
            elif type(x) is dict:
                for key,child in x.items():
                    if key != 'content_hex': labels(child)
            elif type(x) is list:
                for child in x: labels(child)
        labels(value)


class Model:
    def __init__(self,skill_history=(),history=(),schemas=None):
        self.schemas = schemas or Schemas()
        self._skill = s.Model(skill_history)
        self._base = c.digest(['ct28',[e['payload_digest'] for e in skill_history]])
        self._records,self._heads,self._bindings,self._replays = {},{},{},{}
        self._bindings.update(self._skill._bindings)
        self._observed,self._slots,self._identities,self._attestations = {},{},{},{}
        self._history,self._now,self._bytes = [],0,0
        need(type(history) in (list,tuple) and len(history) <= 32,'history-limit')
        need(sum(bounded(e,'envelope') for e in history) <= 8*1024*1024,'history-size')
        for e in history:
            self.schemas.check(e)
            need((e['request']['issuer'],e['request']['idempotency']) not in self._replays,'duplicate-history-event')
            self.apply(e)

    def history(self): return copy.deepcopy(self._history)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()),heads=self._heads,now=self._now,
                                  source_base=self._base,skill=self._skill.snapshot()))

    def resolve(self,ref,kind):
        row = self._records.get(c.key(ref))
        need(ref['kind'] == kind and row is not None and row['ref'] == ref and
             c.record(kind,ref['id'],row['payload'],ref['revision']) == row,'unresolved-safety-record')
        return copy.deepcopy(row['payload'])

    def _current(self,db,ref,kind,q):
        need(ref['kind'] == kind,'input-kind')
        row = db.records.get(c.key(ref)); need(row is not None,'input-missing')
        p = db.resolve(ref,kind)
        high = max([int(r['ref']['revision']) for r in db.data['records'] if c.slot(r['ref']) == c.slot(ref)])
        need(db.current.get(c.slot(ref)) == ref and int(ref['revision']) >= max(high,self._observed.get(c.slot(ref),0)), 'input-stale')
        need((p['scope'],p['actor']) == (q['scope'],q['actor']),'input-lineage')
        need(p['valid_from'] <= q['now'] < p['expires_at'],'input-expired')
        return p

    def _decode(self,envelope):
        self.schemas.check(envelope); e = copy.deepcopy(envelope); q = e['request']
        db = c.Database(e['database'],self.schemas)
        skill = s.Database(e['database']['skill'],self._skill.schemas)
        need(q['source_base'] == self._base and q['input_cut'] == input_cut(e['database'],self._base),'input-cut')
        need(e['payload_digest'] == c.digest(q),'payload-digest')
        skill.lineage.scope(q['scope']); skill.lineage.actor(q['actor'])
        scope = skill.lineage.actor_scope(q['actor'])
        need(all(scope[k] == q['scope'][k] for k in scope if k != 'kind' and k in q['scope']),'actor-lineage')
        return e,q,db,skill

    def _prepare(self,e,q,db,skill):
        if self._skill._lineage is not None: self._skill._lineage.preserved_by(skill.lineage)
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            key = c.key(ref)
            need(key not in bindings or bindings[key] == ref['digest'],'reference-rebind'); bindings[key] = ref['digest']
        identities,slots,attestations = copy.deepcopy(self._identities),dict(self._slots),copy.deepcopy(self._attestations)
        for row in db.data['records']:
            ref,p = row['ref'],row['payload']; kind = ref['kind']
            skill.lineage.scope(p['scope']); skill.lineage.actor(p['actor'])
            slot = c.slot(ref)
            if kind == 'skill-safety-context':
                intent = p['intent']
                for name in ('capabilities','dependency_roots','dynamic_loads'): refs(intent[name])
                for values in intent['scopes'].values(): refs(values)
                for name in ('sources','lineage'): refs(intent['origin'][name])
                permanent = [p['scope'],p['actor'],p['subject'],intent]
                need(c.slot(ref) not in identities or identities[c.slot(ref)] == permanent,'context-recycle')
                identities[c.slot(ref)] = permanent
                slot = kind,c.digest(permanent)
            else:
                if kind == 'skill-safety-policy':
                    slot = kind,c.slot(p['context'])
                    for name in ('actions','modes','classifications'): sequence(p[name])
                    for name in ('capabilities','isolation','sources','signers','evidence','dependencies','upstream','mappings'): refs(p[name])
                    for values in p['scopes'].values(): refs(values)
                if kind == 'skill-safety-evidence':
                    for name in ('coverage','capabilities','dynamic_loads','dependencies'): refs(p[name])
                    sequence(p['uncertainties'])
                    for name in ('sources','lineage'): refs(p['origin'][name])
                    for values in p['scopes'].values(): refs(values)
                    key = c.key(p['attestation'])
                    need(key not in attestations or attestations[key] == p,'attestation-rebind'); attestations[key] = p
                if kind == 'skill-dependency':
                    refs(p['children']); slot = kind,c.slot(p['context']),c.slot(p['dependency'])
                    key = ('dependency-content',)+c.key(p['dependency'])
                    immutable = {name:p[name] for name in ('content_digest','byte_length','source','signer','children')}
                    need(key not in identities or identities[key] == immutable,'dependency-content-rebind')
                    identities[key] = immutable
                if kind == 'skill-prerequisite': refs(p['coverage']); refs(p['dependencies']); slot = kind,c.slot(p['context']),c.slot(p['decision'])
                if kind == 'skill-scan-mapping': slot = kind,c.slot(p['context']),c.slot(p['content']),c.slot(p['artifact'])
            need(slot not in slots or slots[slot] == c.slot(ref),'semantic-slot-conflict'); slots[slot] = c.slot(ref)
        return bindings,identities,slots,attestations

    def _owner(self,db,skill,q):
        ctx = self._current(db,q['context'],'skill-safety-context',q)
        package = self._skill.resolve(ctx['subject'],'skill-revision')
        creator = self._skill.resolve(package['request'],'skill-request')['request']
        need((package['scope'],creator['actor']) == (q['scope'],q['actor']),'skill-owner-binding')
        need(self._skill._heads.get(package['skill']['id']) == ctx['subject'],'skill-not-current')
        intent = ctx['intent']; destination = intent['destination']
        skill.lineage.scope(destination['scope']); skill.lineage.actor(destination['actor'])
        need((destination['scope'],destination['actor']) == (q['scope'],q['actor']),'destination-lineage')
        sq = q['classification_request']
        self._skill.schemas.check(sq,'request')
        need(sq['operation'] == 'consume','classification-binding')
        need((sq['operation'],sq['subject'],sq['scope'],sq['actor'],sq['purpose']) ==
             ('consume',ctx['subject'],q['scope'],q['actor'],package['purpose']),'classification-binding')
        classification = self._skill.resolve(sq['classification'],'skill-classification')
        need(classification['subject'] == ctx['subject'] and classification['manifest_digest'] == package['manifest_digest'], 'classification-subject')
        return ctx,package,classification

    def _available(self,db,ref,kind,q):
        if c.key(ref) not in db.records: return None
        p = db.resolve(ref,kind)
        need((p['scope'],p['actor'],p['context']) == (q['scope'],q['actor'],q['context']),'input-binding')
        return p

    def _graphs(self,db,q,ctx,package,structural=False):
        deps,upstream = {},{}
        for ref in q['dependencies']:
            p = self._available(db,ref,'skill-dependency',q) if structural else self._current(db,ref,'skill-dependency',q)
            if p is None: continue
            need(p['context'] == q['context'],'dependency-binding')
            key = c.slot(p['dependency']); need(key not in deps,'duplicate-dependency'); deps[key] = p
        def dep_visit(ref,trail,seen):
            key = c.slot(ref); need(key not in trail,'dependency-cycle')
            p = deps.get(key)
            if structural and (p is None or p['dependency'] != ref): return
            need(p is not None and p['dependency'] == ref,'dependency-coverage'); seen.add(c.key(ref))
            for child in p['children']: dep_visit(child,trail | {key},seen)
        for p in deps.values(): dep_visit(p['dependency'],set(),set())
        seen = set()
        for root in ctx['intent']['dependency_roots']: dep_visit(root,set(),seen)
        if not structural:
            need(seen == {c.key(p['dependency']) for p in deps.values()},'dependency-coverage')
            need(all(p['state'] == 'immutable' for p in deps.values()),'dependency-not-immutable')
            need(all(c.key(ref) in seen for ref in ctx['intent']['dynamic_loads']),'dynamic-load-outside-closure')
        for ref in q['upstream']:
            p = self._available(db,ref,'skill-prerequisite',q) if structural else self._current(db,ref,'skill-prerequisite',q)
            if p is None: continue
            intent = ctx['intent']; kind = p['decision']['kind']; issuer,positive = ROLES[kind]
            need((p['context'],p['package'],p['action'],p['purpose'],p['destination']) ==
                 (q['context'],ctx['subject'],intent['action'],intent['purpose'],intent['destination']),'upstream-binding')
            need(p['issuer'] == issuer and p['outcome'] in (positive,'denied','failed','unresolved'),'upstream-owner')
            need(all(ref in package['closure'] for ref in p['coverage']),'upstream-subject')
            if kind != 'artifact-scan-decision':
                need(p['subject'] == ctx['subject'] or p['subject'] in package['closure'],'upstream-subject')
                if p['subject']['kind'] == 'content': need(p['coverage'] == [p['subject']],'upstream-subject')
            else: need(p['subject']['kind'] == 'artifact-revision','upstream-subject')
            key = c.slot(p['decision']); need(key not in upstream,'duplicate-upstream'); upstream[key] = p
        def visit(ref,trail):
            key = c.slot(ref); need(ref['kind'] != 'skill-safety-decision','governance-cycle')
            need(key not in trail,'upstream-cycle'); p = upstream.get(key)
            if structural and (p is None or p['decision'] != ref): return
            need(p is not None and p['decision'] == ref,'upstream-coverage')
            for child in p['dependencies']: visit(child,trail | {key})
        for p in upstream.values(): visit(p['decision'],set())
        return list(deps.values()),list(upstream.values())

    def _structural(self,db,q,ctx,package):
        for name in ('evidence','dependencies','upstream','mappings','coverage'): refs(q[name])
        policy = self._available(db,q['policy'],'skill-safety-policy',q)
        if policy is not None:
            need(all(q[k] == policy[k] for k in ('evidence','dependencies','upstream','mappings')),'policy-set-binding')
        for ref in q['evidence']:
            ev = self._available(db,ref,'skill-safety-evidence',q)
            if ev is not None and policy is not None:
                need(ev['authority'] == policy['evidence_authority'],'evidence-binding')
        self._graphs(db,q,ctx,package,structural=True)
        for ref in q['mappings']:
            p = self._available(db,ref,'skill-scan-mapping',q)
            if p is not None:
                nodes = [x for x in package['manifest']['contents'] if x['subject'] == p['content']]
                need(p['package'] == ctx['subject'] and len(nodes) == 1,'mapping-subject')
                need((p['content_digest'],p['byte_length']) == (nodes[0]['content_digest'],nodes[0]['content_length']),'mapping-bytes')

    def _inputs(self,db,skill,q,ctx,package):
        need(ctx['state'] == 'active','input-inactive')
        sq = q['classification_request']
        actual = self._skill.consume(dict(database=skill.data,request=sq,payload_digest=c.digest(sq)))
        need(actual['outcome'] != 'unresolved','classification-unresolved')
        policy = self._current(db,q['policy'],'skill-safety-policy',q); intent = ctx['intent']
        need(policy['state'] == 'active','input-inactive')
        need(intent['action'] in policy['actions'] and intent['mode'] in policy['modes'] and
             actual['outcome'] in policy['classifications'],'policy-coverage')
        need(intent['action'] != 'execute' or intent['mode'] == ['interpretation.mode','veronica','execute','1'],'interpretation-mode-coverage')
        need(all(x in policy['capabilities'] for x in intent['capabilities']) and intent['isolation'] in policy['isolation'],'policy-coverage')
        need(all(all(x in policy['scopes'][k] for x in values) for k,values in intent['scopes'].items()),'scope-coverage')
        sources = ordered(list({c.key(x):x for n in package['manifest']['contents'] for x in n['provenance']}.values()))
        lineage = ordered(list({c.key(x):x for n in package['manifest']['contents'] for x in n['lineage']}.values()))
        need(intent['origin']['sources'] == sources and intent['origin']['lineage'] == lineage and all(x in policy['sources'] for x in sources),'source-conflict')
        need(intent['origin']['signer'] in policy['signers'],'signer-conflict')
        deps,upstream = self._graphs(db,q,ctx,package)
        need(all(p['source'] in policy['sources'] and p['signer'] in policy['signers'] for p in deps),'source-conflict')
        coverage = ordered(package['closure']+[p['dependency'] for p in deps])
        need(q['coverage'] == coverage,'evidence-coverage')
        ev = self._current(db,q['evidence'][0],'skill-safety-evidence',q)
        need((ev['context'],ev['authority']) == (q['context'],policy['evidence_authority']),'evidence-binding')
        need(ev['origin'] == intent['origin'],'source-conflict')
        need(ev['dependencies'] == q['dependencies'],'evidence-dependency-coverage')
        need(ev['coverage'] == coverage,'evidence-coverage')
        need((ev['capabilities'],ev['isolation'],ev['scopes'],ev['dynamic_loads']) ==
             (intent['capabilities'],intent['isolation'],intent['scopes'],intent['dynamic_loads']),'evidence-binding')
        need(ev['state'] == 'complete' and ev['provenance'] == 'verified','evidence-incomplete')
        required = set(ROLES)-{'artifact-scan-decision'}
        if policy['scan_required']: required.add('artifact-scan-decision')
        for kind in required:
            selected = [p for p in upstream if p['decision']['kind'] == kind]
            need(selected and ordered([ref for p in selected for ref in p['coverage']]) == package['closure'],'upstream-coverage')
        mappings = [self._current(db,ref,'skill-scan-mapping',q) for ref in q['mappings']]
        for p in upstream:
            need(p['state'] == 'active','input-inactive')
            if p['decision']['kind'] == 'content-interpretation-safety-decision':
                need(p['mode'] == intent['mode'],'interpretation-mode-coverage')
            else: need(p['mode'] is None,'upstream-mode-binding')
            if p['decision']['kind'] == 'artifact-scan-decision':
                for content in p['coverage']:
                    selected = [m for m in mappings if m['content'] == content and m['artifact'] == p['subject']]
                    need(len(selected) == 1,'mapping-missing'); need(selected[0]['state'] == 'accepted','mapping-inactive')
        if policy['effect'] == 'deny' or ev['finding'] == 'denied' or ev['revocation'] == 'revoked' or any(p['outcome'] in ('denied','failed') for p in upstream): return 'denied'
        if policy['effect'] == 'unknown' or ev['finding'] == 'unknown' or ev['revocation'] == 'unknown' or ev['uncertainties'] or any(p['outcome'] == 'unresolved' for p in upstream): return 'unresolved'
        return 'satisfied'

    def _head(self,key):
        ref = self._heads.get(key)
        rows = [r for r in self._records.values() if r['ref']['kind'] == 'skill-safety-decision' and c.slot(r['payload']['request']['context']) == key]
        previous = None
        for i,row in enumerate(sorted(rows,key=lambda r:int(r['ref']['revision'])),1):
            r,p = row['ref'],row['payload']
            need(r['id'] == c.digest(['ct28.decision',list(key)]) and r['revision'] == str(i) and p['previous'] == previous and
                 c.record(r['kind'],r['id'],p,r['revision']) == row,'damaged-safety-head'); previous = r
        need(ref == previous,'damaged-safety-head')
        return ref

    def _decide(self,db,skill,q,event,fresh):
        ctx,package,classification = self._owner(db,skill,q)
        self._structural(db,q,ctx,package)
        old = self._head(c.slot(q['context'])); need(q['expected'] == old,'safety-expected-current')
        need(q['expires_at'] > q['now'],'safety-expiry')
        outcome,reason = 'unresolved','required-current-input-unresolved'
        try: outcome = self._inputs(db,skill,q,ctx,package); reason = 'exact-current-inputs-'+outcome
        except Rejection as error:
            if error.code not in DOMAIN_GAPS: raise
            reason = error.code
        body = dict(issuer=q['issuer'],request=q,package=ctx['subject'],manifest=package['manifest'],
                    classification=classification,intent=ctx['intent'],previous=old,outcome=outcome,reason=reason,event=event)
        row = c.record('skill-safety-decision',c.digest(['ct28.decision',list(c.slot(q['context']))]),body,str(int(old['revision'])+1) if old else '1')
        fresh.append(row); self._heads[c.slot(q['context'])] = row['ref']
        return dict(decision=row['ref'],outcome=outcome)

    def _consume(self,db,skill,q):
        body = self.resolve(q['decision'],'skill-safety-decision'); original = body['request']; intent = body['intent']
        need(self._head(c.slot(q['context'])) == q['decision'] and body['outcome'] == 'satisfied','safety-not-current-positive')
        need(all(q[k] == original[k] for k in ('context','scope','actor')) and q['subject'] == body['package'] and
             all(q[k] == intent[k] for k in ('action','purpose','destination','mode')),'safety-consumer-binding')
        need(q['now'] < original['expires_at'],'safety-expired')
        current = dict(original,now=q['now']); ctx,package,_ = self._owner(db,skill,current)
        self._structural(db,current,ctx,package)
        need(self._inputs(db,skill,current,ctx,package) == 'satisfied','safety-input-drift')
        return dict(decision=q['decision'],fixture_skill_safety_satisfied=True)

    def _apply(self,e,q,db,skill,knowledge):
        event = c.record('skill-safety-event',c.digest(['ct28.event',q['issuer'],q['idempotency']]),dict(request=q,payload_digest=e['payload_digest'],source_base=self._base))
        fresh = [event]
        if q['operation'] == 'decide': result = self._decide(db,skill,q,event['ref'],fresh)
        elif q['operation'] == 'consume': result = self._consume(db,skill,q)
        else:
            sq = q['skill_request']
            need(sq['operation'] in ('revise','classify') and (sq['scope'],sq['actor']) == (q['scope'],q['actor']),'skill-request-binding')
            need(sq['idempotency'] not in self._skill._replays,'historical-source-not-fresh')
            result = dict(skill_result=self._skill.apply(dict(database=skill.data,request=sq,payload_digest=c.digest(sq))))
        fresh.append(c.record('skill-safety-publication-intent',c.digest(['ct28.publication',q['issuer'],q['idempotency']]),dict(issuer='BP03R3-SkillSafety',event=event['ref'],facts=[r['ref'] for r in fresh[1:]])))
        bindings,identities,slots,attestations = knowledge
        for key,digest in self._skill._bindings.items():
            need(key not in bindings or bindings[key] == digest,'skill-reference-rebind'); bindings[key] = digest
        for row in fresh:
            bounded(row,'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'],'owned-reference-rebind'); bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        self._bindings,self._identities,self._slots,self._attestations = bindings,identities,slots,attestations
        for row in db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref),0),int(ref['revision']))
        # Successful observations, including unresolved decisions, remember supplied
        # CT13 high-water and attestation conflicts; omission cannot restore an old pass.
        for row in skill.data['records']:
            ref = row['ref']; previous = self._skill._observed_heads.get(c.slot(ref))
            if previous is None or int(previous['revision']) < int(ref['revision']): self._skill._observed_heads[c.slot(ref)] = ref
        for ref in c.walk_refs(skill.data): self._skill._bindings[c.key(ref)] = ref['digest']
        self._skill._attestations,self._skill._attestation_conflicts = self._skill.attestation_state(skill)
        self._skill._lineage = skill.lineage
        self._history.append(e); self._now = q['now']; self._bytes += bounded(e,'envelope')
        result.update(fixture_conformant=True,records=fresh,**NO_GRANTS)
        self._replays[(q['issuer'],q['idempotency'])] = e['payload_digest'],copy.deepcopy(result)
        return copy.deepcopy(result)

    def apply(self,envelope):
        e,q,db,skill = self._decode(envelope)
        replay = self._replays.get((q['issuer'],q['idempotency']))
        if replay is not None:
            need(replay[0] == e['payload_digest'],'idempotency-conflict'); return copy.deepcopy(replay[1])
        knowledge = self._prepare(e,q,db,skill)
        need(q['now'] >= self._now,'time-rollback')
        need(len(self._history) < 32 and self._bytes + bounded(e,'envelope') <= 8*1024*1024,'history-limit')
        schemas = (self.schemas,self._skill.schemas,self._skill.schemas.lineage)
        staged = copy.deepcopy(self,{id(x):x for x in schemas})
        result = staged._apply(e,q,db,skill,knowledge)
        self.__dict__ = staged.__dict__; return result


SOURCE_SPEC = (
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Scope and authority','## Content safety and confused-deputy boundary'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Skill safety predicate','## Artifact scan predicate'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Directed consumption and operation authorization',None),
    ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP03R3-003-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP03R3-003-R1 -->'))


def check_source():
    expected = []
    for name,sha,start,end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name,sha).decode(); tail = text.split(start,1)[1]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=start+(tail.split(end,1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision':launcher.REVISION,'sources':expected},'source-projection-drift')
    s.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT / 'tests'))
    from test_skill_safety_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
