#!/usr/bin/env python3
"""CT53 finite Kernel Freeze Authority; no real freeze or operational grant."""
import copy
import hashlib
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
v = launcher.load_checked('_ct53_evidence', ROOT.parent / 'evidence_v1/validate_evidence.py',
    '1a20e075c3360cdeb0ba2120cd845132bb0035c0114ad4ba4257654e8e8c710a')
for name, sha in (
    ('policy.py', '0cf6956c0f5c441f1eef9eb48235743910cc7736bbac32e5b744cb0874d55421'),
    ('schemas/evidence.schema.json', '77c0d1005e17d633186d50ccb66a91a123e1e5f064c2111172021802a2de05f8'),
    ('schemas/policy.schema.json', '6a0345d13e8c71f3be7e8e28ff7719e9f2f54c84d92293c118e27a984d66f88c')):
    launcher.checked(ROOT.parent / 'evidence_v1' / name, sha)
g, s, e, c, common = v.g, v.s, v.e, v.c, v.common
need, Rejection = v.need, v.Rejection
canonical, digest, ordered, unique, key, slot, source_refs = (
    v.canonical, v.digest, v.ordered, v.unique, v.key, v.slot, v.source_refs)
OWNER = 'BP05 Kernel Freeze Authority'
ENCODING = 'veronica-ct53-freeze-jcs-v1'
# A conditional reference-model decision never asserts real platform maturity.
NO_GRANTS = dict(v.NO_GRANTS)
SOURCE_SPEC = (
    ('12_EXTENSION_AND_KERNEL_FREEZE.md', '## Freeze eligibility is not activation',
     '## Compatibility and support commitments'),
    ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '## Explicit initial public-target baseline',
     '## Required architecture consistency cases'),
    ('11_ARCHITECTURE_ACCEPTANCE.md', '## Closed Gate subject branches',
     '## Assessment environment ownership and exact matching'),
    ('11_ARCHITECTURE_ACCEPTANCE.md', '## Gate definitions, applicability and results',
     '## Closed Gate catalog and directed dependencies'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', '## Authorization lineage and contraction',
     '## Approval and control boundary'),
    ('DECISIONS.md', '<!-- ADR-CANONICAL-START:ADR-BP05-003-R1 -->',
     '<!-- ADR-CANONICAL-END:ADR-BP05-003-R1 -->'))


def check_source():
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'source-catalog')
    for row, (name, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        need((row['member'], row['start'], row['end']) == (name, start, end), 'source-selection')
        text = launcher.checked(launcher.BLUEPRINT / name, row['sha256']).decode()
        need(text.count(start) == text.count(end) == 1, 'source-section')
        need(row['content'] == start + text.split(start, 1)[1].split(end, 1)[0], 'source-projection')


def inputs():
    hashes = {}
    for name in ('run.py', 'validate_freeze.py', 'schemas/freeze.schema.json', 'catalog.json'):
        path = ROOT / name
        need(path.is_file() and not any(p.is_symlink() for p in (path, *path.parents)), 'contract-path')
        data = path.read_bytes(); need(len(data) <= 1048576, 'contract-size')
        hashes[name] = hashlib.sha256(data).hexdigest()
    return dict(blueprint_revision=launcher.REVISION, blueprint_digest=s.BLUEPRINT_DIGEST,
                encoding=ENCODING, contract_digest=digest(hashes))


class Schemas:
    def __init__(self):
        schema = common.read_json(ROOT / 'schemas/freeze.schema.json')
        need(schema.get('$schema') == common.DIALECT and schema.get('$id') ==
             'urn:veronica:ct53:unissued:freeze', 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in schema['$defs'], 'schema-reference')
                for value in x.values(): inspect(value)
            elif type(x) is list:
                for value in x: inspect(value)
        inspect(schema); c.Draft202012Validator.check_schema(schema)
        self.validator = c.Draft202012Validator(schema, registry=c.Registry(
            retrieve=c.no_retrieve).with_resource(schema['$id'], c.Resource.from_contents(schema)))
        self.gate = g.Schemas()
        self.subject = self.gate.subject
        self.lineage = c.reuse.Schemas()

    def check(self, value, name):
        canonical(value)
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + name})
        need(next(validator.iter_errors(value), None) is None, 'schema-' + name)
        def identifiers(x):
            if type(x) is dict:
                for k, val in x.items():
                    if k in ('id', 'owner', 'owner_id', 'revision', 'idempotency', 'issuer') and type(val) is str:
                        common.identity_parts(['ct53', k, val]); need(val not in ('*', 'latest', 'current'), 'implicit-identity')
                    identifiers(val)
            elif type(x) is list:
                for val in x: identifiers(val)
        identifiers(value)
        context = value['request'] if name == 'envelope' else value
        if name in ('config', 'request', 'envelope'):
            for field in ('actor', 'scope'): self.lineage.check(field, context[field])


