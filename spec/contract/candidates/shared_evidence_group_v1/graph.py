"""CT73 two-member/one-Module-dependency formal set consumer, no live grants."""
import copy
import hashlib
from pathlib import Path
import run as launcher
import pins
from shared import base
import admission as a
import lifecycle as l
import dependency
import bounds
import group
ROOT=Path(__file__).resolve().parent
f,m,p,c,need,digest=l.a.f,l.m,l.p,l.c,l.need,l.digest
Rejection,ERRORS=l.Rejection,l.ERRORS
PROFILE='ct73.formal-activation-graph-v1'
NO_GRANTS=dict(l.NO_GRANTS,fixture_current=False,historical_replay=False)
_TEMPLATE_CACHE_ENABLED=True
_TEMPLATES=[]
_TEMPLATE_LIMIT=8
_TEMPLATE_BYTES=16*1024*1024
_admitted_schema_context=base._admitted_schema_context


def _construction_inputs():
    for name, sha in pins.UPSTREAM.items():
        launcher.checked(ROOT.parent / name, sha)
    for name, sha in m.CAP_PINS.items():
        launcher.checked(m.cap.ROOT / name, sha)
    lineage_root = c.reuse.ROOT / 'schemas'
    need(not any(path.is_symlink() for path in (lineage_root, *lineage_root.parents))
         and lineage_root.is_dir(), 'construction-lineage-path')
    need({path.name for path in lineage_root.iterdir()} ==
         {name + '.schema.json' for name in c.reuse.IDS}, 'construction-lineage-closure')
    for name, sha in m.cap.LINEAGE_PINS.items():
        launcher.checked(lineage_root / (name + '.schema.json'), sha)
    return [inputs(), l.inputs(), l.a.inputs(), f.contract_inputs(),
            m.contract_inputs(), p.contract_inputs()]

def _constructed(family, arguments, factory):
    """Reuse only a successful exact constructor; replay/current reads stay live."""
    if not _TEMPLATE_CACHE_ENABLED:
        return factory()
    binding = _construction_inputs()
    schema_context = _admitted_schema_context()
    if schema_context is None:
        return factory()
    constructor = f.Model if family == 'ct45-empty' else l.Model
    native_type = f.Model if family == 'ct45-empty' else l._Module
    for index, entry in enumerate(_TEMPLATES):
        if (entry['family'] == family and entry['constructor'] is constructor
                and entry['native_type'] is native_type and m.same(entry['binding'], binding)
                and m.same(entry['schema_context'], schema_context)
                and m.same(entry['arguments'], arguments)):
            _TEMPLATES.append(_TEMPLATES.pop(index))
            return copy.deepcopy(entry['value'])
    value = factory()  # No failed/partial construction is retained.
    need(type(value) is constructor and
         (family == 'ct45-empty' or type(value._owner) is native_type), 'construction-type')
    schema = value.schemas if family == 'ct45-empty' else value._owner.schemas
    size = len(repr((arguments, value._view(), schema.validator.schema)).encode('utf-8'))
    if size <= _TEMPLATE_BYTES:
        while _TEMPLATES and (len(_TEMPLATES) >= _TEMPLATE_LIMIT
                or sum(x['size'] for x in _TEMPLATES) + size > _TEMPLATE_BYTES):
            _TEMPLATES.pop(0)
        _TEMPLATES.append(dict(family=family, constructor=constructor, native_type=native_type,
                               binding=copy.deepcopy(binding),
                               schema_context=schema_context,
                               arguments=copy.deepcopy(arguments),
                               value=copy.deepcopy(value), size=size))
    return value

def _module_replay(config, seed=(), history=()):
    args = dict(role='module', config=config, seed=list(seed), history=list(history))
    return _constructed('ct68-module', args,
                        lambda: l.Model('module', config, seed, history))

def inputs():
    from shared import check_source
    check_source()
    files = {}
    for name in ('run.py','pins.py','shared.py','catalog.json','group.py','bounds.py','admission.py','dependency.py','lifecycle.py','graph.py'):
        path = ROOT / name
        need(path.is_file() and not any(x.is_symlink() for x in (path, *path.parents)), 'runtime-path')
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(profile=PROFILE, files=files)

def owner_id(label): return 'ct73:' + digest(inputs())[7:] + ':' + label

def environment(source):
    """Encoding alias retaining the exact lifecycle environment; no new authority."""
    return c.record('environment-revision', 'ct73:' + digest(source), dict(profile=PROFILE, lifecycle_environment=source))['ref']

def context(config, envelope): return digest([inputs(), config, envelope])

def formal_probe(module, now):
    need(type(module) is l.Model and module.config['role'] == 'module', 'module-owner-type')
    module._integrity()
    commands = [x for x in module._owner._history if x['request']['action'] == 'consume']
    need(commands, 'module-consume-required')
    result = copy.deepcopy(commands[-1]); result['request']['now'] = now
    return result

