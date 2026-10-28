#!/usr/bin/env python3
"""CT73 finite current formal admission consumer. No installer or live grants."""
import copy
import hashlib
from pathlib import Path
import run as launcher
import pins
import bounds

ROOT = Path(__file__).resolve().parent
from shared import base
import admission as a
p=base.l.p
m, c, need, digest = a.f.m, a.c, a.need, a.digest
Rejection = m.Rejection
ERRORS = tuple(dict.fromkeys((m.Rejection, p.Rejection, *a.ERRORS)))
PROFILE = 'ct73-lifecycle.formal-lifecycle-v1'
m.check_source(); p.check_source()
NO_GRANTS = dict(a.f.NO_GRANTS, code_executed=False, credential_released=False,
                 lease_created=False, capacity_allocated=False)


def inputs():
    from shared import check_source
    check_source()
    files = {}
    for name in ('run.py', 'pins.py', 'shared.py','catalog.json','group.py','bounds.py', 'admission.py', 'dependency.py', 'lifecycle.py'):
        path = ROOT / name
        need(path.is_file() and not any(x.is_symlink() for x in (path, *path.parents)), 'runtime-path')
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(profile=PROFILE, files=files)


def context(role, config, envelope, decision):
    need(role in ('module', 'provider'), 'owner-role')
    return digest([inputs(), role, config, envelope, decision])


def current_input(role, source, outcome, formal_model, decision, consumer_context, now, expires_at=100):
    """Protected source projection factory; this does not authenticate its issuer."""
    need(role in a.f.ADMISSION_ROLES, 'formal-input-role')
    authority = a.f.authority(role)
    body = dict(role=role, authority=authority, issuer=authority['id'], source=source,
                outcome=outcome, decision=decision, context=consumer_context,
                actor=formal_model.config['native']['actor'], scope=formal_model.config['native']['scope'],
                purpose='formal', observed_at=now, expires_at=expires_at)
    return c.record('ct73-lifecycle-current-admission-input', digest([PROFILE, body]), body)


def verdict(values):
    return 'unknown' if 'unknown' in values else 'refuse' if 'refuse' in values else 'permit'


def _observation(config, envelope, reading):
    """Distinct bounded aggregate; never a replacement native domain record."""
    identity = digest([config, envelope, reading])
    body = dict(kind='ct73-lifecycle-lifecycle-observation', id=identity, revision='1', payload=reading)
    return dict(ref=dict(kind=body['kind'], id=identity, revision='1', digest=digest(body)),
                payload=copy.deepcopy(reading))


