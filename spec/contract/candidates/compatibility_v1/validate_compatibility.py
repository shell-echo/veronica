#!/usr/bin/env python3
"""CT54 conditional stable-support consumption; no operational permission."""
import copy
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
f = launcher.load_checked('_ct54_freeze', ROOT.parent / 'freeze_v1/validate_freeze.py',
    '6a289e155ac03c9e1dda0cd997e2e6fde531c8ab38628e86f5e9cc47c5188726')
for name, sha in (
    ('schemas/freeze.schema.json', 'fdbef2daf3c0a473ca9adad9238d4386bfd6214caa146463cdc2203ea2d1d8c9'),
    ('run.py', 'cb71652eb2a3ad0158c75a81dcdd7e4e6f21dac1c970de3c2b013eb58ab41d81'),
    ('catalog.json', '3cf614265e79aaebb11fa6dea3c4eb303b3c0c1318f63a7cd643f0fea51eb382')):
    launcher.checked(f.ROOT / name, sha)
need, Rejection, canonical, digest, ordered, unique, key, slot, source_refs = (
    f.need, f.Rejection, f.canonical, f.digest, f.ordered, f.unique, f.key, f.slot, f.source_refs)
ENCODING = 'veronica-ct54-compatibility-jcs-v1'
OWNER = 'BP05 Kernel baseline authority'
ASSESSOR = 'Contract compatibility authority'
NO_GRANTS = dict(f.NO_GRANTS)
SOURCE_SPEC = (
    ('12_EXTENSION_AND_KERNEL_FREEZE.md', '## Freeze eligibility is not activation', '## Formal activation, deployment and production'),
    ('00_ARCHITECTURE_BASELINE.md', '## Contract stability boundary', '## Downstream ownership and explicit non-decisions'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', '## Compatible evolution', '## Classification non-grant boundary'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', '## Authorization lineage and contraction', '## Approval and control boundary'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', '## Platform events and operability', '## Observability policy and telemetry non-authority'),
) + tuple(('DECISIONS.md', '<!-- ADR-CANONICAL-START:' + a + ' -->', '<!-- ADR-CANONICAL-END:' + a + ' -->')
          for a in ('ADR-BP00-002-R2', 'ADR-BP02-001-R1', 'ADR-BP04-007-R1', 'ADR-BP05-003-R1'))


def check_source():
    f.check_source(); launcher.blueprint_check()
    catalog = f.common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'source-catalog')
    for row, (name, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        need((row['member'], row['start'], row['end']) == (name, start, end), 'source-selection')
        text = launcher.checked(launcher.BLUEPRINT / name, row['sha256']).decode()
        need(text.count(start) == text.count(end) == 1, 'source-section')
        need(row['content'] == start + text.split(start, 1)[1].split(end, 1)[0], 'source-projection')


class Schemas:
    def __init__(self):
        self.up = f.Schemas()
        schema = f.common.read_json(ROOT / 'schemas/compatibility.schema.json')
        need(schema.get('$schema') == f.common.DIALECT and schema.get('$id') ==
             'urn:veronica:ct54:unissued:compatibility', 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in schema['$defs'], 'schema-reference')
                for value in x.values(): inspect(value)
            elif type(x) is list:
                for value in x: inspect(value)
        inspect(schema); f.c.Draft202012Validator.check_schema(schema)
        self.validator = f.c.Draft202012Validator(schema, registry=f.c.Registry(
            retrieve=f.c.no_retrieve).with_resource(schema['$id'], f.c.Resource.from_contents(schema)))

    def check(self, value, name):
        need(len(canonical(value)) <= 1048576, 'input-size')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + name})
        need(next(validator.iter_errors(value), None) is None, 'schema-' + name)
        def walk(x):
            if type(x) is dict:
                for k, v in x.items():
                    if k in ('id', 'owner', 'revision', 'issuer') and type(v) is str:
                        f.common.identity_parts(['ct54', k, v]); need(v not in ('*', 'latest', 'current'), 'implicit-identity')
                    walk(v)
            elif type(x) is list:
                for v in x: walk(v)
        walk(value)


def record(kind, owner, identity, payload, revision='1'):
    ident = dict(kind=kind, owner=owner, id=identity, revision=revision)
    return dict(ref=dict(ident, digest=digest(dict(encoding=ENCODING, identity=ident, payload=payload))),
                payload=copy.deepcopy(payload))


def kind(reference, expected, owner=None):
    need(reference.get('kind') == expected and (owner is None or reference['owner'] == owner), 'reference-role')


