"""Fixed BP02 member03 locators and retained producer blockers; not admission."""
import hashlib
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location('base', Path(__file__).with_name('member00_map.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
require, keys, span = base.require, base.keys, base.span
ROOT = base.ROOT
MEMBER = '03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md'
MAP = ROOT / 'plans/contract_foundation/bp02-member03-r34-reanchor.json'
TABLES = {'sources': 'bp02_sources.csv', 'obligations': 'bp02_obligations.csv',
          'grant': 'r30_grant_sources.csv', 'oad': 'r31_oad_sources.csv',
          'provisioning': 'r33_provisioning_sources.csv', 'installation': 'r34_installation_sources.csv'}
PINS = {'0029': '9315a86a713d024a5873f16598356a8c095c00074eec6f023d303b8ca9e372f5',
 '0034': '8b907eb16c7add822e297096fde6aa4ce9f3d20f19d62f702b807892bc78debf',
 'sources': '30407e38093c621f877e4b4ed7c130236b47eeb899e49613a5e0163a275118f6',
 'obligations': '868d26e32a8808fb1b134f68fe03657ee669c3b7d1f57682fa2ebaae25c20dd4',
 'grant': 'a3d325f03e95c990b1dacd76feb60cf9755a4b6d708a56c1b0f8ae9e291a3208',
 'oad': 'c2744a15fc50e7651c34dedc17afed4241cba8327b9bfb2a271c138afbb84411',
 'provisioning': 'a5d8d01d6dee396078115e3c938ed23eead3fb4fce959d160f09b4c6b034b044',
 'installation': '96a3a96bec8af8337bed13d9b77e500579bf9a65e840ebf4f63eec413fbc011a'}
BLOCKERS = ['O-02-0759', 'O-02-0760', 'O-02-0761']
EMPTY_SCOPE = {'tables': ['grant', 'oad', 'provisioning', 'installation'],
               'meaning': 'No member03 record in these fixed tables; not N/A, no-dependency, complete coverage, or a new writer assignment'}


def inputs():
    revisions = ROOT / 'spec/blueprint/revisions'
    trace = ROOT / 'plans/contract_foundation/traceability'
    data = {rev: (revisions / ('veronica-blueprint-kernel-v1-revision-' + rev) / MEMBER).read_bytes()
            for rev in ['0029', '0034']}
    data.update({name: (trace / filename).read_bytes() for name, filename in TABLES.items()})
    return data


def selected_sources(raw):
    return [r for r in base.rows(raw['sources']) if r['source_member'] == MEMBER]


def retained_blockers(raw):
    all_rows = {r['obligation_id']: r for r in base.rows(raw['obligations'])}
    return [all_rows[key] for key in BLOCKERS]


def validate(data, raw=None):
    raw = inputs() if raw is None else raw
    require(set(raw) == set(PINS), 'fixed input set')
    for name, expected in PINS.items():
        require(hashlib.sha256(raw[name]).hexdigest() == expected, 'fixed input drift: ' + name)
    keys(data, ['purpose', 'member', 'current_choice', 'legacy_rows', 'empty_profile_scope', 'producer_boundaries', 'boundary_scope', 'proof_flags'], 'map')
    require(data['purpose'] == 'Repository member03 locators and retained blockers only' and data['member'] == MEMBER, 'purpose/member')
    require(data['current_choice'] == base.CHOICE, 'independent C1 choice')
    require(data['proof_flags'] == base.FLAGS and all(type(v) is bool for v in data['proof_flags'].values()), 'proof flags')
    old, current = raw['0029'].decode('utf-8').splitlines(), raw['0034'].decode('utf-8').splitlines()
    original = selected_sources(raw)
    require(len(original) == 117 and len({r['unit_id'] for r in original}) == 117, 'old source set')
    rows = data['legacy_rows']
    require(type(rows) is list and len(rows) == 117 and all(type(r) is dict for r in rows), 'complete object rows')
    require([r.get('source_id') for r in rows] == [r['unit_id'] for r in original], 'complete ordered identifiers')
    current_covered, old_covered, previous_end, identity = set(), set(), 0, []
    for entry, row in zip(rows, original):
        keys(entry, ['source_id', 'original_lines', 'current_lines', 'kind', 'section', 'disposition', 'obligation_ids', 'relation'], 'source row')
        require(entry['original_lines'] == [int(row['start_line']), int(row['end_line'])], 'original range')
        previous, target = span(old, entry['original_lines']), span(current, entry['current_lines'])
        require(entry['kind'] == row['kind'] and entry['section'] == row['section'] == base.section_at(current, entry['current_lines'][0]), 'source context')
        require(entry['disposition'] == row['disposition'] and entry['obligation_ids'] == [s for s in row['obligation_ids'].split('|') if s], 'original trace state')
        if entry['source_id'] == 'M03-U0003':
            require(entry['relation'] == 'snapshot_identity_change' and [s.replace(base.OLD, base.CURRENT) for s in previous] == target and previous != target, 'explicit identity change')
            identity.append(entry['source_id'])
        else:
            require(entry['relation'] == 'literal_equal' and previous == target, 'literal binding')
        require(entry['current_lines'][0] > previous_end, 'source order/overlap')
        previous_end = entry['current_lines'][1]
        current_covered.update(range(entry['current_lines'][0], entry['current_lines'][1] + 1))
        old_covered.update(range(int(row['start_line']), int(row['end_line']) + 1))
    require(identity == ['M03-U0003'], 'one identity declaration')
    require({i for i, s in enumerate(old, 1) if s.strip()} <= old_covered, 'old source coverage')
    require({i for i, s in enumerate(current, 1) if s.strip()} <= current_covered, 'current source coverage')
    require(data['empty_profile_scope'] == EMPTY_SCOPE, 'empty selection scope')
    for table in EMPTY_SCOPE['tables']:
        require(not [r for r in base.rows(raw[table]) if r['member'] == MEMBER], 'empty fixed-table selection')
    blockers = data['producer_boundaries']
    require(type(blockers) is list and len(blockers) == 3 and all(type(r) is dict for r in blockers), 'complete producer blockers')
    expected = retained_blockers(raw)
    require(blockers == expected, 'original producer rows/state/writer/cases must remain unchanged')
    require(all(r['implementation_status'] == 'blueprint_blocked' and r['implementation_ref'] == 'none' and 'M03-U0035' in r['source_units'].split('|') for r in blockers), 'producer boundaries stay open')
    require(data['boundary_scope'] == 'Original r29 producer blockers retained with their original cross-ADR links; no global r34 issuer adjudication or semantic migration here', 'not global issuer adjudication')
    return {'legacy_units': 117, 'literal_equal': 116, 'identity_changes': 1, 'empty_source_tables': 4,
            'retained_producer_blockers': 3, 'scope': 'locators only, no semantic closure or N/A', 'proof_flags': base.FLAGS}


if __name__ == '__main__':
    print(json.dumps(validate(base.decode(MAP.read_bytes())), ensure_ascii=False))
