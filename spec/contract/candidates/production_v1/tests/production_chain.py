"""Actual CT49/CT50/CT52/CT53 and CT48 finite production test chain.

The formal zero-member declaration, current source issuers, and evidence keys are
protected fixture premises. This helper does not issue formal BP02 admissions or
perform a deployment. ``root`` belongs to the caller's ct55-chain-* scratch.
"""
import copy
import sys
from pathlib import Path

import validate_production as p


CHAIN_SHA = '70603b5a230adc444926675dc4c8c6ec61a8d30072ca68b4591fe3c48ed47f27'
FREEZE_TEST_SHA = 'db2452777912979f3149c5f4a5656dcb42e12693a2b34f6eded7acec8a656363'
EVALUATION_TEST_SHA = 'e6144b2e03983de5d75baabcb020eaec66e1f46a9115d9e24c6580aa08fe1244'

sys.modules['validate_freeze'] = p.f
kernel_fixture = p.launcher.load_checked('_ct55_pinned_kernel_chain',
    p.f.ROOT / 'tests/kernel_chain.py', CHAIN_SHA)
sys.modules['kernel_chain'] = kernel_fixture
freeze_fixture = p.launcher.load_checked('_ct55_pinned_freeze_fixture',
    p.f.ROOT / 'tests/test_freeze_contract.py', FREEZE_TEST_SHA)
sys.modules['validate_evaluation'] = p.ev
evaluation_fixture = p.launcher.load_checked('_ct55_pinned_evaluation_fixture',
    p.ev.ROOT / 'tests/test_evaluation_contract.py', EVALUATION_TEST_SHA)

g = kernel_fixture.g
v = kernel_fixture.v
s = g.s
gate_fixture = kernel_fixture.gate_fixture
subject_fixture = kernel_fixture.subject_fixture
environment_fixture = gate_fixture.up50
EvidenceBuilder = kernel_fixture.EvidenceBuilder
ref = gate_fixture.ref


def owned(reference, owner, kind=None):
    """Expose an actual ownerless CT48 ref as a protected five-field source."""
    return dict(kind=kind or reference['kind'], owner=owner, id=reference['id'],
                revision=reference['revision'], digest=reference['digest'])


