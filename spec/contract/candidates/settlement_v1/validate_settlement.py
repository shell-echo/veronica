#!/usr/bin/env python3
"""Finite Settlement owner and exact BP04 successor application oracle."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
for path, sha in (
    ('usage_adjustment_v1/schemas/adjustment.schema.json', '5411db49e087f7f69180ebf5783d13bc2ff4a8ce77aa4ef68f054bd9855b69bd'),
    ('usage_adjustment_v1/run.py', 'e4a018ea4c0d60c6377e46f8147ac4348492734cac78d6673e8c19927d65a26c'),
    ('budget_v1/schemas/budget.schema.json', '5cd1789321173f4b633143e54f3b985a70e72884b835879d2c0591cb22b85e54'),
    ('budget_v1/run.py', '825a71426d71cf89a588f848c9d781cab0a890adf85fd6ad9d9abca9fbe64dc3')):
    launcher.checked(ROOT.parent / path, sha)
j = launcher.load_checked('_ct21_adjustment', ROOT.parent / 'usage_adjustment_v1/validate_adjustment.py', '6529088f0fb29fcacbf7128bf1de1480872c16f5e21c88d9928dc4d2968ae2c2')
b = launcher.load_checked('_ct21_budget', ROOT.parent / 'budget_v1/validate_budget.py', 'c33b38778fc034476578e8bb625df03dec3882ebf97da761d8952e841231c128')
u, c, a, common, need, Rejection = j.u, j.c, j.a, j.common, j.need, j.Rejection
input_cut, NO_GRANTS = u.input_cut, u.NO_GRANTS
KINDS = dict(close='settlement-closure-decision', reopen='settlement-reopen-decision',
             finalize='usage-finalization-decision', attest='no-usage-attestation-decision')
POSITIVE = dict(close='closed', reopen='opened', finalize='finalized', attest='attested')


def budget_model(source_history, authorization_history, history):
    try:
        return b.Model(source_history, authorization_history, history)
    except b.Rejection as error:
        # Pinned owners have separate module identities but one boundary error API.
        raise Rejection(error.layer, error.code) from None


def journal_digest(history): return c.digest([e['payload_digest'] for e in history])
def successor_digest(data): return c.digest([journal_digest(data['usage']), journal_digest(data['adjustment']), journal_digest(data['budget'])])


def bounded(value, definition):
    if definition != 'envelope': return u.bounded(value, definition)
    need(type(value) is dict and set(value) == {'database', 'request', 'payload_digest', 'successor'}, 'envelope-shape')
    total = u.bounded({k: value[k] for k in ('database', 'request', 'payload_digest')}, 'envelope')
    s = value['successor']
    if s is not None:
        need(type(s) is dict and set(s) == {'usage', 'adjustment', 'budget'}, 'successor-shape')
        for name in s:
            need(type(s[name]) is list and len(s[name]) <= 64, 'successor-limit')
            size = sum(u.bounded(e, 'envelope') for e in s[name])
            need(size <= 8 * 1024 * 1024, 'successor-size'); total += size
    return total


class Schemas(u.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/settlement.schema.json')
        need(data.get('$id') == 'urn:veronica:ct21:unissued:settlement' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for v in x.values(): inspect(v)
            elif type(x) is list:
                for v in x: inspect(v)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)

    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        v = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(v.iter_errors(value), None) is None, 'schema'); c.labels(value)


class View(u.View):
    @staticmethod
    def slot(ref, p):
        kind = ref['kind']
        if kind == 'settlement-authority': return kind, c.digest(p['scope'])
        if kind == 'settlement-scope': return kind, c.digest([p['scope'], p['subject']])
        if kind == 'settlement-policy': return kind, c.digest(p['scope'])
        if kind == 'settlement-cut': return kind, c.digest(list(c.slot(p['scope_revision'])))
        return u.View.slot(ref, p)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, usage_history, adjustment_history=(), budget_history=(), history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        self.schemas = schemas or Schemas()
        need(type(usage_history) in (list, tuple), 'usage-history-type')
        self._usage_history = copy.deepcopy(list(usage_history))
        self._usage = j.Model(source_history, authorization_history, usage_history, adjustment_history)
        self._budget = budget_model(source_history, authorization_history, budget_history)
        self._accounting = self.accounting_digest()
        self._base = c.digest(['ct21', self._base, self._accounting])
        self._head = self._watermark = self._pending_decision = self._scope_identity = None
        self._decision_heads, self._apps, self._revoked, self._used_late = {}, {}, set(), set()
        self._known_late = {}
        self._now = max(self._now, self._usage._now, self._budget._now)
        self._initial = (copy.deepcopy(adjustment_history), copy.deepcopy(budget_history))
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        total = sum(bounded(e, 'envelope') for e in history)
        need(total <= 32 * 1024 * 1024, 'history-size')
        for e in history:
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def accounting_digest(self):
        return c.digest([journal_digest(self._usage_history), journal_digest(self._usage.history()), journal_digest(self._budget.history())])

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), head=self._head, watermark=self._watermark,
            pending=self._pending_decision, decision_heads=self._decision_heads, applications=self._apps,
            accounting_digest=self._accounting, now=self._now, source_base=self._base))

    def _load_successor(self, s):
        return (j.Model(self._source, self._bootstrap, s['usage'], s['adjustment']),
                budget_model(self._source, self._bootstrap, s['budget']))

    def _decode(self, envelope):
        decoded = super()._decode(envelope)
        e, q, db, _ = decoded
        if q['operation'] == 'advance-accounting':
            need(e['successor'] is not None and q['successor_digest'] == successor_digest(e['successor']), 'successor-binding')
            # Even historical replay validates the complete supplied owner journals.
            db.successor_models = self._load_successor(e['successor'])
        else: need(e['successor'] is None, 'unexpected-successor')
        return decoded

    def _prepare(self, envelope, decoded=None):
        e, q, old, adb, bindings = super()._prepare(envelope, decoded)
        view = View(old.db, self._observed, self._slots)
        view.revoked = set(self._revoked)
        view.known_late = dict(self._known_late)
        view.successor_models = getattr(old.db, 'successor_models', None)
        for row in view.db.data['records']:
            ref, p = row['ref'], row['payload']
            if p.get('state') == 'revoked': view.revoked.add(c.slot(ref))
            if ref['kind'] == 'late-evidence' and (p['scope'],p['actor']) == (q['scope'],q['actor']):
                view.known_late[c.key(ref)] = ref
            if ref['kind'] in ('settlement-scope', 'settlement-policy', 'settlement-cut'):
                if ref['revision'] == '1': need(p['previous'] is None, 'initial-predecessor')
                else:
                    prior = p['previous']
                    need(prior is not None and c.slot(prior) == c.slot(ref) and int(prior['revision']) + 1 == int(ref['revision']), 'input-predecessor')
                    oldp = view.db.resolve(prior)
                    fields = ('scope','actor','subject','workorder','run','source_cut') if ref['kind'] == 'settlement-scope' else ('scope','actor')
                    need(all(p[k] == oldp[k] for k in fields), 'input-identity-recycle')
        return e, q, view, adb, bindings

    def _scope(self, view, adb, q):
        p = view.current(q['scope_revision'], q['now'])
        need((p['scope'],p['actor']) == (q['scope'],q['actor']), 'scope-lineage')
        need(p['source_classes'], 'source-classes-required')
        identity = c.slot(q['scope_revision'])
        need(self._scope_identity in (None, identity), 'one-scope-profile')
        op = adb.resolve(p['subject'])
        need((op['scope'],op['actor'],op['workorder'],op['run'],op['source_cut']) ==
             (p['scope'],p['actor'],p['workorder'],p['run'],p['source_cut']), 'scope-operation-binding')
        # Bind to an operation actually consumed by this fixed authorization history.
        ref = self._auth._decisions.get(c.slot(p['subject']))
        need(ref is not None, 'unknown-governed-operation')
        need(self._auth.resolve(ref,('authorization-decision',))['subject'] == p['subject'], 'operation-revision-not-consumed')
        return p

    def _accounting_view(self, p):
        usage, budget = self._usage, self._budget
        dimensions, accounts = [], []
        observations = list(usage._observations.values())
        rows = list(usage._records.values())
        for row in rows:
            kind, value = row['ref']['kind'], row['payload']
            if kind == 'technical-operation':
                need(all(value[k] == p[k] for k in ('scope','actor','subject','workorder','run','source_cut')), 'usage-operation-boundary')
            elif kind in ('usage-recognition','usage-adjustment-decision','usage-entry','usage-observation'):
                value = value.get('binding', value.get('source', value))
                need(value['scope'] == p['scope'], 'usage-scope-boundary')
                pair = dict(dimension=value['dimension'], unit=value['unit'])
                if pair not in dimensions: dimensions.append(pair)
        for e in budget.history():
            q = e['request']
            if q['operation'] in ('authorize','transition','adjust'):
                need(all(q[k] == p[k] for k in ('scope','actor','subject','source_cut')), 'budget-operation-boundary')
                pair = dict(account=q['account'], dimension=q['dimension'], unit=q['unit'])
                if pair not in accounts: accounts.append(pair)
        need(a.a.ordered(dimensions) == a.a.ordered(p['usage_dimensions']) and a.a.ordered(accounts) == a.a.ordered(p['budget_dimensions']), 'scope-dimensions')
        unknown = []
        if any(c.key(ref) not in usage._claims for ref in usage._allowed.values()): unknown.append('usage-original-unapplied')
        if usage._pending: unknown.append('usage-adjustment-unapplied')
        current_usage_decisions = dict(usage._decisions, **usage._new_decisions)
        if any(usage.resolve(ref,ref['kind'])['outcome'] == 'unresolved' for ref in current_usage_decisions.values()):
            unknown.append('usage-decision-unresolved')
        for ref in list(usage._applications.values()) + list(usage._chain_apps.values()):
            if usage.resolve(ref,'usage-application')['status'] in ('pending','unknown'): unknown.append('usage-application-unresolved')
        if budget._pending: unknown.append('budget-decision-unapplied')
        if any(budget.resolve(ref,'budget-application')['status'] in ('pending','unknown') for ref in budget._apps.values()): unknown.append('budget-application-unresolved')
        if any(v['reserved'] - v['consumed'] - v['released'] > 0 for v in budget._reservations.values()): unknown.append('budget-open-reservation')
        if any(budget.resolve(ref,ref['kind'])['outcome'] == 'unresolved' for ref in budget._budget_decisions.values()): unknown.append('budget-decision-unresolved')
        return dict(unknown=sorted(set(unknown)), observations=a.a.ordered(observations),
            usage_watermarks=a.a.ordered(list(usage._watermarks.values())), budget_watermarks=a.a.ordered(list(budget._watermarks.values())),
            has_usage=any(r['ref']['kind'] == 'usage-entry' for r in rows) or any(v['consumed'] > 0 for v in budget._reservations.values()))

    def _inputs(self, view, adb, q):
        p = self._scope(view, adb, q)
        authority, policy, cut = [view.current(q[k],q['now']) for k in ('authority','policy','cut')]
        for ref, value in ((q['authority'],authority),(q['policy'],policy)):
            need(value['state'] == 'active' and c.slot(ref) not in view.revoked, 'settlement-revoked')
        for value in (p,authority,policy,cut):
            need((value['scope'],value['actor']) == (q['scope'],q['actor']), 'input-lineage')
            need(q['now'] < q['deadline'] <= value['expires_at'], 'decision-deadline')
        need((p['authority'],p['policy'],policy['authority']) == (q['authority'],q['policy'],q['authority']), 'policy-binding')
        need((p['waiting_revision'],p['late_revision']) == (policy['waiting_revision'],policy['late_revision']), 'policy-revision-binding')
        need(cut['scope_revision'] == q['scope_revision'] and cut['accounting_digest'] == self._accounting, 'accounting-cut-binding')
        need(all(cut[k] == p[k] for k in ('subject','workorder','run','source_cut')), 'cut-operation-binding')
        state = self._accounting_view(p)
        for field in ('observations','usage_watermarks','budget_watermarks'):
            need(cut[field] == state[field], 'cut-'+field)
        classes = [s['source_class'] for s in cut['source_states']]
        need(len(set(classes)) == len(classes) and sorted(classes) == sorted(p['source_classes']) and classes, 'source-class-set')
        return p, policy, cut, state

    def _evaluate(self, view, adb, q):
        p, policy, cut, state = self._inputs(view,adb,q)
        operation = q['operation']; unknown = state['unknown'] + list(cut['outstanding'])
        head = self.resolve(self._head,'settlement-successor') if self._head else None
        if operation == 'reopen':
            need(head and head['state'] == 'closed', 'closed-predecessor-required')
            need(q['evidence'] is not None, 'late-evidence-required')
            evidence = view.current(q['evidence'],q['now'])
            need((evidence['scope'],evidence['actor'],evidence['scope_revision'],evidence['closure'],evidence['accounting_digest']) ==
                 (q['scope'],q['actor'],q['scope_revision'],self._head,self._accounting), 'late-evidence-binding')
            need(q['deadline'] <= evidence['expires_at'], 'late-evidence-deadline')
            need(c.key(q['evidence']) not in self._used_late, 'late-evidence-reused')
            if evidence['kind'] in ('correction','reversal'): need(self._usage._roots, 'late-adjustment-needs-original')
            if evidence['kind'] == 'late-original': need(not self._usage._roots, 'late-original-already-exists')
            effect = policy['after_finalization'] if head['finalized'] is not None else policy['reopen']
            if evidence['state'] != 'new': effect = 'unknown'
            return p, {'allow':'opened','deny':'denied','unknown':'unresolved'}[effect], ['late-evidence-'+effect], state
        need(q['evidence'] is None, 'unexpected-late-evidence')
        if operation == 'close':
            need(head is None or head['state'] == 'opened', 'scope-already-closed')
            if head and head['accounting_digest'] == self._accounting: unknown.append('successor-accounting-required')
            if cut['resolved_late'] != a.a.ordered(list(view.known_late.values())): unknown.append('late-evidence-unreconciled')
        else:
            need(head is not None and head['state'] == 'closed', 'closed-predecessor-required')
            need(head['scope_revision'] == q['scope_revision'] and head['accounting_digest'] == self._accounting, 'closed-cut-drift')
            if head['resolved_late'] != a.a.ordered(list(view.known_late.values())): unknown.append('late-evidence-needs-reopen')
            if cut['resolved_late'] != head['resolved_late']: unknown.append('late-reconciliation-drift')
            if operation == 'finalize': need(head['finalized'] is None, 'already-finalized')
            if operation == 'attest': need(head['attested'] is None, 'already-attested')
        if cut['operation_state'] != 'closed': unknown.append('operation-not-closed')
        if cut['dispatch_state'] != 'closed': unknown.append('dispatch-not-closed')
        if any(s['state'] != 'closed' for s in cut['source_states']): unknown.append('required-source-missing')
        if cut['reconciliation'] != 'closed': unknown.append('reconciliation-'+cut['reconciliation'])
        if cut['waiting'] == 'waiting': unknown.append('waiting-window')
        effect = policy['no_usage'] if operation == 'attest' else policy['closure']
        if unknown: return p, 'unresolved', sorted(set(unknown)), state
        if operation == 'attest':
            if state['has_usage']: return p, 'denied', ['usage-present'], state
            if cut['absence_basis'] != 'governed-absence': return p, 'unresolved', ['absence-not-proven'], state
        return p, POSITIVE[operation] if effect == 'allow' else ('denied' if effect == 'deny' else 'unresolved'), ['policy-'+effect], state

    def _cas(self, q):
        need(q['expected_head'] == self._head and q['expected_watermark'] == self._watermark, 'settlement-head-cas')
        need(self._pending_decision is None, 'settlement-decision-held')

    def _decision(self, view, adb, q, event, fresh):
        self._cas(q); op = q['operation']; old = self._decision_heads.get(op)
        need(q['expected'] == old, 'decision-cas')
        request = c.record('settlement-closure-request' if op == 'close' else 'settlement-request', c.digest(['ct21.request',q['idempotency']]), dict(request=q,event=event))
        fresh.append(request)
        try: p, outcome, reasons, state = self._evaluate(view,adb,q)
        except Rejection as error: outcome, reasons, state = 'unresolved', [error.code], None
        row = c.record(KINDS[op], c.digest(['ct21.decision',list(c.slot(q['scope_revision'])),op]), dict(issuer='BP03R1-Settlement',binding=q,request=request['ref'],
            outcome=outcome,reasons=reasons,resolved_late=a.a.ordered(list(view.known_late.values())),accounting_digest=self._accounting,accounting_view=state,previous=old,event=event), str(int(old['revision'])+1) if old else '1')
        fresh.append(row); self._decision_heads[op] = row['ref']
        if outcome == POSITIVE[op]:
            self._pending_decision = row['ref']; self._scope_identity = c.slot(q['scope_revision'])
        return dict(decision=row['ref'],outcome=outcome,reasons=reasons)

    def _active(self, ref, decision):
        q = decision['binding']
        need(decision['outcome'] == POSITIVE[q['operation']] and self._pending_decision == self._decision_heads[q['operation']] == ref, 'decision-not-current-positive')
        need(q['expected_head'] == self._head and q['expected_watermark'] == self._watermark and decision['accounting_digest'] == self._accounting, 'decision-head-drift')

    def _successor(self, ref, decision, event, fresh):
        self._active(ref,decision); q = decision['binding']; op = q['operation']
        prior = self.resolve(self._head,'settlement-successor') if self._head else None
        finalized = prior['finalized'] if prior and op != 'close' else None
        attested = prior['attested'] if prior and op != 'close' else None
        row = c.record('settlement-successor', c.digest(['ct21.successor',ref]), dict(issuer='BP03R1-Settlement',decision=ref,
            scope_revision=q['scope_revision'],scope=q['scope'],actor=q['actor'],state='opened' if op=='reopen' else 'closed',
            accounting_digest=self._accounting,cut=q['cut'],previous=self._head,
            resolved_late=decision['resolved_late'] if op=='close' else (prior['resolved_late'] if prior else []),
            finalized=ref if op=='finalize' else finalized,attested=ref if op=='attest' else attested,event=event))
        claim = c.record('settlement-claim',c.digest(['ct21.claim',ref]),dict(issuer='BP04',decision=ref,successor=row['ref'],event=event))
        mark = c.record('settlement-watermark',c.digest(['ct21.watermark',list(self._scope_identity)]),dict(issuer='BP04',decision=ref,successor=row['ref'],claim=claim['ref'],previous=self._watermark,event=event),str(int(self._watermark['revision'])+1) if self._watermark else '1')
        fresh.extend([row,claim,mark]); self._head,self._watermark,self._pending_decision = row['ref'],mark['ref'],None
        if op=='reopen': self._used_late.add(c.key(q['evidence']))
        return dict(successor=row['ref'],claim=claim['ref'],watermark=mark['ref'])

    def _application(self, view, adb, q, event, fresh):
        operation = q['operation']
        need((q['observation'] is not None) == (operation == 'report-application') and
             (q['reconciliation'] is not None) == (operation == 'reconcile-application'), 'application-input-shape')
        ref = q['decision']; decision = self.resolve(ref,ref['kind']); binding = decision['binding']
        need((binding['scope'],binding['actor']) == (q['scope'],q['actor']), 'application-lineage')
        old = self._apps.get(c.key(ref)); need(q['application'] == old, 'application-cas')
        prior = self.resolve(old,'settlement-application') if old else None
        if q['operation']=='begin-application' and prior and prior['status']=='applied':
            need(q['expected_watermark']==prior['watermark'], 'historical-watermark')
            return dict(application=old,application_outcome='applied',historical=True,**{k:prior[k] for k in ('successor','claim','watermark')})
        self._active(ref,decision); need(q['expected_watermark']==self._watermark,'application-watermark-cas')
        if q['operation']=='begin-application':
            need(prior is None or prior['status']=='not-applied','application-uncertain')
            try:
                _, outcome, _, _ = self._evaluate(view,adb,dict(binding,now=q['now']))
                need(outcome==decision['outcome'],'consumer-input-drift')
            except Rejection as error:
                return dict(application_outcome='unresolved',reason='new-attempt-input-unresolved',check_code=error.code)
            attempt = c.record('settlement-attempt',c.digest(['ct21.attempt',q['idempotency']]),dict(issuer='BP04',decision=ref,previous=old,event=event)); fresh.append(attempt)
            payload = dict(issuer='BP04',decision=ref,status='pending',attempt=attempt['ref'],observation=None,reconciliation=None,successor=None,claim=None,watermark=None,previous=old,event=event)
            extra = dict(attempt=attempt['ref'])
        else:
            reconciling = q['operation']=='reconcile-application'
            need(prior is not None and prior['status']==('unknown' if reconciling else 'pending'),'application-outcome-state')
            supplied = q['reconciliation'] if reconciling else q['observation']; result = view.current(supplied,q['now'])
            need((result['scope'],result['actor'],result['decision'],result['attempt'],result['application']) ==
                 (q['scope'],q['actor'],ref,prior['attempt'],old),'application-outcome-binding')
            if reconciling: need(result['observation']==prior['observation'],'reconciliation-observation')
            payload = dict(prior,status=result['outcome'],previous=old,event=event)
            payload['reconciliation' if reconciling else 'observation'] = supplied
            extra = self._successor(ref,decision,event,fresh) if result['outcome']=='applied' else {}
            payload.update(extra)
        row=c.record('settlement-application',c.digest(['ct21.application',ref]),payload,str(int(old['revision'])+1) if old else '1')
        fresh.append(row); self._apps[c.key(ref)]=row['ref']
        return dict(extra,application=row['ref'],application_outcome=payload['status'])

    def _advance(self,e,q,view,adb,event,fresh):
        self._cas(q); p=self._scope(view,adb,q)
        need(q['accounting_digest']==self._accounting,'accounting-cas')
        head=self.resolve(self._head,'settlement-successor') if self._head else None
        need(head is None or (head['state']=='opened' and head['scope_revision']==q['scope_revision']),'opened-reopen-required')
        if head:
            decision=self.resolve(head['decision'],'settlement-reopen-decision'); original=decision['binding']
            original=dict(original,now=q['now'])
            authority,policy=[view.current(original[k],q['now']) for k in ('authority','policy')]
            for name,value in (('authority',authority),('policy',policy)):
                need(value['state']=='active' and c.slot(original[name]) not in view.revoked,'reopen-revoked')
                need((value['scope'],value['actor'])==(q['scope'],q['actor']),'reopen-lineage')
                need(q['now'] < original['deadline'] <= value['expires_at'],'reopen-deadline')
            need((p['authority'],p['policy'],policy['authority'])==(original['authority'],original['policy'],original['authority']),'reopen-input-drift')
            evidence=view.current(original['evidence'],q['now'])
            need(evidence['state']=='new' and q['now'] < evidence['expires_at'],'reopen-evidence-unavailable')
            predecessor=self.resolve(head['previous'],'settlement-successor')
            need(policy['after_finalization' if predecessor['finalized'] is not None else 'reopen']=='allow','reopen-policy-drift')
        s=e['successor']; previous={'usage':self._usage_history,'adjustment':self._usage.history(),'budget':self._budget.history()}
        need(all(s[k][:len(previous[k])]==previous[k] for k in previous),'accounting-history-rewrite')
        need(s!=previous,'strict-successor-required')
        need(not previous['adjustment'] or s['usage']==previous['usage'],'usage-base-already-consumed')
        self._usage,self._budget=view.successor_models
        self._usage_history=copy.deepcopy(s['usage'])
        need(q['now'] >= max(self._usage._now,self._budget._now),'accounting-time-ahead')
        self._accounting=self.accounting_digest(); self._accounting_view(p)
        row=c.record('settlement-accounting-cut',c.digest(['ct21.accounting',self._accounting]),dict(issuer='BP03R1-Settlement',accounting_digest=self._accounting,previous=q['accounting_digest'],reopen=self._head,event=event))
        fresh.append(row); return dict(accounting_digest=self._accounting)

    def _apply(self,e,q,view,adb,bindings):
        event=c.record('settlement-event',c.digest(['ct21.event',q['issuer'],q['idempotency']]),dict(request=q,payload_digest=e['payload_digest'],source_base=self._base)); fresh=[event]
        if q['operation'] in KINDS: result=self._decision(view,adb,q,event['ref'],fresh)
        elif q['operation']=='advance-accounting': result=self._advance(e,q,view,adb,event['ref'],fresh)
        else: result=self._application(view,adb,q,event['ref'],fresh)
        fresh.append(c.record('settlement-publication-intent',c.digest(['ct21.publication',q['issuer'],q['idempotency']]),dict(issuer=q['issuer'],event=event['ref'],facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row,'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)]==ref['digest'],'owned-reference-rebind'); bindings[c.key(ref)]=ref['digest']
            self._records[c.key(row['ref'])]=row
        self._bindings,self._slots,self._revoked=bindings,view.slots,view.revoked
        self._known_late = view.known_late
        for row in view.db.data['records']:
            ref=row['ref']; self._observed[c.slot(ref)]=max(self._observed.get(c.slot(ref),0),int(ref['revision']))
        self._auth._slots,self._auth._topologies=self._auth.knowledge(adb)
        for rows,observed in ((adb.data['records'],self._auth._observed),(adb.commercial.data['records'],self._auth._commercial._observed)):
            for row in rows:
                ref=row['ref']; observed[c.slot(ref)]=max(observed.get(c.slot(ref),0),int(ref['revision']))
        self._auth._commercial._authority_slots=self._auth._commercial.authority_slots(adb.commercial)
        self._auth._commercial._attestations=self._auth._commercial.evidence_bindings(adb.commercial)
        self._auth._commercial._lineage=adb.lineage
        self._history.append(e); self._bytes+=bounded(e,'envelope'); self._now=q['now']
        result.update(fixture_conformant=True,records=fresh,**NO_GRANTS)
        self._replays[(q['issuer'],q['idempotency'])]=e['payload_digest'],copy.deepcopy(result)
        return copy.deepcopy(result)

    def apply(self,envelope):
        decoded=self._decode(envelope); e,q,_,_=decoded
        prior=self._replays.get((q['issuer'],q['idempotency']))
        if prior is not None:
            need(prior[0]==e['payload_digest'],'idempotency-conflict'); return copy.deepcopy(prior[1])
        e,q,view,adb,bindings=self._prepare(envelope,decoded)
        need(q['now']>=self._now,'time-rollback')
        need(len(self._history)<64 and self._bytes+bounded(e,'envelope')<=32*1024*1024,'history-limit')
        schemas=[self.schemas,self._auth.schemas,self._auth._commercial.schemas,self._usage.schemas,self._budget.schemas]
        staged=copy.deepcopy(self,{id(s):s for s in schemas})
        result=staged._apply(e,q,view,adb,bindings); self.__dict__=staged.__dict__; return result


SOURCE_SPEC=(u.SOURCE_SPEC[0],u.SOURCE_SPEC[1],
    (u.SOURCE_SPEC[2][0],u.SOURCE_SPEC[2][1],'## Accounting authority map','## Platform technical operation and source observation'),
    (u.SOURCE_SPEC[2][0],u.SOURCE_SPEC[2][1],'## Settlement scope, closure, and finalization','## Deferred concerns and non-goals'),
    ('DECISIONS.md',u.SOURCE_SPEC[4][1],'<!-- ADR-CANONICAL-START:ADR-BP03R1-003-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP03R1-003-R1 -->'),u.SOURCE_SPEC[5])


def check_source():
    expected=[]
    for name,sha,start,end in SOURCE_SPEC:
        text=launcher.checked(launcher.BLUEPRINT/name,sha).decode(); tail=text.split(start,1)[1]
        expected.append(dict(member=name,sha256=sha,start=start,end=end,content=start+tail.split(end,1)[0]))
    need(common.read_json(ROOT/'catalog.json')=={'revision':launcher.REVISION,'sources':expected},'source-projection-drift')
    j.check_source(); b.check_source()


if __name__=='__main__':
    import sys
    parser=argparse.ArgumentParser(); parser.add_argument('--self-test',action='store_true',required=True); parser.parse_args()
    check_source(); sys.path.insert(0,str(ROOT/'tests'))
    from test_settlement_contract import run_cases
    print(json.dumps(run_cases(),sort_keys=True))
