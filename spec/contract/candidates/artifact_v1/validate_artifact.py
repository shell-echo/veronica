#!/usr/bin/env python3
"""Finite BP02 Artifact oracle. No live authority, storage or delivery effects."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct11_records', ROOT.parent / 'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context': '74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope': 'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor': '68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture': '65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items():
    launcher.checked(ROOT.parent / 'lineage_v1/schemas' / (name + '.schema.json'), sha)
ROLES = ('classification', 'privacy', 'lifecycle', 'export', 'content-safety',
         'interpretation', 'scan', 'data-handling', 'authorization')
NO_GRANTS = dict(operation_authorized=False, physical_delivery=False,
                 cleanup_proven=False, platform_gate=False)
SOURCE_SPEC = (
    ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Artifact identity lineage lifecycle and eligibility', '## Transformation operation lifecycle and semantic completion'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '### F5: Artifact lineage and eligibility', '### F6: Transformation semantic completion'),
    ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02-005-R1 -->', '<!-- ADR-CANONICAL-START:ADR-BP02-006-R1 -->'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Classification and handling', '## Retention, hold, and deletion'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Artifact scan predicate', '## Ownership and deferred surface'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Provider convergence, delivery, and migration', '## Capacity authority'),
)


def ordered(refs):
    return sorted(refs, key=common.canonical_json)


def input_cut(data):
    return c.digest({'records': sorted(c.digest(r) for r in data['records'] if r['ref']['kind'] != 'predicate'),
                     'current': ordered([r for r in data['current'] if r['kind'] != 'predicate']),
                     'lineage': c.digest(data['lineage'])})


def payload_digest(e):
    return c.digest({'request': e['request'], 'proofs': e['proofs']})


def envelope_size(e):
    return sum(len(common.canonical_json(x)) for x in [e['request'], e['proofs'],
        e['database']['current'], e['database']['lineage'], *e['database']['records']])


def bounded(value, definition):
    if definition not in ('database', 'envelope'):
        common.json_value(value)
        return
    def shape(x, keys):
        need(type(x) is dict and set(x) == set(keys), 'container-shape')
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x)
        total += len(common.canonical_json(x))
        need(total <= 512 * 1024, 'envelope-size')
    if definition == 'envelope':
        shape(value, ['database', 'request', 'proofs', 'payload_digest'])
        charge(value['request'])
        charge(value['proofs'])
        charge(value['payload_digest'])
        value = value['database']
    shape(value, ['records', 'current', 'lineage'])
    need(type(value['records']) is list and len(value['records']) <= 128, 'record-count')
    for row in value['records']:
        charge(row)
    charge(value['current'])
    charge(value['lineage'])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/artifact.schema.json')
        need(data.get('$id') == 'urn:veronica:ct11:unissued:artifact' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def check(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'unknown-schema-check')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values():
                    check(child)
            elif type(x) is list:
                for child in x:
                    check(child)
        check(data)
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)
        self.lineage = c.reuse.Schemas()

    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'unknown-schema')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        if next(validator.iter_errors(value), None) is not None:
            common.reject('shape', 'schema')
        c.labels(value)
        # JCS canonicalization is not identity normalization.
        def labels(x):
            if type(x) is dict:
                for k, v in x.items():
                    if k in ('target', 'purpose', 'reason', 'declared_media', 'observed_media') and type(v) is str:
                        common.identity_parts(['ct11.label', k, v])
                    labels(v)
            elif type(x) is list:
                for child in x:
                    labels(child)
        labels(value)


class Database(c.Database):
    def __init__(self, data, schemas):
        super().__init__(data, schemas)
        self.lineage = c.reuse.Snapshot(data['lineage'], schemas.lineage)
        groups, source_bindings = {}, {}
        for row in self.data['records']:
            ref, p = row['ref'], row['payload']
            if ref['kind'] != 'source':
                continue
            self.lineage.scope(p['scope'])
            raw = bytes.fromhex(p['content_hex'])
            need(p['content_digest'] == 'sha256:' + hashlib.sha256(raw).hexdigest() and p['content_length'] == len(raw), 'content-mismatch')
            need(p['lineage'] and p['lineage'] == ordered(p['lineage']) and len(set(map(c.key, p['lineage']))) == len(p['lineage']), 'source-lineage')
            immutable = {k: v for k, v in p.items() if k != 'previous'}
            k = c.key(p['source'])
            need(k not in source_bindings or source_bindings[k] == immutable, 'source-content-rebind')
            source_bindings[k] = immutable
            groups.setdefault(c.slot(ref), []).append(ref)
        for slot, refs in groups.items():
            previous = None
            scope = None
            for index, ref in enumerate(sorted(refs, key=lambda r: int(r['revision'])), 1):
                p = self.resolve(ref)
                need(ref['revision'] == str(index) and p['previous'] == previous, 'source-history')
                need(scope is None or scope == p['scope'], 'source-lineage-rebind')
                scope = p['scope']
                previous = ref
            need(slot not in self.current or self.current[slot] == previous, 'source-current-rollback')


def proof_check(db, q, refs, positive):
    need(len(refs) == len(ROLES) and len(set(map(c.key, refs))) == len(refs), 'predicate-closure')
    prior = []
    for ref, role in zip(refs, ROLES):
        p = db.resolve(ref, 'predicate', current=True)
        need((p['issuer'], p['role'], p['request_digest']) == ('BP03', role, c.digest(q)), 'predicate-binding')
        candidates = [r for r in db.current.values() if r['kind'] == 'predicate' and
                      tuple(db.resolve(r)[k] for k in ('issuer', 'role', 'request_digest')) == ('BP03', role, c.digest(q))]
        need(candidates == [ref], 'ambiguous-predicate')
        need(p['upstream'] == prior, 'predicate-order')
        if positive or role == 'authorization':
            need(p['outcome'] == 'permit', 'predicate-not-permit')
        prior.append(ref)


def artifact_id(scope, target):
    need(target not in ('*', 'latest', 'current'), 'implicit-identity')
    return common.canonical_json(['ct11.artifact', scope, target]).decode()


class Model:
    """One fixture Artifact writer. Persisted model recovery replays full events."""
    def __init__(self, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._records, self._artifacts, self._versions, self._eligibility = {}, {}, {}, {}
        self._bindings, self._source_bindings, self._replays, self._history = {}, {}, {}, []
        self._history_bytes, self._source_heads, self._lineage = 0, {}, None
        need(type(history) in (list, tuple) and len(history) <= 32, 'history-limit')
        # Bound each event before inspecting domain content, then the whole journal.
        total = 0
        for envelope in history:
            self.schemas.check(envelope)
            total += envelope_size(envelope)
            need(total <= 4 * 1024 * 1024, 'history-size')
        for envelope in history:
            need(envelope['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(envelope)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), versions=list(self._versions.values()),
                                  eligibility=list(self._eligibility.values())))

    def history(self):
        return copy.deepcopy(self._history)

    def resolve(self, ref, kind):
        need(ref['kind'] == kind, 'reference-kind')
        row = self._records.get(c.key(ref))
        need(row is not None and row['ref'] == ref, 'unresolved-artifact')
        return copy.deepcopy(row['payload'])

    def prepare(self, envelope):
        self.schemas.check(envelope)
        e = copy.deepcopy(envelope)
        db, q = Database(e['database'], self.schemas), e['request']
        db.bind(e)
        need(q['input_cut'] == input_cut(e['database']), 'input-cut')
        need(e['payload_digest'] == payload_digest(e), 'payload-digest')
        db.lineage.scope(q['scope'])
        db.lineage.actor(q['actor'])
        actor_scope = db.lineage.actor_scope(q['actor'])
        # Actors and content may not cross product/client/tenant lineage. BP03
        # independently supplies authorization; a principal may target its tenant.
        for field in ('business_application', 'client_application', 'tenant'):
            if field in actor_scope and field in q['scope']:
                need(actor_scope[field] == q['scope'][field], 'actor-lineage')
        for ref in c.walk_refs(e):
            need(c.key(ref) not in self._bindings or self._bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
        for row in db.data['records']:
            if row['ref']['kind'] == 'source':
                p = row['payload']
                value = {k: v for k, v in p.items() if k != 'previous'}
                need(c.key(p['source']) not in self._source_bindings or self._source_bindings[c.key(p['source'])] == value, 'source-content-rebind')
        return e, db, q

    def source_for(self, db, subject, scope, current):
        version = self.resolve(subject, 'artifact-revision')
        artifact = self.resolve(version['artifact'], 'artifact')
        need(artifact['scope'] == scope, 'artifact-scope')
        source = db.resolve(version['source'], 'source', current=current)
        need(source['scope'] == scope, 'source-scope')
        return version, artifact, source

    def continuity(self, db):
        if self._lineage is not None:
            self._lineage.preserved_by(db.lineage)
        for slot, head in self._source_heads.items():
            current = db.current.get(slot)
            if current is not None:
                need(int(current['revision']) >= int(head['revision']), 'source-observed-rollback')

    def apply(self, envelope):
        e, db, q = self.prepare(envelope)
        need(q['operation'] in ('promote', 'eligibility'), 'mutation-operation')
        old = self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0] == e['payload_digest'], 'idempotency-conflict')
            # Historical receipt only: never mutate a head or grant new use.
            return copy.deepcopy(old[1])
        need(len(self._history) < 32, 'history-limit')
        size = envelope_size(e)
        need(self._history_bytes + size <= 4 * 1024 * 1024, 'history-size')
        self.continuity(db)
        positive = q['operation'] == 'promote' or q['outcome'] == 'eligible'
        proof_check(db, q, e['proofs'], positive)
        fresh = []
        if q['operation'] == 'promote':
            source = db.resolve(q['source'], 'source', current=True)
            need(source['scope'] == q['scope'], 'source-scope')
            identity = artifact_id(q['scope'], q['target'])
            head = self._versions.get(identity)
            need(q['expected'] == head, 'artifact-expected-current')
            if head is None:
                artifact = c.record('artifact', identity, {'issuer': 'BP02', 'scope': q['scope'], 'name': q['target']})
                fresh.append(artifact)
                number = 1
            else:
                previous = self.resolve(head, 'artifact-revision')
                artifact = self._records[c.key(previous['artifact'])]
                number = previous['number'] + 1
            creation = c.record('promotion', 'ct11.promotion:' + c.digest(q['idempotency']),
                                {'issuer': 'BP02', 'request': q, 'proofs': e['proofs'], 'payload_digest': e['payload_digest']})
            revision_id = common.canonical_json(['ct11.artifact-revision', identity, str(number)]).decode()
            revision = c.record('artifact-revision', revision_id, dict(artifact=artifact['ref'], number=number,
                previous=head, source=q['source'], content_digest=source['content_digest'],
                content_length=source['content_length'], declared_media=source['declared_media'],
                observed_media=source['observed_media'], lineage=source['lineage'], producer=source['producer'],
                source_reference=source['source'], creation_decision=creation['ref']))
            fresh += [creation, revision]
            result = dict(disposition='applied', records=fresh, subject=revision['ref'], eligibility=None, **NO_GRANTS)
        else:
            version, artifact, source = self.source_for(db, q['subject'], q['scope'], positive)
            identity = version['artifact']['id']
            # An exact older immutable version may have independent eligibility;
            # a new version cannot inherit its predecessor's decision.
            slot = q['subject']['id']
            head = self._eligibility.get(slot)
            need(q['expected'] == head, 'eligibility-expected-current')
            sequence = int(head['revision']) + 1 if head else 1
            decision = c.record('eligibility', 'ct11.eligibility:' + c.digest(q['subject']),
                {'issuer': 'BP02', 'subject': q['subject'], 'scope': q['scope'], 'lineage': version['lineage'],
                 'reason': q['reason'], 'outcome': q['outcome'], 'previous': head, 'request': q, 'proofs': e['proofs'], 'payload_digest': e['payload_digest']}, str(sequence))
            fresh.append(decision)
            result = dict(disposition='applied', records=fresh, subject=q['subject'], eligibility=decision['ref'], **NO_GRANTS)
        # Prepare all output validation before changing any state.
        for row in fresh:
            common.json_value(row)
            need(c.key(row['ref']) not in self._records, 'immutable-record-conflict')
        bindings = dict(self._bindings)
        for ref in c.walk_refs([e, fresh]):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        for row in fresh:
            self._records[c.key(row['ref'])] = copy.deepcopy(row)
        if q['operation'] == 'promote':
            self._artifacts[identity] = artifact['ref']
            self._versions[identity] = revision['ref']
        else:
            self._eligibility[slot] = decision['ref']
        self._bindings = bindings
        self._lineage = db.lineage
        self._source_heads.update({slot: copy.deepcopy(ref) for slot, ref in db.current.items() if ref['kind'] == 'source'})
        for row in db.data['records']:
            if row['ref']['kind'] == 'source':
                p = row['payload']
                self._source_bindings[c.key(p['source'])] = {k: copy.deepcopy(v) for k, v in p.items() if k != 'previous'}
        self._replays[q['idempotency']] = (e['payload_digest'], copy.deepcopy(result))
        self._history.append(e)
        self._history_bytes += size
        return copy.deepcopy(result)

    def consume(self, envelope):
        e, db, q = self.prepare(envelope)
        need(q['operation'] == 'delivery.check', 'delivery-operation')
        self.continuity(db)
        version, artifact, source = self.source_for(db, q['subject'], q['scope'], True)
        need(self._eligibility.get(q['subject']['id']) == q['eligibility'], 'eligibility-not-current')
        decision = self.resolve(q['eligibility'], 'eligibility')
        need(decision['subject'] == q['subject'] and decision['scope'] == q['scope'], 'eligibility-subject')
        need(decision['outcome'] == 'eligible', 'not-eligible')
        proof_check(db, q, e['proofs'], True)
        return dict(fixture_conformant=True, delivery_prerequisites_conformant=True, **NO_GRANTS)


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode()
        content = start + text.split(start, 1)[1].split(end, 1)[0]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=content))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')


def main():
    import sys
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_artifact_contract import run_cases
    check_source()
    print(json.dumps(run_cases(), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args()
    main()
