"""One real CT71 pair through CT72 qualification and independent approval.

One frozen Kernel backs two actual Module Gates, formal admissions and lifecycle
chains. Protected issuer, source, authorization and deployment requirements
remain explicit fixture premises; this module does not issue a platform Gate.
"""
import copy
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import patch

import validate_production_activation as v


ROOT = v.ROOT
set_fixture = v.integration.load_fixture()
kernel_fixture = set_fixture.upstream.kernel_fixture
gate_fixture = kernel_fixture.gate_fixture
environment_fixture = gate_fixture.up50
EvidenceBuilder = kernel_fixture.EvidenceBuilder
_previous_evaluation = sys.modules.get('validate_evaluation')
try:
    sys.modules['validate_evaluation'] = v.ev
    evaluation_fixture = v.launcher.load_checked(
        '_ct72_evaluation_fixture',
        ROOT.parent / 'evaluation_v1/tests/test_evaluation_contract.py',
        'e6144b2e03983de5d75baabcb020eaec66e1f46a9115d9e24c6580aa08fe1244')
finally:
    if _previous_evaluation is None:sys.modules.pop('validate_evaluation',None)
    else:sys.modules['validate_evaluation']=_previous_evaluation
assert evaluation_fixture.v is v.ev

_SHARED_CHAIN = None
_FAILED_CHAIN = None


def ref(kind, name='one', owner='fixture.owner', revision='1'):
    return gate_fixture.ref(kind, name, owner=owner, revision=revision)


def owned(reference, owner, kind=None):
    """Retain all five fields when a CT48 fixture expects an owned source."""
    return dict(kind=kind or reference['kind'], owner=owner,
                id=reference['id'], revision=reference['revision'],
                digest=reference['digest'])


@contextmanager
def _exact_identity(formal, *, evaluation=False):
    scope = copy.deepcopy(formal.formal.config['scope'])
    lineage = copy.deepcopy(formal.formal.config['lineage'])

    def exact_scope(name='p1'):
        if name != 'p1':
            raise AssertionError('CT72 finite fixture has one exact Principal')
        return copy.deepcopy(scope)

    with ExitStack() as stack:
        for source in (environment_fixture, kernel_fixture.policy_fixture.ct50):
            stack.enter_context(patch.object(source, 'scope', exact_scope))
            stack.enter_context(patch.object(source, 'lineage_fixture',
                                             lambda value=lineage: copy.deepcopy(value)))
        if evaluation:
            stack.enter_context(patch.object(evaluation_fixture, 'scope', exact_scope))
            stack.enter_context(patch.object(evaluation_fixture, 'lineage_fixture',
                                             lambda value=lineage: copy.deepcopy(value)))
        yield