def inspection(owner, role, source, outcome, config, envelope, now, expires_at=100):
    """Explicit protected source inspection, not an issuer authentication API."""
    owner_role = owner.config['role']; api = m if owner_role == 'module' else p
    need(role in api.ROLE_OWNER and role not in ('admission', 'module'), 'inspection-role')
    auth = api.authority(role, 'formal')
    body = dict(owner_role=owner_role, owner_config=digest(owner.config), role=role,
                authority=auth, issuer=auth['id'], source=source, outcome=outcome,
                actor=config['actor'], scope=config['scope'], purpose='formal',
                context=context(config, envelope), observed_at=now, expires_at=expires_at)
    return c.record('ct73-lifecycle-inspection', digest([PROFILE, body]), body)

def _record(owner, ref, kind):
    body = copy.deepcopy(owner._resolve(ref, kind))
    row = c.record(kind, ref['id'], body, ref['revision'])
    need(row['ref'] == ref, 'actual-record-digest')
    return row

def _chain(module, provider, member=None):
    """Derive projections from authentic owner records and their original joins."""
    need(type(module) is l.Model and module.config['role'] == 'module'
         and type(provider) is l.Model and provider.config['role'] == 'provider', 'lifecycle-owner-type')
    module._integrity(); provider._integrity()
    mn, pn = module._owner, provider._owner
    mc, pc = module.config['native'], provider.config['native']
    need(all(m.same(mc[k], pc[k]) for k in ('actor', 'scope', 'environment', 'purpose', 'clock', 'epoch', 'test_context', 'lineage', 'capability')), 'lifecycle-context')
    if member is None:
        need(mn._installed is not None and mn._enabled is not None and pn._reservation is not None
             and pn._configuration_head is not None, 'member-chain-unavailable')
        installs = [x['result']['decision'] for x in mn._replays.values()
                    if mn._resolve(x['result']['decision']).get('installation') == mn._installed
                    and mn._resolve(x['result']['decision'])['outcome'] == 'installed']
        need(len(installs) == 1, 'installation-decision-unique')
        refs = dict(installation=installs[0], enabling=mn._enabled,
                    configuration=pn._configuration_head, activation=pn._reservation)
    else:
        refs = {name: member[name]['ref'] for name in ('installation', 'enabling', 'configuration', 'activation')}
    kinds = dict(installation='module-decision', enabling='module-decision',
                 configuration='provider-configuration-decision', activation='provider-activation-decision')
    records = {name: _record(mn if name in ('installation', 'enabling') else pn, ref, kinds[name]) for name, ref in refs.items()}
    inst, ena, cfg, act = (records[x]['payload'] for x in ('installation', 'enabling', 'configuration', 'activation'))
    need(inst['action'] == 'finish' and inst['outcome'] == 'installed'
         and ena['action'] == 'enable' and ena['outcome'] == 'enabled'
         and cfg['action'] == 'configure' and cfg['outcome'] == 'active'
         and act['action'] == 'activate' and act['outcome'] == 'active', 'positive-formal-chain')
    installation = _record(mn, inst['installation'], 'module-installation')
    ib = installation['payload']; bound = ib['binding']; admission = ib['admission']
    need(ena['installation'] == installation['ref'] and ena['admission'] == cfg['admission'] == act['admission'] == admission, 'same-formal-admission')
    need(act['configuration_decision'] == records['configuration']['ref'] and act['configuration'] == cfg['configuration'], 'actual-configuration-predecessor')
    configuration = _record(pn, cfg['configuration'], 'provider-configuration')
    cb = configuration['payload']; deployment = cb['deployment']
    need(deployment == dict(kind='package', package=bound['package'], contract=bound['contract'], module_configuration=bound['configuration'])
         and act['binding'] == cb['binding'], 'actual-package-binding')
    package = _record(mn, bound['package'], 'module-package')
    definition = _record(mn, package['payload']['definition'], 'module-definition')
    parsed=dependency.read_package(dict(config=mc,history=module.config['seed']),bound['package'])
    need(len(definition['payload']['surfaces']) == 1 and cb['profiles'] == definition['payload']['surfaces'], 'exact-internal-surface')
    # A configure/activate proof must refer to a prefix of THIS actual Module,
    # with the same installation/enabling; equal package names are insufficient.
    for name in ('configuration', 'activation'):
        candidates = [x for x in provider._applications.values() if x['result']['decision'] == records[name]['ref']]
        need(len(candidates) == 1, 'actual-provider-application')
        command = candidates[0]['event']['envelope']['request']
        reading = pn._readings[p.command_digest(pn.config_digest, command)]
        cut = reading['cuts']['module-lifecycle']
        need(cut['config'] == digest(module.config) and len(module._events) >= len(cut['journal'])
             and [digest(x) for x in module._events[:len(cut['journal'])]] == cut['journal'], 'member-module-prefix')
        historical = _module_replay(mc, module.config['seed'], module._events[:len(cut['journal'])])
        need(historical._owner._installed == installation['ref'] and historical._owner._enabled == records['enabling']['ref']
             and historical._proof() == reading['module_cut'], 'member-module-predecessor')
    env = environment(mc['environment'])
    projected = {}
    for name in ('installation', 'enabling', 'configuration', 'activation'):
        source = records[name]['payload']
        need(source['issuer'] == (m.OWNER if name in ('installation', 'enabling') else p.OWNER)
             and source['purpose'] == 'formal' and source['scope'] == mc['scope']
             and source['environment'] == mc['environment'], 'chain-owner-context')
        projected[name] = dict(ref=records[name]['ref'], issuer=source['issuer'], purpose='formal',
                               admission=admission, package=bound['package'], environment=env,
                               scope=copy.deepcopy(mc['scope']), installation=installation['ref'], action=source['action'])
        if name in ('configuration', 'activation'):
            projected[name].update(enabling=records['enabling']['ref'], configuration=configuration['ref'], binding=cb['binding'])
        if name == 'activation': projected[name].update(configuration_decision=records['configuration']['ref'], instance=act['instance'])
    result = dict(instance=act['instance'], package=bound['package'], admission=admission, dependencies=m.ordered([b['target_package'] for b in parsed['bindings']['bindings']]), **projected)
    current = mn._installed == installation['ref'] and mn._enabled == records['enabling']['ref'] and mn._pending is None
    current = current and pn._configuration == configuration['ref'] and pn._configuration_head == records['configuration']['ref']
    current = current and pn._activation == pn._reservation == records['activation']['ref'] and pn._configured and pn._use_enabled
    for owner in (module, provider):
        current = current and bool(owner._events) and owner._events[-1]['kind'] == 'application' and owner._events[-1]['receipt'] == owner._latest
        current = current and digest(admission) not in owner._invalid
    return result, dict(records=records, installation=installation, configuration=configuration,
                        package=package, definition=definition, lifecycle_environment=mc['environment']), bool(current)

