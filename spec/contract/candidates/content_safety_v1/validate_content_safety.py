#!/usr/bin/env python3
"""Finite content-safety owner with actual CT07 structure and CT22/CT15 checks."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'data_handling_v1/schemas/data_handling.schema.json', '1cfdeff833984e737d05716aa17a5d856338d7b70ad1a2607e0a61d1b84c7b65')
launcher.checked(ROOT.parent / 'context_v1/schemas/context.schema.json', 'f0a45ada3bd5069c211b26ef33e5ae30bf1bf1b9e6f418f55820e1d26be18950')
d = launcher.load_checked('_ct26_data', ROOT.parent / 'data_handling_v1/validate_data_handling.py', 'fbfb0206214410cbc188d1e92f35896567d234fc2e152b4166810bc4083fe921')
u, a, c, common, need, Rejection = d.u, d.a, d.c, d.common, d.need, d.Rejection
input_cut, bounded, ordered, sequence = d.input_cut, d.bounded, d.ordered, d.sequence
NO_GRANTS = dict(d.NO_GRANTS, content_truth=False, instruction_authority=False, execution_intent=False,
                 interpretation=False, physical_execution=False)
DATA_KINDS = {'data-subject', 'data-registry', 'classification-evidence', 'classifier-policy',
              'handling-context', 'handling-policy', 'data-predicate'}
BP01_KINDS = {'source', 'cut', 'precedence', 'target', 'context'}
# Only these modeled domain gaps may yield an unresolved decision. Request
# encoding errors and other structural or binding errors reject atomically.
DOMAIN_GAPS = frozenset((
    'unresolved-reference', 'stale-reference', 'observed-rollback', 'current-identity-conflict',
    'expired-or-not-yet-valid', 'classification-not-current-positive',
    'classifier-policy-revoked', 'registry-not-accepted', 'evidence-incomplete',
    'unknown-or-inapplicable-class', 'unmapped-class-combination', 'evidence-coverage-incomplete',
    'safety-context-inactive', 'safety-operation-inactive', 'safety-policy-current', 'safety-evidence-incomplete',
    'safety-unit-coverage', 'safety-inspection-coverage', 'safety-evidence-coverage',
    'bp01-source-owner', 'unknown-role', 'bp01-source-stale', 'bp01-observed-rollback'))



def data_db(db):
    return dict(records=[r for r in db['records'] if r['ref']['kind'] in DATA_KINDS],
                current=[r for r in db['current'] if r['kind'] in DATA_KINDS], authorization=db['authorization'])


def bp01_lineage(scope):
    return {target: c.digest(scope[source]) for target, source in (("business", "business_application"),
        ("client", "client_application"), ("tenant", "tenant"), ("principal", "principal"))}


def content_payload(ctx):
    """Exact bytes/roles/cut/consumer commitment, excluding downstream decisions."""
    return {k: copy.deepcopy(ctx[k]) for k in ('bp01_database', 'bp01_context', 'bp01_actor',
                'representation_ref', 'representation', 'consumer', 'mappings')}


class Schemas(u.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/content_safety.schema.json')
        need(data.get('$id') == 'urn:veronica:ct26:unissued:content-safety' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
            if type(x) is str: common.identity_parts(['ct26.label', 'value', x])
            elif type(x) is dict:
                for key, child in x.items():
                    # Raw BP01 content units retain their bytes, including non-NFC text.
                    if key == 'text' and set(x) == {'id', 'text'}: continue
                    labels(child)
            elif type(x) is list:
                for child in x: labels(child)
        labels(value)


class View(d.View):
    @staticmethod
    def slot(ref, body):
        if ref['kind'] == 'safety-context': return ref['kind'], c.slot(body['operation'])
        if ref['kind'] == 'safety-policy': return ref['kind'], c.slot(body['context'])
        return d.View.slot(ref, body)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, data_history=(), history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        need(type(data_history) in (list, tuple) and len(data_history) <= 64, 'data-history-limit')
        need(sum(bounded(e, 'envelope') for e in data_history) <= 8 * 1024 * 1024, 'data-history-size')
        need(all(e['request']['operation'] == 'classify' for e in data_history), 'bootstrap-safety-bypass')
        self._data = d.Model(source_history, authorization_history, data_history)
        self._auth = self._data._auth
        self.schemas = schemas or Schemas()
        self._bp_schemas = c.Schemas()
        self._base = c.digest(['ct26', self._base, a.base_digest(data_history)])
        self._initial_data = copy.deepcopy(data_history)
        self._bindings.update(self._data._bindings)
        self._observed, self._slots = copy.deepcopy(self._data._observed), copy.deepcopy(self._data._slots)
        self._heads, self._adapters, self._identities, self._bp_observed = {}, {}, {}, {}
        self._now = max(self._now, self._data._now)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        need(sum(bounded(e, 'envelope') for e in history) <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            self.schemas.check(e)
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), heads=self._heads, adapters=self._adapters,
            identities=self._identities, bp_observed=self._bp_observed, now=self._now, source_base=self._base, data=self._data.snapshot()))

    def _decode(self, envelope):
        result = super()._decode(envelope); e, q, db, adb = result
        if q['operation'] == 'data':
            dq = q['data_request']
            self._data._decode(dict(database=data_db(e['database']), request=dq, payload_digest=c.digest(dq)))
            need((dq['scope'], dq['actor'], dq['now']) == (q['scope'], q['actor'], q['now']), 'data-request-binding')
        return result

    def _prepare(self, envelope, decoded=None):
        e, q, prior, adb, bindings = super()._prepare(envelope, decoded)
        ddb = c.Database(data_db(e['database']), self._data.schemas)
        _, _, dv, _, _ = self._data._prepare(envelope, (e, q, ddb, adb))
        view = View(prior.db, self._observed, self._slots)
        view.data_identities, view.retired = dv.identities, dv.retired
        view.identities, view.bp_observed = copy.deepcopy(self._identities), copy.deepcopy(self._bp_observed)
        for row in view.db.data['records']:
            ref, body = row['ref'], row['payload']
            if ref['kind'] == 'safety-context':
                permanent = [body['scope'], body['actor'], list(c.slot(body['operation'])), body['consumer']]
                identity = c.slot(ref)
                need(identity not in view.identities or view.identities[identity] == permanent, 'safety-context-recycle')
                view.identities[identity] = permanent
                for source in body['bp01_database']['records']:
                    ref = source['ref']; slot = c.slot(ref)
                    view.bp_observed[slot] = max(view.bp_observed.get(slot, 0), int(ref['revision']))
        return e, q, view, adb, bindings

    def _owner_context(self, view, adb, q):
        ctx = self._data._current(view, q['context'], 'safety-context', q)
        operation = self._auth.current(adb, ctx['operation'], q['now'])
        need((operation['scope'], operation['actor']) == (q['scope'], q['actor']), 'safety-operation-lineage')
        return ctx, operation

    def _context(self, view, adb, q):
        ctx, operation = self._owner_context(view, adb, q)
        need(ctx['state'] == 'active', 'safety-context-inactive')
        need(operation['state'] == 'proposed', 'safety-operation-inactive')
        dq = dict(q, subject=ctx['operation'])
        handling = self._data._context(view, adb, ctx['handling_context'], dq)
        need(handling['action'] == 'read', 'safety-action-profile')
        need(ctx['representation'] == handling['representation'], 'safety-representation-binding')
        bp = ctx['bp01_database']
        need(all(r['ref']['kind'] in BP01_KINDS for r in bp['records']), 'downstream-bp01-input')
        db = c.Database(bp, self._bp_schemas)
        result = c.context(db, ctx['bp01_context'])
        context = db.resolve(ctx['bp01_context'], 'context', current=True)
        cut = c.cut(db, context['cut'])
        db.resolve(context['cut'], 'cut', current=True)
        lineage = bp01_lineage(q['scope'])
        need(context['lineage'] == cut['lineage'] == lineage and context['actor'] == ctx['bp01_actor'], 'bp01-context-lineage')
        need(context['purpose'] == handling['purpose'], 'bp01-purpose-drift')
        # Exact, protected source-cut mapping: kind differs between admitted finite encodings.
        need(handling['source_cut'] == dict(context['cut'], kind='source-cut'), 'bp01-source-cut-binding')
        need(result['source_cut'] == context['cut'], 'bp01-cut-drift')
        for row in bp['records']:
            ref, body = row['ref'], row['payload']
            need(int(ref['revision']) <= view.bp_observed[c.slot(ref)], 'bp01-observation')
            if ref in bp['current']:
                need(int(ref['revision']) == view.bp_observed[c.slot(ref)], 'bp01-observed-rollback')
            if ref['kind'] == 'source':
                need(body['lineage'] == lineage and body['owner'] == ctx['bp01_actor'], 'bp01-source-owner')
        sequence(ctx['mappings'])
        need(ordered([x['source'] for x in ctx['mappings']]) == ordered(cut['sources']), 'bp01-mapping-coverage')
        need(ordered([x['subject'] for x in ctx['mappings']]) == handling['sources'], 'data-mapping-coverage')
        coverage = []
        policy = db.resolve(context['precedence'], 'precedence', current=True)
        sources = []
        for mapping in ctx['mappings']:
            source, _ = c.source(db, mapping['source'], policy)
            need(db.current.get(c.slot(mapping['source'])) == mapping['source'] and
                 int(mapping['source']['revision']) == view.bp_observed[c.slot(mapping['source'])], 'bp01-source-stale')
            subject = self._data._current(view, mapping['subject'], 'data-subject', q)
            need(source['representation'] == ctx['representation_ref'], 'bp01-representation-drift')
            need(subject['content_digest'] == c.digest(source['units']) and subject['provenance'] == ordered(source['provenance']), 'bp01-source-bytes')
            coverage.extend(dict(source=mapping['source'], unit=unit['id']) for unit in source['units'])
            sources.append(source)
        op = self._auth.current(adb, ctx['operation'], q['now'])
        need(op['payload_digest'] == c.digest(content_payload(ctx)), 'content-operation-payload')
        return ctx, handling, ordered(coverage), sources

    def _inputs(self, view, adb, q):
        ctx, handling, complete, sources = self._context(view, adb, q)
        policy = self._data._current(view, q['policy'], 'safety-policy', q)
        need(policy['context'] == q['context'] and policy['state'] == 'active', 'safety-policy-current')
        for values in (policy['allowed_roles'], policy['origins'], policy['evidence'], policy['coverage'],
                       q['evidence'], q['coverage'], q['uncertainties'], q['omissions'], q['classifications']): sequence(values)
        need(policy['evidence'] == q['evidence'] and q['evidence'], 'safety-evidence-coverage')
        need(policy['coverage'] == q['coverage'] == complete and complete, 'safety-unit-coverage')
        covered = []
        for entry in q['classifications']:
            subject, outputs = self._data._classified(view, entry['decision'], q)
            need(outputs == entry['outputs'], 'safety-classification-output'); covered.append(subject)
        need(ordered(covered) == handling['sources'], 'safety-classification-coverage')
        need(len(q['upstream']) == 3, 'safety-upstream-coverage')
        outcomes = []
        for ref, (role, issuer) in zip(q['upstream'], d.ROLES[:3]):
            body = self._data._current(view, ref, 'data-predicate', q)
            need((body['role'], body['issuer'], body['context'], body['subject'], body['classifications']) ==
                 (role, issuer, ctx['handling_context'], ctx['operation'], q['classifications']), 'safety-upstream-binding')
            outcomes.append(body['outcome'])
        evidence_coverage, uncertainties, omissions, findings, identities = [], [], [], [], set()
        for ref in q['evidence']:
            ev = self._data._current(view, ref, 'safety-evidence', q)
            need(c.slot(ref) not in identities, 'safety-duplicate-evidence'); identities.add(c.slot(ref))
            need((ev['context'], ev['authority'], ev['issuer'], ev['rules']) ==
                 (q['context'], policy['evidence_authority'], policy['evidence_issuer'], policy['rules']), 'safety-evidence-binding')
            need(ev['state'] == 'complete', 'safety-evidence-incomplete')
            for values in (ev['coverage'], ev['uncertainties'], ev['omissions']): sequence(values)
            evidence_coverage.extend(ev['coverage']); uncertainties.extend(ev['uncertainties']); omissions.extend(ev['omissions']); findings.append(ev['finding'])
        need(ordered(evidence_coverage) == complete, 'safety-inspection-coverage')
        need(q['uncertainties'] == ordered(list(set(uncertainties))) and q['omissions'] == ordered(list(set(omissions))), 'safety-uncertainty-hidden')
        if policy['effect'] == 'deny' or 'denied' in outcomes or 'denied' in findings: return 'denied'
        if policy['effect'] == 'unknown' or 'unresolved' in outcomes or 'unknown' in findings or uncertainties or omissions: return 'unresolved'
        if any(s['role'] not in policy['allowed_roles'] or s['origin'] not in policy['origins'] for s in sources): return 'denied'
        return 'satisfied'

    def _head(self, key):
        ref = self._heads.get(key)
        rows = [row for row in self._records.values() if row['ref']['kind'] == 'content-safety-decision'
                and c.slot(row['payload']['request']['context']) == key]
        if not rows:
            need(ref is None, 'damaged-safety-head')
            return None
        need(type(ref) is dict and set(ref) == {'kind','id','revision','digest'}, 'damaged-safety-head')
        previous = None
        for index, row in enumerate(sorted(rows, key=lambda r: int(r['ref']['revision'])), 1):
            current = row['ref']; body = row['payload']
            need(c.record(current['kind'], current['id'], body, current['revision']) == row and
                 current['revision'] == str(index) and body['previous'] == previous, 'damaged-safety-head')
            previous = current
        need(ref == previous, 'damaged-safety-head')
        self.resolve(ref, 'content-safety-decision')
        return ref

    def _satisfied(self, view, adb, q):
        decision = self.resolve(q['decision'], 'content-safety-decision'); original = decision['request']
        need(self._head(c.slot(q['context'])) == q['decision'] and decision['outcome'] == 'satisfied', 'safety-not-current-positive')
        need(all(original[k] == q[k] for k in ('context','scope','actor')), 'safety-consumer-binding')
        need(q['now'] < original['expires_at'], 'safety-expired')
        need(self._inputs(view, adb, dict(original, now=q['now'])) == 'satisfied', 'safety-input-drift')
        return decision

    def _issue(self, view, adb, q, event, fresh):
        for name in ('evidence', 'coverage', 'classifications', 'uncertainties', 'omissions'):
            sequence(q[name])
        need(len({c.slot(ref) for ref in q['evidence']}) == len(q['evidence']), 'safety-duplicate-evidence')
        need(len({c.slot(item['decision']) for item in q['classifications']}) == len(q['classifications']),
             'safety-duplicate-classification')
        # Domain uncertainty cannot reserve a decision key without proven ownership.
        self._owner_context(view, adb, q)
        key = c.slot(q['context']); old = self._head(key)
        need(q['expected'] == old, 'safety-expected-current')
        if old is not None:
            prior = self.resolve(old, 'content-safety-decision')['request']
            need((prior['scope'], prior['actor']) == (q['scope'], q['actor']), 'safety-decision-lineage')
        need(q['expires_at'] > q['now'], 'safety-expiry')
        outcome, reason = 'unresolved', 'required-current-input-unresolved'
        try: outcome = self._inputs(view, adb, q); reason = 'exact-current-inputs-' + outcome
        except Rejection as error:
            if error.code not in DOMAIN_GAPS: raise
            reason = error.code
        row = c.record('content-safety-decision', c.digest(['ct26.decision', list(key)]),
            dict(issuer=q['issuer'], request=q, outcome=outcome, reason=reason, previous=old, event=event),
            str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._heads[key] = row['ref']
        return dict(decision=row['ref'], outcome=outcome)

    def _delegate(self, view, adb, q, event, fresh):
        dq = q['data_request']; guarded = dq['operation'] != 'classify'
        if not guarded: need(q['context'] is None and q['decision'] is None, 'classification-safety-cycle')
        else:
            need(q['context'] is not None and q['decision'] is not None, 'safety-decision-required')
            decision = self._satisfied(view, adb, q); original = decision['request']
            ctx = view.current(q['context'], q['now'])
            need((dq['context'], dq['subject']) == (ctx['handling_context'], ctx['operation']), 'safety-handling-context')
            if dq['operation'] == 'handle':
                need(dq['classifications'] == original['classifications'], 'safety-handling-classifications')
                need(len(dq['predicates']) == 4 and dq['predicates'][:3] == original['upstream'], 'safety-handling-upstream')
            else:
                ref = self._adapters.get(c.key(dq['handling'])); need(ref is not None, 'safety-handling-binding-missing')
                body = self.resolve(ref, 'safety-handling-binding')
                need((body['decision'], body['context']) == (q['decision'], q['context']), 'safety-handling-drift')
            if dq['operation'] == 'consume':
                need((dq['issuer'], dq['idempotency']) not in self._data._replays and
                     dq['authorization_request']['idempotency'] not in self._auth._replays, 'historical-consumption-not-fresh')
        result = self._data.apply(dict(database=data_db(view.db.data), request=dq, payload_digest=c.digest(dq)))
        self._auth = self._data._auth
        if guarded and dq['operation'] == 'handle':
            handling = result['decision']; old = self._adapters.get(c.key(handling))
            body = dict(issuer='CT26-Adapter', decision=q['decision'], context=q['context'], handling=handling, predicate=dq['predicates'][3])
            if old is not None:
                prior = self.resolve(old, 'safety-handling-binding')
                need(all(prior[k] == value for k, value in body.items()), 'safety-handling-rebind')
            else:
                row = c.record('safety-handling-binding', c.digest(['ct26.binding', handling]), dict(body, event=event))
                fresh.append(row); self._adapters[c.key(handling)] = row['ref']
        outer = dict(data_result=result)
        if guarded and dq['operation'] == 'consume':
            need(result.get('fixture_action_consumable') is True, 'safety-action-not-consumable')
            row = c.record('safety-execution-reference', c.digest(['ct26.execution', event]), dict(issuer='CT26-Adapter',
                decision=q['decision'], context=q['context'], consumption=result, event=event))
            fresh.append(row); outer['execution'] = row['ref']
        return outer

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('safety-event', c.digest(['ct26.event', q['issuer'], q['idempotency']]),
                         dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        if q['operation'] == 'decide': result = self._issue(view, adb, q, event['ref'], fresh)
        elif q['operation'] == 'consume-safety':
            self._satisfied(view, adb, q); result = dict(fixture_safety_satisfied=True, decision=q['decision'])
        else: result = self._delegate(view, adb, q, event['ref'], fresh)
        fresh.append(c.record('safety-publication-intent', c.digest(['ct26.publication', q['issuer'], q['idempotency']]),
            dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        for key, digest in self._data._bindings.items():
            need(key not in bindings or bindings[key] == digest, 'data-reference-rebind'); bindings[key] = digest
        self._bindings, self._slots, self._identities, self._bp_observed = bindings, view.slots, view.identities, view.bp_observed
        self._data._identities, self._data._retired = view.data_identities, view.retired
        for row in view.db.data['records']:
            ref = row['ref']; slot, revision = c.slot(ref), int(ref['revision'])
            self._observed[slot] = max(self._observed.get(slot, 0), revision)
            if ref['kind'] in DATA_KINDS: self._data._observed[slot] = max(self._data._observed.get(slot, 0), revision)
        self._data._slots = d.View(c.Database(data_db(view.db.data), self._data.schemas), self._data._observed, self._data._slots).slots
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


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Context and Conversation', '## Workspace and results'), ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Authority allocation', '## Consent, privacy, Conversation, and Memory'), ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Scope and authority', '## Interpretation modes, multimedia, and opaque handling'), ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Directed consumption and operation authorization', '### F2: opaque and interpretation-mode separation'), ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '### F7: current-head concurrency and corruption', None), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R3-001-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R3-001-R1 -->'))


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + (tail.split(end, 1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    d.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_content_safety_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
