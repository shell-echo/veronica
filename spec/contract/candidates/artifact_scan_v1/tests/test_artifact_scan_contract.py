"""Finite CT29 scan predicates over replayed CT11 Artifact ownership."""
import copy
import hashlib
import sys
import unittest
from unittest.mock import patch

import validate_artifact_scan as v


c = v.c
SCHEMAS = v.Schemas()
sys.modules['validate_artifact'] = v.a
t = v.launcher.load_checked(
    '_ct29_artifact_tests',
    v.ROOT.parent / 'artifact_v1/tests/test_artifact_contract.py',
    '77324aa8ccb2a26c9642bc0c92da24acf13867c530b19772d1537cfa656378e6')


def ext(kind, name='fixture'):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


def changed(payload, **fields):
    result = copy.deepcopy(payload)
    result.update(copy.deepcopy(fields))
    return result


def set_fields(**fields):
    def edit(value): value.update(copy.deepcopy(fields))
    return edit


class Builder:
    """Builds a CT11 promotion first, then exact protected CT29 inputs."""
    def __init__(self, options=None):
        self.source = t.Builder()
        promotion = self.source.envelope('promote')
        self.promoted = v.a.Model()
        self.promotion = self.promoted.apply(promotion)
        self.initial_promotion = copy.deepcopy(promotion)
        self.initial_history = self.promoted.history()
        self.artifact_db = copy.deepcopy(promotion['database'])
        self.m = v.Model(artifact_history=self.promoted.history(), schemas=SCHEMAS)
        self.subject = self.promotion['subject']
        self.scope, self.actor = t.boundary(), t.actor()
        self.sequence = 0
        self.decision = None
        self.build(options or {})

    def build(self, options=None, revision='1', context_name='scan-context'):
        options = options or {}
        self.records, self.current, self.refs = [], [], {}
        subject = self.subject
        version = self.m._artifact.resolve(subject, 'artifact-revision')
        mode = ['interpretation.mode', 'veronica', 'parse', '1']
        scopes = {name: [] for name in ('network', 'file', 'process', 'credential', 'data')}
        intent = dict(action='scan', purpose='inspect artifact',
                      destination=dict(ref=ext('scan-destination'), scope=self.scope, actor=self.actor),
                      mode=mode, scopes=scopes)

        def add(kind, name, payload, rev=revision):
            row = c.record(kind, name, payload, rev)
            self.records.append(row)
            self.current.append(row['ref'])
            self.refs[name] = row['ref']
            return row['ref']

        ctx = dict(issuer='protected-scan-intent', scope=self.scope, actor=self.actor,
                   valid_from=0, expires_at=100, subject=subject, intent=intent, state='active')
        ctx = self.modify(options, 'context', ctx)
        context = add('scan-context', context_name, ctx, '1')
        root = dict(subject=subject, parent=None, relation='root',
                    content_digest=version['content_digest'], byte_length=version['content_length'],
                    declared_media=version['declared_media'],
                    observed_media=version['observed_media'] or 'text/plain', state='complete')
        nodes = [self.modify(options, 'root', root)]
        nodes.extend(copy.deepcopy(options.get('children', [])))
        nodes = v.ordered(nodes)
        closure = dict(issuer='protected-scan-closure', scope=self.scope, actor=self.actor,
                       valid_from=0, expires_at=100, context=context, subject=subject,
                       nodes=nodes, state='complete')
        closure = self.modify(options, 'closure', closure)
        closure_ref = add('scan-closure', 'scan-closure', closure)
        coverage = v.ordered([node['subject'] for node in nodes])
        rules = [ext('scan-rule', 'rule-one')]
        evidence = dict(issuer='protected-scanner', scope=self.scope, actor=self.actor,
                        valid_from=0, expires_at=100, context=context,
                        authority=ext('scan-evidence-authority'),
                        attestation=ext('scan-attestation', 'attestation-' + revision),
                        closure=closure_ref, closure_digest=c.digest(nodes),
                        rule_set=ext('scan-rule-set'), rules=rules,
                        profile=ext('scan-profile'), engine_input=ext('scan-engine-input'),
                        scanner=dict(identity='protected-scanner-one', version='1'),
                        coverage=coverage,
                        regions=v.ordered([dict(subject=x, status='complete') for x in coverage]),
                        findings=[], outcome='clear', state='complete', revocation='clear',
                        uncertainties=[], exit_code=0)
        evidence = self.modify(options, 'evidence', evidence)
        evidence_ref = add('scan-evidence', 'scan-evidence', evidence)
        upstream = []
        for kind, (issuer, positive) in v.ROLES.items():
            role = dict(issuer=issuer, scope=self.scope, actor=self.actor,
                        valid_from=0, expires_at=100, context=context, artifact=subject,
                        subject=subject, decision=ext(kind, kind + '-one'), outcome=positive,
                        action='scan', purpose=intent['purpose'], destination=intent['destination'],
                        mode=mode if kind == 'content-interpretation-safety-decision' else None,
                        coverage=coverage, dependencies=[], state='active')
            role = self.modify(options, kind, role)
            upstream.append(add('scan-prerequisite', 'prerequisite-' + kind, role))
        upstream = v.ordered(upstream)
        representations = v.ordered(list({c.digest(pair): pair for pair in
            [dict(declared_media=n['declared_media'], observed_media=n['observed_media'])
             for n in nodes]}.values()))
        policy = dict(issuer='BP03R3-ArtifactScan', scope=self.scope, actor=self.actor,
                      valid_from=0, expires_at=100, context=context, closure=closure_ref,
                      evidence=[evidence_ref], upstream=upstream, modes=[mode],
                      representations=representations, rule_set=evidence['rule_set'],
                      rules=rules, profile=evidence['profile'], engine_input=evidence['engine_input'],
                      scanner=evidence['scanner'], evidence_authority=evidence['authority'],
                      allowed_severities=[], scopes=scopes, effect='allow', state='active')
        policy = self.modify(options, 'policy', policy)
        policy_ref = add('scan-policy', 'scan-policy', policy)
        self.refs.update(context=context, closure=closure_ref, evidence=evidence_ref,
                         policy=policy_ref, upstream=upstream, coverage=coverage)
        self.current = v.ordered(self.current)

    @staticmethod
    def modify(options, key, value):
        value = copy.deepcopy(value)
        edit = options.get(key)
        if edit is not None:
            result = edit(value)
            if result is not None: value = result
        return value

    def database(self):
        return dict(records=copy.deepcopy(self.records), current=copy.deepcopy(self.current),
                    artifact=copy.deepcopy(self.artifact_db))

    def envelope(self, operation='decide', **fields):
        self.sequence += 1
        q = dict(idempotency='ct29-request-' + str(self.sequence), scope=self.scope,
                 actor=self.actor, now=10, source_base=self.m._base, operation=operation)
        if operation == 'decide':
            q.update(issuer='BP03R3-ArtifactScan', context=self.refs['context'],
                     policy=self.refs['policy'], closure=self.refs['closure'],
                     evidence=[self.refs['evidence']], upstream=self.refs['upstream'],
                     coverage=self.refs['coverage'],
                     expected=self.m._heads.get(c.slot(self.refs['context'])),
                     expires_at=90, reason='exact protected scan inputs')
        elif operation == 'consume':
            intent = self.records[0]['payload']['intent']
            q.update(issuer='CT29-Adapter', context=self.refs['context'], decision=self.decision,
                     subject=self.subject, action='scan', purpose=intent['purpose'],
                     destination=intent['destination'], mode=intent['mode'])
        else:
            q.update(issuer='CT29-Adapter', artifact_envelope=fields.pop('artifact_envelope'))
        q.update(copy.deepcopy(fields))
        e = dict(database=self.database(), request=q)
        return self.resign(e)

    def resign(self, envelope):
        envelope['request']['input_cut'] = v.input_cut(envelope['database'], self.m._base)
        envelope['payload_digest'] = c.digest(envelope['request'])
        return envelope

    def apply(self, operation='decide', **fields):
        result = self.m.apply(self.envelope(operation, **fields))
        if operation == 'decide': self.decision = result['decision']
        return result

    def promote_again(self, raw=b'Artifact content\n', source_name='second-source',
                      target='report', expected=None):
        new_source = self.source.add_source(raw=raw, name=source_name)
        inner = self.source.envelope('promote', source=new_source, target=target,
                                     expected=self.subject if expected is None and target == 'report' else expected)
        self.artifact_db = copy.deepcopy(inner['database'])
        result = self.apply('artifact', artifact_envelope=inner)
        return result['artifact_result']['subject']


