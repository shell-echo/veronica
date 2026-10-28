"""Protected fixtures, not authenticated owner issuances or real migration."""
import copy
import sys
import validate_recovery_bridge as v

c, p = v.c, v.p
sys.modules['validate_provider_convergence'] = p
pt = v.launcher.load_checked('_ct62_provider_fixtures', v.ROOT.parent / 'provider_convergence_v1/tests/test_provider_convergence_contract.py',
                            v.pins.UPSTREAM['provider_convergence_v1/tests/test_provider_convergence_contract.py'])
sys.modules['validate_context'] = c
ct = v.launcher.load_checked('_ct62_context_fixtures', v.ROOT.parent / 'context_v1/tests/test_context_contract.py',
                            v.pins.UPSTREAM['context_v1/tests/test_context_contract.py'])
TEMPLATE = pt.Builder()


def envelope(database, request):
    b = ct.Builder(); b.records = copy.deepcopy(database['records']); b.current = copy.deepcopy(database['current'])
    b.request = copy.deepcopy(request)
    return b.envelope()


def setup(outcome='succeeded'):
    cfg = copy.deepcopy(TEMPLATE.cfg)
    mapped = v.bindings(cfg); lineage, actor = v.identities(cfg)
    b = ct.recovery_fixture(False)
    replacements = [(ct.LINEAGE, lineage), (ct.ext('binding','old'), mapped['source_provider']),
                    (ct.ext('lease','old'), mapped['source_fence']['lease']),
                    (ct.ext('fencing','old'), mapped['source_fence']['fencing'])]
    records = []
    for row in b.records:
        body = copy.deepcopy(row['payload'])
        for old, new in replacements: body = ct.replace(body, old, new)
        new = c.record(row['ref']['kind'], row['ref']['id'], body, row['ref']['revision'])
        replacements.append((row['ref'], new['ref'])); records.append(new)
    for old, new in replacements:
        b.current = ct.replace(b.current, old, new); b.request = ct.replace(b.request, old, new)
    b.records = records
    b.request.update(actor=actor, purpose=cfg['purpose'], provider=mapped['target_provider'],
                     lease=mapped['target_fence']['lease'], fencing=mapped['target_fence']['fencing'], migration_required=True)
    db = c.Database(b.database(), c.Schemas())
    cfg['source_cut'] = v.source_cut(db, b.request['context'])
    cfg['recovery_input'] = v.recovery_input(cfg, db, b.request)
    pb = copy.copy(TEMPLATE); pb.cfg = cfg; pb.dc = cfg['dispatch']; pb.m = p.Model(cfg)
    pb.seq = 0; pb.revisions = {role:0 for role in p.ROLES}
    pb.begin_migration()
    if outcome != 'unknown': pb.migration_evidence(outcome); pb.reconcile(outcome)
    return pb, b


def ready():
    pb, b = setup()
    prepared = v.prepare(pb.m, b.database(), b.request)
    return pb, b, prepared, envelope(prepared['database'], prepared['request'])


def reproof(e):
    db = copy.deepcopy(e['database'])
    db['records'] = [r for r in db['records'] if r['ref']['kind'] != 'predicate']
    db['current'] = [r for r in db['current'] if r['kind'] != 'predicate']
    return envelope(db, e['request'])


def migrated(config):
    pb=copy.copy(TEMPLATE);pb.cfg=copy.deepcopy(config);pb.dc=pb.cfg['dispatch'];pb.m=p.Model(pb.cfg)
    pb.seq=0;pb.revisions={role:0 for role in p.ROLES}
    pb.begin_migration();pb.migration_evidence();pb.reconcile()
    return pb