def fast_schema_preflight():
    """Check the native-to-private ref shape before the costly real chain.

    These synthetic records establish only schema compatibility. The current
    CT71 issuer, set and Module proofs are checked later against live owners.
    """
    members = [dict(activation=dict(ref=v.u.c.record(
                      'formal-activation', 'ct72-preflight-member-'+str(i), {})['ref']),
                    admission=ref('formal-module-admission', 'ct72-preflight-'+str(i)))
               for i in (1, 2)]
    body = dict(issuer=v.u.f.OWNER, purpose='formal', members=members)
    native = v.u.c.record('formal-activation-set', 'ct72-preflight-set', body)['ref']
    assert set(native) == {'kind', 'id', 'revision', 'digest'}
    projected_record = v.set_projection(native, body)
    projected = v._activation_from_row(native, body)
    assert projected['ref'] == projected_record['ref']
    assert projected_record['payload']['original_ref'] == native
    assert projected_record['payload']['original_issuer'] == v.u.f.OWNER
    assert projected_record['payload']['original_set'] == body
    assert projected['ref']['owner'] == v.PROJECTION_OWNER

    def rejects_native(operation, code):
        try:
            operation()
        except (v.Rejection, v.e.Rejection, v.g.Rejection, v.s.Rejection) as error:
            assert error.code == code, str(error)
            return
        raise AssertionError('native four-field CT71 ref crossed a typed schema')

    environment = environment_fixture.Builder(
        name='ct72-preflight-environment', usage='deployment')
    facts = copy.deepcopy(environment.document['content']['facts'])
    facts['activation']['references'] = [copy.deepcopy(native)]
    rejects_native(lambda: environment.environment(facts=facts), 'schema')
    facts['activation']['references'] = [copy.deepcopy(projected['ref'])]
    environment.environment(facts=facts)

    with gate_fixture.up49.Builder() as package:
        content = copy.deepcopy(package.documents['DeploymentRevision']['content'])
        content['formal_activation'] = copy.deepcopy(projected)
        deployment = v.s.make_subject('DeploymentRevision',
                                      'ct72-preflight-deployment', content,
                                      schemas=package.schemas)
        bad_content = copy.deepcopy(content)
        bad_content['formal_activation']['ref'] = native
        rejects_native(lambda: v.s.make_subject('DeploymentRevision',
                       'ct72-preflight-deployment', bad_content,
                       schemas=package.schemas), 'schema')
        modules = [package.references['ModulePackageRevision'],
                   package.add_extra('ModulePackageRevision',
                                     'ct72-preflight-second-module',
                                     copy.deepcopy(package.documents['ModulePackageRevision']['content']))]
        mapping = v.g.mapping_projection('gate-module-map',
            'BP02 Formal Admission Authority', 'ct72-preflight-map',
            dict(state='known', activation_set=projected['ref'],
                 members=v.ordered([dict(activation=v.member_projection(native, member)['ref'],
                               module=module,
                               admission=v.admission_projection(native, member, module))
                          for member, module in zip(members, modules)])))
        v.g.Schemas().check(mapping, 'modules')
        v.qualification_member_mapping(mapping, native, body, modules)
        dep_ref=v.s.subject_ref(deployment)
        predecessors,known=v.g.expected_predecessors('DeploymentQualificationGate',dep_ref,
            {v.key(dep_ref):deployment},dict(extension=None,modules=mapping,evaluation=None,compatibility=None),v.g.Schemas())
        assert known and [x['subject'] for x in predecessors]==[x['module'] for x in mapping['members']]
        assert len(predecessors)==2
        bad_mapping = copy.deepcopy(mapping)
        bad_mapping['activation_set'] = native
        rejects_native(lambda: v.g.Schemas().check(bad_mapping, 'modules'), 'schema')
        declaration = dict(deployment=v.s.subject_ref(deployment),
                           **{name: content[name] for name in
                              ('kernel', 'application', 'environment', 'scope')},
                           activation_set=projected['ref'],
                           members=projected['members'], state='required',
                           valid_from=0, expires_at=1000)
        v.formal_projection('ct72-preflight-declaration', declaration)
        declaration['activation_set'] = native
        rejects_native(lambda: v.formal_projection(
            'ct72-preflight-declaration', declaration), 'schema-formal_payload')


