"""Actual CT42/CT40, CT07 and CT32 inputs for the finite CT65 profile."""
import copy
import sys

import validate_selection_consumption as v


# The original tests are fixture builders, loaded through the same exact byte pins
# as the CT65 candidate. They remain independent native owner journals.
sys.modules['validate_offering_selection'] = v.s
sys.modules['validate_provider_lifecycle'] = v.p
native = v.launcher.load_checked('_ct65_native_selection_fixtures',
    v.ROOT.parent / 'offering_selection_v1/tests/test_offering_selection_contract.py',
    v.pins.UPSTREAM['offering_selection_v1/tests/test_offering_selection_contract.py'])


def source_for(builder):
    scope = builder.select_cfg['scope']
    lineage = {name: v.c.digest(scope[field]) for name, field in (
        ('business', 'business_application'), ('client', 'client_application'),
        ('tenant', 'tenant'), ('principal', 'principal'))}
    src = v.c.record('source', 'ct65-source', dict(
        lineage=lineage, creator=native.ext('actor', 'ct65-source-creator'),
        owner=native.ext('actor', 'ct65-source-owner'),
        author=native.ext('actor', 'ct65-source-author'),
        provenance=[native.ext('provenance', 'ct65-source')], origin='prompt',
        session=None, invocation=None, completeness='not-output',
        representation=builder.input_representation, media='text/plain', role='data',
        trust=native.ext('trust', 'ct65-source'),
        units=[dict(id='u1', text='First protected source.'),
               dict(id='u2', text='Second protected source.')], derivation=None))
    cut = v.c.record('cut', 'ct65-cut', dict(lineage=lineage, sources=[src['ref']]))
    precedence = v.c.record('precedence', 'ct65-precedence', dict(
        roles=['data'], modes=['model-consume'], max_depth='4'))
    return dict(database=dict(records=[src, cut, precedence],
                              current=[src['ref'], cut['ref'], precedence['ref']]),
                cut=cut['ref'], precedence=precedence['ref'],
                entries=[dict(source=src['ref'], selected=['u1', 'u2'], omitted=[],
                              measured='4', allocated='5')],
                capacity_unit=builder.requirement()['capacity_unit'])