def record(kind, identity, payload, revision='1'):
    ident = dict(kind=kind, owner=OWNER, id=identity, revision=revision)
    return dict(ref=dict(ident, digest=digest(dict(encoding=ENCODING, identity=ident, payload=payload))),
                payload=copy.deepcopy(payload))


def policy_projection(identity, payload, revision='1', schemas=None):
    """Protected original policy assessment, not a policy/authorization service."""
    schemas = schemas or Schemas(); schemas.check(payload, 'policy_payload')
    schemas.lineage.check('scope', payload['scope'])
    need(payload['valid_from'] < payload['expires_at'], 'policy-validity')
    unique(payload['conditions'])
    need(len({slot(x['input']) for x in payload['conditions']}) == len(payload['conditions']), 'condition-identity')
    need(payload['policy']['kind'] == 'kernel-freeze-policy' and payload['policy']['owner'] == OWNER and
         payload['authority']['kind'] == 'kernel-freeze-authority' and payload['authority']['owner'] == OWNER, 'policy-authority')
    source_refs(payload)
    return record('kernel-freeze-policy-assessment', identity, payload, revision)


def gate_projection(adapter, receipt, now, sources, **live):
    """Only an actual CT52 current consumption can create a usable projection."""
    need(type(adapter) is v.GateAdapter and type(adapter.model) is g.Model, 'live-gate-adapter')
    need(adapter.model.config['gate'] == 'KernelFreezeGate', 'freeze-gate-kind')
    result = adapter.consume(receipt, now, sources, **live)
    return dict(result=adapter.model.resolve(result['result']), receipt=copy.deepcopy(receipt),
                observed_at=now, status=result['status'])


def validate_data(data, config, schemas):
    schemas.check(data, 'data')
    kernel = data['kernel']; reference = s.subject_ref(kernel, schemas.subject)
    need(reference['branch'] == 'KernelBaselineRevision', 'kernel-branch')
    content = kernel['content']
    need(content['qualified_candidates'] == [] and content['target_declaration'] == s.target_declaration(), 'accepted-zero-targets')
    proof = data['gate']
    if proof is not None:
        payload = g.verify_record(proof['result'], 'gate-result', schemas.gate)
        schemas.gate.check(payload, 'result')
        need(payload['subject'] == reference, 'gate-kernel-subject')
        expected = [content[k] for k in ('contract', 'dependency_lock', 'baseline', 'integration', 'extensions')] + [reference] * 3
        need([(x['gate'], x['subject']) for x in payload['predecessors']] ==
             list(zip(g.CATALOG['KernelFreezeGate'][1], expected)), 'freeze-eight-predecessors')
        need(proof['receipt']['kind'] == 'gate-consumption' and
             proof['receipt']['owner'] == proof['result']['ref']['owner'], 'gate-receipt-owner')
        if proof['status'] == 'passed':
            need(payload['outcome'] == 'passed' and all(x['status'] == 'passed' for x in payload['predecessors']), 'gate-pass-correspondence')
    policy = data['policy']
    if policy is not None:
        schemas.check(policy, 'policy'); p = policy['payload']; r = policy['ref']
        need(policy == policy_projection(r['id'], p, r['revision'], schemas), 'policy-projection')
        need(p['kernel'] == reference and all(p[k] == config[k] for k in ('scope', 'purpose')), 'policy-context')
        need(all(p[k] == content[k] for k in ('support', 'upgrade', 'retirement')), 'policy-support-binding')
    # Explicit root reference is not otherwise present when all proof is absent.
    return source_refs(dict(data=data, kernel_reference=reference))