def references(value):
    """Immutable closure can contain multiple revisions; no same-key rebinding."""
    rows = {}
    for r in f.g.refs(value):
        k = key(r); need(k not in rows or rows[k] == r, 'source-reference-conflict'); rows[k] = r
    return ordered(list(rows.values()))


def support_policy(identity, payload, revision='1', schemas=None):
    """Content only; its existence does not authenticate the named source owner."""
    schemas = schemas or Schemas(); schemas.check(payload, 'support')
    schemas.up.subject.check(payload['contract'], 'subject_ref')
    need(payload['contract']['branch'] == 'ContractRevision', 'support-contract')
    need(payload['valid_from'] <= payload['deprecates_at'] < payload['expires_at'], 'support-window')
    for field, expected in (('upgrade', 'upgrade-policy'), ('retirement', 'retirement-policy')): kind(payload[field], expected)
    for field, expected in (('runtime_classes', 'runtime-class'), ('environment_classes', 'environment-class')):
        unique(payload[field])
        for r in payload[field]: kind(r, expected)
    predecessors = payload['predecessors']; unique(predecessors)
    for p in predecessors: schemas.up.subject.check(p, 'subject_ref')
    need((payload['mode'] == 'first') == (predecessors == []), 'baseline-predecessors')
    kind(payload['rule'], 'first-baseline-rule' if payload['mode'] == 'first' else 'supported-predecessor-rule')
    for name, r in payload['obligations'].items(): kind(r, name + '-obligation')
    unique(payload['surfaces'])
    need(len({slot(x['surface']) for x in payload['surfaces']}) == len(payload['surfaces']), 'surface-identity')
    for x in payload['surfaces']:
        # r27 names no public Port/Profile. This consumer cannot manufacture one.
        need(x['tier'] == 'application_facing_stable', 'stable-tier-zero-public-targets')
        kind(x['surface'], 'application-surface'); kind(x['revision'], 'application-surface-revision')
        kind(x['errors'], 'error-policy')
        unique(x['relations']); pairs = set()
        for relation in x['relations']:
            need(relation['predecessor'] in predecessors, 'relation-predecessor')
            kind(relation['source'], 'application-surface-revision')
            kind(relation['decision'], 'compatibility-decision', ASSESSOR)
            for field in ('migration', 'coexistence', 'rollback'): kind(relation[field], field + '-policy')
            unique(relation['affected_boundaries'])
            for r in relation['affected_boundaries']: kind(r, 'affected-authority-boundary')
            pair = (canonical(relation['predecessor']), relation['direction'])
            need(pair not in pairs, 'relation-ambiguity'); pairs.add(pair)
        need(ordered(list({canonical(x['predecessor']): x['predecessor'] for x in x['relations']}.values())) == predecessors,
             'supported-predecessor-coverage')
    row = record('support-policy', OWNER, identity, payload, revision); schemas.check(row, 'policy')
    references(row)
    return row


def validate_binding(policy, kernel, schemas):
    schemas.check(policy, 'policy'); r, p = policy['ref'], policy['payload']
    need(policy == support_policy(r['id'], p, r['revision'], schemas), 'support-integrity')
    reference = f.s.subject_ref(kernel, schemas.up.subject); need(reference['branch'] == 'KernelBaselineRevision', 'kernel-branch')
    body = kernel['content']
    need(body['support'] == r and all(body[k] == p[k] for k in
         ('contract', 'upgrade', 'retirement', 'runtime_classes', 'environment_classes')), 'support-kernel-binding')
    need(body['target_declaration'] == f.s.target_declaration() and body['qualified_candidates'] == [], 'zero-public-targets')
    need(reference not in p['predecessors'], 'self-predecessor')
    return reference