class ProductionChain:
    """One same-tick finite positive chain; retain owner instances for fresh checks.

    All stage failures close the owned CT49 package. The caller owns ``root`` and
    removes it after closing this helper. Upstream fixture bytes are pinned above.
    """
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.now = 2
        self._closed = False
        self.evidence = {}
        self.gates = {}
        self._packages = {}
        self._sources = {}
        self._rows = {}
        self.kernel = kernel_fixture.KernelChain(self.root / 'kernel')
        self.package = self.kernel.package
        try:
            self._freeze()
            self._environment_and_deployment()
            self._issue_gate('DeploymentQualificationGate')
            self._evaluation()
            self._issue_gate('EvaluationGate')
            self._issue_gate('ProductionReadinessGate')
            self.readiness = self.gates['ProductionReadinessGate']
            self.readiness_adapter = self.readiness['adapter']
            self.readiness_receipt = self.readiness['receipt']
            self.readiness_sources = self.readiness['sources']
            self.readiness_live = self.readiness['live']
            self.adapter = self.readiness_adapter
            self.receipt = self.readiness_receipt
            self.sources = self.readiness_sources
            self.live = self.readiness_live
            assert self.readiness['result']['payload']['outcome'] == 'passed'
        except BaseException:
            self.close()
            raise

    def _freeze(self):
        subject = self.package.documents['KernelBaselineRevision']
        proof = p.f.gate_projection(self.kernel.adapter, self.kernel.receipt, self.now,
                                    self.kernel.sources, **self.kernel.live)
        self.freeze_builder = freeze_fixture.Builder(subject, proof)
        b = self.freeze_builder
        self.freeze_live = dict(adapter=self.kernel.adapter, gate_receipt=self.kernel.receipt,
                                sources=self.kernel.sources, live=self.kernel.live)
        applied = b.model.apply(b.envelope(now=self.now), adapter=self.kernel.adapter,
                                receipt=self.kernel.receipt, sources=self.kernel.sources,
                                live=self.kernel.live)
        assert applied['applied'] and applied['status'] == 'frozen'
        self.freeze_decision = applied['decision']
        checked = b.model.apply(b.envelope('inspect', now=self.now), adapter=self.kernel.adapter,
                                receipt=self.kernel.receipt, sources=self.kernel.sources,
                                live=self.kernel.live)
        assert checked['status'] == 'frozen' and checked['receipt'] is not None
        self.freeze_receipt = checked['receipt']
        assert b.model.consume(self.freeze_receipt, self.now, **self.freeze_live)['status'] == 'frozen'

    def _environment_and_deployment(self):
        formal = dict(ref=ref('formal-activation-set', 'declared-empty',
                              'BP02 Formal Admission Authority'), members=[])
        self.formal_activation = copy.deepcopy(formal)
        env = environment_fixture.Builder(name='ct55-deployment-environment', usage='deployment')
        env.config['purpose'] = ref('assessment-purpose', 'gate-purpose')
        env.model = g.e.Model(env.config)
        facts = copy.deepcopy(env.document['content']['facts'])
        facts['activation']['references'] = [copy.deepcopy(formal['ref'])]
        env.document = env.environment(facts=facts)
        created = env.create()
        assert created['applied'] and created['status'] == 'current'
        inspected = env.inspect(now=self.now)
        self.environment = env
        self.environment_model = env.model
        self.environment_assessment = inspected['assessment']
        self.environment_ref = g.e.environment_ref(env.document)
        assert env.model.assessment(self.environment_assessment, self.environment_ref, self.now, [])

        content = copy.deepcopy(self.package.documents['DeploymentRevision']['content'])
        content['kernel'] = self.package.references['KernelBaselineRevision']
        content['freeze'] = copy.deepcopy(self.freeze_decision)
        content['application'] = self.package.references['ApplicationBaselineRevision']
        content['environment'] = copy.deepcopy(self.environment_ref)
        content['formal_activation'] = formal
        self.deployment = self.package.add('DeploymentRevision', content)
        self.deployment_doc = copy.deepcopy(self.package.documents['DeploymentRevision'])
        assert self.deployment_doc['content']['formal_activation']['members'] == []

    def _slice(self, gate, subject):
        clone = copy.copy(self.package)
        clone.path = self.root / ('gate-subject-' + gate)
        clone.path.mkdir()
        clone.materialize_reference(subject)
        self._packages[gate] = clone
        return clone

    def _mapping(self, gate):
        mapping = dict(extension=None, modules=None, evaluation=None, compatibility=None)
        if gate == 'DeploymentQualificationGate':
            mapping['modules'] = g.mapping_projection('gate-module-map',
                'BP02 Formal Admission Authority', 'exact-empty-activation',
                dict(state='known', activation_set=self.deployment_doc['content']['formal_activation']['ref'],
                     members=[]))
            self.module_mapping = copy.deepcopy(mapping['modules'])
        elif gate == 'ProductionReadinessGate':
            mapping['evaluation'] = g.mapping_projection('gate-evaluation-map',
                'BP05 Evaluation Authority', 'ct55-current-evaluation',
                dict(deployment=self.deployment, subject=copy.deepcopy(self.evaluation_subject),
                     decision=owned(self.evaluation_builder.model._decision,
                                    'BP05 Evaluation Authority'), status='satisfied'))
        return mapping

    def _predecessors(self, gate):
        if gate == 'EvaluationGate':
            return [copy.deepcopy(self._rows['DeploymentQualificationGate'])]
        if gate == 'ProductionReadinessGate':
            return [copy.deepcopy(self._rows[name]) for name in
                    ('DeploymentQualificationGate', 'EvaluationGate')]
        return []

    def _issue_gate(self, gate):
        subject = (self.package.references['EvaluationSubjectRevision'] if gate == 'EvaluationGate'
                   else self.deployment)
        physical = self._slice(gate, subject)
        root = self.root / ('gate-evidence-' + gate)
        root.mkdir()
        evidence = EvidenceBuilder(physical, root, gate)
        self.evidence[gate] = evidence
        mapping = self._mapping(gate)
        data = evidence.data
        data['mapping'] = mapping
        data['applicability'] = g.applicability(data['definition'], data['subject'],
            g.documents(data['documents'], data['subject'], evidence.gate.schemas),
            mapping, self.now, True, evidence.gate.schemas)
        data['predecessors'] = self._predecessors(gate)
        assert data['applicability']['payload']['status'] == 'required'
        evidence.ready(now=self.now)
        adapter = evidence.adapter()
        sources = {evidence.manifest['ref']['digest']: evidence.source()}
        for predecessor in g.CATALOG[gate][1]:
            sources.update(self._sources[predecessor])
        live = dict(package=str(physical.path), environment=self.environment_model,
                    environment_assessment=self.environment_assessment, test_environments=(),
                    predecessor_packages=({self.package.references['EvaluationSubjectRevision']['digest']:
                        str(self._packages['EvaluationGate'].path)}
                        if gate == 'ProductionReadinessGate' else {}))
        issued = adapter.apply(evidence.gate.envelope(data=data, now=self.now), sources, **live)
        assert issued['applied'] and issued['status'] == 'passed'
        checked = adapter.apply(evidence.gate.envelope('inspect', now=self.now), sources, **live)
        assert checked['status'] == 'passed' and checked['receipt'] is not None
        assert adapter.consume(checked['receipt'], self.now, sources, **live)['status'] == 'passed'
        row = dict(assessment=copy.deepcopy(data),
                   applicability=evidence.gate.model.resolve(issued['applicability']),
                   result=evidence.gate.model.resolve(issued['result']))
        self._rows[gate] = row
        self._sources[gate] = sources
        self.gates[gate] = dict(builder=evidence, adapter=adapter, receipt=checked['receipt'],
                                sources=sources, live=live, result=row['result'])

    def _evaluation(self):
        b = evaluation_fixture.Builder()
        payload = copy.deepcopy(b.profile['payload'])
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
            bindings[name] = p.ownerless(source, kind)
        evaluation = copy.deepcopy(self.package.documents['EvaluationSubjectRevision']['content'])
        for name in ('dataset', 'fixture', 'evaluator', 'model', 'prompt'):
            bindings[name] = p.ownerless(evaluation[name])
        b.profile = p.ev.c.record('evaluation-profile', b.config['owner_id'], payload)
        evaluation['deployment'] = self.deployment
        evaluation['environment'] = copy.deepcopy(self.environment_ref)
        evaluation['formal_activation'] = copy.deepcopy(current['formal_activation'])
        evaluation['profile'] = owned(b.profile['ref'], 'BP05 Evaluation Authority')
        evaluation['execution_coverage'] = s.ordered([owned(row['execution'], 'BP05 Evaluation Authority')
            for row in payload['schedule']])
        self.evaluation_ref = self.package.add('EvaluationSubjectRevision', evaluation)
        self.evaluation_subject = copy.deepcopy(self.package.documents['EvaluationSubjectRevision'])
        self.evaluation_builder = b
        result = b.apply('publish', now=self.now)
        assert b.decision(result)['published']
        for index, scheduled in enumerate(payload['schedule']):
            start = dict(profile=b.model._profile, execution=scheduled['execution'],
                         scheduled=scheduled['execution'], retry_of=None, reason=None)
            assert b.decision(b.apply('start', data=start, now=self.now))['started']
            b.apply('finish', data=dict(report=b.report_row(index)), now=self.now)
        assessed = b.apply('evaluate', now=self.now)
        assert b.decision(assessed)['outcome'] == 'satisfied'
        consumed = b.apply('consume', now=self.now)
        assert b.decision(consumed)['decision_current']
        assert b.decision(consumed)['conditional_satisfaction']
        self.evaluation_receipt = consumed['current']
        self.evaluation_consumption = consumed

    def close(self):
        if not self._closed:
            self._closed = True
            self.kernel.close()
