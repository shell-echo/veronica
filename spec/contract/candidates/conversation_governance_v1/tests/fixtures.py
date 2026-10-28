"""CT59 test construction from the pinned CT08 and CT22–CT24 fixtures.

The protected records in this module are synthetic inputs.  All decisions are
issued by the real owner models and every CT08 result is computed by CT08.
"""
import copy
import sys

import validate_governance as g


sys.modules['validate_conversation'] = g.v
ct08 = g.launcher.load_checked('_ct59_fixture_conversation',
    g.ROOT.parent / 'conversation_v1/tests/test_conversation_contract.py',
    g.UPSTREAM['conversation_v1/tests/test_conversation_contract.py'])
sys.modules['validate_lifecycle'] = g.l
ct24 = g.launcher.load_checked('_ct59_fixture_lifecycle',
    g.ROOT.parent / 'lifecycle_v1/tests/test_lifecycle_contract.py',
    g.UPSTREAM['lifecycle_v1/tests/test_lifecycle_contract.py'])

c = g.c
CLASS_INTERNAL = ct24.t.CLASS_INTERNAL
native_fixture = ct08


def _replace(value, old, new):
    return ct08.OLD.replace(value, old, new)


def _native(op, scope, actor):
    """Resign the complete CT08 DAG after its owner/lineage normalization."""
    b = ct08.fixture(op)
    lineage = g.lineage(scope)
    actor_ref = g.project_ref('actor', actor)
    representation = g.project_ref('representation', 'text')
    scope_ref = g.project_ref('scope', scope)
    substitutions = []
    for index, original in enumerate(b.records):
        body = copy.deepcopy(original['payload'])
        for old, new in substitutions:
            body = _replace(body, old, new)
        kind = original['ref']['kind']
        if 'lineage' in body:
            body['lineage'] = copy.deepcopy(lineage)
        if kind == 'source':
            body['owner'] = actor_ref
            body['representation'] = representation
        elif kind == 'conversation':
            body['owner'] = actor_ref
            body['participants'] = [actor_ref] if op == 'conversation.revoke' else []
        elif kind == 'memory':
            body['owner'] = actor_ref
            body['scope'] = scope_ref
        row = c.record(kind, original['ref']['id'], body, original['ref']['revision'])
        substitutions.append((original['ref'], row['ref']))
        b.records[index] = row
    for old, new in substitutions:
        b.current = _replace(b.current, old, new)
        b.request = _replace(b.request, old, new)
    q = b.request
    q['actor'] = actor_ref
    q['lineage'] = copy.deepcopy(lineage)
    q['purpose'] = 'admitted-purpose'
    if 'data' in q:
        q['data']['lineage'] = copy.deepcopy(lineage)
        q['data']['owner'] = actor_ref
        q['data']['scope'] = scope_ref
    if 'scope' in q:
        q['scope'] = scope_ref
    if 'subject' in q:
        q['subject'] = actor_ref
        q['subject_lineage'] = copy.deepcopy(lineage)
    return b


