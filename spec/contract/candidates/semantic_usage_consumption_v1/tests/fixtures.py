"""Actual pinned CT15/18/43 owners assembled for the finite CT66 fixture.

The fixture owns its synthetic protected inputs. Every assertion about the
composite consumer goes through Model.apply; no native result is forged.
"""
import copy
import sys

import validate_semantic_usage as v
from pins import UPSTREAM


sys.modules['validate_capability_completion'] = v.g
sys.modules['validate_accounting_application'] = v.a
sys.modules['validate_usage'] = v.u
semantic_fixture = v.launcher.load_checked(
    '_ct66_semantic_fixture',
    v.ROOT.parent / 'capability_completion_v1/tests/test_capability_completion_contract.py',
    UPSTREAM['capability_completion_v1/tests/test_capability_completion_contract.py'])
usage_fixture = v.launcher.load_checked(
    '_ct66_usage_fixture',
    v.ROOT.parent / 'usage_v1/tests/test_usage_contract.py',
    UPSTREAM['usage_v1/tests/test_usage_contract.py'])
auth_fixture = usage_fixture.t
c = v.c


def _authorized_operation(body):
    """Build CT15 source and authorization before any CT18 project."""
    b = auth_fixture.Builder()
    capability = dict(port=body['surface']['port'], profile=body['surface']['profile'],
                      lifecycle=auth_fixture.ext('capability-lifecycle', 'ct66'))
    source_cut = v.source_reference(body)
    limits = dict(auth_fixture.limits(), source_cuts=[source_cut])
    for kind in ('intent', 'grant'):
        b.commercial.inputs[kind] = b.commercial.advance(
            b.commercial.inputs[kind], capabilities=[capability], authorization_boundary=limits)
        b.commercial.inputs[kind + '_status'] = b.commercial.advance(
            b.commercial.inputs[kind + '_status'], subject=b.commercial.inputs[kind])
    b.commercial.verify()
    b.source = auth_fixture.v.a.Model()
    b.commercial.projection = None
    b.commercial.project(b.source)
    b.projection = b.commercial.projection
    b.source_grant = b.source.resolve(b.projection, 'projection-bundle')['snapshots'][1]
    b.base = auth_fixture.v.base_digest(b.source.history())
    b.op = b.advance(b.op, capability=capability, source_cut=source_cut)
    owner = auth_fixture.v.Model(b.source.history(), schemas=auth_fixture.SCHEMAS)
    grant_boundary = dict(auth_fixture.boundary(), capabilities=[capability], source_cuts=[source_cut])
    b.wo_grant = b.issue(owner, 'workorder-grant', boundary=grant_boundary)
    b.root_grant = b.issue(owner, 'run-grant', boundary=grant_boundary)
    b.authorize(owner)
    return b, owner


