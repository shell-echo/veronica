"""Exact native CT67, CT39 and CT40 fixture builders for CT68.

The BP03/BP04 rows below are protected synthetic inputs of the original native
fixtures.  Only CT67's Gate/Evidence/freeze chain is a real composed reader.
"""
import copy
import atexit
import sys

import lifecycle as v


ROOT = v.ROOT
import upstream as ct67
sys.modules['validate_provider_lifecycle'] = v.p
ct40 = v.launcher.load_checked(
    '_ct68_ct40_fixture', ROOT.parent / 'provider_lifecycle_v1/tests/test_provider_lifecycle_contract.py',
    v.pins.UPSTREAM['provider_lifecycle_v1/tests/test_provider_lifecycle_contract.py'])
ct39 = ct40.ct39
ct10 = ct40.ct10

class Harness:
    """One expensive real CT67 admission, reused as immutable fixture input."""

    def __init__(self, formal):
        self.owned_formal=False;self.formal=formal
        self.formal_envelope=formal.envelope()
        observation,admitted=formal.admission(self.formal_envelope)
        assert observation['payload']['proof']['freeze_status']=='permit'
        assert observation['payload']['proof']['module_status']=='permit'
        assert formal.model.resolve(admitted['decision'])['outcome']=='admitted'
        self.admission=admitted['decision']
        self.source_rows={r['payload']['role']:copy.deepcopy(r['payload']) for r in self.formal_envelope['guards']}
        self.mod = v.Model('module', self.formal.formal.mod.cfg,
                           seed=self.formal.formal.mod.m.history())
        self.mod_builder = copy.copy(self.formal.formal.mod)
        self.mod_builder.m = self.mod.native()
        contract = self.formal.native_definition['payload']['contract_interfaces'][0]
        package = self.formal.native_package['ref']
        self.mod_builder.binding = lambda: dict(
            package=package, contract=contract,
            configuration=ct39.ext('module-configuration', 'one'))
        self.provider = None
        self.provider_builder = None

    def close(self):
        if self.owned_formal:
            self.formal.close()

    def _native(self, owner):
        if owner == 'module':
            self.mod_builder.m = self.mod.native()
            return self.mod_builder.m
        self.provider_builder.m = self.provider.native()
        return self.provider_builder.m

    def _formal_bundle(self, role, config, envelope):
        context = v.context(role, config, envelope, self.admission)
        inputs = [v.current_input(name, self.source_rows[name]['source'],
                                  self.source_rows[name]['outcome'], self.formal.model,
                                  self.admission, context, envelope['request']['now'])
                  for name in v.a.f.ADMISSION_ROLES]
        return dict(model=self.formal.model, decision=self.admission, inputs=inputs,
                    freeze=self.formal.freeze, module=self.formal.module)

    def _envelope(self, owner, action, data, **options):
        native = self._native(owner)
        builder = self.mod_builder if owner == 'module' else self.provider_builder
        if owner == 'provider' and action in ('configure', 'activate', 'consume'):
            options.setdefault('module', self.mod.proof())
        envelope = builder.envelope(action, data, now=self.formal.now, **options)
        for row in envelope['guards']:
            if row['payload']['role'] == 'admission':
                row['payload']['source'] = copy.deepcopy(self.admission)
                row['payload']['outcome'] = 'permit'
        if owner == 'provider':
            envelope['request']['inputs'] = v.p.ordered([
                dict(role=row['payload']['role'], source=row['payload']['source'])
                for row in envelope['guards']])
        for index, row in enumerate(envelope['guards']):
            body = row['payload']
            body['command_digest'] = (v.m if owner == 'module' else v.p).command_digest(
                native.config_digest, envelope['request'])
            envelope['guards'][index] = v.c.record(row['ref']['kind'], row['ref']['id'],
                                                    body, row['ref']['revision'])
        return envelope

    def event(self, owner, action, data, *, formal=None, module=None, **options):
        model = self.mod if owner == 'module' else self.provider
        config = self.mod.config['native'] if owner == 'module' else self.provider.config['native']
        envelope = self._envelope(owner, action, data, **options)
        bundle = self._formal_bundle(owner, config, envelope) if formal is None else formal
        current_module = (self.mod if owner == 'provider'
                          and action in ('configure', 'activate', 'consume')
                          and module is None else module)
        observation = model.observe(envelope, formal=bundle, module=current_module)
        result = model.apply(envelope, observation['ref'], formal=bundle, module=current_module)
        return envelope, observation, result

    def module_outcome(self, result):
        return self.mod.resolve(result['decision'])['outcome']

    def provider_outcome(self, result):
        return self.provider.resolve(result['decision'])['outcome']

    def install(self):
        target = self.mod_builder.binding()
        _, _, started = self.event('module', 'begin', dict(
            operation='install', target=target, old=None, rollback_target=None,
            old_installation=None))
        assert self.module_outcome(started) == 'pending'
        native = self._native('module')
        intent = native._pending
        payload = native.resolve(intent)
        physical = v.c.record('module-physical-result', 'ct68-install-result', dict(
            issuer='BP04-ModulePhysical', intent=intent,
            binding_digest=v.c.digest(payload), fencing=payload['fencing'],
            observed_at=0, expires_at=100, physical='target-installed',
            effects='clear', cleanup='complete', no_dual_writer='proven'))
        _, _, finished = self.event('module', 'finish', dict(intent=intent, receipt=physical))
        assert self.module_outcome(finished) == 'installed'
        return finished

    def enable_and_consume(self):
        for action, outcome in [('enable', 'enabled'), ('consume', 'usable')]:
            native = self._native('module')
            installed = native._installed
            admission = native.resolve(installed)['admission']
            _, _, result = self.event('module', action, dict(
                installation=installed, admission=admission))
            assert self.module_outcome(result) == outcome
        return result

    def prepare_provider(self):
        self._native('module')
        cap = self.mod_builder.cap
        b = ct40.Builder.__new__(ct40.Builder)
        b.deployment = 'package'
        b.mod = self.mod_builder
        b.provider = ct10.Builder()
        b.provider.cap = cap
        namespace = cap.ref('scope', 'namespace-scope')
        scope = cap.ref('scope', 'surface-scope')
        b.definition = b.provider.entity('provider-definition', 'definition', dict(
            scope=namespace, specification=ct10.ext('definition-content')))
        b.service = b.provider.entity('external-provider-service', 'service', dict(
            scope=namespace, integration=ct10.ext('integration'),
            observations=[ct10.ext('protected-provider-observation', 'service-private')]))
        b.surface = copy.deepcopy(cap.request['surface'])
        b.binding = b.provider.entity('provider-binding', 'binding', dict(
            definition=b.definition, service=b.service,
            surfaces=[dict(surface=b.surface, classification=cap.ref('classification'),
                           binding=cap.ref('scope-binding'))], scope=scope,
            configurations=[ct10.ext('configuration')],
            observations=[ct10.ext('protected-provider-observation', 'binding-private')]))
        cfg = self.mod_builder.cfg
        b.cfg = dict(lineage=copy.deepcopy(cfg['lineage']), scope=copy.deepcopy(cfg['scope']),
                     actor=copy.deepcopy(cfg['actor']), capability=copy.deepcopy(cfg['capability']),
                     provider=b.provider.database(), provider_id='ct71-provider-'+self.formal.name,
                     environment=copy.deepcopy(cfg['environment']), purpose='formal',
                     policy=ct40.ext('provider-policy'), clock=copy.deepcopy(cfg['clock']),
                     epoch=cfg['epoch'], inputs=v.p.contract_inputs(),
                     test_context=copy.deepcopy(cfg['test_context']))
        self.provider = v.Model('provider', b.cfg)
        b.m = self.provider.native()
        b.seq = 0
        b.instance_seq = 0 if self.formal.name=='leaf' else 100
        b.configuration = None
        self.provider_builder = b
        return b

    def configure(self):
        if self.provider is None:
            self.prepare_provider()
        row = self.provider_builder.configuration_row()
        native = self._native('provider')
        _, _, result = self.event('provider', 'configure', dict(
            configuration=row, previous_configuration=native._revision,
            previous_decision=native._configuration_head))
        assert self.provider_outcome(result) == 'active'
        return result

    def activate(self):
        native = self._native('provider')
        data = self.provider_builder.activate_data()
        _, _, result = self.event('provider', 'activate', data)
        assert self.provider_outcome(result) == 'active'
        return result
