"""CT52 regression: one current policy inspection closes two Module Gate frames."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import upstream
import group
from evidence_fixture import EvidenceBuilder, PolicyBuilder, p, up, ref, v


class NativePair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def setUp(self):
        base = v.launcher.REPO / 'plans/contract_foundation/.checks'
        base.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='ct52-multi-', dir=base)
        self.addCleanup(self.temp.cleanup)
        up.up49.TEMP_ROOT = Path(self.temp.name)

    def package(self):
        package = up.up49.Builder()
        self.addCleanup(package.__exit__, None, None, None)
        return package

    def build(self):
        self.setUp()
        # Two separately materialized CT49 ModulePackageRevision roots share the
        # same contract/kernel/freeze but have distinct typed Module identities.
        first_package = self.package()
        first_content = copy.deepcopy(first_package.documents['ModulePackageRevision']['content'])
        first_content['formal_scope'] = up.up49.source('module-formal-scope', 'module-one')
        first_module = first_package.add('ModulePackageRevision', first_content)
        first_package.materialize('ModulePackageRevision')

        second_package = self.package()
        second_content = copy.deepcopy(second_package.documents['ModulePackageRevision']['content'])
        second_content['formal_scope'] = up.up49.source('module-formal-scope', 'module-two')
        second_content['definition'] = up.up49.source('module-definition', 'module-two')
        second_module = second_package.add_extra('ModulePackageRevision', 'module-two', second_content)
        second_package.references['ModulePackageRevision'] = second_module
        second_package.documents['ModulePackageRevision'] = second_package.all_documents[
            v.key(second_module)]
        second_package.materialize('ModulePackageRevision')
        self.assertNotEqual(first_module, second_module)

        deployment_package = self.package()
        first_activation = up.up49.source('formal-activation', 'module-one')
        second_activation = up.up49.source('formal-activation', 'module-two')
        activation_set = up.up49.source('formal-activation-set', 'two-modules')
        deployment_content = copy.deepcopy(
            deployment_package.documents['DeploymentRevision']['content'])
        deployment_content['formal_activation'] = dict(
            ref=activation_set, members=v.ordered([first_activation, second_activation]))
        deployment_package.add('DeploymentRevision', deployment_content)
        deployment_environment, deployment_receipt = up.deployment_environment(
            deployment_package)

        test_environment = up.up50.Builder(name='ct52-module-test-environment',
                                           usage='restricted-test')
        test_environment.config['purpose'] = ref('assessment-purpose', 'gate-purpose')
        test_environment.model = v.e.Model(test_environment.config)
        test_environment.document = test_environment.environment()
        test_reference = v.e.environment_ref(test_environment.document)
        test_environment.create()
        test_receipt = test_environment.inspect(now=2)['assessment']

        # The admitted-tests obligation consumes this actual CT50 restricted-test
        # environment. Other Module obligations remain nondeployment obligations.
        original_definition = up.Builder.definition_row
        def with_test_environment(owner, groups, **kwargs):
            row = original_definition(owner, groups, **kwargs)
            if owner.gate != 'ModuleAdmissionGate':
                return row
            payload = copy.deepcopy(row['payload'])
            for obligation in payload['obligations']:
                if obligation['group'] == 'admitted-tests':
                    obligation['environment'] = test_reference
            return v.g.make_definition(row['ref']['id'], payload,
                                       row['ref']['revision'], owner.schemas)

        with patch.object(up.Builder, 'definition_row', with_test_environment):
            first_root = Path(self.temp.name) / 'first'
            second_root = Path(self.temp.name) / 'second'
            first_root.mkdir(); second_root.mkdir()
            first = EvidenceBuilder(first_package, first_root,
                                    'ModuleAdmissionGate')
            second = EvidenceBuilder(second_package, second_root,
                                     'ModuleAdmissionGate',policy=first.policy)
        self.assertNotEqual(first.manifest['ref'], second.manifest['ref'])
        self.assertNotEqual(first.bundle['ref'], second.bundle['ref'])
        self.assertNotEqual(first.data['subject'], second.data['subject'])
        self.assertEqual(first.policy.row, second.policy.row)

        negative=getattr(self,'negative',False)
        if negative:
            original=first.artifacts[0];payload=copy.deepcopy(original['payload'])
            payload['obligation']['verdict']='failed'
            payload['obligation']['reason']=ref('gate-reason','ct73-conclusive-failure')
            first.artifacts[0]=v.record(original['ref']['kind'],original['ref']['owner'],
                original['ref']['id'],payload,original['ref']['revision'])
            first.assemble()
        # Both frames consume the same PolicyModel object and the one latest
        # same-tick inspection. Neither frame may manufacture a private current
        # receipt from only its own subset of sources.
        aggregate = v.source_refs(dict(frames=[
            v.evidence_sources(first.manifest, first.bundle, first.artifacts),
            v.evidence_sources(second.manifest, second.bundle, second.artifacts)]))
        self.assertGreater(len(aggregate), len(v.evidence_sources(
            first.manifest, first.bundle, first.artifacts)))
        shared_receipt = first.policy.inspect(extra=aggregate, now=2)['assessment']
        first.receipt = second.receipt = shared_receipt
        for evidence in (first, second):
            evidence.data['evidence'] = v.verify_evidence(
                data=evidence.data, now=2, inspection_extra=aggregate,
                **evidence.source())
            evidence.data['verdicts'] = [
                {key: item[key] for key in ('id', 'verdict', 'reason')}
                for item in evidence.data['evidence']['payload']['obligations']]
            evidence.gate.config['owner_id'] += '-' + evidence.suffix
            evidence.gate.model = v.g.Model(evidence.gate.config)
            evidence.gate.test_environments = ((test_environment.model, test_receipt),)
            issued = evidence.gate.apply(
                envelope=evidence.gate.envelope(data=evidence.data, now=2))
            self.assertTrue(issued['applied'])
            self.assertEqual(issued['status'], 'failed' if negative and evidence is first else 'passed')
            evidence.issued = dict(assessment=copy.deepcopy(evidence.data),
                applicability=evidence.gate.model.resolve(issued['applicability']),
                result=evidence.gate.model.resolve(issued['result']))

        self.members=[]
        for evidence,package in ((first,first_package),(second,second_package)):
            result=evidence.gate.apply(envelope=evidence.gate.envelope('inspect',now=2))
            self.members.append(dict(model=evidence.gate.model,receipt=result['receipt'],live=dict(
                package=str(package.path),environment=None,environment_assessment=None,
                test_environments=((test_environment.model,test_receipt),),predecessor_packages={})))
        members = v.ordered([
            dict(activation=first_activation, module=first_module,
                 admission=ref('formal-module-admission', 'module-one',
                               'BP02 Formal Admission Authority')),
            dict(activation=second_activation, module=second_module,
                 admission=ref('formal-module-admission', 'module-two',
                               'BP02 Formal Admission Authority'))])
        module_map = v.g.mapping_projection('gate-module-map',
            'BP02 Formal Admission Authority', 'two-module-admissions',
            dict(state='known', activation_set=activation_set, members=members))
        mapping = dict(extension=None, modules=module_map,
                       evaluation=None, compatibility=None)
        predecessors = [first.issued, second.issued]
        original_data = up.Builder.data
        def with_modules(owner, *args, **kwargs):
            if owner.gate == 'DeploymentQualificationGate':
                kwargs['mapping'] = mapping
                kwargs['predecessors'] = predecessors
            return original_data(owner, *args, **kwargs)

        with patch.object(up.Builder, 'data', with_modules):
            deployment_root = Path(self.temp.name) / 'deployment'
            deployment_root.mkdir()
            deployment = EvidenceBuilder(deployment_package,
                deployment_root, 'DeploymentQualificationGate')
        by_subject = {v.canonical(row['assessment']['subject']): row
                      for row in deployment.data['predecessors']}
        self.assertEqual(set(by_subject), {v.canonical(first_module),
                                           v.canonical(second_module)})
        deployment.data['predecessors'] = [
            by_subject[v.canonical(row['subject'])]
            for row in deployment.data['applicability']['payload']['predecessors']]
        self.assertEqual(len(deployment.data['predecessors']), 2)
        deployment.gate.environment_model = deployment_environment.model
        deployment.gate.environment_assessment = deployment_receipt
        deployment.gate.test_environments = ((test_environment.model, test_receipt),)
        deployment.gate.predecessor_packages = {
            first_module['digest']: str(first_package.path),
            second_module['digest']: str(second_package.path)}
        deployment.ready(now=2)

        sources = {
            row.manifest['ref']['digest']: dict(row.source(), inspection_extra=aggregate)
            for row in (first, second)}
        sources[deployment.manifest['ref']['digest']] = deployment.source()
        self.assertIs(first.policy.model, second.policy.model)
        self.assertEqual(first.receipt, second.receipt)
        adapter = deployment.adapter()
        live = dict(package=str(deployment_package.path),
                    environment=deployment_environment.model,
                    environment_assessment=deployment_receipt,
                    test_environments=deployment.gate.test_environments,
                    predecessor_packages=deployment.gate.predecessor_packages)
        issued = adapter.apply(deployment.gate.envelope(data=deployment.data, now=2),
                               sources, **live)
        self.assertTrue(issued['applied'])
        self.assertEqual(issued['status'], 'failed' if negative else 'passed')
        self.assertEqual(len(deployment.gate.model.resolve(issued['result'])
                             ['payload']['predecessors']), 2)
        inspected = adapter.apply(deployment.gate.envelope('inspect', now=2),
                                  sources, **live)
        self.assertEqual(inspected['status'], 'failed' if negative else 'passed')
        consumed = adapter.consume(inspected['receipt'], 2, sources, **live)
        self.assertEqual(consumed['status'], 'failed' if negative else 'passed')
        for row in (issued, inspected, consumed):
            for name, value in v.NO_GRANTS.items():
                self.assertEqual(row[name], value)

        self.evidence=(first,second)
        self.sources={row.manifest['ref']['digest']:dict(row.source(),inspection_extra=aggregate) for row in self.evidence}
        self.group=group.Group(self.members,self.sources)
        self.adapters=[group.GroupAdapter(self.group,row['model']) for row in self.members]
        self.deployment=deployment;self.aggregate_adapter=adapter
        self.aggregate_sources=sources;self.aggregate_live=live;self.aggregate_receipt=inspected['receipt']