class Builder:
    def __init__(self, op='conversation.read', retention='not-required', hold='released', destination=None):
        self.op = op
        self.destination_override = destination
        self.owner = ct24.Builder()
        self.scope, self.actor = copy.deepcopy(self.owner.scope), copy.deepcopy(self.owner.actor)
        self.now = self.owner.now
        self.native = _native(op, self.scope, self.actor)
        self.seed = self.native.database()
        native_envelope = self.native.envelope()
        planned = g.v.Model(self.seed).apply(native_envelope)
        native_db, self.asset, self.native_sources, self.cut = g.source_description(native_envelope, planned)
        self._build_owner_inputs(native_db, retention, hold)
        self.m = None
        self.observation = None
        self.ready()

    def _build_owner_inputs(self, native_db, retention, hold):
        b = self.owner
        d = b.d
        auth = d.b
        q = self.native.request
        action = 'read' if self.op in g.READS else 'write'
        auth.op = auth.advance(auth.op, scope=self.scope, actor=self.actor,
            action=action, purpose=q['purpose'], target=g.target(q),
            payload_digest=c.digest(q), source_cut=self.cut)
        # The original CT22 fixture sources/classifications are not inputs to CT59.
        registry = d.body(d.registry)
        d.records, d.current, d.subjects = [], [], []
        d.policies, d.evidences, d.classifications = {}, {}, {}
        d.registry = d.add('data-registry', 'registry', registry)
        d.context = d.handling_policy = None
        b.records, b.current, b.privacy_records, b.privacy_current = [], [], [], []
        b.policy = b.hold = b.retention = b.request = b.deletion = None
        b.execution = b.completion = None
        b.observations = []
        b.sequence = 0
        self.sources = []
        for index, native_ref in enumerate(self.native_sources):
            source, _ = g.v.c.source(native_db, native_ref)
            subject = d.add('data-subject', 'ct59-source-' + str(index), dict(
                issuer='protected-content', scope=self.scope, actor=self.actor,
                valid_from=0, expires_at=100, source_cut=self.cut,
                representation='text', provenance=copy.deepcopy(source['provenance']),
                content_digest=c.digest(source)))
            evidence = d.add('classification-evidence', 'ct59-evidence-' + str(index), dict(
                issuer='protected-classifier', scope=self.scope, actor=self.actor,
                valid_from=0, expires_at=100, authority=d.classifier_authority,
                subject=subject, source_cut=self.cut, representation='text',
                provenance=copy.deepcopy(source['provenance']), classifier=d.classifier,
                registry=d.registry, state='complete', coverage=['body'],
                classes=[CLASS_INTERNAL]))
            policy = d.add('classifier-policy', 'ct59-policy-' + str(index), dict(
                issuer='BP03R2-Classification', scope=self.scope, actor=self.actor,
                valid_from=0, expires_at=100, subject=subject, registry=d.registry,
                classifier=d.classifier, evidence_issuer='protected-classifier',
                evidence_authority=d.classifier_authority, evidence=[evidence],
                coverage=['body'], output_sets=[[CLASS_INTERNAL]], order='jcs-v1', state='active'))
            d.subjects.append(subject)
            d.policies[c.key(subject)] = policy
            d.evidences[c.key(subject)] = [evidence]
            self.sources.append(dict(native=native_ref, subject=subject))
        d.context = d.add('handling-context', 'ct59-context', dict(
            issuer='protected-content', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, subject=auth.op, state='active',
            action=action, purpose=q['purpose'], source_cut=self.cut,
            target=g.target(q), payload_digest=c.digest(q),
            destination=ct24.t.t.ext('destination'), environment=ct24.t.t.ext('environment'),
            representation='text', sources=g.l.ordered(d.subjects)))
        d.handling_policy = d.add('handling-policy', 'ct59-handling', dict(
            issuer='BP03R2-Handling', scope=self.scope, actor=self.actor,
            valid_from=0, expires_at=100, subject=auth.op, context=d.context,
            effect='allow', order='jcs-v1'))
        family, privacy_action = self.op.split('.')
        destination = self.destination_override or g.destination(q)
        common = dict(scope=self.scope, actor=self.actor, valid_from=0, expires_at=100)
        b.privacy_context = b.add('privacy-context', 'ct59-privacy-context', dict(
            common, issuer='BP01', asset=self.asset, family=family, purpose=q['purpose'],
            action=privacy_action, source_cut=self.cut, sources=g.l.ordered(d.subjects),
            representation='text', destination_scope=self.scope,
            destination=destination, environment=d.body(d.context)['environment'],
            operation=auth.op, operation_action=action, state='active'), privacy=True)
        b.privacy_profile = b.add('privacy-profile', 'ct59-privacy-profile', dict(
            issuer='protected-privacy-governance', scope=g.p.tenant(self.scope), actor=self.actor,
            valid_from=0, expires_at=100, context=b.privacy_context, state='accepted',
            actors=[self.actor], classes=[CLASS_INTERNAL], mappings=[dict(
                kind='consent', authority=b.authority, projection='consent')]), privacy=True)
        b.consent = b.add('consent-source', 'ct59-consent', dict(
            common, issuer=self.scope['business_application'], authority=b.authority,
            subject=self.asset, purpose=q['purpose'], action=privacy_action,
            source_cut=self.cut, sources=g.l.ordered(d.subjects), status='granted',
            previous=None, idempotency='ct59-consent-source'), privacy=True)
        b.consent_cut = b.add('consent-cut', 'ct59-consent-cut', dict(
            common, issuer=self.scope['business_application'], context=b.privacy_context,
            heads=[b.consent]), privacy=True)
        b.verification = b.add('consent-verification', 'ct59-consent-verification', dict(
            common, issuer='protected-consent-verifier', context=b.privacy_context,
            cut=b.consent_cut, sources=[b.consent],
            verified_issuer=self.scope['business_application'], result='verified'), privacy=True)
        b.snapshot = b.privacy_policy = b.basis = b.access = None
        b.context = b.add('lifecycle-context', 'ct59-lifecycle-context', dict(
            common, issuer='protected-lifecycle-context', asset=self.asset,
            purpose=q['purpose'], source_cut=self.cut, sources=g.l.ordered(d.subjects),
            representation='text', destination=destination,
            environment=d.body(d.context)['environment'], operation=auth.op, state='active'))
        b.copies = {}
        for index, subject in enumerate(d.subjects):
            b.copies[str(index)] = b.add('lifecycle-copy', 'ct59-copy-' + str(index), dict(
                common, issuer='BP04', context=b.context, source=subject,
                layer='authoritative', representation='text'))
        b.watermark = ct24.t.t.ext('restore-watermark')
        b.inventory = b.add('lifecycle-inventory', 'ct59-inventory', dict(
            common, issuer='BP04', context=b.context, copies=g.l.ordered(b.copies.values()),
            restore_watermark=b.watermark, state='complete'))
        b.minimum = g.l.ordered([dict(copy=ref, fields=[])
            for ref in b.copies.values()])
        b.hold_authority = ct24.t.t.ext('hold-authority')
        b.profile = b.add('lifecycle-profile', 'ct59-profile', dict(
            issuer='protected-lifecycle-governance', scope=g.p.tenant(self.scope),
            actor=self.actor, valid_from=0, expires_at=100, context=b.context,
            inventory=b.inventory, state='accepted', classes=[CLASS_INTERNAL],
            required_layers=['authoritative'], retention=retention,
            hold_authority=b.hold_authority, deletion_effect='deny',
            permitted_fields=copy.deepcopy(b.minimum)))
        b.integrity = b.add('lifecycle-integrity', 'ct59-integrity', dict(
            common, issuer='protected-source-owner-integrity', context=b.context,
            inventory=b.inventory, minimum_fields=copy.deepcopy(b.minimum),
            result='verified'))
        b.hold_input = b.add('lifecycle-hold-source', 'ct59-hold', dict(
            common, issuer='protected-hold-authority', context=b.context,
            inventory=b.inventory, authority=b.hold_authority, state=hold))
        b.initial_data_history = []
        b.m = g.l.Model(d.source, d.bootstrap, (), schemas=ct24.SCHEMAS)
        b.sync()

    def ready(self):
        if self.m is not None:
            return self
        b = self.owner
        for subject in b.d.subjects:
            result = b.apply('privacy', privacy_op='data', data_op='classify', subject=subject)
            assert result['privacy_result']['data_result']['outcome'] == 'classified', result
        b.privacy_ready()
        for op, expected in [('policy', 'active'), ('hold', None), ('retention', None)]:
            result = b.apply(op)
            if expected is not None:
                assert result['outcome'] == expected, (op, result)
        self.m = g.Model(self.seed, self.scope, self.actor, b.d.source, b.d.bootstrap,
            history=[dict(kind='owner', envelope=e) for e in b.m.history()])
        b.m = self.m._owner
        b.sync()
        return self

    def owner_apply(self, op='policy', **fields):
        """Issue through CT59 so later owner heads share its durable journal."""
        b = self.owner
        b.m = self.m._owner
        b.sync()
        envelope = b.envelope(op, **fields)
        result = self.m.apply(dict(kind='owner', envelope=envelope))
        b.m = self.m._owner
        b.sync()
        if op in ('policy', 'hold', 'retention', 'delete', 'complete'):
            setattr(b, {'delete':'deletion', 'complete':'completion'}.get(op, op), result['decision'])
        elif op == 'request-deletion':
            b.request = result['request']
        elif op == 'privacy':
            privacy_op = envelope['request']['privacy_request']['operation']
            inner = result['privacy_result']
            if privacy_op == 'project-consent': b.snapshot = inner['decision']
            elif privacy_op == 'policy': b.privacy_policy = inner['decision']
            elif privacy_op == 'basis': b.basis = inner['decision']
            elif privacy_op == 'access': b.access = inner['decision']
            elif privacy_op == 'data' and envelope['request']['privacy_request']['data_request']['operation'] == 'classify':
                subject = envelope['request']['privacy_request']['data_request']['subject']
                b.d.classifications[c.key(subject)] = inner['data_result']['decision']
        return result

    def observe(self):
        self.owner.m = self.m._owner
        self.owner.sync()
        retention = self.owner.m.resolve(self.owner.retention, g.l.KINDS['retention'])['outcome']
        envelope = self.owner.envelope('consume-lifecycle',
            decision=self.owner.retention, outcome=retention)
        result = self.m.apply(dict(kind='observe', envelope=envelope))
        self.observation = result['observation']
        self.owner.m = self.m._owner
        self.owner.sync()
        return result

    def event(self):
        if self.observation is None:
            self.observe()
        self.owner.m = self.m._owner
        self.owner.sync()
        envelope = self.native.envelope()
        privacy = self.owner.access
        retention, hold = self.owner.retention, self.owner.hold
        fence = self.owner.m._fences[self.owner.m._context_key(self.owner.body(self.owner.context))]
        envelope = g.bind_proofs(envelope, privacy, retention, hold, fence, self.owner.classes())
        return dict(kind='consume', envelope=envelope, observation=self.observation,
            privacy=privacy, retention=retention, hold=hold, lifecycle_cut=fence,
            sources=copy.deepcopy(self.sources))

    def attempt(self):
        self.observe()
        event = self.event()
        result = self.m.apply(event)
        self.owner.m = self.m._owner
        self.owner.sync()
        if result['disposition'] in ('read', 'applied'):
            self.native.accept(event['envelope'], result)
        return result

    def recover(self):
        return g.Model(self.seed, self.scope, self.actor,
            self.owner.d.source, self.owner.d.bootstrap, history=self.m.history())

    def advance(self, ref, **changes):
        """Issue a new protected row, leaving the owner decisions to callers."""
        return self.owner.advance(ref, **changes)