class Chain:
    """Current two-member set and physical post-freeze Gate/Evaluation chain."""

    def __init__(self):
        began = time.monotonic()
        def stage(label):
            print('ct72 chain ' + label + ' %.1fs' %
                  (time.monotonic() - began), file=sys.stderr, flush=True)
        checks = v.launcher.REPO / 'plans/contract_foundation/.checks'
        checks.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='ct72-chain-', dir=checks)
        self.root = Path(self.temp.name)
        self._closed = False
        try:
            fast_schema_preflight()
            stage('typed schema preflight passed')
            self.pair = set_fixture.shared().pair
            self.lifecycle = self.pair.leaf
            self.formal = self.pair.leaf.formal
            stage('CT71 actual pair ready')
            self.set_harness = set_fixture.Harness(self.pair)
            _, _, issued = self.set_harness.enact('assemble')
            assert issued['fixture_current']
            self.set_model = self.set_harness.model
            self.set_ref = self.set_model.status()['issued_set']
            assert self.set_ref is not None
            self.members = copy.deepcopy(self.set_model.resolve(self.set_ref)['members'])
            assert len(self.members) == 2
            actual = (self.pair.leaf.formal, self.pair.root.formal)
            by_package = {row.native_package['ref']['digest']: row for row in actual}
            assert len(by_package) == 2
            self.module_rows = []
            for member in self.members:
                formal = by_package[member['package']['digest']]
                assert member['package'] == formal.native_package['ref']
                self.module_rows.append((member, formal))
            assert len({row.module_ref['digest'] for _, row in self.module_rows}) == 2
            context=self.pair.group
            for _,formal in self.module_rows:
                assert formal.module_adapter.group is context
                assert formal.module_sources is context.sources
                assert formal.module_evidence.policy.model is context.policy
            stage('CT71 two-member set issued')
            self.package = self.formal.chain.package
            self.now = self.pair.now
            self.evidence = {}
            self.gates = {}
            self._packages = {}
            self._sources = {}
            self._rows = {}
            self._freeze()
            self._environment_and_deployment()
            stage('deployment ready')
            self._issue_gate('DeploymentQualificationGate')
            stage('Module and deployment qualification ready')
            self._evaluation()
            stage('Evaluation decision ready')
            self._issue_gate('EvaluationGate')
            stage('Evaluation Gate ready')
            self._issue_gate('ProductionReadinessGate')
            stage('Production readiness ready')
            self.readiness = self.gates['ProductionReadinessGate']
            self.readiness_adapter = self.readiness['adapter']
            self.readiness_receipt = self.readiness['receipt']
            self.readiness_sources = self.readiness['sources']
            self.readiness_live = self.readiness['live']
            assert self.readiness['result']['payload']['outcome'] == 'passed'
            self.projection_template = dict(
                gate=v.gate_projection(self.readiness_adapter,
                    self.readiness_receipt, self.now,
                    self.readiness_sources, **self.readiness_live),
                freeze=v.freeze_projection(self.freeze_builder.model,
                    self.freeze_receipt, self.now, **self.freeze_live),
                evaluation=v.evaluation_projection(
                    self.evaluation_builder.model, self.evaluation_receipt,
                    self.now, self.evaluation_subject))
            # Only command bytes and protected inspection rows are reusable.
            # Each approval boundary below still invokes the current CT71 reader.
            self.set_envelope_template = self.set_harness.envelope('consume')
            stage('detached command and projection templates ready')
        except BaseException:
            self.close()
            raise

    def _freeze(self):
        self.freeze_builder = self.formal.freeze_fixture
        self.freeze_decision = copy.deepcopy(self.formal.freeze_ref)
        self.freeze_receipt = copy.deepcopy(self.formal.freeze_receipt)
        self.freeze_live = dict(adapter=self.formal.chain.adapter,
                                gate_receipt=self.formal.chain.receipt,
                                sources=self.formal.chain.sources,
                                live=self.formal.chain.live)
        checked = self.freeze_builder.model.consume(self.freeze_receipt, self.now,
                                                    **self.freeze_live)
        assert checked['status'] == 'frozen'
        set_payload = self.set_model.resolve(self.set_ref)
        alias = v.u.l.a.alias
        assert set_payload['freeze'] == alias('kernel-freeze-decision', self.freeze_decision)
        assert set_payload['kernel'] == alias('kernel-baseline', self.formal.kernel_ref)
        assert set_payload['contract'] == alias(
            'contract-interface', self.package.references['ContractRevision'])

    def _environment_and_deployment(self):
        activation = v.activation_projection(self.set_model)
        original = v.set_projection(self.set_ref, self.set_model.resolve(self.set_ref))
        assert activation['ref'] == original['ref'] and len(activation['members']) == 2
        assert original['payload']['original_ref'] == self.set_ref
        assert original['payload']['original_issuer'] == v.u.f.OWNER
        self.formal_activation = copy.deepcopy(activation)
        with _exact_identity(self.formal):
            env = environment_fixture.Builder(name='ct72-deployment-environment',
                                              usage='deployment')
        env.config['purpose'] = copy.deepcopy(self.formal.chain.gate_builder.config['purpose'])
        env.model = v.e.Model(env.config)
        facts = copy.deepcopy(env.document['content']['facts'])
        facts['activation']['references'] = [copy.deepcopy(activation['ref'])]
        env.document = env.environment(facts=facts)
        created = env.create()
        assert created['applied'] and created['status'] == 'current'
        inspected = env.inspect(now=self.now)
        self.environment = env
        self.environment_model = env.model
        self.environment_assessment = inspected['assessment']
        self.environment_ref = v.g.e.environment_ref(env.document)
        assert env.model.assessment(self.environment_assessment,
                                    self.environment_ref, self.now, [])

        content = copy.deepcopy(self.package.documents['DeploymentRevision']['content'])
        content['kernel'] = copy.deepcopy(self.formal.kernel_ref)
        content['freeze'] = copy.deepcopy(self.freeze_decision)
        content['application'] = copy.deepcopy(self.package.references['ApplicationBaselineRevision'])
        content['environment'] = copy.deepcopy(self.environment_ref)
        content['formal_activation'] = copy.deepcopy(activation)
        self.deployment = self.package.add('DeploymentRevision', content)
        self.deployment_doc = copy.deepcopy(self.package.documents['DeploymentRevision'])
        assert self.deployment_doc['content']['formal_activation'] == activation

    def _slice(self, gate, subject):
        clone = copy.copy(self.package)
        clone.path = self.root / ('gate-subject-' + gate)
        clone.path.mkdir()
        clone.materialize_reference(subject)
        self._packages[gate] = clone
        return clone

    def _module_predecessor(self, formal):
        model = formal.module_adapter.model
        assessed = model.snapshot()['_assessment']
        return dict(assessment=copy.deepcopy(formal.module_evidence.data),
                    applicability=model.resolve(assessed),
                    result=copy.deepcopy(formal.module_gate_result))

    def _mapping(self, gate):
        mapping = dict(extension=None, modules=None, evaluation=None,
                       compatibility=None)
        if gate == 'DeploymentQualificationGate':
            entries = []
            for member, formal in self.module_rows:
                entries.append(dict(
                    activation=v.member_projection(self.set_ref, member)['ref'],
                    admission=v.admission_projection(self.set_ref, member,
                                                     formal.module_ref),
                    module=formal.module_ref))
            mapping['modules'] = v.g.mapping_projection(
                'gate-module-map', 'BP02 Formal Admission Authority',
                'ct72-exact-current-members',
                dict(state='known', activation_set=self.formal_activation['ref'],
                     members=v.ordered(entries)))
            assert v.ordered([row['activation'] for row in entries]) == \
                self.formal_activation['members']
            v.qualification_member_mapping(mapping['modules'], self.set_ref,
                                           self.set_model.resolve(self.set_ref),
                                           [formal.module_ref for _, formal in self.module_rows])
            self.module_mapping = copy.deepcopy(mapping['modules'])
        elif gate == 'ProductionReadinessGate':
            mapping['evaluation'] = v.g.mapping_projection(
                'gate-evaluation-map', 'BP05 Evaluation Authority',
                'ct72-current-evaluation',
                dict(deployment=self.deployment,
                     subject=copy.deepcopy(self.evaluation_subject),
                     decision=owned(self.evaluation_builder.model._decision,
                                    'BP05 Evaluation Authority'),
                     status='satisfied'))
        return mapping

    def _predecessors(self, gate):
        if gate == 'DeploymentQualificationGate':
            by_subject={v.key(formal.module_ref):formal for _,formal in self.module_rows}
            return [self._module_predecessor(by_subject[v.key(row['module'])])
                    for row in self.module_mapping['members']]
        if gate == 'EvaluationGate':
            return [copy.deepcopy(self._rows['DeploymentQualificationGate'])]
        if gate == 'ProductionReadinessGate':
            return [copy.deepcopy(self._rows[name]) for name in
                    ('DeploymentQualificationGate', 'EvaluationGate')]
        return []

    def _issue_gate(self, gate):
        subject = (self.package.references['EvaluationSubjectRevision']
                   if gate == 'EvaluationGate' else self.deployment)
        physical = self._slice(gate, subject)
        root = self.root / ('gate-evidence-' + gate)
        root.mkdir()
        with _exact_identity(self.formal):
            evidence = EvidenceBuilder(physical, root, gate)
        cfg=evidence.gate.config
        cfg['owner_id']='ct72-gate:'+v.g.digest([gate,evidence.data['subject'],
            cfg['actor'],cfg['scope'],cfg['purpose'],cfg['inputs']])[7:]
        self.evidence[gate] = evidence
        mapping = self._mapping(gate)
        data = evidence.data
        data['mapping'] = mapping
        data['applicability'] = v.g.applicability(
            data['definition'], data['subject'],
            v.g.documents(data['documents'], data['subject'], evidence.gate.schemas),
            mapping, self.now, True, evidence.gate.schemas)
        data['predecessors'] = self._predecessors(gate)
        assert data['applicability']['payload']['status'] == 'required'
        evidence.ready(now=self.now)
        adapter = evidence.adapter()
        assert adapter.model.config['owner']==v.g.definition(data['definition'],evidence.gate.schemas)['result_authority']
        sources = {evidence.manifest['ref']['digest']: evidence.source()}
        if gate == 'DeploymentQualificationGate':
            for _, formal in self.module_rows:
                for label, source in formal.module_sources.items():
                    assert label not in sources or sources[label] == source
                    sources[label] = source
        else:
            for predecessor in v.g.CATALOG[gate][1]:
                sources.update(self._sources[predecessor])
        # Each original Gate has its own subject package and restricted-test
        # environment. The root package already contains the leaf physical
        # dependency closure; neither is inserted into DeploymentRevision.
        paths = {formal.module_ref['digest']: str(formal.module_package.path)
                 for _, formal in self.module_rows}
        assert len(paths) == 2
        tests = tuple((formal.environment.model, formal.environment_receipt)
                      for _, formal in self.module_rows)
        assert len({formal.environment_ref['digest']
                    for _, formal in self.module_rows}) == 2
        if gate == 'ProductionReadinessGate':
            paths[self.package.references['EvaluationSubjectRevision']['digest']] = str(
                self._packages['EvaluationGate'].path)
        live = dict(package=str(physical.path), environment=self.environment_model,
                    environment_assessment=self.environment_assessment,
                    test_environments=tests, predecessor_packages=paths)
        issued = adapter.apply(evidence.gate.envelope(data=data, now=self.now),
                               sources, **live)
        assert issued['applied'] and issued['status'] == 'passed'
        checked = adapter.apply(evidence.gate.envelope('inspect', now=self.now),
                                sources, **live)
        assert checked['status'] == 'passed' and checked['receipt'] is not None
        assert adapter.consume(checked['receipt'], self.now, sources,
                               **live)['status'] == 'passed'
        row = dict(assessment=copy.deepcopy(data),
                   applicability=evidence.gate.model.resolve(issued['applicability']),
                   result=evidence.gate.model.resolve(issued['result']))
        self._rows[gate] = row
        self._sources[gate] = sources
        self.gates[gate] = dict(builder=evidence, adapter=adapter,
                                receipt=checked['receipt'], sources=sources,
                                live=live, result=row['result'])
        heads=[entry['adapter'].model._head for entry in self.gates.values()]
        assert len({(head['kind'],head['owner'],head['id']) for head in heads})==len(heads)

    def _evaluation(self):
        with _exact_identity(self.formal, evaluation=True):
            builder = evaluation_fixture.Builder()
        payload = copy.deepcopy(builder.profile['payload'])
        bindings = payload['bindings']
        current = self.deployment_doc['content']
        for name, source, kind in (
            ('deployment', self.deployment, 'deployment-revision'),
            ('kernel', current['kernel'], 'kernel-baseline'),
            ('freeze', current['freeze'], 'kernel-freeze-decision'),
            ('contract', self.package.references['ContractRevision'], 'contract-revision'),
            ('application', current['application'], 'application-baseline'),
            ('qualification', self.gates['DeploymentQualificationGate']['result']['ref'],
             'deployment-qualification-result'),
            ('activation', current['formal_activation']['ref'], 'formal-activation-set'),
            ('environment', current['environment'], 'environment-revision'),
            ('workload', current['workload'], 'target-workload')):
            bindings[name] = v.ownerless(source, kind)
        evaluation = copy.deepcopy(self.package.documents['EvaluationSubjectRevision']['content'])
        for name in ('dataset', 'fixture', 'evaluator', 'model', 'prompt'):
            bindings[name] = v.ownerless(evaluation[name])
        builder.profile = v.ev.c.record('evaluation-profile',
                                        builder.config['owner_id'], payload)
        evaluation['deployment'] = self.deployment
        evaluation['environment'] = copy.deepcopy(self.environment_ref)
        evaluation['formal_activation'] = copy.deepcopy(current['formal_activation'])
        evaluation['profile'] = owned(builder.profile['ref'],
                                      'BP05 Evaluation Authority')
        evaluation['execution_coverage'] = v.s.ordered([
            owned(row['execution'], 'BP05 Evaluation Authority')
            for row in payload['schedule']])
        self.evaluation_ref = self.package.add('EvaluationSubjectRevision', evaluation)
        self.evaluation_subject = copy.deepcopy(self.package.documents['EvaluationSubjectRevision'])
        self.evaluation_builder = builder
        assert builder.decision(builder.apply('publish', now=self.now))['published']
        for index, scheduled in enumerate(payload['schedule']):
            start = dict(profile=builder.model._profile,
                         execution=scheduled['execution'],
                         scheduled=scheduled['execution'], retry_of=None,
                         reason=None)
            assert builder.decision(builder.apply('start', data=start,
                                                  now=self.now))['started']
            builder.apply('finish', data=dict(report=builder.report_row(index)),
                          now=self.now)
        assessed = builder.apply('evaluate', now=self.now)
        assert builder.decision(assessed)['outcome'] == 'satisfied'
        consumed = builder.apply('consume', now=self.now)
        assert builder.decision(consumed)['decision_current']
        assert builder.decision(consumed)['conditional_satisfaction']
        self.evaluation_receipt = consumed['current']
        self.evaluation_consumption = consumed

    def close(self):
        if not self._closed:
            self._closed = True
            self.temp.cleanup()


