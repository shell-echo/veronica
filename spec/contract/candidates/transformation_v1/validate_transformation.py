#!/usr/bin/env python3
"""Bounded BP02 transformation oracle; synthetic owners, no execution or grants."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
PINS = {
    'artifact_v1/run.py': '545f5d79b54430b73daa5e1735e50a1ddbcac33ba7cba1e950ea9d09c1299d98',
    'artifact_v1/validate_artifact.py': '96267cd3810c43b0b5c3969d00c17066a7c111b20b860274299eca626ecb7564',
    'artifact_v1/schemas/artifact.schema.json': '4907386d235ca39690c144044b7acb8c470c20aa8beddfdf18e09d18147f54ae',
    'provider_v1/run.py': 'ca9c860c5841a55b21daff939133082103862a8612c92d3df0c85277ca282dca',
    'provider_v1/validate_provider.py': 'b570fd261248d1e188f7519bcce2aae81378f55f288d7b00ffbb852b372c12c6',
    'provider_v1/schemas/provider.schema.json': '531381abb20ca54df87ecb8fbfda703bf4454901e892a2dc15de9e5be378d5d2',
}
for name, sha in PINS.items():
    launcher.checked(ROOT.parent / name, sha)
artifact = launcher.load_checked('_ct12_artifact', ROOT.parent / 'artifact_v1/validate_artifact.py', PINS['artifact_v1/validate_artifact.py'])
provider = launcher.load_checked('_ct12_provider', ROOT.parent / 'provider_v1/validate_provider.py', PINS['provider_v1/validate_provider.py'])
c, common, need = artifact.c, artifact.common, artifact.need
# The pinned candidates load independent primitive modules. Preserve their
# exception types rather than interpreting an unexpected exception as refusal.
Rejection = (artifact.Rejection, provider.Rejection)
ROLES = ('classification', 'privacy', 'lifecycle', 'export', 'content-safety',
         'interpretation', 'scan', 'trust-boundary', 'opaque-pass-through',
         'data-handling', 'authorization')
NO_GRANTS = dict(operation_authorized=False, invocation_created=False,
                 delivery_eligible=False, physical_delivery=False, platform_gate=False)
SOURCE_SPEC = (
    ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Transformation operation lifecycle and semantic completion', '## Skill package content identity and classification'),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '### F6: Transformation semantic completion', '### F7: Skill content classification non-grant'),
    ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02-006-R1 -->', '<!-- ADR-CANONICAL-START:ADR-BP02-007-R1 -->'),
    ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Context Engineering', '## Recovery and client observation'),
    ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Classification and handling', '## Retention, hold, and deletion'),
    ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Directed consumption and operation authorization', '## Ownership and deferred surface'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Dispatch knowledge and external side effects', '## Resource lifecycle, Lease, fencing, and time'),
)


def fingerprint(value):
    """Segmented JCS commitment; never raises the primitive's 64 KiB bound."""
    if type(value) is dict:
        return c.digest(['object', [[k, fingerprint(v)] for k, v in sorted(value.items())]])
    if type(value) is list:
        return c.digest(['array', [fingerprint(v) for v in value]])
    return c.digest(['scalar', value])


def input_cut(e):
    return fingerprint({k: e[k] for k in ('artifacts', 'content', 'provider')} | {
        'facts': {'records': [r for r in e['facts']['records'] if r['ref']['kind'] != 'predicate'],
                  'current': [r for r in e['facts']['current'] if r['kind'] != 'predicate']}})


def payload_digest(e):
    return c.digest({'request': e['request'], 'proofs': e['proofs']})


def actor_reference(actor):
    return dict(kind='actor', id=c.digest(['ct12.actor', actor]), revision='1', digest=c.digest(actor))


def producer_reference(revision):
    return {**revision, 'kind': 'producer-operation'}