def outcome(data, now, current):
    proof, policy = data['gate'], data['policy']
    if not current or now >= data['expires_at'] or proof is None or policy is None:
        return 'unresolved'
    p = policy['payload']; result = proof['result']['payload']
    if proof['observed_at'] != now or proof['status'] == 'unresolved' or not (
            p['valid_from'] <= now < p['expires_at'] and result['valid_from'] <= now < result['expires_at']):
        return 'unresolved'
    statuses = [x['status'] for x in p['conditions']]
    if 'unresolved' in statuses: return 'unresolved'
    return 'rejected' if 'violated' in statuses or proof['status'] == 'failed' else 'frozen'


class SimulatedCrash(e.SimulatedCrash): pass


class Model:
    """One protected Freeze Authority stream per scope/purpose; serial only."""
    def __init__(self, config, history=(), schemas=None):
        self.schemas = schemas or Schemas(); self.schemas.check(config, 'config')
        check_source(); launcher.blueprint_check()
        need(config['inputs'] == inputs(), 'contract-inputs')
        lineage = c.reuse.Snapshot(config['lineage'], self.schemas.lineage)
        lineage.actor(config['actor']); lineage.scope(config['scope'])
        need(config['purpose']['kind'] == 'assessment-purpose' and config['scope']['kind'] == 'principal' and
             lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope-purpose')
        self.config = copy.deepcopy(config); self._history = []; self._replays = {}; self._records = {}
        self._head = None; self._decision = None; self._data = None; self._receipt = None; self._inspection = None
        self._now = 0; self._invalidated = False; self._frozen_subjects = []
        self._bindings = {}; self._cuts = {}; self._source_heads = {}; self._auth_claims = {}; self._auth_head = None
        need(type(history) in (list, tuple) and len(history) <= 32, 'history-limit')
        for row in history:
            count = len(self._history); self._execute(row); need(len(self._history) == count + 1, 'duplicate-history')

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self): need(e.same(self._view(), Model(self.config, self._history, self.schemas)._view()), 'owned-state-integrity')
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def resolve(self, reference):
        self._integrity(); row = self._records.get(key(reference))
        need(row is not None and row['ref'] == reference, 'owned-record'); return copy.deepcopy(row)
    def _store(self, row):
        r = row['ref']; old = self._bindings.get(key(r)); need(old is None or old == r['digest'], 'reference-rebind')
        self._bindings[key(r)] = r['digest']; self._records[key(r)] = copy.deepcopy(row); return copy.deepcopy(r)

    def _current(self, cut, required):
        self.schemas.check(cut, 'cut'); unique(cut['rows'])
        need(ordered([x['required'] for x in cut['rows']]) == required, 'source-closure')
        need(cut['valid_from'] < cut['expires_at'], 'source-validity')
        timely = cut['observed_at'] == self._now and cut['valid_from'] <= self._now < cut['expires_at']; ready = timely
        for row in cut['rows']:
            r = row['required']; actual = row['current']; serial = int(row['serial'])
            need(row['issuer'] == r['owner'], 'source-issuer')
            need((row['state'] in ('current', 'revoked')) == (actual is not None), 'source-state-shape')
            if actual is not None: need(slot(actual) == slot(r), 'source-slot')
            claim = digest([row['state'], actual]); old = self._cuts.get(slot(r))
            if old and serial == old[0]: need(claim == old[1], 'source-equivocation')
            fresh = timely and (old is None or serial >= old[0])
            ready = ready and fresh and row['state'] == 'current' and actual == r
            if fresh:
                self._cuts[slot(r)] = (serial, claim)
                if actual is not None:
                    prior = self._bindings.get(key(actual)); need(prior is None or prior == actual['digest'], 'reference-rebind')
                    self._bindings[key(actual)] = actual['digest']
                    high = self._source_heads.get(slot(actual))
                    if high is not None and int(actual['revision']) < int(high['revision']): ready = False
                    else: self._source_heads[slot(actual)] = copy.deepcopy(actual)
            prior = self._bindings.get(key(r)); need(prior is None or prior == r['digest'], 'reference-rebind')
        return ready

    def _authorize(self, auth, q):
        if auth is None: return False
        self.schemas.check(auth, 'authorization'); r = auth['source']
        need(r['owner'] == 'BP03 Authorization Authority' and r['kind'] == 'authorization-decision' and
             r['id'] == self.config['owner_id'] and auth['command'] == digest(dict(config=self.config, request=q)), 'authorization-binding')
        need(auth['valid_from'] < auth['expires_at'], 'authorization-validity')
        claim = digest(auth); old = self._auth_claims.get(key(r)); need(old is None or old == claim, 'authorization-equivocation')
        self._auth_claims[key(r)] = claim
        stale = self._auth_head is not None and int(r['revision']) < int(self._auth_head['revision'])
        if not stale: self._auth_head = copy.deepcopy(r)
        return not stale and auth['outcome'] == 'permit' and auth['valid_from'] <= self._now < auth['expires_at']

    def _execute(self, envelope):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        prior = self._replays.get(q['idempotency'])
        if prior is not None:
            need(e.same(envelope, prior['envelope']), 'idempotency-payload-conflict'); return copy.deepcopy(prior['result'])
        need(len(self._history) < 32 and sum(len(canonical(x)) for x in self._history) + len(canonical(envelope)) <= 4194304, 'history-limit')
        need(q['issuer'] == self.config['owner'] and all(q[k] == self.config[k] for k in ('actor', 'scope', 'purpose')), 'request-owner-context')
        need(q['expected'] == self._head, 'expected-current'); need(q['now'] >= self._now, 'clock-rollback')
        need(q['inputs_digest'] == digest(dict(data=envelope['data'], cut=envelope['cut'])), 'request-inputs')
        self._now = q['now']; self._receipt = None; self._inspection = None
        authorized = self._authorize(envelope['authorization'], q) if action != 'inspect' else False
        applied = False; changed = False; publication = None; status = 'unresolved'
        if action in ('issue', 'replace'):
            need((action == 'issue') == (self._decision is None), 'expected-absence')
            data = envelope['data']; required = validate_data(data, self.config, self.schemas)
            saved = copy.deepcopy((self._bindings, self._cuts, self._source_heads))
            current = self._current(envelope['cut'], required)
            evaluated = outcome(data, self._now, current)
            if authorized:
                subject = s.subject_ref(data['kernel'], self.schemas.subject)
                # Re-freeze needs a new exact baseline, even after revoke/invalidation.
                if evaluated == 'frozen':
                    need(subject not in self._frozen_subjects, 'new-baseline-required')
                    self._frozen_subjects.append(copy.deepcopy(subject))
                payload = dict(kernel=subject, target_declaration=data['kernel']['content']['target_declaration'],
                    qualified_targets=[], gate=data['gate'], policy=data['policy'], outcome=evaluated,
                    reason=data['reason'], actor=q['actor'], scope=q['scope'], purpose=q['purpose'],
                    idempotency=q['idempotency'], payload_digest=q['inputs_digest'], expected=q['expected'],
                    previous=self._decision, observed_at=self._now,
                    expires_at=min([data['expires_at']] +
                        ([data['gate']['result']['payload']['expires_at']] if data['gate'] else []) +
                        ([data['policy']['payload']['expires_at']] if data['policy'] else [])))
                self._decision = self._store(record('kernel-freeze-decision', digest([digest(self.config), q['idempotency']]), payload))
                self._data = copy.deepcopy(data); self._invalidated = False
                applied = changed = True; status = evaluated
            else: self._bindings, self._cuts, self._source_heads = saved
        elif action == 'revoke':
            self.schemas.check(envelope['data'], 'revoke_data')
            need(envelope['cut'] is None and envelope['data']['decision'] == self._decision and self._decision is not None, 'revoke-current')
            if authorized:
                self._invalidated = True; applied = changed = True
        else:
            need(envelope['authorization'] is None, 'inspection-not-authorization')
            self.schemas.check(envelope['data'], 'inspect_data')
            need(self._decision is not None and envelope['data']['decision'] == self._decision, 'inspect-current')
            data = copy.deepcopy(self._data); data['gate'] = envelope['data']['gate']
            if data['gate'] is not None:
                need(self._data['gate'] is not None and data['gate']['result'] == self._data['gate']['result'], 'inspection-result-binding')
            required = validate_data(data, self.config, self.schemas)
            current = self._current(envelope['cut'], required)
            old = self._records[key(self._decision)]['payload']['outcome']
            evaluated = outcome(data, self._now, current)
            status = old if not self._invalidated and evaluated == old else 'unresolved'
            if old == 'frozen' and status != 'frozen' and not self._invalidated:
                self._invalidated = True; changed = True
            self._inspection = copy.deepcopy(data)
        if changed:
            self._head = self._store(record('kernel-freeze-disposition', self.config['owner_id'],
                dict(previous=self._head, decision=self._decision, disposition='invalidated' if self._invalidated else 'current'),
                str(int(self._head['revision']) + 1 if self._head else 1)))
            publication = self._store(record('kernel-freeze-publication-intent', digest([digest(self.config), q['idempotency']]),
                dict(head=self._head, decision=self._decision, activations=[], disposition='narrow-and-reconcile' if self._invalidated else 'publish', delivery='untransported')))
        if action == 'inspect':
            self._receipt = self._store(record('kernel-freeze-consumption', digest([digest(self.config), q['idempotency']]),
                dict(head=self._head, decision=self._decision, status=status, observed_at=self._now, activations=[])))
        result = dict(applied=applied, head=self._head, decision=self._decision, status=status,
                      activations=[], publication=publication, receipt=self._receipt, **NO_GRANTS)
        self._history.append(copy.deepcopy(envelope))
        self._replays[q['idempotency']] = dict(envelope=copy.deepcopy(envelope), result=copy.deepcopy(result))
        return result

    def _live(self, data, now, adapter, receipt, sources, live):
        proof = data['gate']
        if proof is None: return
        need(type(adapter) is v.GateAdapter, 'live-gate-adapter')
        need(all(adapter.model.config[k] == self.config[k] for k in ('actor', 'scope', 'purpose')), 'gate-consumer-context')
        expected = gate_projection(adapter, receipt, now, sources, **live)
        need(expected == proof, 'fresh-gate-projection')
        need(adapter.model.config['subject'] == s.subject_ref(data['kernel'], self.schemas.subject), 'gate-kernel-subject')

    def apply(self, envelope, *, adapter=None, receipt=None, sources=None, live=None, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); self.schemas.check(envelope, 'envelope'); q = envelope['request']
        if q['idempotency'] not in self._replays and q['action'] in ('issue', 'replace', 'inspect'):
            if q['action'] == 'inspect':
                need(self._data is not None, 'inspect-current')
                data = copy.deepcopy(self._data); data['gate'] = envelope['data'].get('gate')
            else: data = envelope['data']
            validate_data(data, self.config, self.schemas)
            self._live(data, q['now'], adapter, receipt, sources, {} if live is None else live)
        staged = copy.deepcopy(self); result = staged._execute(envelope)
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return copy.deepcopy(result)

    def consume(self, receipt, now, *, adapter=None, gate_receipt=None, sources=None, live=None):
        self._integrity(); self.schemas.check(now, 'time')
        need(receipt is not None and receipt == self._receipt and now == self._now and not self._invalidated, 'fresh-consumption')
        self._live(self._inspection, now, adapter, gate_receipt, sources, {} if live is None else live)
        row = self._records[key(receipt)]['payload']
        need(row['head'] == self._head and row['decision'] == self._decision, 'consumption-binding')
        return dict(decision=self._decision, status=row['status'], activations=[], **NO_GRANTS)


if __name__ == '__main__':
    import sys, json
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_freeze_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