def request_inputs(policy, request, schemas):
    """Shape/context validation and the exact obligation set; no fresh-use proof."""
    schemas.check(request, 'request'); p = policy['payload']
    matches = [x for x in p['surfaces'] if x['surface'] == request['surface']]
    need(len(matches) == 1, 'unknown-surface'); surface = matches[0]
    need(request['tier'] == surface['tier'] and request['revision'] == surface['revision'], 'surface-revision-tier')
    required = list(p['obligations'].values()); relation = None
    if request['predecessor'] is None:
        need(request['source'] is None and request['action'] == 'use' and request['operation'] is None, 'absent-predecessor')
    else:
        matches = [x for x in surface['relations'] if x['predecessor'] == request['predecessor'] and
                   x['source'] == request['source'] and x['direction'] == request['direction']]
        need(len(matches) == 1, 'explicit-compatible-relation'); relation = matches[0]
        required.extend(relation[x] for x in ('migration', 'coexistence', 'rollback'))
        if request['action'] == 'use': need(request['operation'] is None, 'use-not-operational-change')
        else:
            op = request['operation']; need(op is not None, 'operation-required')
            need(op['source'] == request['predecessor'] and op['target'] == request['kernel'] and
                 op['source'] != op['target'] and op['action'] == request['action'], 'operation-chain')
            for field, expected, owner in (
                ('operation', 'operational-change', 'BP04 Platform Event and Operability Authority'),
                ('authorization', 'operation-authorization-decision', 'BP03 Authorization Authority'),
                ('fencing', 'fencing-token', 'BP04 Resource Authority'),
                ('checkpoint', 'operation-checkpoint', 'BP04 Platform Event and Operability Authority'),
                ('reconciliation', 'operation-reconciliation', 'BP04 Platform Event and Operability Authority')):
                kind(op[field], expected, owner)
            unique(op['boundaries']); need(len({slot(x['boundary']) for x in op['boundaries']}) == len(op['boundaries']), 'boundary-identity')
            need(ordered([x['boundary'] for x in op['boundaries']]) == relation['affected_boundaries'], 'affected-boundary-closure')
    return surface, relation, ordered(required)


def assessment_projection(identity, payload, revision='1', schemas=None):
    """Original protected assessment, not a caller-mintable permission."""
    schemas = schemas or Schemas(); schemas.check(payload, 'assessment_payload')
    schemas.up.lineage.check('scope', payload['scope']); kind(payload['purpose'], 'assessment-purpose')
    unique(payload['conditions'])
    need(len({slot(x['input']) for x in payload['conditions']}) == len(payload['conditions']), 'condition-identity')
    row = record('compatibility-assessment', ASSESSOR, identity, payload, revision)
    schemas.check(row, 'assessment'); source_refs(row)
    return row


def evaluate(policy, request, assessment, schemas=None):
    """Pure predicate, deliberately not a current consumption API."""
    schemas = schemas or Schemas(); schemas.check(policy, 'policy')
    r = policy['ref']
    need(policy == support_policy(r['id'], policy['payload'], r['revision'], schemas), 'support-integrity')
    surface, relation, required = request_inputs(policy, request, schemas)
    schemas.check(assessment, 'assessment'); r, a = assessment['ref'], assessment['payload']
    need(assessment == assessment_projection(r['id'], a, r['revision'], schemas), 'assessment-integrity')
    need(a['request_digest'] == digest(request), 'assessment-request')
    need(ordered([x['input'] for x in a['conditions']]) == required, 'obligation-closure')
    p = policy['payload']; now = request['now']; statuses = [x['status'] for x in a['conditions']]
    relations = [r['status'] for x in p['surfaces'] for r in x['relations']]
    op = request['operation']
    if a['observed_at'] != now or 'unresolved' in statuses or 'unknown' in relations:
        return 'unresolved'
    if op and (op['observed_at'] != now or op['authorization_status'] == 'unresolved' or op['fencing_status'] == 'unknown' or
               op['outcome'] == 'unknown' or any(x['outcome'] == 'unknown' for x in op['boundaries'])): return 'unresolved'
    if not p['valid_from'] <= now < p['expires_at']: return 'unresolved'
    if (request['runtime'] not in p['runtime_classes'] or request['environment'] not in p['environment_classes'] or
        'violated' in statuses or 'breaking' in relations): return 'unsupported'
    if op and (op['authorization_status'] != 'authorized' or op['fencing_status'] != 'current' or
               op['outcome'] != 'succeeded' or any(x['outcome'] != 'succeeded' for x in op['boundaries'])): return 'unsupported'
    return 'supported'


def policy_action(policy, status):
    """Declarative owner routing only; never performs an external action."""
    if status == 'unresolved': return 'block'
    if status == 'unsupported' and any(r['status'] == 'breaking' for s in policy['payload']['surfaces'] for r in s['relations']):
        return 'return-upstream'
    return {'supported': 'within-support-window', 'unsupported': 'reject', 'unresolved': 'block'}[status]