def size_bound(value):
    # Bound structure and scalar allocations before recursive schema/domain work.
    count, size = 0, 0
    def visit(x, depth=0):
        nonlocal count, size
        count += 1
        need(count <= 120000 and depth <= 64, 'structure-limit')
        if type(x) is dict:
            need(len(x) <= 128 and all(type(k) is str for k in x), 'object-limit')
            for k, v in x.items():
                visit(k, depth + 1)
                visit(v, depth + 1)
        elif type(x) is list:
            need(len(x) <= 128, 'array-limit')
            for child in x:
                visit(child, depth + 1)
        else:
            common.json_value(x)
            size += len(common.canonical_json(x))
            need(size <= 6 * 1024 * 1024, 'envelope-size')
    visit(value)
    return size + count * 2


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/transformation.schema.json')
        need(data.get('$id') == 'urn:veronica:ct12:unissued:transformation' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
        self.artifact, self.provider = artifact.Schemas(), provider.Schemas()

    def check(self, value, definition='envelope'):
        size_bound(value)
        need(definition in self.validator.schema['$defs'], 'unknown-schema')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'schema')
        c.labels(value)
        def labels(x):
            if type(x) is dict:
                for k, v in x.items():
                    if k in ('name', 'target', 'semantics', 'purpose', 'reason', 'media', 'loss_reason', 'idempotency') and type(v) is str:
                        common.identity_parts(['ct12.label', k, v])
                        need(v not in ('*', 'latest', 'current'), 'implicit-identity')
                    labels(v)
            elif type(x) is list:
                for child in x:
                    labels(child)
        labels(value)


class Inputs:
    def __init__(self, e, schemas):
        self.facts = c.Database(e['facts'], schemas)
        self.artifacts = artifact.Model(e['artifacts'], schemas.artifact)
        self.content = artifact.Database(e['content'], schemas.artifact)
        need(all(r['ref']['kind'] == 'source' for r in e['content']['records']), 'content-domain')
        self.artifacts.continuity(self.content)
        # Reuse CT11 cross-history reference and immutable content bindings.
        for ref in c.walk_refs(e['content']):
            need(c.key(ref) not in self.artifacts._bindings or self.artifacts._bindings[c.key(ref)] == ref['digest'], 'artifact-input-rebind')
        for row in e['content']['records']:
            p = row['payload']
            prior = self.artifacts._source_bindings.get(c.key(p['source']))
            need(prior is None or prior == {k: v for k, v in p.items() if k != 'previous'}, 'source-content-rebind')
        schemas.provider.check(e['provider'])
        need(e['provider']['request']['operation'] == 'binding.use', 'provider-use-required')
        provider.validate(e['provider'], schemas.provider)
        self.provider = provider.Database(e['provider']['database'], e['provider']['capability'], schemas.provider)
        self.transport_history()

    def source(self, ref, scope):
        if ref['kind'] == 'artifact-revision':
            version, _, source = self.artifacts.source_for(self.content, ref, scope, True)
            return source
        source = self.content.resolve(ref, 'source', current=True)
        need(source['scope'] == scope, 'source-scope')
        return source

    def transport_history(self):
        groups, decisions = {}, set()
        for row in self.facts.data['records']:
            if row['ref']['kind'] != 'transport':
                continue
            ref, p = row['ref'], row['payload']
            need(ref['id'] == c.digest(['ct12.transport', p['operation']]), 'transport-identity')
            need(c.key(p['source_decision']) not in decisions, 'transport-decision-reuse')
            decisions.add(c.key(p['source_decision']))
            need(p['disposition'] != 'possibly_dispatched' or p['outcome'] == 'unknown', 'transport-combination')
            need(p['disposition'] != 'not_dispatched' or p['outcome'] != 'succeeded', 'transport-combination')
            groups.setdefault(c.slot(ref), []).append(row)
        for slot, rows in groups.items():
            previous = None
            for number, row in enumerate(sorted(rows, key=lambda r: int(r['ref']['revision'])), 1):
                need(row['ref']['revision'] == str(number) and row['payload']['previous'] == previous, 'transport-history')
                previous = row['ref']
            need(self.facts.current.get(slot) == previous, 'transport-current')


