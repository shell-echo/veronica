"""Fixed member06 source-location union; no semantic, trust or read admission."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md'
MAP = ROOT / 'plans/contract_foundation/bp03r2-member06-r34-reanchor.json'
TABLES = {'sources': 'bp03r2_sources.csv', 'obligations': 'bp03r2_obligations.csv',
          'grant': 'r30_grant_sources.csv', 'oad': 'r31_oad_sources.csv',
          'provisioning': 'r33_provisioning_sources.csv', 'installation': 'r34_installation_sources.csv'}
PINS = {'0029': '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f',
        '0031': 'cbfb438b5107102fb8e319b2cc1b70351115a2370433cd84543f67e739331446',
        '0034': 'cbfb438b5107102fb8e319b2cc1b70351115a2370433cd84543f67e739331446',
        'sources': '7787dc1bea4ae23c5a7301752a66ac9beef78f746ada7a8abfb94f865587d450',
        'obligations': '72ac807dedb933229ad8c6de27af6e6c1b00204b5fe1e8d1dda0a26ef8e8e8e7',
        'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
        'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
        'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
        'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a'}
EMPTY_SCOPE = {'tables': ['grant', 'provisioning', 'installation'],
               'meaning': 'No member06 record in these fixed tables; not N/A, no-dependency, complete coverage or source/current proof'}
REGION = [104, 144]
REGION_SCOPE = 'Existing r31 source-location union only; no whole-row semantic transfer, domain case execution or current admission'
GAP_SCOPE = 'Original r29 member06 linked rows only; preserve cross-ADR and producer/source/current, profile/physical-coverage and first-issuance/stage obligations; no global r34 issuer adjudication or semantic migration'
CHANGED_OLD = ['The only authorization direction is:']
CHANGED_CURRENT = ['For ordinary data/projection reads and business operations, the authorization', 'direction is:']


def inputs():
    revisions = ROOT / 'spec/blueprint/revisions'
    trace = ROOT / 'plans/contract_foundation/traceability'
    data = {v: (revisions / ('veronica-blueprint-kernel-v1-revision-' + v) / MEMBER).read_bytes()
            for v in ['0029', '0031', '0034']}
    data.update({name: (trace / filename).read_bytes() for name, filename in TABLES.items()})
    return data


def selected(raw, table):
    field = 'source_member' if table == 'sources' else 'member'
    return [r for r in base.rows(raw[table]) if r[field] == MEMBER]


def obligations(raw, sources):
    units = {r['unit_id'] for r in sources}
    return [r for r in base.rows(raw['obligations']) if units.intersection(r['source_units'].split('|'))]


def legacy_bounds(row):
    start, end = int(row['start_line']), int(row['end_line'])
    if end <= 87:
        return [start, end]
    if start == end == 88:
        return [88, 89]
    if 90 <= start <= end <= 102:
        return [start + 1, end + 1]
    require(start >= 104, 'unexpected original span')
    return [start + 42, end + 42]


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(PINS), 'fixed input set')
    for name, digest in PINS.items():
        require(hashlib.sha256(raw[name]).hexdigest() == digest, 'fixed input drift: ' + name)
    keys(data, ['purpose', 'member', 'current_choice', 'legacy_rows', 'oad_rows', 'new_region',
                'empty_profile_scope', 'retained_obligation_scope', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository member06 source locators and original gap scope only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE, 'independent C1 choice')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    old, current = raw['0029'].decode('utf-8').splitlines(), raw['0034'].decode('utf-8').splitlines()
    require(len(old) == 273 and len(current) == 315 and raw['0031'] == raw['0034'], 'fixed text versions')
    restored = current[:103] + current[144:]
    restored[87:89] = CHANGED_OLD
    require(old[87:88] == CHANGED_OLD and current[87:89] == CHANGED_CURRENT and restored == old, 'only declared rewrite and insertion')
    original = selected(raw, 'sources')
    require(len(original) == len({r['unit_id'] for r in original}) == 42, 'original source set')
    rows = data['legacy_rows']
    require(type(rows) is list and len(rows) == 42 and all(type(r) is dict for r in rows), 'complete object source rows')
    require([r.get('source_id') for r in rows] == [r['unit_id'] for r in original], 'complete ordered identifiers')
    old_covered, covered, previous_end, changed = set(), set(), 0, []
    for entry, row in zip(rows, original):
        keys(entry, ['source_id', 'original_lines', 'current_lines', 'kind', 'section',
                     'disposition', 'obligation_ids', 'reason', 'relation'], 'source row')
        previous, target = span(old, entry['original_lines']), span(current, entry['current_lines'])
        bounds = [int(row['start_line']), int(row['end_line'])]
        require(entry['original_lines'] == bounds and entry['current_lines'] == legacy_bounds(row), 'exact original/current locators')
        require(entry['kind'] == row['kind'] and entry['section'] == row['section'] == base.section_at(current, entry['current_lines'][0]), 'source context')
        require(entry['disposition'] == row['disposition'] and entry['reason'] == row['reason'], 'original disposition/reason')
        require(entry['obligation_ids'] == [s for s in row['obligation_ids'].split('|') if s], 'original obligation links')
        if entry['source_id'] == 'M06-U0020':
            require(entry['relation'] == 'ordinary_authorization_scope_rewrite' and previous == CHANGED_OLD and target == CHANGED_CURRENT and
                    entry['disposition'] == 'context' and entry['obligation_ids'] == [], 'explicit context rewrite')
            changed.append(entry['source_id'])
        else:
            require(entry['relation'] == 'literal_equal' and previous == target, 'literal binding')
        require(entry['current_lines'][0] > previous_end, 'source order/overlap')
        previous_end = entry['current_lines'][1]
        old_covered.update(range(bounds[0], bounds[1] + 1))
        covered.update(range(entry['current_lines'][0], entry['current_lines'][1] + 1))
    require(changed == ['M06-U0020'], 'one context rewrite, no identity promotion')
    require({i for i, s in enumerate(old, 1) if s.strip()} <= old_covered, 'old source coverage')
    profile = selected(raw, 'oad')
    require(len(profile) == len({r['source_id'] for r in profile}) == 25, 'original r31 source set')
    entries = data['oad_rows']
    require(type(entries) is list and len(entries) == 25 and all(type(r) is dict for r in entries), 'complete r31 object rows')
    require([r.get('source_id') for r in entries] == [r['source_id'] for r in profile], 'ordered r31 identifiers')
    r31 = raw['0031'].decode('utf-8').splitlines()
    for entry, row in zip(entries, profile):
        keys(entry, ['source_id', 'blueprint_revision', 'original_lines', 'current_lines', 'source_kind',
                     'section', 'disposition', 'obligation_ids', 'case_ids', 'note', 'relation'], 'r31 row')
        previous, target = span(r31, entry['original_lines']), span(current, entry['current_lines'])
        bounds = [int(row['start_line']), int(row['end_line'])]
        require(entry['original_lines'] == entry['current_lines'] == bounds, 'original r31 locators')
        require(entry['blueprint_revision'] == row['blueprint_revision'] == 'veronica-blueprint-kernel-v1-revision-0031', 'original r31 revision')
        require(entry['source_kind'] == row['source_kind'] and entry['section'] == base.section_at(r31, bounds[0]) == base.section_at(current, bounds[0]), 'r31 context')
        require(entry['disposition'] == row['disposition'] and entry['note'] == row['note'], 'original r31 disposition/note')
        for field in ['obligation_ids', 'case_ids']:
            require(entry[field] == [s for s in row[field].split('|') if s], 'original r31 ' + field)
        require(entry['relation'] == 'literal_equal' and previous == target, 'r31 literal binding')
        covered.update(range(bounds[0], bounds[1] + 1))
    region = data['new_region']
    keys(region, ['current_lines', 'source_ids', 'meaning'], 'new region')
    span(current, region['current_lines'])
    require(region['current_lines'] == REGION and region['meaning'] == REGION_SCOPE, 'finite added-region scope')
    refs = [r['source_id'] for r in entries if r['current_lines'][0] <= REGION[1] and r['current_lines'][1] >= REGION[0]]
    require(len(refs) == 5 and region['source_ids'] == refs, 'all and only intersecting existing r31 sources')
    require({i for i, s in enumerate(current, 1) if s.strip()} <= covered, 'current source-location union coverage')
    require(data['empty_profile_scope'] == EMPTY_SCOPE, 'empty fixed-table scope')
    for table in EMPTY_SCOPE['tables']:
        require(not selected(raw, table), 'empty member selection')
    retained = obligations(raw, original)
    ids = [r['obligation_id'] for r in retained]
    require(len(ids) == len(set(ids)) == 654, 'original linked row set')
    require(all(r['implementation_status'] == 'definition_gap' and r['implementation_ref'] == 'none' for r in retained), 'original gaps stay open')
    for row in original:
        reverse = {r['obligation_id'] for r in retained if row['unit_id'] in r['source_units'].split('|')}
        require(reverse == {s for s in row['obligation_ids'].split('|') if s}, 'original inverse links')
    require(data['retained_obligation_scope'] == {'source_table': TABLES['obligations'], 'obligation_ids': ids,
            'implementation_status': 'definition_gap', 'implementation_ref': 'none', 'meaning': GAP_SCOPE}, 'original obligation set/status/scope')
    return {'legacy_units': 42, 'literal_equal': 41, 'changed_context_units': 1, 'existing_r31_records': 25,
            'inserted_regions': 1, 'empty_source_tables': 3, 'retained_definition_gap_rows': 654,
            'scope': 'source-location union and original unresolved scope only; no semantic/current closure', 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