class Harness:
    def __init__(self, transformation=False, accounting_binding=None):
        self.semantic = semantic_fixture.Builder(transformation=transformation)
        self.transformation = transformation
        self.semantic.config['scope'] = auth_fixture.scope()
        self.semantic.config['actor'] = auth_fixture.actor()
        self.semantic.config['purpose'] = 'admitted-purpose'
        self.semantic.body['scope'] = copy.deepcopy(self.semantic.config['scope'])
        if transformation:
            # CT12/CT11 remain actual upstream models and facts; the parent
            # fixture's initial tenant artifact is replaced before CT12 revise.
            upstream = self.semantic.upstream
            upstream.a.source = upstream.a.add_source(
                b'CT66 principal input', name='ct66-principal-source', scope=auth_fixture.scope())
            upstream.am = semantic_fixture.ct12.v.artifact.Model(schemas=semantic_fixture.ct12.SCHEMAS.artifact)
            upstream.source = upstream.am.apply(upstream.a.envelope(
                target='input', scope=auth_fixture.scope(), actor=auth_fixture.actor(),
                purpose='admitted-purpose'))['subject']
            upstream.intent['sources'] = [upstream.source]
            upstream.p.request.update(
                actor=semantic_fixture.ct12.v.actor_reference(auth_fixture.actor()),
                consumer=semantic_fixture.ct12.v.actor_reference(auth_fixture.actor()),
                consumer_scope=upstream.p.cap.ref('scope', 'consumer-scope'),
                purpose='admitted-purpose')
            original_lifecycle = upstream.p.ref('lifecycle')
            lifecycle = copy.deepcopy(next(row['payload'] for row in upstream.p.records
                                           if row['ref'] == original_lifecycle))
            lifecycle.update(purpose='admitted-purpose', previous=None,
                             source_decision=semantic_fixture.ct12.p.ext(
                                 'provider-lifecycle-decision', 'ct66-principal'))
            upstream.p.request['lifecycle'] = upstream.p.add(
                'lifecycle', semantic_fixture.ct12.v.provider.lifecycle_id(lifecycle), lifecycle)
            self.semantic.body = self.semantic.transformation_body()
            self.semantic.body['scope'] = copy.deepcopy(self.semantic.config['scope'])
        self.semantic.model = v.g.Model(self.semantic.config)

        auth, auth_model = _authorized_operation(self.semantic.body)
        self.usage = usage_fixture.Builder()
        self.usage.b = auth
        self.usage.source = auth.source.history()
        self.usage.bootstrap = auth_model.history()
        self.usage.m = v.u.Model(self.usage.source, self.usage.bootstrap, schemas=usage_fixture.SCHEMAS)
        provider = copy.deepcopy(self.usage.body(self.usage.context)['provider'])
        if transformation:
            provider['binding'] = accounting_binding or self.semantic.upstream.intent['provider']
            provider['definition'] = self.semantic.upstream.p.ref('provider-definition')
            provider['service'] = self.semantic.upstream.p.ref('external-provider-service')
        self.usage.context = self.usage.advance(
            self.usage.context, subject=auth.op, capability=auth.body(auth.op)['capability'],
            source_cut=v.source_reference(self.semantic.body), provider=provider)
        projected = self.usage.apply('project')
        projection = next(row for row in self.usage.m.snapshot()['records']
                          if row['ref'] == projected['projection'])
        self.semantic.body.update(v.identity(projection, self.usage.m._base))
        self.semantic.model = v.g.Model(self.semantic.config)
        self.model = v.Model(
            semantic=dict(config=copy.deepcopy(self.semantic.config), history=[]),
            accounting=dict(source_history=copy.deepcopy(self.usage.source),
                            authorization_history=copy.deepcopy(self.usage.bootstrap),
                            history=self.usage.m.history()))
        self.sequence = 0

    def _event(self, kind, **parts):
        self.sequence += 1
        return dict(kind=kind, idempotency='ct66-event-' + str(self.sequence), **parts)

    def semantic_apply(self, action='revise', **fields):
        fields.setdefault('now', max(self.usage.now, self.semantic.model._now + 1))
        envelope = self.semantic.envelope(action, **fields)
        event = self._event('semantic', envelope=envelope)
        result = self.model.apply(event)
        self.semantic.model.apply(envelope)
        status = self.semantic.model.status()
        self.semantic.operation, self.semantic.completion = status['operation'], status['completion']
        self.usage.now = max(self.usage.now, self.semantic.model._now)
        return result

    def generic_completed(self, conclusion='satisfied', effects='converged'):
        self.semantic_apply('revise')
        self.semantic.observations.append(self.semantic.semantic(conclusion))
        self.semantic.physical(effects)
        self.semantic_apply('decide')
        return self.semantic_apply('consume')

    def transformation_completed(self):
        if not self.transformation:
            raise AssertionError('transformation fixture required')
        upstream = self.semantic.upstream
        ct12 = semantic_fixture.ct12
        owner = ct12.v.Model(schemas=ct12.SCHEMAS)
        issued = owner.apply(upstream.envelope(
            scope=self.semantic.config['scope'], purpose=self.semantic.config['purpose']))
        upstream.revision = issued['revision']
        self.semantic.body = self.semantic.transformation_body()
        self.semantic.body.update(copy.deepcopy(self.model._identity))
        self.semantic_apply('revise', artifacts=self.semantic.artifacts(),
                            transformation=self.semantic.transformation_proof(owner, False))

        input_source = upstream.a.source
        ref = upstream.a.add_source(b'CT66 derived report', name='ct66-output-source',
                                    scope=self.semantic.config['scope'])
        row = next(row for row in upstream.a.records if row['ref'] == ref)
        content = copy.deepcopy(row['payload'])
        content['lineage'] = copy.deepcopy(next(row['payload']['lineage']
                                                for row in upstream.a.records
                                                if row['ref'] == input_source))
        content['producer'] = ct12.v.producer_reference(upstream.revision)
        updated = c.record('source', ref['id'], content)
        upstream.a.records[upstream.a.records.index(row)] = updated
        upstream.a.current = [updated['ref'] if x == ref else x for x in upstream.a.current]
        upstream.a.source = updated['ref']
        promoted = upstream.am.apply(upstream.a.envelope(
            target='output', expected=None, scope=self.semantic.config['scope'],
            actor=self.semantic.config['actor'], purpose=self.semantic.config['purpose']))
        output = dict(target='output', subject=promoted['subject'], partial=False,
                      source_order=copy.deepcopy(upstream.intent['sources']),
                      omissions=[], lossiness='lossless')
        upstream.outputs.append(output)
        upstream.observe()
        upstream.complete(owner, scope=self.semantic.config['scope'],
                          purpose=self.semantic.config['purpose'])
        self.semantic.physical()
        proof = self.semantic.transformation_proof(owner, False)
        proof['consume'] = upstream.envelope(
            'consume', scope=self.semantic.config['scope'],
            purpose=self.semantic.config['purpose'])
        data = dict(operation=self.semantic.operation, previous=None,
                    outputs=copy.deepcopy(upstream.outputs), observations=[],
                    dispatch=copy.deepcopy(self.semantic.dispatch), cancellation=None)
        self.semantic_apply('decide', data=data, artifacts=self.semantic.artifacts(),
                            transformation=proof)
        data['previous'] = self.semantic.completion
        data['completion'] = self.semantic.completion
        return self.semantic_apply('consume', data=data, artifacts=self.semantic.artifacts(),
                                   transformation=proof)

    def register(self, evidence=None, **fields):
        self.usage.now = max(self.usage.now, self.semantic.model._now)
        if evidence is None:
            evidence = self.usage.evidence(
                provenance=[v.provenance(self.model.association())],
                source_cut=self.usage.body(self.usage.context)['source_cut'])
        envelope = self.usage.envelope('register', evidence=evidence, **fields)
        result = self.model.apply(self._event('usage', envelope=envelope))
        native = self.usage.m.apply(envelope)
        assert result['observation'] == native['observation']
        if native['observation'] not in self.usage.sources:
            self.usage.sources.append(native['observation'])
        return result

    def recognize(self, **fields):
        self.usage.now = max(self.usage.now, self.semantic.model._now)
        cut = self.usage.body(self.usage.context)['source_cut']
        if not hasattr(self.usage, 'commitment'):
            self.usage.commitment = self.usage.add(
                'operation-commitment', 'commitment',
                dict(issuer='BP04', projection=self.usage.projection,
                     scope=self.usage.b.scope, state='committed', source_cut=cut,
                     valid_from=0, expires_at=200))
        envelope = self.usage.envelope('recognize', source_cut=cut, **fields)
        result = self.model.apply(self._event('usage', envelope=envelope))
        native = self.usage.m.apply(envelope)
        assert result['decision'] == native['decision']
        self.usage.decision = native['decision']
        return result

    def handoff(self):
        return self.model.apply(self._event('handoff', expected=self.model.usage_cut()))

    def application_event(self, operation='begin-application', **fields):
        self.usage.now = max(self.usage.now, self.semantic.model._now)
        envelope = self.usage.envelope(operation, **fields)
        self.sequence += 1
        identity = 'ct66-event-' + str(self.sequence)
        return dict(kind='application', idempotency=identity,
                    envelope=self.model.application_command(identity, envelope))

    def application(self, operation='begin-application', **fields):
        event = self.application_event(operation, **fields)
        envelope = event['envelope']['owner_envelope']
        result = self.model.apply(event)
        inner = result['owner_result']
        for field in ('application', 'attempt', 'watermark'):
            if field in inner:
                setattr(self.usage, field, inner[field])
        if operation == 'report-application':
            self.usage.observation = envelope['request']['observation']
        return result