def shared_chain():
    """Construct the expensive real chain once in an isolated test process."""
    global _SHARED_CHAIN, _FAILED_CHAIN
    if _FAILED_CHAIN is not None:
        raise RuntimeError('CT72 shared construction already failed; no automatic rebuild') from _FAILED_CHAIN
    if _SHARED_CHAIN is None:
        import atexit
        try:
            _SHARED_CHAIN = Chain()
        except BaseException as error:
            _FAILED_CHAIN = error
            raise
        atexit.register(_SHARED_CHAIN.close)
    return _SHARED_CHAIN


def assert_independent_harness_templates(first, second):
    """Assert one Harness cannot mutate another's nested proof projections."""
    assert first is not second and first.chain is second.chain

    def mutable_ids(value):
        if type(value) is dict:
            return {id(value)} | set().union(*(mutable_ids(item)
                                               for item in value.values()))
        if type(value) is list:
            return {id(value)} | set().union(*(mutable_ids(item)
                                               for item in value))
        return set()

    for name in ('gate', 'freeze', 'evaluation'):
        original = first.chain.projection_template[name]
        assert first.data[name] == second.data[name] == original
        assert mutable_ids(first.data[name]).isdisjoint(mutable_ids(second.data[name]))
        assert mutable_ids(first.data[name]).isdisjoint(mutable_ids(original))
        assert mutable_ids(second.data[name]).isdisjoint(mutable_ids(original))


