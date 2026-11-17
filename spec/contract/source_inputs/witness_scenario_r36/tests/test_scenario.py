"""Synthetic Scenario assembly from independent fixed design choices, never a Witness run."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import json
import unittest

import test_branch as f
import scenario as s

# Selected from member10's eleven named rows and four explicit scope cases;
# expected fixture membership is not obtained from the implementation's catalog.
KEYS = ('Core admission and identity', 'Capability governance and replacement', 'Multi-agent',
        'Context and Workspace', 'Durable recovery', 'Delivery and client state',
        'Isolation and content security', 'Settlement and usage', 'Data lifecycle',
        'Operability and observation', 'Exact public-target qualification',
        'Tenant-shared MCP', 'Principal-private MCP', 'Tenant-shared Skill', 'Principal-private Skill')


def scope(product=1, peer=False):
    return dict(kind='principal', **{k: f.identity(name+str(product)+('-peer' if peer and k=='principal' else ''))
                for k, name in [('business_application','business-'), ('client_application','client-'),
                                ('tenant','tenant-'), ('principal','principal-')]})


def selection(branch):
    return dict(branch=dict(identity=deepcopy(branch['branch_identity']), digest=f.sha(f.canonical(branch))),
                **{field:deepcopy(branch[field]) for field in ('expected_outcomes','allowed_unresolved','prohibited_effects')},
                observations=[row['id'] for row in branch['observations']])


def manifest_and_frames():
    record = s.launcher.REPO / 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/ACCEPTANCE_RECORD'
    adrs = []
    for line in record.read_text().splitlines():
        if line.startswith('adr_decision_revision: '):
            identity, digest = line.removeprefix('adr_decision_revision: ').split(' ')
            adrs.append(dict(identity=identity,digest=digest))
    assert len(adrs) == 60
    branches, coverage = [], []
    for index, key in enumerate(KEYS):
        bindings = []
        for mode in ['positive','negative'] + (['fault'] if index==4 else []):
            branch = f.design(mode)
            branch['branch_identity']['local_identity'] = 'branch-'+str(index)+'-'+mode
            branch['obligations'] = [f.definition('coverage-'+str(index))]
            if mode=='positive':
                branch['expected_outcomes'][0].update(value='authorized', definition=f.definition('authorized-outcome'))
            if index==0 and mode=='positive':
                branch['observations'].append(f.observation('recording',f.EXEC,'execution-creation','recording'))
            if index==9 and mode=='positive':
                branch['observations'].append(f.observation('telemetry',f.EXEC,'execution-creation','telemetry'))
            branches.append(branch)
            bindings.append(selection(branch))
        coverage.append(dict(key=key, definition=f.definition('coverage-'+str(index)), bindings=bindings))
    first = f.design()
    cases=[]
    for index,(family,sharing) in enumerate([('MCP','tenant'),('MCP','principal'),('Skill','tenant'),('Skill','principal')]):
        owner=scope()
        if sharing=='tenant':
            del owner['principal'];owner['kind']='tenant'
        cases.append(dict(coverage_key=KEYS[11+index],family=family,sharing=sharing,
                          integration=f.ref('synthetic-integration-'+str(index),kind='SyntheticNormalizedIntegration'),
                          owner_scope=owner,peer_scope=scope(peer=True),foreign_scope=scope(2)))
    root=dict(encoding='veronica-witness-scenario-content-r36-jcs-v1',issuer=f.SCENARIO,
              identity=deepcopy(first['scenario_identity']),blueprint=deepcopy(first['blueprint']),adrs=adrs,
              contract=f.contract(),purpose=f.definition('kernel-purpose'),subject_class='kernel',
              fixture=deepcopy(first['fixture']),sources=[f.ref('immutable-input-source')],
              required_subjects=[dict(id='planned-workorder',subject=f.subject('planned-workorder'),scope=scope())],
              subject_scopes=[scope(),scope(2)],
              high_level={k:f.definition('requirement-'+k) for k in ('issuer_intent','grant','authorization','source_cut',
                  'capability','eligibility','budget','capacity','data','security','fault','observation')},
              environment=f.ref('test-environment','BP05 Assessment Environment Authority','EnvironmentRevision'),
              setup=[dict(id='prepare',definition=f.definition('prepare'),after=[]),
                     dict(id='bind',definition=f.definition('bind'),after=['prepare'])],
              ordering=f.definition('ordering'),evaluator=f.definition('evaluator'),
              sampling=dict(mode='deterministic',repetitions=2,seeds=[7,7],
                            fault_schedule=f.definition('fault-schedule'),uncertainty=None),
              limits=dict(resources=f.definition('resources'),isolation=f.definition('isolation'),
                          handling=f.definition('handling'),max_steps=100),
              cleanup={k:f.definition('cleanup-'+k) for k in ('owner','procedure','rollback','completion')},
              stops=[f.definition('stop-on-unknown')],
              profile=dict(name='finite-kernel-r36-v1',window_requirement='required',
                           time_domain='proleptic-gregorian-utc-seconds-v1'),
              validity=dict(not_before='2026-11-07T00:00:00Z',not_after='2026-11-08T00:00:00Z'),
              public_targets=[],branches=[dict(identity=deepcopy(b['branch_identity']),digest=f.sha(f.canonical(b))) for b in branches],
              coverage=coverage,scope_cases=cases)
    return root, [f.canonical(b) for b in branches]


def wire(root):
    # Independent fixture framing: each row is its own canonical JSON frame.
    value=deepcopy(root)
    rows=tuple(f.canonical(dict(row,encoding='veronica-witness-coverage-row-r36-jcs-v1'))
               for row in value.get('coverage',[]))
    if 'coverage' in value:
        value['coverage']=[dict(key=row['key'],definition=row['definition'],digest=f.sha(raw))
                           for row,raw in zip(value['coverage'],rows)]
    return f.canonical(value),rows


def expectation(root):
    raw,_=wire(root)
    return f.canonical(dict(encoding='veronica-witness-scenario-expectation-r36-jcs-v1',
                            scenario_digest=f.sha(raw),scenario=json.loads(raw)))


def refresh_entry(root, frames, index, branch, *, selected=True):
    old=root['branches'][index]
    entry=dict(identity=deepcopy(branch['branch_identity']),digest=f.sha(f.canonical(branch)))
    for row in root['coverage']:
        for i,binding in enumerate(row['bindings']):
            if binding['branch']==old:
                row['bindings'][i]=selection(branch) if selected else dict(binding,branch=entry)
    root['branches'][index]=entry
    frames[index]=f.canonical(branch)


class ScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original,cls.frames=manifest_and_frames()
        cls.expected=expectation(cls.original)

    def fixture(self):
        return deepcopy(self.original),list(self.frames)

    def ref(self,root,frames):
        raw,rows=wire(root)
        return s.scenario_ref(raw,branch_contents=tuple(frames),row_contents=rows)

    def compare(self,root,frames,expected=None):
        raw,rows=wire(root)
        return s.compare(raw,branch_contents=tuple(frames),row_contents=rows,
                         expectation_raw=self.expected if expected is None else expected)

    def reject(self,root,frames):
        with self.assertRaises(s.b.Rejection):self.ref(root,frames)

    def test_independent_typed_complete_closure_and_canonical_roundtrip(self):
        root,frames=self.fixture()
        raw,rows=wire(root)
        self.assertEqual(s.encode('Scenario',json.loads(raw)),raw)
        self.assertEqual(s.decode('Scenario',raw),json.loads(raw))
        self.assertEqual(len(rows),15)
        for row in rows:self.assertEqual(s.encode('CoverageRow',json.loads(row)),row)
        ref=self.ref(root,frames)
        self.assertEqual(ref,dict(type='WitnessScenarioRevision',issuer=f.SCENARIO,
                                 identity=root['identity'],digest=f.sha(raw)))
        self.assertEqual(len(frames),31)
        self.assertEqual([r['key'] for r in root['coverage']],list(KEYS))
        self.assertEqual(len(root['adrs']),60)
        self.assertTrue(self.compare(root,frames).content_matches)

    def test_missing_extra_reordered_duplicate_or_changed_member_has_no_ref(self):
        root,frames=self.fixture()
        for changed in [frames[:-1],frames+[frames[0]],[frames[1],frames[0]]+frames[2:],
                        [frames[0]]+frames[:-1],[frames[0]+b' ']+frames[1:]]:
            with self.subTest(count=len(changed)):self.reject(root,changed)
        raw,rows=wire(root)
        with self.assertRaises(s.b.Rejection):s.scenario_ref(raw,branch_contents=frames,row_contents=rows)
        root['branches'][0]['digest']=f.sha(b'wrong-bytes');self.reject(root,frames)

    def test_exact_row_frame_membership_and_digest(self):
        root,frames=self.fixture();raw,rows=wire(root)
        for changed in [rows[:-1],rows+(rows[0],),(rows[1],rows[0])+rows[2:],
                        (rows[0],)+rows[:-1],(rows[0]+b' ',)+rows[1:]]:
            with self.subTest(count=len(changed)):
                with self.assertRaises(s.b.Rejection):
                    s.scenario_ref(raw,branch_contents=tuple(frames),row_contents=changed)
        bad=json.loads(raw);bad['coverage'][0]['digest']=f.sha(b'wrong-row')
        with self.assertRaises(s.b.Rejection):
            s.scenario_ref(f.canonical(bad),branch_contents=tuple(frames),row_contents=rows)

    def test_duplicate_manifest_member_and_missing_coverage_never_waived_by_zero_targets(self):
        for change in ('duplicate-member','missing-row','row-order','extra-target'):
            root,frames=self.fixture()
            if change=='duplicate-member':root['branches'][1]=deepcopy(root['branches'][0])
            elif change=='missing-row':root['coverage'].pop()
            elif change=='row-order':root['coverage'][:2]=reversed(root['coverage'][:2])
            else:root['public_targets']=[f.ref('invented-target')]
            with self.subTest(change=change):self.reject(root,frames)

    def test_common_scenario_fixture_contract_and_blueprint_cannot_drift(self):
        for field in ('scenario_identity','fixture','contract','blueprint'):
            root,frames=self.fixture();branch=json.loads(frames[0])
            if field=='scenario_identity':branch[field]['revision']='two'
            elif field=='fixture':branch[field]=f.ref('wrong-fixture')
            elif field=='contract':branch[field]['identity']['revision']='two'
            else:branch[field]['digest']=f.sha(b'wrong-blueprint')
            refresh_entry(root,frames,0,branch)
            with self.subTest(field=field):self.reject(root,frames)

    def test_cross_frame_definition_conflict_rejects_even_with_correct_member_digest(self):
        root,frames=self.fixture();branch=json.loads(frames[1])
        branch['observations'][0]['interface']['digest']=f.sha(b'different-same-contract-member')
        # This is internally valid in one branch; only the whole closure sees the conflict.
        self.assertEqual(s.b.decode('BranchDesign',f.canonical(branch)),branch)
        refresh_entry(root,frames,1,branch);self.reject(root,frames)

    def test_cross_manifest_and_frame_reference_rebinding_is_not_a_local_guard(self):
        root,frames=self.fixture()
        existing=dict(mode='existing',reference=f.ref('existing-workorder',f.EXEC,'WorkOrder'))
        root['required_subjects'][0]['subject']=existing
        def replace_subjects(value,subject):
            if type(value) is dict:
                for key,child in list(value.items()):
                    if key=='subject':value[key]=deepcopy(subject)
                    else:replace_subjects(child,subject)
            elif type(value) is list:
                for child in value:replace_subjects(child,subject)
        for index,raw in enumerate(list(frames)):
            branch=json.loads(raw);replace_subjects(branch,existing);refresh_entry(root,frames,index,branch)
        self.assertEqual(self.ref(root,frames)['type'],'WitnessScenarioRevision')
        branch=json.loads(frames[1]);wrong=deepcopy(existing);wrong['reference']['digest']=f.sha(b'different-same-workorder')
        replace_subjects(branch,wrong)
        self.assertEqual(s.b.decode('BranchDesign',f.canonical(branch)),branch)
        refresh_entry(root,frames,1,branch);self.reject(root,frames)

    def test_row_selects_exact_local_objects_and_observations(self):
        for field in ('expected_outcomes','allowed_unresolved','prohibited_effects','observations'):
            root,frames=self.fixture();binding=root['coverage'][0]['bindings'][1]
            if field=='allowed_unresolved':
                binding[field]=[dict(binding['expected_outcomes'][0],id='not-declared',value='unresolved')]
            elif field=='observations':binding[field]=['not-declared']
            elif field=='expected_outcomes':binding[field][0]['owner']='wrong.owner'
            else:binding[field][0]['subject']=f.subject('other-workorder')
            with self.subTest(field=field):self.reject(root,frames)
        root,frames=self.fixture();root['coverage'][0]['bindings'][1]['observations']=['authorization']
        self.reject(root,frames)
        root,frames=self.fixture();root['coverage'][0]['bindings'][1]['prohibited_effects']=[]
        self.reject(root,frames)

    def test_row_cannot_borrow_another_branch_or_unstated_obligation(self):
        root,frames=self.fixture();root['coverage'][1]['bindings'][1]=deepcopy(root['coverage'][0]['bindings'][1])
        self.reject(root,frames)
        root,frames=self.fixture();branch=json.loads(frames[0]);branch['obligations'].append(f.definition('foreign-obligation'))
        refresh_entry(root,frames,0,branch);self.reject(root,frames)
        root,frames=self.fixture();branch=json.loads(frames[0]);branch['obligations'].append(root['coverage'][1]['definition'])
        refresh_entry(root,frames,0,branch);self.reject(root,frames)

    def test_shared_branch_keeps_each_rows_own_relation_and_independent_expectation(self):
        root,frames=self.fixture()
        first=json.loads(frames[0]);second=json.loads(frames[2])
        first['obligations']+=second['obligations']
        for row in second['observations']:row['id']='capability-'+row['id']
        for row in second['expected_outcomes']:
            row['id']='capability-'+row['id'];row['observation']='capability-'+row['observation']
        first['observations']+=second['observations'];first['expected_outcomes']+=second['expected_outcomes']
        refresh_entry(root,frames,0,first)
        # Retain the first row's own selection, then separately select the second row's objects.
        root['coverage'][0]['bindings'][0]['expected_outcomes']=first['expected_outcomes'][:1]
        root['coverage'][0]['bindings'][0]['observations']=['authorization','creation','recording']
        second_selection=selection(first)
        second_selection['expected_outcomes']=first['expected_outcomes'][1:]
        second_selection['observations']=['capability-authorization','capability-creation']
        root['coverage'][1]['bindings'][0]=second_selection
        del root['branches'][2];del frames[2]
        frozen=expectation(root)
        self.assertTrue(self.compare(root,frames,frozen).content_matches)
        changed=deepcopy(root)
        changed['coverage'][1]['bindings'][0]['expected_outcomes']=deepcopy(root['coverage'][0]['bindings'][0]['expected_outcomes'])
        changed['coverage'][1]['bindings'][0]['observations']=['authorization','creation','recording']
        # Either a declared-closure failure or an independent expected-content mismatch blocks the substitution.
        try:result=self.compare(changed,frames,frozen)
        except s.b.Rejection:return
        self.assertFalse(result.content_matches)

    def test_unmapped_branch_alternative_or_observation_is_not_implicitly_inherited(self):
        for field in ('allowed_unresolved','observations'):
            root,frames=self.fixture();branch=json.loads(frames[1])
            if field=='allowed_unresolved':branch[field]=[dict(branch['expected_outcomes'][0],id='unknown',value='unresolved',definition=f.definition('unknown-outcome'))]
            else:branch[field].append(f.observation('extra-observation',f.EXEC,'execution-creation'))
            refresh_entry(root,frames,1,branch,selected=False)
            with self.subTest(field=field):self.reject(root,frames)

    def test_null_absence_propagates_with_exact_row_and_branch(self):
        root,frames=self.fixture();branch=json.loads(frames[1]);branch['prohibited_effects'][0]['observation']=None
        refresh_entry(root,frames,1,branch)
        result=self.compare(root,frames,expectation(root))
        self.assertTrue(result.content_matches)
        self.assertEqual(result.unselected_absence,((KEYS[0],('fixture.design',f.SCENARIO,'branch-0-negative'),'second-workorder'),))
        self.assertTrue(result.unresolved);self.assertFalse(result.witness_passed)

    def test_null_absence_never_exempts_declared_effect_subject_or_lineage(self):
        root,frames=self.fixture();branch=json.loads(frames[1])
        effect=branch['prohibited_effects'][0]
        effect.update(observation=None,subject=f.subject('different-planned-workorder'))
        # A null observation remains a valid local branch gap, but not a subject exemption.
        self.assertEqual(s.b.decode('BranchDesign',f.canonical(branch)),branch)
        refresh_entry(root,frames,1,branch)
        self.reject(root,frames)
        root['required_subjects'].append(dict(id='different-planned-workorder',
            subject=f.subject('different-planned-workorder'),scope=scope()))
        result=self.compare(root,frames,expectation(root))
        self.assertTrue(result.content_matches)
        self.assertEqual(result.unselected_absence,((KEYS[0],('fixture.design',f.SCENARIO,'branch-0-negative'),'second-workorder'),))
        self.assertTrue(result.unresolved);self.assertFalse(result.witness_passed)

    def test_positive_negative_durable_fault_and_layer_requirements(self):
        for change in ('no-positive','no-negative','no-fault','no-recording','telemetry-in-wrong-row'):
            root,frames=self.fixture()
            if change in ('no-positive','no-negative'):root['coverage'][0]['bindings'].pop(0 if change=='no-positive' else 1)
            elif change=='no-fault':root['coverage'][4]['bindings'].pop()
            else:
                index=0 if change=='no-recording' else 19
                # Index 19 is operability-positive after the additional durable fault frame.
                branch=json.loads(frames[index]);kind='recording' if change=='no-recording' else 'telemetry'
                branch['observations']=[o for o in branch['observations'] if o['kind']!=kind]
                refresh_entry(root,frames,index,branch)
                if change=='telemetry-in-wrong-row':
                    first=json.loads(frames[0]);first['observations'].append(f.observation('elsewhere-telemetry',f.EXEC,'execution-creation','telemetry'))
                    refresh_entry(root,frames,0,first)
            with self.subTest(change=change):self.reject(root,frames)

    def test_two_products_and_four_scope_cases(self):
        for change in ('same-product','same-peer','foreign','sharing'):
            root,frames=self.fixture()
            if change=='same-product':root['subject_scopes'][1]=deepcopy(root['subject_scopes'][0])
            elif change=='same-peer':root['scope_cases'][0]['peer_scope']=scope()
            elif change=='foreign':root['scope_cases'][0]['foreign_scope']=scope()
            else:root['scope_cases'][0]['sharing']='principal'
            with self.subTest(change=change):self.reject(root,frames)

    def test_declared_subject_binding_no_future_fact_required(self):
        root,frames=self.fixture()
        self.assertEqual(root['required_subjects'][0]['subject']['mode'],'planned')
        self.assertEqual(self.ref(root,frames)['type'],'WitnessScenarioRevision')
        root['required_subjects'][0]['subject']=f.subject('wrong-workorder');self.reject(root,frames)
        root,frames=self.fixture();root['required_subjects'][0]['scope']=scope(peer=True)
        self.assertFalse(self.compare(root,frames).content_matches)

    def test_setup_sampling_integer_and_validity_boundaries(self):
        for change in ('cycle','duplicate','seed-count','float-seed','bool-limit','uncertainty','calendar','equal-window'):
            root,frames=self.fixture()
            if change=='cycle':root['setup'][0]['after']=['bind']
            elif change=='duplicate':root['setup'][1]['id']='prepare'
            elif change=='seed-count':root['sampling']['seeds']=[7]
            elif change=='float-seed':root['sampling']['seeds']=[7.0,7]
            elif change=='bool-limit':root['limits']['max_steps']=True
            elif change=='uncertainty':root['sampling']['mode']='nondeterministic'
            elif change=='calendar':root['validity']['not_before']='2026-02-30T00:00:00Z'
            else:root['validity']['not_after']=root['validity']['not_before']
            with self.subTest(change=change):
                with self.assertRaises(s.b.Rejection):self.ref(root,self.frames)
        root,frames=self.fixture();root['sampling'].update(mode='nondeterministic',uncertainty=f.definition('uncertainty'))
        self.assertTrue(self.compare(root,frames,expectation(root)).content_matches)

    def test_complete_exact_adr_selection_and_domain_header(self):
        for change in ('old-r5','reorder','missing','wrong-environment-owner'):
            root,frames=self.fixture()
            if change=='old-r5':next(a for a in root['adrs'] if a['identity']=='ADR-BP03-001-R6')['identity']='ADR-BP03-001-R5'
            elif change=='reorder':root['adrs'][:2]=reversed(root['adrs'][:2])
            elif change=='missing':root['adrs'].pop()
            else:root['environment']['issuer']='BP05 Witness Scenario Authority'
            with self.subTest(change=change):self.reject(root,frames)

    def test_each_manifest_property_required_and_future_results_rejected(self):
        for key in self.original:
            root=deepcopy(self.original);del root[key]
            with self.subTest(missing=key):
                with self.assertRaises(s.b.Rejection):s.encode('Scenario',json.loads(wire(root)[0]))
        for group in ('high_level','cleanup','limits','sampling'):
            for key in self.original[group]:
                root=deepcopy(self.original);del root[group][key]
                with self.subTest(group=group,key=key):
                    with self.assertRaises(s.b.Rejection):s.encode('Scenario',json.loads(wire(root)[0]))
        for path in [(),('cleanup',),('sampling',),('coverage',0),('coverage',0,'bindings',0)]:
            for field in ('execution','actual_result','cleanup_complete','current','passed'):
                root=deepcopy(self.original);obj=root
                for key in path:obj=obj[key]
                obj[field]=True
                with self.assertRaises(s.b.Rejection):self.ref(root,self.frames)

    def test_whole_expectation_is_independent_and_replay_never_refreshes_permission(self):
        root,frames=self.fixture()
        first=self.compare(root,frames)
        self.assertEqual(first,self.compare(root,frames))
        self.assertTrue(first.unresolved)
        self.assertTrue(first.unproven)
        for field in ('source_authenticated','operation_authorized','witness_execution','witness_passed'):self.assertFalse(getattr(first,field))
        with self.assertRaises(FrozenInstanceError):first.witness_passed=True
        for change in ('purpose','seed','branch-outcome'):
            changed,changed_frames=self.fixture()
            if change=='purpose':changed['purpose']=f.definition('other-purpose')
            elif change=='seed':changed['sampling']['seeds']=[8,8]
            else:
                branch=json.loads(changed_frames[1]);branch['expected_outcomes'][0]['value']='other-denial'
                refresh_entry(changed,changed_frames,1,branch)
            result=self.compare(changed,changed_frames)
            self.assertFalse(result.content_matches);self.assertIn('scenario_digest',result.mismatches)

    def test_wire_and_total_resource_bounds(self):
        root,frames=self.fixture();raw,rows=wire(root)
        for bad in [raw+b' ',b'\xef\xbb\xbf'+raw,b'\xff',b'{"x":NaN}',b' '*65537,b'['*40+b']'*40,
                    raw.replace(b'"issuer":',b'"issuer":"duplicate","issuer":',1),raw.decode(),bytearray(raw),None]:
            with self.assertRaises(s.b.Rejection):s.decode('Scenario',bad)
        with self.assertRaises(s.b.Rejection):s.scenario_ref(raw,branch_contents=tuple([b' '*70000]*31),row_contents=rows)
        for kind in (None,[],{},'unknown'):
            with self.assertRaises(s.b.Rejection):s.encode(kind,json.loads(raw))
        bad=json.loads(self.expected);bad['scenario_digest']=f.sha(b'wrong-expectation')
        with self.assertRaises(s.b.Rejection):s.decode('Expectation',f.canonical(bad))


if __name__=='__main__':unittest.main()
