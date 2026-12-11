"""Independent r36 Memory content expectations; synthetic, never M1-M7 admission."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, fields
import hashlib
import json
import unittest

import rfc8785
import memory as m

A = 'BP01 Context Authority'
BP = dict(revision='veronica-blueprint-kernel-v1-revision-0036',
          digest='sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0')


def wire(value):
    return rfc8785.dumps(value)


def sha(raw):
    return 'sha256:'+hashlib.sha256(raw).hexdigest()


def ident(name, owner='fixture owner', revision=None):
    value = dict(space='fixture.memory', namespace_owner=owner, local_identity=name)
    if revision is not None:
        value['revision'] = revision
    return value


def ref(name, *, owner='source owner', kind='OriginalFact', revision='one'):
    return dict(type=kind, issuer=owner, identity=ident(name, owner, revision), digest=sha(name.encode()))


def lineage(prefix='source'):
    return {k: ident(prefix+'-'+k, 'Lineage Authority')
            for k in ('business_application', 'client_application', 'tenant', 'principal')}


def bounds():
    return dict(subjects=[ref('subject')], purposes=['retained-governed-note'], scopes=[ref('scope')])


def representation():
    return dict(profile='fixture-exact-text', media_type='text/plain; charset=utf-8',
                digest=sha(b'original'), loss='lossless', omissions=[], uncertainty=[])


def record(name='note', revision='one'):
    return dict(kind='MemoryRecordRevision', issuer=A, identity=ident(name, A, revision),
                allocation=ident('allocation-one', A), blueprint=deepcopy(BP), lineage=lineage('destination'),
                maximum_bounds=bounds(), declared_bounds=bounds(), original_sources=[
                    dict(original_ref=ref('original'), original_cut=ref('original-cut', kind='OriginalSourceCut'),
                         original_lineage=lineage(), representation=representation())],
                material=dict(media_type='text/plain; charset=utf-8', content='retained note', digest=sha(b'retained note')),
                transformation=dict(reason='Exact retention with original provenance.', loss='lossless', omissions=[], uncertainty=[]))


def record_ref(value):
    # Full Ref independently constructed from fixture fields and stdlib hash.
    return dict(type='MemoryRecordRevision', issuer=A, identity=deepcopy(value['identity']), digest=sha(wire(value)))


def cut(records):
    return dict(kind='MemorySourceCut', issuer=A, identity=ident('cut-one', A), allocation=ident('allocation-one', A),
                blueprint=deepcopy(BP), lineage=lineage('destination'), declared_bounds=bounds(),
                bound_consumer=ref('attempt', kind='InvocationAttempt'), selected_records=[record_ref(r) for r in records],
                representation=representation())


def key(kind, value):
    identity = {k: value['identity'][k] for k in ('space', 'namespace_owner', 'local_identity')}
    return wire(dict(kind='MemoryRecordRevision' if kind=='Record' else 'MemorySourceCut', authority=A,
                     allocation=deepcopy(value['allocation']), identity=identity))


def independent_ref(kind, value):
    return wire(dict(type='MemoryRecordRevision' if kind=='Record' else 'MemorySourceCut', issuer=A,
                     identity=deepcopy(value['identity']), digest=sha(wire(value))))


def arguments(kind='Record', value=None, records=()):
    if value is None:
        value = record() if kind=='Record' else cut(records)
    raw, frames = wire(value), tuple(wire(r) for r in records)
    return dict(kind=kind, raw=raw, record_contents=frames, expected_raw=raw, expected_records=frames,
                expected_ref=independent_ref(kind,value), expected_key=key(kind,value), actual_key=key(kind,value))


class MemoryContentTests(unittest.TestCase):
    def assertRejected(self, args, code=None):
        with self.assertRaises(m.c.Rejection) as caught:
            m.compare(**args)
        if code:
            self.assertEqual(caught.exception.code, code)

    def test_record_and_cut_full_content_return_only_unresolved_false_permissions(self):
        records=(record(),record('second'))
        for args in (arguments(),arguments('Cut',records=records)):
            result=m.compare(**args)
            self.assertEqual(result.ref,args['expected_ref']);self.assertEqual(result.key,args['expected_key'])
            self.assertTrue(result.content_matches);self.assertTrue(result.unresolved)
            flags=[f.name for f in fields(result) if f.name not in ('ref','key','content_matches','unresolved','unproven')]
            self.assertEqual(len(flags),8)
            self.assertTrue(all(getattr(result,f) is False for f in flags));self.assertEqual(len(result.unproven),8)
            with self.assertRaises(FrozenInstanceError):result.usable=True

    def test_codec_roundtrip_and_canonical_idempotence_for_both_concepts(self):
        r=record();values={'Record':r,'Cut':cut((r,))}
        for kind,value in values.items():
            raw=wire(value)
            self.assertEqual(m.encode(kind,value),raw)
            self.assertEqual(m.decode(kind,raw),value)
            self.assertEqual(m.encode(kind,m.decode(kind,raw)),raw)

    def test_incoming_record_cannot_choose_independent_expected_content(self):
        args=arguments();changed=record();changed['transformation']['reason']='Different retained transformation.'
        args['raw']=wire(changed)
        self.assertRejected(args,'independent-whole-content')

    def test_full_ref_each_field_is_selected_independently(self):
        for field in ('type','issuer','digest','identity'):
            args=arguments();chosen=json.loads(args['expected_ref'])
            if field=='identity':chosen[field]['revision']='another'
            elif field=='digest':chosen[field]=sha(b'wrong')
            else:chosen[field]='wrong'
            args['expected_ref']=wire(chosen)
            with self.subTest(field=field):self.assertRejected(args)

    def test_both_keys_require_complete_allocation_and_logical_identity(self):
        for key_name in ('expected_key','actual_key'):
            for field in ('kind','authority','allocation','identity'):
                args=arguments();value=json.loads(args[key_name])
                if field in ('allocation','identity'):value[field]['local_identity']='other'
                else:value[field]='other'
                args[key_name]=wire(value)
                with self.subTest(key=key_name,field=field):self.assertRejected(args)

    def test_key_does_not_change_with_revision_or_payload_digest(self):
        first=record();later=record(revision='two');later['transformation']['reason']='Later transformation.'
        self.assertEqual(key('Record',first),key('Record',later))
        self.assertNotEqual(independent_ref('Record',first),independent_ref('Record',later))
        m.compare(**arguments(value=later))

    def test_two_concepts_and_namespace_owners_do_not_alias(self):
        for field in ('issuer','identity','allocation'):
            value=record()
            if field=='issuer':value[field]='Other authority'
            else:value[field]['namespace_owner']='Other authority'
            with self.subTest(field=field):self.assertRejected(arguments(value=value))
        value=cut((record(),));value['identity']['revision']='head'
        self.assertRejected(arguments('Cut',value,(record(),)))
        args=arguments();args['kind']='Cut';self.assertRejected(args)

    def test_projection_or_opaque_bytes_cannot_replace_native_memory(self):
        for kind in ('SearchIndex','VectorResult','ContextSnapshot','Memory'):
            value=record();value['kind']=kind
            with self.subTest(kind=kind):self.assertRejected(arguments(value=value))
        args=arguments();args['raw']=args['expected_raw']=b'opaque'
        self.assertRejected(args)

    def test_missing_null_extra_and_wrong_typed_fields_reject_on_each_side(self):
        fields=('original_sources','material','lineage','maximum_bounds','declared_bounds','transformation')
        for field in fields:
            for alteration in ('missing','null','wrong','extra'):
                value=record()
                if alteration=='missing':del value[field]
                elif alteration=='null':value[field]=None
                elif alteration=='wrong':value[field]=True
                elif isinstance(value[field],dict):value[field]['unexpected']=True
                # Extra object properties on the source list are tested separately.
                if alteration=='extra' and isinstance(value[field],list):
                    value=record();value[field][0]['unexpected']=True
                for side in ('raw','expected_raw'):
                    args=arguments();args[side]=wire(value)
                    with self.subTest(field=field,alteration=alteration,side=side):self.assertRejected(args)

    def test_r34_or_wrong_complete_blueprint_binding_rejects(self):
        for field in ('revision','digest'):
            value=record();value['blueprint'][field]=('veronica-blueprint-kernel-v1-revision-0034' if field=='revision' else sha(b'other'))
            self.assertRejected(arguments(value=value))

    def test_native_text_is_preserved_without_unicode_or_whitespace_normalization(self):
        for text in (' first\nlast ', 'e\u0301', 'é', '\x00'):
            value=record();value['material']['content']=text;value['material']['digest']=sha(text.encode('utf8'))
            args=arguments(value=value);self.assertEqual(m.decode('Record',args['raw'])['material']['content'],text)
            m.compare(**args)
        self.assertNotEqual(wire(record()),wire(dict(record(),material=dict(record()['material'],content='other'))))

    def test_material_digest_detects_empty_and_non_ascii_content_changes(self):
        for text in ('','different','记忆'):
            value=record();value['material']['content']=text
            self.assertRejected(arguments(value=value),'material-integrity')
        value=record();value['material'].update(content='',digest=sha(b''));m.compare(**arguments(value=value))

    def test_material_finite_boundary_and_oversize(self):
        value=record();value['material'].update(content='a'*16384,digest=sha(b'a'*16384));m.compare(**arguments(value=value))
        value['material'].update(content='a'*16385,digest=sha(b'a'*16385));self.assertRejected(arguments(value=value),'schema')
        args=arguments();args['raw']=b' '*65537;self.assertRejected(args,'size')

    def test_structural_identity_rejects_prefix_suffix_wildcard_control_and_nfc_drift(self):
        for bad in (' note','note ','note\n','no*te','e\u0301','note\x00'):
            value=record();value['identity']['local_identity']=bad
            with self.subTest(bad=repr(bad)):self.assertRejected(arguments(value=value))
        value=record();value['identity']['local_identity']='Note/é';m.compare(**arguments(value=value))

    def test_same_tenant_distinct_principal_and_original_lineage_are_not_merged(self):
        expected=arguments();value=record();value['lineage']['principal']['local_identity']='other-principal'
        expected['raw']=wire(value);self.assertRejected(expected,'independent-whole-content')
        value=record();self.assertNotEqual(value['lineage'],value['original_sources'][0]['original_lineage'])
        m.compare(**arguments(value=value))

    def test_original_source_ref_cut_and_representation_changes_are_independent(self):
        for field in ('original_ref','original_cut','original_lineage','representation'):
            value=record();row=value['original_sources'][0]
            if field in ('original_ref','original_cut'):row[field]['identity']['revision']='two'
            elif field=='original_lineage':row[field]['tenant']['local_identity']='different-tenant'
            else:row[field]['profile']='different-representation'
            args=arguments();args['raw']=wire(value)
            with self.subTest(field=field):self.assertRejected(args,'independent-whole-content')

    def test_required_unknown_source_integrity_provenance_scope_cannot_yield_usable_cut(self):
        for field in ('original_ref','original_cut','original_lineage','representation'):
            value=record();value['original_sources'][0][field]=None
            self.assertRejected(arguments('Cut',records=(value,)))
        result=m.compare(**arguments('Cut',records=(record(),)))
        self.assertFalse(result.usable);self.assertFalse(result.current_verified);self.assertFalse(result.lawful_read)

    def test_original_source_same_identity_version_conflicting_digest_or_type_rejects(self):
        for field in ('digest','type','issuer'):
            value=record();second=deepcopy(value['original_sources'][0]);second['original_ref'][field]=sha(b'other') if field=='digest' else 'other'
            value['original_sources'].append(second)
            with self.subTest(field=field):self.assertRejected(arguments(value=value),'reference-rebind')

    def test_original_lineage_cannot_rebind_for_same_fact_with_another_representation(self):
        value=record();other=deepcopy(value['original_sources'][0]);other['representation']['profile']='other'
        other['original_lineage']['principal']['local_identity']='unrelated';value['original_sources'].append(other)
        self.assertRejected(arguments(value=value),'original-lineage-rebind')

    def test_declared_subject_purpose_scope_cannot_expand_maximum_bounds(self):
        for field in ('subjects','purposes','scopes'):
            value=record();value['declared_bounds'][field].append('broader' if field=='purposes' else ref('broader-'+field))
            with self.subTest(field=field):self.assertRejected(arguments(value=value),'declared-bounds-widen')
        value=record();value['maximum_bounds']['purposes'].append('second-purpose');m.compare(**arguments(value=value))

    def test_duplicate_source_and_bound_entries_reject(self):
        value=record();value['original_sources']*=2;self.assertRejected(arguments(value=value),'schema')
        for section in ('maximum_bounds','declared_bounds'):
            for field in ('subjects','purposes','scopes'):
                value=record();value[section][field]*=2;self.assertRejected(arguments(value=value),'schema')

    def test_explicit_loss_and_omission_preserved_without_claiming_fidelity(self):
        value=record();value['transformation'].update(loss='lossy',omissions=['omitted source paragraph'],uncertainty=['meaning uncertain'])
        result=m.compare(**arguments(value=value));self.assertFalse(result.source_verified)
        for where in ('transformation','source','cut'):
            value=record();records=(value,);root=cut(records) if where=='cut' else value
            row=root['representation'] if where=='cut' else value['transformation'] if where=='transformation' else value['original_sources'][0]['representation']
            row['omissions']=['silent loss contradiction']
            args=arguments('Cut',root,records) if where=='cut' else arguments(value=value)
            self.assertRejected(args,'lossless-omission')

    def test_cut_requires_all_actual_and_expected_members_in_exact_order(self):
        records=(record(),record('second'));base=arguments('Cut',records=records)
        for side in ('record_contents','expected_records'):
            for change in ('missing','extra','reordered','list','opaque'):
                args=dict(base);frames=args[side]
                args[side]={'missing':frames[:-1],'extra':frames+(frames[0],),'reordered':frames[::-1],
                            'list':list(frames),'opaque':(b'opaque',frames[1])}[change]
                with self.subTest(side=side,change=change):self.assertRejected(args)

    def test_cut_selected_refs_cannot_be_duplicate_or_a_live_head(self):
        records=(record(),record('second'));root=cut(records);root['selected_records'][1]=deepcopy(root['selected_records'][0])
        self.assertRejected(arguments('Cut',root,records),'schema')
        root=cut(records);root['head']=record_ref(records[0]);self.assertRejected(arguments('Cut',root,records),'schema')
        root=cut(records);root['selected_records'][0]['type']='SearchProjection';self.assertRejected(arguments('Cut',root,records),'schema')

    def test_cut_same_logical_record_distinct_immutable_revisions_preserve_both(self):
        records=(record(),record(revision='two'));args=arguments('Cut',records=records)
        m.compare(**args)
        self.assertNotEqual(json.loads(args['raw'])['selected_records'][0],json.loads(args['raw'])['selected_records'][1])

    def test_cut_full_manifest_reorder_with_both_sides_reselected_is_declared_order(self):
        records=(record(),record('second'));args=arguments('Cut',records=records)
        reversed_args=arguments('Cut',records=records[::-1]);m.compare(**reversed_args)
        args['raw']=reversed_args['raw'];args['record_contents']=reversed_args['record_contents']
        self.assertRejected(args,'independent-whole-content')

    def test_cut_scope_must_be_covered_by_selected_record_declared_bounds(self):
        records=(record(),);root=cut(records);root['declared_bounds']['purposes'].append('uncovered')
        self.assertRejected(arguments('Cut',root,records),'declared-bounds-widen')

    def test_complete_expected_record_content_is_validated_even_when_actual_is_valid(self):
        args=arguments('Cut',records=(record(),));bad=record();bad['material']['digest']=sha(b'corrupt')
        args['expected_records']=(wire(bad),);self.assertRejected(args,'material-integrity')

    def test_cut_detects_cross_member_source_reference_or_lineage_conflict(self):
        for field in ('digest','lineage'):
            records=[record(),record('second')]
            if field=='digest':records[1]['original_sources'][0]['original_ref']['digest']=sha(b'conflicting')
            else:records[1]['original_sources'][0]['original_lineage']['tenant']['local_identity']='another-tenant'
            self.assertRejected(arguments('Cut',records=records),'reference-rebind' if field=='digest' else 'original-lineage-rebind')

    def test_cut_bound_consumer_and_selection_representation_are_exact(self):
        for field in ('bound_consumer','representation'):
            records=(record(),);root=cut(records);args=arguments('Cut',root,records)
            if field=='bound_consumer':root[field]['identity']['revision']='another-attempt'
            else:root[field]['profile']='different-projection'
            args['raw']=wire(root);self.assertRejected(args,'independent-whole-content')

    def test_memory_refs_cannot_claim_wrong_owner_or_identity_shape(self):
        for alteration in ('owner','cut-revision','record-unversioned'):
            value=record();source=value['original_sources'][0]['original_ref']
            source['type']='MemorySourceCut' if alteration=='cut-revision' else 'MemoryRecordRevision'
            source['issuer']=A;source['identity']['namespace_owner']=A
            if alteration=='owner':source['issuer']='Other authority'
            if alteration=='record-unversioned':source['identity'].pop('revision')
            self.assertRejected(arguments(value=value),'memory-ref-owner' if alteration=='owner' else 'memory-ref-identity-kind')

    def test_canonical_json_duplicate_key_prefix_suffix_and_numeric_corruption_reject(self):
        base=arguments()
        samples=(b' '+base['raw'],base['raw']+b'\n',b'{"kind":"MemoryRecordRevision","kind":"MemorySourceCut"}',
                 b'{"x":NaN}',b'{"x":9007199254740992}',b'\xef\xbb\xbf'+base['raw'],b'[]')
        for raw in samples:
            args=dict(base);args['raw']=raw
            with self.subTest(raw=raw[:32]):self.assertRejected(args)

    def test_raw_ref_key_and_member_inputs_require_exact_bytes(self):
        for field in ('raw','expected_raw','expected_ref','expected_key','actual_key'):
            args=arguments();args[field]=bytearray(args[field])
            self.assertRejected(args,'bytes-required')
        args=arguments('Cut',records=(record(),));args['record_contents']=(bytearray(args['record_contents'][0]),)
        self.assertRejected(args,'record-bytes')

    def test_digest_newline_and_malformed_exact_tuple_do_not_prefix_match(self):
        args=arguments();chosen=json.loads(args['expected_ref']);chosen['digest']+='\n';args['expected_ref']=wire(chosen)
        self.assertRejected(args)
        args=arguments();k=json.loads(args['expected_key']);k['identity']['extra']='ignored';args['expected_key']=wire(k)
        self.assertRejected(args,'schema')

    def test_empty_member_manifest_and_too_many_members_reject(self):
        root=cut((record(),));root['selected_records']=[];self.assertRejected(arguments('Cut',root,()),'schema')
        records=tuple(record('n'+str(i)) for i in range(32));m.compare(**arguments('Cut',records=records))
        records=records+(record('n32'),);self.assertRejected(arguments('Cut',records=records),'schema')

    def test_history_replay_is_equal_and_never_refreshes_source_current_or_permission(self):
        for args in (arguments(),arguments('Cut',records=(record(),))):
            first=m.compare(**args);second=m.compare(**args);self.assertEqual(first,second)
            self.assertFalse(second.usable);self.assertFalse(second.current_verified);self.assertFalse(second.use_authorized)


if __name__=='__main__':
    unittest.main()