class Consumer:
    """One protected serial consumer bound to one exact Kernel/freeze chain.

    A fresh object cannot revive a revoked owner chain: each read calls CT53.
    The local stop is conservative and not a replacement for owner invalidation.
    """
    def __init__(self, policy, kernel, freeze, schemas=None):
        self.schemas = schemas or Schemas(); check_source()
        self._kernel = validate_binding(policy, kernel, self.schemas)
        self.schemas.check(freeze, 'ref'); kind(freeze, 'kernel-freeze-decision', f.OWNER)
        self._policy = copy.deepcopy(policy); self._freeze = copy.deepcopy(freeze)
        self._context_digest = digest([self._policy, self._kernel, self._freeze])
        self._now = 0; self._invalidated = False
        self._bindings = {}; self._cuts = {}; self._source_heads = {}

    @property
    def policy(self): return copy.deepcopy(self._policy)
    @property
    def kernel(self): return copy.deepcopy(self._kernel)
    @property
    def freeze(self): return copy.deepcopy(self._freeze)

    def _integrity(self):
        need(self._context_digest == digest([self._policy, self._kernel, self._freeze]), 'consumer-context-integrity')

    def disposition(self):
        self._integrity()
        return dict(kernel=copy.deepcopy(self.kernel), freeze=copy.deepcopy(self.freeze),
                    stopped=self._invalidated, continuation='narrow-and-reconcile' if self._invalidated else 'recheck-current-inputs',
                    delivery='untransported', cleanup_proven=False, **NO_GRANTS)

    def _current(self, cut, required, now):
        # Reuse CT53's exact bounded cut/high-water semantics, not its lifecycle.
        guard = object.__new__(f.Model)
        guard.schemas = self.schemas.up; guard._now = now
        guard._bindings, guard._cuts, guard._source_heads = copy.deepcopy((self._bindings, self._cuts, self._source_heads))
        ready = guard._current(cut, required)
        need(max(len(guard._bindings), len(guard._cuts), len(guard._source_heads)) <= 1024, 'consumer-source-limit')
        self._bindings, self._cuts, self._source_heads = guard._bindings, guard._cuts, guard._source_heads
        return ready

    def consume(self, request, assessment, cut, *, freeze_model, freeze_receipt, adapter, gate_receipt, sources, live):
        self._integrity()
        self.schemas.check(request, 'request'); need(request['kernel'] == self.kernel, 'consumer-kernel')
        need(request['now'] >= self._now, 'clock-rollback'); need(not self._invalidated, 'chain-invalidated')
        status = evaluate(self.policy, request, assessment, self.schemas)
        need(type(freeze_model) is f.Model, 'live-freeze-owner')
        a = assessment['payload']
        need(all(a[k] == freeze_model.config[k] for k in ('scope', 'purpose')), 'assessment-context')
        required = current_inputs(self.policy, request, assessment, self.freeze)
        current = self._current(cut, required, request['now']); self._now = request['now']
        if not current or status == 'unresolved':
            self._invalidated = True
            return dict(status='unresolved', policy_action=policy_action(self.policy, 'unresolved'), **self.disposition())
        try:
            fresh = freeze_model.consume(freeze_receipt, self._now, adapter=adapter, gate_receipt=gate_receipt, sources=sources, live=live)
            need(fresh['status'] == 'frozen' and fresh['decision'] == self.freeze, 'current-frozen-chain')
            need(freeze_model.resolve(self.freeze)['payload']['kernel'] == self.kernel, 'freeze-kernel')
            # This pinned snapshot is integrity-replayed CT51 state, not caller metadata.
            data = adapter.model.snapshot()['_data']
            frames = [x for x in data['predecessors'] if x['assessment']['definition']['payload']['gate'] == 'CompatibilityEvolutionGate']
            need(len(frames) == 1, 'compatibility-gate-frame')
            mapping = frames[0]['assessment']['mapping']['compatibility']; p = self.policy['payload']
            need(mapping is not None and mapping['state'] == p['mode'] and mapping['rule'] == p['rule'] and
                 p['predecessors'] == ([] if mapping['predecessor'] is None else [mapping['predecessor']]), 'gate-support-relation')
        except Exception:
            self._invalidated = True
            raise
        action = policy_action(self.policy, status)
        if action == 'return-upstream' or (status != 'supported' and (
                any(x['status'] != 'satisfied' for x in a['conditions']) or request['operation'] is not None)):
            self._invalidated = True
        return dict(status=status, policy_action=action,
                    deprecated=self._now >= self.policy['payload']['deprecates_at'], **self.disposition())


def current_inputs(policy, request, assessment, freeze):
    # Historical predecessor content is immutable, not a current trust grant.
    # Strip only those declared positions, never an arbitrary matching reference.
    p, q = copy.deepcopy(policy), copy.deepcopy(request)
    p['payload'].pop('predecessors')
    for surface in p['payload']['surfaces']:
        for relation in surface['relations']:
            relation.pop('predecessor'); relation.pop('source')
    q.pop('predecessor'); q.pop('source')
    if q['operation'] is not None: q['operation'].pop('source')
    return source_refs(dict(policy=p, request=q, assessment=assessment, freeze=freeze))


if __name__ == '__main__':
    import sys, json
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_compatibility_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
