"""Finite CT60 fixtures using the pinned CT59, CT27 and CT07 owners.

The policy, inspection and authorization inputs are protected test premises.
Every decision and each guarded read is made by the actual candidate models.
"""
import copy
import sys
from unittest.mock import patch

import validate_context_guard as v


sys.modules['validate_governance'] = v.g
ct59 = v.launcher.load_checked('_ct60_fixture_governance',
    v.ROOT.parent / 'conversation_governance_v1/tests/fixtures.py',
    v.UPSTREAM['conversation_governance_v1/tests/fixtures.py'])
sys.modules['validate_interpretation_safety'] = v.i
ct27 = v.launcher.load_checked('_ct60_fixture_interpretation',
    v.ROOT.parent / 'interpretation_safety_v1/tests/test_interpretation_safety_contract.py',
    v.UPSTREAM['interpretation_safety_v1/tests/test_interpretation_safety_contract.py'])
sys.modules['validate_context'] = v.g.v.c
ct07 = v.launcher.load_checked('_ct60_fixture_context',
    v.ROOT.parent / 'context_v1/tests/test_context_contract.py',
    v.UPSTREAM['context_v1/tests/test_context_contract.py'])

c = v.c


def _source_subject(request):
    return request['history'] if request['operation'] == 'conversation.read' else request['memory']


