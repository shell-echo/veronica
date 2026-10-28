#!/usr/bin/env python3
"""CT62 read-only, finite actual Provider convergence to actual BP01 recovery."""
import copy
import sys
from pathlib import Path
import run as launcher
import pins

ROOT = Path(__file__).resolve().parent
for path, sha in pins.UPSTREAM.items():
    launcher.checked(ROOT.parent / path, sha)
p = launcher.load_checked('_ct62_provider', ROOT.parent / 'provider_convergence_v1/validate_provider_convergence.py',
                          pins.UPSTREAM['provider_convergence_v1/validate_provider_convergence.py'])
c, need, Rejection = p.c, p.need, p.Rejection
PROFILE = 'ct62.fixed-migration-recovery'


def reference(kind, material):
    """Different kind/identity/Digest from the native reference; no relabeling."""
    return c.record(kind, 'ct62:' + c.digest([kind, material]), material)['ref']


def bounded(value):
    c.common.json_value(value)
    need(len(c.common.canonical_json(value)) <= 65536, 'bridge-size')


def identities(config):
    actor = config['dispatch']['actor']
    need(actor['kind'] == 'tenant_principal', 'bridge-principal-profile')
    keys = ('business_application', 'client_application', 'tenant', 'principal')
    lineage = {k: 'ct62:' + c.digest(actor[n]) for k, n in zip(('business', 'client', 'tenant', 'principal'), keys)}
    return lineage, reference('actor', dict(profile=PROFILE, native=actor))


def bindings(config):
    def provider(native, configuration):
        return reference('binding', dict(profile=PROFILE, native=native, configuration=configuration))
    def fence(native):
        material = dict(profile=PROFILE, resource=config['resource'], scope=config['dispatch']['scope'], fence=native)
        return dict(lease=reference('lease', material), fencing=reference('fencing', material))
    return dict(source_provider=provider(config['dispatch']['provider'], config['dispatch']['configuration']),
                target_provider=provider(config['target_provider'], config['target_configuration']),
                source_fence=fence(config['source_fence']), target_fence=fence(config['target_fence']))


def closure(db, refs):
    return [dict(ref=r, row=copy.deepcopy(db.records.get(c.key(r)))) for r in db.closure(refs)]


def source_cut(db, context):
    need(context is not None, 'bridge-context-required')
    c.context(db, context)
    return reference('source-cut', dict(profile=PROFILE, context=context, closure=closure(db, context)))


def recovery_input(config, db, request):
    dc = config['dispatch']
    material = dict(profile=PROFILE, operation=dc['operation'], resource=config['resource'], artifact=config['artifact'],
                    scope=dc['scope'], actor=dc['actor'], purpose=config['purpose'],
                    checkpoint=request['checkpoint'], suspended=request['suspended'],
                    closure=closure(db, [request['checkpoint'], request['suspended']]))
    return reference('recovery-input', material)


def native_cut(owner):
    need(type(owner) is p.Model, 'bridge-native-model')
    state = owner.snapshot()  # Actual full typed journal reconstruction; never repair.
    cfg = state['config']
    decision = state['_migration']
    candidate = owner.recovery_input(decision)  # Actual unique-current positive guard/cut checks.
    need(candidate['binding']['outcome'] == 'succeeded', 'bridge-migration-result')
    material = dict(profile=PROFILE, config=cfg, head=state['_head'],
                    decision=state['_records'][c.key(decision)],
                    observations=[state['_records'][c.key(r)] for r in state['_migration_observations']],
                    guards=[state['_guards'][role] for role in p.ROLES],
                    handoff=state['_records'][c.key(candidate['binding']['handoff'])],
                    history_digest=c.digest(state['_history']))
    bounded(material)
    need(p.d.same(state, owner.snapshot()), 'bridge-source-race')
    return cfg, copy.deepcopy(material)