def member_projection(module, provider): return copy.deepcopy(_chain(module, provider)[0])

class _Owner(f.Model):
    def __init__(self, config, readings=None, history=(), schemas=None):
        self._readings = copy.deepcopy(readings or {}); self._set_revision = None
        if schemas is not None:
            super().__init__(config, history, schemas)
            return
        base = _constructed('ct45-empty', config, lambda: f.Model(config))
        self.__dict__.update(base.__dict__)
        need(type(history) in (list, tuple) and len(history) <= 16, 'history-limit')
        for event in history:
            before = len(self._history)
            self._execute(event)
            need(len(self._history) == before + 1, 'duplicate-history-command')
    def _integrity(self):
        expected = _Owner(self.config, self._readings, self._history, self.schemas)
        need(m.same(self._view(), expected._view()), 'native-owner-integrity')
    def _append(self, kind, body, q):
        return self._store(c.record(kind, digest([PROFILE, inputs(), self.config_digest, kind, q['idempotency']]), body))
    def _decision(self, kind, q, **extra):
        need(kind == 'formal-activation-set-observation', 'set-only-profile')
        reading = self._readings[f.command_digest(self.config_digest, q)]
        verdicts = copy.deepcopy(extra['verdicts'])
        verdicts['freeze_contract'] = reading['formal_status']
        verdicts['formal_chain_verification'] = reading['status']
        state = l.verdict(verdicts.values()); formal_set = None
        if state == 'permit' and q['action'] == 'consume' and self._set_revision is not None:
            issued = self._resolve(self._set_revision)
            if issued['proposal'] != self._proposal or issued['proposal'] != q['data']['proposal']:
                state = 'unknown'; verdicts['issued_proposal'] = 'unknown'
            elif issued['lifecycle_inputs'] != reading['source_cut']:
                state = 'unknown'; verdicts['issued_input_versions'] = 'unknown'
        if state == 'permit':
            if q['action'] == 'assemble':
                body = copy.deepcopy(self._resolve(self._proposal, 'formal-activation-set-proposal'))
                body.update(issuer=f.OWNER, purpose='formal', proposal=self._proposal,
                            lifecycle_inputs=copy.deepcopy(reading['source_cut']), admissions=m.ordered([x['reading']['formal']['admission']['ref'] for x in reading['members']]))
                self._set_revision = self._store(c.record('formal-activation-set', self.config['owner_id'], body, self._proposal['revision']))
            formal_set = self._set_revision
            if formal_set is None: state = 'unknown'
        extra.update(verdicts=verdicts, reasons=sorted(k for k, v in verdicts.items() if v != 'permit'), formal_set=formal_set)
        return self._append(kind, dict(issuer=f.OWNER, actor=q['actor'], scope=q['scope'], purpose='formal',
            action=q['action'], request_digest=f.command_digest(self.config_digest, q), inputs=copy.deepcopy(self._input_cut),
            proof_cut=q['proof_cut'], outcome={'permit':'current', 'refuse':'denied', 'unknown':'unresolved'}[state], **extra), q)

