"""Actual CT39/45/49/50/51/52/53 zero-target owner chain for CT67 tests.

The protected issuer, key, access and source-cut adapters are the pinned native
test fixtures. This construction makes no live service or product admission claim.
"""
import copy
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import validate_formal_consumption as v
import pins
import run as launcher


ROOT = Path(__file__).resolve().parent.parent
REPO = ROOT.parents[3]
CHECKS = REPO / 'plans/contract_foundation/.checks'


def _fixture(relative, alias, module_aliases=()):
    path = ROOT.parent / relative
    result = launcher.load_checked(alias, path, pins.UPSTREAM[relative])
    for name in module_aliases:
        sys.modules[name] = result
    return result


sys.modules['validate_freeze'] = v.k
kernel_fixture = _fixture('freeze_v1/tests/kernel_chain.py', '_ct67_kernel_fixture', ('kernel_chain',))
freeze_fixture = _fixture('freeze_v1/tests/test_freeze_contract.py', '_ct67_freeze_fixture')
sys.modules['validate_formal_admission'] = v.f
formal_fixture = _fixture('formal_admission_v1/tests/test_formal_admission_contract.py',
                          '_ct67_formal_fixture')


class Harness:
    """One physical Kernel/Gate chain and one independently registered inert Module."""

    def __init__(self):
        CHECKS.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='ct67-tests-', dir=CHECKS)
        self.root = Path(self.temp.name)
        try:
            self.formal = formal_fixture.Builder(owner_id=v.owner_id('formal-one'))
            self._native()
            scope = copy.deepcopy(self.formal.config['scope'])
            lineage = copy.deepcopy(self.formal.config['lineage'])

            def exact_scope(name='p1'):
                if name != 'p1':
                    raise AssertionError('CT67 finite fixture only has its exact Principal')
                return copy.deepcopy(scope)

            with ExitStack() as patched:
                # Fixture identity constructors only: every native owner still
                # verifies this exact Principal and its real CT02 lineage.
                for source in (kernel_fixture.gate_fixture.up50,
                               kernel_fixture.policy_fixture.ct50):
                    patched.enter_context(patch.object(source, 'scope',
                        exact_scope))
                    patched.enter_context(patch.object(source, 'lineage_fixture',
                        lambda value=lineage: copy.deepcopy(value)))
                self._build()
        except BaseException:
            self.close()
            raise

    def close(self):
        if hasattr(self, 'chain'):
            self.chain.close()
        if hasattr(self, 'temp'):
            self.temp.cleanup()

    def _native(self):
        subject_fixture = kernel_fixture.subject_fixture
        old_root = subject_fixture.TEMP_ROOT
        subject_fixture.TEMP_ROOT = self.root
        try:
            seed = subject_fixture.Builder()
        finally:
            subject_fixture.TEMP_ROOT = old_root
        try:
            self.seed_contract = copy.deepcopy(seed.references['ContractRevision'])
        finally:
            seed.__exit__(None, None, None)
        native = formal_fixture.ct39.Builder(purpose='formal', initialize=False)
        native.cap.edit('classification', 'classification',
                        lambda p: p.update(category='internal',
                                           reason='CT67 inert internal fixture'))
        native.cfg['capability'] = native.cap.database()
        native.m = v.f.m.Model(native.cfg, schemas=formal_fixture.ct39.SCHEMAS)
        contract_interface = v.alias('contract-interface', self.seed_contract)
        definition = native.definition_row(dependencies=[],
                                           contract_interfaces=[contract_interface])
        assert native.decision(native.define(row=definition)) == 'registered'
        package, _unused = native.package_rows(dependencies=[])
        assert native.decision(native.package(rows=(package, []))) == 'registered'
        self.formal.mod = native
        self.formal.config['capability'] = copy.deepcopy(native.cfg['capability'])
        self.formal.subject = self.formal.subject_row()
        self.native_definition = definition
        self.native_package = package
        self.native_proof = self.formal.module_proof()
        assert self.formal.config['actor'] == native.cfg['actor']
        assert self.formal.config['scope'] == native.cfg['scope']
        assert self.formal.config['lineage'] == native.cfg['lineage']
        assert self.formal.config['capability'] == native.cfg['capability']

    def _build(self):
        began = time.monotonic()

        def stage(label):
            print('ct67 fixture ' + label + ' %.1fs' % (time.monotonic() - began),
                  file=sys.stderr, flush=True)

        stage('kernel start')
        self.chain = kernel_fixture.KernelChain(self.root / 'kernel')
        stage('kernel gate ready')
        self.now = self.chain.now
        self.kernel = copy.deepcopy(self.chain.package.documents['KernelBaselineRevision'])
        self.kernel_ref = v.s.subject_ref(self.kernel)
        assert self.kernel['content']['contract'] == self.seed_contract
        self.kernel_gate = v.k.gate_projection(self.chain.adapter, self.chain.receipt,
                                               self.now, self.chain.sources, **self.chain.live)
        self.freeze_fixture = freeze_fixture.Builder(self.kernel, self.kernel_gate)
        self.freeze_live = dict(adapter=self.chain.adapter, receipt=self.chain.receipt,
                                sources=self.chain.sources, live=self.chain.live)
        issued = self.freeze_fixture.model.apply(self.freeze_fixture.envelope(), **self.freeze_live)
        assert issued['status'] == 'frozen'
        self.freeze_ref = issued['decision']
        inspected = self.freeze_fixture.model.apply(
            self.freeze_fixture.envelope('inspect'), **self.freeze_live)
        self.freeze_receipt = inspected['receipt']
        assert inspected['status'] == 'frozen'
        self.freeze = dict(model=self.freeze_fixture.model, receipt=self.freeze_receipt,
                           adapter=self.chain.adapter, gate_receipt=self.chain.receipt,
                           sources=self.chain.sources, live=self.chain.live)
        stage('freeze decision ready')

        native = self.formal.mod
        contract_interface = v.alias('contract-interface', self.kernel['content']['contract'])
        # The registered CT39 definition is immutable. A registration whose
        # Contract differs from the actual Kernel cannot be projected as BP05.
        assert self.native_definition['payload']['contract_interfaces'] == [contract_interface]
        stage('native internal module registered')

        env_fixture = kernel_fixture.gate_fixture.up50
        self.environment = env_fixture.Builder(name='ct67-module-test')
        gate_config = self.chain.gate_builder.config
        assert self.environment.config['scope'] == gate_config['scope'] == self.formal.config['scope']
        assert self.environment.config['actor'] == gate_config['actor'] == self.formal.config['actor']
        self.environment.config['purpose'] = copy.deepcopy(gate_config['purpose'])
        self.environment.model = v.e.Model(self.environment.config)
        self.environment.document = self.environment.environment()
        self.environment.create()
        env_result = self.environment.inspect(now=self.now)
        self.environment_ref = self.environment.model._environment
        self.environment_receipt = env_result['assessment']
        assert self.environment.model.assessment(self.environment_receipt,
                                                 self.environment_ref, self.now, [])
        stage('test environment ready')

        original = self.chain.package
        content = copy.deepcopy(original.documents['ModulePackageRevision']['content'])
        member = v.manifest(self.native_proof, native.packages['1'])
        member_digest = v.s.digest_bytes(member)
        member_path = v.s.member_path('module-package', member_digest)
        original.binary[member_path] = member
        content.update(kernel=self.kernel_ref, freeze=self.freeze_ref,
                       contract=self.kernel['content']['contract'],
                       definition=v.typed_source('module-definition', self.native_definition),
                       package=[dict(role='module-package', path=member_path,
                                     digest=member_digest, length=len(member))],
                       dependencies=[], public_profiles=[],
                       support=v.typed_source('support-policy',
                                              self.formal.subject['payload']['support_policy']),
                       test_scope=v.typed_source('module-test-scope', self.environment_ref),
                       formal_scope=v.typed_source('module-formal-scope',
                                                   dict(actor=self.formal.config['actor'],
                                                        scope=self.formal.config['scope'],
                                                        purpose='formal')))
        self.module_ref = original.add_extra('ModulePackageRevision', 'ct67-formal-module', content)
        self.module_document = original.all_documents[v.s.ref_key(self.module_ref)]
        self.module_package = copy.copy(original)
        self.module_package.path = self.root / 'module-subject'
        self.module_package.path.mkdir()
        self.module_package.documents = copy.copy(original.documents)
        self.module_package.references = copy.copy(original.references)
        self.module_package.documents['ModulePackageRevision'] = self.module_document
        self.module_package.references['ModulePackageRevision'] = self.module_ref
        self.module_context, _ = self.module_package.materialize_reference(self.module_ref)
        stage('module subject materialized')

        evidence_root = self.root / 'module-evidence'
        evidence_root.mkdir()
        gate_fixture = kernel_fixture.gate_fixture
        original_definition = gate_fixture.Builder.definition_row

        def with_exact_test_environment(builder, groups, **kwargs):
            row = original_definition(builder, groups, **kwargs)
            if builder.gate != 'ModuleAdmissionGate':
                return row
            payload = copy.deepcopy(row['payload'])
            matches = [x for x in payload['obligations'] if x['group'] == 'admitted-tests']
            assert len(matches) == 1
            matches[0]['environment'] = self.environment_ref
            return v.g.make_definition(row['ref']['id'], payload, row['ref']['revision'])

        with patch.object(gate_fixture.Builder, 'definition_row', with_exact_test_environment):
            self.module_evidence = kernel_fixture.EvidenceBuilder(
                self.module_package, evidence_root, 'ModuleAdmissionGate')
        self.module_evidence.gate.test_environments = ((self.environment.model,
                                                        self.environment_receipt),)
        self.module_evidence.ready(now=self.now)
        self.module_adapter = self.module_evidence.adapter()
        self.module_sources = {self.module_evidence.manifest['ref']['digest']:
                               self.module_evidence.source()}
        self.module_live = dict(package=str(self.module_package.path), environment=None,
                                environment_assessment=None,
                                test_environments=self.module_evidence.gate.test_environments,
                                predecessor_packages={})
        module_result = self.module_adapter.apply(
            self.module_evidence.gate.envelope(data=self.module_evidence.data, now=self.now),
            self.module_sources, **self.module_live)
        assert module_result['applied'] and module_result['status'] == 'passed'
        module_inspection = self.module_adapter.apply(
            self.module_evidence.gate.envelope('inspect', now=self.now),
            self.module_sources, **self.module_live)
        self.module_receipt = module_inspection['receipt']
        assert module_inspection['status'] == 'passed'
        self.module_gate_result = self.module_adapter.model.resolve(module_result['result'])
        self.module = dict(adapter=self.module_adapter, receipt=self.module_receipt,
                           sources=self.module_sources, live=self.module_live)
        stage('module gate ready')

        subject = copy.deepcopy(self.formal.subject['payload'])
        subject.update(kernel=v.alias('kernel-baseline', self.kernel_ref),
                       contract=contract_interface,
                       freeze=v.alias('kernel-freeze-decision', self.freeze_ref),
                       module_gate=v.alias('module-admission-gate-result',
                                           self.module_gate_result),
                       environment=v.alias('environment-revision', self.environment_ref))
        subject['reviews']['evidence'] = v.alias('evidence-bundle',
                                                 self.module_evidence.bundle['ref'])
        self.formal.subject = v.f.c.record('formal-admission-subject',
                                           self.formal.config['owner_id'], subject)
        self.model = v.Model(self.formal.config, gate_config['purpose'])
        self.formal.model = self.model._owner
        stage('CT67 reader ready')

    def envelope(self, **kwargs):
        return self.formal.envelope(now=self.now, **kwargs)

    def admission(self, envelope=None, **kwargs):
        envelope = envelope or self.envelope(**kwargs)
        observation = self.model.observe(envelope, freeze=self.freeze, module=self.module)
        result = self.model.apply(envelope, observation['ref'],
                                  freeze=self.freeze, module=self.module)
        self.formal.model = self.model._owner
        return observation, result