def prepare(owner, database, request):
    """Construct a checked projection. Caller must supply independent CT07 proofs."""
    bounded(dict(database=database, request=request))
    cfg, native = native_cut(owner)
    request = copy.deepcopy(request); database = copy.deepcopy(database)
    c.Schemas().check(request, 'recover')
    need(request['operation'] == 'recover' and request['migration_required'] and request['migration'] is None,
         'bridge-migration-profile')
    need(not any(r['ref']['kind'] == 'migration' for r in database['records']), 'bridge-unmanaged-migration')
    db = c.Database(database, c.Schemas()); db.bind(request)
    cp = db.resolve(request['checkpoint'], 'checkpoint')
    suspended = db.resolve(request['suspended'], 'execution', current=True)
    original = db.resolve(cp['source'], 'execution')
    lineage, actor = identities(cfg)
    need(cp['lineage'] == suspended['lineage'] == original['lineage'] == lineage, 'bridge-lineage')
    need(request['actor'] == actor and request['purpose'] == cfg['purpose'] == cfg['dispatch']['purpose'], 'bridge-actor-purpose')
    for name in ('context', 'history', 'workspace'):
        need(request[name] == cp[name], 'bridge-unchanged-cut')
        if request[name] is not None:
            need(db.resolve(request[name], current=True)['lineage'] == lineage, 'bridge-source-lineage')
    need(cfg['source_cut'] == source_cut(db, request['context']), 'bridge-source-cut')
    need(cfg['recovery_input'] == recovery_input(cfg, db, request), 'bridge-recovery-association')
    mapped = bindings(cfg)
    need(cp['provider'] == mapped['source_provider'], 'bridge-source-provider')
    need(cp['old_lease'] == mapped['source_fence']['lease'] and cp['old_fencing'] == mapped['source_fence']['fencing'],
         'bridge-source-fence')
    need(request['provider'] == mapped['target_provider'] and request['lease'] == mapped['target_fence']['lease']
         and request['fencing'] == mapped['target_fence']['fencing'], 'bridge-target-fence')
    # Identity commits the richer native facts even though the old CT07 payload is closed.
    material = dict(native=native, mappings=mapped, association=cfg['recovery_input'])
    row = c.record('migration', 'ct62:' + c.digest(material),
                   dict(source_provider=mapped['source_provider'], target_provider=mapped['target_provider'],
                        checkpoint=request['checkpoint'], source_cut=cp['context'], lease=request['lease'],
                        fencing=request['fencing'], outcome='succeeded', reconciled=True), native['decision']['ref']['revision'])
    database['records'].append(row); database['current'].append(row['ref']); request['migration'] = row['ref']
    cut = dict(profile=PROFILE, native_digest=c.digest(native), migration=row['ref'],
               request_digest=c.digest(request), source_digest=c.digest(closure(db, [cp['source'], request['checkpoint'], request['suspended'],
                    request['context'], request['history'], request['workspace']])))
    bounded(dict(database=database, request=request, cut=cut))
    return copy.deepcopy(dict(database=database, request=request, cut=cut, binding=material))


def recover(owner, envelope, expected_cut):
    """Every call checks fresh native and BP01 predicates; never applies continuation."""
    bounded(dict(envelope=envelope, cut=expected_cut))
    c.Schemas().check(envelope)
    e = copy.deepcopy(envelope); q = e['request']
    need(q['operation'] == 'recover' and q['migration_required'] and q['migration'] is not None, 'bridge-migration-profile')
    db = c.Database(e['database'], c.Schemas()); db.bind(e)
    deps = db.closure(q)
    c.proofs(db, q, e['proofs'], deps)
    for ref, (role, issuer) in zip(e['proofs'], c.roles(q)):
        matches = [r for r in db.data['current'] if r['kind'] == 'predicate'
                   and (db.resolve(r)['role'], db.resolve(r)['issuer'], db.resolve(r)['request_digest'])
                   == (role, issuer, c.digest(q))]
        need(matches == [ref], 'bridge-conflicting-current-predicate')
    rows = [r for r in e['database']['records'] if r['ref']['kind'] == 'migration']
    need(len(rows) == 1 and rows[0]['ref'] == q['migration'], 'bridge-migration-closure')
    base = copy.deepcopy(e['database']); base['records'] = [r for r in base['records'] if r['ref']['kind'] != 'migration']
    base['current'] = [r for r in base['current'] if r['kind'] != 'migration']
    original = copy.deepcopy(q); original['migration'] = None
    prepared = prepare(owner, base, original)
    need(p.d.same(prepared['database']['records'][-1], rows[0]) and prepared['request'] == q, 'bridge-projection-drift')
    need(expected_cut == prepared['cut'], 'bridge-stale-cut')
    before = native_cut(owner)[1]
    need(p.d.same(before, prepared['binding']['native']), 'bridge-source-race')
    result = c.validate(e)  # Original schemas, complete closure, all proofs and recovery semantics.
    need(p.d.same(native_cut(owner)[1], before), 'bridge-source-race')
    return copy.deepcopy(dict(result, migration=q['migration'], native_cut=prepared['cut'],
                              binding=prepared['binding'], fixture_recovery_conformant=True,
                              **p.NO_GRANTS))


if __name__ == '__main__':
    import unittest
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_recovery_bridge.py')
    need(suite.countTestCases() > 0, 'fixtures-missing')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