class Harness:
    """One CT72 approval owner over the retained real two-member chain."""

    def __init__(self, chain=None):
        self.chain = chain if chain is not None else shared_chain()
        formal = self.chain.formal
        gate_config = formal.chain.gate_builder.config
        self.config = dict(owner=v.OWNER, owner_id='ct72-production-owner',
                           actor=copy.deepcopy(gate_config['actor']),
                           scope=copy.deepcopy(gate_config['scope']),
                           lineage=copy.deepcopy(formal.formal.config['lineage']),
                           purpose=copy.deepcopy(gate_config['purpose']),
                           inputs=v.inputs())
        self.model = v.Model(self.config)
        self.sequence = 0
        deployment = self.chain.deployment_doc
        evaluation_subject = self.chain.evaluation_subject
        body = deployment['content']
        reference = v.s.subject_ref(deployment)
        limits = dict(traffic=dict(target=body['workload'],
                                   unit=ref('measurement-unit', 'requests-per-second'),
                                   maximum=10),
                      resources=v.ordered([dict(target=resource,
                            unit=ref('measurement-unit', 'resource-units'), maximum=2)
                            for resource in body['resources']]))
        policy = v.policy_projection('approval-policy',
            dict(deployment=reference, scope=self.config['scope'],
                 purpose=self.config['purpose'],
                 policy=ref('production-approval-policy', owner=v.OWNER),
                 authority=ref('production-approval-authority', owner=v.OWNER),
                 limits=copy.deepcopy(limits), rollback_owner=ref('rollback-owner'),
                 incident_owner=ref('incident-owner'),
                 conditions={name:dict(input=ref(name.replace('_', '-') + '-assessment'),
                                       status='satisfied')
                             for name in ('commercial_authorization',
                                          'reliability_security', 'operations',
                                          'rollback')}, valid_from=0, expires_at=1000))
        formal_requirements = v.formal_projection('deployment-module-requirements',
            dict(deployment=reference,
                 **{name:body[name] for name in
                    ('kernel', 'application', 'environment', 'scope')},
                 activation_set=body['formal_activation']['ref'],
                 members=body['formal_activation']['members'],
                 state='required', valid_from=0, expires_at=1000))
        projected = copy.deepcopy(self.chain.projection_template)
        assert all(projected[name] is not self.chain.projection_template[name]
                   for name in ('gate', 'freeze', 'evaluation'))
        self.data = dict(deployment=copy.deepcopy(deployment),
                         evaluation_subject=copy.deepcopy(evaluation_subject),
                         **projected,
                         policy=policy, formal=formal_requirements,
                         limits=limits, reason=ref('production-approval-reason'),
                         expires_at=1000)
        self.live = dict(readiness=dict(adapter=self.chain.readiness_adapter,
                                       receipt=self.chain.readiness_receipt,
                                       sources=self.chain.readiness_sources,
                                       live=self.chain.readiness_live),
                         freeze=dict(model=self.chain.freeze_builder.model,
                                     receipt=self.chain.freeze_receipt,
                                     live=self.chain.freeze_live),
                         evaluation=dict(model=self.chain.evaluation_builder.model,
                                         receipt=self.chain.evaluation_receipt))

    def policy(self, **changes):
        body = copy.deepcopy(self.data['policy']['payload'])
        body.update(changes)
        self.data['policy'] = v.policy_projection('approval-policy', body, '2')

    def envelope(self, action='issue', *, data=None, now=None,
                 state='current', serial=None, expected='current',
                 idempotency=None, authorization='permit'):
        self.sequence += 1
        now = self.chain.now if now is None else now
        if data is None:
            data = self.data if action in ('issue', 'replace') else \
                   dict(decision=self.model._decision)
            if action == 'inspect':
                data.update({name:copy.deepcopy(self.data[name]) for name in
                             ('gate', 'freeze', 'evaluation')})
        data = copy.deepcopy(data)
        effective = data
        if action == 'inspect':
            effective = copy.deepcopy(self.model._data)
            for name in ('gate', 'freeze', 'evaluation'):
                effective[name] = data[name]
        cut = None
        if action not in ('revoke', 'invalidate'):
            rows = []
            for source in v.validate_data(effective, self.config,
                                          self.model.schemas):
                prior = self.model._cuts.get(v.slot(source))
                rows.append(dict(required=source, issuer=source['owner'],
                                 serial=str(serial if serial is not None else
                                            prior[0] + 1 if prior else 1),
                                 state=state,
                                 current=None if state in ('missing', 'unknown')
                                         else source))
            cut = dict(rows=v.ordered(rows), observed_at=now,
                       valid_from=0, expires_at=1000)
        request = dict(issuer=v.OWNER,
                       **{name:self.config[name] for name in
                          ('actor', 'scope', 'purpose')},
                       action=action, now=now,
                       expected=self.model._head if expected == 'current'
                                else expected,
                       idempotency=idempotency or
                                   'ct72-command-' + str(self.sequence),
                       inputs_digest=v.digest(dict(data=data, cut=cut)))
        auth = None
        if action not in ('inspect', 'invalidate') and authorization is not None:
            auth = dict(issuer='BP03 Authorization Authority',
                        source=ref('authorization-decision',
                                   self.config['owner_id'],
                                   'BP03 Authorization Authority',
                                   str(self.sequence)),
                        command=v.digest(dict(config=self.config, request=request)),
                        outcome=authorization, valid_from=0, expires_at=1000)
        return dict(request=request, data=data, cut=cut, authorization=auth)

    def bundle(self, envelope=None, *, data=None, members=None,
               set_envelope=None):
        """Supply both fresh CT71 member readers for this approval request."""
        native = self.chain.set_harness
        set_envelope = (copy.deepcopy(self.chain.set_envelope_template)
                        if set_envelope is None else set_envelope)
        if members is None:
            members = native.bundles(set_envelope)
        effective = data if data is not None else self.data
        binding = v.deployment_binding(self.config, effective,
                                       self.chain.set_model, self.chain.members)
        return dict(model=self.chain.set_model, envelope=set_envelope,
                    members=members, binding=binding)

    def apply(self, action='issue', *, envelope=None, activation=None,
              fail_at=None, **options):
        envelope = self.envelope(action, **options) if envelope is None else envelope
        if activation is None and action in ('issue', 'replace', 'inspect'):
            effective = envelope['data'] if action in ('issue', 'replace') else \
                copy.deepcopy(self.model._data)
            if action == 'inspect':
                for name in ('gate', 'freeze', 'evaluation'):
                    effective[name] = envelope['data'][name]
            activation = self.bundle(envelope, data=effective)
        return self.model.apply(envelope, activation=activation, fail_at=fail_at,
                                **self.live)

    def consume(self, receipt, *, cut=None, activation=None, now=None):
        now = self.chain.now if now is None else now
        if cut is None:
            cut = self.envelope('inspect', now=now)['cut']
        if activation is None:
            activation = self.bundle(data=self.model._inspection)
        return self.model.consume(receipt, now, cut=cut, activation=activation,
                                  **self.live)
