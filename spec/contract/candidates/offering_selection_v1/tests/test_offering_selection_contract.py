"""CT42 finite Offering/Selection tests over pinned CT40 lifecycle transcripts."""
import copy
import sys
import unittest

import validate_offering_selection as v

c = v.c
sys.modules['validate_provider_lifecycle'] = v.p
ct40 = v.launcher.load_checked('_ct42_provider_lifecycle_fixtures',
    v.ROOT.parent/'provider_lifecycle_v1/tests/test_provider_lifecycle_contract.py',
    'd835b40e33dc0538eb930ea1010efb476082c006e26d5a8819c7442b974b9fb2')
SCHEMAS = v.Schemas()


def ext(kind, name='one', revision='1'):
    return dict(kind=kind, id=name, revision=revision, digest=c.digest([kind,name,revision]))


class Builder:
    def __init__(self, *, purpose='restricted-test', role='capability', initialize=True):
        self.operation=ext('provider-operation');self.payload_digest=c.digest('ct42-payload')
        self.provider=ct40.Builder(purpose=purpose,initialize=purpose=='restricted-test')
        if purpose=='restricted-test':
            self.provider.activate()
            self.provider_receipt=self.provider.consume(operation=self.operation,payload_digest=self.payload_digest)
            self.provider_proof=dict(config=copy.deepcopy(self.provider.cfg),history=self.provider.m.history(),
                                     receipt=copy.deepcopy(self.provider_receipt))
            self.provider_proofs=[self.provider_proof]
        else:
            self.provider_receipt=None;self.provider_proof=None;self.provider_proofs=[]
        upstream=self.provider.cfg
        base={k:copy.deepcopy(upstream[k]) for k in ('lineage','scope','actor','capability','environment',
            'purpose','clock','epoch','test_context')}
        base.update(policy=ext('offering-selection-governance'),inputs=v.contract_inputs())
        self.offer_cfg=dict(base,domain='offering',owner_id='ct42-offer-owner')
        self.select_cfg=dict(base,domain='selection',owner_id='ct42-select-owner')
        self.offer_m=v.Model(self.offer_cfg,schemas=SCHEMAS)
        self.select_m=v.Model(self.select_cfg,schemas=SCHEMAS)
        self.offer_seq=0;self.select_seq=0;self.role=role
        self.policy_ref=None;self.offering_ref=None
        self.surface=copy.deepcopy(self.provider.surface)
        self.input_representation=ext('representation','input')
        self.output_representation=ext('representation','output')
        self.completion=ext('completion-semantics')
        self.cost_unit=ext('cost-unit');self.latency_unit=ext('latency-unit')
        if initialize:
            self.offer();self.policy()

    def offering_row(self, *, role=None, revision=None, identity='offer-one', **changes):
        role=role or self.role
        if revision is None:
            prior=self.offer_m._offering_revisions.get((('model-offering' if role=='model' else 'capability-offering'),identity))
            revision=str(int(prior['revision'])+1 if prior else 1)
        model=(dict(input_representations=[self.input_representation],output_representations=[self.output_representation],
            role=ext('model-role'),capacity=dict(unit=ext('capacity-unit'),maximum=100),
            usage_dimensions=[ext('usage-dimension')],revision_observation=ext('protected-model-revision'))
            if role=='model' else None)
        tool=(dict(operation_semantics=ext('operation-semantics'),effects='possible',
            reconciliation=ext('reconciliation-capability')) if role=='tool' else None)
        body=dict(issuer=v.OWNERS['offering'],scope=copy.deepcopy(self.offer_cfg['scope']),
            binding=self.provider.binding,surface=self.surface,configuration=self.provider.m._configuration,
            role=role,completion=self.completion,input_representations=[self.input_representation],
            output_representations=[self.output_representation],model=model,tool=tool)
        body.update(changes)
        return c.record('model-offering' if role=='model' else 'capability-offering',identity,body,revision)

    def policy_row(self, *, revision=None, **changes):
        if revision is None:revision=str(int(self.select_m._policy_revision['revision'])+1 if self.select_m._policy_revision else 1)
        body=dict(issuer=v.OWNERS['selection'],scope=copy.deepcopy(self.select_cfg['scope']),filters=v.FILTERS[:],
            order=[dict(field='cost',direction='ascending'),dict(field='latency',direction='ascending')],
            tie_break='canonical-offering-ref-ascending',cost_unit=self.cost_unit,latency_unit=self.latency_unit,
            max_cost=100,max_latency=100,fallback=['known-not-dispatched','reconciled-no-effect'])
        body.update(changes)
        return c.record('selection-policy',self.select_cfg['owner_id'],body,revision)

    def requirement(self, *, role=None, **changes):
        role=role or self.role
        body=dict(operation=self.operation,payload_digest=self.payload_digest,surface=self.surface,
            scope=copy.deepcopy(self.select_cfg['scope']),role=role,input_representation=self.input_representation,
            output_representation=self.output_representation,source_cut=ext('context-source-cut'),
            completion=self.completion,model_role=ext('model-role') if role=='model' else None,
            capacity_unit=ext('capacity-unit') if role=='model' else None,capacity_required=1 if role=='model' else 0,
            usage_dimensions=[ext('usage-dimension')] if role=='model' else [],
            operation_semantics=ext('operation-semantics') if role=='tool' else None,
            effects='possible' if role=='tool' else 'none',
            reconciliation=ext('reconciliation-capability') if role=='tool' else None)
        body.update(changes);return body

    def candidate(self, ref=None, *, cost=10, latency=10, preference=0, observation=None):
        ref=ref or self.offering_ref
        return dict(offering=ref,preference=preference,
            measurement=dict(observation=observation or ext('selection-constraint-observation',
                'measure-'+ref['id']+'-'+str(self.select_seq+1)),cost=cost,latency=latency,cost_unit=self.cost_unit,
                latency_unit=self.latency_unit,observed_at=0,expires_at=100))

    def add_provider(self):
        other=ct40.Builder(purpose=self.select_cfg['purpose'],initialize=False)
        original=other.provider.ref('provider-binding')
        payload=next(copy.deepcopy(row['payload']) for row in other.provider.records if row['ref']==original)
        other.binding=other.provider.entity('provider-binding','binding-two',
            {k:value for k,value in payload.items() if k not in ('issuer','identity')})
        other.cfg['provider_id']='provider-two'
        other.cfg['provider']=other.provider.database()
        other.m=v.p.Model(other.cfg,schemas=ct40.SCHEMAS)
        other.configure();other.instance_seq=10;other.activate()
        receipt=other.consume(operation=self.operation,payload_digest=self.payload_digest)
        proof=dict(config=copy.deepcopy(other.cfg),history=other.m.history(),receipt=copy.deepcopy(receipt))
        self.provider_proofs.append(proof)
        self.provider_proofs.sort(key=lambda p:c.digest(p['config']))
        return other,proof

    def envelope(self, domain, action, data, *, providers=None, offerings='auto',outcomes=None,omit=(),
                 source_revisions=None, now=None, expected='current', idempotency=None):
        model=self.offer_m if domain=='offering' else self.select_m
        cfg=self.offer_cfg if domain=='offering' else self.select_cfg
        if domain=='offering':self.offer_seq+=1;seq=self.offer_seq
        else:self.select_seq+=1;seq=self.select_seq
        if providers is None:providers=copy.deepcopy(self.provider_proofs) if action in ('offer','select') else []
        if offerings=='auto':offerings=(dict(config=copy.deepcopy(self.offer_cfg),history=self.offer_m.history())
                                       if action=='select' else None)
        if now is None:now=self.provider.m._now
        e=dict(request=None,guards=[],providers=copy.deepcopy(providers),offerings=copy.deepcopy(offerings))
        q=dict(issuer=v.OWNERS[domain],actor=copy.deepcopy(cfg['actor']),scope=copy.deepcopy(cfg['scope']),
            environment=copy.deepcopy(cfg['environment']),purpose=cfg['purpose'],policy=copy.deepcopy(cfg['policy']),
            clock=copy.deepcopy(cfg['clock']),epoch=cfg['epoch'],action=action,data=copy.deepcopy(data),
            idempotency=idempotency or 'ct42-'+domain+'-'+str(seq),
            expected=model._head if expected=='current' else expected,now=now,inputs=[],proof_cut=v.proof_cut(e))
        selected=[]
        for role in v.roles(action):
            if role in omit:continue
            old=model._sources.get(role)
            revision=(source_revisions or {}).get(role,int(old['revision'])+1 if old else 1)
            kind=('minimum-test-admission' if cfg['purpose']=='restricted-test' else 'formal-admission') if role=='admission' else 'selection-'+role+'-input'
            source=ext(kind,c.digest(['ct42.source',model.config_digest,role]),str(revision))
            selected.append((role,(outcomes or {}).get(role,'permit'),source))
        q['inputs']=v.ordered([dict(role=role,source=source) for role,_,source in selected])
        guards=[]
        for role,outcome,source in selected:
            prior=model._guard_heads.get(role);revision=str(int(prior['revision'])+1 if prior else 1)
            authority=v.authority(role,cfg['purpose'])
            body=dict(role=role,issuer=authority['id'],authority=authority,
                command_digest=v.command_digest(model.config_digest,q),config_digest=model.config_digest,
                purpose=cfg['purpose'],previous=prior,observed_at=0,expires_at=100,
                outcome=outcome,source=source)
            guards.append(c.record('offering-selection-input',c.digest(['ct42.input',model.config_digest,role]),body,revision))
        e['request']=q;e['guards']=guards
        return e

    def apply(self,domain,action,data,**options):
        model=self.offer_m if domain=='offering' else self.select_m
        return model.apply(self.envelope(domain,action,data,**options))
    def outcome(self,domain,result):
        model=self.offer_m if domain=='offering' else self.select_m
        return model.resolve(result['decision'])['outcome']
    def offer(self,row=None,**options):
        row=row or self.offering_row()
        result=self.apply('offering','offer',dict(offering=row,
            previous=self.offer_m._offering_revisions.get(c.slot(row['ref']))),**options)
        if self.outcome('offering',result)=='registered':self.offering_ref=row['ref']
        return result
    def policy(self,row=None,**options):
        row=row or self.policy_row()
        result=self.apply('selection','policy',dict(policy=row,previous=self.select_m._policy_revision),**options)
        if self.outcome('selection',result)=='recorded':self.policy_ref=row['ref']
        return result
    def select(self,*,candidates=None,requirement=None,dispatch=None,reason='initial',**options):
        if candidates is None:candidates=[self.candidate()]
        data=dict(policy=self.select_m._policy,previous_selection=self.select_m._last_selected,
            requirement=requirement or self.requirement(),candidates=candidates,dispatch=dispatch,reason=reason)
        return self.apply('selection','select',data,**options)
    def dispatch(self,state='known-not-dispatched',*,observation=None,previous='current',
                 reconciliation='auto',expires_at=100):
        selected=self.select_m._last_selected
        if previous=='current':previous=self.select_m._dispatch_heads.get(c.key(selected))
        if reconciliation=='auto':
            reconciliation=(ext('dispatch-reconciliation-record','reconcile-'+str(self.select_seq+1))
                            if state.startswith('reconciled-') else None)
        return dict(observation=observation or ext('dispatch-reconciliation-observation',
            'dispatch-'+str(self.select_seq+1)),selection=selected,operation=self.operation,
            payload_digest=self.payload_digest,state=state,previous=previous,
            reconciliation=reconciliation,observed_at=0,expires_at=expires_at)


class OfferingSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):v.check_source()

    def reject(self,b,e,code=None,domain='selection'):
        model=b.offer_m if domain=='offering' else b.select_m
        before=model.snapshot()
        with self.assertRaises(v.Rejection) as caught:model.apply(e)
        if code:self.assertEqual(caught.exception.code,code)
        self.assertEqual(model.snapshot(),before)

    def test_real_provider_offer_policy_and_selection(self):
        b=Builder()
        self.assertEqual(b.offer_m.resolve(b.offer_m._head)['request']['action'],'offer')
        self.assertEqual(b.select_m.resolve(b.select_m._policy)['filters'],v.FILTERS)
        result=b.select()
        self.assertEqual(b.outcome('selection',result),'selected')
        self.assertEqual(b.select_m.resolve(result['decision'])['selected'],b.offering_ref)
        self.assertEqual({k:result[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_two_distinct_provider_bindings_are_ordered_by_policy_not_input_position(self):
        b=Builder();first=b.offering_ref
        other,proof=b.add_provider()
        self.assertNotEqual(other.binding,b.provider.binding)
        self.assertNotEqual(other.m._configuration,b.provider.m._configuration)
        row=b.offering_row(identity='offer-two',binding=other.binding,configuration=other.m._configuration)
        self.assertEqual(b.outcome('offering',b.offer(row,providers=[proof])),'registered')
        second=row['ref']
        candidates=sorted([b.candidate(first,cost=20),b.candidate(second,cost=5)],
                          key=lambda x:v.common.canonical_json(x['offering']))
        result=b.select(candidates=candidates)
        decision=b.select_m.resolve(result['decision'])
        self.assertEqual(decision['selected'],second)
        self.assertEqual(decision['eligible'],[second,first])
        self.assertEqual(decision['binding'],other.binding)

        canonical=v.ordered([first,second])
        cases=(
            ('latency-after-equal-cost',
             [dict(field='cost',direction='ascending'),dict(field='latency',direction='ascending')],
             (dict(cost=10,latency=20),dict(cost=10,latency=5)),[second,first]),
            ('canonical-tie', [dict(field='cost',direction='ascending')],
             (dict(cost=10),dict(cost=10)),canonical),
            ('explicit-preference', [dict(field='preference',direction='descending')],
             (dict(preference=0),dict(preference=9)),[second,first]),
            ('descending-latency', [dict(field='latency',direction='descending')],
             (dict(latency=20),dict(latency=5)),[first,second]),
        )
        for name,order,measurements,expected in cases:
            with self.subTest(order=name):
                # Independent initial selections over the same exact Provider/Offering cut.
                b.select_m=v.Model(b.select_cfg,schemas=SCHEMAS);b.select_seq=0
                b.policy(b.policy_row(order=order))
                candidates=sorted([b.candidate(ref,**measurement)
                    for ref,measurement in zip((first,second),measurements)],
                    key=lambda x:v.common.canonical_json(x['offering']))
                result=b.select(candidates=candidates)
                decision=b.select_m.resolve(result['decision'])
                self.assertEqual(decision['outcome'],'selected')
                self.assertEqual(decision['eligible'],expected)
                self.assertEqual(decision['selected'],expected[0])
                self.assertEqual(decision['binding'],
                    b.provider.binding if expected[0]==first else other.binding)

    def test_complete_empty_catalog_is_no_match_without_a_hidden_provider(self):
        b=Builder(initialize=False);b.policy()
        result=b.select(candidates=[],providers=[])
        decision=b.select_m.resolve(result['decision'])
        self.assertEqual((decision['outcome'],decision['reason'],decision['selected']),
                         ('no-match','complete-empty',None))
        self.assertEqual(decision['eligible'],[])

    def test_missing_catalog_and_missing_provider_remain_unresolved(self):
        for option in (dict(offerings=None),dict(providers=[])):
            with self.subTest(option=option):
                b=Builder();result=b.select(**option)
                d=b.select_m.resolve(result['decision'])
                self.assertEqual((d['outcome'],d['reason'],d['selected']),
                                 ('unresolved','incomplete-input',None))
                self.assertIsNone(b.select_m._last_selected)

    def test_declared_candidate_universe_cannot_omit_registered_offering(self):
        b=Builder()
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[],dispatch=None,reason='initial')),
            'candidate-universe')

    def test_extra_provider_proof_cannot_be_hidden_outside_declared_universe(self):
        b=Builder();b.add_provider()
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial')),'undeclared-provider-proof')

    def test_provider_receipt_and_history_are_exact_and_monotone(self):
        b=Builder();bad=copy.deepcopy(b.provider_proof)
        bad['receipt']['decision']['digest']=c.digest('tampered-receipt')
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'),providers=[bad]),'provider-current-receipt')
        no_match=b.select(candidates=[b.candidate(cost=101)])
        self.assertEqual(b.outcome('selection',no_match),'no-match')
        old=copy.deepcopy(b.provider_proof);old['history']=old['history'][:-1]
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'),providers=[old]),'provider-history-rollback')

    def test_selection_binds_fresh_provider_consumption_to_exact_operation_and_payload(self):
        for change in (dict(operation=ext('provider-operation','other')),
                       dict(payload_digest=c.digest('other-payload'))):
            with self.subTest(change=change):
                b=Builder();req=b.requirement(**change)
                self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
                    previous_selection=None,requirement=req,candidates=[b.candidate()],
                    dispatch=None,reason='initial')),'provider-operation-consumption')

    def test_offering_requires_exact_provider_configuration_binding_and_scope(self):
        for defect,code in (('configuration',None),('binding','offering-exact-configuration'),
                            ('scope','offering-scope')):
            with self.subTest(defect=defect):
                b=Builder(initialize=False)
                change=(dict(configuration=ext('provider-configuration','other')) if defect=='configuration' else
                        dict(binding=ext('provider-binding','other')) if defect=='binding' else
                        dict(scope=dict(b.offer_cfg['scope'],kind='tenant')))
                row=b.offering_row(**change)
                if code is None:
                    result=b.offer(row)
                    self.assertEqual(b.outcome('offering',result),'unresolved')
                    self.assertIsNone(b.offering_ref)
                else:
                    self.reject(b,b.envelope('offering','offer',dict(offering=row,previous=None)),code,'offering')

    def test_offering_revision_predecessor_and_revoke_are_separate(self):
        b=Builder();prior=b.offering_ref
        self.reject(b,b.envelope('offering','offer',dict(offering=b.offering_row(revision='1'),
            previous=prior)),'offering-revision','offering')
        successor=b.offering_row()
        self.reject(b,b.envelope('offering','offer',dict(offering=successor,
            previous=None)),'offering-predecessor','offering')
        result=b.apply('offering','revoke',dict(offering=prior))
        self.assertEqual(b.outcome('offering',result),'revoked')
        self.assertFalse(b.offer_m._offering_enabled[c.slot(prior)])
        self.assertEqual(b.outcome('selection',b.select()),'no-match')

    def test_policy_filter_closure_predecessor_and_constraints(self):
        b=Builder();row=b.policy_row(filters=v.FILTERS[:-1])
        self.reject(b,b.envelope('selection','policy',dict(policy=row,
            previous=b.select_m._policy_revision)),'policy-filter-closure')
        row=b.policy_row(max_cost=5)
        self.reject(b,b.envelope('selection','policy',dict(policy=row,previous=None)),'policy-predecessor')
        prior_head=b.select_m._head
        self.assertEqual(b.outcome('selection',b.policy(row)),'recorded')
        stale=b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'),expected=prior_head)
        self.reject(b,stale,'expected-current')
        self.assertEqual(b.outcome('selection',b.select()),'no-match')

    def test_model_offering_matches_exact_role_representation_capacity_and_usage(self):
        b=Builder(role='model')
        self.assertEqual(b.outcome('selection',b.select()),'selected')
        for change in (dict(capacity_required=101),dict(input_representation=ext('representation','other')),
                       dict(usage_dimensions=[ext('usage-dimension','other')])):
            with self.subTest(change=change):
                fresh=Builder(role='model')
                self.assertEqual(fresh.outcome('selection',fresh.select(requirement=fresh.requirement(**change))),
                                 'no-match')

    def test_tool_effect_and_reconciliation_semantics_are_exact(self):
        b=Builder(role='tool')
        self.assertEqual(b.outcome('selection',b.select()),'selected')
        for change in (dict(effects='none'),dict(operation_semantics=ext('operation-semantics','other')),
                       dict(reconciliation=ext('reconciliation-capability','other'))):
            with self.subTest(change=change):
                fresh=Builder(role='tool')
                self.assertEqual(fresh.outcome('selection',fresh.select(requirement=fresh.requirement(**change))),
                                 'no-match')

    def test_missing_and_expired_measurement_are_unknown_not_empty(self):
        for candidate in (lambda b:b.candidate(cost=None),
                          lambda b:dict(b.candidate(),measurement=dict(b.candidate()['measurement'],expires_at=1))):
            b=Builder();result=b.select(candidates=[candidate(b)])
            d=b.select_m.resolve(result['decision'])
            self.assertEqual((d['outcome'],d['reason'],d['selected']),('unresolved','incomplete-input',None))

    def test_current_guard_refusal_is_no_match_unknown_dominates(self):
        b=Builder();result=b.select(outcomes={'authorization':'refuse'})
        d=b.select_m.resolve(result['decision'])
        self.assertEqual((d['outcome'],d['governance'],d['reason'],d['eligible']),
                         ('no-match','denied','current-input-refusal',[]))
        b=Builder();result=b.select(outcomes={'authorization':'refuse'},omit={'context'})
        d=b.select_m.resolve(result['decision'])
        self.assertEqual((d['outcome'],d['governance'],d['reason']),
                         ('unresolved','unresolved','incomplete-input'))

    def test_formal_positive_inputs_do_not_grant_selection(self):
        b=Builder(purpose='formal',initialize=False)
        self.assertEqual(b.outcome('selection',b.policy()),'recorded')
        result=b.select(candidates=[],providers=[])
        self.assertEqual(b.outcome('selection',result),'unresolved')
        self.assertFalse(result['formal_admission'])

    def test_reselection_requires_current_authorization_context_and_dispatch_boundary(self):
        b=Builder();first_decision=b.select()['decision']
        self.assertEqual(b.select_m.resolve(first_decision)['selected'],b.offering_ref)
        for options in (dict(dispatch=None),
                        dict(dispatch=b.dispatch(),omit={'authorization'}),
                        dict(dispatch=b.dispatch(),omit={'context'})):
            result=b.select(reason='reselection',**options)
            self.assertEqual(b.outcome('selection',result),'unresolved')
            self.assertEqual(b.select_m._last_selected,first_decision)
        prior_selection=b.select_m._selection
        result=b.select(reason='reselection',dispatch=b.dispatch())
        self.assertEqual(b.outcome('selection',result),'selected')
        self.assertEqual(b.select_m.resolve(result['decision'])['previous'],prior_selection)

    def test_possible_dispatch_requires_new_reconciliation_and_rejects_old_observation(self):
        b=Builder();first=b.select()['decision']
        one=b.dispatch('known-not-dispatched')
        self.assertEqual(b.outcome('selection',b.select(reason='reselection',dispatch=one,
            omit={'context'})),'unresolved')
        two=b.dispatch('possibly-dispatched')
        self.assertEqual(b.outcome('selection',b.select(reason='reselection',dispatch=two)),'unresolved')
        self.assertIn(c.key(first),b.select_m._dispatch_pending)
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=first,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=one,reason='reselection')),'dispatch-observation-predecessor')
        three=b.dispatch('known-not-dispatched')
        self.assertEqual(b.outcome('selection',b.select(reason='reselection',dispatch=three)),'unresolved')
        four=b.dispatch('reconciled-no-effect')
        self.assertEqual(b.outcome('selection',b.select(reason='reselection',dispatch=four,
            outcomes={'reconciliation':'refuse'})),'unresolved')
        self.assertIn(c.key(first),b.select_m._dispatch_pending)
        result=b.select(reason='reselection',dispatch=four)
        self.assertEqual(b.outcome('selection',result),'selected')
        self.assertNotIn(c.key(first),b.select_m._dispatch_pending)

    def test_intermediate_no_match_keeps_last_selected_and_still_requires_reselection(self):
        b=Builder();first=b.select()['decision']
        no_match=b.select(reason='reselection',dispatch=b.dispatch(),
                          candidates=[b.candidate(cost=101)])
        self.assertEqual(b.outcome('selection',no_match),'no-match')
        self.assertEqual(b.select_m._last_selected,first)
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=first,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial')),'reselection-reason')
        self.assertEqual(b.outcome('selection',b.select(reason='fallback',dispatch=b.dispatch())),
                         'selected')

    def test_reselection_cannot_switch_semantic_operation_or_rebind_dispatch_observation(self):
        b=Builder();b.select();observation=b.dispatch()
        self.assertEqual(b.outcome('selection',b.select(reason='reselection',dispatch=observation,
            omit={'context'})),'unresolved')
        changed=dict(observation,state='possibly-dispatched')
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=b.select_m._last_selected,requirement=b.requirement(),
            candidates=[b.candidate()],dispatch=changed,reason='reselection')),'observation-rebind')
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=b.select_m._last_selected,requirement=b.requirement(
                operation=ext('provider-operation','other')),candidates=[b.candidate()],
            dispatch=observation,reason='reselection')),'semantic-operation-drift')

    def test_offering_history_rollback_and_policy_head_drift_reject_atomically(self):
        b=Builder();b.select(candidates=[b.candidate(cost=101)])
        offered=dict(config=copy.deepcopy(b.offer_cfg),history=[])
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'),offerings=offered),'offering-history-rollback')
        old=b.select_m._policy;b.policy(b.policy_row(max_cost=20))
        self.reject(b,b.envelope('selection','select',dict(policy=old,previous_selection=None,
            requirement=b.requirement(),candidates=[b.candidate()],dispatch=None,
            reason='initial')),'selection-policy-current')

    def test_source_subject_equivocation_stale_revision_and_cut_binding(self):
        b=Builder();candidate=b.candidate(cost=101)
        self.assertEqual(b.outcome('selection',b.select(candidates=[candidate])),'no-match')
        self.reject(b,b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[candidate],
            dispatch=None,reason='initial'),source_revisions={'constraints':1},
            outcomes={'constraints':'refuse'}),'source-equivocation')
        self.assertEqual(b.outcome('selection',b.select(candidates=[candidate])),'no-match')
        stale=b.select(candidates=[candidate],source_revisions={'constraints':1})
        self.assertEqual(b.outcome('selection',stale),'unresolved')
        e=b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'),source_revisions={'constraints':1})
        self.reject(b,e,'source-subject-rebind')
        e=b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'))
        e['request']['inputs']=[]
        self.reject(b,e,'request-input-cut')

    def test_exact_replay_crash_and_detached_results(self):
        b=Builder();e=b.envelope('selection','select',dict(policy=b.select_m._policy,
            previous_selection=None,requirement=b.requirement(),candidates=[b.candidate()],
            dispatch=None,reason='initial'))
        before=b.select_m.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:b.select_m.apply(e,fail_at='before_commit')
        self.assertFalse(caught.exception.committed);self.assertEqual(b.select_m.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as caught:b.select_m.apply(e,fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        saved=b.select_m.snapshot();result=b.select_m.apply(e)
        self.assertEqual(b.select_m.snapshot(),saved)
        result['decision']['digest']=c.digest('mutated-return')
        self.assertEqual(b.select_m.snapshot(),saved)
        wrong=copy.deepcopy(e);wrong['request']['now']=2
        self.reject(b,wrong,'idempotency-payload-conflict')

    def test_strict_encoding_numeric_types_and_owner_boundary(self):
        for defect in ('float_cost','bool_now','revision_lf','digest_lf','owner'):
            with self.subTest(defect=defect):
                b=Builder();candidate=b.candidate()
                if defect=='float_cost':candidate['measurement']['cost']=1.5
                e=b.envelope('selection','select',dict(policy=b.select_m._policy,
                    previous_selection=None,requirement=b.requirement(),candidates=[candidate],
                    dispatch=None,reason='initial'))
                if defect=='bool_now':e['request']['now']=True
                elif defect=='revision_lf':e['request']['inputs'][0]['source']['revision']+='\n'
                elif defect=='digest_lf':e['request']['proof_cut']+='\n'
                elif defect=='owner':e['request']['issuer']=v.OWNERS['offering']
                self.reject(b,e,'integer-only' if defect=='float_cost' else
                    'owner-boundary' if defect=='owner' else 'schema')


def run_cases():
    rows=c.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    names=[row['test'] for row in rows]
    methods=sorted(name for name in dir(OfferingSelectionTests) if name.startswith('test_'))
    v.need(len(names)==len(set(names)) and sorted(names)==methods,'fixture-test-map')
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=0).run(
        unittest.TestSuite(OfferingSelectionTests(name) for name in names))
    v.need(result.wasSuccessful() and result.testsRun==len(rows),'fixture-failure')
    return dict(scenarios=len(rows),cases=names,fixture_conformant=True,**v.NO_GRANTS)