class Builder:
    """One complete guarded read and its separate actual safety owners."""

    def __init__(self, op='conversation.read'):
        if op not in v.g.READS:
            raise ValueError('CT60 fixture requires a guarded source read')
        self.op = op
        self.governance = ct59.Builder(op)
        self.scope, self.actor, self.now = (copy.deepcopy(self.governance.scope),
                                             copy.deepcopy(self.governance.actor), self.governance.now)
        # The CT59 builder has already issued its real CT22/23/24 decisions. Its
        # initial observation is replayed as part of the CT60 governance input.
        self.source_event = self.governance.event()
        source_envelope = self.source_event['envelope']
        source_request = copy.deepcopy(source_envelope['request'])
        subject = _source_subject(source_request)
        projected = v.f.project_sources(source_envelope['database'], subject)
        projected_sources = [row for row in projected['records'] if row['ref']['kind'] == 'source']
        if len(projected_sources) != 1:
            raise ValueError('CT60 fixture only supports one complete projected source')
        self.projected = projected
        projected_source = projected_sources[0]
        projected_cut = next(row for row in projected['records'] if row['ref'] == projected['cut'])
        native_db = v.g.v.Database(source_envelope['database'], v.g.v.Schemas())
        # The newly projected row is intentionally not in the native database.
        # Its exact derivation names the original native ancestors.
        ancestor_refs = [ancestor for ref in projected_source['payload']['derivation']['sources']
                         for ancestor in native_db.closure(ref) if ancestor['kind'] == 'source']
        ancestor_refs = list({c.key(ref): ref for ref in ancestor_refs}.values())
        ancestors = [next(row for row in source_envelope['database']['records'] if row['ref'] == ref)
                     for ref in ancestor_refs]
        native = projected_source['payload']
        lineage = v.g.lineage(self.scope)
        actor_ref = v.g.project_ref('actor', self.actor)
        self.context_builder = ct07.Builder()
        precedence = c.record('precedence', 'ct60-precedence', dict(
            roles=['instruction', 'data'], modes=['model_consume'], max_depth='4'))
        target = c.record('target', 'ct60-target', dict(
            offering=ct07.ext('offering'), binding=ct07.ext('binding'),
            representation=native['representation'], mode='model_consume',
            unit='fixture-token', limit='1000'))
        context = c.record('context', 'ct60-context', dict(
            lineage=lineage, actor=actor_ref, purpose=source_request['purpose'],
            attempt=ct07.ext('attempt'), cut=projected_cut['ref'],
            precedence=precedence['ref'], target=target['ref'],
            entries=[dict(source=projected_source['ref'],
                          selected=[unit['id'] for unit in native['units']], omitted=[],
                          measured=str(len(native['units'])), allocated=str(len(native['units'])))],
            unit='fixture-token'))
        self.context_builder.records = copy.deepcopy(ancestors + projected['records'] +
            [precedence, target, context])
        self.context_builder.current = [row['ref'] for row in self.context_builder.records]
        self.context_builder.request = dict(operation='consume', subject=context['ref'])
        self.context_ref = context['ref']
        self.context = self.context_builder.envelope()
        context_request = copy.deepcopy(self.context['request'])
        bp_records = copy.deepcopy(self.context_builder.records)
        bp_current = copy.deepcopy(self.context_builder.current)
        source_cut = dict(projected_cut['ref'], kind='source-cut')
        destination = v.destination_ref(source_request, context_request)
        consumer = v.consumer_ref(source_request, context_request)
        governance = self.governance

        class ProjectedSafetySeed(ct27.SafetySeed):
            def _bp01(self, *_args):
                if (self.scope, self.actor) != (governance.scope, governance.actor):
                    raise ValueError('CT59 and CT27 fixture actors differ')
                self.bp_rows = [copy.deepcopy(projected_source)]
                self.bp_source = projected_source['ref']
                self.bp_cut = projected_cut['ref']
                self.bp_context = context['ref']
                self.bp01_actor = actor_ref
                self.bp_current = copy.deepcopy(bp_current)
                self.bp_database = dict(records=copy.deepcopy(bp_records),
                                        current=copy.deepcopy(bp_current))
                self.source_cut = copy.deepcopy(source_cut)
                self.provenance = v.i.ordered(native['provenance'])
                b = self.d.b
                b.op = b.advance(b.op, action='read', purpose=source_request['purpose'],
                                 source_cut=self.source_cut, target=destination)
                self.d.context = self.d.advance(self.d.context, action='read',
                    purpose=source_request['purpose'], source_cut=self.source_cut,
                    target=destination)
                self.d.handling_policy = self.d.advance(self.d.handling_policy,
                    context=self.d.context)

            def _bind_operation(self):
                original = ct27.t.ext

                def mapped(kind, name='fixture'):
                    if kind == 'representation':
                        return native['representation']
                    return original(kind, name)

                with patch.object(ct27.t, 'ext', side_effect=mapped):
                    super()._bind_operation()

            def _bind_data_subject(self):
                d, old = self.d, self.d.subjects[0]
                provenance = v.i.ordered(native['provenance'])
                subject_ref = d.advance(old, source_cut=self.source_cut,
                    representation='text', provenance=provenance,
                    content_digest=c.digest(native['units']))
                evidence = d.advance(d.evidences[c.key(old)][0], subject=subject_ref,
                    source_cut=self.source_cut, representation='text', provenance=provenance)
                policy = d.advance(d.policies[c.key(old)], subject=subject_ref, evidence=[evidence])
                d.subjects = [subject_ref]
                d.evidences = {c.key(subject_ref): [evidence]}
                d.policies = {c.key(subject_ref): policy}
                d.context = d.advance(d.context, source_cut=self.source_cut, sources=[subject_ref])
                d.handling_policy = d.advance(d.handling_policy, context=d.context)
                self.subject = subject_ref

            def _make_safety_policy(self):
                base = dict(scope=self.scope, actor=self.actor, valid_from=0, expires_at=100)
                self.coverage = v.i.ordered([dict(source=self.bp_source, unit=u['id'])
                                             for u in native['units']])
                self.rules = ct27.t.ext('content-safety-rules')
                self.authority = ct27.t.ext('content-inspection-authority')
                self.evidence = self.add('safety-evidence', 'evidence', dict(base,
                    issuer='protected-content-inspector', context=self.context,
                    authority=self.authority, rules=self.rules, state='complete',
                    coverage=self.coverage, uncertainties=[], omissions=[], finding='clear'))
                self.policy = self.add('safety-policy', 'policy', dict(base,
                    issuer='BP03R3-ContentSafety', context=self.context,
                    rules=self.rules, evidence_authority=self.authority,
                    evidence_issuer='protected-content-inspector', evidence=[self.evidence],
                    coverage=self.coverage, allowed_roles=['data'],
                    origins=v.i.ordered(['retrieval','history','memory','tool','provider','model','external','prompt']),
                    effect='allow', state='active'))

        def bind_intent(intent):
            intent['consumer'] = consumer
            intent['destination'] = destination

        with patch.object(ct27, 'SafetySeed', ProjectedSafetySeed):
            self.safety = ct27.Builder(intent_mutator=bind_intent)
        self.safety.apply()
        self.safety_ref = self.safety.seed.decision
        self.interpretation_ref = self.safety.decision
        self.governance_input = dict(seed=copy.deepcopy(self.governance.seed),
            scope=copy.deepcopy(self.scope), actor=copy.deepcopy(self.actor),
            source_history=copy.deepcopy(self.governance.owner.d.source),
            authorization_history=copy.deepcopy(self.governance.owner.d.bootstrap),
            history=self.governance.m.history())
        self.safety_input = dict(source_history=copy.deepcopy(self.safety.seed.d.source),
            authorization_history=copy.deepcopy(self.safety.seed.d.bootstrap),
            data_history=copy.deepcopy(self.safety.seed.initial_data_history),
            safety_history=copy.deepcopy(self.safety.initial_safety_history),
            history=self.safety.m.history())
        self.m = v.Model(self.governance_input, self.safety_input)
        self.observation = None
        self.sequence = 0
        self._sync()

    def _sync(self):
        self.governance.m = self.m._governance
        self.governance.owner.m = self.m._governance._owner
        self.governance.owner.sync()
        self.safety.m = self.m._safety
        self.safety.seed.m = self.m._safety._safety
        self.safety.sync()

    def observe(self):
        """Commit a new CT59 observation and then its independent CT27 cut."""
        self._sync()
        owner = self.governance.owner
        retention = owner.m.resolve(owner.retention, v.g.l.KINDS['retention'])['outcome']
        governed = owner.envelope('consume-lifecycle', decision=owner.retention,
                                  outcome=retention)
        observed = self.m.apply(dict(kind='governance', event=dict(kind='observe', envelope=governed)))
        self.governance.observation = observed['observation']
        self._sync()
        envelope = self.safety.envelope('consume-interpretation')
        checked = self.m.apply(dict(kind='observe-safety', envelope=envelope))
        self.observation = checked['observation']
        self._sync()
        return checked

    def event(self, identity=None):
        if self.observation is None:
            self.observe()
        self._sync()
        source = self.governance.event()
        source['envelope'] = v.bind_source(source['envelope'], self.safety_ref,
                                           self.interpretation_ref)
        context = v.bind_context(self.context_builder.envelope(), source,
                                 self.safety_ref, self.interpretation_ref)
        self.sequence += 1
        return dict(kind='consume', idempotency=identity or 'ct60-' + str(self.sequence),
                    source=source, context=context, safety=self.safety_ref,
                    interpretation=self.interpretation_ref, observation=self.observation)

    def attempt(self, identity=None):
        self.observe()
        result = self.m.apply(self.event(identity))
        self._sync()
        return result

    def recover(self):
        return v.Model(copy.deepcopy(self.governance_input), copy.deepcopy(self.safety_input),
                       self.m.history())

    def fork(self):
        """Return independent fixture state while sharing only immutable schemas."""
        memo = {}
        seen = set()

        def visit(model):
            if id(model) in seen:
                return
            seen.add(id(model))
            for name in ('schemas','_bp_schemas'):
                schema = getattr(model, name, None)
                if schema is not None:
                    memo[id(schema)] = schema
            for name in ('_governance','_bp','_owner','_privacy','_data','_safety','_auth','_commercial'):
                child = getattr(model, name, None)
                if child is not None:
                    visit(child)

        visit(self.m)
        return copy.deepcopy(self, memo)