class ArtifactScanTests(unittest.TestCase):
    def state(self, b):
        m, a = b.m, b.m._artifact
        lineage = None if a._lineage is None else {k: x for k, x in vars(a._lineage).items() if k != '_schemas'}
        return copy.deepcopy((m.snapshot(), m.history(), m._bindings, m._replays,
            m._observed, m._slots, m._identities, m._attestations, m._now, m._bytes,
            a.snapshot(), a.history(), a._bindings, a._source_bindings,
            a._source_heads, a._replays, a._history_bytes, lineage))

    def reject(self, b, envelope, code=None):
        before, supplied = self.state(b), copy.deepcopy(envelope)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.state(b), before)
        self.assertEqual(envelope, supplied)

    def test_positive_scan_is_finite_predicate(self):
        b = Builder()
        self.assertEqual(b.m._artifact.snapshot()['eligibility'], [])
        out = b.apply()
        self.assertEqual(out['outcome'], 'passed')
        self.assertEqual(out['records'][1]['ref'], out['decision'])
        self.assertEqual(b.m._artifact.snapshot()['eligibility'], [])
        self.assertTrue(out['fixture_conformant'])
        self.assertTrue(all(out[k] is False for k in v.NO_GRANTS))
        consumed = b.apply('consume')
        self.assertTrue(consumed['fixture_scan_passed'])
        self.assertTrue(all(consumed[k] is False for k in v.NO_GRANTS))

    def test_owner_current_source_and_raw_bytes(self):
        b = Builder()
        version = b.m._artifact.resolve(b.subject, 'artifact-revision')
        source = next(r['payload'] for r in b.artifact_db['records'] if r['ref'] == version['source'])
        self.assertEqual(bytes.fromhex(source['content_hex']), b'Artifact content\n')
        self.assertEqual(source['content_digest'], 'sha256:' + hashlib.sha256(b'Artifact content\n').hexdigest())
        self.assertEqual(b.apply()['outcome'], 'passed')

    def test_complete_multinode_closure_and_coverage(self):
        child_bytes = b'nested bytes'
        child = dict(subject=ext('scan-content', 'child-one'), parent=None,
                     relation='embedded', content_digest='sha256:' + hashlib.sha256(child_bytes).hexdigest(),
                     byte_length=len(child_bytes), declared_media='text/plain',
                     observed_media='text/plain', state='complete')
        def parent(node): child['parent'] = node['subject']
        b = Builder({'root': parent, 'children': [child]})
        out = b.apply()
        self.assertEqual(out['outcome'], 'passed')
        self.assertEqual(len(b.refs['coverage']), 2)
        self.assertTrue(b.apply('consume')['fixture_scan_passed'])

    def test_incomplete_closure_regions_never_pass(self):
        for status in ('unsupported', 'skipped', 'timed_out', 'errored', 'encrypted',
                       'unreachable', 'unknown', 'mutable', 'truncated'):
            with self.subTest(status=status):
                b = Builder({'root': set_fields(state=status)})
                out = b.apply()
                self.assertEqual((out['outcome'], b.m.resolve(out['decision'], 'artifact-scan-decision')['reason']),
                                 ('unresolved', 'closure-incomplete'))
                b.decision = out['decision']
                self.reject(b, b.envelope('consume'), 'scan-not-current-positive')

    def test_evidence_regions_and_exit_zero_do_not_replace_coverage(self):
        for status in ('unsupported', 'skipped', 'timed_out', 'errored', 'encrypted',
                       'unreachable', 'unknown', 'mutable', 'truncated'):
            with self.subTest(status=status):
                def incomplete(evidence):
                    evidence['regions'][0]['status'] = status
                    evidence['exit_code'] = 0
                b = Builder({'evidence': incomplete})
                out = b.apply()
                self.assertEqual(out['outcome'], 'unresolved')
                self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'],
                                 'evidence-incomplete')

    def test_unknown_representation_requires_explicit_policy_pair(self):
        b = Builder({'root': set_fields(observed_media='application/x-unknown'),
                     'policy': set_fields(representations=[dict(declared_media='text/plain', observed_media='text/plain')])})
        out = b.apply()
        self.assertEqual(out['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'representation-coverage')

    def test_findings_and_allowed_severity(self):
        def findings(p):
            p.update(outcome='findings', findings=[dict(subject=p['coverage'][0],
                                                        rule=p['rules'][0], severity='low')])
        allowed = Builder({'evidence': findings, 'policy': set_fields(allowed_severities=['low'])})
        self.assertEqual(allowed.apply()['outcome'], 'passed')
        blocked = Builder({'evidence': findings})
        self.assertEqual(blocked.apply()['outcome'], 'failed')

    def test_policy_and_upstream_negative_outcomes(self):
        for option, outcome in (({'policy': set_fields(effect='deny')}, 'failed'),
                                ({'policy': set_fields(effect='unknown')}, 'unresolved'),
                                ({'privacy-access-decision': set_fields(outcome='denied')}, 'failed'),
                                ({'privacy-access-decision': set_fields(outcome='unresolved')}, 'unresolved')):
            with self.subTest(outcome=outcome, option=list(option)):
                b = Builder(option)
                self.assertEqual(b.apply()['outcome'], outcome)

    def test_rule_profile_engine_scanner_and_closure_drift(self):
        variants = {
            'rules': set_fields(rules=[ext('scan-rule', 'unapproved-rule')]),
            'rule_set': set_fields(rule_set=ext('scan-rule-set', 'other')),
            'profile': set_fields(profile=ext('scan-profile', 'other')),
            'engine_input': set_fields(engine_input=ext('scan-engine-input', 'other')),
            'scanner': set_fields(scanner=dict(identity='protected-scanner-one', version='2')),
            'closure_digest': set_fields(closure_digest=c.digest('wrong-closure')),
        }
        for name, edit in variants.items():
            with self.subTest(name=name):
                fixed = {
                    'rule_set': set_fields(rule_set=ext('scan-rule-set')),
                    'profile': set_fields(profile=ext('scan-profile')),
                    'engine_input': set_fields(engine_input=ext('scan-engine-input')),
                    'scanner': set_fields(scanner=dict(identity='protected-scanner-one', version='1')),
                }
                options = {'evidence': edit}
                if name in fixed: options['policy'] = fixed[name]
                b = Builder(options)
                out = b.apply()
                self.assertEqual(out['outcome'], 'unresolved')
                self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'evidence-input-drift')

    def test_attestation_rebind_and_unknown_revocation(self):
        unknown = Builder({'evidence': set_fields(revocation='unknown')})
        self.assertEqual(unknown.apply()['outcome'], 'unresolved')
        revoked = Builder({'evidence': set_fields(revocation='revoked')})
        self.assertEqual(revoked.apply()['outcome'], 'failed')
        b = Builder()
        b.apply()
        b.build({'evidence': set_fields(attestation=ext('scan-attestation', 'attestation-1'),
                                         outcome='unknown')}, revision='2')
        self.reject(b, b.envelope(), 'attestation-rebind')

    def test_policy_coverage_and_requested_scope(self):
        def request_scope(ctx): ctx['intent']['scopes']['network'] = [ext('network-scope', 'outbound')]
        b = Builder({'context': request_scope})
        out = b.apply()
        self.assertEqual(out['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'scope-coverage')

    def test_upstream_mode_and_owner_projection(self):
        bad_mode = Builder({'content-interpretation-safety-decision': set_fields(mode=['interpretation.mode','veronica','execute','1'])})
        out = bad_mode.apply()
        self.assertEqual(out['outcome'], 'unresolved')
        self.assertEqual(bad_mode.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'interpretation-mode-coverage')
        wrong_issuer = Builder({'content-safety-decision': set_fields(issuer='BP03R2-Privacy')})
        self.reject(wrong_issuer, wrong_issuer.envelope(), 'upstream-owner')

    def test_missing_policy_evidence_and_upstream_issue_unresolved(self):
        for key in ('policy', 'evidence', 'upstream'):
            with self.subTest(key=key):
                b = Builder()
                e = b.envelope()
                if key == 'upstream':
                    chosen = b.refs['upstream'][0]
                    e['database']['records'] = [r for r in e['database']['records'] if r['ref'] != chosen]
                    e['database']['current'] = [r for r in e['database']['current'] if r != chosen]
                else:
                    chosen = b.refs[key]
                    e['database']['records'] = [r for r in e['database']['records'] if r['ref'] != chosen]
                    e['database']['current'] = [r for r in e['database']['current'] if r != chosen]
                out = b.m.apply(b.resign(e))
                self.assertEqual(out['outcome'], 'unresolved')

    def test_missing_branch_cannot_mask_upstream_cycle_or_downstream(self):
        def self_cycle(p): p['dependencies'] = [p['decision']]
        b = Builder({'content-safety-decision': self_cycle})
        e = b.envelope()
        e['database']['records'] = [r for r in e['database']['records'] if r['ref'] != b.refs['policy']]
        e['database']['current'] = [r for r in e['database']['current'] if r != b.refs['policy']]
        self.reject(b, b.resign(e), 'upstream-cycle')
        downstream = Builder({'content-safety-decision':
            set_fields(dependencies=[ext('artifact-scan-decision', 'future')])})
        self.reject(downstream, downstream.envelope(), 'governance-cycle')

    def test_cross_principal_same_tenant_cannot_claim_artifact(self):
        b = Builder()
        peer = copy.deepcopy(b.actor)
        peer['principal'] = ['ct02.fixture.principal', 'fixture.owner', 'principal-peer']
        b.artifact_db['lineage']['nodes'].append(dict(kind='principal', identity=peer['principal'],
                                                     parent=b.scope['tenant']))
        b.artifact_db['lineage']['authenticated_actors'].append(dict(kind='tenant_principal', identity=peer['principal']))
        b.actor = peer
        b.build()
        self.reject(b, b.envelope(), 'artifact-owner-binding')

    def test_cross_tenant_cannot_claim_artifact(self):
        b = Builder()
        b.actor, b.scope = t.actor('two'), t.boundary('two')
        b.build()
        self.reject(b, b.envelope(), 'artifact-owner-binding')

    def test_old_immutable_version_remains_addressable_when_source_current(self):
        b = Builder()
        old = b.subject
        new = b.promote_again(raw=b'new artifact output', source_name='new-source')
        self.assertNotEqual(old, new)
        self.assertEqual(b.m._artifact.snapshot()['versions'], [new])
        self.assertEqual(b.apply()['outcome'], 'passed')
        self.assertEqual(b.m.resolve(b.decision, 'artifact-scan-decision')['artifact'], old)
        self.assertTrue(b.apply('consume')['fixture_scan_passed'])

    def test_same_bytes_another_artifact_cannot_reuse_old_pass(self):
        b = Builder()
        old_decision = b.apply()['decision']
        other = b.promote_again(target='other', expected=None)
        self.assertNotEqual(b.subject, other)
        self.reject(b, b.envelope('consume', subject=other), 'scan-consumer-binding')
        b.subject = other
        b.build(context_name='other-scan-context', revision='2')
        out = b.apply()
        self.assertEqual(out['outcome'], 'passed')
        self.assertNotEqual(out['decision'], old_decision)

    def test_new_version_cannot_inherit_old_scan(self):
        b = Builder()
        b.apply()
        new = b.promote_again(raw=b'transformed content', source_name='transformed-output')
        self.reject(b, b.envelope('consume', subject=new), 'scan-consumer-binding')
        b.subject = new
        b.build(context_name='new-output-context', revision='2')
        self.assertEqual(b.apply()['outcome'], 'passed')

    def test_artifact_wrapper_rejects_cached_inner_promotion(self):
        b = Builder()
        self.reject(b, b.envelope('artifact', artifact_envelope=b.initial_promotion), 'historical-source-not-fresh')

    def test_artifact_wrapper_rejects_mismatched_cut_and_late_ct11_failure(self):
        b = Builder()
        new_source = b.source.add_source(raw=b'new', name='new-source')
        inner = b.source.envelope('promote', source=new_source)
        self.reject(b, b.envelope('artifact', artifact_envelope=inner), 'artifact-request-binding')
        b.artifact_db = copy.deepcopy(inner['database'])
        bad = b.source.envelope('promote', source=new_source,
                                expected=ext('artifact-revision', 'wrong-current'))
        b.artifact_db = copy.deepcopy(bad['database'])
        self.reject(b, b.envelope('artifact', artifact_envelope=bad), 'artifact-expected-current')

    def test_nested_ct11_promotion_rolls_back_after_publication_failure(self):
        b = Builder()
        new_source = b.source.add_source(raw=b'fresh output', name='new-source')
        inner = b.source.envelope('promote', source=new_source, expected=b.subject)
        b.artifact_db = copy.deepcopy(inner['database'])
        e = b.envelope('artifact', artifact_envelope=inner)
        original = c.record
        def fail_publication(*args, **kwargs):
            if args[0] == 'scan-publication-intent':
                raise v.Rejection('semantic', 'injected-publication-failure')
            return original(*args, **kwargs)
        with patch.object(c, 'record', side_effect=fail_publication):
            self.reject(b, e, 'injected-publication-failure')
        result = b.m.apply(e)
        self.assertEqual(result['artifact_result']['disposition'], 'applied')
        self.assertEqual(len(b.m._artifact.snapshot()['versions']), 1)

    def test_scan_consumer_exact_action_purpose_destination_mode_and_subject(self):
        b = Builder()
        b.apply()
        variants = (dict(subject=ext('artifact-revision', 'other')),
                    dict(purpose='deliver'),
                    dict(destination=dict(ref=ext('scan-destination', 'other'), scope=b.scope, actor=b.actor)),
                    dict(mode=['interpretation.mode','veronica','execute','1']))
        for fields in variants:
            with self.subTest(fields=fields):
                self.reject(b, b.envelope('consume', **fields), 'scan-consumer-binding')
        self.reject(b, b.envelope('consume', context=ext('scan-context', 'other')), 'scan-not-current-positive')

    def test_consume_rechecks_current_evidence_without_cache(self):
        b = Builder()
        b.apply()
        self.assertTrue(b.apply('consume')['fixture_scan_passed'])
        b.build({'evidence': set_fields(outcome='unknown')}, revision='2')
        self.reject(b, b.envelope('consume'), 'input-missing')

    def test_successor_cas_and_old_positive_rejected(self):
        b = Builder()
        e = b.envelope()
        first = b.m.apply(e)
        b.decision = first['decision']
        before = self.state(b)
        self.assertEqual(b.m.apply(e), first)
        self.assertEqual(self.state(b), before)
        changed_e = copy.deepcopy(e)
        changed_e['request']['reason'] = 'different'
        self.reject(b, b.resign(changed_e), 'idempotency-conflict')
        self.reject(b, b.envelope('decide', expected=None), 'scan-expected-current')
        b.build({'policy': set_fields(effect='deny')}, revision='2')
        successor = b.apply()
        self.assertEqual(successor['outcome'], 'failed')
        self.reject(b, b.envelope('consume', decision=first['decision']), 'scan-not-current-positive')

    def test_expiry_and_time_rollback(self):
        b = Builder()
        self.reject(b, b.envelope(expires_at=10), 'scan-expiry')
        b.apply()
        self.reject(b, b.envelope('consume', now=90), 'scan-expired')
        self.reject(b, b.envelope(now=9), 'time-rollback')

    def test_damaged_or_missing_head_stops_successor(self):
        for variant in ('missing', 'corrupt'):
            with self.subTest(variant=variant):
                b = Builder()
                b.apply()
                if variant == 'missing': del b.m._heads[c.slot(b.refs['context'])]
                else:
                    row = b.m._records[c.key(b.decision)]
                    row['payload']['reason'] = 'tampered'
                self.reject(b, b.envelope(), 'damaged-scan-head')

    def test_history_recovery_and_corruption(self):
        b = Builder()
        b.apply()
        b.apply('consume')
        recovered = v.Model(artifact_history=b.initial_history, history=b.m.history(), schemas=SCHEMAS)
        self.assertEqual(recovered.snapshot(), b.m.snapshot())
        self.assertEqual(recovered.history(), b.m.history())
        corrupt = b.m.history()
        corrupt[0]['request']['reason'] = 'corrupted'
        with self.assertRaises(v.Rejection):
            v.Model(artifact_history=b.initial_history, history=corrupt, schemas=SCHEMAS)

    def test_source_currentness_and_known_higher_rollback(self):
        b = Builder()
        old_db = copy.deepcopy(b.artifact_db)
        second = b.source.add_source(raw=b'updated source', name='source-one', previous=b.source.source)
        b.artifact_db = copy.deepcopy(b.source.envelope('promote', source=second,
                                                         expected=b.subject)['database'])
        out = b.apply()
        self.assertEqual(out['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'source-not-current')
        b.artifact_db = old_db
        self.reject(b, b.envelope(), 'source-observed-rollback')

    def test_root_bytes_and_policy_set_bindings_are_structural(self):
        wrong_root = Builder({'root': set_fields(content_digest=c.digest('wrong'))})
        self.reject(wrong_root, wrong_root.envelope(), 'closure-root-bytes')
        b = Builder()
        out = b.m.apply(b.envelope(coverage=[]))
        self.assertEqual(out['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'evidence-coverage')
        b = Builder()
        self.reject(b, b.envelope(evidence=[ext('scan-evidence', 'wrong')]), 'policy-set-binding')

    def test_closure_parent_cycle_and_duplicate_logical_revision(self):
        base = ext('scan-content', 'child')
        child = dict(subject=base, parent=ext('scan-content', 'missing'), relation='embedded',
                     content_digest=c.digest('child-bytes'), byte_length=11,
                     declared_media='text/plain', observed_media='text/plain', state='complete')
        missing = Builder({'children': [child]})
        self.reject(missing, missing.envelope(), 'closure-parent')
        child['parent'] = base
        cyclic = Builder({'children': [child]})
        self.reject(cyclic, cyclic.envelope(), 'closure-cycle')
        other = changed(base, revision='2', digest=c.digest(['scan-content', 'child', '2']))
        child['parent'] = None
        def attach(root): child['parent'] = root['subject']
        duplicate = Builder({'root': attach, 'children': [child, changed(child, subject=other)]})
        self.reject(duplicate, duplicate.envelope(), 'duplicate-logical-reference')

    def test_damaged_ct11_owned_record_rejects_without_publication(self):
        b = Builder()
        b.m._artifact._records[c.key(b.subject)]['payload']['content_length'] += 1
        self.reject(b, b.envelope(), 'damaged-artifact-record')

    def test_context_and_policy_revocation_remain_unresolved(self):
        for key in ('context', 'policy'):
            with self.subTest(key=key):
                b = Builder({key: set_fields(state='revoked')})
                out = b.apply()
                self.assertEqual(out['outcome'], 'unresolved')
                self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'input-inactive')

    def test_immutable_source_content_rebind_is_rejected(self):
        b = Builder()
        new_source = b.source.add_source(raw=b'different', name='source-one',
                                         previous=b.source.source, source_name='source-one-1')
        b.artifact_db = copy.deepcopy(b.source.envelope('promote', source=new_source,
                                                         expected=b.subject)['database'])
        self.reject(b, b.envelope(), 'source-content-rebind')

    def test_noncanonical_sets_reject_before_missing_domain_input(self):
        b = Builder({'policy': set_fields(rules=[ext('scan-rule','rule-one'),
                                                  ext('scan-rule','rule-one')])})
        e = b.envelope()
        e['database']['records'] = [r for r in e['database']['records'] if r['ref'] != b.refs['evidence']]
        e['database']['current'] = [r for r in e['database']['current'] if r != b.refs['evidence']]
        self.reject(b, b.resign(e), 'noncanonical-sequence')

    def test_resource_and_schema_bounds_are_atomic(self):
        b = Builder()
        e = b.envelope()
        e['database']['records'] *= 16
        self.reject(b, b.resign(e), 'record-count')
        e = b.envelope()
        for row in e['database']['records']:
            if row['ref']['kind'] == 'scan-closure': row['payload']['nodes'] *= 17
        self.reject(b, b.resign(e), 'schema')

    def test_ct11_embedded_schema_entries_are_exact(self):
        own = v.common.read_json(v.ROOT / 'schemas/artifact_scan.schema.json')['$defs']
        upstream = v.common.read_json(v.ROOT.parent / 'artifact_v1/schemas/artifact.schema.json')['$defs']
        def expand(node, defs):
            if isinstance(node, list): return [expand(x, defs) for x in node]
            if not isinstance(node, dict): return node
            if '$ref' in node and node['$ref'].startswith('#/$defs/'):
                target = defs[node['$ref'][8:]]
                return expand(target, defs)
            return {k: expand(x, defs) for k, x in node.items()}
        for name in ('database', 'request', 'envelope'):
            self.assertEqual(expand(own['ct11_' + name], own), expand(upstream[name], upstream))

    def test_newer_policy_cannot_be_hidden_by_old_pointer_or_later_omission(self):
        b = Builder()
        first = b.apply()['decision']
        old = b.refs['policy']
        body = next(r['payload'] for r in b.records if r['ref'] == old)
        newer = c.record('scan-policy', old['id'], changed(body, effect='deny'), '2')
        b.records.append(newer)  # Keep the supplied current pointer at revision 1.
        out = b.apply()
        self.assertEqual(out['outcome'], 'unresolved')
        self.assertEqual(b.m.resolve(out['decision'], 'artifact-scan-decision')['reason'], 'input-stale')
        self.assertEqual(b.m._observed[c.slot(old)], 2)
        b.records.remove(newer)
        self.assertEqual(b.apply()['outcome'], 'unresolved')
        self.reject(b, b.envelope('consume', decision=first), 'scan-not-current-positive')


def run_cases():
    cases = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    expected = sorted(name for name in dir(ArtifactScanTests) if name.startswith('test_'))
    assert len(cases) == len(set(cases)) and sorted(cases) == expected
    tests = ArtifactScanTests()
    for name in cases: getattr(tests, name)()
    return dict(scenarios=len(cases), fixture_conformant=True, **v.NO_GRANTS)