def proof_check(db, q, refs):
    need(len(refs) == len(ROLES) and len(set(map(c.key, refs))) == len(refs), 'predicate-closure')
    prior = []
    for ref, role in zip(refs, ROLES):
        p = db.resolve(ref, 'predicate', current=True)
        need((p['issuer'], p['role'], p['request_digest']) == ('BP03', role, c.digest(q)), 'predicate-binding')
        matches = [r for r in db.current.values() if r['kind'] == 'predicate' and
                   tuple(db.resolve(r)[k] for k in ('issuer', 'role', 'request_digest')) == ('BP03', role, c.digest(q))]
        need(matches == [ref], 'ambiguous-predicate')
        need(p['upstream'] == prior, 'predicate-order')
        need(p['outcome'] == 'permit', 'predicate-not-permit')
        prior.append(ref)


class Model:
    def __init__(self, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._records, self._heads, self._decisions, self._replays = {}, {}, {}, {}
        self._bindings, self._external_heads, self._external_records, self._output_bindings = {}, {}, {}, {}
        self._history, self._artifact_history, self._lineage, self._bytes = [], [], None, 0
        need(type(history) in (list, tuple) and len(history) <= 16, 'history-limit')
        total = 0
        for e in history:
            total += size_bound(e)
            need(total <= 16 * 1024 * 1024, 'history-size')
        for e in history:
            need(e['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), heads=list(self._heads.values()), decisions=list(self._decisions.values())))

    def history(self):
        return copy.deepcopy(self._history)

    def resolve(self, ref, kind):
        row = self._records.get(c.key(ref))
        need(ref['kind'] == kind and row is not None and row['ref'] == ref, 'unresolved-operation')
        return copy.deepcopy(row['payload'])

    def prepare(self, envelope):
        self.schemas.check(envelope)
        e = copy.deepcopy(envelope)
        q = e['request']
        need(q['input_cut'] == input_cut(e), 'input-cut')
        need(e['payload_digest'] == payload_digest(e), 'payload-digest')
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        return e, q, bindings

    def current_inputs(self, e, q):
        inputs = Inputs(e, self.schemas)
        db = inputs.content
        db.lineage.scope(q['scope'])
        db.lineage.actor(q['actor'])
        actor_scope = db.lineage.actor_scope(q['actor'])
        for field in ('business_application', 'client_application', 'tenant'):
            if field in actor_scope and field in q['scope']:
                need(actor_scope[field] == q['scope'][field], 'actor-lineage')
        pq = e['provider']['request']
        need(pq['actor'] == actor_reference(q['actor']) and pq['consumer'] == pq['actor'], 'provider-actor')
        need(pq['purpose'] == q['purpose'], 'provider-purpose')
        consumer = provider.cap.scope(inputs.provider.cap, pq['consumer_scope'])
        need(consumer['value'] == q['scope'], 'provider-scope')
        proof_check(inputs.facts, q, e['proofs'])
        if self._lineage is not None:
            self._lineage.preserved_by(db.lineage)
        journal = [fingerprint(x) for x in e['artifacts']]
        need(journal[:len(self._artifact_history)] == self._artifact_history, 'artifact-history-rollback')
        heads, records = {}, {}
        for domain, data in [('content', e['content']), ('provider', e['provider']['database']),
                             ('capability', e['provider']['capability']), ('facts', e['facts'])]:
            for row in data['records']:
                if row['ref']['kind'] != 'predicate':
                    records[(domain, c.key(row['ref']))] = row['ref']
            for ref in data['current']:
                if ref['kind'] != 'predicate':
                    heads[(domain, c.slot(ref))] = ref
        for key, ref in self._external_records.items():
            need(records.get(key) == ref, 'external-history-omission')
        for key, ref in self._external_heads.items():
            need(key in heads and int(heads[key]['revision']) >= int(ref['revision']), 'external-current-rollback')
        return inputs, journal, records, heads

    def intent_check(self, inputs, e, q, intent):
        need(len(set(map(c.key, intent['sources']))) == len(intent['sources']), 'duplicate-source')
        sources = [inputs.source(ref, q['scope']) for ref in intent['sources']]
        omissions = intent['omissions']
        need(len(set(map(c.key, omissions))) == len(omissions) and all(r in intent['sources'] for r in omissions), 'omission-sources')
        need(omissions == [r for r in intent['sources'] if r in omissions], 'omission-order')
        need((intent['lossiness'] == 'lossy') == (intent['loss_reason'] is not None), 'loss-declaration')
        need(not omissions or intent['lossiness'] == 'lossy', 'undeclared-loss')
        targets = intent['targets']
        need(len({t['name'] for t in targets}) == len(targets) and any(t['required'] for t in targets), 'target-closure')
        for t in targets:
            if t['previous'] is not None:
                version, target, _ = inputs.artifacts.source_for(inputs.content, t['previous'], q['scope'], False)
                need(target['name'] == t['name'], 'target-identity')
            if q['operation'] == 'revise':
                identity = artifact.artifact_id(q['scope'], t['name'])
                need(inputs.artifacts._versions.get(identity) == t['previous'], 'target-expected-current')
        pq = e['provider']['request']
        need(intent['provider'] == pq['subject'] and intent['surface'] == pq['surface'], 'provider-binding')
        lineage = {c.key(r): r for s in sources for r in s['lineage']}
        return artifact.ordered(list(lineage.values()))

    def outputs_check(self, inputs, q, revision, intent, lineage, outputs, completed):
        names = [o['target'] for o in outputs]
        targets = intent['targets']
        need(len(set(names)) == len(names) and names == [t['name'] for t in targets if t['name'] in names], 'output-order')
        if completed:
            need(all(t['name'] in names for t in targets if t['required']), 'required-output-missing')
        # Even an optional/unproduced target is an exact intent input. Its
        # expected head must not drift behind an otherwise valid required output.
        for target in targets:
            if target['name'] not in names:
                identity = artifact.artifact_id(q['scope'], target['name'])
                need(inputs.artifacts._versions.get(identity) == target['previous'], 'target-expected-current')
        for output in outputs:
            target = next(t for t in targets if t['name'] == output['target'])
            version, obj, source = inputs.artifacts.source_for(inputs.content, output['subject'], q['scope'], True)
            need(obj['name'] == target['name'] and version['previous'] == target['previous'], 'output-target')
            need(inputs.artifacts._versions.get(version['artifact']['id']) == output['subject'], 'output-not-current')
            prior = self._output_bindings.get(c.key(output['subject']))
            need(prior is None or prior == output, 'output-classification-rebind')
            need(version['lineage'] == lineage, 'output-lineage')
            need(source['producer'] == producer_reference(revision), 'output-producer')
            need(version['declared_media'] == target['media'] and version['observed_media'] in (None, target['media']), 'output-representation')
            need(output['source_order'] == [r for r in intent['sources'] if r not in intent['omissions']], 'source-order')
            need(output['omissions'] == intent['omissions'] and output['lossiness'] == intent['lossiness'], 'output-loss')
            need(not completed or not output['partial'], 'partial-not-final')

    def completion_check(self, inputs, e, q, revision, rp, decision):
        intent = rp['intent']
        lineage = self.intent_check(inputs, e, q, intent)
        need(lineage == rp['source_lineage'], 'source-lineage-drift')
        transport = inputs.facts.resolve(decision['transport'], 'transport', current=True)
        need(transport['operation'] == revision and transport['provider'] == intent['provider'] and
             transport['inputs_digest'] == c.digest(intent), 'transport-binding')
        if transport['outcome'] == 'unknown' or transport['disposition'] == 'possibly_dispatched':
            need(decision['outcome'] == 'unresolved', 'transport-unresolved')
        completed = decision['outcome'] == 'completed'
        if completed:
            need((transport['disposition'], transport['outcome']) == ('dispatched', 'succeeded'), 'transport-not-success')
        self.outputs_check(inputs, q, revision, intent, lineage, decision['outputs'], completed)

    def apply(self, envelope):
        e, q, bindings = self.prepare(envelope)
        need(q['operation'] in ('revise', 'decide'), 'mutation-operation')
        old = self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(old[1])
        need(len(self._history) < 16, 'history-limit')
        size = size_bound(e)
        need(self._bytes + size <= 16 * 1024 * 1024, 'history-size')
        inputs, journal, records, heads = self.current_inputs(e, q)
        identity = c.digest(['ct12.operation', q['scope'], q['name']])
        current = self._heads.get(identity)
        request = c.record('transformation-request', c.digest(['ct12.request', q['idempotency']]),
                           {'request': q, 'proofs': e['proofs'], 'payload_digest': e['payload_digest']})
        fresh = [request]
        decision = None
        if q['operation'] == 'revise':
            need(q['expected'] == current, 'operation-expected-current')
            lineage = self.intent_check(inputs, e, q, q['intent'])
            if current is not None:
                prior = self.resolve(current, 'transformation-revision')
                need(prior['source_lineage'] == lineage, 'source-cross-lineage')
            else:
                fresh.append(c.record('transformation', identity, {'issuer': 'BP02', 'name': q['name'], 'scope': q['scope']}))
            number = str(int(current['revision']) + 1) if current else '1'
            revision = c.record('transformation-revision', identity, dict(issuer='BP02', operation=identity,
                previous=current, request=request['ref'], intent=q['intent'], source_lineage=lineage,
                scope=q['scope'], purpose=q['purpose']), number)
            fresh.append(revision)
            revision_ref = revision['ref']
        else:
            need(q['revision'] == current, 'operation-not-current')
            rp = self.resolve(current, 'transformation-revision')
            need(rp['purpose'] == q['purpose'], 'operation-purpose')
            previous = self._decisions.get(c.key(current))
            need(q['expected'] == previous, 'completion-expected-current')
            self.completion_check(inputs, e, q, current, rp, q)
            number = str(int(previous['revision']) + 1) if previous else '1'
            row = c.record('completion', c.digest(['ct12.completion', current]), dict(issuer='BP02',
                operation_revision=current, request=request['ref'], previous=previous,
                source_cut=rp['intent']['sources'], outputs=q['outputs'], outcome=q['outcome'],
                reason=q['reason'], transport=q['transport'], predicates=e['proofs'], input_cut=q['input_cut']), number)
            fresh.append(row)
            revision_ref, decision = current, row['ref']
        # No state changes occur above this point. Return detached finite facts.
        result = dict(fixture_conformant=True, revision=revision_ref, decision=decision, records=fresh, **NO_GRANTS)
        for row in fresh:
            self._records[c.key(row['ref'])] = copy.deepcopy(row)
        self._heads[identity] = revision_ref
        if decision is not None:
            self._decisions[c.key(revision_ref)] = decision
            for output in q['outputs']:
                self._output_bindings[c.key(output['subject'])] = copy.deepcopy(output)
        self._bindings = bindings
        for row in fresh:
            self._bindings[c.key(row['ref'])] = row['ref']['digest']
        self._artifact_history, self._external_records, self._external_heads = journal, records, heads
        self._lineage = inputs.content.lineage
        self._history.append(e)
        self._bytes += size
        self._replays[q['idempotency']] = (e['payload_digest'], copy.deepcopy(result))
        return copy.deepcopy(result)

    def consume(self, envelope):
        e, q, _ = self.prepare(envelope)
        need(q['operation'] == 'consume', 'consume-operation')
        inputs, _, _, _ = self.current_inputs(e, q)
        identity = c.digest(['ct12.operation', q['scope'], q['name']])
        need(self._heads.get(identity) == q['revision'], 'operation-not-current')
        rp = self.resolve(q['revision'], 'transformation-revision')
        need(rp['purpose'] == q['purpose'], 'operation-purpose')
        need(self._decisions.get(c.key(q['revision'])) == q['decision'], 'completion-not-current')
        p = self.resolve(q['decision'], 'completion')
        need(p['outcome'] == 'completed', 'not-completed')
        self.completion_check(inputs, e, q, q['revision'], rp, p)
        return dict(fixture_conformant=True, completion_prerequisites_conformant=True, **NO_GRANTS)


def check_source():
    sources = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode()
        content = start + text.split(start, 1)[1].split(end, 1)[0]
        sources.append(dict(member=name, sha256=sha, start=start, end=end, content=content))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': sources}, 'source-projection-drift')


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args()
    check_source()
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_transformation_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
