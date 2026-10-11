"""CT37 finite telemetry policy, governed projection and real CT18 usage tests."""
import copy
import json
import sys
import unittest

import validate_observability as v

c = v.c
sys.modules['validate_usage'] = v.u
t = v.launcher.load_checked(
    '_ct37_usage_fixtures', v.ROOT.parent / 'usage_v1/tests/test_usage_contract.py',
    'a701120c674bd84c45a38dae62429674c298c9b159c758776ff28540eb44adb1')
SCHEMAS = v.Schemas()


def ext(kind, name):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


class Builder:
    def __init__(self, *, boundaries=('workorder', 'agent_run', 'model'),
                 sampling=100, export=True, queue_limit=2, propagation=True, streams=1):
        self.usage_builder, self.usage = t.ready('applied')
        self.seq = 0
        self.guard_revisions = {}
        b = self.usage_builder.b
        subjects = dict(workorder=b.wo, agent_run=b.root,
            model=b.op, non_model=b.op)
        contexts = []
        for i, boundary in enumerate(boundaries):
            subject = subjects.get(boundary, ext(v.KINDS[boundary], str(i)))
            parent = contexts[i - 1]['ref'] if i else None
            contexts.append(dict(ref=ext('correlation-context', str(i)), stream=i % streams, boundary=boundary,
                subject=subject, workorder=b.wo, run=b.root, parent=parent, links=[]))
        self.cfg = dict(lineage=copy.deepcopy(b.commercial.lineage), scope=copy.deepcopy(b.scope),
            streams=[dict(ref=ext('telemetry-stream', str(i)),
                          producer='fixture-producer' if i == 0 else 'fixture-producer-' + str(i))
                     for i in range(streams)],
            contexts=contexts, destination=ext('telemetry-destination','one'),
            recipient=ext('telemetry-recipient','one'),
            representation=ext('telemetry-representation','json'),
            backend_schema=ext('telemetry-backend-schema','one'), purpose='bounded telemetry',
            clock=ext('clock','monotonic'), epoch='process-one', usage_base=self.usage._base)
        self.m = v.Model(self.cfg, schemas=SCHEMAS)
        self.profile = dict(profile=ext('observability-profile','one'), state='active',
            propagation=propagation, sampling=sampling, fields=['model_name','status'],
            export=export, retention_ticks=10, queue_limit=queue_limit, timeout_ticks=5,
            latency=['provider','wait'])
        self.policy()

    def envelope(self, action, data, *, now=10, expected='current', policy='current',
                 issuer=None, idempotency=None):
        self.seq += 1
        q = dict(issuer=issuer or ('fixture-producer' if action == 'observe' else v.OWNER),
            action=action, idempotency=idempotency or 'ct37-command-' + str(self.seq),
            expected=self.m._head if expected == 'current' else expected,
            policy=self.m._policy if policy == 'current' else policy,
            now=now, data=copy.deepcopy(data))
        return dict(request=q, payload_digest=v.payload_digest(self.m.config_digest, q))

    def apply(self, action, data, **kw): return self.m.apply(self.envelope(action, data, **kw))

    def policy(self, **changes):
        profile = dict(self.profile, **changes)
        result = self.apply('set_policy', dict(previous=self.m._policy, profile=profile))
        self.profile = profile
        return result

    def projection(self, index=2, *, name='one', attributes=None, usage=None, intervals=None,
                   external=None, reported_usage=None):
        ctx = self.cfg['contexts'][index]
        item = ext('telemetry-item', name)
        return dict(item=item, context=ctx['ref'], scope=self.cfg['scope'],
            source_cut=ext('telemetry-source-cut', name),
            parent=ctx['parent'] if self.profile['propagation'] else None,
            links=ctx['links'] if self.profile['propagation'] else [],
            attributes={'status':'ok'} if attributes is None else attributes,
            external=[] if external is None else external,
            intervals=[] if intervals is None else intervals,
            usage=[] if usage is None else usage,
            reported_usage=[] if reported_usage is None else reported_usage)

    def guards(self, projection, *, negative=None, no_export=None, change=None):
        item = projection['item']; key = c.key(item)
        binding = dict(config=self.m.config_digest, item=item, scope=self.cfg['scope'],
            policy=self.m._policy, source_cut=projection['source_cut'],
            projection_digest=c.digest(projection), destination=self.cfg['destination'],
            recipient=self.cfg['recipient'], representation=self.cfg['representation'],
            backend_schema=self.cfg['backend_schema'], purpose=self.cfg['purpose'],
            fields=sorted(projection['attributes']),
            classifications=[ext('classification-decision','public')])
        if change: binding.update(change)
        rows = []
        for role in v.ROLES:
            pair = key, role
            old = self.m._guards.get(key, {}).get(role)
            revision = int(old['ref']['revision']) + 1 if old else 1
            self.guard_revisions[pair] = revision
            body = dict(issuer=v.ISSUERS[role], role=role, binding=copy.deepcopy(binding),
                previous=old['ref'] if old else None,
                outcome='denied' if role == negative else v.POSITIVE[role],
                no_export=role == no_export, valid_from=0, expires_at=100)
            rows.append(c.record('telemetry-' + role, v.guard_id(self.m.config_digest,item,role),
                                 body, str(revision)))
        return rows

    def govern(self, p, **kw):
        rows = self.guards(p, **kw)
        return self.apply('govern', dict(item=p['item'], rows=rows))

    def observe(self, p, index=2, *, owner=None, refs=None, **kw):
        data = dict(context=index, projection=p, guards=self.m._guard_refs(c.key(p['item'])))
        kw.setdefault('issuer',self.cfg['streams'][self.cfg['contexts'][index]['stream']]['producer'])
        e = self.envelope('observe', data, **kw)
        if owner is not None:
            return self.m.observe_usage(owner,e,refs)
        return self.m.apply(e)

    def export_item(self, p, *, backend='accepted', elapsed=1, **kw):
        data = dict(item=p['item'], guards=self.m._guard_refs(c.key(p['item'])),
                    backend=backend, elapsed=elapsed)
        return self.apply('export_item', data, **kw)

    def usage_for(self, index=2):
        entry = self.usage_builder.m.snapshot()['entries'][0]
        return self.m.usage_projection(self.usage, [entry], index)


class ObservabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, e, code=None):
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection) as caught: b.m.apply(e)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual(b.m._view(), before)

    def test_real_usage_is_read_only_and_export_is_attempt_only(self):
        b = Builder()
        source_before = b.usage.snapshot()
        usage = b.usage_for()
        p = b.projection(usage=usage)
        b.govern(p)
        obs = b.observe(p, owner=b.usage, refs=[usage[0]['entry']])['output']
        self.assertEqual(b.m.resolve(obs)['projection']['usage'], usage)
        attempt = b.export_item(p)['output']
        self.assertEqual(b.m.resolve(attempt)['outcome'], 'accepted')
        self.assertEqual(b.usage.snapshot(), source_before)
        self.assertEqual(b.m.status()['queued'], [])
        self.assertEqual({k: b.m.status()[k] for k in v.NO_GRANTS}, v.NO_GRANTS)

    def test_parent_context_need_not_have_observation(self):
        b = Builder()
        p = b.projection()
        b.govern(p); b.observe(p)
        self.assertEqual(len(b.m._observations), 1)
        self.assertEqual(b.m.resolve(next(iter(b.m._observations.values())))['projection']['parent'],
                         b.cfg['contexts'][2]['parent'])

    def test_declared_boundaries_and_optional_model_attributes(self):
        b = Builder(boundaries=tuple(v.KINDS))
        for index, boundary in enumerate(v.KINDS):
            with self.subTest(boundary=boundary):
                p = b.projection(index, name=boundary, attributes={})
                b.govern(p); result = b.observe(p,index)
                self.assertEqual(b.m.resolve(result['output'])['projection']['attributes'], {})
        self.assertEqual(len(b.m._observations), len(v.KINDS))

    def test_correlation_cycle_and_cross_workorder_rejected(self):
        b = Builder()
        for change in ('cycle','cross-workorder'):
            with self.subTest(change=change):
                cfg = copy.deepcopy(b.cfg)
                if change == 'cycle': cfg['contexts'][1]['parent'] = cfg['contexts'][2]['ref']
                else: cfg['contexts'][1]['workorder'] = ext('execution-workorder','foreign')
                with self.assertRaises(v.Rejection) as caught: v.Model(cfg,schemas=SCHEMAS)
                self.assertEqual(caught.exception.code,
                                 'causality-cycle-or-unknown' if change == 'cycle' else 'cross-workorder-correlation')

    def test_external_ids_are_optional_and_not_identity(self):
        b = Builder()
        external = [dict(backend='fixture',kind='span',value='same-external-span')]
        for name in ('one','two'):
            p = b.projection(name=name,external=external)
            b.govern(p); b.observe(p)
        self.assertEqual(len(b.m._observations),2)

    def test_all_five_role_denials_and_no_export_fail_before_observe(self):
        for role in v.ROLES:
            for denial in ('negative','no-export'):
                with self.subTest(role=role,denial=denial):
                    b = Builder(); p = b.projection()
                    b.govern(p, **({'negative':role} if denial=='negative' else {'no_export':role}))
                    e = b.envelope('observe',dict(context=2,projection=p,
                        guards=b.m._guard_refs(c.key(p['item']))))
                    self.reject(b,e,'current-export-predicates')
                    self.assertEqual(b.m.status()['queued'],[])

    def test_late_negative_role_invalidates_queue_and_export(self):
        for role in v.ROLES:
            with self.subTest(role=role):
                b = Builder(); p = b.projection(); b.govern(p); b.observe(p)
                b.govern(p,negative=role)
                self.assertEqual(b.m.status()['queued'],[])
                self.assertEqual(b.m.status()['dispositions'][0]['state'],'governance_superseded')
                e = b.envelope('export_item',dict(item=p['item'],
                    guards=b.m._guard_refs(c.key(p['item'])),backend='accepted',elapsed=1))
                self.reject(b,e,'export-not-eligible')

    def test_policy_successor_cas_and_queue_invalidation(self):
        b = Builder(); p = b.projection(); b.govern(p); b.observe(p)
        old = b.m._policy
        e = b.envelope('set_policy',dict(previous=None,profile=b.profile))
        self.reject(b,e,'policy-expected-current')
        b.policy(sampling=0)
        self.assertNotEqual(b.m._policy,old)
        self.assertEqual(b.m.status()['queued'],[])
        self.assertEqual(b.m.status()['dispositions'][0]['state'],'policy_superseded')
        e = b.envelope('export_item',dict(item=p['item'],
            guards=b.m._guard_refs(c.key(p['item'])),backend='accepted',elapsed=1))
        self.reject(b,e,'export-not-eligible')

    def test_guard_revision_and_route_binding_rejected_atomically(self):
        b = Builder(); p = b.projection(); b.govern(p)
        rows = b.guards(p)
        stale = copy.deepcopy(rows[0]); stale = c.record(stale['ref']['kind'],stale['ref']['id'],
            stale['payload'], '1')
        e = b.envelope('govern',dict(item=p['item'],rows=[stale,*rows[1:]]))
        self.reject(b,e,'guard-revision')
        rows = b.guards(p,change={'destination':ext('telemetry-destination','other')})
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=rows)),'guard-route-policy')

    def test_projection_metadata_and_fields_bound_before_queue(self):
        b = Builder(); p = b.projection(); b.govern(p)
        for key, value in [('external',[dict(backend='fixture',kind='trace',value='new')]),
                           ('attributes',{'status':'ok','model_name':'new'})]:
            with self.subTest(key=key):
                changed = copy.deepcopy(p); changed[key] = value
                e = b.envelope('observe',dict(context=2,projection=changed,
                    guards=b.m._guard_refs(c.key(p['item']))))
                self.reject(b,e,'projection-binding')

    def test_missing_classification_and_redaction_field_mismatch(self):
        b = Builder(); p = b.projection()
        rows = b.guards(p,change={'classifications':[]})
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=rows)),'schema')
        rows = b.guards(p,change={'fields':['model_name']})
        b.apply('govern',dict(item=p['item'],rows=rows))
        e = b.envelope('observe',dict(context=2,projection=p,
            guards=b.m._guard_refs(c.key(p['item']))))
        self.reject(b,e,'projection-binding')

    def test_sampling_and_queue_saturation_do_not_change_usage(self):
        sampled = Builder(sampling=0)
        source_before = sampled.usage.snapshot()
        usage = sampled.usage_for(); p = sampled.projection(usage=usage)
        sampled.govern(p); sampled.observe(p,owner=sampled.usage,refs=[usage[0]['entry']])
        self.assertEqual(sampled.m.status()['dispositions'][0]['state'],'sampled_out')
        self.assertEqual(sampled.usage.snapshot(),source_before)
        full = Builder(queue_limit=1)
        for name in ('one','two'):
            projection = full.projection(name=name); full.govern(projection); full.observe(projection)
        self.assertEqual([x['state'] for x in full.m.status()['dispositions']],['queued','queue_full'])
        self.assertEqual(len(full.m.status()['queued']),1)

    def test_backend_failure_timeout_and_no_wire_authority(self):
        for backend,elapsed,expected in [('unavailable',1,'unavailable'),
                                          ('backpressure',1,'backpressure'),
                                          ('accepted',5,'timeout')]:
            with self.subTest(backend=backend,elapsed=elapsed):
                b = Builder(); p = b.projection(); b.govern(p); b.observe(p)
                result = b.export_item(p,backend=backend,elapsed=elapsed)
                attempt = b.m.resolve(result['output'])
                self.assertEqual(attempt['outcome'],expected)
                self.assertEqual({k:result[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_retention_expiry_and_guard_expiry_drop_queue(self):
        for now,state in ((20,'retention_expired'),(100,'governance_expired_or_denied')):
            with self.subTest(now=now):
                b = Builder()
                if now == 100: b.policy(retention_ticks=200)
                p = b.projection(); b.govern(p); b.observe(p)
                b.apply('advance',{},now=now)
                self.assertEqual(b.m.status()['dispositions'][0]['state'],state)
                self.assertEqual(b.m.status()['queued'],[])

    def test_wrong_stream_producer_cannot_observe(self):
        b = Builder(); p = b.projection(); b.govern(p)
        e = b.envelope('observe',dict(context=2,projection=p,
            guards=b.m._guard_refs(c.key(p['item']))),issuer='other-producer')
        self.reject(b,e,'producer-owner')

    def test_stream_local_sequences_and_second_producer(self):
        b = Builder(streams=2)
        for index in (1,2,0):
            p = b.projection(index,name=str(index)); b.govern(p); b.observe(p,index)
        values = [(b.m.resolve(ref)['stream'],b.m.resolve(ref)['sequence'])
                  for ref in b.m._observations.values()]
        self.assertEqual([seq for _,seq in values],[1,1,2])
        self.assertNotEqual(values[0][0],values[1][0])

    def test_clock_domain_mismatch_retains_unknown_duration(self):
        b = Builder()
        interval = lambda category,a,bp: dict(category=category,start=a,end=bp)
        clock=b.cfg['clock']; other=ext('clock','other')
        first=dict(clock=clock,epoch='one',tick=10)
        intervals=[interval('provider',first,dict(clock=clock,epoch='one',tick=15)),
                   interval('wait',first,dict(clock=other,epoch='two',tick=3))]
        p=b.projection(intervals=intervals); b.govern(p)
        row=b.m.resolve(b.observe(p)['output'])
        self.assertEqual(row['latencies'],[dict(category='provider',duration=5,comparable=True),
                                           dict(category='wait',duration=None,comparable=False)])

    def test_classification_successor_invalidates_other_item_and_rollback(self):
        b=Builder(); p1=b.projection(name='one'); p2=b.projection(name='two')
        b.govern(p1); b.observe(p1)
        fresh=ext('classification-decision','public'); fresh['revision']='2'
        fresh['digest']=c.digest(['classification-decision','public','2'])
        b.apply('govern',dict(item=p2['item'],rows=b.guards(p2,
            change={'classifications':[fresh]})))
        self.assertEqual(b.m.status()['queued'],[])
        self.assertEqual(b.m.status()['dispositions'][0]['state'],'governance_expired_or_denied')
        e=b.envelope('govern',dict(item=p1['item'],rows=b.guards(p1)))
        self.reject(b,e,'classification-rollback')

    def test_real_usage_pending_no_entry_and_tampered_owner_rejected(self):
        b=Builder()
        pending_builder,pending=t.ready('pending')
        self.assertEqual(pending.snapshot()['entries'],[])
        self.assertEqual(pending._base,b.m.config['usage_base'])
        with self.assertRaises(v.Rejection) as caught:
            b.m.usage_projection(pending,[ext('usage-entry','invented')],2)
        self.assertEqual(caught.exception.code,'owned-reference')
        entry=b.usage_builder.m.snapshot()['entries'][0]
        b.usage._entries['tampered']=entry
        with self.assertRaises(v.Rejection) as caught: b.m.usage_projection(b.usage,[entry],2)
        self.assertEqual(caught.exception.code,'usage-owner-integrity')

    def test_real_usage_projection_drift_and_reported_disagreement_are_diagnostic(self):
        b=Builder(); usage=b.usage_for(); entry=usage[0]['entry']
        p=b.projection(usage=usage,reported_usage=[dict(dimension=usage[0]['dimension'],
            unit=usage[0]['unit'],quantity=dict(coefficient='999',scale=3))])
        b.govern(p)
        before=b.usage.snapshot(); observed=b.observe(p,owner=b.usage,refs=[entry])['output']
        self.assertTrue(b.m.resolve(observed)['usage_disagreement'])
        self.assertEqual(b.usage.snapshot(),before)
        altered=copy.deepcopy(p); altered['usage'][0]['quantity']['coefficient']='999'
        e=b.envelope('observe',dict(context=2,projection=altered,
            guards=b.m._guard_refs(c.key(p['item']))))
        state=copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection) as caught: b.m.observe_usage(b.usage,e,[entry])
        self.assertEqual(caught.exception.code,'usage-projection-drift')
        self.assertEqual(b.m._view(),state)

    def test_two_actual_applied_usage_entries_keep_dimensions_separate(self):
        b=Builder(); upstream=b.usage_builder
        d2=upstream.add('usage-dimension','dimension-two',dict(upstream.body(upstream.dimension),name='second-dimension'))
        u2=upstream.add('usage-unit','unit-two',dict(upstream.body(upstream.unit),name='second-unit',dimension=d2))
        quantity=dict(coefficient='2000',scale=3)
        evidence=upstream.evidence('two',occurrence='occurrence-two',dimension=d2,unit=u2,
            quantity=quantity,duplicate_key='duplicate-two',
            conflict_key=v.u.occurrence(upstream.projection,'occurrence-two'))
        obs=upstream.apply('register',evidence=evidence)['observation']
        decision=upstream.apply('recognize',occurrence='occurrence-two',sources=[obs],
            dimension=d2,unit=u2,quantity=quantity,expected=None)
        self.assertEqual(decision['outcome'],'allowed')
        upstream.apply('begin-application',expected=None,expected_watermark=None)
        upstream.apply('report-application',expected_watermark=None)
        entries=upstream.m.snapshot()['entries']
        self.assertEqual(len(entries),2)
        projected=b.m.usage_projection(b.usage,entries,2)
        self.assertEqual({x['dimension']['id'] for x in projected},
                         {upstream.dimension['id'],d2['id']})
        self.assertEqual({x['quantity']['coefficient'] for x in projected},{'1000','2000'})
        p=b.projection(usage=projected); b.govern(p)
        b.observe(p,owner=b.usage,refs=entries)
        self.assertEqual(len(b.usage.snapshot()['entries']),2)

    def test_idempotent_observation_and_conflicting_payload(self):
        b=Builder(); p=b.projection(); b.govern(p)
        data=dict(context=2,projection=p,guards=b.m._guard_refs(c.key(p['item'])))
        e=b.envelope('observe',data)
        first=b.m.apply(e)
        self.assertEqual(b.m.apply(e),first)
        self.assertEqual(len(b.m._observations),1)
        changed=copy.deepcopy(e)
        changed['request']['data']['projection']['external']=[dict(backend='fixture',kind='log',value='changed')]
        changed['payload_digest']=v.payload_digest(b.m.config_digest,changed['request'])
        self.reject(b,changed,'idempotency-conflict')
        b.observe(p)
        self.assertEqual(len(b.m._observations),1)

    def test_precommit_and_response_loss_are_atomic(self):
        b=Builder(); p=b.projection(); b.govern(p)
        e=b.envelope('observe',dict(context=2,projection=p,
            guards=b.m._guard_refs(c.key(p['item']))))
        before=copy.deepcopy(b.m._view())
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(e,fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(b.m._view(),before)
        with self.assertRaises(v.SimulatedCrash) as caught: b.m.apply(e,fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(len(b.m._observations),1)
        result=b.m.apply(e)
        self.assertEqual(result['output'],next(iter(b.m._observations.values())))
        self.assertEqual(len(b.m._observations),1)

    def test_history_recovery_and_typed_state_tamper(self):
        b=Builder(); p=b.projection(); b.govern(p); b.observe(p)
        recovered=v.Model(b.cfg,b.m.history(),schemas=SCHEMAS)
        self.assertEqual(recovered.snapshot(),b.m.snapshot())
        with self.assertRaises(v.Rejection) as caught:
            v.Model(b.cfg,b.m.history()+[b.m.history()[-1]],schemas=SCHEMAS)
        self.assertEqual(caught.exception.code,'duplicate-history-command')
        b.m._queue=tuple(b.m._queue)
        with self.assertRaises(v.Rejection) as caught: b.m.status()
        self.assertEqual(caught.exception.code,'owned-state-integrity')

    def test_local_clock_rollback_and_expected_head_reject_atomically(self):
        b=Builder(); p=b.projection(); b.govern(p)
        e=b.envelope('observe',dict(context=2,projection=p,
            guards=b.m._guard_refs(c.key(p['item']))),now=9)
        self.reject(b,e,'local-clock-rollback')
        stale=b.envelope('advance',{},expected=None)
        self.reject(b,stale,'expected-current')

    def test_policy_exact_replay_does_not_issue_second_successor(self):
        b=Builder()
        profile=dict(b.profile,sampling=0)
        e=b.envelope('set_policy',dict(previous=b.m._policy,profile=profile))
        first=b.m.apply(e)
        self.assertEqual(b.m.apply(e),first)
        self.assertEqual(b.m._policy_revision,2)
        changed=copy.deepcopy(e)
        changed['request']['data']['profile']['sampling']=50
        changed['payload_digest']=v.payload_digest(b.m.config_digest,changed['request'])
        self.reject(b,changed,'idempotency-conflict')

    def test_historical_export_replay_never_requeues_or_reissues(self):
        b=Builder(); p=b.projection(); b.govern(p); b.observe(p)
        e=b.envelope('export_item',dict(item=p['item'],
            guards=b.m._guard_refs(c.key(p['item'])),backend='accepted',elapsed=1))
        first=b.m.apply(e)
        before=b.m.snapshot()
        self.assertEqual(b.m.apply(e),first)
        self.assertEqual(b.m.snapshot(),before)
        self.assertEqual(b.m.status()['queued'],[])
        self.assertFalse(first['physical_delivery'])

    def test_strict_terminal_patterns_reject_newlines(self):
        b = Builder()
        binding = b.guards(b.projection())[0]['payload']['binding']
        for definition, field, value in (
            ('ref', 'digest', ext('telemetry-item', 'strict')),
            ('ref', 'revision', ext('telemetry-item', 'strict')),
            ('quantity', 'coefficient', dict(coefficient='10', scale=0)),
            ('config', 'usage_base', b.cfg),
            ('binding', 'config', binding),
            ('binding', 'projection_digest', binding),
            ('envelope', 'payload_digest', b.envelope('advance', {})),
        ):
            SCHEMAS.check(value, definition)
            changed = copy.deepcopy(value); changed[field] += '\n'
            with self.subTest(definition=definition, field=field):
                with self.assertRaises(v.Rejection) as caught: SCHEMAS.check(changed, definition)
                self.assertEqual(caught.exception.code, 'schema')

    def test_five_role_closure_digest_scope_and_shared_binding(self):
        b=Builder(); p=b.projection()
        rows=b.guards(p)
        for altered,code in [([*rows[:4]],'schema'),
                             ([rows[0],rows[0],*rows[2:]],'guard-identity-digest')]:
            with self.subTest(code=code):
                self.reject(b,b.envelope('govern',dict(item=p['item'],rows=altered)),code)
        altered=copy.deepcopy(rows)
        altered[0]['ref']['digest']=c.digest('wrong-record')
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=altered)),'guard-identity-digest')
        altered=b.guards(p,change={'scope':t.t.scope('two')})
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=altered)),'guard-subject')
        altered=copy.deepcopy(rows)
        body=copy.deepcopy(altered[1]['payload'])
        body['binding']['projection_digest']=c.digest('another-projection')
        altered[1]=c.record(altered[1]['ref']['kind'],altered[1]['ref']['id'],body,
                            altered[1]['ref']['revision'])
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=altered)),'guard-binding-mismatch')

    def test_wrong_source_cut_and_old_guard_refs_cannot_export(self):
        b=Builder(); p=b.projection()
        wrong=b.guards(p,change={'source_cut':ext('telemetry-source-cut','other')})
        b.apply('govern',dict(item=p['item'],rows=wrong))
        e=b.envelope('observe',dict(context=2,projection=p,
            guards=b.m._guard_refs(c.key(p['item']))))
        self.reject(b,e,'projection-binding')
        b.govern(p); b.observe(p)
        old=b.m._guard_refs(c.key(p['item']))
        b.govern(p)
        e=b.envelope('export_item',dict(item=p['item'],guards=old,backend='accepted',elapsed=1))
        self.reject(b,e,'export-current-guards')

    def test_guard_same_revision_rebinding_and_wrong_predecessor(self):
        b=Builder(); p=b.projection(); b.govern(p)
        rows=b.guards(p)
        body=copy.deepcopy(rows[0]['payload']); body['outcome']='denied'
        rows[0]=c.record(rows[0]['ref']['kind'],rows[0]['ref']['id'],body,'1')
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=rows)),'guard-revision')
        rows=b.guards(p)
        body=copy.deepcopy(rows[0]['payload']); body['previous']=None
        rows[0]=c.record(rows[0]['ref']['kind'],rows[0]['ref']['id'],body,'2')
        self.reject(b,b.envelope('govern',dict(item=p['item'],rows=rows)),'guard-predecessor')

    def test_disabled_or_no_export_policy_denies_and_no_propagation_is_exact(self):
        for profile in ({'state':'disabled'},{'export':False}):
            with self.subTest(profile=profile):
                b=Builder(); b.policy(**profile)
                p=b.projection(); b.govern(p)
                e=b.envelope('observe',dict(context=2,projection=p,
                    guards=b.m._guard_refs(c.key(p['item']))))
                self.reject(b,e,'current-export-predicates')
        b=Builder(propagation=False); p=b.projection()
        self.assertIsNone(p['parent'])
        b.govern(p); b.observe(p)
        child=b.projection(name='wrong-parent')
        child['parent']=b.cfg['contexts'][2]['parent']
        b.govern(child)
        e=b.envelope('observe',dict(context=2,projection=child,
            guards=b.m._guard_refs(c.key(child['item']))))
        self.reject(b,e,'propagation-binding')

    def test_same_clock_other_epoch_or_negative_tick_has_no_duration(self):
        for change in ('epoch','backward'):
            with self.subTest(change=change):
                b=Builder(); point=dict(clock=b.cfg['clock'],epoch='one',tick=10)
                end=dict(point,epoch='two') if change=='epoch' else dict(point,tick=9)
                p=b.projection(intervals=[dict(category='provider',start=point,end=end)])
                b.govern(p); ref=b.observe(p)['output']
                self.assertEqual(b.m.resolve(ref)['latencies'],
                    [dict(category='provider',duration=None,comparable=False)])

    def test_revocation_does_not_make_historical_replay_a_fresh_export(self):
        b=Builder(); p=b.projection(); b.govern(p)
        observe=b.envelope('observe',dict(context=2,projection=p,
            guards=b.m._guard_refs(c.key(p['item']))))
        observed=b.m.apply(observe)
        export=b.envelope('export_item',dict(item=p['item'],
            guards=b.m._guard_refs(c.key(p['item'])),backend='accepted',elapsed=1))
        attempted=b.m.apply(export)
        b.govern(p,no_export='redaction')
        prior=b.m.snapshot()
        self.assertEqual(b.m.apply(observe),observed)
        self.assertEqual(b.m.apply(export),attempted)
        self.assertEqual(b.m.snapshot(),prior)
        self.assertEqual(b.m.status()['queued'],[])
        self.assertFalse(attempted['export_authorized'])


def run_cases():
    cases = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    names = [row['test'] for row in cases]
    methods = sorted(name for name in dir(ObservabilityTests) if name.startswith('test_'))
    v.need(len(names) == len(set(names)) and sorted(names) == methods, 'fixture-test-map')
    suite = unittest.TestSuite(ObservabilityTests(name) for name in names)
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    v.need(result.wasSuccessful() and result.testsRun == len(cases), 'fixture-failure')
    return dict(scenarios=len(cases), cases=names, fixture_conformant=True, **v.NO_GRANTS)
