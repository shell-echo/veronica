"""Fixed member08 source locators; never physical, trust or admission proof."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md'
MAP = ROOT / 'plans/contract_foundation/bp04-member08-r34-reanchor.json'
TABLES = {'sources': 'bp04_sources.csv', 'obligations': 'bp04_obligations.csv',
          'grant': 'r30_grant_sources.csv', 'oad': 'r31_oad_sources.csv',
          'provisioning': 'r33_provisioning_sources.csv', 'installation': 'r34_installation_sources.csv'}
PINS = {'0029': 'fc8c215b646f5583fd8882d94f41549f42bdb7a48eeb7f8a25b1f14077d00edc',
        '0034': 'c834efbcc1fb98c541281c8502621d3fc65ac0085df61652c50107df8dcf000b',
        'sources': '0a8df83091a09ea2dfaaffedbacfdcdfcce83e943b15c01502942ed9a172c73c',
        'obligations': '519bafcf60d9421984865701d5c13b842bf1bad8845bf184ac76a96c4a1177a2',
        'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
        'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
        'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
        'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a'}
EMPTY_SCOPE = {'tables': ['grant', 'oad', 'provisioning', 'installation'],
               'meaning': 'No member08 record in these fixed tables; not N/A, no-dependency, complete coverage, or source/current proof'}
GAP_SCOPE = 'Original r29 member08 linked rows only; preserve cross-ADR inputs and unresolved producer/source/current, physical-write/source-proof and phase obligations; no global r34 issuer adjudication or semantic migration'


def inputs():
    revisions = ROOT / 'spec/blueprint/revisions'
    trace = ROOT / 'plans/contract_foundation/traceability'
    data = {rev: (revisions / ('veronica-blueprint-kernel-v1-revision-' + rev) / MEMBER).read_bytes()
            for rev in ['0029', '0034']}
    data.update({name: (trace / filename).read_bytes() for name, filename in TABLES.items()})
    return data


def selected_sources(raw):
    return [r for r in base.rows(raw['sources']) if r['source_member'] == MEMBER]


def selected_obligations(raw, sources):
    units = {r['unit_id'] for r in sources}
    return [r for r in base.rows(raw['obligations']) if units.intersection(r['source_units'].split('|'))]


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(PINS), 'fixed input set')
    for name, digest in PINS.items():
        require(hashlib.sha256(raw[name]).hexdigest() == digest, 'fixed input drift: ' + name)
    keys(data, ['purpose', 'member', 'current_choice', 'legacy_rows', 'empty_profile_scope',
                'retained_obligation_scope', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository member08 locators and original gap scope only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE, 'independent C1 choice')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    old, current = raw['0029'].decode('utf-8').splitlines(), raw['0034'].decode('utf-8').splitlines()
    expected = old.copy()
    expected[5] = expected[5].replace(base.OLD, base.CURRENT)
    require(len(old) == len(current) == 518 and expected == current and old[5] != current[5], 'only line 6 revision changes')
    original = selected_sources(raw)
    require(len(original) == 97 and len({r['unit_id'] for r in original}) == 97, 'original member source set')
    rows = data['legacy_rows']
    require(type(rows) is list and len(rows) == 97 and all(type(r) is dict for r in rows), 'complete object rows')
    require([r.get('source_id') for r in rows] == [r['unit_id'] for r in original], 'complete ordered identifiers')
    old_covered, current_covered, previous_end, identity = set(), set(), 0, []
    for entry, row in zip(rows, original):
        keys(entry, ['source_id', 'original_lines', 'current_lines', 'kind', 'section',
                     'disposition', 'obligation_ids', 'reason', 'relation'], 'source row')
        bounds = [int(row['start_line']), int(row['end_line'])]
        previous, target = span(old, entry['original_lines']), span(current, entry['current_lines'])
        require(entry['original_lines'] == entry['current_lines'] == bounds, 'unchanged exact line locators')
        require(entry['kind'] == row['kind'] and entry['section'] == row['section'] == base.section_at(current, bounds[0]), 'source context')
        require(entry['disposition'] == row['disposition'] and entry['reason'] == row['reason'], 'original disposition/reason')
        require(entry['obligation_ids'] == [s for s in row['obligation_ids'].split('|') if s], 'original obligation links')
        if entry['source_id'] == 'M08-U0003':
            require(bounds == [5, 9] and entry['relation'] == 'snapshot_identity_change' and
                    [s.replace(base.OLD, base.CURRENT) for s in previous] == target and previous != target, 'explicit identity change')
            identity.append(entry['source_id'])
        else:
            require(entry['relation'] == 'literal_equal' and previous == target, 'literal binding')
        require(bounds[0] > previous_end, 'source order/overlap')
        previous_end = bounds[1]
        old_covered.update(range(bounds[0], bounds[1] + 1))
        current_covered.update(range(bounds[0], bounds[1] + 1))
    require(identity == ['M08-U0003'], 'one identity declaration')
    require({i for i, s in enumerate(old, 1) if s.strip()} <= old_covered, 'old source coverage')
    require({i for i, s in enumerate(current, 1) if s.strip()} <= current_covered, 'current source coverage')
    require(data['empty_profile_scope'] == EMPTY_SCOPE, 'empty fixed-table scope')
    for table in EMPTY_SCOPE['tables']:
        require(not [r for r in base.rows(raw[table]) if r['member'] == MEMBER], 'empty member selection')
    obligations = selected_obligations(raw, original)
    ids = [r['obligation_id'] for r in obligations]
    require(len(ids) == len(set(ids)) == 714, 'original linked row set')
    require(all(r['implementation_status'] == 'definition_gap' and r['implementation_ref'] == 'none'
                for r in obligations), 'original gaps stay open')
    for row in original:
        reverse = {r['obligation_id'] for r in obligations if row['unit_id'] in r['source_units'].split('|')}
        require(reverse == {s for s in row['obligation_ids'].split('|') if s}, 'original inverse links')
    require(data['retained_obligation_scope'] == {
        'source_table': TABLES['obligations'], 'obligation_ids': ids,
        'implementation_status': 'definition_gap', 'implementation_ref': 'none', 'meaning': GAP_SCOPE}, 'original obligation set/status/scope')
    return {'legacy_units': 97, 'literal_equal': 96, 'identity_changes': 1,
            'empty_source_tables': 4, 'retained_definition_gap_rows': 714,
            'scope': 'locators and original unresolved scope only; no semantic/current closure', 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