class Harness:
    def __init__(self):
        self.builder = native.Builder(role='model', initialize=False)
        self.first = self.builder.offering_row()
        self.builder.offer(self.first)
        self.second_provider, second_proof = self.builder.add_provider()
        self.alternative_input = native.ext('representation', 'ct65-alternative-input')
        self.alternative_output = native.ext('representation', 'ct65-alternative-output')
        second_model = copy.deepcopy(self.first['payload']['model'])
        second_model['revision_observation'] = native.ext('protected-model-revision', 'second')
        second_model['input_representations'] = v.s.ordered(
            second_model['input_representations']+[self.alternative_input])
        second_model['output_representations'] = v.s.ordered(
            second_model['output_representations']+[self.alternative_output])
        second_model['capacity']['maximum'] = 7
        self.second = self.builder.offering_row(identity='offer-two',
            binding=self.second_provider.binding,
            configuration=self.second_provider.m._configuration, model=second_model,
            input_representations=second_model['input_representations'],
            output_representations=second_model['output_representations'])
        self.builder.offer(self.second, providers=[second_proof])
        self.builder.policy()
        self.payload = dict(source='ct65 semantic payload')
        digest = v.c.digest(self.payload)
        for provider in (self.builder.provider, self.second_provider):
            provider.consume(operation=self.builder.operation, payload_digest=digest)
        self.model = v.Model(
            selection=dict(config=copy.deepcopy(self.builder.select_cfg),
                           history=self.builder.select_m.history()),
            offerings=dict(config=copy.deepcopy(self.builder.offer_cfg),
                           history=self.builder.offer_m.history()),
            providers=[dict(config=copy.deepcopy(p.cfg), history=p.m.history())
                       for p in (self.builder.provider, self.second_provider)],
            source=source_for(self.builder), operation=self.builder.operation,
            payload=self.payload)
        self.sequence = 0

    def slot(self, ref):
        return next(i for i, x in enumerate(self.model._slots) if x['offering']['ref'] == ref)

    def selection_envelope(self, *, first=None, reason='initial', outcomes=None,
                           candidates=None, requirement=None):
        m, b = self.model, self.builder
        now = m._now
        requirement = requirement or b.requirement(
            source_cut=m.source_cut(), payload_digest=v.c.digest(self.payload),
            capacity_required=5, capacity_unit=m._source['capacity_unit'])
        if candidates is None:
            preferred = self.first['ref'] if first is None else first
            candidates = [b.candidate(self.first['ref'], cost=1 if preferred == self.first['ref'] else 9),
                          b.candidate(self.second['ref'], cost=1 if preferred == self.second['ref'] else 9)]
        data = dict(policy=m._selection._policy,
                    previous_selection=m._selection._last_selected,
                    requirement=requirement, candidates=candidates,
                    dispatch=m._boundary(now), reason=reason)
        envelope = b.envelope('selection', 'select', data, now=now, outcomes=outcomes,
            providers=m._provider_proofs(),
            offerings=dict(config=m._offering.config, history=m._offering.history()))
        managed = m._selection_sources(envelope)
        q = envelope['request']
        q['inputs'] = v.s.ordered([dict(role=g['payload']['role'],
            source=managed.get(g['payload']['role'], g['payload']['source']))
            for g in envelope['guards']])
        q['proof_cut'] = v.s.proof_cut(envelope)
        created = m._selection_guards(envelope)
        sealed = []
        for row in envelope['guards']:
            role = row['payload']['role']
            if role in created:
                sealed.append(created[role])
            else:
                body = copy.deepcopy(row['payload'])
                body['command_digest'] = v.s.command_digest(m._selection.config_digest, q)
                sealed.append(v.s.c.record('offering-selection-input', row['ref']['id'],
                    body, row['ref']['revision']))
        envelope['guards'] = sealed
        return envelope

    def select(self, **options):
        envelope = self.selection_envelope(**options)
        result = self.model.apply(dict(kind='selection', envelope=envelope))
        # Request preparation follows the owner state actually committed by CT65.
        # The tested consumer application above still performs complete replay.
        self.builder.select_m = copy.deepcopy(self.model._selection)
        return result

    def context_envelope(self, prepared, *, oracle_nonce, denied_role=None,
                         conflict_role=None):
        database = copy.deepcopy(prepared['database'])
        request = copy.deepcopy(prepared['request'])
        deps = v.c.Database(database, v.CS).closure(request)
        proofs = []
        for role, issuer in v.c.roles(request):
            if role == 'target-selection':
                row = v.target_predicate(request, deps, proofs[:], prepared['qualification'])
            else:
                body = dict(role=role, issuer=issuer, request_digest=v.c.digest(request),
                    inputs_digest=v.c.digest(deps), upstream=proofs[:],
                    outcome='refuse' if role==denied_role else 'permit')
                row = v.c.record('predicate', 'ct65:'+role+':'+str(oracle_nonce), body)
            database['records'].append(row)
            database['current'].append(row['ref'])
            proofs.append(row['ref'])
            if role==conflict_role:
                rival = v.c.record('predicate', 'ct65-conflict:'+role+':'+str(oracle_nonce),
                                   copy.deepcopy(row['payload']))
                database['records'].append(rival)
                database['current'].append(rival['ref'])
        return dict(database=database, request=request, proofs=proofs)

    def context_event(self, *, denied_role=None, conflict_role=None):
        m = self.model
        prepared = m._prepare_context(m._now)
        self.sequence += 1
        return dict(kind='context', idempotency='ct65-context-'+str(self.sequence),
            expected=m._context_head, now=m._now,
            envelope=self.context_envelope(prepared, oracle_nonce=self.sequence,
                                           denied_role=denied_role,
                                           conflict_role=conflict_role),
            qualification=prepared['qualification'])

    def context(self):
        return self.model.apply(self.context_event())

    def dispatch_envelope(self, slot, operation='begin', *, evidence=None,
                          allowed=None, idempotency=None):
        m = self.model._dispatch[slot]
        self.sequence += 1
        q = dict(operation=operation, idempotency=idempotency or 'ct65-dispatch-'+str(self.sequence),
                 now=self.model._now, expected=m._head,
                 attempt=None if operation == 'begin' else m._attempts[-1], evidence=evidence)
        guards = []
        for role, issuer in v.d.ROLES.items():
            old = m._guards.get(role)
            body = dict(role=role, issuer=issuer, config=m.config_digest,
                command=v.d.command_digest(m.config_digest, q),
                allowed=True if allowed is None else allowed.get(role, True),
                valid_from=0, expires_at=100,
                generation=1 if role == 'lease' else None,
                token='ct65-fence' if role == 'lease' else None)
            revision = max(self.sequence, int(old['revision'])+1 if old else 1)
            guards.append(v.d.c.record('dispatch-guard', v.d.guard_id(m.config_digest, role),
                body, str(revision)))
        envelope = dict(request=q, guards=guards, payload_digest='')
        managed = self.model._eligibility_guard(slot, envelope)
        envelope['guards'] = [managed if x['payload']['role']=='eligibility' else x for x in guards]
        envelope['payload_digest'] = v.d.payload_digest(m.config_digest, q, envelope['guards'])
        return envelope

    def dispatch(self, slot, operation='begin', *, evidence=None, allowed=None,
                 idempotency=None):
        envelope = self.dispatch_envelope(slot, operation, evidence=evidence,
                                          allowed=allowed, idempotency=idempotency)
        cut = self.model._dispatch_cut(slot, self.model._now) if operation=='begin' else None
        return self.model.apply(dict(kind='dispatch', slot=slot, envelope=envelope, cut=cut))

    def observation(self, slot, signal, *, source='transport', source_identity='transport-one'):
        m = self.model._dispatch[slot]
        attempt = m._attempts[-1]
        self.sequence += 1
        return v.d.c.record('protected-observation', 'ct65-observation-'+str(self.sequence),
            dict(issuer=v.d.SOURCES[source][0], config=m.config_digest,
                 attempt=attempt, lease=m._resolve(attempt)['lease'], source=source,
                 signal=signal, source_identity=source_identity, sequence=str(self.sequence),
                 raw_digest=v.d.c.digest(['ct65.raw', signal, self.sequence])))

    def resolution(self, slot, *, disposition='not_dispatched', outcome='failed', safe_action='none'):
        m = self.model._dispatch[slot]
        self.sequence += 1
        attempt = m._attempts[-1]
        return v.d.c.record('protected-resolution', 'ct65-resolution-'+str(self.sequence),
            dict(issuer=v.d.OWNER, config=m.config_digest, attempt=attempt,
                 lease=m._resolve(attempt)['lease'], head=m._head,
                 observations=copy.deepcopy(m._observations),
                 policy=native.ext('dispatch-reconciliation-policy'),
                 reason='governed exact cut', disposition=disposition,
                 outcome=outcome, safe_action=safe_action))
