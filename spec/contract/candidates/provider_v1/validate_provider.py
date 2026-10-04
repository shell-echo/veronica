#!/usr/bin/env python3
"""CT10 finite Provider reference/lifecycle consumer; never activates a Provider."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
CAP_ROOT = ROOT.parent / 'capability_v1'
CAP_PINS = {
    'run.py': 'e9084a732dae51b602f838cb62a41b783a40dcde4c27bd98b7f7ab8a9f2f8fad',
    'schemas/capability.schema.json': '8fd693983eb704fee6137165ad93471ccb8ca6c3258c75d46efc3f98c6332803',
    'validate_capability.py': 'a941b0ba5f674ec0e28a50bd66110336833efa3e46707b4c4bf9530c36602e67',
}
for name, sha in CAP_PINS.items():
    launcher.checked(CAP_ROOT / name, sha)
cap = launcher.load_checked('_ct10_capability', CAP_ROOT / 'validate_capability.py', CAP_PINS['validate_capability.py'])
c, common, need, Rejection = cap.c, cap.common, cap.need, cap.Rejection
NATIVE = ('provider-definition', 'external-provider-service', 'provider-binding', 'lifecycle', 'predicate')
SOURCE_SPEC = (
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Provider definition external service and binding references', '## Artifact identity lineage lifecycle and eligibility'),
    ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Common governed-decision rule', '## Module content and installation'),
    ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Provider configuration and activation', '## Skill lifecycle and interoperability'),
)
NO_GRANTS = dict(operation_authorized=False, activation_created=False, lease_created=False,
                 dispatch_created=False, resource_cleanup_proven=False, platform_gate=False)


def ordered(refs):
    return sorted(refs, key=lambda r: common.canonical_json(list(c.key(r))))


def capability_cut(data):
    # Each segment keeps the admitted primitive limit; this vector is bounded too.
    return c.digest({'records': [c.digest(r) for r in data['records']],
                     'current': c.digest(data['current']), 'lineage': c.digest(data['lineage'])})


def bounded(value, definition):
    if definition not in ('envelope', 'database'):
        common.json_value(value)
        return
    total = 0
    def shape(x, keys):
        need(type(x) is dict and set(x) == set(keys), 'container-shape')
    def charge(x):
        nonlocal total
        common.json_value(x)
        total += len(common.canonical_json(x))
        need(total <= 512 * 1024, 'envelope-size')
    def database(x, maximum, lineage=False):
        shape(x, ['records', 'current', 'lineage'] if lineage else ['records', 'current'])
        need(type(x['records']) is list and len(x['records']) <= maximum, 'record-count')
        for row in x['records']:
            charge(row)
        charge(x['current'])
        if lineage:
            charge(x['lineage'])
    if definition == 'database':
        database(value, 64)
    else:
        shape(value, ['database', 'capability', 'request', 'proofs', 'capability_proofs'])
        database(value['database'], 64)
        database(value['capability'], 128, True)
        for name in ['request', 'proofs', 'capability_proofs']:
            charge(value[name])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/provider.schema.json')
        need(data.get('$id') == 'urn:veronica:ct10:unissued:provider' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def check(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'unknown-schema-check')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values():
                    check(child)
            elif type(x) is list:
                for child in x:
                    check(child)
        check(data)
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)
        self.capability = cap.Schemas()

    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'unknown-schema')
        validator = self.validator.evolve(schema={'$ref': 'urn:veronica:ct10:unissued:provider#/$defs/' + definition})
        if next(validator.iter_errors(value), None) is not None:
            common.reject('shape', 'schema')
        c.labels(value)
        if definition == 'envelope':
            self.capability.check(value['capability'], 'database')
            if value['request']['operation'] == 'checkpoint.consume':
                self.capability.check(value['request']['checkpoint_request'], 'request')


class Database(c.Database):
    def __init__(self, data, capability, schemas):
        self.cap = cap.Database(capability, schemas.capability)
        super().__init__(data, schemas)
        need(all(c.key(r) in self.records for r in self.current.values()), 'provider-current-domain')
        self.bind(capability)
        cap.checkpoint_history(self.cap)

    def resolve(self, ref, kind=None, current=False):
        if c.key(ref) in self.records:
            return super().resolve(ref, kind, current)
        if ref['kind'] in cap.NATIVE:
            return self.cap.resolve(ref, kind, current)
        common.reject('semantic', 'unresolved-reference')

    def closure(self, value):
        result, seen, active = [], set(), set()
        def visit(ref):
            key = c.key(ref)
            need(key not in active, 'reference-cycle')
            if key in seen:
                return
            seen.add(key)
            result.append(copy.deepcopy(ref))
            if ref['kind'] in NATIVE or ref['kind'] in cap.NATIVE:
                body = self.resolve(ref)
                active.add(key)
                for child in c.walk_refs(body):
                    visit(child)
                active.remove(key)
        for ref in c.walk_refs(value):
            visit(ref)
        return result


def native_id(kind, identity):
    return common.canonical_json(['ct10.' + kind, list(c.slot(identity['owner'])), identity['local_name']]).decode()


def native(db, ref, kind, current=True):
    p = db.resolve(ref, kind, current=current)
    identity = p['identity']
    common.identity_parts([identity['namespace'], identity['owner']['id'], identity['local_name']])
    need(identity['local_name'] not in ('*', 'latest', 'current', 'all_current_profiles'), 'implicit-identity')
    need(ref['id'] == native_id(kind, identity), 'native-identity')
    return p


def explicit_set(values, code):
    encoded = [common.canonical_json(x) for x in values]
    need(len(set(encoded)) == len(encoded) and encoded == sorted(encoded), code)


def binding(db, ref):
    p = native(db, ref, 'provider-binding')
    definition = native(db, p['definition'], 'provider-definition')
    service = native(db, p['service'], 'external-provider-service')
    bound = cap.scope(db.cap, p['scope'])
    for parent in (definition, service):
        outer = cap.scope(db.cap, parent['scope'])
        db.cap.lineage.contraction(outer['value'], bound['value'])
    explicit_set(p['surfaces'], 'surface-set')
    surfaces = []
    for item in p['surfaces']:
        cap.binding(db.cap, item['binding'], item['surface'], p['scope'])
        cap.classification(db.cap, item['classification'], item['surface'])
        surfaces.append(common.canonical_json(item['surface']))
    need(len(set(surfaces)) == len(surfaces), 'duplicate-surface')
    explicit_set(p['configurations'], 'configuration-set')
    cap.unique(p['observations'])
    cap.unique(service['observations'])
    return p


def lifecycle_id(p):
    return 'ct10.lifecycle:' + c.digest({'binding': list(c.slot(p['binding'])),
        'scope': list(c.slot(p['scope'])), 'purpose': p['purpose']})


def history(db):
    refs = [r['ref'] for r in db.data['records'] if r['ref']['kind'] == 'lifecycle']
    groups, sources = {}, set()
    for ref in refs:
        p = db.resolve(ref, 'lifecycle')
        source = c.key(p['source_decision'])
        need(source not in sources, 'lifecycle-source-reuse')
        sources.add(source)
        need(ref['id'] == lifecycle_id(p), 'lifecycle-identity')
        original = native(db, p['binding'], 'provider-binding', current=False)
        need(p['scope'] == original['scope'], 'lifecycle-scope')
        need(p['current_inputs'] == db.closure(p['binding']), 'lifecycle-inputs')
        groups.setdefault(c.slot(ref), []).append(ref)
    for slot, chain in groups.items():
        previous = None
        for index, ref in enumerate(sorted(chain, key=lambda r: int(r['revision'])), 1):
            p = db.resolve(ref)
            need(ref['revision'] == str(index) and p['previous'] == previous, 'lifecycle-history-chain')
            previous = ref
        need(slot not in db.current or db.current[slot] == previous, 'lifecycle-history-head')
    return ordered(refs)


def roles(q):
    result = [('identity', 'BP02'), ('reference-inputs', 'BP02'), ('applicability', 'BP02')]
    if q['operation'] != 'binding.inspect':
        result += [('lifecycle', 'BP02'), ('configuration-inputs', 'BP02'), ('security', 'BP03'),
                   ('trust', 'BP03'), ('credential', 'BP03'), ('isolation', 'BP03'),
                   ('data', 'BP03'), ('authorization', 'BP03')]
    if q['operation'] == 'checkpoint.consume':
        result += [('checkpoint-composition', 'BP02')]
    return result


def unique_current_predicates(db, refs):
    """A selected permit cannot hide a conflicting current assertion for its role."""
    current = []
    for candidate in db.current.values():
        if candidate['kind'] == 'predicate':
            p = db.resolve(candidate, 'predicate')
            current.append(((p['issuer'], p['role'], p['request_digest']), candidate))
    for ref in refs:
        p = db.resolve(ref, 'predicate', current=True)
        key = (p['issuer'], p['role'], p['request_digest'])
        need([candidate for identity, candidate in current if identity == key] == [ref], 'ambiguous-predicate')


def proofs(db, q, refs):
    required = roles(q)
    need(len(refs) == len(required), 'predicate-closure')
    cap.unique(refs)
    unique_current_predicates(db, refs)
    deps = db.closure(q)
    need(not any(ref in deps for ref in refs), 'predicate-self-dependency')
    prior = []
    for ref, (role, issuer) in zip(refs, required):
        p = db.resolve(ref, 'predicate', current=True)
        need((p['role'], p['issuer']) == (role, issuer), 'predicate-owner')
        need(p['request_digest'] == c.digest(q), 'predicate-request')
        need(p['inputs_digest'] == c.digest(deps) and p['upstream'] == prior, 'predicate-inputs')
        need(p['outcome'] == 'permit', 'predicate-not-permit')
        prior.append(ref)


def validate(envelope, schemas=None, checkpoint_model=None):
    schemas = schemas or Schemas()
    schemas.check(envelope)
    e = copy.deepcopy(envelope)
    db = Database(e['database'], e['capability'], schemas)
    q = e['request']
    db.bind(e)
    current = ordered([r for r in db.data['current'] if r['kind'] != 'predicate'])
    need(q['current_cut'] == current, 'current-cut')
    need(q['history_cut'] == history(db), 'history-cut')
    need(q['capability_cut'] == capability_cut(e['capability']), 'capability-cut')
    proofs(db, q, e['proofs'])
    p = binding(db, q['subject'])
    if q['operation'] == 'binding.inspect':
        need(not e['capability_proofs'], 'unexpected-checkpoint-proofs')
        return {'fixture_conformant': True, 'binding_use_conformant': False, **NO_GRANTS}
    need(q['scope'] == p['scope'], 'binding-scope')
    selected = [item for item in p['surfaces'] if item['surface'] == q['surface']]
    need(len(selected) == 1, 'binding-surface')
    bound, consumer = cap.scope(db.cap, p['scope']), cap.scope(db.cap, q['consumer_scope'])
    db.cap.lineage.contraction(bound['value'], consumer['value'])
    lifecycle = db.resolve(q['lifecycle'], 'lifecycle', current=True)
    need((lifecycle['binding'], lifecycle['scope'], lifecycle['purpose']) == (q['subject'], q['scope'], q['purpose']), 'lifecycle-subject')
    need(lifecycle['disposition'] == 'permit', 'lifecycle-not-permit')
    if q['operation'] == 'checkpoint.consume':
        need(type(checkpoint_model) is cap.Model, 'checkpoint-model-required')
        request = q['checkpoint_request']
        need(request['operation'] == 'checkpoint.consume', 'checkpoint-consume-required')
        ctx = request['context']
        need(ctx['stage'] in ('resolvability', 'dispatchability'), 'checkpoint-stage')
        for name, target in [('provider', 'subject'), ('target', 'surface'), ('scope', 'scope'),
                             ('consumer', 'consumer'), ('consumer_scope', 'consumer_scope'),
                             ('purpose', 'purpose'), ('channel', 'channel')]:
            need(ctx[name] == q[target], 'checkpoint-binding')
        need(request['actor'] == q['actor'], 'checkpoint-actor')
        item = selected[0]
        need((ctx['target_classification'], ctx['target_binding']) == (item['classification'], item['binding']), 'checkpoint-target-governance')
        resolved = ctx if ctx['stage'] == 'resolvability' else db.cap.resolve(ctx['resolution'], 'checkpoint')['request']['context']
        need(resolved['lifecycle'] == q['lifecycle'], 'checkpoint-lifecycle')
        unique_current_predicates(db.cap, e['capability_proofs'])
        checkpoint_model.consume({'database': e['capability'], 'request': request, 'proofs': e['capability_proofs']})
    else:
        need(not e['capability_proofs'], 'unexpected-checkpoint-proofs')
    return {'fixture_conformant': True, 'binding_use_conformant': True, **NO_GRANTS}


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode()
        content = start + text.split(start, 1)[1].split(end, 1)[0]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=content))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')


def main():
    import sys
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_provider_contract import run_cases
    check_source()
    print(json.dumps(run_cases(), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args()
    main()
