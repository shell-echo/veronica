"""Fixed member02 locators; no semantic migration or source-trust decision."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md'
MAP = ROOT / 'plans/contract_foundation/bp01-member02-r34-reanchor.json'
TABLES = {'bp01': 'bp01_sources.csv', 'grant': 'r30_grant_sources.csv', 'oad': 'r31_oad_sources.csv',
          'provisioning': 'r33_provisioning_sources.csv', 'installation': 'r34_installation_sources.csv'}
PINS = {'0029': 'e7db19944b95293ff8e46c3030dc15782588104c21695ffbaf227dd126305644',
 '0030': '3add327d8a3dfcb345eb6084eac1ee81f70742d25c0f26d71ca035a4292946e1',
 '0034': '0a2117a910d4053ff284d95e7404f3024ac83b29f042504c32f44493e5f4585e',
 'bp01': '87a6707892d4d447ce7f043d52050cda35b57a1955fb0084f56ec3450323187e',
 'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
 'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
 'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
 'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a'}
REGIONS = [
    {'lines': [415, 415], 'ref': 'G30-S019', 'scope': 'metadata_only'},
    {'lines': [417, 425], 'ref': 'G30-S013', 'scope': 'existing_profile_only'},
    {'lines': [427, 434], 'ref': 'G30-S014', 'scope': 'existing_profile_only'},
    {'lines': [436, 446], 'ref': 'G30-S015', 'scope': 'existing_profile_only'},
]
EMPTY_SCOPE = {'tables': ['oad', 'provisioning', 'installation'],
               'meaning': 'No member02 record in these fixed source tables; not N/A, full coverage, or absence of cross-domain obligations'}


def inputs():
    revisions = ROOT / 'spec/blueprint/revisions'
    trace = ROOT / 'plans/contract_foundation/traceability'
    data = {r: (revisions / ('veronica-blueprint-kernel-v1-revision-' + r) / MEMBER).read_bytes()
            for r in ['0029', '0030', '0034']}
    data.update({k: (trace / filename).read_bytes() for k, filename in TABLES.items()})
    return data


def selected(raw, table):
    field = 'source_member' if table == 'bp01' else 'member'
    return [r for r in base.rows(raw[table]) if r[field] == MEMBER]


def sequence(value, expected):
    require(type(value) is list and len(value) == len(expected) and all(type(r) is dict for r in value), 'complete object sequence')
    require([r.get('source_id') for r in value] == expected, 'complete ordered identifiers')


def bind(entry, row, old_lines, current_lines):
    keys(entry, ['source_id', 'original_lines', 'current_lines', 'relation', 'context', 'obligation_ids', 'case_ids', 'disposition'], 'source row')
    require(entry['original_lines'] == [int(row['start_line']), int(row['end_line'])], 'original range binding')
    previous, current = span(old_lines, entry['original_lines']), span(current_lines, entry['current_lines'])
    require(entry['disposition'] == row['disposition'], 'original disposition')
    for field in ['obligation_ids', 'case_ids']:
        require(entry[field] == [s for s in row.get(field, '').split('|') if s], 'original leaf/case links')
    if 'section' in row:
        require(entry['context'] == row['section'] == base.section_at(current_lines, entry['current_lines'][0]), 'original heading context')
    else:
        require(entry['context'] == row['source_kind'], 'original profile scope')
    if entry['source_id'] == 'M02-U0003':
        require(entry['relation'] == 'snapshot_identity_change', 'explicit identity change')
        require([s.replace(base.OLD, base.CURRENT) for s in previous] == current and previous != current, 'identity-only text change')
    else:
        require(entry['relation'] == 'literal_equal' and previous == current, 'literal source binding')


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(PINS), 'fixed input set')
    for name, expected in PINS.items():
        require(hashlib.sha256(raw[name]).hexdigest() == expected, 'fixed input drift: ' + name)
    source = {r: raw[r].decode('utf-8').splitlines() for r in ['0029', '0030', '0034']}
    keys(data, ['purpose', 'member', 'current_choice', 'legacy_rows', 'grant_rows', 'empty_profile_scope', 'added_regions', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository source locators and existing Grant slice links only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE, 'independent C1 choice')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    old = selected(raw, 'bp01')
    require(len(old) == 118 and len({r['unit_id'] for r in old}) == 118, 'old source set')
    sequence(data['legacy_rows'], [r['unit_id'] for r in old])
    covered, previous_end, old_covered = set(), 0, set()
    for entry, row in zip(data['legacy_rows'], old):
        bind(entry, row, source['0029'], source['0034'])
        require(entry['current_lines'][0] > previous_end, 'source ordering/overlap')
        previous_end = entry['current_lines'][1]
        covered.update(range(entry['current_lines'][0], entry['current_lines'][1] + 1))
        old_covered.update(range(int(row['start_line']), int(row['end_line']) + 1))
    require({i for i, line in enumerate(source['0029'], 1) if line.strip()} <= old_covered, 'unlocated old source')
    grant = selected(raw, 'grant')
    require(len(grant) == 11 and len({r['source_id'] for r in grant}) == 11, 'Grant slice set')
    sequence(data['grant_rows'], [r['source_id'] for r in grant])
    refs = {}
    for entry, row in zip(data['grant_rows'], grant):
        require(row['blueprint_revision'] == 'veronica-blueprint-kernel-v1-revision-0030', 'original Grant revision')
        bind(entry, row, source['0030'], source['0034'])
        refs[entry['source_id']] = entry
    require(data['empty_profile_scope'] == EMPTY_SCOPE, 'empty selection must not become N/A')
    require(all(selected(raw, name) == [] for name in EMPTY_SCOPE['tables']), 'empty selected records')
    require(data['added_regions'] == REGIONS, 'exact added regions')
    for region in data['added_regions']:
        span(source['0034'], region['lines'])
        area = set(range(region['lines'][0], region['lines'][1] + 1))
        require(not covered & area, 'addition swallowed by old mapping')
        covered.update(area)
        require(refs[region['ref']]['current_lines'] == region['lines'], 'existing Grant source binding')
    require({i for i, line in enumerate(source['0034'], 1) if line.strip()} <= covered, 'unlocated current source')
    return {'legacy_units': 118, 'literal_equal': 117, 'identity_changes': 1, 'existing_grant_records': 11,
            'added_regions': 4, 'empty_source_tables': 3, 'scope': 'locators only, not full semantic coverage or N/A', 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
