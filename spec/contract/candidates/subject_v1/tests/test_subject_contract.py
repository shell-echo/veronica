"""CT49 finite typed subject and physical package contract assertions."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import validate_subject as v

c=v.c
TEMP_ROOT=v.launcher.REPO/'plans/contract_foundation/.checks/ct49-fixtures'
BRANCHES=tuple(v.BRANCH_OWNERS)


def source(kind,name='one',revision='1'):
    return dict(kind=kind,owner='fixture.'+kind,id=name,revision=revision,
                digest=c.digest(['ct49.source',kind,name,revision]))


class Builder:
    def __init__(self):
        TEMP_ROOT.mkdir(parents=True,exist_ok=True)
        self.temporary=tempfile.TemporaryDirectory(prefix='subject-',dir=TEMP_ROOT)
        self.path=Path(self.temporary.name)
        self.schemas=v.Schemas();self.documents={};self.references={};self.binary={};self.all_documents={}
        self._build()

    def __enter__(self):return self
    def __exit__(self,*_):self.temporary.cleanup()

    def member(self,role,name):
        raw=('ct49 '+role+' '+name+'\n').encode('utf-8')
        digest=v.digest_bytes(raw);path=v.member_path(role,digest)
        self.binary[path]=raw
        return dict(role=role,path=path,digest=digest,length=len(raw))

    def add(self,branch,content):
        doc=v.make_subject(branch,branch.lower(),content,schemas=self.schemas)
        self.documents[branch]=doc;self.references[branch]=v.subject_ref(doc,self.schemas)
        self.all_documents[v.ref_key(self.references[branch])]=doc
        return self.references[branch]

    def add_extra(self,branch,identity,content):
        doc=v.make_subject(branch,identity,content,schemas=self.schemas)
        reference=v.subject_ref(doc,self.schemas)
        self.all_documents[v.ref_key(reference)]=doc
        return reference

    def _build(self):
        contract=self.add('ContractRevision',dict(blueprint=v.blueprint(),
            members=v.ordered([self.member(role,'contract') for role in ('schema','fixture','conformance')]),
            compatibility=source('contract-compatibility-revision'),
            encoding=source('contract-encoding-revision')))
        locked=source('locked-dependency')
        lock=self.add('ApplicationDependencyLockRevision',dict(contract=contract,
            platform=source('platform-revision'),toolchain=source('toolchain-revision'),
            dependencies=[dict(ref=locked,category='package',artifact=self.member('dependency','package'),
                requires=[],license=source('license-review'),security=source('security-review'),
                integrity=source('integrity-review'),upgrade=source('upgrade-decision'),
                exit=source('exit-decision'))]))
        component=source('component-revision');interface=source('interface-revision')
        baseline=self.add('ApplicationBaselineRevision',dict(contract=contract,dependency_lock=lock,
            implementation=self.member('implementation','application'),
            build_output=self.member('build-output','application'),
            components=[dict(component=component,artifact=self.member('component','application'),
                interfaces=[interface])],operating_profiles=[source('operating-profile')]))
        integration=self.add('PlatformIntegrationRevision',dict(baseline=baseline,
            components=[component],composition=source('component-composition'),interfaces=[interface],
            configurations=[source('configuration-revision')],
            state_compatibility=source('state-compatibility'),
            migration_compatibility=source('migration-compatibility')))
        extension=self.add('ExtensionQualificationSubjectRevision',dict(contract=contract,
            target_declaration=v.target_declaration(),qualified_candidates=[]))
        kernel=self.add('KernelBaselineRevision',dict(blueprint=v.blueprint(),contract=contract,
            dependency_lock=lock,baseline=baseline,integration=integration,extensions=extension,
            target_declaration=v.target_declaration(),qualified_candidates=[],
            support=source('support-policy'),upgrade=source('upgrade-policy'),
            retirement=source('retirement-policy'),witnesses=[source('witness-revision')],
            applicability=[source('witness-applicability')],profiles={
                name:source(kind) for name,kind in (
                    ('reliability-profile','reliability-profile'),('security-policy','security-policy'),
                    ('data-policy','data-policy'),('authorization-policy','authorization-policy'),
                    ('compatibility-policy','compatibility-policy'))},
            runtime_classes=[source('runtime-class')],environment_classes=[source('environment-class')]))
        freeze=source('kernel-freeze-decision');environment=source('environment-revision')
        activation=dict(ref=source('formal-activation-set'),members=[source('formal-activation')])
        self.add('ModulePackageRevision',dict(kernel=kernel,freeze=freeze,contract=contract,
            definition=source('module-definition'),package=[self.member('module-package','module')],
            dependencies=[],public_profiles=[],support=source('support-policy'),
            test_scope=source('module-test-scope'),formal_scope=None))
        deployment=self.add('DeploymentRevision',dict(kernel=kernel,freeze=freeze,application=baseline,
            environment=environment,formal_activation=activation,workload=source('target-workload'),
            scope=source('deployment-scope'),configurations=[source('configuration-revision')],
            resources=[source('resource-class')],failure_domains=[source('failure-domain')],
            rollback=source('rollback-policy'),operations=source('operational-owner')))
        self.add('EvaluationSubjectRevision',dict(deployment=deployment,environment=environment,
            formal_activation=copy.deepcopy(activation),profile=source('evaluation-profile'),
            dataset=source('evaluation-dataset'),fixture=source('evaluation-fixture'),
            evaluator=source('evaluator-definition'),model=source('model-revision'),
            prompt=source('prompt-revision'),execution_coverage=[source('evaluation-execution')]))

    def closure(self,reference):
        selected={}
        def visit(ref):
            key=v.ref_key(ref)
            if key in selected:return
            document=self.all_documents[key];selected[key]=document
            for child in v.refs(document['content'],True):visit(child)
        visit(reference);return selected

    def materialize(self,branch):
        return self.materialize_reference(self.references[branch])

    def materialize_reference(self,reference):
        selected=self.closure(reference)
        references=v.ordered([v.subject_ref(doc,self.schemas) for doc in selected.values()])
        sources={v.ref_key(r):r for doc in selected.values() for r in v.refs(doc['content'],False)}
        context=dict(format='ct49-protected-cut-v1',root=reference,
            subjects=v.ordered([dict(ref=r,disposition='current') for r in references]),
            sources=v.ordered([dict(ref=r,disposition='current') for r in sources.values()]))
        index=dict(format='ct49-package-v1',root=reference,subjects=references)
        written={'index.json':c.common.canonical_json(index)}
        for doc in selected.values():
            written[v.subject_path(v.subject_ref(doc,self.schemas))]=v.canonical_subject(doc,self.schemas)
            for member in v.members(doc['content']):written[member['path']]=self.binary[member['path']]
        for name,raw in written.items():
            path=self.path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        return context,written

    def resolve(self,branch,context=None):
        if context is None:context,_=self.materialize(branch)
        return v.resolve(str(self.path),self.references[branch],context)

    def rewrite_root(self,branch,context,mutate):
        """Re-sign on-disk bytes without asking make_subject to pre-reject a negative."""
        old=copy.deepcopy(self.references[branch]);doc=copy.deepcopy(self.documents[branch])
        mutate(doc);raw=c.common.canonical_json(doc)
        identity=doc['identity']
        new=dict(branch=doc['branch'],owner=identity['owner'],id=identity['id'],
            revision=identity['revision'],digest=v.digest_bytes(raw))
        (self.path/v.subject_path(old)).unlink()
        leaf=self.path/v.subject_path(new);leaf.parent.mkdir(parents=True,exist_ok=True)
        leaf.write_bytes(raw)
        index=c.common.parse_json((self.path/'index.json').read_bytes())
        index['root']=new;index['subjects']=v.ordered([new if r==old else r for r in index['subjects']])
        (self.path/'index.json').write_bytes(c.common.canonical_json(index))
        context=copy.deepcopy(context);context['root']=new
        context['subjects']=v.ordered([dict(ref=new,disposition='current') if row['ref']==old else row
            for row in context['subjects']])
        return new,context


class SubjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):v.check_source()

    def test_contract_revision_content(self):self._positive('ContractRevision')
    def test_dependency_lock_content(self):self._positive('ApplicationDependencyLockRevision')
    def test_application_baseline_content(self):self._positive('ApplicationBaselineRevision')
    def test_platform_integration_content(self):self._positive('PlatformIntegrationRevision')
    def test_extension_qualification_content(self):self._positive('ExtensionQualificationSubjectRevision')
    def test_kernel_baseline_content(self):self._positive('KernelBaselineRevision')
    def test_module_package_content(self):self._positive('ModulePackageRevision')
    def test_deployment_content(self):self._positive('DeploymentRevision')
    def test_evaluation_subject_content(self):self._positive('EvaluationSubjectRevision')

    def _positive(self,branch):
        with Builder() as b:
            cut,written=b.materialize(branch)
            result=b.resolve(branch,cut)
            self.assertEqual(result['subject'],b.references[branch])
            self.assertEqual(result['subject_count'],len(cut['subjects']))
            self.assertEqual(result['member_count'],len([x for x in written if x.startswith('members/')]))
            self.assertTrue(result['content_resolved'])
            self.assertTrue(result['protected_current_cut'])
            self.assertEqual(result['applicability'],'unresolved')
            self.assertTrue(all(result[k] is False for k in v.NO_GRANTS))
            self.assertNotIn('Git',str(result))

    def reject(self,b,branch,cut,code=None,reference=None,path=None):
        with self.assertRaises(v.Rejection) as caught:
            v.resolve(str(path or b.path),reference or b.references[branch],cut)
        if code is not None:self.assertEqual(caught.exception.code,code)

    def test_contract_complete_adr_and_three_member_roles(self):
        blueprint=v.blueprint()
        self.assertEqual(len(blueprint['adrs']),56)
        self.assertEqual([x['id'] for x in blueprint['adrs']],sorted(x['id'] for x in blueprint['adrs']))
        with Builder() as b:
            p=copy.deepcopy(b.documents['ContractRevision']['content'])
            self.assertEqual({x['role'] for x in p['members']},{'schema','fixture','conformance'})
            p['blueprint']['adrs'][0]['digest']=v.digest_bytes(b'not accepted')
            with self.assertRaises(v.Rejection) as caught:v.make_subject('ContractRevision','bad-adr',p,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'accepted-blueprint-adrs')
            p=copy.deepcopy(b.documents['ContractRevision']['content'])
            fixture=next(x for x in p['members'] if x['role']=='fixture')
            fixture['role']='schema'
            p['members']=v.ordered(p['members'])
            with self.assertRaises(v.Rejection) as caught:v.make_subject('ContractRevision','bad-member',p,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'contract-members')

    def test_unknown_branches_git_environment_and_extra_fields(self):
        for branch in ('GitCommit','EnvironmentRevision','GateResult','UnknownSubject'):
            with self.subTest(branch=branch):
                with self.assertRaises(v.Rejection) as caught:v.make_subject(branch,'invalid',{})
                self.assertEqual(caught.exception.code,'unknown-branch')
        with Builder() as b:
            content=copy.deepcopy(b.documents['KernelBaselineRevision']['content'])
            content['freeze_decision']=source('kernel-freeze-decision')
            with self.assertRaises(v.Rejection) as caught:
                v.make_subject('KernelBaselineRevision','not-own-result',content,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'schema')
            bad=copy.deepcopy(b.documents['ContractRevision']);bad['content']['git_commit']='deadbeef'
            with self.assertRaises(v.Rejection) as caught:v.canonical_subject(bad,b.schemas)
            self.assertEqual(caught.exception.code,'schema')

    def test_owner_id_revision_and_branch_domain_digests(self):
        with Builder() as b:
            contract=copy.deepcopy(b.documents['ContractRevision'])
            raw=v.canonical_subject(contract,b.schemas)
            self.assertEqual(v.subject_ref(contract,b.schemas)['digest'],v.digest_bytes(raw))
            for edit in (lambda d:d['identity'].update(owner='Git'),
                         lambda d:d['identity'].update(id='current'),
                         lambda d:d['identity'].update(revision='1\n'),
                         lambda d:d.update(branch='EnvironmentRevision')):
                with self.subTest(edit=str(edit)):
                    changed=copy.deepcopy(contract);edit(changed)
                    with self.assertRaises(v.Rejection):v.canonical_subject(changed,b.schemas)
            different=copy.deepcopy(contract);different['identity']['id']='contract-two'
            self.assertNotEqual(v.subject_ref(different,b.schemas)['digest'],v.subject_ref(contract,b.schemas)['digest'])

    def test_dependency_dag_rejects_cycle_and_unclosed_requirement(self):
        with Builder() as b:
            original=copy.deepcopy(b.documents['ApplicationDependencyLockRevision']['content'])
            row=original['dependencies'][0]
            row['requires']=[row['ref']]
            with self.assertRaises(v.Rejection) as caught:
                v.make_subject('ApplicationDependencyLockRevision','cyclic',original,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'dependency-closure-cycle')
            original=copy.deepcopy(b.documents['ApplicationDependencyLockRevision']['content'])
            original['dependencies'][0]['requires']=[source('locked-dependency','missing')]
            with self.assertRaises(v.Rejection) as caught:
                v.make_subject('ApplicationDependencyLockRevision','unclosed',original,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'dependency-reference')

    def test_zero_public_targets_and_no_waiver(self):
        with Builder() as b:
            self.assertEqual(b.documents['ExtensionQualificationSubjectRevision']['content']['target_declaration'],v.target_declaration())
            self.assertEqual(b.documents['KernelBaselineRevision']['content']['qualified_candidates'],[])
            self.assertEqual(b.documents['ModulePackageRevision']['content']['public_profiles'],[])
            p=copy.deepcopy(b.documents['ExtensionQualificationSubjectRevision']['content'])
            p['qualified_candidates']=[source('qualified-extension-candidate')]
            with self.assertRaises(v.Rejection) as caught:
                v.make_subject('ExtensionQualificationSubjectRevision','invented-target',p,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'unsupported-public-target')
            p=copy.deepcopy(b.documents['ModulePackageRevision']['content'])
            p['public_profiles']=[source('profile-revision')]
            with self.assertRaises(v.Rejection) as caught:
                v.make_subject('ModulePackageRevision','invented-profile',p,schemas=b.schemas)
            self.assertEqual(caught.exception.code,'unsupported-public-target')

    def test_integration_kernel_and_evaluation_exact_composition(self):
        for branch,edit,code in (
            ('PlatformIntegrationRevision',lambda d:d['content'].update(components=[source('component-revision','wrong')]),'integration-components'),
            ('KernelBaselineRevision',lambda d:d['content'].update(qualified_candidates=[source('qualified-extension-candidate')]),'kernel-targets'),
            ('EvaluationSubjectRevision',lambda d:d['content'].update(environment=source('environment-revision','wrong')),'evaluation-deployment-inputs')):
            with self.subTest(branch=branch):
                with Builder() as b:
                    cut,_=b.materialize(branch)
                    new,cut=b.rewrite_root(branch,cut,edit)
                    self.reject(b,branch,cut,code,reference=new)

    def test_baseline_contract_must_equal_dependency_lock_contract(self):
        with Builder() as b:
            other=b.add_extra('ContractRevision','contract-two',
                copy.deepcopy(b.documents['ContractRevision']['content']))
            content=copy.deepcopy(b.documents['ApplicationBaselineRevision']['content'])
            content['contract']=other
            baseline=b.add_extra('ApplicationBaselineRevision','baseline-two',content)
            cut,_=b.materialize_reference(baseline)
            self.reject(b,'ApplicationBaselineRevision',cut,'baseline-contract',reference=baseline)

    def test_protected_freeze_is_external_and_no_future_kernel_result(self):
        with Builder() as b:
            kernel=b.documents['KernelBaselineRevision']['content']
            self.assertNotIn('freeze',kernel)
            self.assertEqual(b.documents['ModulePackageRevision']['content']['freeze'],
                             b.documents['DeploymentRevision']['content']['freeze'])
            module=b.documents['ModulePackageRevision']['content']
            self.assertEqual(module['contract'],kernel['contract'])
            self.assertEqual(module['public_profiles'],[])

    def test_source_current_cut_missing_revoked_unknown_and_conflicting(self):
        for change,code in (
            (lambda cut:cut['sources'].pop(),'current-closure'),
            (lambda cut:cut['sources'][0].update(disposition='revoked'),'current-input'),
            (lambda cut:cut['sources'][0].update(disposition='unknown'),'current-input'),
            (lambda cut:cut['sources'].append(copy.deepcopy(cut['sources'][0])),'ordered-unique')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize('EvaluationSubjectRevision');change(cut)
                    cut['sources']=v.ordered(cut['sources'])
                    self.reject(b,'EvaluationSubjectRevision',cut,code)

    def test_subject_current_cut_missing_and_revoked(self):
        for change,code in (
            (lambda cut:cut['subjects'].pop(),'current-closure'),
            (lambda cut:cut['subjects'][0].update(disposition='revoked'),'current-input')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize('KernelBaselineRevision');change(cut)
                    cut['subjects']=v.ordered(cut['subjects'])
                    self.reject(b,'KernelBaselineRevision',cut,code)

    def test_canonical_index_subject_and_exact_ref_digest(self):
        for change,code in (
            (lambda b,cut:(b.path/'index.json').write_text(json.dumps(c.common.parse_json((b.path/'index.json').read_bytes()))),'canonical-index'),
            (lambda b,cut:(b.path/v.subject_path(b.references['ContractRevision'])).write_bytes(
                (b.path/v.subject_path(b.references['ContractRevision'])).read_bytes()+b'\n'),'canonical-subject')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize('ContractRevision');change(b,cut)
                    self.reject(b,'ContractRevision',cut,code)
        with Builder() as b:
            cut,_=b.materialize('ContractRevision')
            forged=copy.deepcopy(b.references['ContractRevision']);forged['digest']=b.references['ApplicationBaselineRevision']['digest']
            self.reject(b,'ContractRevision',cut,'selected-subject',reference=forged)

    def test_member_length_hash_and_layout_are_exact(self):
        for mutation,code in (
            (lambda path:path.write_bytes(b'X'+path.read_bytes()[1:]),'member-integrity'),
            (lambda path:path.write_bytes(path.read_bytes()[:-1]),'member-integrity')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize('ContractRevision')
                    member=b.documents['ContractRevision']['content']['members'][0]
                    mutation(b.path/member['path']);self.reject(b,'ContractRevision',cut,code)
        with Builder() as b:
            cut,_=b.materialize('ContractRevision')
            member=b.documents['ContractRevision']['content']['members'][0]
            alternate='members/schema/'+'0'*64+'.bin'
            new,cut=b.rewrite_root('ContractRevision',cut,
                lambda d:d['content']['members'][0].update(path=alternate))
            self.reject(b,'ContractRevision',cut,'member-layout',reference=new)

    def test_missing_or_extra_files_cannot_hide_in_package(self):
        for mutation,code in (
            (lambda b:(b.path/v.subject_path(b.references['ContractRevision'])).unlink(),'member-path'),
            (lambda b:(b.path/'junk.bin').write_bytes(b'junk'),'physical-closure')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize('ContractRevision');mutation(b)
                    self.reject(b,'ContractRevision',cut,code)

    def test_symlink_ancestor_leaf_and_directory_are_rejected(self):
        for level in ('ancestor','leaf','directory'):
            with self.subTest(level=level):
                with Builder() as b:
                    cut,_=b.materialize('ContractRevision')
                    if level=='ancestor':
                        link=b.path.with_name(b.path.name+'-alias');link.symlink_to(b.path,target_is_directory=True)
                        try:self.reject(b,'ContractRevision',cut,'filesystem-rejection',path=link)
                        finally:link.unlink()
                    elif level=='leaf':
                        original=b.path/'index.json';saved=b.path/'saved-index';original.rename(saved)
                        original.symlink_to(saved.name)
                        self.reject(b,'ContractRevision',cut,'nonregular-path')
                    else:
                        original=b.path/'subjects';saved=b.path/'saved-subjects';original.rename(saved)
                        original.symlink_to(saved.name,target_is_directory=True)
                        self.reject(b,'ContractRevision',cut,'nonregular-path')

    def test_package_path_requires_absolute_nontraversing_location(self):
        with Builder() as b:
            cut,_=b.materialize('ContractRevision')
            self.reject(b,'ContractRevision',cut,'absolute-package-path',
                path=b.path.relative_to(v.launcher.REPO))
            self.reject(b,'ContractRevision',cut,'package-path',
                path=str(b.path/'..'/'not-selected'))

    def test_hardlink_and_extra_layout_are_rejected(self):
        with Builder() as b:
            cut,_=b.materialize('ContractRevision')
            os.link(b.path/'index.json',b.path/'index-copy.json')
            self.reject(b,'ContractRevision',cut,'member-resource')

    def test_relocated_package_has_no_git_identity_dependency(self):
        with Builder() as b:
            cut,_=b.materialize('EvaluationSubjectRevision')
            second=Path(tempfile.mkdtemp(prefix='relocated-',dir=TEMP_ROOT))
            try:
                shutil.copytree(b.path,second/'package')
                self.assertFalse((second/'package/.git').exists())
                result=v.resolve(str(second/'package'),b.references['EvaluationSubjectRevision'],cut)
                self.assertTrue(result['content_resolved']);self.assertEqual(result['applicability'],'unresolved')
            finally:shutil.rmtree(second)

    def test_root_replacement_during_snapshot_is_rejected(self):
        with Builder() as b:
            _,written=b.materialize('ContractRevision')
            tree=v.SafeTree(str(b.path));moved=b.path.with_name(b.path.name+'-original')
            try:
                b.path.rename(moved);b.path.mkdir()
                with self.assertRaises(v.Rejection) as caught:tree.finish(written)
                self.assertEqual(caught.exception.code,'package-root-drift')
            finally:
                tree.close();b.path.rmdir();moved.rename(b.path)

    def test_directory_scan_stops_at_bounded_entry_count(self):
        with Builder() as b:
            b.materialize('ContractRevision')
            for i in range(520):(b.path/('extra-%03d'%i)).write_bytes(b'')
            original=v.os.scandir;count=[0]
            class Counted:
                def __init__(self,inner):self.inner=inner
                def __enter__(self):self.inner.__enter__();return self
                def __exit__(self,*args):return self.inner.__exit__(*args)
                def __iter__(self):return self
                def __next__(self):
                    item=next(self.inner);count[0]+=1;return item
            with patch.object(v.os,'scandir',side_effect=lambda fd:Counted(original(fd))):
                with self.assertRaises(v.Rejection) as caught:v.SafeTree(str(b.path))
            self.assertEqual(caught.exception.code,'file-count')
            self.assertLessEqual(count[0],513)

    def test_provenance_is_optional_and_does_not_change_subject_result(self):
        with Builder() as b:
            cut,_=b.materialize('KernelBaselineRevision')
            baseline=b.resolve('KernelBaselineRevision',cut)
            provenance=b.path/'provenance.json'
            provenance.write_bytes(b'outside-contract-provenance\n')
            self.assertEqual(b.resolve('KernelBaselineRevision',cut),baseline)
            provenance.write_bytes(b'changed provenance without authority\n')
            self.assertEqual(b.resolve('KernelBaselineRevision',cut),baseline)
            provenance.unlink()
            self.assertEqual(b.resolve('KernelBaselineRevision',cut),baseline)

    def test_all_nine_required_content_shapes_fail_with_resigned_missing_field(self):
        for branch in BRANCHES:
            with self.subTest(branch=branch):
                with Builder() as b:
                    cut,_=b.materialize(branch)
                    required=b.schemas.validator.schema['$defs'][branch]['properties']['content']['required'][0]
                    new,cut=b.rewrite_root(branch,cut,lambda d:d['content'].pop(required))
                    self.reject(b,branch,cut,'schema',reference=new)

    def test_cross_branch_and_self_result_cannot_be_substituted(self):
        with Builder() as b:
            cut,_=b.materialize('EvaluationSubjectRevision')
            new,cut=b.rewrite_root('EvaluationSubjectRevision',cut,
                lambda d:d['content'].update(deployment=b.references['ContractRevision']))
            self.reject(b,'EvaluationSubjectRevision',cut,'schema',reference=new)
        with Builder() as b:
            cut,_=b.materialize('DeploymentRevision')
            new,cut=b.rewrite_root('DeploymentRevision',cut,
                lambda d:d['content'].update(gate_result=source('deployment-qualification-result')))
            self.reject(b,'DeploymentRevision',cut,'schema',reference=new)

    def test_index_requires_full_ordered_unique_reachable_subjects(self):
        def write_index(b,index):
            (b.path/'index.json').write_bytes(c.common.canonical_json(index))
        for branch,change,code in (
            ('KernelBaselineRevision',lambda b,i:i['subjects'].remove(b.references['ContractRevision']),'subject-closure-reference'),
            ('ContractRevision',lambda b,i:i['subjects'].append(b.references['ApplicationBaselineRevision']),'subject-closure-extra'),
            ('KernelBaselineRevision',lambda b,i:i['subjects'].reverse(),'ordered-unique'),
            ('ContractRevision',lambda b,i:i['subjects'].append(copy.deepcopy(i['subjects'][0])),'ordered-unique')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize(branch);index=c.common.parse_json((b.path/'index.json').read_bytes())
                    change(b,index)
                    if code in ('subject-closure-reference','subject-closure-extra'):
                        index['subjects']=v.ordered(index['subjects'])
                    write_index(b,index);self.reject(b,branch,cut,code)

    def test_subject_document_identity_change_at_old_path_rejects_digest_binding(self):
        with Builder() as b:
            cut,_=b.materialize('ContractRevision');old=b.references['ContractRevision']
            doc=copy.deepcopy(b.documents['ContractRevision']);doc['identity']['id']='different-contract'
            (b.path/v.subject_path(old)).write_bytes(c.common.canonical_json(doc))
            self.reject(b,'ContractRevision',cut,'subject-digest-identity')

    def test_current_logical_conflict_wrong_digest_stale_and_root(self):
        for change,code in (
            (lambda cut:cut['sources'].append(dict(ref=dict(cut['sources'][0]['ref'],revision='2'),disposition='current')),'current-conflict'),
            (lambda cut:cut['sources'][0]['ref'].update(digest=v.digest_bytes(b'wrong-owner-fact')),'current-input'),
            (lambda cut:cut['sources'][0]['ref'].update(revision='2'),'current-closure'),
            (lambda cut:cut.update(root=copy.deepcopy(cut['subjects'][0]['ref'])),'context-subject')):
            with self.subTest(code=code):
                with Builder() as b:
                    cut,_=b.materialize('EvaluationSubjectRevision');change(cut)
                    cut['sources']=v.ordered(cut['sources'])
                    if code=='context-subject' and cut['root']==b.references['EvaluationSubjectRevision']:
                        cut['root']=b.references['ContractRevision']
                    self.reject(b,'EvaluationSubjectRevision',cut,code)

    def test_content_integrity_rejects_before_protected_context(self):
        with Builder() as b:
            cut,_=b.materialize('ContractRevision');cut['root']=b.references['ApplicationBaselineRevision']
            member=b.documents['ContractRevision']['content']['members'][0]
            (b.path/member['path']).write_bytes(b'wrong')
            self.reject(b,'ContractRevision',cut,'member-integrity')

    def test_two_module_packages_share_kernel_and_close_dependency(self):
        with Builder() as b:
            first=b.references['ModulePackageRevision']
            content=copy.deepcopy(b.documents['ModulePackageRevision']['content'])
            content['dependencies']=[first]
            content['package']=[b.member('module-package','second')]
            second=b.add_extra('ModulePackageRevision','module-two',content)
            cut,_=b.materialize_reference(second)
            result=v.resolve(str(b.path),second,cut)
            self.assertTrue(result['content_resolved'])
            self.assertEqual(len([r for r in cut['subjects'] if r['ref']['branch']=='ModulePackageRevision']),2)

    def test_module_dependency_wrong_kernel_or_contract_is_rejected(self):
        for change,code in (
            ('kernel','module-dependency-target'),('contract','module-contract')):
            with self.subTest(change=change):
                with Builder() as b:
                    first=b.references['ModulePackageRevision']
                    content=copy.deepcopy(b.documents['ModulePackageRevision']['content'])
                    content['dependencies']=[first]
                    content['package']=[b.member('module-package','second')]
                    if change=='kernel':
                        content['kernel']=b.add_extra('KernelBaselineRevision','kernel-two',
                            copy.deepcopy(b.documents['KernelBaselineRevision']['content']))
                    else:
                        content['contract']=b.add_extra('ContractRevision','contract-two',
                            copy.deepcopy(b.documents['ContractRevision']['content']))
                    second=b.add_extra('ModulePackageRevision','module-two',content)
                    cut,_=b.materialize_reference(second)
                    self.reject(b,'ModulePackageRevision',cut,code,reference=second)

    def test_evaluation_formal_activation_and_cross_document_source_binding(self):
        with Builder() as b:
            cut,_=b.materialize('EvaluationSubjectRevision')
            new,cut=b.rewrite_root('EvaluationSubjectRevision',cut,
                lambda d:d['content']['formal_activation'].update(ref=source('formal-activation-set','changed')))
            self.reject(b,'EvaluationSubjectRevision',cut,'evaluation-deployment-inputs',reference=new)
        with Builder() as b:
            cut,_=b.materialize('EvaluationSubjectRevision')
            new,cut=b.rewrite_root('EvaluationSubjectRevision',cut,
                lambda d:d['content']['environment'].update(digest=v.digest_bytes(b'other environment payload')))
            self.reject(b,'EvaluationSubjectRevision',cut,'source-reference-conflict',reference=new)

    def test_dependency_diamond_shares_nodes_without_duplicate_expansion(self):
        with Builder() as b:
            base=copy.deepcopy(b.documents['ApplicationDependencyLockRevision']['content'])
            template=base['dependencies'][0];rows=[];previous=[]
            for level in range(7):
                current=[]
                for side in ('left','right'):
                    row=copy.deepcopy(template);row['ref']=source('locked-dependency',f'{level}-{side}')
                    row['requires']=v.ordered(previous)
                    row['artifact']=b.member('dependency',f'{level}-{side}')
                    rows.append(row);current.append(row['ref'])
                previous=current
            base['dependencies']=v.ordered(rows)
            root=b.add('ApplicationDependencyLockRevision',base)
            cut,_=b.materialize('ApplicationDependencyLockRevision')
            self.assertTrue(v.resolve(str(b.path),root,cut)['content_resolved'])


CASES={name[5:].replace('_','-'):name for name in vars(SubjectTests) if name.startswith('test_')}


def run_cases():
    expected=c.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    assert expected==list(CASES)
    v.check_source()
    suite=SubjectTests()
    for method in CASES.values():getattr(suite,method)()
    return dict(cases=len(CASES),**v.NO_GRANTS)
