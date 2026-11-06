"""Fixed member01 source-locator checks; no semantic or trust admission."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('member00_map', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md'
MAP = ROOT / 'plans/contract_foundation/bp00-member01-r34-reanchor.json'
TABLES = {'bp00': ('bp00_sources.csv', '0029'), 'grant': ('r30_grant_sources.csv', '0030'),
          'oad': ('r31_oad_sources.csv', '0031'), 'provisioning': ('r33_provisioning_sources.csv', '0033'),
          'installation': ('r34_installation_sources.csv', '0034')}
# Exact Repository inputs; pins do not authenticate the publisher or current authority.
PINS = {'0029': 'ff64c2f4f42a4df0c2fa2479677faf3098698ee73b553cd5c696a4baa370ec5d',
 '0030': '28e58e1cce6641b24d2b12000b0feadff51381173c51c002162e1ec7694a0cc4',
 '0031': '09b161e31de4d53fece7c3372fc2b21a20a84c2bf4f962871e2056eb3caba024',
 '0033': 'f88deb353a901d59f8f689b239e1a736d6bfa4075076f01ab8d721fcd399c142',
 '0034': '853e230f59bd36af7a62f8dd9d926f8e8b58b5d36f4ce88de0919435eee6d007',
 'bp00': '37a95a57ece8369a129818383d5124a031dd517c2b057489b2e59e2bc7bf775b',
 'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
 'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
 'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
 'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a'}
CHANGED = {'M01-U0017', 'G30-S005', 'OR31-S002'}
REGIONS = [
    {'lines': [27, 27], 'refs': ['grant:G30-S006'], 'scope': 'existing_profile_only'},
    {'lines': [64, 70], 'refs': ['oad:OR31-S003'], 'scope': 'existing_profile_only'},
    {'lines': [74, 83], 'refs': ['grant:G30-S008'], 'scope': 'existing_profile_only'},
    {'lines': [138, 138], 'refs': ['installation:IN34-S029'], 'scope': 'metadata_only'},
    {'lines': [140, 148], 'refs': ['installation:IN34-S002'], 'scope': 'existing_profile_only'},
]


def inputs():
    revision = ROOT / 'spec/blueprint/revisions'
    trace = ROOT / 'plans/contract_foundation/traceability'
    result = {rev: (revision / ('veronica-blueprint-kernel-v1-revision-' + rev) / MEMBER).read_bytes()
              for rev in ['0029', '0030', '0031', '0033', '0034']}
    result.update({name: (trace / filename).read_bytes() for name, (filename, rev) in TABLES.items()})
    return result


def selected(source, table):
    field = 'source_member' if table == 'bp00' else 'member'
    return [r for r in base.rows(source[table]) if r[field] == MEMBER]


def exact_rows(value, expected, label):
    require(type(value) is list and len(value) == len(expected) and all(type(r) is dict for r in value), label + ' exact objects')
    require([r.get('source_id') for r in value] == expected, label + ' complete ordered identifiers')


def bind(entry, row, revision, source, covered=None):
    keys(entry, ['source_id', 'original_lines', 'current_lines', 'relation', 'context', 'obligation_ids', 'case_ids', 'disposition'], 'source row')
    require(entry['original_lines'] == [int(row['start_line']), int(row['end_line'])], 'original range')
    # span checks integer types independently: bool must never compare equal to line 1.
    previous = span(source[revision], entry['original_lines'])
    current = span(source['0034'], entry['current_lines'])
    require(entry['disposition'] == row['disposition'], 'original disposition')
    for field in ['obligation_ids', 'case_ids']:
        require(entry[field] == ([x for x in row.get(field, '').split('|') if x]), 'original leaf/case links')
    if 'section' in row:
        require(entry['context'] == row['section'] == base.section_at(source['0034'], entry['current_lines'][0]), 'heading context')
    else:
        require(entry['context'] == row['source_kind'], 'profile context')
    identity = entry['source_id']
    if identity in CHANGED:
        require(entry['relation'] == 'revised_authorization_row' and entry['original_lines'] == [26, 26] and entry['current_lines'] == [26, 26], 'changed fact row must remain changed')
        require(previous != current, 'changed row cannot claim equality')
    elif identity == 'M01-U0004':
        require(entry['relation'] == 'snapshot_identity_change' and entry['original_lines'] == [7, 7] and entry['current_lines'] == [7, 7], 'identity row')
        require([s.replace(base.OLD, base.CURRENT) for s in previous] == current and previous != current, 'identity-only substitution')
    else:
        require(entry['relation'] == 'literal_equal' and previous == current, 'literal range mismatch')
    if covered is not None:
        area = set(range(entry['current_lines'][0], entry['current_lines'][1] + 1))
        require(not covered & area, 'overlapping original-unit targets')
        covered.update(area)


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(PINS), 'fixed input set')
    for name, expected in PINS.items():
        require(hashlib.sha256(raw[name]).hexdigest() == expected, 'fixed input drift: ' + name)
    source = {rev: raw[rev].decode('utf-8').splitlines() for rev in ['0029', '0030', '0031', '0033', '0034']}
    keys(data, ['purpose', 'current_choice', 'member', 'legacy_rows', 'prior_profiles', 'added_regions', 'changed_row_scope', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository source locators and existing-profile links only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE, 'independent current choice')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    require(data['changed_row_scope'] == 'r29/r30 authorization row changed in r31 and further qualified by original provisioning in r33; existing slice links do not establish full-row semantic coverage', 'changed-row boundary')
    old_rows = selected(raw, 'bp00')
    require(len(old_rows) == 162, 'original member01 count')
    exact_rows(data['legacy_rows'], [r['unit_id'] for r in old_rows], 'legacy')
    covered, old_covered, previous = set(), set(), 0
    for entry, row in zip(data['legacy_rows'], old_rows):
        bind(entry, row, '0029', source, covered)
        require(entry['current_lines'][0] > previous, 'target source order')
        previous = entry['current_lines'][1]
        old_covered.update(range(int(row['start_line']), int(row['end_line']) + 1))
    require({i for i, s in enumerate(source['0029'], 1) if s.strip()} <= old_covered, 'old text coverage')
    keys(data['prior_profiles'], ['grant', 'oad', 'provisioning', 'installation'], 'prior profiles')
    expected_counts = {'grant': 8, 'oad': 3, 'provisioning': 3, 'installation': 5}
    profile_refs = {}
    for table, count in expected_counts.items():
        rows = selected(raw, table)
        require(len(rows) == count, 'prior-profile count')
        exact_rows(data['prior_profiles'][table], [r['source_id'] for r in rows], table)
        for entry, row in zip(data['prior_profiles'][table], rows):
            require(row['blueprint_revision'] == 'veronica-blueprint-kernel-v1-revision-' + TABLES[table][1], 'original profile revision')
            bind(entry, row, TABLES[table][1], source)
            profile_refs[table + ':' + entry['source_id']] = entry
    require(data['added_regions'] == REGIONS, 'complete explicit added regions and scopes')
    for region in data['added_regions']:
        # Strict numeric checks are still needed after equality (True == 1).
        span(source['0034'], region['lines'])
        area = set(range(region['lines'][0], region['lines'][1] + 1))
        require(not covered & area, 'new text swallowed by old units')
        covered.update(area)
        for ref in region['refs']:
            require(profile_refs[ref]['current_lines'] == region['lines'], 'added-profile range binding')
    require({i for i, s in enumerate(source['0034'], 1) if s.strip()} <= covered, 'unlocated current source text')
    return {'legacy_units': 162, 'literal_equal': 160, 'identity_changes': 1, 'changed_authorization_rows': 1,
            'prior_profile_records': 19, 'prior_profile_changed_rows': 2, 'added_regions': 5,
            'scope': 'locators and existing slice links, not full semantic coverage', 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
