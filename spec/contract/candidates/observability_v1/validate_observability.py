#!/usr/bin/env python3
"""CT37 finite telemetry policy/export oracle; no network or domain state writes."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
USAGE_PINS = {'run.py': '090f162d7ffda85338e9eaade9ccf75c38e5176a65196f5bcd34dfbcbbc2bb88',
    'validate_usage.py': '361f75033cf80211bbb73d8a73abccff6ae654fc1063524c20f8b2ee8e3ccca8',
    'schemas/usage.schema.json': 'a1b63347baa18fd9ad2209f269aa2804ce736b01b13a5d823ff11c21d629c54d'}
for name, sha in USAGE_PINS.items(): launcher.checked(ROOT.parent / 'usage_v1' / name, sha)
u = launcher.load_checked('_ct37_usage', ROOT.parent / 'usage_v1/validate_usage.py', USAGE_PINS['validate_usage.py'])
c, common, need, Rejection = u.c, u.common, u.need, u.Rejection
OWNER = 'BP04-ObservabilityPolicy'
ROLES = ('redaction', 'retention', 'export', 'handling', 'authorization')
ISSUERS = {'redaction': 'BP03R2-ExportGovernance', 'retention': 'BP03R2-DataLifecycle',
    'export': 'BP03R2-ExportGovernance', 'handling': 'BP03-DataHandling', 'authorization': 'BP03-Authorization'}
POSITIVE = dict(zip(ROLES, ('complete', 'allowed', 'eligible', 'allowed', 'authorized')))
NO_GRANTS = {k: False for k in ('execution_transition', 'operation_authorized', 'data_handling',
    'export_authorized', 'usage_recognized', 'usage_adjusted', 'settlement', 'audit', 'recording',
    'platform_event', 'semantic_completion', 'physical_delivery', 'production_durability',
    'platform_gate', 'contract_issued')}
KINDS = {'workorder': 'execution-workorder', 'agent_run': 'execution-run',
    'model': 'requested-operation', 'non_model': 'requested-operation',
    'transformation': 'transformation', 'sandbox': 'sandbox', 'resource': 'resource',
    'wait': 'wait', 'resume': 'resume', 'callback': 'callback', 'poll': 'poll', 'delivery': 'artifact-delivery'}


def same(a, b):
    if type(a) is not type(b): return False
    if type(a) is dict:
        return len(a) == len(b) and all(same(x, y) and same(a[x], b[y])
            for x, y in zip(sorted(a, key=repr), sorted(b, key=repr)))
    if type(a) in (list, tuple): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def state(x):
    # Tag every scalar and container; bool/int and tuple/dict collisions are invalid.
    if type(x) is dict: return ('dict', tuple((state(k), state(x[k])) for k in sorted(x, key=repr)))
    if type(x) in (list, tuple, set):
        values = [state(v) for v in x]
        if type(x) is set: values.sort(key=repr)
        return (type(x).__name__, tuple(values))
    if hasattr(x, '__dict__'):
        return ('object', type(x).__module__, type(x).__name__,
            state({k: v for k, v in x.__dict__.items() if k not in ('schemas', '_schemas')}))
    return ('scalar', type(x).__module__, type(x).__name__, x)


def payload_digest(config, request): return c.digest([config, request])
def guard_id(config, item, role): return c.digest(['ct37.guard', config, item, role])
def ordered(values): return sorted(values, key=common.canonical_json)


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/observability.schema.json')
        need(data.get('$id') == 'urn:veronica:ct37:unissued:observability'
             and data.get('$schema') == common.DIALECT, 'schema-identity')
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

    def check(self, value, definition):
        common.json_value(value); c.labels(value)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'schema')


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self, config, history=(), schemas=None):
        self.schemas = schemas or Schemas(); self.schemas.check(config, 'config')
        lineage = c.reuse.Snapshot(config['lineage'], c.reuse.Schemas()); lineage.scope(config['scope'])
        need(config['scope']['kind'] == 'principal', 'scope-profile')
        self.config = copy.deepcopy(config); self.config_digest = c.digest(config)
        self._records = {}; self._bindings = {}; self._history = []; self._replays = {}
        self._head = None; self._policy = None; self._policy_revision = 0; self._now = 0
        self._guards = {}; self._observations = {}; self._queue = []; self._dispositions = {}; self._sequences = {}
        self._classification_versions = {}
        streams = config['streams']; contexts = config['contexts']
        need(len({c.slot(s['ref']) for s in streams}) == len(streams), 'duplicate-stream')
        for s in streams:
            need(s['ref']['kind'] == 'telemetry-stream' and s['producer'] != OWNER, 'stream-owner')
            common.identity_parts(['ct37.fixture.producer', 'protected-source', s['producer']])
        need(len({c.slot(x['ref']) for x in contexts}) == len(contexts), 'duplicate-context')
        refs = [x['ref'] for x in contexts]
        for i, ctx in enumerate(contexts):
            need(ctx['ref']['kind'] == 'correlation-context' and ctx['stream'] < len(streams), 'context-stream')
            need(ctx['subject']['kind'] == KINDS[ctx['boundary']], 'boundary-subject')
            need(ctx['workorder']['kind'] == 'execution-workorder' and ctx['run']['kind'] == 'execution-run', 'execution-kind')
            if ctx['boundary'] == 'workorder': need(ctx['subject'] == ctx['workorder'], 'workorder-binding')
            if ctx['boundary'] == 'agent_run': need(ctx['subject'] == ctx['run'], 'run-binding')
            causes = ([ctx['parent']] if ctx['parent'] else []) + ctx['links']
            need(ctx['links'] == ordered(ctx['links']) and len({c.key(r) for r in causes}) == len(causes), 'causality-duplicates')
            # Ordered declarations are a finite DAG, not a timestamp/observation order.
            need(all(r in refs[:i] for r in causes), 'causality-cycle-or-unknown')
            for cause in causes:
                predecessor = contexts[refs.index(cause)]
                need(predecessor['workorder'] == ctx['workorder'], 'cross-workorder-correlation')
        for key, kind in [('destination', 'telemetry-destination'), ('recipient', 'telemetry-recipient'),
                          ('representation', 'telemetry-representation'), ('backend_schema', 'telemetry-backend-schema'), ('clock', 'clock')]:
            need(config[key]['kind'] == kind, 'config-reference-kind')
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        for e in history:
            before = len(self._history); self._execute(e)
            need(len(self._history) == before + 1, 'duplicate-history-command')

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self): need(same(self._view(), Model(self.config, self._history, self.schemas)._view()), 'owned-state-integrity')
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def resolve(self, ref, kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref, kind))
    def _resolve(self, ref, kind=None):
        self.schemas.check(ref, 'ref'); row = self._records.get(c.key(ref))
        need(row is not None and row['ref'] == ref and (kind is None or ref['kind'] == kind), 'owned-reference')
        return row['payload']
    def _bind(self, ref):
        old = self._bindings.get(c.key(ref)); need(old is None or old == ref['digest'], 'reference-rebind')
        self._bindings[c.key(ref)] = ref['digest']
    def _store(self, row):
        for ref in c.walk_refs(row): self._bind(ref)
        old = self._records.get(c.key(row['ref'])); need(old is None or same(old, row), 'record-conflict')
        self._records[c.key(row['ref'])] = copy.deepcopy(row); need(len(self._records) <= 512, 'fact-limit')
        return copy.deepcopy(row['ref'])
    def _append(self, kind, identity, body, revision='1'): return self._store(c.record(kind, identity, body, revision))
    def _drop(self, key, reason):
        if key in self._queue: self._queue.remove(key)
        self._dispositions[key] = reason
    def _profile(self): return self._resolve(self._policy)['profile'] if self._policy else None
    def _guard_refs(self, key): return [self._guards[key][r]['ref'] for r in ROLES] if key in self._guards else []
    def _positive(self, key):
        profile = self._profile()
        if not profile or profile['state'] != 'active' or not profile['export'] or key not in self._guards: return False
        for role, row in self._guards[key].items():
            p = row['payload']
            if (p['outcome'] != POSITIVE[role] or p['no_export'] or p['binding']['policy'] != self._policy
                or not p['valid_from'] <= self._now < p['expires_at']): return False
            if any(int(ref['revision']) != self._classification_versions.get(c.slot(ref))
                   for ref in p['binding']['classifications']): return False
        return True
    def _expire(self):
        for key in list(self._queue):
            obs = self._resolve(self._observations[key])
            if self._now >= obs['expires_at']: self._drop(key, 'retention_expired')
            elif not self._positive(key): self._drop(key, 'governance_expired_or_denied')

    def _set_policy(self, q):
        data = q['data']; profile = data['profile']
        need(data['previous'] == self._policy, 'policy-expected-current')
        need(profile['profile']['kind'] == 'observability-profile', 'profile-kind')
        for name in ('fields', 'latency'):
            need(profile[name] == sorted(set(profile[name])), 'profile-set')
        self._policy_revision += 1
        self._policy = self._append('observability-policy', c.digest(['ct37.policy', self.config_digest]),
            dict(issuer=OWNER, config=self.config_digest, scope=self.config['scope'], previous=self._policy,
                 profile=profile, issued_at=self._now, clock=self.config['clock'], epoch=self.config['epoch'],
                 idempotency=q['idempotency']), str(self._policy_revision))
        for key in list(self._queue): self._drop(key, 'policy_superseded')
        return self._policy

    def _govern(self, data):
        item = data['item']; key = c.key(item)
        need(item['kind'] == 'telemetry-item' and item['revision'] == '1', 'item-kind')
        rows = {}; binding = None; changed = False
        for role, row in zip(ROLES, data['rows']):
            self.schemas.check(row['payload'], 'guard_body'); p = row['payload']; ref = row['ref']
            need(ref['kind'] == 'telemetry-' + role and ref['id'] == guard_id(self.config_digest, item, role)
                 and same(row, c.record(ref['kind'], ref['id'], p, ref['revision'])), 'guard-identity-digest')
            need(p['role'] == role and p['issuer'] == ISSUERS[role], 'guard-owner')
            need(p['outcome'] in (POSITIVE[role], 'denied', 'unresolved'), 'guard-outcome')
            b = p['binding']; need(b['item'] == item and b['config'] == self.config_digest and b['scope'] == self.config['scope'], 'guard-subject')
            need(b['policy'] == self._policy and all(b[k] == self.config[k] for k in
                ('destination', 'recipient', 'representation', 'backend_schema', 'purpose')), 'guard-route-policy')
            need(b['fields'] == sorted(set(b['fields'])) and set(b['fields']) <= set(self._profile()['fields']), 'redaction-fields')
            need(b['classifications'] == ordered(b['classifications'])
                 and len({c.slot(r) for r in b['classifications']}) == len(b['classifications'])
                 and all(r['kind'] == 'classification-decision' for r in b['classifications']), 'classification-cut')
            for classification in b['classifications']:
                need(int(classification['revision']) >= self._classification_versions.get(c.slot(classification), 0),
                     'classification-rollback')
            need(binding is None or same(binding, b), 'guard-binding-mismatch'); binding = b
            need(p['valid_from'] <= self._now < p['expires_at'], 'guard-validity')
            old = self._guards.get(key, {}).get(role)
            if old and same(row, old): pass
            else:
                need(p['previous'] == (old['ref'] if old else None), 'guard-predecessor')
                need(int(ref['revision']) == (int(old['ref']['revision']) + 1 if old else 1), 'guard-revision')
                changed = True
            self._store(row); rows[role] = copy.deepcopy(row)
        self._guards[key] = rows
        for classification in binding['classifications']:
            self._classification_versions[c.slot(classification)] = int(classification['revision'])
        if key in self._queue and changed: self._drop(key, 'governance_superseded')
        return data['rows'][-1]['ref']

    def _projection(self, data):
        i = data['context']; need(i < len(self.config['contexts']), 'context-index')
        ctx = self.config['contexts'][i]; p = data['projection']; profile = self._profile()
        need(p['item']['kind'] == 'telemetry-item' and p['context'] == ctx['ref'] and p['scope'] == self.config['scope'], 'observation-context')
        need(p['parent'] == (ctx['parent'] if profile['propagation'] else None)
             and p['links'] == (ctx['links'] if profile['propagation'] else []), 'propagation-binding')
        key = c.key(p['item']); need(data['guards'] == self._guard_refs(key) and self._positive(key), 'current-export-predicates')
        binding = self._guards[key]['export']['payload']['binding']
        need(binding['source_cut'] == p['source_cut'] and binding['projection_digest'] == c.digest(p)
             and binding['fields'] == sorted(p['attributes']), 'projection-binding')
        need(set(p['attributes']) <= set(profile['fields']), 'backend-field-expansion')
        need(len({x['category'] for x in p['intervals']}) == len(p['intervals'])
             and all(x['category'] in profile['latency'] for x in p['intervals']), 'latency-category')
        latencies = []
        for interval in p['intervals']:
            a, b = interval['start'], interval['end']
            need(a['clock']['kind'] == b['clock']['kind'] == 'clock', 'latency-clock-kind')
            duration = b['tick'] - a['tick'] if a['clock'] == b['clock'] and a['epoch'] == b['epoch'] and b['tick'] >= a['tick'] else None
            latencies.append(dict(category=interval['category'], duration=duration, comparable=duration is not None))
        need(len({c.key(x['entry']) for x in p['usage']}) == len(p['usage']) and p['usage'] == ordered(p['usage']), 'usage-set')
        for x in p['usage']:
            need(x['entry']['kind'] == 'usage-entry' and x['projection']['kind'] == 'technical-operation'
                 and x['operation'] == ctx['subject'] and x['dimension']['kind'] == 'usage-dimension'
                 and x['unit']['kind'] == 'usage-unit', 'usage-binding')
        authoritative = [dict(dimension=x['dimension'], unit=x['unit'], quantity=x['quantity']) for x in p['usage']]
        disagreement = bool(p['reported_usage'] and ordered(p['reported_usage']) != ordered(authoritative))
        return ctx, key, latencies, disagreement

    def _observe(self, q):
        ctx, key, latencies, disagreement = self._projection(q['data']); p = q['data']['projection']
        stream = self.config['streams'][ctx['stream']]; need(q['issuer'] == stream['producer'], 'producer-owner')
        old = self._observations.get(key)
        if old:
            need(same(self._resolve(old)['projection'], p), 'observation-identity-conflict')
            return old
        need(len(self._observations) < 32, 'observation-limit')
        seq = self._sequences.get(ctx['stream'], 0) + 1; self._sequences[ctx['stream']] = seq
        profile = self._profile(); sample = int(c.digest(p['item'])[7:15], 16) % 100 < profile['sampling']
        disposition = 'sampled_out' if not sample else 'queue_full' if len(self._queue) >= profile['queue_limit'] else 'queued'
        result = self._append('telemetry-observation', c.digest(['ct37.observation', self.config_digest, p['item']]),
            dict(issuer=stream['producer'], config=self.config_digest, stream=stream['ref'], sequence=seq,
                 projection=p, policy=self._policy, guards=self._guard_refs(key), observed_at=self._now,
                 expires_at=self._now + profile['retention_ticks'], latencies=latencies,
                 usage_disagreement=disagreement, disposition=disposition, idempotency=q['idempotency']))
        self._observations[key] = result; self._dispositions[key] = disposition
        if disposition == 'queued': self._queue.append(key)
        return result

    def _export(self, q):
        data = q['data']; key = c.key(data['item'])
        need(key in self._observations and self._resolve(self._observations[key])['projection']['item'] == data['item'], 'unknown-item')
        need(data['guards'] == self._guard_refs(key), 'export-current-guards')
        need(self._positive(key) and key in self._queue, 'export-not-eligible')
        obs = self._resolve(self._observations[key])
        need(obs['policy'] == self._policy and obs['guards'] == data['guards'], 'queued-cut-stale')
        outcome = 'timeout' if data['elapsed'] >= self._profile()['timeout_ticks'] else data['backend']
        self._drop(key, 'export_' + outcome)
        # The candidate simulates an attempt. It returns no wire bytes or delivery permission.
        return self._append('telemetry-export-attempt', c.digest(['ct37.export', self.config_digest, q['idempotency']]),
            dict(issuer=OWNER, config=self.config_digest, observation=self._observations[key], policy=self._policy,
                 guards=data['guards'], destination=self.config['destination'], recipient=self.config['recipient'],
                 projection_digest=c.digest(obs['projection']), outcome=outcome, elapsed=data['elapsed'],
                 idempotency=q['idempotency'], observed_at=self._now))

    def _execute(self, e):
        self.schemas.check(e, 'envelope'); q = e['request']; action = q['action']; self.schemas.check(q['data'], action)
        need(e['payload_digest'] == payload_digest(self.config_digest, q), 'payload-digest')
        replay_key = (q['issuer'], q['idempotency']); old = self._replays.get(replay_key)
        if old:
            need(same(old['envelope'], e), 'idempotency-conflict')
            return copy.deepcopy(old['result'])  # Historical receipt only; never fresh wire bytes.
        need(len(self._history) < 64, 'history-limit')
        need(q['expected'] == self._head and q['policy'] == self._policy, 'expected-current')
        need(q['now'] >= self._now, 'local-clock-rollback'); self._now = q['now']; self._expire()
        if action != 'observe': need(q['issuer'] == OWNER, 'policy-or-export-writer')
        if action not in ('set_policy', 'advance'): need(self._policy is not None, 'policy-missing')
        if action == 'set_policy': output = self._set_policy(q)
        elif action == 'govern': output = self._govern(q['data'])
        elif action == 'observe': output = self._observe(q)
        elif action == 'export_item': output = self._export(q)
        else: output = None
        self._expire()
        self._head = self._append('telemetry-command', c.digest(['ct37.command', self.config_digest, list(replay_key)]),
            dict(config=self.config_digest, previous=self._head, request=q, payload_digest=e['payload_digest'], output=output))
        result = dict(current=copy.deepcopy(self._head), output=copy.deepcopy(output), **NO_GRANTS)
        self._history.append(copy.deepcopy(e)); self._replays[replay_key] = dict(envelope=copy.deepcopy(e), result=copy.deepcopy(result))
        return result

    def apply(self, envelope, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook'); self._integrity()
        staged = copy.deepcopy(self); result = staged._execute(envelope)
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result

    def status(self):
        self._integrity()
        return dict(policy=copy.deepcopy(self._policy), now=self._now,
            queued=[copy.deepcopy(self._resolve(self._observations[k])['projection']['item']) for k in self._queue],
            dispositions=[dict(item=copy.deepcopy(self._resolve(ref)['projection']['item']), state=self._dispositions[k])
                          for k, ref in self._observations.items()], **NO_GRANTS)

    def usage_projection(self, owner, refs, context):
        self._integrity(); need(type(owner) is u.Model, 'usage-owner')
        rebuilt = u.Model(owner._source, owner._bootstrap, owner.history())
        need(state(owner) == state(rebuilt), 'usage-owner-integrity')
        need(owner._base == self.config['usage_base'], 'usage-source-base')
        need(type(context) is int and 0 <= context < len(self.config['contexts']), 'context-index')
        ctx = self.config['contexts'][context]
        need(type(refs) is list and 1 <= len(refs) <= 4, 'usage-projection-limit')
        result = []
        for ref in refs:
            self.schemas.check(ref, 'ref'); p = rebuilt.resolve(ref, 'usage-entry')
            need(p['scope'] == self.config['scope'] and p['operation'] == ctx['subject']
                 and p['workorder'] == ctx['workorder'] and p['run'] == ctx['run'], 'usage-lineage-operation')
            result.append(dict(entry=ref, **{k: p[k] for k in ('projection', 'operation', 'dimension', 'unit', 'quantity', 'source_cut')}))
        need(len({c.key(x['entry']) for x in result}) == len(result), 'usage-duplicate')
        return copy.deepcopy(ordered(result))

    def observe_usage(self, owner, envelope, refs, fail_at=None):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']
        need(q['action'] == 'observe', 'usage-action'); self.schemas.check(q['data'], 'observe')
        expected = self.usage_projection(owner, refs, q['data']['context'])
        need(same(expected, q['data']['projection']['usage']), 'usage-projection-drift')
        return self.apply(envelope, fail_at)


def check_source():
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == 10, 'catalog-revision')
    for row, (name, sha, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        content = start + launcher.checked(launcher.BLUEPRINT / name, sha).decode().split(start, 1)[1]
        if end: content = content.split(end, 1)[0]
        need(row == dict(member=name, sha256=sha, start=start, end=end, content=content), 'source-projection-drift')


SOURCE_SPEC = (('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Observability policy and telemetry non-authority', '## ReliabilityProfile and technology hypotheses'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Failure and adversarial obligations', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP04-008-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP04-008-R1 -->'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Kernel Admission Matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Shared identity and lineage', '## Usage correction and reversal'), ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Authority allocation', '## Classification and handling'), ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Retention, hold, and deletion', '## Boundary and fixtures'))

if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests')); from test_observability_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
