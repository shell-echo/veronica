import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import adapter,fixtures,host,lease,reference,run


class Direct:
    def __init__(self): self.state=None
    def call(self,q): self.state,r=lease.step(self.state,q);return r
    def crash(self):
        self.state=json.loads(json.dumps(self.state));return {'test_only':True}


class MatrixTests(unittest.TestCase):
    def test_two_models_cover_frozen_fixtures(self):
        for factory in (Direct,reference.Reference):
            values=fixtures.matrix(factory(),adapter.ModelResource(),'test-resource','/host/canary')
            self.assertEqual(set(run.reducer().REQUIRED_FIXTURES),{x['fixture'] for x in values})
            for x in values:
                if x['fixture'] in run.reducer().NEGATIVE_PRE_CLI_FIXTURES:
                    self.assertEqual(x['cli_invocations_before'],x['cli_invocations_after'])

    def test_forgery_for_every_authority_dimension(self):
        for factory in (Direct,reference.Reference):
            a=factory();g=a.call(dict(op='acquire',now=0,expected=0,resource='res',subject='subject',scope='scope'))['state']
            for key in ('resource','subject','scope','generation','token','head'):
                wrong=dict(g);wrong[key]='forged'
                self.assertFalse(a.call(dict(op='authorize',now=1,grant=wrong))['accepted'])
            self.assertFalse(a.call(dict(op='authorize',now=10,grant=g))['accepted'])

    def test_bad_generation_never_calls_resource(self):
        a=Direct();g=a.call(dict(op='acquire',now=0,expected=0,resource='res',subject='s',scope='s'))['state']
        r=adapter.ModelResource();r.create();before=r.cli_count
        self.assertFalse(adapter.operation(a,r,dict(g,generation=99),1)['accepted'])
        self.assertEqual(before,r.cli_count)

    def test_corrupt_reference_cannot_pass_matrix(self):
        class Broken(reference.Reference):
            def call(self,q):
                value=super().call(q)
                if q['op']=='authorize': value['accepted']=True
                return value
        with self.assertRaises(AssertionError): fixtures.matrix(Broken(),adapter.ModelResource(),'r','/canary')

    def record(self):
        rows=[]
        for family in run.CANDIDATES:
            for i in range(3):
                available=family in ('apple-container','t6-reference-harness')
                obs=fixtures.matrix(Direct(),adapter.ModelResource(),'r','/canary') if available else [dict(fixture=x) for x in run.reducer().REQUIRED_FIXTURES]
                rows.append(dict(family=family,index=i,run_id='t6-'+family+'-'+str(i),candidate_available=available,
                                 outcome='pass' if available else 'unknown',observations=obs))
        return dict(errors=[],cleanup=True,runs=rows)

    def test_baseline_positive_and_unavailable_families(self): self.assertEqual('pass',run.reduce_result(self.record()))
    def test_missing_duplicate_identity_and_unknown_do_not_pass(self):
        for mode in range(5):
            r=self.record()
            if mode==0:r['runs'].pop()
            elif mode==1:r['runs'][1]['run_id']=r['runs'][0]['run_id']
            elif mode==2:r['runs'][0]['outcome']='unknown'
            elif mode==3:r['cleanup']=False
            else:r['errors']=['unproven']
            self.assertEqual('unknown',run.reduce_result(r))
    def test_incomplete_fixture_does_not_pass(self):
        r=self.record();r['runs'][0]['observations'].pop();self.assertEqual('unknown',run.reduce_result(r))
    def test_precli_bypass_rejected_by_baseline(self):
        r=self.record();o=next(x for x in r['runs'][0]['observations'] if x['fixture']=='stale-token-after-renew')
        o['cli_invocations_after']+=1
        with self.assertRaises(ValueError):run.reduce_result(r)


class OwnershipTests(unittest.TestCase):
    def test_wrong_label_never_deletes(self):
        class Fake:
            ids={'mine'}
            def listing(self):return [dict(id='mine',configuration=dict(id='mine',labels={host.LABEL:'foreign'}))]
            def cli(self,*a,**k):raise AssertionError('must not mutate')
        a=adapter.Apple(Fake(),'mine','token',Path('/unused'),'x')
        with self.assertRaisesRegex(RuntimeError,'ownership'): a.destroy(cleanup=True)
    def test_unregistered_mutation_is_refused_before_spawn(self):
        h=object.__new__(host.Host);h.ids={'mine'}
        with self.assertRaises(ValueError):h.cli(['delete','foreign'],mutate_id='foreign')
    def test_uncertain_absence_bundle_still_present_not_absent(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            a=adapter.Apple(None,'mine','token',Path('/unused'),'x');a.bundle=Path(d)
            with patch.object(a,'owned',return_value=None): self.assertFalse(a.absent())
    def test_credential_wrong_scope_has_no_cli(self):
        a=adapter.Apple(None,'mine','token',Path('/unused'),'x')
        self.assertFalse(a.credential('wrong')['accepted'])


class BoundaryTests(unittest.TestCase):
    def test_static_elf_rejects_dynamic_and_other_arch(self):
        b=bytearray(120);b[:6]=b'\x7fELF\x02\x01';struct.pack_into('<H',b,18,183)
        struct.pack_into('<Q',b,32,64);struct.pack_into('<HH',b,54,56,1)
        host.check_elf(b)
        for value in (2,3):
            struct.pack_into('<I',b,64,value)
            with self.assertRaises(ValueError):host.check_elf(b)
        struct.pack_into('<I',b,64,1);struct.pack_into('<H',b,18,62)
        with self.assertRaises(ValueError):host.check_elf(b)
    def test_tool_tree_drift_and_symlink(self):
        with tempfile.TemporaryDirectory(prefix='.tf00-remaining-test-',dir=run.BASE) as d:
            p=Path(d);(p/'a').write_text('a');before=host.tree_digest(p);(p/'a').write_text('b')
            self.assertNotEqual(before,host.tree_digest(p));(p/'link').symlink_to('a')
            with self.assertRaises(ValueError):host.tree_digest(p)
    def test_terminal_expiration_is_not_an_exception(self):
        with self.assertRaises(run.TerminalTimeout):run.terminal_expired(None,None)
        self.assertFalse(issubclass(run.TerminalTimeout,Exception))
    def test_raw_precedes_reduction_and_failure_stays_unknown(self):
        order=[]
        with patch.object(run.signal,'signal'),patch.object(run.signal,'setitimer'),patch.object(run.terminal,'exclusive_json',side_effect=lambda p,v:order.append((p.name,copy.deepcopy(v)))),patch.object(run,'reduce_result',side_effect=ValueError('bad')):
            r=dict(errors=[],cleanup=False,runs=[])
            self.assertEqual(2,run.finish(r,None,None,[],[],None,None))
        self.assertEqual(['OBSERVATION.json','RESULT.json'],[x[0] for x in order]);self.assertEqual('unknown',order[-1][1]['proposed_T6'])

if __name__=='__main__':unittest.main()
