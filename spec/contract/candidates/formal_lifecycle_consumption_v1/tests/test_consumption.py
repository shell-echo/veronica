"""CT68 composed CT67 -> CT39 -> CT40 finite lifecycle chains."""
import unittest

import validate_formal_lifecycle as v
from fixtures import Harness, shared_base, shared_ready


class FormalLifecycleConsumptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = shared_base()

    def test_actual_internal_module_to_package_provider_chain(self):
        h = shared_ready()
        installed, used, configured, activated = h.chain_results
        self.assertEqual(h.module_outcome(installed), 'installed')
        native_module = h.mod.native()
        installation = native_module.resolve(native_module._installed)
        self.assertEqual(installation['admission'], h.admission)
        self.assertEqual(installation['binding']['package'], h.formal.native_package['ref'])
        self.assertEqual(installation['binding']['contract'],
                         h.formal.native_definition['payload']['contract_interfaces'][0])
        self.assertEqual(h.module_outcome(used), 'usable')
        self.assertEqual(h.provider_outcome(configured), 'active')
        provider_native = h.provider.native()
        config = provider_native.resolve(provider_native._configuration)
        self.assertEqual(config['profiles'], [h.provider_builder.surface])
        self.assertEqual(config['deployment']['package'], installation['binding']['package'])
        self.assertEqual(config['deployment']['contract'], installation['binding']['contract'])
        self.assertEqual(provider_native.resolve(provider_native._configuration_head)['admission'],
                         h.admission)
        self.assertEqual(h.provider_outcome(activated), 'active')
        provider_native = h.provider.native()
        activation = provider_native.resolve(provider_native._activation)
        self.assertEqual(activation['admission'], h.admission)
        self.assertEqual(activation['configuration'], provider_native._configuration)
        self.assertEqual(activation['binding'], h.provider_builder.binding)
        self.assertEqual(h.formal.module_document['content']['public_profiles'], [])
        self.assertEqual(len(h.formal.native_definition['payload']['surfaces']), 1)
        for result, flags in ((installed, v.m.NO_GRANTS), (used, v.m.NO_GRANTS),
                              (configured, v.p.NO_GRANTS), (activated, v.p.NO_GRANTS)):
            for key in flags:
                self.assertFalse(result[key], key)

    def test_missing_current_formal_proof_blocks_install_without_erasing_registration(self):
        h = Harness(self.base)
        target = h.mod_builder.binding()
        e = h._envelope('module', 'begin', dict(operation='install', target=target,
                                              old=None, rollback_target=None,
                                              old_installation=None))
        before = h.mod.history()
        observed = h.mod.observe(e, formal=None)
        result = h.mod.apply(e, observed['ref'], formal=None)
        self.assertEqual(h.module_outcome(result), 'unresolved')
        self.assertIsNone(h.mod.native()._installed)
        self.assertIsNone(h.mod.native()._pending)
        self.assertEqual(h.mod.history()[:len(before)], before)
        self.assertGreater(len(h.mod.history()), len(before))

    def test_independent_module_security_refusal_does_not_become_installation(self):
        h = Harness(self.base)
        target = h.mod_builder.binding()
        e = h._envelope('module', 'begin', dict(operation='install', target=target,
                                              old=None, rollback_target=None,
                                              old_installation=None),
                        outcomes={'security': 'refuse'})
        formal = h._formal_bundle('module', h.mod.config['native'], e)
        observed = h.mod.observe(e, formal=formal)
        result = h.mod.apply(e, observed['ref'], formal=formal)
        self.assertEqual(h.module_outcome(result), 'denied')
        self.assertIsNone(h.mod.native()._installed)
        self.assertIsNone(h.mod.native()._pending)


if __name__ == '__main__':
    unittest.main()