class _MemberState:
    def __init__(self,parent,saved=None):
        self.config=parent.config;self._owner=parent._owner;self._now=parent._now
        saved={} if saved is None else saved
        self._seen=copy.deepcopy(saved.get('_seen',{}))
        self._heads=copy.deepcopy(saved.get('_heads',{}))
        self._outcomes=copy.deepcopy(saved.get('_outcomes',{}))
        self._subjects=copy.deepcopy(saved.get('_subjects',{}))
        self._proposal_bindings=copy.deepcopy(saved.get('_proposal_bindings',{}))
        self._formal_heads=copy.deepcopy(saved.get('_formal_heads',{}))
        self._formal_outcomes=copy.deepcopy(saved.get('_formal_outcomes',{}))
        self._formal_invalid=copy.deepcopy(saved.get('_formal_invalid',[]))
        self._invalid=copy.deepcopy(saved.get('_invalid',[]))
    def state(self):
        return {name:copy.deepcopy(getattr(self,name)) for name in ['_seen', '_heads', '_outcomes', '_subjects', '_proposal_bindings', '_formal_heads', '_formal_outcomes', '_formal_invalid', '_invalid']}

    def _envelope(self, envelope, historical=False):
            self._owner.schemas.check(envelope, 'envelope'); q = envelope['request']
            need(q['action'] in ('assemble', 'consume') and envelope['module'] is None, 'set-only-profile')
            self._owner.schemas.check(q['data'], q['action']); f.check_targets(q['targets'])
            need(historical or q['now'] >= self._now, 'clock-rollback')
            for key in ('actor', 'scope', 'policy', 'clock', 'epoch'): need(m.same(q[key], self.config['native'][key]), 'request-binding')
            return q

    def _proposal(self, envelope):
            q = envelope['request']
            if q['action'] == 'assemble': return copy.deepcopy(q['data']['proposal'])
            ref = q['data']['proposal']; return dict(ref=copy.deepcopy(ref), payload=copy.deepcopy(self._owner._resolve(ref, 'formal-activation-set-proposal')))

    def _source(self, key, source, outcome):
            self._owner.schemas.check(source, 'ref'); need(outcome in ('permit', 'refuse', 'unknown'), 'source-outcome')
            slot = digest([key, source['kind'], source['id'], source['revision']]); previous = self._heads.get(key)
            known = self._outcomes.get(slot); need(known is None or known == [source['digest'], outcome], 'source-equivocation')
            need(previous is None or (previous['kind'] == source['kind'] and previous['id'] == source['id']
                 and int(source['revision']) >= int(previous['revision'])), 'source-rollback')
            self._heads[key] = copy.deepcopy(source); self._outcomes[slot] = [source['digest'], outcome]

    def _knowledge(self, reading, envelope):
            need(set(reading) == {'status', 'formal_status', 'formal', 'module_config', 'probe', 'cuts', 'chain', 'sources', 'inspections', 'source_cut'}, 'reading-shape')
            need(reading['status'] in ('permit', 'refuse', 'unknown') and reading['formal_status'] in ('permit', 'refuse', 'unknown'), 'reading-status')
            proposal = self._proposal(envelope); ref = proposal['ref']
            need(proposal == c.record('formal-activation-set-proposal', ref['id'], proposal['payload'], ref['revision']), 'proposal-record-digest')
            prior_digest = self._proposal_bindings.get(c.key(ref))
            need(prior_digest is None or prior_digest == ref['digest'], 'proposal-reference-rebind')
            self._proposal_bindings[c.key(ref)] = ref['digest']
            for name, cut in reading['cuts'].items():
                prior = self._seen.get(name)
                need(prior is None or prior['config'] == cut['config'] and len(cut['journal']) >= len(prior['journal'])
                     and cut['journal'][:len(prior['journal'])] == prior['journal'], 'owner-history-rollback')
                self._seen[name] = copy.deepcopy(cut)
            statuses = [reading['status'], reading['formal_status']]
            if reading['formal'] is not None:
                scratch = _module_replay(reading['module_config'])
                scratch._seen = copy.deepcopy(self._seen); scratch._source_heads = copy.deepcopy(self._formal_heads)
                scratch._source_outcomes = copy.deepcopy(self._formal_outcomes); scratch._invalid = copy.deepcopy(self._formal_invalid)
                statuses.append(scratch._knowledge(reading['formal'], reading['probe']))
                self._formal_heads = scratch._source_heads; self._formal_outcomes = scratch._source_outcomes; self._formal_invalid = scratch._invalid
            else: statuses.append('unknown')
            for row in envelope['guards']:
                g = row['payload']; self._source('set.' + g['role'], g['source'], g['outcome'])
                key = digest([g['role'], g['source']]); subject = self._owner.source_subject(g['role'], envelope['request'])
                known = self._subjects.get(key)
                need(known is None or m.same(known, subject), 'source-subject-rebind')
                self._subjects[key] = copy.deepcopy(subject)
                statuses.append(g['outcome'] if g['observed_at'] <= envelope['request']['now'] < g['expires_at'] else 'unknown')
            by_role = {}; expected = reading['sources']; ctx = context(self.config['native'], envelope)
            need(type(reading['inspections']) is list and len(reading['inspections']) <= 32, 'inspection-limit')
            for row in reading['inspections']:
                self._owner.schemas.check(row, 'record'); g = row['payload']
                need(set(g) == {'owner_role','owner_config','role','authority','issuer','source','outcome','actor','scope','purpose','context','observed_at','expires_at'}, 'inspection-shape')
                key = g['owner_role'] + '.' + g['role']; first = expected.get(key)
                need(first is not None and key not in by_role and row == c.record('ct73-lifecycle-inspection', digest([PROFILE, g]), g), 'inspection-record-role')
                need(g['owner_config'] == first['owner_config'] and g['authority'] == first['authority'] and g['issuer'] == first['authority']['id']
                     and g['actor'] == self.config['native']['actor'] and g['scope'] == self.config['native']['scope']
                     and g['purpose'] == 'formal' and g['context'] == ctx, 'inspection-binding')
                source = g['source']; original = first['source']
                need(source['kind'] == original['kind'] and source['id'] == original['id'] and int(source['revision']) >= int(original['revision']), 'inspection-source-identity')
                if source['revision'] == original['revision']: need(source == original and g['outcome'] == first['outcome'], 'inspection-source-equivocation')
                self._source(key, source, g['outcome'])
                need(type(g['observed_at']) is int and type(g['expires_at']) is int and 0 <= g['observed_at'] < g['expires_at'], 'inspection-validity')
                by_role[key] = g['outcome'] if source == original and g['observed_at'] <= envelope['request']['now'] < g['expires_at'] else 'unknown'
            statuses.extend(by_role.get(key, 'unknown') for key in expected)
            status = l.verdict(statuses); key = digest(ref)
            if status != 'permit' and key not in self._invalid: self._invalid.append(key)
            elif status == 'permit' and key in self._invalid: status = 'unknown'
            return status

    def read(self, envelope, member, selected):
            q = self._envelope(envelope); proposal = self._proposal(envelope); body = self._owner._proposal_body(proposal)
            ref = proposal['ref']
            need(proposal == c.record('formal-activation-set-proposal', ref['id'], body, ref['revision']), 'proposal-record-digest')
            known = self._proposal_bindings.get(c.key(ref))
            need(known is None or known == ref['digest'], 'proposal-reference-rebind')
            probe_owner = copy.deepcopy(self._owner); probe_owner._now = q['now']; guards = probe_owner._guards(envelope)
            reading = dict(status=l.verdict(guards.values()), formal_status='unknown', formal=None, module_config=None,
                           probe=None, cuts={}, chain=None, sources={}, inspections=[], source_cut=[])
            if member is not None:
                need(type(member) is dict and set(member) == {'module', 'provider', 'formal', 'inspections'}, 'member-bundle')
                module, provider = member['module'], member['provider']
                need(type(module) is l.Model and type(provider) is l.Model, 'lifecycle-owner-type')
                before = [copy.deepcopy(x._view()) for x in (module, provider)]
                projected, chain, current = _chain(module, provider, selected)
                need(projected == selected, 'actual-member-projection')
                cfg = module.config['native']
                need(all(m.same(cfg[k], self.config['native'][k]) for k in ('actor','scope','lineage','capability','clock','epoch')), 'set-member-context')
                need(body['environment'] == environment(cfg['environment']), 'formal-lifecycle-environment')
                probe = formal_probe(module, q['now']); formal = module._read(probe, member['formal'], None)
                if formal['subject'] is not None:
                    need(all(body[k] == formal['subject'][k] for k in ('kernel','contract','freeze')), 'exact-frozen-set-inputs')
                    need(formal['admission']['ref'] == projected['admission'], 'set-formal-admission')
                for owner_role, owner, api in (('module', module, m), ('provider', provider, p)):
                    reading['cuts'][owner_role + '-lifecycle'] = dict(config=digest(owner.config), journal=[digest(x) for x in owner._events])
                    # Unapplied observations and known formal revocations are narrowing.
                    if digest(projected['admission']) in owner._invalid: current = False
                    for name, cut in owner._seen.items():
                        actual = formal['cuts'].get(name)
                        if actual is not None:
                            need(actual['config'] == cut['config'] and len(actual['journal']) >= len(cut['journal'])
                                 and actual['journal'][:len(cut['journal'])] == cut['journal'], 'member-known-owner-rollback')
                    required = set(api.roles('consume') if api is m else api.roles('activate', 'package')) - {'admission','module'}
                    if api is m: required.update(('physical','fencing'))
                    for role in sorted(required):
                        ref = owner._owner._guard_heads.get(role)
                        need(ref is not None, 'original-lifecycle-input')
                        g = owner._owner._resolve(ref)
                        source = owner._owner._sources[role]
                        need(g['source'] == source, 'native-source-head')
                        reading['sources'][owner_role + '.' + role] = dict(owner_config=digest(owner.config), authority=api.authority(role, 'formal'), source=copy.deepcopy(source), outcome=g['outcome'])
                        if g['outcome'] != 'permit' or not g['observed_at'] <= q['now'] < g['expires_at']: current = False
                reading.update(status=l.verdict([reading['status'], 'permit' if current else 'unknown']), formal_status=formal['status'], formal=formal,
                               module_config=copy.deepcopy(cfg), probe=probe, chain=chain, inspections=copy.deepcopy(member['inspections']))
                reading['cuts'].update(copy.deepcopy(formal['cuts']))
                reading['source_cut'] = m.ordered([dict(role=k, source=v['source']) for k, v in reading['sources'].items()])
                need(all(m.same(previous, owner._view()) for previous, owner in zip(before, (module, provider))), 'member-reader-race')
            staged = copy.deepcopy(self); reading['status'] = staged._knowledge(reading, envelope)
            return reading


