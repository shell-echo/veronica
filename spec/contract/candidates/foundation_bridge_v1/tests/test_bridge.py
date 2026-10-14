"""Adversarial r27 boundary tests; upstream assertions remain unchanged."""
import copy
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import validate_bridge as b


class BridgeTests(unittest.TestCase):
    def composition(self):
        data = b.fixture_input(b.composition)
        return data, b.CompositionSnapshot(data['context'], b.CompositionSchemas(), b.CompositionCatalog())

    def applicability(self):
        data = b.fixture_input(b.applicability)
        return data, b.ApplicabilitySnapshot(data['context'], b.applicability.Schemas(), b.ApplicabilityCatalog())

    @staticmethod
    def case(data, identity):
        return copy.deepcopy(next(c['input'] for c in data['cases'] if c['id'] == identity))

    def reject(self, module, callback, code):
        with self.assertRaises(module.Rejection) as result: callback()
        self.assertEqual(result.exception.code, code)

    def test_exact_foundation_vectors(self):
        self.assertEqual(b.foundation_vectors(), {'CT01': 78, 'CT02': 57, 'CT03': 55, 'CT04': 56, 'CT05': 58})

    def test_explicit_comparison_not_global_conformance(self):
        result = b.compatibility()
        self.assertEqual(result['owner_rows_requiring_adapter'], ['Admission', 'Execution'])
        self.assertEqual(result['full_contract_conformance'], 'unresolved')
        self.assertFalse(result['platform_gate']); self.assertFalse(result['public_compatibility'])

    def test_runtime_catalog_does_not_consult_r26(self):
        original = b.source
        def current_only(member, revision=b.R27):
            self.assertEqual(revision, b.R27)
            return original(member, revision)
        with patch.object(b, 'source', side_effect=current_only):
            b.SurfaceCatalog(); b.CompositionCatalog(); b.ApplicabilityCatalog()

    def test_old_catalogs_rejected(self):
        for mod, cls in ((b.surface,b.SurfaceCatalog),(b.composition,b.CompositionCatalog),(b.applicability,b.ApplicabilityCatalog)):
            self.reject(mod, lambda: cls(mod.expected_catalog()), 'source-projection-drift')

    def test_every_changed_owner_cell_is_preserved(self):
        catalog = b.CompositionCatalog()
        for key in ('Admission', 'Execution'):
            row = catalog.row('owners', key)
            data, model = self.composition()
            self.assertEqual(model.evaluate('rule', {'table':'owners','key':key,'row':row}), 'source-rule-preserved')
            for field in row:
                mutated = copy.deepcopy(row); mutated[field] += ' changed'
                self.reject(b.composition, lambda: model.evaluate('rule', {'table':'owners','key':key,'row':mutated}), 'source-rule')

    def test_old_owner_rows_fail_at_new_consumer(self):
        _, model = self.composition()
        old = b.composition.Catalog(b.composition.expected_catalog())
        for key in ('Admission', 'Execution'):
            self.reject(b.composition, lambda: model.evaluate('rule', {'table':'owners','key':key,'row':old.row('owners',key)}), 'source-rule')

    def test_catalog_values_detached(self):
        cat = b.CompositionCatalog(); row = cat.row('owners','Execution'); row.clear()
        self.assertEqual(cat.row('owners','Execution')['Sole authoritative writer'], b.OWNERS['Execution'])
        app = b.ApplicabilityCatalog(); section = app.section('targets'); section.clear()
        self.assertEqual(app.section('targets')['id'], 'targets')

    def test_execution_publication_accepts_only_bp01(self):
        data, model = self.composition()
        good = next(c['input'] for c in data['cases'] if c['check']=='publication' and c['expected']['outcome']=='pass')
        self.assertEqual(model.evaluate('publication',good), 'publication-grouping-consistent')
        for field in ('source_writer','outbox_writer'):
            for wrong in ('Execution Authority', b.OWNERS['Admission'], 'Inbox Reliability Authority'):
                bad = copy.deepcopy(good); bad[field] = wrong
                self.reject(b.composition, lambda: model.evaluate('publication',bad), 'wrong-writer')

    def test_admission_publication_cannot_write_execution(self):
        data, _ = self.composition()
        good = copy.deepcopy(next(c['input'] for c in data['cases'] if c['check']=='publication' and c['expected']['outcome']=='pass'))
        data['context']['sources'][0]['context'] = 'Admission'
        model = b.CompositionSnapshot(data['context'], b.CompositionSchemas(), b.CompositionCatalog())
        good['source_writer'] = good['outbox_writer'] = b.OWNERS['Admission']
        self.assertEqual(model.evaluate('publication', good), 'publication-grouping-consistent')
        for field in ('source_writer','outbox_writer'):
            bad = copy.deepcopy(good); bad[field] = b.OWNERS['Execution']
            self.reject(b.composition, lambda: model.evaluate('publication',bad), 'wrong-writer')
        bad = copy.deepcopy(good); bad['outbox_transaction'] = 'different-owner-tx'
        self.reject(b.composition, lambda: model.evaluate('publication',bad), 'split-transaction')

    def test_admission_inbox_context_uses_bp03(self):
        data, _ = self.composition()
        good = copy.deepcopy(next(c['input'] for c in data['cases'] if c['check']=='inbox' and c['expected']['outcome']=='pass'))
        for row in data['context']['sources']:
            if row['context']=='Context and Workspace': row['context']='Admission'
        for row in data['context']['messages']: row['consumer_context']='Admission'
        good['message']['consumer_context']='Admission'
        for field in ('receipt_writer','successor_writer','watermark_writer'): good[field]=b.OWNERS['Admission']
        model=b.CompositionSnapshot(data['context'], b.CompositionSchemas(), b.CompositionCatalog())
        self.assertEqual(model.evaluate('inbox',good),'existing-receipt-preserved')
        for field in ('receipt_writer','successor_writer','watermark_writer'):
            bad=copy.deepcopy(good);bad[field]=b.OWNERS['Execution']
            self.reject(b.composition,lambda:model.evaluate('inbox',bad),'wrong-writer')

    def test_unknown_context_or_extra_state_fields_rejected(self):
        data, _ = self.composition()
        for change in ('unknown-context','extra-state'):
            bad = copy.deepcopy(data['context'])
            if change=='unknown-context': bad['sources'][0]['context']='BP03 writes all'
            else: bad['sources'][0]['workorder_state']='open'
            self.reject(b.composition,lambda:b.CompositionSnapshot(bad,b.CompositionSchemas(),b.CompositionCatalog()),'schema')

    def test_r27_declaration_with_same_member_digest_required(self):
        data, model = self.applicability()
        good = self.case(data,'accepted-zero-targets')
        self.assertEqual(model.evaluate('baseline',good),'zero-extension-members-kernel-obligations-retained')
        bad = copy.deepcopy(good); bad['target_declaration']=copy.deepcopy(b.applicability.TARGET_DECLARATION)
        self.assertEqual(good['target_declaration']['source_digest'],bad['target_declaration']['source_digest'])
        self.reject(b.applicability, lambda:model.evaluate('baseline',bad),'target-declaration-binding')

    def test_target_declaration_wrong_alias_member_digest(self):
        data, model = self.applicability(); good=self.case(data,'accepted-zero-targets')
        for field, value in (('blueprint_revision','latest'),('member','00_ARCHITECTURE_BASELINE.md'),('source_digest','sha256:'+'0'*64)):
            bad=copy.deepcopy(good);bad['target_declaration'][field]=value
            self.reject(b.applicability,lambda:model.evaluate('baseline',bad),'target-declaration-binding')

    def test_every_kernel_obligation_retained(self):
        data, model=self.applicability();good=self.case(data,'accepted-zero-targets')
        for index in range(7):
            bad=copy.deepcopy(good);bad['kernel_obligations'][index]['classification']='unresolved'
            self.reject(b.applicability,lambda:model.evaluate('baseline',bad),'applicability-unresolved')
        bad=copy.deepcopy(good);bad['kernel_obligations'].reverse()
        self.reject(b.applicability,lambda:model.evaluate('baseline',bad),'kernel-obligation-closure')

    def test_fixture_translation_does_not_mutate_old_declarations(self):
        before=b.applicability.common.read_json(b.applicability.ROOT/'fixtures/boundaries.json')
        data=b.fixture_input(b.applicability)
        self.assertNotEqual(before,data)
        self.assertEqual(before,b.applicability.common.read_json(b.applicability.ROOT/'fixtures/boundaries.json'))
        self.assertEqual(b.applicability.TARGET_DECLARATION['blueprint_revision'],b.R26)
        self.assertEqual(b.composition.OWNERS['Execution'],'Execution Authority')
        with self.assertRaises(ValueError): b.fixture_input(object())

    def test_actual_admission_creation_failure_and_replay(self):
        result=b.admission_consumer()
        self.assertEqual(result['tests'],14)
        self.assertEqual(result['creation_boundary_tests'],13)
        self.assertEqual(result['admission_only_tests'],1)
        self.assertFalse(result['durable_atomicity'])

    def test_directory_closure_stops_before_unexpected_tree(self):
        scratch=b.launcher.REPO/'plans/contract_foundation/.checks'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct57-tree-',dir=scratch) as directory:
            root=Path(directory); (root/'known').write_text('fixture')
            b.closed_tree(root, {'known'})
            (root/'unexpected').mkdir()
            (root/'unexpected'/'deeper').mkdir()
            real_scandir=b.os.scandir
            def bounded_scan(path):
                self.assertEqual(Path(path),root)
                return real_scandir(path)
            with patch.object(b.os,'scandir',side_effect=bounded_scan):
                with self.assertRaisesRegex(ValueError,'upstream-closure'):
                    b.closed_tree(root, {'known'})

    def test_directory_closure_missing_and_linked_entries(self):
        scratch=b.launcher.REPO/'plans/contract_foundation/.checks'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct57-tree-',dir=scratch) as directory:
            root=Path(directory);(root/'schemas').mkdir();(root/'schemas'/'known').write_text('fixture')
            b.closed_tree(root, {'schemas/known'})
            with self.assertRaisesRegex(ValueError,'upstream-closure'):
                b.closed_tree(root, {'schemas/known','missing'})
            (root/'schemas'/'known').unlink();(root/'schemas'/'known').symlink_to(root/'schemas')
            with self.assertRaisesRegex(ValueError,'upstream-link'):
                b.closed_tree(root, {'schemas/known'})

    def test_bridge_offline(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            b.compatibility(); b.foundation_vectors(); b.admission_consumer()

    def test_upstream_byte_and_path_drift_rejected(self):
        scratch=b.launcher.REPO/'plans/contract_foundation/.checks'
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct57-input-',dir=scratch) as directory:
            p=Path(directory)/'input';p.write_bytes(b'changed')
            with self.assertRaises(RuntimeError): b.launcher.checked(p,'0'*64)
            q=Path(directory)/'link';q.symlink_to(p)
            with self.assertRaises(RuntimeError): b.launcher.checked(q,'0'*64)
            p.write_bytes(b'x'*(1024*1024+1))
            with self.assertRaises(RuntimeError): b.launcher.checked(p,'0'*64)

    def test_unisolated_start_rejected_before_import(self):
        # Deliberately adversarial child omits -I to test fail-closed entry.
        # Use trusted interpreter; -S/-B still prevent site imports/writes.
        result=subprocess.run([sys.executable,'-S','-B',str(b.ROOT/'validate_bridge.py'),'--self-test'],
                              capture_output=True,env={'PATH':'/usr/bin:/bin'})
        self.assertNotEqual(result.returncode,0)
        self.assertIn(b'Use CT57 run.py',result.stderr)


if __name__ == '__main__': unittest.main()
