#!/usr/bin/env python3
"""Finite per-mode interpretation owner; observations are protected fixture inputs."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'content_safety_v1/schemas/content_safety.schema.json', '37c0e6f55557a830ceec982fe5eadf4b3950de1f6b6bbaa9f396957f7925b90d')
s = launcher.load_checked('_ct27_content', ROOT.parent / 'content_safety_v1/validate_content_safety.py', '22be5d5f56e3145ca06eb0c2d5e172841c76e1de583a1c37b9777df398fbc9e2')
d, u, a, c, common, need, Rejection = s.d, s.u, s.a, s.c, s.common, s.need, s.Rejection
input_cut, bounded, ordered, sequence = s.input_cut, s.bounded, s.ordered, s.sequence
NO_GRANTS = dict(s.NO_GRANTS, interpretation_execution=False, resource_enforcement=False, skill_safety=False, artifact_scan=False)
CONTENT_KINDS = s.DATA_KINDS | {'safety-context', 'safety-policy', 'safety-evidence'}
DOMAIN_GAPS = s.DOMAIN_GAPS | frozenset((
    'safety-not-current-positive', 'safety-expired', 'safety-input-drift',
    'interpretation-context-inactive', 'interpretation-policy-inactive', 'interpretation-mode-unknown',
    'interpretation-format-unknown', 'interpretation-trait-unknown', 'interpretation-closure-incomplete',
    'interpretation-evidence-coverage', 'interpretation-evidence-incomplete', 'interpretation-coverage',
    'interpretation-resource-bound', 'interpretation-scope-bound', 'interpretation-behavior-bound',
    'interpretation-prerequisite-coverage', 'interpretation-prerequisite-inactive'))


def mode(name): return ['interpretation.mode', 'veronica', name, '1']


def intent_consumer(intent):
    """Local protected projection, not an invented upstream record payload."""
    return dict(kind='content-consumer', id=c.digest(['ct27.intent', intent]), revision='1', digest=c.digest(intent))


def safety_db(db):
    return dict(records=[r for r in db['records'] if r['ref']['kind'] in CONTENT_KINDS],
                current=[r for r in db['current'] if r['kind'] in CONTENT_KINDS], authorization=db['authorization'])


class Schemas(s.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/interpretation_safety.schema.json')
        need(data.get('$id') == 'urn:veronica:ct27:unissued:interpretation-safety' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)


    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'schema')
        # CT07's key-based modes check assumes strings. Here mode identities are
        # tuples; validate all label strings without interpreting arbitrary keys.
        def labels(x):
            if type(x) is str: common.identity_parts(['ct27.label', 'value', x])
            elif type(x) is dict:
                for key, child in x.items():
                    if key == 'text' and set(x) == {'id','text'}: continue
                    labels(child)
            elif type(x) is list:
                for child in x: labels(child)
        labels(value)


class View(s.View):
    @staticmethod
    def slot(ref, body):
        if ref['kind'] == 'interpretation-context': return ref['kind'], c.slot(body['safety_context'])
        if ref['kind'] == 'interpretation-policy': return ref['kind'], c.slot(body['context'])
        if ref['kind'] == 'interpretation-prerequisite': return ref['kind'], c.slot(body['decision'])
        return s.View.slot(ref, body)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, data_history=(), safety_history=(), history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        need(type(safety_history) in (list, tuple) and len(safety_history) <= 64, 'safety-history-limit')
        need(sum(bounded(e, 'envelope') for e in safety_history) <= 8 * 1024 * 1024, 'safety-history-size')
        need(all(e['request']['operation'] == 'decide' or (e['request']['operation'] == 'data' and
            e['request']['data_request']['operation'] == 'classify') for e in safety_history), 'bootstrap-interpretation-bypass')
        self._safety = s.Model(source_history, authorization_history, data_history, safety_history)
        self._auth = self._safety._auth
        self.schemas = schemas or Schemas()
        # CT26 has validated these digests and their database/source input cuts.
        # Hash the bounded commitments instead of flattening nested envelopes.
        self._base = c.digest(['ct27', self._base, a.base_digest(data_history), c.digest([e['payload_digest'] for e in safety_history])])
        self._bindings.update(self._safety._bindings)
        self._observed, self._slots = copy.deepcopy(self._safety._observed), copy.deepcopy(self._safety._slots)
        self._heads, self._adapters, self._identities = {}, {}, {}
        self._now = max(self._now, self._safety._now)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        need(sum(bounded(e, 'envelope') for e in history) <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            self.schemas.check(e)
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), heads=self._heads, adapters=self._adapters,
            identities=self._identities, now=self._now, source_base=self._base, safety=self._safety.snapshot()))

    def _decode(self, envelope):
        result = super()._decode(envelope); e, q, db, adb = result
        if q['operation'] in ('content', 'data'):
            inner = q['content_request']
            self._safety._decode(dict(database=safety_db(e['database']), request=inner, payload_digest=c.digest(inner)))
            need((inner['scope'], inner['actor'], inner['now']) == (q['scope'], q['actor'], q['now']), 'content-request-binding')
        return result

    def _prepare(self, envelope, decoded=None):
        e, q, prior, adb, bindings = super()._prepare(envelope, decoded)
        sdb = c.Database(safety_db(e['database']), self._safety.schemas)
        _, _, sv, _, _ = self._safety._prepare(envelope, (e, q, sdb, adb))
        view = View(prior.db, self._observed, self._slots)
        view.safety, view.identities = sv, copy.deepcopy(self._identities)
        for row in view.db.data['records']:
            ref, body = row['ref'], row['payload']
            if ref['kind'] == 'interpretation-context':
                self._closure(body['intent'], require_complete=False)
                permanent = [body['scope'], body['actor'], c.slot(body['safety_context']), c.digest(body['intent'])]
                identity = c.slot(ref)
                need(identity not in view.identities or view.identities[identity] == permanent, 'interpretation-context-recycle')
                view.identities[identity] = permanent
            if ref['kind'] == 'interpretation-policy':
                for name in ('modes','formats','representation_pairs','allowed_traits','allowed_behavior','evidence','prerequisites'):
                    sequence(body[name])
                for values in body['allowed_scopes'].values(): sequence(values)
            if ref['kind'] == 'interpretation-evidence':
                for name in ('coverage','uncertainties','omissions'): sequence(body[name])
            if ref['kind'] == 'interpretation-prerequisite':
                sequence(body['dependencies'])
                need(len({c.slot(x) for x in body['dependencies']}) == len(body['dependencies']), 'interpretation-duplicate-prerequisite')
        return e, q, view, adb, bindings

    def _owner_context(self, view, adb, q):
        # Establish the genuine operation/owner before any unresolved result can own a head.
        ctx = self._safety._data._current(view, q['context'], 'interpretation-context', q)
        intent = ctx['intent']
        sq = dict(q, context=ctx['safety_context'])
        content, op = self._safety._owner_context(view.safety, adb, sq)
        need(content['consumer'] == intent_consumer(intent), 'interpretation-intent-binding')
        need(op['payload_digest'] == c.digest(s.content_payload(content)), 'interpretation-operation-payload')
        need((intent['source_cut'], intent['purpose'], intent['destination']) ==
             (op['source_cut'], op['purpose'], op['target']), 'interpretation-operation-binding')
        need(len(content['mappings']) == 1 and content['mappings'][0]['subject'] == intent['subject'], 'interpretation-source-profile')
        subject = self._safety._data._current(view.safety, intent['subject'], 'data-subject', q)
        roots = [node for node in intent['closure'] if node['parent'] is None]
        need(len(roots) == 1 and roots[0]['relation'] == 'root' and roots[0]['subject'] == intent['subject'], 'interpretation-root')
        root = roots[0]
        sources = [row['payload'] for row in content['bp01_database']['records'] if row['ref'] == content['mappings'][0]['source']]
        need(len(sources) == 1, 'interpretation-source-missing'); source = sources[0]
        need(root['content_digest'] == subject['content_digest'] == c.digest(source['units']) and
             root['byte_length'] == len(common.canonical_json(source['units'])), 'interpretation-source-bytes')
        need(root['claimed'] == intent['claimed'] == dict(representation=source['representation'], media=source['media']) and
             root['observed'] == intent['observed'], 'interpretation-source-format')
        return ctx, content, op

    def _closure(self, intent, require_complete=True):
        nodes = intent['closure']; sequence(nodes); sequence(intent['active_behavior'])
        roots = [node for node in nodes if node['parent'] is None]
        need(len(roots) == 1 and roots[0]['relation'] == 'root' and roots[0]['subject'] == intent['subject'], 'interpretation-root')
        for values in intent['scopes'].values(): sequence(values)
        by_subject = {c.key(node['subject']): node for node in nodes}
        need(len({c.slot(node['subject']) for node in nodes}) == len(nodes), 'interpretation-duplicate-subject')
        depth = 0
        for node in nodes:
            sequence(node['traits'])
            seen, current, length = set(), node, 1
            while current['parent'] is not None:
                key = c.key(current['subject']); need(key not in seen, 'interpretation-closure-cycle'); seen.add(key)
                need(current['relation'] != 'root', 'interpretation-root')
                parent = by_subject.get(c.key(current['parent']))
                need(parent is not None and parent['subject'] == current['parent'], 'interpretation-parent-missing')
                current, length = parent, length + 1
            need(current['subject'] == intent['subject'], 'interpretation-detached-closure')
            depth = max(depth, length)
        # Even an explicit policy cannot turn an uninspected region into complete coverage.
        if require_complete:
            need(all(node['state'] == 'complete' and not set(node['traits']) &
                 {'encrypted','unknown','mutable','partial','resource_unbounded'} for node in nodes), 'interpretation-closure-incomplete')
        return ordered([node['subject'] for node in nodes]), dict(input_bytes=next(node['byte_length'] for node in nodes if node['parent'] is None),
            expanded_bytes=sum(node['byte_length'] for node in nodes), nodes=len(nodes), depth=depth)

    def _prerequisites(self, view, q, policy, intent, coverage, structural_only=False):
        if policy is not None:
            need(q['prerequisites'] == policy['prerequisites'], 'interpretation-prerequisite-set-binding')
        rows, outcomes = {}, []
        for ref in q['prerequisites']:
            if structural_only:
                # Inspect every available branch before any missing/currentness
                # gap can issue unresolved and conceal a known forbidden edge.
                if c.key(ref) not in view.db.records: continue
                p = view.db.resolve(ref, 'interpretation-prerequisite')
                need((p['scope'],p['actor']) == (q['scope'],q['actor']), 'input-lineage')
            else:
                p = self._safety._data._current(view, ref, 'interpretation-prerequisite', q)
            sequence(p['dependencies'])
            need(p['context'] == q['context'] and p['subject'] in coverage, 'interpretation-prerequisite-binding')
            kind = p['decision']['kind']; issuer, positive = {'skill-safety-decision': ('BP03R3-SkillSafety','satisfied'),
                'artifact-scan-decision': ('BP03R3-ArtifactScan','passed')}[kind]
            need(p['issuer'] == issuer and p['outcome'] in (positive,'denied','failed','unresolved'), 'interpretation-prerequisite-owner')
            if not structural_only: need(p['state'] == 'active', 'interpretation-prerequisite-inactive')
            identity = c.slot(p['decision']); need(identity not in rows, 'interpretation-duplicate-prerequisite')
            rows[identity] = p
            outcomes.append('positive' if p['outcome'] == positive else p['outcome'])
        produced = intent['produces']
        def visit(ref, trail):
            identity = c.slot(ref)
            need(produced is None or identity != (produced['kind'], produced['id']), 'interpretation-governance-cycle')
            if ref == q['content_safety']: return
            need(identity not in trail, 'interpretation-prerequisite-cycle')
            p = rows.get(identity)
            if structural_only and (p is None or p['decision'] != ref): return
            need(p is not None and p['decision'] == ref, 'interpretation-prerequisite-coverage')
            for dep in p['dependencies']: visit(dep, trail | {identity})
        for p in rows.values(): visit(p['decision'], set())
        return outcomes

    def _inputs(self, view, adb, q):
        ctx, content, op = self._owner_context(view, adb, q); intent = ctx['intent']
        need(ctx['state'] == 'active', 'interpretation-context-inactive')
        sq = dict(q, context=ctx['safety_context'], decision=q['content_safety'])
        self._safety._satisfied(view.safety, adb, sq)
        policy = self._safety._data._current(view, q['policy'], 'interpretation-policy', q)
        need(policy['context'] == q['context'], 'interpretation-policy-binding')
        need(policy['state'] == 'active', 'interpretation-policy-inactive')
        for name in ('modes','formats','representation_pairs','allowed_traits','allowed_behavior','evidence','prerequisites'): sequence(policy[name])
        for values in policy['allowed_scopes'].values(): sequence(values)
        need(intent['mode'] in policy['modes'], 'interpretation-mode-unknown')
        need((intent['processor'],intent['profile']) == (policy['processor'],policy['profile']), 'interpretation-processor-binding')
        coverage, measured = self._closure(intent)
        need(coverage == q['coverage'], 'interpretation-coverage')
        for node in intent['closure']:
            need(node['claimed'] in policy['formats'] and node['observed'] in policy['formats'] and
                 dict(claimed=node['claimed'],observed=node['observed']) in policy['representation_pairs'], 'interpretation-format-unknown')
            need(all(t in policy['allowed_traits'] for t in node['traits']), 'interpretation-trait-unknown')
        need(all(x in policy['allowed_behavior'] for x in intent['active_behavior']), 'interpretation-behavior-bound')
        need(all(all(ref in policy['allowed_scopes'][key] for ref in refs) for key, refs in intent['scopes'].items()), 'interpretation-scope-bound')
        need(all(value <= policy['max_resources'][key] for key,value in intent['resources'].items()), 'interpretation-resource-bound')
        need(q['evidence'] == policy['evidence'] and len(q['evidence']) == 1, 'interpretation-evidence-coverage')
        ev = self._safety._data._current(view, q['evidence'][0], 'interpretation-evidence', q)
        need((ev['context'],ev['authority'],ev['mode'],ev['processor'],ev['profile'],ev['closure_digest'],ev['claimed'],ev['observed']) ==
             (q['context'],policy['evidence_authority'],intent['mode'],intent['processor'],intent['profile'],c.digest(intent['closure']),intent['claimed'],intent['observed']), 'interpretation-evidence-binding')
        for name in ('coverage','uncertainties','omissions'): sequence(ev[name])
        need(ev['state'] == 'complete', 'interpretation-evidence-incomplete')
        need(ev['coverage'] == coverage, 'interpretation-coverage')
        need(q['uncertainties'] == ev['uncertainties'] and q['omissions'] == ev['omissions'], 'interpretation-uncertainty-hidden')
        need(all(value <= intent['resources'][key] for key,value in ev['usage'].items()) and
             all(ev['usage'][key] >= value for key,value in measured.items()), 'interpretation-resource-bound')
        outcomes = self._prerequisites(view, q, policy, intent, coverage)
        if policy['effect'] == 'deny' or ev['finding'] == 'denied' or any(x in ('denied','failed') for x in outcomes): return 'denied'
        if policy['effect'] == 'unknown' or ev['finding'] == 'unknown' or 'unresolved' in outcomes or ev['uncertainties'] or ev['omissions']: return 'unresolved'
        return 'allowed'

    def _head(self, key):
        ref = self._heads.get(key)
        rows = [row for row in self._records.values() if row['ref']['kind'] == 'content-interpretation-safety-decision'
                and c.slot(row['payload']['request']['context']) == key]
        if not rows:
            need(ref is None, 'damaged-interpretation-head'); return None
        need(type(ref) is dict and set(ref) == {'kind','id','revision','digest'}, 'damaged-interpretation-head')
        previous = None
        for index, row in enumerate(sorted(rows, key=lambda r:int(r['ref']['revision'])), 1):
            current, body = row['ref'], row['payload']
            need(current['id'] == c.digest(['ct27.decision',list(key)]) and
                 c.record(current['kind'],current['id'],body,current['revision']) == row and
                 current['revision'] == str(index) and body['previous'] == previous, 'damaged-interpretation-head')
            previous = current
        need(ref == previous, 'damaged-interpretation-head')
        self.resolve(ref, 'content-interpretation-safety-decision'); return ref

    def _issue(self, view, adb, q, event, fresh):
        for name in ('evidence','coverage','prerequisites','uncertainties','omissions'): sequence(q[name])
        for name in ('evidence','coverage','prerequisites'):
            need(len({c.slot(ref) for ref in q[name]}) == len(q[name]), 'interpretation-duplicate-reference')
        ctx, _, _ = self._owner_context(view, adb, q)
        # The exact upstream owned record must exist even when its current result is negative.
        upstream = self._safety.resolve(q['content_safety'], 'content-safety-decision')['request']
        need((upstream['context'],upstream['scope'],upstream['actor']) == (ctx['safety_context'],q['scope'],q['actor']), 'interpretation-content-binding')
        policy = None
        if c.key(q['policy']) in view.db.records:
            policy = view.db.resolve(q['policy'], 'interpretation-policy')
            need((policy['scope'],policy['actor']) == (q['scope'],q['actor']), 'input-lineage')
            need(policy['context'] == q['context'], 'interpretation-policy-binding')
        coverage, _ = self._closure(ctx['intent'], require_complete=False)
        self._prerequisites(view, q, policy, ctx['intent'], coverage, structural_only=True)
        key = c.slot(q['context']); old = self._head(key)
        need(q['expected'] == old, 'interpretation-expected-current')
        if old is not None:
            prior = self.resolve(old, 'content-interpretation-safety-decision')['request']
            need((prior['scope'],prior['actor']) == (q['scope'],q['actor']), 'interpretation-decision-lineage')
        need(q['expires_at'] > q['now'], 'interpretation-expiry')
        outcome, reason = 'unresolved', 'required-current-input-unresolved'
        try: outcome = self._inputs(view, adb, q); reason = 'exact-current-inputs-' + outcome
        except Rejection as error:
            if error.code not in DOMAIN_GAPS: raise
            reason = error.code
        row = c.record('content-interpretation-safety-decision', c.digest(['ct27.decision',list(key)]),
            dict(issuer=q['issuer'],request=q,intent=ctx['intent'],content_inputs={k:upstream[k] for k in ('classifications','upstream')},
                 outcome=outcome,reason=reason,previous=old,event=event), str(int(old['revision'])+1) if old else '1')
        fresh.append(row); self._heads[key] = row['ref']
        return dict(decision=row['ref'],outcome=outcome)

    def _qualified(self, view, adb, q):
        body = self.resolve(q['decision'], 'content-interpretation-safety-decision'); original = body['request']
        need(self._head(c.slot(q['context'])) == q['decision'] and body['outcome'] == 'allowed', 'interpretation-not-current-positive')
        need(all(q[k] == original[k] for k in ('scope','actor','context')) and q['mode'] == body['intent']['mode'], 'interpretation-consumer-binding')
        need(q['now'] < original['expires_at'], 'interpretation-expired')
        need(self._inputs(view, adb, dict(original,now=q['now'])) == 'allowed', 'interpretation-input-drift')
        return body

    def _delegate(self, view, adb, q, event, fresh):
        inner = q['content_request']
        if q['operation'] == 'content':
            need(inner['operation'] == 'decide' or (inner['operation'] == 'data' and
                inner['data_request']['operation'] == 'classify'), 'interpretation-upstream-only')
        else:
            decision = self._qualified(view, adb, q)
            ctx, content, op = self._owner_context(view, adb, q)
            bpdb = c.Database(content['bp01_database'], self._safety._bp_schemas)
            bpctx = bpdb.resolve(content['bp01_context'], 'context', current=True)
            target = bpdb.resolve(bpctx['target'], 'target', current=True)
            need(q['mode'] == mode('model_consume') and target['mode'] == 'model_consume' and op['action'] == 'read', 'interpretation-action-profile')
            need(inner['operation'] == 'data' and inner['data_request']['operation'] in ('handle','authorize','consume'), 'interpretation-directed-chain')
            need((inner['context'],inner['decision']) == (ctx['safety_context'],decision['request']['content_safety']), 'interpretation-content-binding')
            dq = inner['data_request']
            if dq['operation'] != 'handle':
                ref = self._adapters.get(c.key(dq['handling'])); need(ref is not None, 'interpretation-handling-binding-missing')
                body = self.resolve(ref, 'interpretation-handling-binding')
                need((body['context'],body['decision']) == (q['context'],q['decision']), 'interpretation-handling-drift')
            need((inner['issuer'],inner['idempotency']) not in self._safety._replays and
                 (dq['issuer'],dq['idempotency']) not in self._safety._data._replays, 'historical-consumption-not-fresh')
            if dq['operation'] in ('authorize','consume'):
                need(dq['authorization_request']['idempotency'] not in self._auth._replays, 'historical-consumption-not-fresh')
        result = self._safety.apply(dict(database=safety_db(view.db.data),request=inner,payload_digest=c.digest(inner)))
        self._auth = self._safety._auth
        if q['operation'] == 'data' and dq['operation'] == 'handle':
            handling = result['data_result']['decision']; old = self._adapters.get(c.key(handling))
            body = dict(issuer='CT27-Adapter',context=q['context'],decision=q['decision'],handling=handling,content_decision=inner['decision'])
            if old is not None:
                prior = self.resolve(old,'interpretation-handling-binding')
                need(all(prior[k] == value for k,value in body.items()), 'interpretation-handling-rebind')
            else:
                row = c.record('interpretation-handling-binding',c.digest(['ct27.binding',handling]),dict(body,event=event))
                fresh.append(row); self._adapters[c.key(handling)] = row['ref']
        outer = dict(content_result=result)
        if q['operation'] == 'data' and dq['operation'] == 'consume':
            need(result['data_result'].get('fixture_action_consumable') is True, 'interpretation-action-not-consumable')
            row = c.record('interpretation-execution-reference',c.digest(['ct27.execution',event]),dict(issuer='CT27-Adapter',
                context=q['context'],decision=q['decision'],consumption=result,event=event))
            fresh.append(row); outer['execution'] = row['ref']
        return outer

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('interpretation-event',c.digest(['ct27.event',q['issuer'],q['idempotency']]),
            dict(request=q,payload_digest=e['payload_digest'],source_base=self._base))
        fresh = [event]
        if q['operation'] == 'decide': result = self._issue(view,adb,q,event['ref'],fresh)
        elif q['operation'] == 'consume-interpretation':
            self._qualified(view,adb,q); result = dict(fixture_interpretation_allowed=True,decision=q['decision'])
        else: result = self._delegate(view,adb,q,event['ref'],fresh)
        fresh.append(c.record('interpretation-publication-intent',c.digest(['ct27.publication',q['issuer'],q['idempotency']]),
            dict(issuer=q['issuer'],event=event['ref'],facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row,'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        for key,digest in self._safety._bindings.items():
            need(key not in bindings or bindings[key] == digest, 'content-reference-rebind'); bindings[key] = digest
        self._bindings,self._slots,self._identities = bindings,view.slots,view.identities
        sv = view.safety
        self._safety._identities,self._safety._bp_observed = sv.identities,sv.bp_observed
        self._safety._data._identities,self._safety._data._retired = sv.data_identities,sv.retired
        for row in view.db.data['records']:
            ref = row['ref']; slot,revision = c.slot(ref),int(ref['revision'])
            self._observed[slot] = max(self._observed.get(slot,0),revision)
            if ref['kind'] in CONTENT_KINDS: self._safety._observed[slot] = max(self._safety._observed.get(slot,0),revision)
            if ref['kind'] in s.DATA_KINDS: self._safety._data._observed[slot] = max(self._safety._data._observed.get(slot,0),revision)
        self._safety._slots = s.View(sv.db,self._safety._observed,self._safety._slots).slots
        self._safety._data._slots = d.View(c.Database(s.data_db(view.db.data),self._safety._data.schemas),
            self._safety._data._observed,self._safety._data._slots).slots
        self._auth._slots,self._auth._topologies = self._auth.knowledge(adb)
        for rows,observed in ((adb.data['records'],self._auth._observed),(adb.commercial.data['records'],self._auth._commercial._observed)):
            for row in rows:
                ref = row['ref']; observed[c.slot(ref)] = max(observed.get(c.slot(ref),0),int(ref['revision']))
        self._auth._commercial._authority_slots = self._auth._commercial.authority_slots(adb.commercial)
        self._auth._commercial._attestations = self._auth._commercial.evidence_bindings(adb.commercial)
        self._auth._commercial._lineage = adb.lineage
        self._history.append(e); self._bytes += bounded(e,'envelope'); self._now = q['now']
        result.update(fixture_conformant=True,records=fresh,**NO_GRANTS)
        self._replays[(q['issuer'],q['idempotency'])] = e['payload_digest'],copy.deepcopy(result)
        return copy.deepcopy(result)


SOURCE_SPEC = (
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Scope and authority','## Content safety and confused-deputy boundary'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Interpretation modes, multimedia, and opaque handling','## Skill safety'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md','d787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575','## Directed consumption and operation authorization',None),
    ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP03R3-002-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP03R3-002-R1 -->'))


def check_source():
    expected = []
    for name,sha,start,end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name,sha).decode(); tail = text.split(start,1)[1]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=start+(tail.split(end,1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision':launcher.REVISION,'sources':expected}, 'source-projection-drift')
    s.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT / 'tests'))
    from test_interpretation_safety_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