class _AdmissionGuard:
    """Replace only unavailable admission consumption, before native append."""
    def _append(self, kind, body, q):
        if self._role == 'module' and q['action'] in ('define', 'package'):
            return super()._append(kind, body, q)
        return self._store(c.record(kind, c.digest([PROFILE, inputs(), self._role, self.config_digest,
                                                   kind, q['idempotency']]), body))

    def _integrity(self):
        expected = type(self)(self.config, self._readings, self._history, self.schemas)
        need(m.same(self._view(), expected._view()), 'native-integrity')

    def _guards(self, envelope, required):
        if 'admission' not in required:
            return super()._guards(envelope, required)
        q = envelope['request']; api = m if self._role == 'module' else p
        reading = self._readings.get(api.command_digest(self.config_digest, q))
        need(reading is not None, 'current-reading-required')
        admission = [row for row in envelope['guards'] if row['payload']['role'] == 'admission']
        need(len(admission) <= 1, 'admission-guard-duplicate')
        other = dict(envelope, guards=[row for row in envelope['guards'] if row['payload']['role'] != 'admission'])
        result, guards = super()._guards(other, [r for r in required if r != 'admission'])
        current = 'unknown'
        if admission:
            row = admission[0]; g = row['payload']; self.schemas.check(g, 'guard')
            auth = api.authority('admission', 'formal'); head = self._guard_heads.get('admission')
            need(g['authority'] == auth and g['issuer'] == auth['id'], 'admission-authority')
            need(g['config_digest'] == self.config_digest and g['command_digest'] == api.command_digest(self.config_digest, q)
                 and g['purpose'] == 'formal', 'admission-command')
            prefix = 'ct39' if self._role == 'module' else 'ct40'
            need(row['ref']['kind'] == ('module-input' if self._role == 'module' else 'provider-input')
                 and row['ref']['id'] == c.digest([prefix + '.input', self.config_digest, 'admission'])
                 and g['previous'] == head and int(row['ref']['revision']) == (int(head['revision']) + 1 if head else 1), 'admission-guard-head')
            fact = reading['admission']
            need(g['source']['kind'] == 'formal-admission' and g['observed_at'] < g['expires_at'], 'admission-source-kind-validity')
            if fact is not None:
                need(g['source'] == fact['ref'], 'actual-admission-identity')
                immutable = {'admitted': 'permit', 'denied': 'refuse', 'unresolved': 'unknown'}[fact['payload']['outcome']]
                need(g['outcome'] == immutable, 'admission-fact-outcome')
                current = reading['status'] if g['observed_at'] <= self._now < g['expires_at'] else 'unknown'
                self._sources['admission'] = copy.deepcopy(g['source'])
                self._source_outcomes[c.key(g['source'])] = immutable
            # Without an actual owner this is a protected claim only. Retaining
            # its row/head cannot establish an admission source or a permit.
            self._store(row); self._guard_heads['admission'] = row['ref']
            guards['admission'] = row
        combined = verdict([{'allowed': 'permit', 'denied': 'refuse', 'unresolved': 'unknown'}[result], current])
        return {'permit': 'allowed', 'refuse': 'denied', 'unknown': 'unresolved'}[combined], guards


class _Module(_AdmissionGuard, m.Model):
    _role = 'module'
    def __init__(self, config, readings=None, history=(), schemas=None):
        self._readings = copy.deepcopy(readings or {})
        super().__init__(config, history, schemas)


class _Provider(_AdmissionGuard, p.Model):
    _role = 'provider'
    def __init__(self, config, readings=None, history=(), schemas=None):
        self._readings = copy.deepcopy(readings or {})
        super().__init__(config, history, schemas)

    def _module_checked(self, envelope, body):
        need(body['deployment']['kind'] == 'package', 'package-only-profile')
        reading = self._readings.get(p.command_digest(self.config_digest, envelope['request']))
        need(reading is not None, 'module-reading-required')
        return reading['module_status'] == 'permit'


