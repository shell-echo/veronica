#!/usr/bin/env python3
"""CT04 pure source/bundle checks. No state writer, operation grant or runtime proof."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT04 run.py with trusted host Python -I -S -B')
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
reuse = launcher.load_checked('_ct04_checked_lineage', ROOT.parent / 'lineage_v1/validate_lineage.py', launcher.HELPER_SHA)
common, reject, Rejection = reuse.common, reuse.reject, reuse.Rejection
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource, Unresolvable

IDS = {n: 'urn:veronica:ct04:unissued:' + n for n in ('composition', 'fixture')}
MEMBER = '01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md'
MEMBER_SHA = '18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e'
TABLES = {
    'owners': ('## Logical context and fact authority matrix', '### Writer exclusion rules', 15),
    'patterns': ('## Cross-context consistency patterns', '## Failure convergence matrix', 7),
    'failures': ('## Failure convergence matrix', '## Information layers', 11),
    'layers': ('## Information layers', 'Negative layer fixtures:', 4),
    'negative_layers': ('Negative layer fixtures:', '## Kernel Admission Matrix', 4),
}
TABLE_KEYS = dict(zip(TABLES, ('Logical context', 'Boundary shape', 'Failure point', 'Layer', 'Attempt')))
OWNERS = {'Lineage and Identity': 'Lineage Authority', 'Execution': 'Execution Authority',
          'Context and Workspace': 'Context Authority selected by BP01'}
PROBES = {
    'recording_overrides_execution': ('bp00.layers', 'observation-not-state'),
    'telemetry_finalizes_possibly_dispatched': ('bp00.layers', 'unresolved-not-zero'),
    'audit_after_image_creates_state': ('bp00.layers', 'audit-not-state'),
    'revoked_projection_restores_authority': ('bp00.layers', 'projection-not-authority'),
    'provider_observation_writes_state': ('bp00.writers', 'observation-not-state'),
    'gateway_owns_decision': ('bp00.writers', 'enforcer-not-owner'),
    'reconciler_owns_decision': ('bp00.writers', 'reconciler-not-owner'),
    'timeout_means_not_dispatched': ('bp00.failures', 'unknown-not-safe-retry'),
    'artifact_exists_means_deliverable': ('bp00.failures', 'storage-not-eligibility'),
    'telemetry_export_failure_changes_state': ('bp04.telemetry', 'export-not-state'),
    'partial_recording_changes_state': ('bp00.layers', 'observation-not-state'),
    'delete_one_layer_completes_all': ('bp03.retention', 'incomplete-copy-coverage'),
    'digest_retained_forever': ('bp03.retention', 'retention-requires-policy'),
    'absence_proves_deletion': ('bp03.retention', 'absence-not-completion'),
    'retention_not_required_authorizes_deletion': ('bp03.retention', 'retention-not-authorization'),
}


def expected_catalog():
    text = launcher.checked(launcher.BLUEPRINT / MEMBER, MEMBER_SHA).decode('utf-8')
    result = {'encoding': 'ct04-source-tables-v1', 'blueprint_revision': launcher.REVISION}
    for name, (start, end, count) in TABLES.items():
        if text.count(start) != 1:
            reject('semantic', 'source-table')
        section = text.split(start, 1)[1].split(end, 1)[0]
        rows = [line for line in section.splitlines() if line.startswith('|')]
        if len(rows) != count + 2:
            reject('semantic', 'source-table')
        columns = [x.strip() for x in rows[0].strip('|').split('|')]
        values = []
        for row in rows[2:]:
            cells = [x.strip() for x in row.strip('|').split('|')]
            if len(cells) != len(columns): reject('semantic', 'source-table')
            values.append(dict(zip(columns, cells)))
        result[name] = values
    exclusions = text.split('### Writer exclusion rules', 1)[1].split('## Cross-context consistency patterns', 1)[0]
    result['writer_exclusions'] = [line[2:] for line in exclusions.splitlines() if line.startswith('- ')]
    if len(result['writer_exclusions']) != 6: reject('semantic', 'source-table')
    return result


class Catalog:
    def __init__(self, data):
        common.json_value(data)
        if data != expected_catalog(): reject('semantic', 'source-projection-drift')
        self._data = copy.deepcopy(data)
        self._rows = {table: {r[TABLE_KEYS[table]]: r for r in self._data[table]} for table in TABLES}
        for context, writer in OWNERS.items():
            if self.row('owners', context)['Sole authoritative writer'] != writer:
                reject('semantic', 'source-owner-drift')

    def row(self, table, key):
        if table not in self._rows or key not in self._rows[table]: reject('semantic', 'unknown-source-row')
        return copy.deepcopy(self._rows[table][key])


def no_retrieve(uri):
    raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, root=ROOT / 'schemas'):
        if {p.name for p in root.iterdir()} != {n + '.schema.json' for n in IDS}: reject('shape', 'schema-closure')
        data = {n: common.read_json(root / (n + '.schema.json')) for n in IDS}
        for name, schema in data.items():
            if schema.get('$id') != IDS[name] or schema.get('$schema') != common.DIALECT:
                reject('shape', 'schema-identity')
            self.refs(schema)
            Draft202012Validator.check_schema(schema)
        registry = Registry(retrieve=no_retrieve).with_resources((IDS[n], Resource.from_contents(s)) for n, s in data.items())
        self._validators = {n: Draft202012Validator(s, registry=registry) for n, s in data.items()}

    @staticmethod
    def refs(value):
        if type(value) is dict:
            if 'format' in value or '$dynamicRef' in value: reject('shape', 'unknown-check')
            if '$ref' in value and value['$ref'].split('#', 1)[0] not in ('', *IDS.values()): reject('shape', 'schema-reference')
            for v in value.values(): Schemas.refs(v)
        elif type(value) is list:
            for v in value: Schemas.refs(v)

    def check(self, name, value, definition=None):
        common.json_value(value)
        if name not in self._validators: reject('shape', 'unknown-check')
        validator = self._validators[name]
        if definition is not None:
            if definition not in validator.schema.get('$defs', {}): reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': IDS[name] + '#/$defs/' + definition})
        try:
            if next(validator.iter_errors(value), None) is not None: reject('shape', 'schema')
        except Unresolvable:
            reject('shape', 'schema-reference')


def labels(value):
    if type(value) is str:
        common.identity_parts(['ct04.fixture.label', 'fixture.owner', value])
    elif type(value) is dict:
        for v in value.values(): labels(v)
    elif type(value) is list:
        for v in value: labels(v)


class Snapshot:
    def __init__(self, data, schemas, catalog):
        schemas.check('composition', data)
        labels(data)
        self._schemas, self._catalog = schemas, catalog
        self._data = copy.deepcopy(data)
        self._sources = {}
        for source in self._data['sources']:
            key = (source['ref']['id'], source['ref']['revision'])
            if key in self._sources: reject('semantic', 'duplicate-source')
            self._sources[key] = source
        self._registries = {}
        for group in ('messages', 'cuts', 'recordings', 'events'):
            self._registries[group] = {}
            for entry in self._data[group]:
                if entry['id'] in self._registries[group]: reject('semantic', 'duplicate-declaration')
                self._registries[group][entry['id']] = entry
        for message in self._data['messages']: self.source(message['source'])
        for cut in self._data['cuts']:
            seen = set()
            for ref in cut['sources']:
                self.source(ref)
                key = (ref['id'], ref['revision'])
                if key in seen: reject('semantic', 'duplicate-cut-source')
                seen.add(key)
        self._receipts = {}
        for receipt in self._data['receipts']:
            message = self.entry('messages', receipt['message_id'])
            result = self.source(receipt['result'])
            if receipt['message_id'] in self._receipts: reject('semantic', 'duplicate-receipt')
            if receipt['payload_digest'] != message['payload_digest']: reject('semantic', 'message-conflict')
            if result['context'] != message['consumer_context']: reject('semantic', 'consumer-context')
            self._receipts[receipt['message_id']] = receipt
        for recording in self._data['recordings']:
            self.entry('cuts', recording['cut_id'])
            if recording['present'] != (recording['integrity_digest'] is not None): reject('semantic', 'recording-presence')
        for event in self._data['events']: self.entry('cuts', event['cut_id'])

    def source(self, ref):
        key = (ref['id'], ref['revision'])
        value = self._sources.get(key)
        if value is None: reject('semantic', 'unknown-source')
        if value['ref'] != ref: reject('semantic', 'source-binding')
        return copy.deepcopy(value)

    def entry(self, group, key):
        value = self._registries[group].get(key)
        if value is None: reject('semantic', 'unknown-declaration')
        return copy.deepcopy(value)

    def cut(self, identity, value):
        declared = self.entry('cuts', identity)
        if value != declared: reject('semantic', 'source-cut-binding')
        return declared

    @staticmethod
    def writer(context, claimed):
        if claimed != OWNERS[context]: reject('semantic', 'wrong-writer')

    def evaluate(self, check, value):
        self._schemas.check('composition', value, check)
        labels(value)
        if check == 'rule':
            if value['row'] != self._catalog.row(value['table'], value['key']): reject('semantic', 'source-rule')
            return 'source-rule-preserved'
        if check == 'publication':
            source = self.source(value['source'])
            self.writer(source['context'], value['source_writer'])
            self.writer(source['context'], value['outbox_writer'])
            self.source(value['outbox_source'])
            if value['source'] != value['outbox_source']: reject('semantic', 'outbox-source')
            if value['source_transaction'] != value['outbox_transaction']: reject('semantic', 'split-transaction')
            return 'publication-grouping-consistent'
        if check == 'inbox':
            message = self.entry('messages', value['message']['id'])
            if value['message'] != message: reject('semantic', 'message-binding')
            result = self.source(value['result'])
            if result['context'] != message['consumer_context']: reject('semantic', 'consumer-context')
            for field in ('receipt_writer', 'successor_writer', 'watermark_writer'):
                self.writer(message['consumer_context'], value[field])
            if value['attempt_writer'] != 'Inbox Reliability Authority': reject('semantic', 'wrong-attempt-writer')
            tx = [value[k] for k in ('receipt_transaction', 'successor_transaction', 'watermark_transaction')]
            if value['outbox_transaction'] is not None: tx.append(value['outbox_transaction'])
            if len(set(tx)) != 1: reject('semantic', 'split-transaction')
            prior = self._receipts.get(message['id'])
            if prior is not None and prior['result'] != value['result']: reject('semantic', 'duplicate-outcome-conflict')
            return 'existing-receipt-preserved' if prior is not None else 'incoming-grouping-consistent'
        if check == 'audit':
            self.source(value['action'])
            if value['writer'] != 'Audit Append Authority': reject('semantic', 'wrong-audit-writer')
            if value['record_source'] is not None and value['record_source'] != value['action']: reject('semantic', 'audit-source')
            if (value['record_source'] is None) != (value['audit_transaction'] is None): reject('semantic', 'audit-presence')
            if value['obligation_source'] is not None and value['obligation_source'] != value['action']: reject('semantic', 'audit-source')
            if value['placement'] == 'local':
                if value['obligation_source'] is not None or value['obligation_durable'] or value['obligation_transaction'] is not None:
                    reject('shape', 'audit-local-branch')
                if value['record_source'] is None or value['action_transaction'] != value['audit_transaction']:
                    reject('semantic', 'audit-local-atomicity')
            else:
                if value['obligation_source'] != value['action'] or not value['obligation_durable']:
                    reject('semantic', 'expected-audit-unresolved')
                if value['obligation_transaction'] != value['action_transaction']:
                    reject('semantic', 'audit-obligation-split')
                if value['audit_transaction'] == value['action_transaction']:
                    reject('semantic', 'audit-cross-transaction')
            return 'audit-missing-append-visible' if value['record_source'] is None else 'audit-binding-consistent'
        if check == 'recording':
            declaration = self.entry('recordings', value['recording']['id'])
            if value['recording'] != declaration: reject('semantic', 'recording-binding')
            if value['writer'] != 'Recording Append Authority': reject('semantic', 'wrong-recording-writer')
            cut = self.cut(declaration['cut_id'], value['source_cut'])
            if value['claim_complete'] and (not declaration['present'] or declaration['gaps']): reject('semantic', 'recording-incomplete')
            if value['regenerate'] and (not declaration['transform_available'] or
                    any(not self.source(ref)['available'] for ref in cut['sources'])): reject('semantic', 'regeneration-unresolved')
            return 'recording-bindings-preserved'
        if check == 'event':
            event = self.entry('events', value['event']['id'])
            if event != value['event']: reject('semantic', 'event-binding')
            self.cut(event['cut_id'], value['source_cut'])
            if value['writer'] != 'Platform Event and Operability Authority': reject('semantic', 'wrong-event-writer')
            if value['ordering_scope'] != event['stream']: reject('semantic', 'stream-order-scope')
            if value['claim_source_state']: reject('semantic', 'event-not-state')
            if value['claim_gap_free'] and event['gaps']: reject('semantic', 'event-gap-hidden')
            return 'event-bindings-preserved'
        if check == 'probe': reject('semantic', PROBES[value['kind']][1])
        reject('shape', 'unknown-check')


def validate_source(case):
    check = case['check']
    if check == 'rule':
        # Invalid raw rule inputs use the rule family's source key too.
        expected = 'bp00.tables'
    elif check == 'probe':
        raw = case['input']
        if type(raw) is not dict or raw.get('kind') not in PROBES: reject('shape', 'unknown-probe')
        expected = PROBES[raw['kind']][0]
    else:
        expected = {'publication': 'bp04.publication', 'inbox': 'bp04.inbox', 'audit': 'bp00.audit',
                    'recording': 'bp00.recording', 'event': 'bp04.events'}.get(check)
    if expected is None: reject('shape', 'unknown-check')
    if case['source'] != expected: reject('semantic', 'fixture-source')


def run_fixtures(root=ROOT):
    schemas = Schemas(root / 'schemas')
    catalog = Catalog(common.read_json(root / 'catalog.json'))
    if {p.name for p in (root / 'fixtures').iterdir()} != {'boundaries.json'}: reject('shape', 'fixture-closure')
    data = common.read_json(root / 'fixtures/boundaries.json')
    schemas.check('fixture', data)
    snapshot = Snapshot(data['context'], schemas, catalog)
    seen = set()
    for case in data['cases']:
        if case['id'] in seen: reject('semantic', 'duplicate-fixture')
        seen.add(case['id'])
        validate_source(case)
        try:
            actual = {'outcome': 'pass', 'value': snapshot.evaluate(case['check'], case['input'])}
        except Rejection as exc:
            actual = {'outcome': 'reject', 'layer': exc.layer, 'code': exc.code}
        if actual != case['expected']: raise AssertionError('%s: expected %r, got %r' % (case['id'], case['expected'], actual))
    return {'result': 'bounded-composition-artifact-validation-pass', 'fixtures': len(seen),
            'catalog_rows': {name: spec[2] for name, spec in TABLES.items()}, 'writer_exclusions': 6,
            'platform_gate': False, 'operation_authorized': False, 'state_changed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', required=True, action='store_true')
    parser.parse_args()
    print(json.dumps(run_fixtures(), indent=2))
