#!/usr/bin/env python3
"""Finite F04.2 causal usage oracle; no live ledger or Settlement issuer."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'usage_v1/schemas/usage.schema.json', 'a1b63347baa18fd9ad2209f269aa2804ce736b01b13a5d823ff11c21d629c54d')
launcher.checked(ROOT.parent / 'usage_v1/run.py', '090f162d7ffda85338e9eaade9ccf75c38e5176a65196f5bcd34dfbcbbc2bb88')
u = launcher.load_checked('_ct19_usage', ROOT.parent / 'usage_v1/validate_usage.py', '361f75033cf80211bbb73d8a73abccff6ae654fc1063524c20f8b2ee8e3ccca8')
c, a, common, need, Rejection = u.c, u.a, u.common, u.need, u.Rejection
bounded, input_cut, occurrence, semantic = u.bounded, u.input_cut, u.occurrence, u.semantic
NO_GRANTS = u.NO_GRANTS


class Schemas(u.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/adjustment.schema.json')
        need(data.get('$id') == 'urn:veronica:ct19:unissued:usage-adjustment' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for value in x.values(): inspect(value)
            elif type(x) is list:
                for value in x: inspect(value)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)


class View(u.View):
    @staticmethod
    def slot(ref, p):
        if ref['kind'] in ('settlement-closure', 'settlement-reopen'):
            return ref['kind'], c.digest(p['projection'])
        return u.View.slot(ref, p)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, usage_history, history=(), schemas=None):
        upstream = u.Model(source_history, authorization_history, usage_history)
        self.__dict__ = upstream.__dict__
        self.schemas = schemas or Schemas()
        self._usage_history = copy.deepcopy(usage_history)
        self._base = c.digest(['ct19', self._base, [e['payload_digest'] for e in usage_history]])
        self._history, self._replays, self._bytes = [], {}, 0
        self._heads, self._roots = dict(self._entries), dict(self._entries)
        self._totals = {key: int(self.resolve(ref, 'usage-entry')['quantity']['coefficient']) for key, ref in self._roots.items()}
        # A fixed upstream cut does not erase its unique negative current heads.
        self._new_decisions = {key: ref for key, ref in self._decisions.items()
                               if self.resolve(ref, 'usage-recognition')['outcome'] in ('denied', 'unresolved')}
        self._pending, self._chain_apps = {}, {}
        self._closed = set()
        for e in usage_history:
            self._closed.update(self._closed_inputs(e['database']['records']))
        need(type(history) in (tuple, list) and len(history) <= 64, 'history-limit')
        total = 0
        for e in history:
            self.schemas.check(e); total += bounded(e, 'envelope')
            need(total <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        result = super().snapshot()
        for name, kind in (('entries', 'usage-entry'), ('decisions', 'usage-adjustment-decision'), ('applications', 'usage-application')):
            kinds = (kind, 'usage-recognition') if name == 'decisions' else (kind,)
            refs = [row['ref'] for row in self._records.values() if row['ref']['kind'] in kinds]
            result[name] = refs
        result.update(heads=list(self._heads.values()), pending=list(self._pending.values()), totals=dict(self._totals))
        return copy.deepcopy(result)

    def _prepare(self, envelope, decoded=None):
        e, q, old, adb, bindings = super()._prepare(envelope, decoded)
        view = View(old.db, self._observed, self._slots)
        view.sources, view.source_versions = old.sources, old.source_versions
        view.closed = self._closed | self._closed_inputs(old.db.data['records'])
        return e, q, view, adb, bindings

    @staticmethod
    def _closed_inputs(rows):
        return {c.digest(row['payload']['projection']) for row in rows
                if (row['ref']['kind'] == 'settlement-status' and row['payload']['state'] == 'closed')
                or (row['ref']['kind'] == 'settlement-closure' and row['payload']['outcome'] == 'closed')}

    def _settlement(self, view, q, key):
        status = view.current(q['settlement'], q['now'])
        need((status['projection'], status['scope']) == (q['projection'], q['scope']), 'settlement-binding')
        if (status['state'] == 'open' and q['operation'] == 'adjust' and q['reopen'] is None
                and c.digest(q['projection']) not in view.closed): return
        need(status['state'] == 'closed' and q['reopen'] is not None, 'reopen-required')
        reopen = view.current(q['reopen'], q['now'])
        closure = view.current(reopen['closure'], q['now'])
        need(reopen['outcome'] == 'opened' and closure['outcome'] == 'closed', 'reopen-not-opened')
        need((closure['projection'], closure['scope'], closure['scope_revision'], closure['watermark']) ==
             (q['projection'], q['scope'], status['scope_revision'], q['expected_watermark']), 'closure-binding')
        need((reopen['projection'], reopen['scope'], reopen['scope_revision'], reopen['settlement'], reopen['expected_current'], reopen['watermark'], reopen['sources']) ==
             (q['projection'], q['scope'], status['scope_revision'], q['settlement'], reopen['closure'], q['expected_watermark'], q['sources']), 'reopen-binding')

    def _inputs(self, view, q, key):
        self._projection(q['projection'], q); policy = self._policy(view, q)
        dimension, unit = view.current(q['dimension'], q['now']), view.current(q['unit'], q['now'])
        need(dimension['state'] == unit['state'] == 'active' and dimension['scope'] == unit['scope'] == q['scope'], 'dimension-unit-scope')
        need(unit['dimension'] == q['dimension'] and q['quantity']['scale'] == unit['scale'], 'unit-normalization-required')
        commitment = view.current(q['commitment'], q['now'])
        need((commitment['projection'], commitment['scope'], commitment['source_cut'], commitment['state']) ==
             (q['projection'], q['scope'], q['source_cut'], 'committed'), 'commitment-unresolved')
        a.exact_set(q['sources']); need(q['sources'], 'missing-sources')
        sources = [self.resolve(ref, 'usage-observation')['source'] for ref in q['sources']]
        for source in sources:
            need((source['projection'], source['scope'], source['occurrence'], source['dimension'], source['unit'], source['source_cut']) ==
                 (q['projection'], q['scope'], q['occurrence'], q['dimension'], q['unit'], q['source_cut']), 'source-boundary')
        if q['operation'] == 'late-original':
            complete = [ref for ref in self._observations.values() if
                        occurrence(self.resolve(ref, 'usage-observation')['source']['projection'], self.resolve(ref, 'usage-observation')['source']['occurrence']) == key]
            need(q['sources'] == a.a.ordered(complete), 'incomplete-source-set')
            need(all(s['quantity'] == q['quantity'] for s in sources), 'source-quantity-conflict')
        else:
            governed = view.current(q['governance'], q['now'])
            need(governed['state'] == 'active', 'correction-source-not-active')
            fields = ('projection', 'scope', 'authority', 'target', 'sources', 'dimension', 'unit', 'quantity', 'kind', 'source_cut')
            need(all(governed[k] == q[k] for k in fields) and governed['head'] == q['expected_head'], 'governed-source-binding')
        self._settlement(view, q, key)
        return policy

    def _decision(self, view, q, event, fresh):
        key = occurrence(q['projection'], q['occurrence']); binding = dict(semantic(q), policy=q['policy'])
        old = self._new_decisions.get(key)
        if key in self._pending:
            ref = self._pending[key]; previous = self.resolve(ref, ref['kind'])
            need(previous['binding'] == binding, 'competing-allowed-decision')
            return dict(decision=ref, outcome='allowed', historical=True)
        need(q['expected'] == old, 'decision-cas')
        need(q['expected_head'] == self._heads.get(key) and q['expected_watermark'] == self._watermarks.get(key), 'causal-head-cas')
        value = int(q['quantity']['coefficient'])
        if q['operation'] == 'late-original':
            need(key not in self._roots and key not in self._allowed, 'original-already-recognized')
            delta = value
        else:
            need(self._roots.get(key) == q['target'], 'target-not-chain-root')
            target = self.resolve(q['target'], 'usage-entry'); head = self.resolve(q['expected_head'], 'usage-entry')
            fields = ('projection', 'scope', 'actor', 'dimension', 'unit', 'occurrence')
            need(all(target[k] == head[k] == q[k] for k in fields), 'adjustment-boundary')
            need(target['quantity']['scale'] == head['quantity']['scale'] == q['quantity']['scale'], 'adjustment-scale')
            if q['kind'] == 'reversal': need(value > 0, 'reversal-magnitude')
            delta = -value if q['kind'] == 'reversal' else value
            need(0 <= self._totals[key] + delta <= 999999999999, 'over-reversal-or-profile-range')
        outcome, reason = 'unresolved', 'required-current-input-unresolved'
        try:
            policy = self._inputs(view, q, key)
            outcome = {'allow':'allowed', 'deny':'denied', 'unknown':'unresolved'}[policy['effect']]
            reason = policy['reason']
        except Rejection: pass
        kind = 'usage-recognition' if q['operation'] == 'late-original' else 'usage-adjustment-decision'
        row = c.record(kind, old['id'] if old and old['kind'] == kind else c.digest(['ct19.decision', kind, key]),
                       dict(issuer='BP03R1-Usage', binding=binding, outcome=outcome, reason=reason,
                            delta=dict(coefficient=str(delta), scale=q['quantity']['scale']), previous=old, event=event),
                       str(int(old['revision']) + 1) if old and old['kind'] == kind else '1')
        fresh.append(row); self._new_decisions[key] = row['ref']
        if kind == 'usage-recognition':
            self._decisions[key] = row['ref']
            if outcome == 'allowed': self._allowed[key] = row['ref']
        if outcome == 'allowed': self._pending[key] = row['ref']
        return dict(decision=row['ref'], outcome=outcome)

    def _allowed_decision(self, ref, q):
        need(ref in self._new_decisions.values() or c.key(ref) in self._chain_apps, 'not-ct19-decision')
        need(ref['kind'] in ('usage-adjustment-decision', 'usage-recognition'), 'decision-kind')
        decision = self.resolve(ref, ref['kind']); b = decision['binding']
        key = occurrence(b['projection'], b['occurrence'])
        need(decision['outcome'] == 'allowed' and (q['scope'], q['actor']) == (b['scope'], b['actor']), 'decision-not-allowed-or-lineage')
        return key, decision

    def _active(self, key, ref, decision):
        b = decision['binding']
        need(self._pending.get(key) == self._new_decisions.get(key) == ref, 'decision-not-current')
        need(self._heads.get(key) == b['expected_head'] and self._watermarks.get(key) == b['expected_watermark'], 'decision-head-drift')

    def _entry(self, ref, decision, key, application_id, event, fresh):
        self._active(key, ref, decision); need(c.key(ref) not in self._claims, 'entry-already-applied')
        b = decision['binding']; projection = self.resolve(b['projection'], 'technical-operation')
        payload = dict(issuer='BP04', decision=ref, projection=b['projection'], operation=projection['subject'],
            scope=b['scope'], actor=b['actor'], workorder=projection['workorder'], run=projection['run'], capability=projection['capability'],
            provider=projection['provider'], sources=b['sources'], dimension=b['dimension'], unit=b['unit'], quantity=decision['delta'],
            occurrence=b['occurrence'], source_cut=b['source_cut'], normalization=b['normalization'], commitment=b['commitment'],
            kind=b['kind'], target=b['target'], previous=b['expected_head'], governance=b['governance'], reopen=b['reopen'],
            application_identity=application_id, event=event)
        entry = c.record('usage-entry', c.digest(['ct19.entry', ref]), payload)
        claim = c.record('usage-application-claim', c.digest(['ct19.claim', ref]), dict(issuer='BP04', decision=ref, entry=entry['ref'], application_identity=application_id, event=event))
        prior = self._watermarks.get(key)
        mark = c.record('usage-watermark', prior['id'] if prior else c.digest(['ct19.watermark', key]), dict(issuer='BP04', occurrence=key, entry=entry['ref'], claim=claim['ref'], previous=prior, event=event), str(int(prior['revision']) + 1) if prior else '1')
        fresh.extend([entry, claim, mark])
        self._heads[key], self._claims[c.key(ref)], self._watermarks[key] = entry['ref'], claim['ref'], mark['ref']
        self._totals[key] = self._totals.get(key, 0) + int(decision['delta']['coefficient'])
        if key not in self._roots: self._roots[key] = entry['ref']
        del self._pending[key]
        return dict(entry=entry['ref'], claim=claim['ref'], watermark=mark['ref'])

    def _application(self, view, q, event, fresh):
        if q['operation'] in ('adjust', 'late-original'): return self._decision(view, q, event, fresh)
        if q['operation'] == 'begin-application':
            ref = q['decision']; key, decision = self._allowed_decision(ref, q)
            old = self._chain_apps.get(c.key(ref)); need(q['expected'] == old, 'application-cas')
            prior = self.resolve(old, 'usage-application') if old else None
            if prior and prior['status'] == 'applied':
                need(q['expected_watermark'] == prior['watermark'], 'historical-application-watermark')
                return dict(application=old, entry=prior['entry'], claim=prior['claim'], watermark=prior['watermark'], application_outcome='applied', historical=True)
            self._active(key, ref, decision)
            need(q['expected_watermark'] == self._watermarks.get(key), 'application-watermark-cas')
            need(prior is None or prior['status'] == 'not-applied', 'application-uncertain')
            attempt = c.record('usage-application-attempt', c.digest(['ct19.attempt', q['idempotency']]), dict(issuer='BP04', decision=ref, previous=old, event=event))
            fresh.append(attempt)
            payload = dict(issuer='BP04', decision=ref, binding_digest=c.digest(decision['binding']), status='pending',
                           attempt=attempt['ref'], observation=None, reconciliation=None, entry=None, claim=None, watermark=None, previous=old, event=event)
            extra = dict(attempt=attempt['ref'])
        else:
            old = q['application']; prior = self.resolve(old, 'usage-application'); ref = prior['decision']
            key, decision = self._allowed_decision(ref, q); self._active(key, ref, decision)
            need(self._chain_apps.get(c.key(ref)) == old and q['expected_watermark'] == self._watermarks.get(key), 'application-cas')
            reconciling = q['operation'] == 'reconcile-application'
            need(prior['status'] == ('unknown' if reconciling else 'pending'), 'application-outcome-state')
            supplied = q['reconciliation'] if reconciling else q['observation']; outcome = view.current(supplied, q['now'])
            need((outcome['decision'], outcome['attempt'], outcome['application']) == (ref, prior['attempt'], old), 'application-outcome-binding')
            if reconciling: need(outcome['observation'] == prior['observation'], 'reconciliation-observation')
            payload = dict(prior, status=outcome['outcome'], previous=old, event=event)
            payload['reconciliation' if reconciling else 'observation'] = supplied
            extra = self._entry(ref, decision, key, old['id'], event, fresh) if outcome['outcome'] == 'applied' else {}
            payload.update(extra)
        row = c.record('usage-application', c.digest(['ct19.application', ref]), payload, str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._chain_apps[c.key(ref)] = row['ref']
        return dict(extra, application=row['ref'], application_outcome=payload['status'])

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('usage-event', c.digest(['ct19.event', q['issuer'], q['idempotency']]), dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        op = q['operation']
        if op == 'project': result = self._project(view, adb, q, event['ref'], fresh)
        elif op == 'register': result = self._register(view, q, event['ref'], fresh)
        elif op == 'recognize': result = self._recognize(view, q, event['ref'], fresh)
        else: result = self._application(view, q, event['ref'], fresh)
        fresh.append(c.record('usage-publication-intent', c.digest(['ct19.publication', q['issuer'], q['idempotency']]),
                             dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        self._bindings, self._slots = bindings, view.slots
        self._closed = view.closed
        self._sources, self._source_versions = view.sources, view.source_versions
        for row in view.db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        # Preserve knowledge of upstream facts without minting execution authority.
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


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Accounting authority map', '## Budget authority and separation'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Settlement scope, closure, and finalization', '## BusinessApplication evidence boundary'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## BP04 directed application and reconciliation boundary', '## Deferred concerns and non-goals'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R1-001-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R1-001-R1 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Provider convergence, delivery, and migration'))

def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + (tail.split(end, 1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    u.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_adjustment_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
