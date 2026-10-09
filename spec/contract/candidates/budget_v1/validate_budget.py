#!/usr/bin/env python3
"""Finite Budget owner oracle. No real funds, dispatch or durable accounting."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'usage_v1/schemas/usage.schema.json', 'a1b63347baa18fd9ad2209f269aa2804ce736b01b13a5d823ff11c21d629c54d')
launcher.checked(ROOT.parent / 'usage_v1/run.py', '090f162d7ffda85338e9eaade9ccf75c38e5176a65196f5bcd34dfbcbbc2bb88')
u = launcher.load_checked('_ct20_usage', ROOT.parent / 'usage_v1/validate_usage.py', '361f75033cf80211bbb73d8a73abccff6ae654fc1063524c20f8b2ee8e3ccca8')
c, a, common, need, Rejection = u.c, u.a, u.common, u.need, u.Rejection
bounded, input_cut, NO_GRANTS = u.bounded, u.input_cut, u.NO_GRANTS
MAX = 999999999999


def semantic(q):
    return {k: v for k, v in q.items() if k not in ('rule', 'proof', 'expected', 'idempotency', 'now', 'source_base', 'input_cut')}


def account_key(ref): return c.digest(list(c.slot(ref)))
def auth_key(q): return c.digest([account_key(q['account']), list(c.slot(q['subject']))])
def closure_key(p): return auth_key(p)


class Schemas(u.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/budget.schema.json')
        need(data.get('$id') == 'urn:veronica:ct20:unissued:budget' and data.get('$schema') == common.DIALECT, 'schema-identity')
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


class View(u.View):
    @staticmethod
    def slot(ref, p):
        kind = ref['kind']
        if kind == 'budget-authority': return kind, c.digest(p['scope'])
        if kind == 'budget-policy': return kind, account_key(p['account'])
        if kind in ('budget-rule', 'budget-proof'): return kind, p['request_digest']
        if kind in ('budget-settlement', 'budget-reopen'): return kind, closure_key(p)
        return u.View.slot(ref, p)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        self.schemas = schemas or Schemas()
        self._base = c.digest(['ct20', self._base])
        self._auth_heads, self._used_auth, self._heads, self._pending = {}, {}, {}, {}
        self._budget_decisions, self._apps, self._reservations, self._effective = {}, {}, {}, {}
        self._account_ids, self._closed, self._revoked = {}, set(), set()
        need(type(history) in (tuple, list) and len(history) <= 64, 'history-limit')
        total = 0
        for e in history:
            self.schemas.check(e); total += bounded(e, 'envelope')
            need(total <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), heads=self._heads, watermarks=self._watermarks,
            reservations=self._reservations, effective=self._effective, decisions=self._budget_decisions,
            authorizations=self._auth_heads, applications=self._apps, pending=self._pending, claims=self._claims,
            entries=self._entries, closed=sorted(self._closed), now=self._now, source_base=self._base))

    def _prepare(self, envelope, decoded=None):
        e, q, old, adb, bindings = super()._prepare(envelope, decoded)
        view = View(old.db, self._observed, self._slots)
        view.accounts, view.closed, view.revoked = copy.deepcopy(self._account_ids), set(self._closed), set(self._revoked)
        for row in view.db.data['records']:
            ref, p = row['ref'], row['payload']
            if ref['kind'] == 'budget-account':
                key = account_key(ref); immutable = [p[k] for k in ('scope', 'actor', 'dimension', 'unit')]
                need(key not in view.accounts or view.accounts[key] == immutable, 'account-identity-recycle')
                view.accounts[key] = immutable
            if ref['kind'] in ('budget-account', 'budget-policy'):
                if p['state'] == 'revoked': view.revoked.add(c.slot(ref))
                if ref['revision'] == '1': need(p['previous'] is None, 'initial-predecessor')
                else:
                    prev = p['previous']; need(prev is not None and c.slot(prev) == c.slot(ref) and int(prev['revision']) + 1 == int(ref['revision']), 'input-predecessor')
                    previous = view.db.resolve(prev)
                    fields = ('scope', 'actor', 'dimension', 'unit') if ref['kind'] == 'budget-account' else ('scope', 'actor')
                    need(all(previous[k] == p[k] for k in fields), 'input-identity-recycle')
                    if ref['kind'] == 'budget-policy': need(account_key(previous['account']) == account_key(p['account']), 'policy-account-recycle')
            if ref['kind'] == 'budget-settlement' and p['state'] == 'closed': view.closed.add(closure_key(p))
        return e, q, view, adb, bindings

    def _operation(self, adb, q):
        decision = self._auth.resolve(q['authorization'], ('authorization-decision',))
        need(self._auth._decisions.get(c.slot(q['subject'])) == q['authorization'] and decision['outcome'] == 'authorized', 'operation-not-authorized')
        need((decision['subject'], decision['scope'], decision['actor']) == (q['subject'], q['scope'], q['actor']), 'operation-binding')
        original = self._auth.resolve(decision['request'], ('authorization-request',))['request']
        need(self._auth.evaluate(adb, original, q['now'])[0] == 'authorized', 'operation-input-drift')
        return self._auth.current(adb, q['subject'], q['now'])

    def _settlement(self, view, q):
        status = view.current(q['settlement'], q['now'])
        need(all(status[k] == q[k] for k in ('account', 'subject', 'scope')), 'settlement-binding')
        if status['state'] == 'open' and closure_key(q) not in view.closed and q['reopen'] is None: return
        need(status['state'] == 'closed' and q['reopen'] is not None, 'reopen-required')
        reopen = view.current(q['reopen'], q['now'])
        fields = ('account', 'subject', 'scope', 'source_cut', 'expected_head', 'expected_watermark')
        need(reopen['outcome'] == 'opened' and all(reopen[k] == q[k] for k in fields)
             and reopen['settlement'] == q['settlement'] and reopen['scope_revision'] == status['scope_revision'], 'reopen-binding')

    def _inputs(self, view, adb, q):
        authority, account, policy, rule = [view.current(q[k], q['now']) for k in ('authority', 'account', 'policy', 'rule')]
        for p in (authority, account, policy):
            need(p['state'] == 'active' and (p['scope'], p['actor']) == (q['scope'], q['actor']), 'budget-authority-boundary')
            need(q['now'] < q['deadline'] <= p['expires_at'], 'budget-deadline')
        need(c.slot(q['account']) not in view.revoked and c.slot(q['policy']) not in view.revoked, 'budget-revoked')
        need(policy['account'] == q['account'] and policy['authority'] == q['authority'], 'policy-account-binding')
        need((account['dimension'], account['unit']) == (q['dimension'], q['unit']), 'account-unit-binding')
        dimension, unit = view.current(q['dimension'], q['now']), view.current(q['unit'], q['now'])
        need(dimension['state'] == unit['state'] == 'active' and dimension['scope'] == unit['scope'] == q['scope'], 'dimension-unit-boundary')
        need(unit['dimension'] == q['dimension'] and q['quantity']['scale'] == policy['limit']['scale'] == unit['scale'], 'exact-unit-scale')
        need((rule['authority'], rule['scope'], rule['actor'], rule['request_digest']) ==
             (q['authority'], q['scope'], q['actor'], c.digest(semantic(q))), 'rule-binding')
        need(q['deadline'] <= rule['expires_at'], 'rule-deadline')
        op = self._operation(adb, q); self._settlement(view, q)
        need(q['source_cut'] == op['source_cut'], 'operation-source-cut')
        return policy, rule, op

    def _proof(self, view, q, basis):
        proof = view.current(q['proof'], q['now'])
        need((proof['authority'], proof['scope'], proof['actor'], proof['request_digest'], proof['basis'], proof['state']) ==
             (q['authority'], q['scope'], q['actor'], c.digest(semantic(q)), basis, 'active'), 'governed-proof-required')
        need(q['deadline'] <= proof['expires_at'], 'proof-deadline')

    def _cas(self, q, key):
        need(q['expected_head'] == self._heads.get(key) and q['expected_watermark'] == self._watermarks.get(key), 'budget-head-cas')
        need(key not in self._pending, 'budget-decision-held')

    def _decision(self, view, adb, q, event, fresh):
        key = account_key(q['account']); self._cas(q, key)
        is_auth = q['operation'] == 'authorize'
        slot = auth_key(q) if is_auth else key
        heads = self._auth_heads if is_auth else self._budget_decisions
        old = heads.get(slot); need(q['expected'] == old, 'decision-cas')
        if is_auth: need(slot not in self._used_auth, 'authorization-already-used')
        outcome, reason, effects, execution = 'unresolved', 'required-current-input-unresolved', None, None
        try:
            policy, rule, execution = self._inputs(view, adb, q)
            amount = int(q['quantity']['coefficient'])
            need(amount > 0 or (q['operation'] == 'adjust' and q['kind'] == 'correction' and amount < 0), 'quantity-sign')
            limit = int(policy['limit']['coefficient'])
            if is_auth:
                used = sum(r['reserved'] - r['released'] for r in self._reservations.values() if r['account'] == key)
                need(0 < amount <= limit - used, 'authorization-maximum')
            else:
                effects = self._effects(view, q, limit)
            outcome = {'allow': 'authorized' if is_auth else 'allowed', 'deny': 'denied', 'unknown': 'unresolved'}[rule['effect']]
            reason = rule['reason']
        except Rejection: pass
        kind = 'budget-authorization' if is_auth else ('budget-adjustment' if q['operation'] == 'adjust' else 'budget-transition')
        identity = c.digest(['ct20.decision', kind, slot])
        revision = 1 + max([int(r['ref']['revision']) for r in self._records.values()
                            if c.slot(r['ref']) == (kind, identity)] or [0])
        row = c.record(kind, identity,
            dict(issuer='BP03R1-Budget', binding=copy.deepcopy(q), outcome=outcome, reason=reason, effects=effects,
                 workorder=execution['workorder'] if execution else None, run=execution['run'] if execution else None,
                 previous=old, event=event), str(revision))
        fresh.append(row); heads[slot] = row['ref']
        if outcome == 'allowed': self._pending[key] = row['ref']
        return dict(decision=row['ref'], outcome=outcome)

    def _effects(self, view, q, limit):
        key = account_key(q['account']); amount = int(q['quantity']['coefficient']); operation = q['operation']
        reserve = operation == 'transition' and q['kind'] == 'reserve'
        if reserve:
            need(q['budget_authorization'] is not None, 'budget-authorization-required')
            auth = self.resolve(q['budget_authorization'], 'budget-authorization'); b = auth['binding']; slot = auth_key(q)
            need(self._auth_heads.get(slot) == q['budget_authorization'] and slot not in self._used_auth and auth['outcome'] == 'authorized', 'budget-authorization-required')
            fields = ('account', 'policy', 'authority', 'subject', 'authorization', 'scope', 'actor', 'dimension', 'unit', 'expected_head', 'expected_watermark')
            need(all(b[k] == q[k] for k in fields) and q['deadline'] <= b['deadline'] and q['now'] < b['deadline'], 'budget-authorization-binding')
            need(0 < amount <= int(b['quantity']['coefficient']), 'reservation-expansion')
            self._proof(view, q, 'governed-reservation')
            state = dict(account=key, authorization=q['budget_authorization'], subject=q['subject'], reserved=amount, consumed=0, released=0)
            root, target, effective, delta, target_kind = None, None, amount, amount, 'reserve'
        else:
            root = q['reservation']; root_entry = self.resolve(root, 'budget-entry'); rb = root_entry['binding']
            need(root_entry['kind'] == 'reserve', 'reservation-root')
            fields = ('scope', 'actor', 'subject', 'dimension', 'unit')
            need(account_key(rb['account']) == key and all(rb[k] == q[k] for k in fields) and rb['quantity']['scale'] == q['quantity']['scale'], 'reservation-boundary')
            state = copy.deepcopy(self._reservations[c.key(root)])
            need(q['budget_authorization'] == state['authorization'], 'reservation-authorization')
            if operation == 'adjust':
                target = q['target']; entry = self.resolve(target, 'budget-entry')
                need(entry['kind'] in ('reserve', 'consume', 'release') and (target == root or entry['reservation'] == root), 'adjustment-target')
                need(account_key(entry['binding']['account']) == key and all(entry['binding'][k] == q[k] for k in fields), 'adjustment-boundary')
                delta = -amount if q['kind'] == 'reversal' else amount
                effective = self._effective[c.key(target)] + delta
                need(0 <= effective <= MAX, 'over-reversal')
                target_kind = entry['kind']
            else:
                target, delta, effective, target_kind = None, amount, amount, q['kind']
            if (target_kind == 'release' and delta > 0) or (target_kind == 'reserve' and delta < 0):
                # Restoring availability is a release even when encoded as a reversal.
                basis = 'governed-non-consumption'
            elif target_kind == 'consume' and delta > 0:
                basis = 'governed-consumption'
            else:
                basis = 'governed-adjustment'
            self._proof(view, q, basis)
            state[{'reserve':'reserved', 'consume':'consumed', 'release':'released'}[target_kind]] += delta
            auth = self.resolve(state['authorization'], 'budget-authorization')
            need(0 <= state['reserved'] <= int(auth['binding']['quantity']['coefficient']), 'adjusted-reservation-maximum')
        need(all(0 <= state[k] <= MAX for k in ('reserved', 'consumed', 'released')) and state['consumed'] + state['released'] <= state['reserved'], 'over-consume-or-release')
        used = sum(r['reserved'] - r['released'] for rk, r in self._reservations.items() if r['account'] == key and (root is None or rk != c.key(root)))
        need(used + state['reserved'] - state['released'] <= limit, 'account-limit')
        return dict(state=state, reservation=root, target=target, effective=effective, delta=delta, target_kind=target_kind)

    def _allowed_budget(self, ref, q):
        need(ref['kind'] in ('budget-transition', 'budget-adjustment'), 'not-budget-transition')
        decision = self.resolve(ref, ref['kind']); b = decision['binding']; key = account_key(b['account'])
        need(decision['outcome'] == 'allowed' and (q['scope'], q['actor']) == (b['scope'], b['actor']), 'not-allowed-or-lineage')
        return key, decision

    def _active(self, key, ref, decision):
        b = decision['binding']
        need(self._pending.get(key) == self._budget_decisions.get(key) == ref, 'decision-not-current')
        need(self._heads.get(key) == b['expected_head'] and self._watermarks.get(key) == b['expected_watermark'], 'decision-head-drift')

    def _entry(self, ref, decision, key, application, event, fresh):
        self._active(key, ref, decision); need(c.key(ref) not in self._claims, 'already-applied')
        b, effect = decision['binding'], decision['effects']
        entry = c.record('budget-entry', c.digest(['ct20.entry', ref]), dict(issuer='BP04', decision=ref,
            binding=b, workorder=decision['workorder'], run=decision['run'], kind=b['kind'], effects=effect,
            reservation=effect['reservation'], target=effect['target'], previous=b['expected_head'], application_identity=application, event=event))
        claim = c.record('budget-claim', c.digest(['ct20.claim', ref]), dict(issuer='BP04', decision=ref, entry=entry['ref'], application_identity=application, event=event))
        prior = self._watermarks.get(key)
        mark = c.record('budget-watermark', prior['id'] if prior else c.digest(['ct20.watermark', key]),
            dict(issuer='BP04', account=b['account'], entry=entry['ref'], claim=claim['ref'], previous=prior, event=event), str(int(prior['revision']) + 1) if prior else '1')
        fresh.extend([entry, claim, mark]); self._entries[c.key(entry['ref'])] = entry['ref']
        self._heads[key], self._watermarks[key], self._claims[c.key(ref)] = entry['ref'], mark['ref'], claim['ref']
        root = effect['reservation'] or entry['ref']
        self._reservations[c.key(root)] = effect['state']
        target = effect['target'] or entry['ref']; self._effective[c.key(target)] = effect['effective']
        if effect['reservation'] is None: self._used_auth[auth_key(b)] = b['budget_authorization']
        del self._pending[key]
        return dict(entry=entry['ref'], claim=claim['ref'], watermark=mark['ref'], reservation=root)

    def _new_attempt_inputs(self, view, adb, q, decision):
        # Validate consumption of the frozen meaning, never issue a replacement.
        binding = dict(decision['binding'], now=q['now'])
        policy, rule, operation = self._inputs(view, adb, binding)
        need(rule['effect'] == 'allow', 'application-rule-not-allow')
        need((operation['workorder'], operation['run']) == (decision['workorder'], decision['run']), 'application-operation-drift')
        effects = self._effects(view, binding, int(policy['limit']['coefficient']))
        need(effects == decision['effects'], 'application-effect-drift')

    def _application(self, view, adb, q, event, fresh):
        if q['operation'] == 'begin-application':
            ref = q['decision']; key, decision = self._allowed_budget(ref, q)
            old = self._apps.get(c.key(ref)); need(q['expected'] == old, 'application-cas')
            prior = self.resolve(old, 'budget-application') if old else None
            if prior and prior['status'] == 'applied':
                need(q['expected_watermark'] == prior['watermark'], 'historical-watermark')
                return dict(application=old, entry=prior['entry'], claim=prior['claim'], watermark=prior['watermark'], reservation=prior['reservation'], application_outcome='applied', historical=True)
            self._active(key, ref, decision)
            need(q['expected_watermark'] == self._watermarks.get(key), 'application-watermark-cas')
            need(prior is None or prior['status'] == 'not-applied', 'application-uncertain')
            try:
                self._new_attempt_inputs(view, adb, q, decision)
            except Rejection as error:
                # Commit the observed revocation/high water, but no new attempt or
                # semantic decision. A later omission must not restore old inputs.
                return dict(application_outcome='unresolved', reason='new-attempt-input-unresolved', check_code=error.code)
            attempt = c.record('budget-attempt', c.digest(['ct20.attempt', q['idempotency']]), dict(issuer='BP04', decision=ref, previous=old, event=event))
            fresh.append(attempt)
            payload = dict(issuer='BP04', decision=ref, binding_digest=c.digest(decision['binding']), status='pending', attempt=attempt['ref'],
                observation=None, reconciliation=None, entry=None, claim=None, watermark=None, reservation=None, previous=old, event=event)
            extra = dict(attempt=attempt['ref'])
        else:
            old = q['application']; prior = self.resolve(old, 'budget-application'); ref = prior['decision']
            key, decision = self._allowed_budget(ref, q); self._active(key, ref, decision)
            need(self._apps.get(c.key(ref)) == old and q['expected_watermark'] == self._watermarks.get(key), 'application-cas')
            reconciling = q['operation'] == 'reconcile-application'
            need(prior['status'] == ('unknown' if reconciling else 'pending'), 'application-outcome-state')
            supplied = q['reconciliation'] if reconciling else q['observation']; outcome = view.current(supplied, q['now'])
            need((outcome['decision'], outcome['attempt'], outcome['application']) == (ref, prior['attempt'], old), 'application-outcome-binding')
            if reconciling: need(outcome['observation'] == prior['observation'], 'reconciliation-observation')
            payload = dict(prior, status=outcome['outcome'], previous=old, event=event)
            payload['reconciliation' if reconciling else 'observation'] = supplied
            extra = self._entry(ref, decision, key, old['id'], event, fresh) if outcome['outcome'] == 'applied' else {}
            payload.update(extra)
        row = c.record('budget-application', c.digest(['ct20.application', ref]), payload, str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._apps[c.key(ref)] = row['ref']
        return dict(extra, application=row['ref'], application_outcome=payload['status'])

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('budget-event', c.digest(['ct20.event', q['issuer'], q['idempotency']]), dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        result = self._decision(view, adb, q, event['ref'], fresh) if q['operation'] in ('authorize', 'transition', 'adjust') else self._application(view, adb, q, event['ref'], fresh)
        fresh.append(c.record('budget-publication-intent', c.digest(['ct20.publication', q['issuer'], q['idempotency']]),
            dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        self._bindings, self._slots = bindings, view.slots
        self._account_ids, self._closed, self._revoked = view.accounts, view.closed, view.revoked
        for row in view.db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        self._auth._slots, self._auth._topologies = self._auth.knowledge(adb)
        for rows, observed in ((adb.data['records'], self._auth._observed), (adb.commercial.data['records'], self._auth._commercial._observed)):
            for row in rows:
                ref = row['ref']; observed[c.slot(ref)] = max(observed.get(c.slot(ref), 0), int(ref['revision']))
        self._auth._commercial._authority_slots = self._auth._commercial.authority_slots(adb.commercial)
        self._auth._commercial._attestations = self._auth._commercial.evidence_bindings(adb.commercial)
        self._auth._commercial._lineage = adb.lineage
        self._history.append(e); self._bytes += bounded(e, 'envelope'); self._now = q['now']
        result.update(fixture_conformant=True, records=fresh, **NO_GRANTS)
        self._replays[(q['issuer'], q['idempotency'])] = e['payload_digest'], copy.deepcopy(result)
        return copy.deepcopy(result)


SOURCE_SPEC = (u.SOURCE_SPEC[0], u.SOURCE_SPEC[1],
    (u.SOURCE_SPEC[2][0], u.SOURCE_SPEC[2][1], '## Accounting authority map', '## Platform technical operation and source observation'),
    (u.SOURCE_SPEC[2][0], u.SOURCE_SPEC[2][1], '## Budget authority and separation', '## Settlement scope, closure, and finalization'),
    (u.SOURCE_SPEC[2][0], u.SOURCE_SPEC[2][1], '## Settlement scope, closure, and finalization', '## Deferred concerns and non-goals'),
    ('DECISIONS.md', u.SOURCE_SPEC[4][1], '<!-- ADR-CANONICAL-START:ADR-BP03R1-002-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R1-002-R1 -->'), u.SOURCE_SPEC[5])


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + tail.split(end, 1)[0]))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    u.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_budget_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