class ModuleOnlyHarness(Harness):
    """Real Module Gate consumer with deliberately absent KernelFreeze proof."""

    def __init__(self, *, module_failed=False):
        self.module_failed = module_failed
        super().__init__()

    def close(self):
        if hasattr(self, 'package'):
            self.package.__exit__(None, None, None)
        super().close()

    def _build(self):
        subject_fixture = kernel_fixture.subject_fixture
        old_root = subject_fixture.TEMP_ROOT
        subject_fixture.TEMP_ROOT = self.root
        try:
            self.package = subject_fixture.Builder()
        finally:
            subject_fixture.TEMP_ROOT = old_root
        self.now = 2
        self.kernel = copy.deepcopy(self.package.documents['KernelBaselineRevision'])
        self.kernel_ref = v.s.subject_ref(self.kernel)
        assert self.kernel['content']['contract'] == self.seed_contract
        self.freeze_ref = copy.deepcopy(
            self.package.documents['ModulePackageRevision']['content']['freeze'])

        env_fixture = kernel_fixture.gate_fixture.up50
        self.environment = env_fixture.Builder(name='ct67-module-only-test')
        self.environment.config['purpose'] = copy.deepcopy(
            kernel_fixture.gate_fixture.ref('assessment-purpose', 'gate-purpose'))
        self.environment.model = v.e.Model(self.environment.config)
        self.environment.document = self.environment.environment()
        self.environment.create()
        inspected = self.environment.inspect(now=self.now)
        self.environment_ref = self.environment.model._environment
        self.environment_receipt = inspected['assessment']

        content = copy.deepcopy(self.package.documents['ModulePackageRevision']['content'])
        member = v.manifest(self.native_proof, self.formal.mod.packages['1'])
        member_digest = v.s.digest_bytes(member)
        member_path = v.s.member_path('module-package', member_digest)
        self.package.binary[member_path] = member
        content.update(kernel=self.kernel_ref, freeze=self.freeze_ref,
                       contract=self.seed_contract,
                       definition=v.typed_source('module-definition', self.native_definition),
                       package=[dict(role='module-package', path=member_path,
                                     digest=member_digest, length=len(member))],
                       dependencies=[], public_profiles=[],
                       support=v.typed_source('support-policy',
                           self.formal.subject['payload']['support_policy']),
                       test_scope=v.typed_source('module-test-scope', self.environment_ref),
                       formal_scope=v.typed_source('module-formal-scope',
                           dict(actor=self.formal.config['actor'],
                                scope=self.formal.config['scope'], purpose='formal')))
        module_ref = self.package.add_extra('ModulePackageRevision', 'ct67-module-only', content)
        self.module_document = self.package.all_documents[v.s.ref_key(module_ref)]
        self.module_package = copy.copy(self.package)
        self.module_package.path = self.root / 'module-only-subject'
        self.module_package.path.mkdir()
        self.module_package.documents = copy.copy(self.package.documents)
        self.module_package.references = copy.copy(self.package.references)
        self.module_package.documents['ModulePackageRevision'] = self.module_document
        self.module_package.references['ModulePackageRevision'] = module_ref
        self.module_package.materialize_reference(module_ref)

        gate_fixture = kernel_fixture.gate_fixture
        original_definition = gate_fixture.Builder.definition_row

        def exact_environment(builder, groups, **kwargs):
            row = original_definition(builder, groups, **kwargs)
            if builder.gate == 'ModuleAdmissionGate':
                payload = copy.deepcopy(row['payload'])
                matches = [x for x in payload['obligations'] if x['group'] == 'admitted-tests']
                assert len(matches) == 1
                matches[0]['environment'] = self.environment_ref
                return v.g.make_definition(row['ref']['id'], payload, row['ref']['revision'])
            return row

        evidence_root = self.root / 'module-only-evidence'
        evidence_root.mkdir()
        with patch.object(gate_fixture.Builder, 'definition_row', exact_environment):
            self.module_evidence = kernel_fixture.EvidenceBuilder(
                self.module_package, evidence_root, 'ModuleAdmissionGate')
        if self.module_failed:
            artifact = self.module_evidence.artifacts[0]
            artifact['payload']['obligation']['verdict'] = 'failed'
            self.module_evidence.artifacts[0] = kernel_fixture.evidence_fixture.revised(artifact)
            self.module_evidence.assemble()
        self.module_evidence.gate.test_environments = (
            (self.environment.model, self.environment_receipt),)
        self.module_evidence.ready(now=self.now)
        self.module_adapter = self.module_evidence.adapter()
        self.module_sources = {self.module_evidence.manifest['ref']['digest']:
                               self.module_evidence.source()}
        self.module_live = dict(package=str(self.module_package.path), environment=None,
                                environment_assessment=None,
                                test_environments=self.module_evidence.gate.test_environments,
                                predecessor_packages={})
        issued = self.module_adapter.apply(self.module_evidence.gate.envelope(
            data=self.module_evidence.data, now=self.now), self.module_sources,
            **self.module_live)
        expected = 'failed' if self.module_failed else 'passed'
        assert issued['applied'] and issued['status'] == expected
        inspected = self.module_adapter.apply(
            self.module_evidence.gate.envelope('inspect', now=self.now),
            self.module_sources, **self.module_live)
        assert inspected['status'] == expected
        self.module_receipt = inspected['receipt']
        self.module_gate_result = self.module_adapter.model.resolve(issued['result'])
        self.module = dict(adapter=self.module_adapter, receipt=self.module_receipt,
                           sources=self.module_sources, live=self.module_live)

        subject = copy.deepcopy(self.formal.subject['payload'])
        subject.update(kernel=v.alias('kernel-baseline', self.kernel_ref),
                       contract=v.alias('contract-interface', self.seed_contract),
                       freeze=v.alias('kernel-freeze-decision', self.freeze_ref),
                       module_gate=v.alias('module-admission-gate-result',
                                           self.module_gate_result),
                       environment=v.alias('environment-revision', self.environment_ref))
        subject['reviews']['evidence'] = v.alias(
            'evidence-bundle', self.module_evidence.bundle['ref'])
        self.formal.subject = v.f.c.record('formal-admission-subject',
                                           self.formal.config['owner_id'], subject)
        self.model = v.Model(self.formal.config,
                             self.module_adapter.model.config['purpose'])
        self.formal.model = self.model._owner