class Model:
    def __init__(self, role, native_config, seed=(), history=()):
        need(role in ('module', 'provider') and type(native_config) is dict and native_config.get('purpose') == 'formal', 'formal-owner-profile')
        need(type(seed) in (list, tuple) and len(seed) <= 8 and (role == 'module' or not seed), 'registration-seed')
        need(all(e['request']['action'] in ('define', 'package') for e in seed), 'registration-only-seed')
        self.config = dict(role=role, native=copy.deepcopy(native_config), seed=copy.deepcopy(list(seed)), inputs=inputs())
        self._owner = (_Module if role == 'module' else _Provider)(native_config, history=seed)
        self._events = []; self._latest = None; self._observations = {}; self._applications = {}
        self._seen = {}; self._source_heads = {}; self._source_outcomes = {}; self._invalid = []
        self._now = 0; self._admission = None;self._closed=False
        need(type(history) in (list, tuple) and len(history) <= 32, 'event-limit')
        for event in history:
            count = len(self._events); self._push(event); need(len(self._events) == count + 1, 'duplicate-history')
        digest([self.config, self._events])

    def _view(self):
        return dict(config=self.config, owner=self._owner._view(), events=self._events, latest=self._latest,
                    observations=self._observations, applications=self._applications, seen=self._seen,
                    source_heads=self._source_heads, source_outcomes=self._source_outcomes,
                    invalid=self._invalid, now=self._now, admission=self._admission, closed=self._closed)

    def _integrity(self):
        cls = _Module if self.config['role'] == 'module' else _Provider
        need(type(self._owner) is cls, 'native-owner-type')
        other = Model(self.config['role'], self.config['native'], self.config['seed'], self._events)
        need(m.same(self._view(), other._view()), 'owned-state-integrity')

    def _envelope(self, envelope, historical=False):
        need(not self._closed or historical,'owner-closed')
        self._owner.schemas.check(envelope, 'envelope'); q = envelope['request']
        api = m if self.config['role'] == 'module' else p
        self._owner.schemas.check(q['data'], m.DATA[q['action']] if api is m else q['action'])
        need(q['purpose'] == 'formal' and (historical or q['now'] >= self._now), 'formal-time')
        need(all(m.same(q[k], self.config['native'][k]) for k in ('actor', 'scope', 'environment', 'purpose', 'policy', 'clock', 'epoch')), 'consumer-context')
        if self.config['role'] == 'module':
            need(q['action'] not in ('define', 'package'), 'registration-frozen')
            if q['action'] == 'begin': need(q['data']['operation'] in ('install', 'uninstall'), 'single-package-lifecycle')
        return q

    def _bound(self, envelope):
        q = envelope['request']; owner = self._owner
        if self.config['role'] == 'module':
            if q['action'] == 'begin': return q['data']['target']
            if q['action'] in ('finish', 'reconcile'):
                return owner._resolve(q['data']['intent'], 'module-intent')['binding']['target']
            return owner._resolve(q['data']['installation'], 'module-installation')['binding']
        if q['action'] == 'configure': owner._configuration_body(q['data']['configuration'])
        body = owner._target(q); d = body['deployment']
        need(d['kind'] == 'package', 'package-only-profile')
        return dict(package=d['package'], contract=d['contract'], configuration=d['module_configuration'])

    def _formal_read(self, envelope, bundle):
        q = self._envelope(envelope)
        result = dict(status='unknown', admission=None, subject=None, registration=None, cuts={}, inputs=[], bp05=None,
                      module_status='unknown', module_cut=None, original_inputs=[], formal_config_digest=None, issues=[])
        if bundle is None:
            result['admission'] = copy.deepcopy(self._admission)
            result['issues'].append('formal-source-missing'); return result
        need(type(bundle) is dict and set(bundle) == {'model', 'decision', 'inputs', 'freeze', 'module'}, 'formal-bundle')
        owner = bundle['model']; need(type(owner) is a.Model, 'formal-owner-type'); owner._integrity()
        before = copy.deepcopy(owner._view())
        ref = bundle['decision']
        owner._owner.schemas.check(ref, 'ref')
        fact = c.record('formal-admission', ref['id'], copy.deepcopy(owner._owner._resolve(ref, 'formal-admission')), ref['revision'])
        need(fact['ref'] == ref, 'actual-admission-record')
        need(fact['payload']['issuer'] == a.f.OWNER and fact['payload']['purpose'] == 'formal', 'formal-decision-owner')
        subject = copy.deepcopy(owner._owner._resolve(fact['payload']['subject'], 'formal-admission-subject'))
        matches = [x['event']['envelope'] for x in owner._applications.values() if x['result']['decision'] == bundle['decision']]
        need(len(matches) == 1, 'actual-admission-application')
        original = copy.deepcopy(matches[0]); registration = original['module']
        need(registration is not None and fact['payload']['proof_cut'] == a.f.proof_cut(registration), 'admission-registration')
        effective = owner._owner._proofs[a.f.command_digest(owner._owner.config_digest, original['request'])]
        need(fact['payload']['bp05'] == a.proof_binding(effective), 'admission-proof-binding')
        need(subject['profiles'] == [] and owner.config['native']['scope'] == self.config['native']['scope']
             and owner.config['native']['actor'] == self.config['native']['actor'], 'formal-scope-profile')
        bound = self._bound(envelope)
        need(bound['package'] == subject['package'] and bound['contract'] == subject['contract'], 'formal-package-contract')
        for key in ('actor', 'scope', 'environment', 'purpose', 'clock', 'epoch', 'test_context', 'lineage', 'capability'):
            need(m.same(self.config['native'][key], registration['config'][key]), 'formal-registration-context')
        if self.config['role'] == 'module':
            need(m.same(self.config['native'], registration['config']) and m.same(self.config['seed'], registration['history']), 'exact-module-registration')
        read_envelope = copy.deepcopy(original); read_envelope['request']['now'] = q['now']
        proof = owner._read(read_envelope, bundle['freeze'], bundle['module'])
        cut = dict(config=digest(owner.config), journal=[digest(x) for x in owner._events])
        cuts = copy.deepcopy(owner._seen)
        for name, current in proof['cuts'].items():
            known = cuts.get(name)
            need(known is None or known['config'] == current['config']
                 and len(current['journal']) >= len(known['journal'])
                 and current['journal'][:len(known['journal'])] == known['journal'], 'formal-known-owner-rollback')
            cuts[name] = current
        cuts['formal'] = cut
        status = 'unknown'
        if owner._owner._admission == bundle['decision'] and q['now'] < subject['expires_at']:
            status = {'admitted': 'permit', 'denied': 'refuse', 'unresolved': 'unknown'}[fact['payload']['outcome']]
        if owner._pair(proof) in owner._invalid: status = 'unknown'
        if not m.same(proof['evidence_group'],effective['evidence_group']):
            status='unknown';result['issues'].append('evidence-group-changed')
        result.update(admission=fact, subject=subject, registration=copy.deepcopy(registration), cuts=cuts,
                      inputs=copy.deepcopy(bundle['inputs']), original_inputs=copy.deepcopy(original['guards']),
                      formal_config_digest=owner._owner.config_digest, bp05=proof,
                      status=verdict([status, proof['freeze_status'], proof['module_status']]))
        need(m.same(before, owner._view()), 'formal-reader-race')
        return result

    def _module_read(self, envelope, live, reading):
        if self.config['role'] != 'provider':
            need(live is None, 'unexpected-module-reader'); return
        q = envelope['request']; body = self._owner._target(q)
        if q['action'] in ('deactivate', 'drain', 'stop'):
            need(envelope['module'] is None and live is None, 'cleanup-module-proof'); return
        if live is None:
            need(envelope['module'] is None, 'missing-live-module'); return
        need(type(live) is Model and live.config['role'] == 'module', 'module-owner-type')
        live._integrity(); need(not live._closed, 'module-owner-closed'); proof = live._proof()
        need(m.same(envelope['module'], proof), 'exact-module-proof')
        cfg = live.config['native']
        need(all(m.same(cfg[k], self.config['native'][k]) for k in ('actor', 'scope', 'environment', 'purpose', 'clock', 'epoch', 'test_context', 'lineage')), 'module-provider-context')
        native = live._owner; history = native._history
        need(history and history[-1]['request']['action'] == 'consume' and native._now == q['now'], 'fresh-module-consume')
        need(live._events and live._events[-1]['kind'] == 'application'
             and live._events[-1]['receipt'] == live._latest, 'fresh-module-consume')
        receipt = proof['receipt']; decision = native._resolve(receipt['decision'])
        reading['cuts']['module-lifecycle'] = dict(config=digest(live.config), journal=[digest(x) for x in live._events])
        reading['module_cut'] = copy.deepcopy(proof)
        installed = native._installed_body()
        if decision['outcome'] != 'usable' or native._enabled is None or native._pending is not None or installed is None: return
        if digest(installed['admission']) in live._invalid: return
        bound = self._bound(envelope)
        need(installed['binding'] == bound and reading['admission'] is not None
             and installed['admission'] == decision['admission'] == reading['admission']['ref'], 'same-module-admission')
        package = native._resolve(bound['package'], 'module-package')
        definition = native._resolve(package['definition'], 'module-definition')
        need(all(surface in definition['surfaces'] for surface in body['profiles']), 'same-internal-module-surface')
        reading['module_status'] = 'permit'

    def _knowledge(self, reading, envelope):
        need(type(reading) is dict and set(reading) == {'status', 'admission', 'subject', 'registration', 'cuts', 'inputs', 'bp05',
             'module_status', 'module_cut', 'original_inputs', 'formal_config_digest', 'issues'}, 'reading-shape')
        need(reading['status'] in ('permit', 'refuse', 'unknown') and reading['module_status'] in ('permit', 'refuse', 'unknown')
             and type(reading['cuts']) is dict and len(reading['cuts']) <= 64, 'reading-status-cuts')
        for name, cut in reading['cuts'].items():
            need(type(cut) is dict and set(cut) == {'config', 'journal'}, 'owner-cut')
            prior = self._seen.get(name)
            if prior is not None:
                need(prior['config'] == cut['config'] and len(cut['journal']) >= len(prior['journal'])
                     and cut['journal'][:len(prior['journal'])] == prior['journal'], 'owner-history-rollback')
            self._seen[name] = copy.deepcopy(cut)
        fact = reading['admission']
        if fact is None:
            need(not reading['inputs'], 'inputs-without-owner'); return 'unknown'
        need(fact == c.record('formal-admission', fact['ref']['id'], fact['payload'], fact['ref']['revision']), 'admission-record')
        ctx = context(self.config['role'], self.config['native'], envelope, fact['ref'])
        need(type(reading['inputs']) is list and len(reading['inputs']) <= len(a.f.ADMISSION_ROLES), 'formal-input-limit')
        by_role = {}
        for row in reading['inputs']:
            self._owner.schemas.check(row, 'record'); g = row['payload']; role = g.get('role')
            need(set(g) == {'role', 'authority', 'issuer', 'source', 'outcome', 'decision', 'context', 'actor', 'scope', 'purpose', 'observed_at', 'expires_at'}
                 and role in a.f.ADMISSION_ROLES and role not in by_role, 'current-input-shape')
            need(row == c.record('ct73-lifecycle-current-admission-input', digest([PROFILE, g]), g), 'current-input-record')
            need(g['authority'] == a.f.authority(role) and g['issuer'] == g['authority']['id'] and g['decision'] == fact['ref']
                 and g['context'] == ctx and g['actor'] == self.config['native']['actor']
                 and g['scope'] == self.config['native']['scope'] and g['purpose'] == 'formal', 'current-input-binding')
            source = g['source']; self._owner.schemas.check(source, 'ref')
            # The original actual formal command identifies the protected source
            # namespace. No native lifecycle fixture admission alias is accepted.
            original = reading['original_inputs']
            need(a.f.ordered([x['ref'] for x in original]) == fact['payload']['inputs'], 'original-input-cut')
            for first_row in original:
                r = first_row['ref']
                need(first_row == c.record(r['kind'], r['id'], first_row['payload'], r['revision']), 'original-input-record')
            originals = [x['payload'] for x in original if x['payload']['role'] == role]
            need(len(originals) == 1, 'original-input-role')
            first = originals[0]['source']
            need(first['kind'] == 'formal-' + role + '-input'
                 and first['id'] == c.digest(['ct45.source', reading['formal_config_digest'], role])
                 and originals[0]['authority'] == a.f.authority(role)
                 and originals[0]['config_digest'] == reading['formal_config_digest']
                 and originals[0]['command_digest'] == fact['payload']['request_digest'], 'original-source-namespace')
            need(source['kind'] == first['kind'] and source['id'] == first['id']
                 and int(source['revision']) >= int(first['revision']), 'formal-source-identity')
            if source['revision'] == first['revision']:
                need(source == first and g['outcome'] == originals[0]['outcome'], 'original-source-equivocation')
            key = digest([role, source['kind'], source['id'], source['revision']])
            previous = self._source_heads.get(role); known = self._source_outcomes.get(key)
            need(known is None or known == [source['digest'], g['outcome']], 'formal-source-equivocation')
            need(previous is None or int(source['revision']) >= int(previous['revision']), 'formal-source-rollback')
            need(g['outcome'] in ('permit', 'refuse', 'unknown') and type(g['observed_at']) is int and type(g['expires_at']) is int
                 and 0 <= g['observed_at'] < g['expires_at'], 'formal-input-validity')
            self._source_heads[role] = copy.deepcopy(source); self._source_outcomes[key] = [source['digest'], g['outcome']]
            # Fresh inspection cannot rebind an immutable formal decision to a
            # different source revision. Retain the new fact/high-water above,
            # but require its formal owner to issue a decision binding that ref.
            by_role[role] = g['outcome'] if source == first and g['observed_at'] <= envelope['request']['now'] < g['expires_at'] else 'unknown'
        current = verdict([reading['status'], *(by_role.get(role, 'unknown') for role in a.f.ADMISSION_ROLES)])
        ref = digest(fact['ref'])
        if current != 'permit' and ref not in self._invalid: self._invalid.append(ref)
        elif current == 'permit' and ref in self._invalid: current = 'unknown'
        return current

    def _read(self, envelope, formal, module):
        before = copy.deepcopy(self._view())
        reading = self._formal_read(envelope, formal)
        self._module_read(envelope, module, reading)
        staged = copy.deepcopy(self)
        reading['status'] = staged._knowledge(reading, envelope)
        need(m.same(before, self._view()), 'reader-owner-race')
        return reading

    def _push(self, event):
        if type(event) is dict and event.get('kind')=='closed':
            need(set(event)=={'kind','now','reason'} and event['reason'] in ('capacity','current-proof'),'closure-shape')
            need(not self._closed and type(event['now']) is int and self._now<=event['now']<=9007199254740991,'closure-order')
            need(len(self._events)<32 and bounds.within([self.config,self._events,event],True),'closure-budget')
            self._closed=True;self._latest=None;self._now=event['now'];self._events.append(copy.deepcopy(event))
            return dict(status='closed',**NO_GRANTS)
        need(not self._closed,'owner-closed')
        need(type(event) is dict and event.get('kind') in ('observation', 'application'), 'event-shape')
        digest(event)
        envelope = event['envelope']
        historical = event['kind'] == 'application' and envelope['request']['idempotency'] in self._applications
        q = self._envelope(envelope, historical=historical)
        if event['kind'] == 'observation':
            need(set(event) == {'kind', 'envelope', 'reading'}, 'observation-event')
            row = event['reading']; reading = row['payload']
            need(row == _observation(self.config, envelope, reading), 'observation-record')
            old = self._observations.get(c.key(row['ref']))
            # Validate prefix knowledge even for a duplicate old observation.
            status = self._knowledge(reading, envelope)
            if old is not None and row['ref'] == self._latest: return copy.deepcopy(row)
            self._observations[c.key(row['ref'])] = copy.deepcopy(row); self._latest = row['ref']
            self._admission = copy.deepcopy(reading['admission'])
            output = copy.deepcopy(row)
        else:
            need(set(event) == {'kind', 'envelope', 'receipt'}, 'application-event')
            old = self._applications.get(q['idempotency'])
            if old is not None:
                need(old['event'] == event, 'idempotency-conflict')
                return dict(copy.deepcopy(old['result']), historical_replay=True)
            need(event['receipt'] == self._latest, 'latest-observation')
            row = self._observations.get(c.key(event['receipt'])); need(row is not None, 'owned-observation')
            need(row == _observation(self.config, envelope, row['payload']), 'observation-command')
            reading = copy.deepcopy(row['payload']); reading['status'] = self._knowledge(reading, envelope)
            api = m if self.config['role'] == 'module' else p
            self._owner._readings[api.command_digest(self._owner.config_digest, q)] = reading
            # _push runs only on a new reconstruction or an isolated staged
            # wrapper. The outer transaction validates the complete wrapper
            # before/after execution and owns fault handling/publication.
            # Reuse every native reducer check without rebuilding its prefix
            # again for each command inside that same reconstruction.
            output = self._owner._execute(envelope)
            output.update(NO_GRANTS); output['historical_replay'] = False
            self._applications[q['idempotency']] = dict(event=copy.deepcopy(event), result=copy.deepcopy(output))
        need(len(self._events) < 31 and bounds.within([self.config,self._events,event]), 'event-limit')
        self._events.append(copy.deepcopy(event)); self._now = q['now']
        return copy.deepcopy(output)

    def _close(self,now,error):
        if self._closed:return
        staged=copy.deepcopy(self);staged._push(dict(kind='closed',now=max(now,self._now),reason='capacity' if getattr(error,'code',None) in bounds.CAPACITY else 'current-proof'));self.__dict__=staged.__dict__
    def observe(self,envelope,*,formal=None,module=None):
        self._integrity();q=self._envelope(envelope)
        try:
            reading=self._read(envelope,formal,module);row=_observation(self.config,envelope,reading)
            staged=copy.deepcopy(self);output=staged._push(dict(kind='observation',envelope=copy.deepcopy(envelope),reading=row));staged._integrity()
        except Exception as error:self._close(q['now'],error);raise
        self.__dict__=staged.__dict__;return output
    def apply(self,envelope,receipt,*,formal=None,module=None,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        self._owner.schemas.check(envelope,'envelope')
        event=dict(kind='application',envelope=copy.deepcopy(envelope),receipt=copy.deepcopy(receipt))
        old=self._applications.get(envelope['request']['idempotency'])
        if old is not None:
            need(old['event']==event,'idempotency-conflict');return dict(copy.deepcopy(old['result']),historical_replay=True)
        q=self._envelope(envelope)
        try:reading=self._read(envelope,formal,module);row=_observation(self.config,envelope,reading)
        except Exception as error:self._close(q['now'],error);raise
        if row['ref']!=receipt or receipt!=self._latest:
            self.observe(envelope,formal=formal,module=module);need(False,'new-observation-required')
        before=copy.deepcopy(self._view());staged=copy.deepcopy(self)
        try:output=staged._push(event);staged._integrity()
        except Exception as error:
            if not isinstance(error,ERRORS) or error.code in bounds.CAPACITY:self._close(q['now'],error)
            raise
        need(m.same(before,self._view()),'lifecycle-owner-race')
        if fail_at=='before_commit':raise m.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise m.SimulatedCrash(True)
        return output

    def _proof(self):
        owner = self._owner; history = owner._history
        receipt = owner._replays[history[-1]['request']['idempotency']]['result'] if history else None
        return dict(config=copy.deepcopy(self.config['native']), history=copy.deepcopy(history), receipt=copy.deepcopy(receipt))

    def proof(self):
        self._integrity();need(not self._closed,'owner-closed'); need(self.config['role'] == 'module', 'module-proof-only'); return self._proof()
    def native(self): self._integrity(); return copy.deepcopy(self._owner)
    def history(self): self._integrity(); return copy.deepcopy(self._events)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self, ref): self._integrity(); return copy.deepcopy(self._owner._resolve(ref))
    def status(self):
        self._integrity(); result = self._owner.status(); result.update(NO_GRANTS);result['closed']=self._closed; return result


if __name__ == '__main__':
    import sys, unittest
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_consumption.py')
    need(suite.countTestCases() > 0, 'fixtures-missing')
    result = unittest.TextTestRunner(verbosity=2, failfast=True).run(suite)
    sys.exit(not result.wasSuccessful())
