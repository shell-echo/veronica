#!/usr/bin/env python3
"""CT60 finite current owner consumption before guarded BP01 Context access."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT60 run.py with -I -S -B')
import copy
import json
from pathlib import Path
import run as launcher
from pins import UPSTREAM

ROOT = Path(__file__).resolve().parent
for name, sha in UPSTREAM.items():
    launcher.checked(ROOT.parent / name, sha)
original_pins = sys.modules['pins']
sys.modules['pins'] = launcher.load_checked('_ct60_governance_pins', ROOT.parent / 'conversation_governance_v1/pins.py',
    UPSTREAM['conversation_governance_v1/pins.py'])
try:
    g = launcher.load_checked('_ct60_governance', ROOT.parent / 'conversation_governance_v1/validate_governance.py',
        UPSTREAM['conversation_governance_v1/validate_governance.py'])
finally:
    sys.modules['pins'] = original_pins
i = launcher.load_checked('_ct60_interpretation', ROOT.parent / 'interpretation_safety_v1/validate_interpretation_safety.py',
    UPSTREAM['interpretation_safety_v1/validate_interpretation_safety.py'])
sys.modules['validate_conversation'] = g.v
f = launcher.load_checked('_ct60_projection', ROOT.parent / 'conversation_v1/compose_f01.py',
    UPSTREAM['conversation_v1/compose_f01.py'])
s, c, need, Rejection = i.s, g.c, g.need, g.Rejection
ERRORS = (g.Rejection, g.v.Rejection, i.Rejection, c.Rejection)
PREFIX = 'ct60:consumer:'
NO_GRANTS = dict(i.NO_GRANTS, fixture_context_consumable=False, fixture_source_consumable=False,
                 historical_replay=False)


def project_ref(kind, value):
    return c.record(kind, 'ct60:' + c.digest(value), value)['ref']


def consumer_ref(source_request, context_request):
    return project_ref('interpretation-consumer', dict(source=source_request, context=context_request))


def destination_ref(source_request, context_request):
    return project_ref('resource', dict(source=source_request, context=context_request))


def _bind(envelope, module, bindings):
    """Preserve owner outcomes; bind only selected seams, rebuilding ordered links."""
    result = copy.deepcopy(envelope)
    db = module.Database(result['database'], module.Schemas())
    refs, rows = [], []
    for ref, (role, _) in zip(result['proofs'], module.roles(result['request'])):
        body = db.resolve(ref, 'predicate')
        body['upstream'] = copy.deepcopy(refs)
        identity = ('ct60:' + c.digest([role, bindings[role], body['request_digest']])
                    if role in bindings else ref['id'])
        row = c.record('predicate', identity, body, ref['revision'])
        rows.append(row); refs.append(row['ref'])
    old = {c.key(ref) for ref in result['proofs']}
    result['database']['records'] = [r for r in result['database']['records'] if c.key(r['ref']) not in old] + rows
    result['database']['current'] = [r for r in result['database']['current'] if c.key(r) not in old] + refs
    result['proofs'] = refs
    return result


def bind_source(envelope, safety, interpretation):
    return _bind(envelope, g.v, {'content-safety': safety, 'interpretation': interpretation})


def bind_context(envelope, source_event, safety, interpretation):
    # The read decision refers to the complete native request and exact governed cut.
    source = {k: source_event[k] for k in ('privacy', 'retention', 'hold', 'lifecycle_cut', 'sources')}
    source['request'] = source_event['envelope']['request']
    return _bind(envelope, g.v.c, {'source-cuts': source, 'content-safety': safety, 'interpretation': interpretation})


def clone(model):
    memo, visited = {}, set()
    def visit(value):
        if id(value) in visited: return
        visited.add(id(value))
        for name in ('schemas', '_bp_schemas'):
            schema = getattr(value, name, None)
            if schema is not None: memo[id(schema)] = schema
        for name in ('_governance', '_bp', '_owner', '_privacy', '_data', '_safety', '_auth', '_commercial'):
            child = getattr(value, name, None)
            if child is not None: visit(child)
    visit(model)
    return copy.deepcopy(model, memo)


def remember(owner, envelope):
    """Validated external knowledge transaction, with no positive owner decision."""
    _, q, view, adb, bindings = owner._prepare(envelope)
    owner._bindings, owner._slots, owner._identities = bindings, view.slots, view.identities
    sv = view.safety
    owner._safety._identities, owner._safety._bp_observed = sv.identities, sv.bp_observed
    owner._safety._data._identities, owner._safety._data._retired = sv.data_identities, sv.retired
    for row in view.db.data['records']:
        ref = row['ref']; slot, revision = c.slot(ref), int(ref['revision'])
        owner._observed[slot] = max(owner._observed.get(slot, 0), revision)
        if ref['kind'] in i.CONTENT_KINDS:
            owner._safety._observed[slot] = max(owner._safety._observed.get(slot, 0), revision)
        if ref['kind'] in s.DATA_KINDS:
            owner._safety._data._observed[slot] = max(owner._safety._data._observed.get(slot, 0), revision)
    owner._safety._slots = s.View(sv.db, owner._safety._observed, owner._safety._slots).slots
    owner._safety._data._slots = i.d.View(c.Database(s.data_db(view.db.data), owner._safety._data.schemas),
        owner._safety._data._observed, owner._safety._data._slots).slots
    auth = owner._auth
    auth._slots, auth._topologies = auth.knowledge(adb)
    for rows, observed in ((adb.data['records'], auth._observed), (adb.commercial.data['records'], auth._commercial._observed)):
        for row in rows:
            ref = row['ref']; observed[c.slot(ref)] = max(observed.get(c.slot(ref), 0), int(ref['revision']))
    auth._commercial._authority_slots = auth._commercial.authority_slots(adb.commercial)
    auth._commercial._attestations = auth._commercial.evidence_bindings(adb.commercial)
    auth._commercial._lineage = adb.lineage
    owner._now = q['now']


def bounded_event(event):
    need(type(event) is dict and event.get('kind') in ('governance', 'safety-owner', 'observe-safety', 'consume'), 'event-kind')
    kind = event['kind']
    if kind == 'governance':
        need(set(event) == {'kind','event'}, 'event-shape')
        size = g.bounded_event(event['event'])
    elif kind in ('safety-owner','observe-safety'):
        need(set(event) == {'kind','envelope'}, 'event-shape')
        size = i.bounded(event['envelope'], 'envelope')
    else:
        need(set(event) == {'kind','idempotency','source','context','safety','interpretation','observation'}, 'consume-shape')
        size = g.bounded_event(event['source'])
        # CT07 envelopes and each scalar/reference retain their original 64 KiB
        # JSON bound. CT27 envelopes retain the reviewed component-wise bound.
        size += len(g.v.common.canonical_json(event['context']))
        size += len(g.v.common.canonical_json({k:value for k,value in event.items() if k not in ('source','context')}))
    size += 64  # Fixed outer framing, charged in addition to all component bytes.
    need(size <= 1024 * 1024, 'event-limit')
    return size


class Model:
    def __init__(self, governance, safety, history=()):
        need(type(governance) is dict and set(governance) <= {'seed','scope','actor','source_history','authorization_history','data_history','history'}
             and {'seed','scope','actor','source_history','authorization_history'} <= set(governance), 'governance-bootstrap')
        need(type(safety) is dict and set(safety) <= {'source_history','authorization_history','data_history','safety_history','history'}
             and {'source_history','authorization_history'} <= set(safety), 'safety-bootstrap')
        # Only owner issuance belongs in the initial CT27 history, never a consumer receipt.
        self._governance, self._safety = g.Model(**governance), i.Model(**safety)
        for e in safety.get('history', ()):
            q = e['request']
            need(q['operation'] in ('decide','content') and not q['idempotency'].startswith(PREFIX), 'safety-issuance-only')
        self._scope, self._actor = copy.deepcopy(governance['scope']), copy.deepcopy(governance['actor'])
        lineage = self._safety._auth._commercial._lineage
        need(lineage is not None, 'safety-lineage-required')
        lineage.scope(self._scope); lineage.actor(self._actor)
        need(lineage.actor_scope(self._actor) == self._scope, 'safety-profile')
        self._now = max(self._governance._now, self._safety._now)
        self._observation, self._replays, self._history, self._bytes = None, {}, [], 0
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        for event in history:
            before = len(self._history); self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')

    def snapshot(self):
        return copy.deepcopy(dict(governance=self._governance.snapshot(), safety=self._safety.snapshot(),
            observation=self._observation, replays=self._replays, now=self._now))

    def history(self): return copy.deepcopy(self._history)

    def _external(self, event):
        kind = event['kind']
        if kind == 'governance':
            need(set(event) == {'kind','event'} and type(event['event']) is dict and
                 event['event'].get('kind') in ('owner','observe'), 'governance-event')
            g.bounded_event(event['event'])
            self._governance._owner.schemas.check(event['event']['envelope'])
            q = event['event']['envelope']['request']
            historical = event['event']['kind'] == 'owner' and (q['issuer'],q['idempotency']) in self._governance._owner._replays
            need(historical or q['now'] >= self._now, 'time-rollback')
            result = self._governance.apply(event['event'])
            if result.get('historical_replay'): return result
            self._now = q['now']; return result
        need(set(event) == {'kind','envelope'}, 'safety-event-shape')
        envelope = event['envelope']; self._safety.schemas.check(envelope); q = envelope['request']
        need((q['scope'],q['actor']) == (self._scope,self._actor), 'safety-owner-profile')
        if kind == 'safety-owner':
            need(q['operation'] in ('decide','content') and not q['idempotency'].startswith(PREFIX), 'safety-issuance-only')
            historical = (q['issuer'], q['idempotency']) in self._safety._replays
            need(historical or q['now'] >= self._now, 'time-rollback')
            result = self._safety.apply(envelope)
            if historical: return dict(result, historical_replay=True)
            self._now = q['now']; return result
        need(q['operation'] == 'consume-interpretation', 'observation-profile')
        need(q['now'] >= self._now, 'time-rollback')
        remember(self._safety, envelope)
        ref = project_ref('safety-observation', dict(sequence=len(self._history), request_digest=c.digest(q),
                          payload_digest=envelope['payload_digest']))
        self._observation = dict(ref=ref, envelope=copy.deepcopy(envelope))
        self._now = q['now']
        return dict(NO_GRANTS, observation=ref)

    def _consume(self, event, probe=False):
        need(set(event) == {'kind','idempotency','source','context','safety','interpretation','observation'}, 'consume-shape')
        identity = event['idempotency']
        need(type(identity) is str and 0 < len(identity) <= 128, 'idempotency-shape')
        c.common.identity_parts(['ct60.identity', 'value', identity])
        source, context = event['source'], event['context']
        g.bounded_event(source); need(source['kind'] == 'consume', 'guarded-source-required')
        need(set(source) == {'kind','envelope','observation','privacy','retention','hold','lifecycle_cut','sources'}, 'guarded-source-shape')
        self._governance._bp.schemas.check(source['envelope'])
        self._safety._safety._bp_schemas.check(context)
        q, cq = source['envelope']['request'], context['request']
        need(q['operation'] in g.READS and cq['operation'] == 'consume', 'context-read-profile')
        for name, kind in (('safety','content-safety-decision'), ('interpretation','content-interpretation-safety-decision'), ('observation','safety-observation')):
            self._safety._safety._bp_schemas.check(event[name], 'ref')
            need(event[name]['kind'] == kind, 'consumer-reference-kind')
        payload = c.digest(dict(event, source=c.digest(source), context=c.digest(context)))
        old = self._replays.get(identity)
        if old is not None:
            need(old['payload'] == payload, 'idempotency-conflict')
            if not probe:
                return dict(NO_GRANTS, disposition='historical', historical_disposition=old['disposition'],
                            historical_reason=old['reason'], historical_replay=True, context=None, source=None, records=[])
        staged = clone(self)
        try:
            need(self._observation is not None and event['observation'] == self._observation['ref'], 'safety-observation-current')
            observation = self._observation['envelope']; database = observation['database']
            need(self._governance._observation is not None and
                 self._governance._observation['envelope']['request']['now'] == observation['request']['now'] == self._now,
                 'observation-time-cut')
            need(bind_source(source['envelope'], event['safety'], event['interpretation']) == source['envelope'], 'source-safety-proof-binding')
            need(bind_context(context, source, event['safety'], event['interpretation']) == context, 'context-owner-proof-binding')
            source_result = staged._governance.check_read(source)
            need(source_result.get('fixture_source_consumable') is True and source_result['disposition'] == 'read', 'guarded-source-current')
            subject = q['history'] if q['operation'] == 'conversation.read' else q['memory']
            need(source_result['source'] == subject, 'guarded-source-subject')
            projected = f.project_sources(source['envelope']['database'], subject)
            bp = g.v.c.Database(context['database'], staged._safety._safety._bp_schemas)
            bp.bind(context); ctx = bp.resolve(cq['subject'], 'context', current=True)
            need(ctx['cut'] == projected['cut'], 'source-projection-cut')
            selected = g.v.c.cut(bp, ctx['cut'])
            need(len(selected['sources']) == 1, 'single-source-profile')
            for row in projected['records']:
                need(bp.resolve(row['ref'], current=True) == row['payload'], 'source-projection-bytes')
            native = g.v.Database(source['envelope']['database'], staged._governance._bp.schemas)
            # Include immutable ancestors: matching only projected units would lose provenance.
            for ref in bp.closure(ctx['cut']):
                if ref['kind'] == 'source' and ref not in selected['sources']:
                    need(bp.resolve(ref) == native.resolve(ref), 'source-ancestor-bytes')
            target = bp.resolve(ctx['target'], 'target', current=True)
            need(target['mode'] == 'model_consume', 'context-mode-profile')
            need((ctx['actor'],ctx['lineage'],ctx['purpose']) == (q['actor'],g.lineage(self._scope),q['purpose']), 'context-source-binding')
            owner = staged._safety
            _, _, view, adb, _ = owner._prepare(observation)
            interpretation = owner.resolve(event['interpretation'], 'content-interpretation-safety-decision')
            iq = interpretation['request']; ic = view.current(iq['context'], self._now)
            safety = owner._safety.resolve(event['safety'], 'content-safety-decision')
            sq = safety['request']; sc = view.safety.current(sq['context'], self._now)
            need(interpretation['request']['content_safety'] == event['safety'] and ic['safety_context'] == sq['context'], 'safety-interpretation-chain')
            exact_bp = dict(records=[r for r in context['database']['records'] if r['ref']['kind'] in s.BP01_KINDS],
                            current=[r for r in context['database']['current'] if r['kind'] in s.BP01_KINDS])
            need((sc['bp01_database'],sc['bp01_context'],sc['bp01_actor']) == (exact_bp,cq['subject'],q['actor']), 'safety-context-bytes')
            intent = ic['intent']
            need((intent['mode'],intent['consumer'],intent['destination'],intent['purpose']) ==
                 (i.mode('model_consume'),consumer_ref(q,cq),destination_ref(q,cq),q['purpose']), 'interpretation-context-binding')
            need((sq['scope'],sq['actor'],iq['scope'],iq['actor']) == (self._scope,self._actor,self._scope,self._actor), 'safety-consumer-profile')
            # Unique native oracle heads: adding a conflicting decision cannot hide behind selected refs.
            for ref, (role, issuer) in zip(context['proofs'], g.v.c.roles(cq)):
                matches = [r for r in bp.data['current'] if r['kind'] == 'predicate' and
                    (lambda body: (body['role'],body['issuer'],body['request_digest']) ==
                     (role,issuer,c.digest(cq)))(bp.resolve(r))]
                need(matches == [ref], 'context-predicate-conflict')
            tag = PREFIX + c.digest([identity, 'probe' if probe else 'apply', len(self._history)])
            request = dict(operation='consume-safety', issuer='CT26-Adapter', idempotency=tag, scope=self._scope,
                actor=self._actor, now=self._now, context=sq['context'], decision=event['safety'], source_base=owner._safety._base)
            sdb = i.safety_db(database)
            request['input_cut'] = s.input_cut(sdb, owner._safety._base)
            need((request['issuer'],tag) not in owner._safety._replays, 'safety-consumer-not-fresh')
            sr = owner._safety.apply(dict(database=sdb, request=request, payload_digest=c.digest(request)))
            owner._auth = owner._safety._auth
            need(sr.get('fixture_safety_satisfied') is True, 'content-safety-consumption')
            request = dict(operation='consume-interpretation', issuer='CT27-Adapter', idempotency=tag, scope=self._scope,
                actor=self._actor, now=self._now, context=iq['context'], decision=event['interpretation'], mode=intent['mode'],
                source_base=owner._base, input_cut=i.input_cut(database, owner._base))
            need((request['issuer'],tag) not in owner._replays, 'interpretation-consumer-not-fresh')
            ir = owner.apply(dict(database=database, request=request, payload_digest=c.digest(request)))
            need(ir.get('fixture_interpretation_allowed') is True, 'interpretation-consumption')
            result = g.v.c.validate(context, staged._safety._safety._bp_schemas)
            # All checks above use this one detached snapshot; no callbacks or owner
            # writes can change governance between its fresh query and source release.
            result = dict(result, **NO_GRANTS)
            result.update(disposition='consumable', fixture_context_consumable=True, fixture_source_consumable=True,
                          source=subject, records=[], content_safety_decision=event['safety'],
                          interpretation_decision=event['interpretation'])
            self._safety = staged._safety
        except ERRORS as error:
            result = dict(NO_GRANTS, disposition='unresolved', reason=error.code, context=None, source=None, records=[])
        if not probe: self._replays[identity] = dict(payload=payload, disposition=result['disposition'], reason=result.get('reason'))
        return copy.deepcopy(result)

    def apply(self, event):
        size = bounded_event(event); staged = clone(self)
        result = staged._consume(event) if event['kind'] == 'consume' else staged._external(event)
        if result.get('historical_replay'): return copy.deepcopy(result)
        need(len(self._history) < 64 and self._bytes + size <= 16 * 1024 * 1024, 'history-limit')
        staged._history.append(copy.deepcopy(event)); staged._bytes += size
        self.__dict__ = staged.__dict__
        return copy.deepcopy(result)

    def check_read(self, event):
        bounded_event(event); need(event['kind'] == 'consume', 'source-event')
        return clone(self)._consume(event, probe=True)


def check_source():
    for name, sha in UPSTREAM.items(): launcher.checked(ROOT.parent / name, sha)
    g.check_source(); i.check_source()
    return dict(architecture=launcher.REVISION, source_actions=4, mode='model_consume', max_sources=1,
                full_contract=False, platform_gate=False)


if __name__ == '__main__':
    import argparse, unittest
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_context_guard.py')
    need(suite.countTestCases() > 0, 'fixtures-missing')
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    print(json.dumps(check_source(), sort_keys=True))
