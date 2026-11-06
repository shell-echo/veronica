"""Fixed member04 source-position union; not semantic, trust or use admission."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md'
MAP = ROOT / 'plans/contract_foundation/bp03-member04-r34-reanchor.json'
TABLES = {'core': ('bp03_core_sources.csv', '0029', 121), 'grant': ('r30_grant_sources.csv', '0030', 32),
          'oad': ('r31_oad_sources.csv', '0031', 23), 'provisioning': ('r33_provisioning_sources.csv', '0033', 60),
          'installation': ('r34_installation_sources.csv', '0034', 20)}
PINS = {'0029': 'c0282ef921da3dee0de485409c7a3d8210c1151302e26e07d23ab55fc316e6b7',
 '0030': 'b2dd9e106ee355b58b2e49433e0342880ce1a305e7fe61eb0d6853240e2588a8',
 '0031': '65ed0aab9e5b32b9f97be53b74e7cbda8e6429bba9f84fc5a2cf71de212d35d2',
 '0033': 'af330c8488dcb74b0b45a40938ab67cf02c3d8e79bf79f7e2a3ea109a283b277',
 '0034': '31fdf07e8dc158af2f412a186889fb6ad7cb4cb59dd6e0c958a16d2f16688fec',
 'core': '9d40519789ffb511329ce8ab4c0736b8c78e0007d12528431f04830e6686c2cf',
 'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
 'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
 'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
 'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a',
 'obligations': 'fa7e2f1c61c3eaf70f45c14e51ee79ac7e2df877a5f383ee9fb42bee745f8425'}
INSERTIONS = [[141, 662], [904, 926]]
BLOCKERS = ['O-03C-0249', 'O-03C-0250', 'O-03C-0251', 'O-03C-0252']
SCOPE = 'Locator union only; original profiles retain their own inputs, dependency_open and unexecuted obligations; no whole-row semantic transfer or current admission'


def inputs():
    revisions = ROOT / 'spec/blueprint/revisions'
    trace = ROOT / 'plans/contract_foundation/traceability'
    d = {r: (revisions / ('veronica-blueprint-kernel-v1-revision-' + r) / MEMBER).read_bytes()
         for r in ['0029', '0030', '0031', '0033', '0034']}
    d.update({name: (trace / filename).read_bytes() for name, (filename, rev, count) in TABLES.items()})
    d['obligations'] = (trace / 'bp03_core_obligations.csv').read_bytes()
    return d


def selected(raw, table):
    field = 'source_member' if table == 'core' else 'member'
    return [r for r in base.rows(raw[table]) if r[field] == MEMBER]


def blockers(raw):
    all_rows = {r['obligation_id']: r for r in base.rows(raw['obligations'])}
    return [all_rows[k] for k in BLOCKERS]


def area(bounds):
    return set(range(bounds[0], bounds[1] + 1))


def bind(entry, row, revision, sources):
    keys(entry, ['source_id', 'original_revision', 'original_lines', 'current_lines', 'source_kind', 'heading', 'disposition', 'obligation_ids', 'case_ids', 'original_note', 'relation'], 'source row')
    require(entry['original_revision'] == 'veronica-blueprint-kernel-v1-revision-' + revision, 'original revision')
    require(entry['original_lines'] == [int(row['start_line']), int(row['end_line'])], 'original range')
    previous = span(sources[revision], entry['original_lines'])
    current = span(sources['0034'], entry['current_lines'])
    require(entry['source_kind'] == row.get('kind', row.get('source_kind')), 'original kind')
    require(entry['heading'] == base.section_at(sources[revision], entry['original_lines'][0]) == base.section_at(sources['0034'], entry['current_lines'][0]), 'heading context')
    require(entry['disposition'] == row['disposition'] and entry['original_note'] == row.get('reason', row.get('note')), 'original profile state/note')
    for field in ['obligation_ids', 'case_ids']:
        require(entry[field] == [s for s in row.get(field, '').split('|') if s], 'original leaf/case links')
    if entry['source_id'] == 'M04-U0003':
        require(entry['relation'] == 'snapshot_identity_change' and previous != current and [s.replace(base.OLD, base.CURRENT) for s in previous] == current, 'explicit identity declaration')
    elif entry['source_id'] == 'G30-S038':
        require(entry['relation'] == 'revised_read_permission_qualifier' and revision == '0030' and entry['original_lines'] == [191, 200] and entry['current_lines'] == [559, 570], 'explicit changed Grant record')
        require(len(previous) == 10 and len(current) == 12 and previous[:9] == current[:9], 'changed record common prefix')
        require(current[9] == previous[9] + ' Only the' and current[10:] == [
            'explicit bounded OAD source-read rules above have independent current policy/',
            'original-owner admission; this grant-derivation role is not that read permission.'], 'changed read qualifier, not derivation admission')
    else:
        require(entry['relation'] == 'literal_equal' and previous == current, 'literal source relationship')


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(PINS), 'fixed input set')
    for name, expected in PINS.items():
        require(hashlib.sha256(raw[name]).hexdigest() == expected, 'fixed input drift: ' + name)
    sources = {r: raw[r].decode('utf-8').splitlines() for r in ['0029', '0030', '0031', '0033', '0034']}
    keys(data, ['purpose', 'member', 'current_choice', 'legacy_rows', 'profile_rows', 'inserted_regions', 'retained_approval_use', 'coverage_scope', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository member04 positions and retained open inputs only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE and data['coverage_scope'] == SCOPE, 'independent choice and limited union scope')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    keys(data['profile_rows'], ['grant', 'oad', 'provisioning', 'installation'], 'profile sets')
    old_covered, current_covered, refs = set(), set(), {}
    for table, (filename, revision, count) in TABLES.items():
        original = selected(raw, table)
        id_field = 'unit_id' if table == 'core' else 'source_id'
        require(len(original) == count and len({r[id_field] for r in original}) == count, 'original record count')
        entries = data['legacy_rows'] if table == 'core' else data['profile_rows'][table]
        require(type(entries) is list and len(entries) == count and all(type(r) is dict for r in entries), 'complete object records')
        require([r.get('source_id') for r in entries] == [r[id_field] for r in original], 'complete original order')
        prior_end = 0
        for entry, row in zip(entries, original):
            if table != 'core':
                require(row['blueprint_revision'] == 'veronica-blueprint-kernel-v1-revision-' + revision, 'profile selected revision')
            bind(entry, row, revision, sources)
            current_covered.update(area(entry['current_lines']))
            if table == 'core':
                require(entry['current_lines'][0] > prior_end, 'legacy order/overlap')
                prior_end = entry['current_lines'][1]
                old_covered.update(area(entry['original_lines']))
            else:
                refs[table + ':' + entry['source_id']] = entry
    nonempty_old = {i for i, s in enumerate(sources['0029'], 1) if s.strip()}
    nonempty_current = {i for i, s in enumerate(sources['0034'], 1) if s.strip()}
    require(nonempty_old <= old_covered and nonempty_current <= current_covered, 'complete literal locator union, not semantic proof')
    # Removing exactly the declared new regions restores the old member except its explicit identity line.
    restored = [s for i, s in enumerate(sources['0034'], 1) if not any(i in area(b) for b in INSERTIONS)]
    restored[5] = restored[5].replace(base.CURRENT, base.OLD)
    require(restored == sources['0029'], 'exact two-region content delta')
    regions = data['inserted_regions']
    require(type(regions) is list and len(regions) == 2, 'inserted region set')
    for entry, bounds in zip(regions, INSERTIONS):
        keys(entry, ['current_lines', 'trace_refs', 'scope'], 'inserted region')
        span(sources['0034'], entry['current_lines'])
        require(entry['current_lines'] == bounds and entry['scope'] == 'existing_profile_locator_union_only', 'inserted locator scope')
        expected = [key for key, ref in refs.items() if area(ref['current_lines']) & area(bounds)]
        require(entry['trace_refs'] == expected, 'all and only existing region records')
    retained = data['retained_approval_use']
    require(type(retained) is list and len(retained) == 4 and all(type(r) is dict for r in retained) and retained == blockers(raw), 'original approval-use blockers')
    require(all(r['implementation_status'] == 'blueprint_blocked' and r['implementation_ref'] == 'none' and r['source_units'] == 'M04-U0047|MD-U0732' for r in retained), 'approval-use boundary remains open')
    return {'legacy_units': 121, 'literal_equal': 120, 'identity_changes': 1, 'existing_profile_records': 135,
            'changed_profile_records': 1, 'inserted_regions': 2, 'retained_approval_use_blockers': 4,
            'scope': SCOPE, 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
