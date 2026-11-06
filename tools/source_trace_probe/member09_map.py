"""Fixed literal-only member09 locators; never qualification or admission proof."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md'
MAP = ROOT / 'plans/contract_foundation/bp02r3-member09-r34-reanchor.json'
TABLES = {'sources': 'bp02_sources.csv', 'obligations': 'bp02_obligations.csv',
          'grant': 'r30_grant_sources.csv', 'oad': 'r31_oad_sources.csv',
          'provisioning': 'r33_provisioning_sources.csv', 'installation': 'r34_installation_sources.csv'}
PINS = {'0029': '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83',
        '0034': '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83',
        'sources': '30407e38093c621f877e4b4ed7c130236b47eeb899e49613a5e0163a275118f6',
        'obligations': '868d26e32a8808fb1b134f68fe03657ee669c3b7d1f57682fa2ebaae25c20dd4',
        'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
        'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
        'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
        'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a'}
EMPTY_SCOPE = {'tables': ['grant', 'oad', 'provisioning', 'installation'],
               'meaning': 'No member09 record in these fixed tables; not N/A, no-dependency, complete coverage, or source/current proof'}
GAP_SCOPE = 'Original r29 member09 linked rows only; preserve cross-ADR inputs and unresolved source/current, explicit zero public-target and distinct test/qualification/formal-authority obligations; no global r34 issuer adjudication or semantic migration'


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
    require(data['purpose'] == 'Repository member09 locators and original gap scope only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE, 'independent C1 choice')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    old, current = raw['0029'].decode('utf-8').splitlines(), raw['0034'].decode('utf-8').splitlines()
    require(len(old) == len(current) == 323 and raw['0029'] == raw['0034'], 'whole member bytes unchanged; no identity rewrite')
    original = selected_sources(raw)
    require(len(original) == 61 and len({r['unit_id'] for r in original}) == 61, 'original member source set')
    rows = data['legacy_rows']
    require(type(rows) is list and len(rows) == 61 and all(type(r) is dict for r in rows), 'complete object rows')
    require([r.get('source_id') for r in rows] == [r['unit_id'] for r in original], 'complete ordered identifiers')
    old_covered, current_covered, previous_end = set(), set(), 0
    for entry, row in zip(rows, original):
        keys(entry, ['source_id', 'original_lines', 'current_lines', 'kind', 'section',
                     'disposition', 'obligation_ids', 'reason', 'relation'], 'source row')
        bounds = [int(row['start_line']), int(row['end_line'])]
        previous, target = span(old, entry['original_lines']), span(current, entry['current_lines'])
        require(entry['original_lines'] == entry['current_lines'] == bounds, 'unchanged exact line locators')
        require(entry['kind'] == row['kind'] and entry['section'] == row['section'] == base.section_at(current, bounds[0]), 'source context')
        require(entry['disposition'] == row['disposition'] and entry['reason'] == row['reason'], 'original disposition/reason')
        require(entry['obligation_ids'] == [s for s in row['obligation_ids'].split('|') if s], 'original obligation links')
        require(entry['relation'] == 'literal_equal' and previous == target, 'literal-only binding')
        require(bounds[0] > previous_end, 'source order/overlap')
        previous_end = bounds[1]
        old_covered.update(range(bounds[0], bounds[1] + 1))
        current_covered.update(range(bounds[0], bounds[1] + 1))
    require({i for i, s in enumerate(old, 1) if s.strip()} <= old_covered, 'old source coverage')
    require({i for i, s in enumerate(current, 1) if s.strip()} <= current_covered, 'current source coverage')
    require(data['empty_profile_scope'] == EMPTY_SCOPE, 'empty fixed-table scope')
    for table in EMPTY_SCOPE['tables']:
        require(not [r for r in base.rows(raw[table]) if r['member'] == MEMBER], 'empty member selection')
    obligations = selected_obligations(raw, original)
    ids = [r['obligation_id'] for r in obligations]
    require(len(ids) == len(set(ids)) == 367, 'original linked row set')
    require(all(r['implementation_status'] == 'definition_gap' and r['implementation_ref'] == 'none'
                for r in obligations), 'original gaps stay open')
    for row in original:
        reverse = {r['obligation_id'] for r in obligations if row['unit_id'] in r['source_units'].split('|')}
        require(reverse == {s for s in row['obligation_ids'].split('|') if s}, 'original inverse links')
    require(data['retained_obligation_scope'] == {
        'source_table': TABLES['obligations'], 'obligation_ids': ids,
        'implementation_status': 'definition_gap', 'implementation_ref': 'none', 'meaning': GAP_SCOPE}, 'original obligation set/status/scope')
    return {'legacy_units': 61, 'literal_equal': 61, 'identity_changes': 0,
            'empty_source_tables': 4, 'retained_definition_gap_rows': 367,
            'scope': 'locators and original unresolved scope only; no semantic/current closure', 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
