#!/usr/bin/env python3
"""CT07 detached fixture conformance. No live authority, effects or persistence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
reuse = launcher.load_checked('_ct07_lineage_helper', ROOT.parent / 'lineage_v1/validate_lineage.py', launcher.HELPER_SHA)
common, reject, Rejection = reuse.common, reuse.reject, reuse.Rejection
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource

NATIVE = ('source', 'cut', 'precedence', 'target', 'context', 'workspace', 'execution',
          'effects', 'checkpoint', 'migration', 'event', 'snapshot', 'predicate')
REF_KEYS = {'kind', 'id', 'revision', 'digest'}
SOURCE_SPEC = (('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Context and Conversation', '## Closed execution-state semantics'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Artifact identity lineage lifecycle and eligibility', '## Skill package content identity and classification'), ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Classification and handling', '## Retention, hold, and deletion'), ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Content safety and confused-deputy boundary', '## Skill safety predicate'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Provider convergence, delivery, and migration', '## Observability policy and telemetry non-authority'))


def digest(value):
    return 'sha256:' + hashlib.sha256(common.canonical_json(value)).hexdigest()


def record(kind, identity, payload, revision='1'):
    body = {'kind': kind, 'id': identity, 'revision': revision, 'payload': copy.deepcopy(payload)}
    return {'ref': {k: body[k] for k in ('kind', 'id', 'revision')} | {'digest': digest(body)},
            'payload': copy.deepcopy(payload)}


def key(ref):
    return ref['kind'], ref['id'], ref['revision']


def slot(ref):
    return ref['kind'], ref['id']


def need(condition, code):
    if not condition: reject('semantic', code)


def walk_refs(value):
    if type(value) is dict:
        if set(value) == REF_KEYS:
            yield value
        else:
            # Fixed JCS member order; wire object insertion order has no meaning.
            for k in sorted(value, key=lambda k: k.encode('utf-16be')):
                yield from walk_refs(value[k])
    elif type(value) is list:
        for child in value: yield from walk_refs(child)


def labels(value):
    if type(value) is dict:
        if set(value) == REF_KEYS:
            common.identity_parts(['ct07.fixture', value['kind'], value['id'], value['revision']])
        if set(value) == {'business', 'client', 'tenant', 'principal'}:
            for child in value.values(): common.identity_parts(['ct07.fixture', 'lineage', child])
        for k, child in value.items():
            if k in ('role', 'mode', 'id', 'unit', 'idempotency', 'target_id') and type(child) is str:
                common.identity_parts(['ct07.fixture', k, child])
            if k in ('roles', 'modes', 'selected', 'omitted', 'retained'):
                for label in child: common.identity_parts(['ct07.fixture', k, label])
            labels(child)
    elif type(value) is list:
        for child in value: labels(child)


def no_retrieve(uri):
    raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, path=ROOT / 'schemas/context.schema.json'):
        data = common.read_json(path)
        need(data.get('$id') == 'urn:veronica:ct07:unissued:context' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def check(value):
            if type(value) is dict:
                need(not any(k in value for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'unknown-schema-check')
                if '$ref' in value:
                    need(value['$ref'].startswith('#/$defs/') and value['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in value.values(): check(child)
            elif type(value) is list:
                for child in value: check(child)
        check(data)
        Draft202012Validator.check_schema(data)
        registry = Registry(retrieve=no_retrieve).with_resource(data['$id'], Resource.from_contents(data))
        self.validator = Draft202012Validator(data, registry=registry)

    def check(self, value, definition='envelope'):
        common.json_value(value)
        need(definition in self.validator.schema['$defs'], 'unknown-shape')
        v = self.validator.evolve(schema={'$ref': 'urn:veronica:ct07:unissued:context#/$defs/' + definition})
        if next(v.iter_errors(value), None) is not None: reject('shape', 'schema')
        labels(value)


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode('utf-8')
        expected.append({'member': name, 'sha256': sha, 'start': start, 'end': end,
                         'content': start + text.split(start, 1)[1].split(end, 1)[0]})
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')


class Database:
    """An exact supplied fixture cut, not an issuer or historical trust resolver."""
    def __init__(self, data, schemas):
        schemas.check(data, 'database')
        self.records, self.current, self.bindings = {}, {}, {}
        self.data = copy.deepcopy(data)
        for r in self.data['records']:
            ref = r['ref']
            need(record(ref['kind'], ref['id'], r['payload'], ref['revision']) == r, 'record-digest')
            need(key(ref) not in self.records, 'duplicate-record')
            self.records[key(ref)] = r
        self.bind(data)
        for ref in self.data['current']:
            self.resolve(ref)
            need(slot(ref) not in self.current, 'multiple-current')
            self.current[slot(ref)] = ref

    def bind(self, value):
        for ref in walk_refs(value):
            k = key(ref)
            need(k not in self.bindings or self.bindings[k] == ref['digest'], 'reference-rebind')
            self.bindings[k] = ref['digest']

    def resolve(self, ref, kind=None, current=False):
        need(kind is None or ref['kind'] == kind, 'reference-kind')
        r = self.records.get(key(ref))
        need(r is not None and r['ref'] == ref, 'unresolved-reference')
        if current: need(self.current.get(slot(ref)) == ref, 'stale-reference')
        return copy.deepcopy(r['payload'])

    def closure(self, value):
        ordered, visited, active = [], set(), set()
        def visit(ref):
            k = key(ref)
            need(k not in active, 'reference-cycle')
            if k in visited: return
            ordered.append(copy.deepcopy(ref)); visited.add(k)
            if ref['kind'] in NATIVE:
                body = self.resolve(ref)
                active.add(k)
                for child in walk_refs(body): visit(child)
                active.remove(k)
        for ref in walk_refs(value): visit(ref)
        return ordered


BASE_ROLES = [('source-cuts', 'BP01'), ('classification', 'BP03'), ('privacy', 'BP03'),
              ('lifecycle', 'BP03'), ('export', 'BP03'), ('content-safety', 'BP03'), ('interpretation', 'BP03')]


def roles(request):
    op = request['operation']
    extra = {'consume': [('target-selection', 'BP02'), ('capacity-measurement', 'BP01'),
                         ('quality', 'BP01'), ('non-expansion', 'BP01')],
             'read': [('workspace-identities', 'BP01'), ('sharing', 'BP03')],
             'fork': [('workspace-identities', 'BP01'), ('sharing', 'BP03'), ('non-expansion', 'BP01')],
             'merge': [('workspace-identities', 'BP01'), ('sharing', 'BP03'), ('merge-policy', 'BP01')],
             'recover': [('execution-binding', 'BP01'), ('recovery', 'BP01'), ('fencing', 'BP04')],
             'reconnect': [('projection', 'BP01'), ('stream-reconciliation', 'BP04')]}[op]
    if op == 'recover' and request['migration_required']: extra += [('migration', 'BP04')]
    return BASE_ROLES + extra + [('handling', 'BP03'), ('authorization', 'BP03')]


def proofs(db, request, refs, dependencies):
    required = roles(request)
    need(len(refs) == len(required) and len({slot(r) for r in refs}) == len(refs), 'predicate-closure')
    need(not any(r in dependencies for r in refs), 'predicate-self-dependency')
    prior = []
    for ref, (role, issuer) in zip(refs, required):
        p = db.resolve(ref, 'predicate', current=True)
        need((p['role'], p['issuer']) == (role, issuer), 'predicate-owner')
        need(p['request_digest'] == digest(request), 'predicate-request')
        need(p['inputs_digest'] == digest(dependencies) and p['upstream'] == prior, 'predicate-inputs')
        need(p['outcome'] == 'permit', 'predicate-' + p['outcome'])
        prior.append(ref)


def same_tenant(left, right):
    return all(left[k] == right[k] for k in ('business', 'client', 'tenant'))


def partition(all_ids, kept, omitted):
    need(len(all_ids) == len(set(all_ids)), 'duplicate-unit')
    need(len(kept) == len(set(kept)) and len(omitted) == len(set(omitted)), 'duplicate-coverage')
    need(not set(kept) & set(omitted) and set(kept) | set(omitted) == set(all_ids), 'coverage-loss')
    need(kept == [i for i in all_ids if i in kept] and omitted == [i for i in all_ids if i in omitted], 'coverage-order')


def source(db, ref, precedence=None, seen=None):
    seen = set() if seen is None else seen
    need(key(ref) not in seen, 'source-cycle')
    seen = seen | {key(ref)}
    p = db.resolve(ref, 'source')
    ids = [u['id'] for u in p['units']]
    need(len(set(ids)) == len(ids), 'duplicate-unit')
    output = p['origin'] in ('model', 'tool', 'provider')
    need((p['invocation'] is not None) == output and (p['completeness'] != 'not-output') == output, 'output-provenance')
    if p['origin'] == 'memory': need(p['session'] is not None, 'memory-session')
    if precedence is not None: need(p['role'] in precedence['roles'], 'unknown-role')
    derivation = p['derivation']
    if derivation is None: return p, 0
    need(len({key(r) for r in derivation['sources']}) == len(derivation['sources']), 'duplicate-source')
    need([c['source'] for c in derivation['coverage']] == derivation['sources'], 'derivation-coverage')
    depths = []
    for parent_ref, cover in zip(derivation['sources'], derivation['coverage']):
        parent, depth = source(db, parent_ref, precedence, seen)
        depths.append(depth)
        need(same_tenant(parent['lineage'], p['lineage']), 'source-lineage')
        partition([u['id'] for u in parent['units']], cover['retained'], cover['omitted'])
        if derivation['loss'] == 'lossless': need(not cover['omitted'], 'false-lossless')
        if precedence is not None:
            need(precedence['roles'].index(p['role']) >= precedence['roles'].index(parent['role']), 'precedence-expansion')
    need(int(derivation['depth']) == max(depths) + 1, 'derivation-depth')
    if precedence is not None: need(int(derivation['depth']) <= int(precedence['max_depth']), 'depth-limit')
    need(len(derivation['operations']) == len(set(derivation['operations'])), 'duplicate-operation')
    # Text fidelity/trust/constraint preservation is deliberately an exact owner oracle,
    # not inferred from text equality or a representation's MIME label.
    return p, int(derivation['depth'])


def cut(db, ref):
    p = db.resolve(ref, 'cut')
    need(len({key(r) for r in p['sources']}) == len(p['sources']), 'duplicate-source')
    for r in p['sources']:
        s, _ = source(db, r)
        need(same_tenant(p['lineage'], s['lineage']), 'cut-lineage')
    return p


def context(db, ref):
    p = db.resolve(ref, 'context')
    selected = cut(db, p['cut'])
    policy = db.resolve(p['precedence'], 'precedence', current=True)
    target = db.resolve(p['target'], 'target', current=True)
    need(len(set(policy['roles'])) == len(policy['roles']) and len(set(policy['modes'])) == len(policy['modes']), 'policy-duplicates')
    need(target['mode'] in policy['modes'], 'unknown-mode')
    need(same_tenant(selected['lineage'], p['lineage']), 'context-lineage')
    need([e['source'] for e in p['entries']] == selected['sources'], 'context-cut')
    priorities, total = [], 0
    for entry in p['entries']:
        s, _ = source(db, entry['source'], policy)
        priorities.append(policy['roles'].index(s['role']))
        need(s['representation'] == target['representation'], 'representation-mismatch')
        partition([u['id'] for u in s['units']], entry['selected'], entry['omitted'])
        need(int(entry['measured']) <= int(entry['allocated']), 'allocation-underflow')
        total += int(entry['allocated'])
    need(priorities == sorted(priorities), 'precedence-order')
    need(p['unit'] == target['unit'] and total <= int(target['limit']), 'capacity-overflow')
    return {'context': ref, 'source_cut': p['cut'], 'capacity_used': str(total),
            'output_completeness_inferred': False}


def execution(db, ref):
    p = db.resolve(ref, 'execution')
    need((p['phase'] == 'closed') == (p['outcome'] is not None), 'execution-outcome')
    need((p['lease'] is None) == (p['fencing'] is None), 'execution-fencing-pair')
    return p


def workspace(db, ref, current=False):
    p = db.resolve(ref, 'workspace', current=current)
    c = cut(db, p['cut'])
    need(same_tenant(p['lineage'], c['lineage']), 'workspace-cut-lineage')
    return p


def recovery(db, request):
    cp_ref = request['checkpoint']; cp = db.resolve(cp_ref, 'checkpoint')
    original = execution(db, cp['source'])
    suspended = execution(db, request['suspended'])
    db.resolve(request['suspended'], current=True)
    need(original['phase'] == 'suspending' and suspended['phase'] == 'suspended', 'checkpoint-phases')
    need(suspended['predecessor'] == cp['source'] and suspended['checkpoint'] == cp_ref, 'checkpoint-run-binding')
    need(slot(cp['source']) == slot(request['suspended']) and cp['lineage'] == original['lineage'] == suspended['lineage'], 'checkpoint-lineage')
    need(original['workorder'] == suspended['workorder'], 'checkpoint-workorder')
    for name in ('context', 'history', 'workspace'):
        need(cp[name] == original[name] == suspended[name], 'checkpoint-source-' + name)
        current_ref = request[name]
        need((current_ref is None) == (cp[name] is None), 'recovery-absence-' + name)
        if current_ref is not None:
            body = db.resolve(current_ref, current=True)
            need(same_tenant(cp['lineage'], body['lineage']), 'recovery-lineage')
            if name == 'context': context(db, current_ref)
            elif name == 'history': cut(db, current_ref)
            else: workspace(db, current_ref, current=True)
    need(cp['old_lease'] == original['lease'] == suspended['lease'] and cp['old_fencing'] == original['fencing'] == suspended['fencing'], 'checkpoint-old-owner')
    need(original['ownership'] == suspended['ownership'], 'checkpoint-ownership')
    need(int(request['ownership']) > int(original['ownership'] or '0'), 'stale-ownership')
    for old, fresh in ((cp['old_lease'], request['lease']), (cp['old_fencing'], request['fencing'])):
        need(old is None or key(old) != key(fresh), 'stale-fencing')
    need((cp['provider'] is None) == (request['provider'] is None), 'provider-applicability')
    need(cp['provider_checkpoint'] is None or cp['provider'] is not None, 'provider-checkpoint-binding')
    if request['migration_required']:
        m = db.resolve(request['migration'], 'migration', current=True) if request['migration'] is not None else None
        need(m is not None and m['outcome'] == 'succeeded' and m['reconciled'], 'migration-unresolved')
        need((m['source_provider'], m['target_provider'], m['checkpoint'], m['source_cut'], m['lease'], m['fencing']) ==
             (cp['provider'], request['provider'], cp_ref, cp['context'], request['lease'], request['fencing']), 'migration-binding')
    else:
        need(request['migration'] is None and request['provider'] == cp['provider'], 'migration-required')
    effects = db.resolve(cp['effects'], 'effects')
    need(len({key(r) for r in effects['pending'] + effects['reconciled']}) == len(effects['pending'] + effects['reconciled']), 'effect-coverage')
    return {'checkpoint': cp_ref, 'pending_effects': effects['pending'], 'continuation_applied': False,
            'resend_authorized': False, 'usage_inferred': False, 'terminal_inferred': False}


def reconnect(db, request):
    s = db.resolve(request['snapshot'], 'snapshot', current=True)
    visible = {}
    for r in s['sources']:
        p = execution(db, r)
        need(same_tenant(p['lineage'], s['lineage']), 'snapshot-lineage')
        need(slot(r) not in visible, 'snapshot-duplicate-source')
        visible[slot(r)] = r
    if s['last_event'] is None:
        need(s['sequence'] == '0', 'snapshot-anchor')
    else:
        anchor = db.resolve(s['last_event'], 'event')
        need((anchor['stream'], anchor['sequence'], anchor['projection'], anchor['retention']) ==
             (s['stream'], s['sequence'], s['projection'], s['retention']), 'snapshot-anchor')
        need(anchor['source'] in s['sources'], 'snapshot-anchor-source')
    cursor = request['cursor']
    need(cursor['stream'] == s['stream'], 'cursor-stream')
    gap = cursor['sequence'] != s['sequence'] or cursor['event'] != s['last_event']
    sequence, prior, seen = int(s['sequence']), s['last_event'], set()
    for r in request['events']:
        if key(r) in seen: continue  # Exact duplicate only; Database forbids rebinding.
        e = db.resolve(r, 'event'); seen.add(key(r))
        need((e['stream'], e['projection'], e['retention']) == (s['stream'], s['projection'], s['retention']), 'event-stream-binding')
        p = execution(db, e['source'])
        need(same_tenant(s['lineage'], p['lineage']), 'event-lineage')
        if int(e['sequence']) != sequence + 1 or e['previous'] != prior:
            return {'observation': 'gap', 'snapshot': request['snapshot'], 'sources': list(visible.values()), 'gap_detected': True}
        if p['predecessor'] != visible.get(slot(e['source'])):
            return {'observation': 'gap', 'snapshot': request['snapshot'], 'sources': list(visible.values()), 'gap_detected': True}
        visible[slot(e['source'])] = e['source']; sequence += 1; prior = r
    return {'observation': 'converged-from-snapshot', 'snapshot': request['snapshot'],
            'sources': list(visible.values()), 'gap_detected': gap}


def validate(envelope, schemas=None):
    schemas = schemas or Schemas(); schemas.check(envelope)
    envelope = copy.deepcopy(envelope)
    db = Database(envelope['database'], schemas)
    db.bind(envelope)
    request = envelope['request']; deps = db.closure(request)
    proofs(db, request, envelope['proofs'], deps)
    op = request['operation']
    if op == 'consume': result = context(db, request['subject'])
    elif op == 'recover': result = recovery(db, request)
    elif op == 'reconnect': result = reconnect(db, request)
    else: reject('semantic', 'workspace-requires-model')
    return copy.deepcopy(result | {'fixture_conformant': True, 'operation_authorized': False,
                                  'platform_gate': False, 'execution_state_changed': False})


class WorkspaceModel:
    """Synthetic current-head CAS, not a state store or a durable transaction proof."""
    def __init__(self, database, schemas=None):
        self.schemas = schemas or Schemas(); db = Database(database, self.schemas)
        self._heads = {}
        for r in db.current.values():
            if r['kind'] == 'workspace':
                workspace(db, r, current=True); self._heads[r['id']] = copy.deepcopy(r)
        self._records = [r for r in db.data['records'] if r['ref']['kind'] == 'workspace']
        self._workspace_ids = {r['ref']['id'] for r in self._records}
        initial_refs = db.closure([r['ref'] for r in self._records])
        self._bindings = {key(r): r['digest'] for r in initial_refs}
        self._replays = {}

    def snapshot(self):
        return copy.deepcopy({'heads': self._heads, 'records': self._records})

    def apply(self, envelope):
        self.schemas.check(envelope); envelope = copy.deepcopy(envelope)
        q = envelope['request']; need(q['operation'] in ('read', 'fork', 'merge'), 'workspace-operation')
        old = self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0] == digest(q), 'idempotency-conflict'); return copy.deepcopy(old[1])
        db = Database(envelope['database'], self.schemas); db.bind(envelope)
        identity_cut = sorted((r['ref'] for r in db.data['records'] if r['ref']['kind'] == 'workspace'),
                              key=lambda r: common.canonical_json(list(key(r))))
        need(q['identity_cut'] == identity_cut, 'workspace-identity-cut')
        deps = db.closure(q); proofs(db, q, envelope['proofs'], deps)
        accepted_bindings = {key(r): r['digest'] for r in deps + envelope['proofs']}
        for k, d in accepted_bindings.items():
            need(k not in self._bindings or self._bindings[k] == d, 'reference-rebind')
        src = workspace(db, q['source']); contributed = cut(db, q['contribution'])
        result_cut = cut(db, q['result_cut'])
        need(src['cut'] == q['contribution'], 'contribution-binding')
        need(same_tenant(src['lineage'], q['target_lineage']) and same_tenant(result_cut['lineage'], q['target_lineage']), 'cross-tenant-merge')
        observed_ids = self._workspace_ids | {r['id'] for r in q['identity_cut']}
        current = self._heads.get(q['target_id'])
        result = {'applied': False, 'head': current, 'disposition': q.get('outcome', 'read' if q['operation'] == 'read' else 'fork'),
                  'operation_authorized': False, 'platform_gate': False, 'execution_state_changed': False}
        fresh = None
        if q['operation'] == 'fork' and q['target_id'] in observed_ids:
            result['disposition'] = 'conflict'
        elif q['operation'] == 'read':
            need(q['source'] == current and q['expected'] == current and q['result_cut'] == src['cut'], 'read-head')
            result['disposition'] = 'read'
        elif q['operation'] == 'fork':
            if current is None and q['expected'] is None:
                need(q['result_cut'] == src['cut'], 'fork-expansion')
                fresh = record('workspace', q['target_id'], {'lineage': q['target_lineage'], 'cut': q['result_cut'],
                               'predecessor': None, 'fork': q['source'], 'decision': envelope['proofs'][[r[0] for r in roles(q)].index('merge-policy' if q['operation'] == 'merge' else 'source-cuts')], 'publication': q['idempotency']})
            else: result['disposition'] = 'conflict'
        elif current != q['expected'] or current is None:
            result['disposition'] = 'conflict'
        elif q['outcome'] == 'merged':
            target = workspace(db, current)
            need(same_tenant(target['lineage'], q['target_lineage']), 'target-lineage')
            need(target['lineage'] == q['target_lineage'], 'target-owner-drift')
            target_cut = cut(db, target['cut'])
            union = copy.deepcopy(target_cut['sources'])
            for r in contributed['sources']:
                if r not in union: union.append(r)
            need(result_cut['sources'] == union, 'merge-coverage')
            fresh = record('workspace', q['target_id'], {'lineage': q['target_lineage'], 'cut': q['result_cut'],
                           'predecessor': current, 'fork': target['fork'], 'decision': envelope['proofs'][[r[0] for r in roles(q)].index('merge-policy' if q['operation'] == 'merge' else 'source-cuts')], 'publication': q['idempotency']}, str(int(current['revision']) + 1))
        if fresh is not None:
            self.schemas.check(fresh, 'record')
            for r in walk_refs(fresh):
                k, d = key(r), r['digest']
                need(k not in accepted_bindings or accepted_bindings[k] == d, 'successor-rebind')
                need(k not in self._bindings or self._bindings[k] == d, 'successor-rebind')
                accepted_bindings[k] = d
            self._heads[q['target_id']] = fresh['ref']; self._records.append(fresh)
            result.update(applied=True, head=fresh['ref'], disposition='forked' if q['operation'] == 'fork' else 'merged')
            observed_ids.add(q['target_id'])
        self._workspace_ids = observed_ids
        self._bindings.update(accepted_bindings)
        self._replays[q['idempotency']] = digest(q), copy.deepcopy(result)
        return copy.deepcopy(result)


def self_test():
    check_source()
    import sys
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_context_contract import check_fixtures
    print(json.dumps(check_fixtures(), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args(); self_test()
