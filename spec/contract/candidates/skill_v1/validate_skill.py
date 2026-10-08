#!/usr/bin/env python3
"""Finite Skill content/classification oracle; no parser, execution or use grant."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct13_records', ROOT.parent / 'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context': '74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope': 'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor': '68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture': '65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items():
    launcher.checked(ROOT.parent / 'lineage_v1/schemas' / (name + '.schema.json'), sha)
NO_GRANTS = {name: False for name in ('installation', 'activation', 'resolution', 'dispatch',
    'parsing', 'rendering', 'execution', 'safety', 'authorization', 'minimum_test_admission',
    'qualification', 'business_use', 'production_use', 'public_compatibility', 'freeze_input', 'maturity')}
SOURCE_SPEC = (
    ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Skill package content identity and classification', '## Ownership and deferred surface'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '### F7: Skill content classification non-grant', None),
    ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02-007-R1 -->', '<!-- ADR-CANONICAL-START:ADR-BP03-001-R1 -->'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Skill safety predicate', '## Artifact scan predicate'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Directed consumption and operation authorization', '## Ownership and deferred surface'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'),
    ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Skill lifecycle and interoperability', '## Offerings and deterministic selection'),
)


def ordered(values):
    return sorted(values, key=common.canonical_json)


def unique_ordered(refs, code):
    need(refs == ordered(refs) and len(set(map(c.key, refs))) == len(refs), code)


def input_cut(db):
    return c.digest({'records': sorted(c.digest(row) for row in db['records']),
                     'current': ordered(db['current']), 'lineage': c.digest(db['lineage'])})


def bounded(value, definition):
    if definition not in ('envelope', 'database'):
        common.json_value(value)
        return 0
    def shape(x, fields):
        need(type(x) is dict and set(x) == set(fields), 'container-shape')
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x)
        total += len(common.canonical_json(x))
        need(total <= 512 * 1024, 'envelope-size')
    if definition == 'envelope':
        shape(value, ['database', 'request', 'payload_digest'])
        charge(value['request'])
        charge(value['payload_digest'])
        value = value['database']
    shape(value, ['records', 'current', 'lineage'])
    need(type(value['records']) is list and len(value['records']) <= 128, 'record-count')
    for row in value['records']:
        charge(row)
    charge(value['current'])
    charge(value['lineage'])
    return total


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/skill.schema.json')
        need(data.get('$id') == 'urn:veronica:ct13:unissued:skill' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'unknown-schema-check')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values():
                    inspect(child)
            elif type(x) is list:
                for child in x:
                    inspect(child)
        inspect(data)
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)
        self.lineage = c.reuse.Schemas()

    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'unknown-schema')
        v = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(v.iter_errors(value), None) is None, 'schema')
        c.labels(value)
        def labels(x):
            if type(x) is dict:
                for k, value in x.items():
                    if k in ('name', 'purpose', 'representation', 'media_claim') and type(value) is str:
                        common.identity_parts(['ct13.label', k, value])
                    labels(value)
            elif type(x) is list:
                for child in x:
                    labels(child)
        labels(value)


class Database(c.Database):
    def __init__(self, data, schemas):
        super().__init__(data, schemas)
        self.lineage = c.reuse.Snapshot(data['lineage'], schemas.lineage)


def manifest(db, entries, closure, scope):
    need(entries == sorted(entries, key=lambda x: x['name']) and len({x['name'] for x in entries}) == len(entries), 'entry-order')
    for entry in entries:
        name = entry['name']
        need('\\' not in name and all(p not in ('', '.', '..') for p in name.split('/')), 'entry-name')
    unique_ordered(closure, 'closure-order')
    seen, active, contents = set(), set(), []
    def visit(ref):
        key = c.key(ref)
        need(key not in active, 'content-cycle')
        if key in seen:
            return
        need(len(seen) < 32, 'closure-limit')
        seen.add(key)
        active.add(key)
        node = db.resolve(ref, 'content', current=True)
        db.lineage.scope(node['scope'])
        need(node['scope'] == scope, 'content-scope')
        raw = bytes.fromhex(node['content_hex'])
        need(node['content_digest'] == 'sha256:' + hashlib.sha256(raw).hexdigest() and node['content_length'] == len(raw), 'content-bytes')
        for name in ('provenance', 'lineage', 'references'):
            unique_ordered(node[name], name + '-order')
        for child in node['references']:
            visit(child)
        contents.append(dict(subject=ref, content_digest=node['content_digest'], content_length=node['content_length'],
            provenance=node['provenance'], lineage=node['lineage'], references=node['references']))
        active.remove(key)
    for entry in entries:
        visit(entry['content'])
    contents.sort(key=lambda x: common.canonical_json(x['subject']))
    need([x['subject'] for x in contents] == closure, 'content-closure')
    return dict(entries=entries, contents=contents, total_length=sum(x['content_length'] for x in contents))


class Model:
    def __init__(self, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._records, self._heads, self._decisions, self._bindings = {}, {}, {}, {}
        self._observed_heads, self._attestations, self._replays = {}, {}, {}
        self._attestation_conflicts = set()
        self._history, self._lineage, self._bytes = [], None, 0
        need(type(history) in (list, tuple) and len(history) <= 32, 'history-limit')
        total = 0
        for e in history:
            self.schemas.check(e)
            total += bounded(e, 'envelope')
            need(total <= 4 * 1024 * 1024, 'history-size')
        for e in history:
            need(e['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), revisions=list(self._heads.values()),
                                  classifications=list(self._decisions.values())))

    def history(self):
        return copy.deepcopy(self._history)

    def resolve(self, ref, kind):
        row = self._records.get(c.key(ref))
        need(ref['kind'] == kind and row is not None and row['ref'] == ref, 'unresolved-skill')
        return copy.deepcopy(row['payload'])

    def prepare(self, envelope):
        self.schemas.check(envelope)
        e = copy.deepcopy(envelope)
        q, db = e['request'], Database(e['database'], self.schemas)
        need(q['input_cut'] == input_cut(e['database']), 'input-cut')
        need(e['payload_digest'] == c.digest(q), 'payload-digest')
        db.lineage.scope(q['scope'])
        db.lineage.actor(q['actor'])
        actor_scope = db.lineage.actor_scope(q['actor'])
        for field in ('business_application', 'client_application', 'tenant'):
            if field in actor_scope and field in q['scope']:
                need(actor_scope[field] == q['scope'][field], 'actor-lineage')
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        return e, q, db, bindings

    def is_current(self, db, ref):
        current = db.current.get(c.slot(ref))
        observed = self._observed_heads.get(c.slot(ref))
        provided = [int(row['ref']['revision']) for row in db.data['records'] if c.slot(row['ref']) == c.slot(ref)]
        return (current == ref and bool(provided) and int(ref['revision']) == max(provided) and
                (observed is None or int(ref['revision']) >= int(observed['revision'])))

    def classifier(self, db, q):
        config = db.resolve(q['classifier'], 'classifier', current=True)
        need(self.is_current(db, q['classifier']), 'classifier-observed-rollback')
        db.lineage.scope(config['scope'])
        need(config['scope'] == q['scope'] and config['purpose'] == q['purpose'], 'classifier-boundary')
        return config

    def current_subject(self, q):
        p = self.resolve(q['subject'], 'skill-revision')
        need(self._heads.get(p['skill']['id']) == q['subject'], 'skill-not-current')
        need((p['scope'], p['purpose']) == (q['scope'], q['purpose']), 'skill-boundary')
        return p

    def attestation_state(self, db):
        bindings, conflicts = dict(self._attestations), set(self._attestation_conflicts)
        for row in db.data['records']:
            if row['ref']['kind'] == 'observation':
                p = row['payload']
                key = c.key(p['attestation'])
                if key in bindings and bindings[key] != p:
                    conflicts.add(key)
                bindings.setdefault(key, p)
        return bindings, conflicts

    def assess(self, db, q, package):
        """Unknown domain inputs yield unresolved; corrupt encodings were rejected."""
        reasons, config = set(), None
        try:
            config = self.classifier(db, q)
        except Rejection:
            reasons.add('classifier-unresolved')
        try:
            actual = manifest(db, package['manifest']['entries'], package['closure'], q['scope'])
            if actual != package['manifest'] or any(not self.is_current(db, ref) for ref in package['closure']):
                reasons.add('content-drift')
        except Rejection:
            reasons.add('content-unresolved')
        reports = []
        for ref in db.current.values():
            if ref['kind'] == 'observation':
                body = db.resolve(ref)
                if body['package'] == q['subject'] and body['classifier'] == q['classifier']:
                    reports.append((ref, body))
        if len(reports) != len(package['closure']) or set(c.key(p['subject']) for _, p in reports) != set(map(c.key, package['closure'])):
            reasons.add('coverage-closure')
        selected, behaviors = [], []
        _, conflicts = self.attestation_state(db)
        for node in package['manifest']['contents']:
            candidates = [(r, p) for r, p in reports if p['subject'] == node['subject']]
            if len(candidates) != 1:
                reasons.add('coverage-ambiguous-or-missing')
                continue
            ref, p = candidates[0]
            selected.append(ref)
            if not self.is_current(db, ref):
                reasons.add('observation-stale')
            if (p['scope'], p['purpose'], p['content_digest'], p['content_length']) != (
                    q['scope'], q['purpose'], node['content_digest'], node['content_length']):
                reasons.add('observation-binding')
            if config is None or (p['engine'], p['representation']) != (config['engine'], config['representation']):
                reasons.add('classifier-evidence-binding')
            if p['observed_references'] != node['references']:
                reasons.add('reference-coverage')
            if p['coverage'] != 'complete' or p['status'] != 'observed':
                reasons.add('coverage-unresolved')
            if p['behavior'] in ('unknown', 'dynamic_load', 'dynamic_download'):
                reasons.add('behavior-unresolved')
            if c.key(p['attestation']) in conflicts:
                reasons.add('attestation-reused')
            behaviors.append(p['behavior'])
        if selected != q['evidence']:
            reasons.add('evidence-selection')
        outcome = 'unresolved' if reasons else ('executable_bearing' if any(x != 'non_executable' for x in behaviors) else 'declarative_only')
        return outcome, sorted(reasons), selected

    def apply(self, envelope):
        e, q, db, bindings = self.prepare(envelope)
        need(q['operation'] in ('revise', 'classify'), 'mutation-operation')
        old = self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(old[1])
        need(len(self._history) < 32, 'history-limit')
        size = bounded(e, 'envelope')
        need(self._bytes + size <= 4 * 1024 * 1024, 'history-size')
        if self._lineage is not None:
            self._lineage.preserved_by(db.lineage)
        request = c.record('skill-request', c.digest(['ct13.request', q['idempotency']]),
                           dict(request=q, payload_digest=e['payload_digest']))
        fresh, decision = [request], None
        outcome = None
        if q['operation'] == 'revise':
            need(q['name'] not in ('*', 'latest', 'current'), 'implicit-identity')
            identity = c.digest(['ct13.skill', q['scope'], q['name']])
            previous = self._heads.get(identity)
            need(q['expected'] == previous, 'skill-expected-current')
            self.classifier(db, q)
            value = manifest(db, q['entries'], q['closure'], q['scope'])
            need(all(self.is_current(db, ref) for ref in q['closure']), 'content-observed-rollback')
            if previous is None:
                skill = c.record('skill', identity, dict(issuer='BP02', name=q['name'], scope=q['scope']))
                fresh.append(skill)
            else:
                skill = self._records[c.key(self.resolve(previous, 'skill-revision')['skill'])]
            number = str(int(previous['revision']) + 1) if previous else '1'
            revision = c.record('skill-revision', identity, dict(issuer='BP02', skill=skill['ref'],
                previous=previous, request=request['ref'], scope=q['scope'], purpose=q['purpose'],
                manifest=value, manifest_digest=c.digest(value), closure=q['closure'], classifier_input=q['classifier']), number)
            fresh.append(revision)
            revision_ref = revision['ref']
        else:
            package = self.current_subject(q)
            revision_ref = q['subject']
            previous = self._decisions.get(c.key(revision_ref))
            need(q['expected'] == previous, 'classification-expected-current')
            outcome, reasons, selected = self.assess(db, q, package)
            number = str(int(previous['revision']) + 1) if previous else '1'
            classification = c.record('skill-classification', c.digest(['ct13.classification', revision_ref]),
                dict(issuer='BP02', subject=revision_ref, previous=previous, request=request['ref'],
                     scope=q['scope'], purpose=q['purpose'], manifest_digest=package['manifest_digest'],
                     classifier=q['classifier'], evidence=q['evidence'], selected_coverage=selected,
                     outcome=outcome, reasons=reasons, input_cut=q['input_cut']), number)
            fresh.append(classification)
            decision = classification['ref']
            identity = package['skill']['id']
        result = dict(fixture_conformant=True, revision=revision_ref, classification=decision, records=fresh, **NO_GRANTS)
        if outcome is not None:
            result['outcome'] = outcome
        # All checks precede mutation. Every supplied row is an admitted input
        # revision, including newer rows obscured by an inconsistent current ref.
        # Remember those too, so omitting a known newer revision cannot restore
        # an old classifier/content/observation after an unresolved decision.
        for row in fresh:
            self._records[c.key(row['ref'])] = copy.deepcopy(row)
            bindings[c.key(row['ref'])] = row['ref']['digest']
        self._heads[identity] = revision_ref
        if decision is not None:
            self._decisions[c.key(revision_ref)] = decision
        for row in db.data['records']:
            ref = row['ref']
            prior = self._observed_heads.get(c.slot(ref))
            if prior is None or int(ref['revision']) > int(prior['revision']):
                self._observed_heads[c.slot(ref)] = copy.deepcopy(ref)
        evidence_bindings, evidence_conflicts = self.attestation_state(db)
        self._attestations = copy.deepcopy(evidence_bindings)
        self._attestation_conflicts = evidence_conflicts
        self._bindings, self._lineage = bindings, db.lineage
        self._history.append(e)
        self._bytes += size
        self._replays[q['idempotency']] = (e['payload_digest'], copy.deepcopy(result))
        return copy.deepcopy(result)

    def consume(self, envelope):
        e, q, db, _ = self.prepare(envelope)
        need(q['operation'] == 'consume', 'consume-operation')
        package = self.current_subject(q)
        if self._lineage is not None:
            self._lineage.preserved_by(db.lineage)
        need(self._decisions.get(c.key(q['subject'])) == q['classification'], 'classification-not-current')
        decision = self.resolve(q['classification'], 'skill-classification')
        need((q['classifier'], q['evidence'], q['input_cut']) == (
            decision['classifier'], decision['evidence'], decision['input_cut']), 'classification-input-drift')
        outcome, reasons, selected = self.assess(db, q, package)
        need((outcome, reasons, selected) == (decision['outcome'], decision['reasons'], decision['selected_coverage']), 'classification-reassessment')
        return dict(fixture_conformant=True, classification_input_conformant=True, outcome=outcome, **NO_GRANTS)


def check_source():
    sources = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode()
        tail = text.split(start, 1)[1]
        sources.append(dict(member=name, sha256=sha, start=start, end=end,
                            content=start + (tail.split(end, 1)[0] if end is not None else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': sources}, 'source-projection-drift')


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args()
    check_source()
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_skill_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