class Model:
    def __init__(self,native_config,history=()):
        need(native_config['owner_id'].startswith('ct73:'+digest(inputs())[7:]+':'),'explicit-owner-profile')
        self.config=dict(native=copy.deepcopy(native_config),inputs=inputs())
        self._owner=_Owner(native_config);self._events=[];self._latest=None
        self._observations={};self._applications={};self._members={}
        self._proposal_bindings={};self._group_seen={};self._invalid=[];self._now=0;self._closed=False
        need(type(history) in (tuple,list) and len(history)<=16,'event-limit')
        for event in history:
            count=len(self._events);self._push(event);need(len(self._events)==count+1,'duplicate-history')
        digest([self.config,self._events])
    def _view(self):
        return dict(config=self.config,owner=self._owner._view(),events=self._events,latest=self._latest,
            observations=self._observations,applications=self._applications,members=self._members,
            proposal_bindings=self._proposal_bindings,group_seen=self._group_seen,invalid=self._invalid,now=self._now,closed=self._closed)

    def _integrity(self):
            need(type(self._owner) is _Owner, 'native-owner-type')
            expected = Model(self.config['native'], self._events)
            need(m.same(self._view(), expected._view()), 'owned-state-integrity')

    def _envelope(self, envelope, historical=False):
            self._owner.schemas.check(envelope, 'envelope'); q = envelope['request']
            need(q['action'] in ('assemble', 'consume') and envelope['module'] is None, 'set-only-profile')
            self._owner.schemas.check(q['data'], q['action']); f.check_targets(q['targets'])
            need(historical or q['now'] >= self._now, 'clock-rollback')
            for key in ('actor', 'scope', 'policy', 'clock', 'epoch'): need(m.same(q[key], self.config['native'][key]), 'request-binding')
            return q

    def _proposal(self, envelope):
            q = envelope['request']
            if q['action'] == 'assemble': return copy.deepcopy(q['data']['proposal'])
            ref = q['data']['proposal']; return dict(ref=copy.deepcopy(ref), payload=copy.deepcopy(self._owner._resolve(ref, 'formal-activation-set-proposal')))


    def _shape(self,envelope):
        proposal=self._proposal(envelope);body=self._owner._proposal_body(proposal)
        need(proposal==c.record('formal-activation-set-proposal',proposal['ref']['id'],body,proposal['ref']['revision']),'proposal-record-digest')
        need(len(body['members'])==2 and body['required_instances']==[x['instance'] for x in body['members']],'two-complete-member-profile')
        packages={digest(x['package']):x for x in body['members']}
        need(len(packages)==2 and sum(len(x['dependencies']) for x in body['members'])==1,'one-module-dependency-profile')
        for member in body['members']:
            for target in member['dependencies']:
                other=packages.get(digest(target))
                need(target['kind']=='module-package' and other is not None and other['package']==target and other['package']!=member['package'],'dependency-target-member')
                need(not other['dependencies'],'leaf-dependency-profile')
        return proposal,body

    def _graph_join(self,body,rows):
        status=[];by_package={digest(x['package']):(x,row['reading']) for x,row in zip(body['members'],rows)}
        proofs=[row['reading']['formal']['bp05'] for row in rows if row['reading']['formal'] is not None and row['reading']['formal']['bp05'] is not None]
        group.policy_knowledge([proof['cuts'] for proof in proofs])
        if len(proofs)==2 and all(p['module'] is not None for p in proofs):
            binding=proofs[0]['evidence_group']
            need(binding is not None and all(p['evidence_group']==binding for p in proofs),'complete-evidence-group')
            subjects=m.ordered([a.s.subject_ref(p['module']['subject']) for p in proofs])
            need(binding['subjects']==subjects,'exact-evidence-group-members')
        for member,row in zip(body['members'],rows):
            reading=row['reading'];formal=reading['formal']
            if formal is None or formal['registration'] is None or formal['bp05'] is None or formal['bp05']['module'] is None:
                status.append('unknown');continue
            parsed=dependency.read_package(formal['registration'],member['package'])
            chain=reading['chain'];need(chain is not None and parsed['package']==chain['package'] and parsed['definition']==chain['definition'],'dependency-registration-chain')
            bindings=parsed['bindings']['bindings']
            need(member['dependencies']==m.ordered([x['target_package'] for x in bindings]),'declared-member-dependencies')
            for binding in bindings:
                target,live=by_package[digest(binding['target_package'])]
                if live['formal'] is None or live['formal']['bp05'] is None or live['formal']['bp05']['module'] is None:
                    status.append('unknown');continue
                native=live['formal']['registration'];physical=live['formal']['bp05']['module']['subject']
                need(binding['target_package']==target['package'] and binding['target_subject']==a.s.subject_ref(physical),'exact-current-dependency-member')
                proofs=formal['bp05']['dependency_packages']
                need(len(proofs)==1 and proofs[0]['reference']==target['package'] and m.same(proofs[0]['proof'],native),'exact-dependency-registration')
                status.append(l.verdict([live['status'],live['formal_status']]))
        return l.verdict(status or ['permit'])

    def _knowledge(self,reading,envelope):
        need(type(reading) is dict and set(reading)=={'status','formal_status','members','source_cut'},'graph-reading-shape')
        need(reading['status'] in ('permit','refuse','unknown') and reading['formal_status'] in ('permit','refuse','unknown'),'graph-reading-status')
        proposal,body=self._shape(envelope);ref=proposal['ref']
        prior=self._proposal_bindings.get(c.key(ref));need(prior is None or prior==ref['digest'],'proposal-reference-rebind')
        self._proposal_bindings[c.key(ref)]=ref['digest']
        rows=reading['members'];need(type(rows) is list and len(rows)==2,'complete-member-readings')
        statuses=[];formal=[];sources=[]
        for member,row in zip(body['members'],rows):
            need(type(row) is dict and set(row)=={'instance','reading'} and row['instance']==member['instance'],'member-reading-binding')
            label=digest(member['instance']);state=_MemberState(self,self._members.get(label))
            statuses.append(state._knowledge(row['reading'],envelope));formal.append(row['reading']['formal_status'])
            self._members[label]=state.state()
            sources.extend(dict(role=label+':'+x['role'],source=copy.deepcopy(x['source'])) for x in row['reading']['source_cut'])
        need(len(self._members)<=8,'retained-member-limit')
        need(reading['source_cut']==m.ordered(sources),'complete-member-source-cut')
        need(reading['formal_status']==l.verdict(formal),'complete-formal-status')
        statuses.append(self._graph_join(body,rows))
        proofs=[row['reading']['formal']['bp05'] for row in rows if row['reading']['formal'] is not None and row['reading']['formal']['bp05'] is not None]
        self._group_seen=group.policy_knowledge([proof['cuts'] for proof in proofs],self._group_seen)
        need(len(self._group_seen)<=64,'group-policy-slot-limit')
        status=l.verdict(statuses);key=digest(ref)
        if status!='permit' and key not in self._invalid:self._invalid.append(key)
        elif status=='permit' and key in self._invalid:status='unknown'
        need(reading['status']==status or status=='unknown','graph-observed-status')
        return status

    def _read(self,envelope,members):
        need(not self._closed,'owner-closed');self._envelope(envelope);proposal,body=self._shape(envelope)
        need(type(members) is list and len(members)<=2,'member-bundle-limit')
        available={};owners=[]
        for bundle in members:
            need(type(bundle) is dict and set(bundle)=={'instance','module','provider','formal','inspections'},'graph-member-bundle')
            label=digest(bundle['instance']);need(label not in available,'duplicate-member-bundle');available[label]=bundle
            for model in (bundle['module'],bundle['provider']):
                need(type(model) is l.Model,'lifecycle-owner-type');model._integrity();owners.append((model,copy.deepcopy(model._view())))
            if bundle['formal'] is not None:
                model=bundle['formal']['model'];need(type(model) is a.Model,'formal-owner-type');model._integrity();owners.append((model,copy.deepcopy(model._view())))
        contexts=[bundle['formal']['module']['adapter'].group for bundle in members if bundle['formal'] is not None and bundle['formal']['module'] is not None]
        need(not contexts or all(type(item) is group.Group and item is contexts[0] for item in contexts),'single-live-evidence-group')
        expected={digest(x['instance']) for x in body['members']}
        need(set(available)<=expected,'extra-member-bundle')
        rows=[];sources=[];statuses=[];formal=[]
        for selected in body['members']:
            label=digest(selected['instance']);bundle=available.get(label)
            payload=None if bundle is None else {k:bundle[k] for k in ('module','provider','formal','inspections')}
            state=_MemberState(self,self._members.get(label));reading=state.read(envelope,payload,selected)
            rows.append(dict(instance=copy.deepcopy(selected['instance']),reading=reading))
            sources.extend(dict(role=label+':'+x['role'],source=copy.deepcopy(x['source'])) for x in reading['source_cut'])
            statuses.append(reading['status']);formal.append(reading['formal_status'])
        statuses.append(self._graph_join(body,rows))
        if envelope['request']['action']=='consume' and self._owner._set_revision is not None:
            issued=self._owner._resolve(self._owner._set_revision)
            if issued['proposal']!=proposal['ref'] or issued['lifecycle_inputs']!=m.ordered(sources):statuses.append('unknown')
        result=dict(status=l.verdict(statuses),formal_status=l.verdict(formal),members=rows,source_cut=m.ordered(sources))
        staged=copy.deepcopy(self);result['status']=staged._knowledge(result,envelope)
        need(all(m.same(before,model._view()) for model,before in owners),'graph-reader-race')
        return result

    def _observation(self,envelope,reading):
        identity=digest([self.config,envelope,reading]);body=dict(kind='ct73-set-observation',id=identity,revision='1',payload=reading)
        return dict(ref=dict(kind=body['kind'],id=identity,revision='1',digest=digest(body)),payload=copy.deepcopy(reading))

    def _room(self,event,closing=False):
        if len(self._events)>=(16 if closing else 15):return False
        pending=[[self.config,self._events,event]];count=0
        while pending:
            value=pending.pop();count+=1
            if count>(200000 if closing else 180000):return False
            if type(value) is dict:pending.extend(value.keys());pending.extend(value.values())
            elif type(value) is list:pending.extend(value)
        try:return len(a.raw([self.config,self._events,event]))<=(32 if closing else 30)*1024*1024
        except ERRORS as error:
            if error.code in ('aggregate-nodes','aggregate-depth','aggregate-size'):return False
            raise

    def _push(self,event):
        need(type(event) is dict and event.get('kind') in ('observation','application','closed'),'event-shape')
        if event['kind']=='closed':
            need(set(event)=={'kind','now','reason'} and event['reason'] in ('capacity','current-proof'),'closure-shape')
            need(not self._closed and type(event['now']) is int and self._now<=event['now']<=9007199254740991,'closure-order')
            need(self._room(event,True),'closure-budget')
            self._closed=True;self._latest=None;self._now=event['now'];self._events.append(copy.deepcopy(event))
            return dict(status='closed',**NO_GRANTS)
        envelope=event['envelope'];old=self._applications.get(envelope['request']['idempotency']) if event['kind']=='application' else None
        q=self._envelope(envelope,historical=old is not None)
        if old is not None:
            need(old['event']==event,'idempotency-conflict');return dict(copy.deepcopy(old['result']),fixture_current=False,historical_replay=True)
        need(not self._closed,'owner-closed');need(self._room(event),'history-limit')
        if event['kind']=='observation':
            need(set(event)=={'kind','envelope','reading'},'observation-event');row=event['reading']
            need(row==self._observation(envelope,row['payload']),'observation-record')
            self._knowledge(row['payload'],envelope)
            if row['ref']==self._latest:return copy.deepcopy(row)
            self._observations[c.key(row['ref'])]=copy.deepcopy(row);self._latest=row['ref'];output=row
        else:
            need(set(event)=={'kind','envelope','receipt'} and event['receipt']==self._latest,'latest-observation')
            row=self._observations.get(c.key(event['receipt']));need(row is not None and row==self._observation(envelope,row['payload']),'observation-command')
            reading=copy.deepcopy(row['payload']);reading['status']=self._knowledge(reading,envelope)
            self._owner._readings[f.command_digest(self._owner.config_digest,q)]=reading
            output=self._owner._execute(envelope);output.update(NO_GRANTS)
            output['fixture_current']=self._owner._resolve(output['decision'])['outcome']=='current'
            self._applications[q['idempotency']]=dict(event=copy.deepcopy(event),result=copy.deepcopy(output))
        self._events.append(copy.deepcopy(event));self._now=q['now'];digest([self.config,self._events]);return copy.deepcopy(output)

    def _close(self,now,reason):
        if self._closed:return
        staged=copy.deepcopy(self);staged._push(dict(kind='closed',now=max(now,self._now),reason=reason));self.__dict__=staged.__dict__

    def observe(self,envelope,*,members):
        self._integrity();q=self._envelope(envelope);self._shape(envelope)
        try:
            reading=self._read(envelope,members);staged=copy.deepcopy(self)
            result=staged._push(dict(kind='observation',envelope=copy.deepcopy(envelope),reading=self._observation(envelope,reading)))
            staged._integrity()
        except Exception as error:
            self._close(q['now'],'capacity' if getattr(error,'code',None) in bounds.CAPACITY else 'current-proof');raise
        self.__dict__=staged.__dict__;return result

    def apply(self,envelope,receipt,*,members,fail_at=None):
        need(fail_at in (None,'before_commit','after_commit'),'fault-hook');self._integrity()
        self._envelope(envelope,historical=envelope['request']['idempotency'] in self._applications)
        event=dict(kind='application',envelope=copy.deepcopy(envelope),receipt=copy.deepcopy(receipt))
        if envelope['request']['idempotency'] not in self._applications:
            self._shape(envelope)
            try:
                reading=self._read(envelope,members)
                row=self._observation(envelope,reading)
            except Exception as error:
                self._close(envelope['request']['now'],'capacity' if getattr(error,'code',None) in bounds.CAPACITY else 'current-proof');raise
            if row['ref']!=receipt or receipt!=self._latest:
                self.observe(envelope,members=members);need(False,'new-observation-required')
        staged=copy.deepcopy(self)
        try:result=staged._push(event);staged._integrity()
        except Exception as error:
            if not isinstance(error,ERRORS) or error.code in bounds.CAPACITY:
                self._close(envelope['request']['now'],'capacity' if getattr(error,'code',None) in bounds.CAPACITY else 'current-proof')
            raise
        if fail_at=='before_commit':raise f.SimulatedCrash(False)
        self.__dict__=staged.__dict__
        if fail_at=='after_commit':raise f.SimulatedCrash(True)
        return result

    def native(self):self._integrity();return copy.deepcopy(self._owner)
    def history(self):self._integrity();return copy.deepcopy(self._events)
    def snapshot(self):self._integrity();return copy.deepcopy(self._view())
    def resolve(self,ref):self._integrity();return copy.deepcopy(self._owner._resolve(ref))
    def status(self):
        self._integrity();return dict(proposal=copy.deepcopy(self._owner._proposal),issued_set=copy.deepcopy(self._owner._set_revision),closed=self._closed,**NO_GRANTS)
