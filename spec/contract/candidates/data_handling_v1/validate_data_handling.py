#!/usr/bin/env python3
"""Finite classification/handling owners and actual CT15 consumption adapter."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'usage_v1/schemas/usage.schema.json', 'a1b63347baa18fd9ad2209f269aa2804ce736b01b13a5d823ff11c21d629c54d')
u = launcher.load_checked('_ct22_infrastructure', ROOT.parent / 'usage_v1/validate_usage.py', '361f75033cf80211bbb73d8a73abccff6ae654fc1063524c20f8b2ee8e3ccca8')
a, c, common, need, Rejection = u.a, u.c, u.common, u.need, u.Rejection
input_cut, bounded = u.input_cut, u.bounded
NO_GRANTS = dict(u.NO_GRANTS, data_access=False, privacy=False, export=False, dispatch=False)
ROLES = [('privacy', 'BP03R2-Privacy'), ('lifecycle', 'BP03R2-Lifecycle'),
         ('export', 'BP03R2-Export'), ('safety', 'BP03-Safety')]


def ordered(values): return sorted(values, key=common.canonical_json)


def sequence(values):
    need(values == ordered(values) and len({c.digest(x) for x in values}) == len(values), 'noncanonical-sequence')


class Schemas(u.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/data_handling.schema.json')
        need(data.get('$id') == 'urn:veronica:ct22:unissued:data-handling' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
        super().check(value, definition)
        def labels(x):
            if type(x) is str:
                common.identity_parts(['ct22.label', 'value', x])
            elif type(x) is dict:
                for child in x.values(): labels(child)
            elif type(x) is list:
                for child in x: labels(child)
        labels(value)


class View(u.View):
    @staticmethod
    def slot(ref, p):
        if ref['kind'] == 'data-registry': return ref['kind'], c.digest(p['scope'])
        if ref['kind'] == 'classifier-policy': return ref['kind'], c.slot(p['subject'])
        if ref['kind'] in ('handling-context', 'handling-policy'): return ref['kind'], c.slot(p['subject'])
        if ref['kind'] == 'data-predicate': return ref['kind'], (p['role'], c.slot(p['subject']))
        return c.slot(ref)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        # The bootstrap admits grants only. Final decisions must follow owned handling.
        need(all(e['request']['operation'] in ('workorder-grant', 'run-grant', 'revoke') for e in authorization_history), 'bootstrap-final-authorization')
        self.schemas = schemas or Schemas()
        self._base = c.digest(['ct22', self._base])
        self._classifications, self._handling, self._adapters = {}, {}, {}
        self._identities, self._retired = {}, set()
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        need(sum(bounded(e, 'envelope') for e in history) <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), classifications=list(self._classifications.values()),
            handling=list(self._handling.values()), adapters=list(self._adapters.values()), now=self._now, source_base=self._base,
            authorization_history=self._auth.history()))

    def _decode(self, envelope):
        result = super()._decode(envelope)
        e, q, db, adb = result
        if q['operation'] in ('authorize', 'consume'):
            aq = q['authorization_request']
            self._auth.schemas.check(dict(database=e['database']['authorization'], request=aq, payload_digest=c.digest(aq)))
            need((aq['operation'], aq['scope'], aq['actor'], aq['now'], aq['subject']) ==
                 (q['operation'], q['scope'], q['actor'], q['now'], q['subject']), 'authorization-request-binding')
        return result

    def _prepare(self, envelope, decoded=None):
        e, q, old, adb, bindings = super()._prepare(envelope, decoded)
        view = View(old.db, self._observed, self._slots)
        view.identities, view.retired = copy.deepcopy(self._identities), set(self._retired)
        for row in view.db.data['records']:
            ref, p = row['ref'], row['payload']
            if ref['kind'] == 'data-subject':
                identity = c.slot(ref); permanent = [p['scope'], p['actor'], p['representation']]
                need(identity not in view.identities or view.identities[identity] == permanent, 'data-identity-recycle')
                view.identities[identity] = permanent
            if ref['kind'] == 'data-registry':
                # Retirements seen even on a non-current supplied revision cannot disappear.
                view.retired.update(tuple(x) for x in p['retired'])
        return e, q, view, adb, bindings

    def _current(self, view, ref, kind, q):
        need(ref['kind'] == kind, 'input-kind')
        p = view.current(ref, q['now'])
        need((p['scope'], p['actor']) == (q['scope'], q['actor']), 'input-lineage')
        return p

    def _classification_inputs(self, view, q):
        subject = self._current(view, q['subject'], 'data-subject', q)
        sequence(subject['provenance']); need(subject['provenance'], 'missing-provenance')
        policy = self._current(view, q['policy'], 'classifier-policy', q)
        need(policy['subject'] == q['subject'], 'classifier-policy-binding')
        need(policy['state'] == 'active', 'classifier-policy-revoked')
        registry = self._current(view, policy['registry'], 'data-registry', q)
        need(registry['state'] == 'accepted', 'registry-not-accepted')
        sequence(registry['owners']); sequence(registry['retired']); sequence(registry['entries'])
        classes = {}
        for entry in registry['entries']:
            identity = entry['class_ref']; common.identity_parts(identity)
            need(identity[0] == 'data.class' and identity[1] in registry['owners'], 'unregistered-class-owner')
            need(tuple(identity) not in classes and tuple(identity) not in view.retired, 'class-recycle-or-duplicate')
            sequence(entry['representations']); classes[tuple(identity)] = entry['representations']
        for x in registry['retired']:
            common.identity_parts(x); need(x[0] == 'data.class' and x[1] in registry['owners'], 'retired-class-owner')
        for values in (q['evidence'], q['outputs'], q['coverage'], policy['evidence'], policy['coverage'], policy['output_sets']): sequence(values)
        need(q['evidence'] == policy['evidence'] and q['evidence'] and q['coverage'] == policy['coverage'] and q['coverage'], 'classification-coverage')
        identities, outputs, coverage = set(), {}, set()
        for ref in q['evidence']:
            ev = self._current(view, ref, 'classification-evidence', q)
            identity = (c.key(ev['authority']), c.slot(ref))
            need(identity not in identities, 'duplicate-evidence-identity'); identities.add(identity)
            need((ev['subject'], ev['source_cut'], ev['representation'], ev['provenance'], ev['classifier'], ev['registry']) ==
                 (q['subject'], subject['source_cut'], subject['representation'], subject['provenance'], policy['classifier'], policy['registry']), 'evidence-binding')
            need(ev['issuer'] == policy['evidence_issuer'] and ev['authority'] == policy['evidence_authority'], 'evidence-authority')
            need(ev['state'] == 'complete', 'evidence-incomplete')
            sequence(ev['classes']); sequence(ev['coverage']); need(ev['coverage'], 'evidence-coverage-empty')
            coverage.update(ev['coverage'])
            for x in ev['classes']: outputs[tuple(x)] = x
        need(sorted(coverage) == q['coverage'], 'evidence-coverage-incomplete')
        result = ordered(list(outputs.values()))
        need(result and q['outputs'] == result, 'classification-output-binding')
        for x in result:
            common.identity_parts(x)
            need(tuple(x) in classes and subject['representation'] in classes[tuple(x)], 'unknown-or-inapplicable-class')
        for combination in policy['output_sets']: sequence(combination)
        need(result in policy['output_sets'], 'unmapped-class-combination')
        return result

    def _classified(self, view, ref, q):
        p = self.resolve(ref, 'data-classification-decision'); original = p['request']
        need(self._classifications.get(c.slot(original['subject'])) == ref and p['outcome'] == 'classified', 'classification-not-current-positive')
        need((original['scope'], original['actor']) == (q['scope'], q['actor']), 'classification-lineage')
        evaluated = self._classification_inputs(view, dict(original, now=q['now']))
        need(p['outputs'] == evaluated, 'classification-output-drift')
        return original['subject'], evaluated

    def _context(self, view, adb, ref, q):
        context = self._current(view, ref, 'handling-context', q)
        op = self._auth.current(adb, q['subject'], q['now'])
        need(context['state'] == 'active' and context['subject'] == q['subject'], 'handling-context-binding')
        need((op['scope'], op['actor']) == (q['scope'], q['actor']), 'operation-lineage')
        for name in ('action', 'purpose', 'source_cut', 'target', 'payload_digest'):
            need(context[name] == op[name], 'operation-context-drift')
        sequence(context['sources']); need(context['sources'], 'missing-handling-sources')
        for ref in context['sources']:
            subject = self._current(view, ref, 'data-subject', q)
            need(subject['source_cut'] == context['source_cut'] and subject['representation'] == context['representation'], 'source-representation-drift')
        return context

    def _handling_inputs(self, view, adb, q):
        context = self._context(view, adb, q['context'], q)
        policy = self._current(view, q['policy'], 'handling-policy', q)
        need(policy['subject'] == q['subject'] and policy['context'] == q['context'], 'handling-policy-binding')
        sequence(q['classifications']); covered = []
        for entry in q['classifications']:
            subject, outputs = self._classified(view, entry['decision'], q)
            need(entry['outputs'] == outputs, 'handling-output-binding'); covered.append(subject)
        need(len({c.slot(x) for x in covered}) == len(covered) and ordered(covered) == context['sources'], 'handling-classification-coverage')
        need(len(q['predicates']) == len(ROLES), 'handling-predicate-coverage')
        outcomes = []
        for ref, (role, issuer) in zip(q['predicates'], ROLES):
            p = self._current(view, ref, 'data-predicate', q)
            need((p['role'], p['issuer'], p['subject'], p['context'], p['classifications']) ==
                 (role, issuer, q['subject'], q['context'], q['classifications']), 'predicate-binding')
            outcomes.append(p['outcome'])
        if policy['effect'] == 'unknown' or 'unresolved' in outcomes: return 'unresolved'
        if policy['effect'] == 'deny' or 'denied' in outcomes: return 'denied'
        return 'allowed'

    def _handling_allowed(self, view, adb, ref, context, q):
        p = self.resolve(ref, 'data-handling-decision'); original = p['request']
        need(self._handling.get(c.slot(q['subject'])) == ref and p['outcome'] == 'allowed', 'handling-not-current-allowed')
        need((original['subject'], original['scope'], original['actor'], original['context']) ==
             (q['subject'], q['scope'], q['actor'], context), 'handling-consumer-binding')
        need(self._handling_inputs(view, adb, dict(original, now=q['now'])) == 'allowed', 'handling-input-drift')
        return p

    def _issue(self, view, adb, q, event, fresh):
        classify = q['operation'] == 'classify'
        heads = self._classifications if classify else self._handling
        key = c.slot(q['subject']); old = heads.get(key)
        need(q['expected'] == old, 'decision-expected-current')
        if classify:
            for values in (q['evidence'], q['outputs'], q['coverage']): sequence(values)
        outcome, reason, outputs = 'unresolved', 'required-current-input-unresolved', []
        try:
            if classify: outputs = self._classification_inputs(view, q); outcome = 'classified'
            else: outcome = self._handling_inputs(view, adb, q)
            reason = 'exact-current-inputs-' + outcome
        except Rejection as error:
            # Malformed evidence/outputs are not a successor decision. Domain unknowns
            # may issue an explicit empty unresolved result; neither path grants use.
            if classify and error.code not in ('unresolved-reference', 'classifier-policy-revoked',
                    'registry-not-accepted', 'evidence-incomplete', 'unknown-or-inapplicable-class',
                    'unmapped-class-combination', 'evidence-coverage-incomplete'):
                raise
            reason = error.code
        kind = 'data-classification-decision' if classify else 'data-handling-decision'
        p = dict(issuer=q['issuer'], request=q, outcome=outcome, reason=reason, previous=old, event=event)
        if classify: p['outputs'] = outputs
        row = c.record(kind, c.digest(['ct22', kind, list(key)]), p, str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); heads[key] = row['ref']
        return dict(decision=row['ref'], outcome=outcome, **({'outputs': outputs} if classify else {}))

    def _authorization(self, view, adb, q, event, fresh):
        self._handling_allowed(view, adb, q['handling'], q['context'], q)
        aq = q['authorization_request']
        if q['operation'] == 'authorize':
            need(len(aq['predicates']) == len(a.ROLES), 'authorization-predicate-coverage')
        if q['operation'] == 'consume':
            adapter = self._adapters.get(c.key(aq['decision']))
            need(adapter is not None, 'missing-handling-authorization-binding')
            p = self.resolve(adapter, 'handling-authorization-binding')
            need((p['handling'], p['context'], p['subject'], p['scope'], p['actor']) ==
                 (q['handling'], q['context'], q['subject'], q['scope'], q['actor']), 'authorization-handling-drift')
        result = self._auth.apply(dict(database=adb.data, request=aq, payload_digest=c.digest(aq)))
        if q['operation'] == 'authorize':
            previous = self._adapters.get(c.key(result['decision']))
            if previous is not None:
                p = self.resolve(previous, 'handling-authorization-binding')
                need((p['handling'], p['context'], p['subject'], p['scope'], p['actor']) ==
                     (q['handling'], q['context'], q['subject'], q['scope'], q['actor']), 'authorization-rebind')
                return dict(authorization=result['decision'], outcome=result['outcome'], binding=previous)
            row = c.record('handling-authorization-binding', c.digest(['ct22.binding', result['decision']]),
                dict(issuer='BP03', authorization=result['decision'], handling=q['handling'], context=q['context'],
                     predicate=aq['predicates'][1], scope=q['scope'], actor=q['actor'], subject=q['subject'], event=event))
            fresh.append(row); self._adapters[c.key(result['decision'])] = row['ref']
            return dict(authorization=result['decision'], outcome=result['outcome'], binding=row['ref'])
        return dict(authorization=result['decision'], fixture_action_consumable=True)

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('data-event', c.digest(['ct22.event', q['issuer'], q['idempotency']]),
                         dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        if q['operation'] in ('classify', 'handle'): result = self._issue(view, adb, q, event['ref'], fresh)
        else: result = self._authorization(view, adb, q, event['ref'], fresh)
        fresh.append(c.record('data-publication-intent', c.digest(['ct22.publication', q['issuer'], q['idempotency']]),
                             dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        self._bindings, self._slots = bindings, view.slots
        self._identities, self._retired = view.identities, view.retired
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


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Authority allocation', '## Consent, privacy, Conversation, and Memory'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R2-001-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R2-001-R1 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'))


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + tail.split(end, 1)[0]))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    a.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_data_handling_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
