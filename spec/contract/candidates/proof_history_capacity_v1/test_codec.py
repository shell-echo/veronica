"""Complete carriage, adversarial closure and resource checks; no current grants."""
import copy
import hashlib
import json
from pathlib import Path
import resource
import time
import unittest
from unittest.mock import patch

import codec as c


def observation(values):return dict(kind='ct72-activation-observation',proof=dict(history=values,original=False))


class CodecTests(unittest.TestCase):
    def setUp(self):self.context=c.context(dict(owner='one protected owner',scope='fixture'))

    def roundtrip(self,events,closing=False):
        wire=c.pack(events,self.context,closing=closing)
        restored=c.unpack(wire,self.context,closing=closing)
        self.assertEqual(c.rfc8785.dumps(restored),c.rfc8785.dumps(events))
        return wire,restored

    def test_all_json_types_and_quoted_unicode_roundtrip(self):
        self.roundtrip([None,False,0,'0',True,[],{}, {'汉':['\\"{}[]\n𐀀',9007199254740991,-9007199254740991]}])

    def test_complete_actual_third_observation_roundtrip(self):
        began=time.monotonic()
        path=Path(__file__).parent/'fixtures/complete-third-observation.json'
        self.assertFalse(any(p.is_symlink() for p in (path,*path.parents)))
        with path.open('rb') as source:data=source.read(8*c.MIB+1)
        self.assertEqual(len(data),5735246)
        self.assertEqual(hashlib.sha256(data).hexdigest(),'ea226a620da759cc42980850b1971d36af4bf1929273cf8adb686d37d6ab4e94')
        full=json.loads(data);events=[*full['history_before'],full['pending']]
        self.context=c.context(full['config'])
        _,expanded=c.measure(events,nodes=c.EXPANDED_NODES)
        self.assertEqual((expanded['nodes'],expanded['bytes']),(189476,3411560))
        wire,restored=self.roundtrip(events)
        self.assertLess(c.measure(wire)[1]['nodes'],180000)
        self.assertEqual(len(restored),5)
        self.assertEqual(c.loads(c.dumps(wire,self.context),self.context),wire)
        self.roundtrip(full['history_after'],closing=True)
        print('ct74 full proof stored=%s expanded=%s elapsed=%.3fs rss_bytes=%d'%
              (c.measure(wire)[1],expanded,time.monotonic()-began,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),flush=True)

    def test_repeated_refs_preserve_order_and_are_not_merged(self):
        first={'x':[1,False]};second={'x':[2,None]}
        wire,restored=self.roundtrip([observation([first,second,first])])
        self.assertEqual(len(wire['blocks']),2)
        self.assertEqual(len(wire['events'][0]['history']),3)
        self.assertEqual(restored[0]['proof']['history'],[first,second,first])
        changed=copy.deepcopy(wire);changed['events'][0]['history'].reverse()
        # This palindrome has identical order; a different permutation changes
        # logical bytes, never creates a domain/currentness assertion.
        changed['events'][0]['history']=[changed['events'][0]['history'][1],*changed['events'][0]['history'][::2]]
        self.assertNotEqual(c.rfc8785.dumps(c.unpack(changed,self.context)),c.rfc8785.dumps(restored))

    def test_mutable_aliases_are_isolated_at_all_boundaries(self):
        value={'x':[0]};events=[observation([value,value]),observation([value])]
        wire,restored=self.roundtrip(events)
        restored[0]['proof']['history'][0]['x'][0]=1
        self.assertEqual(restored[0]['proof']['history'][1]['x'],[0])
        self.assertEqual(restored[1]['proof']['history'][0]['x'],[0])
        self.assertEqual(events[0]['proof']['history'][0]['x'],[0])
        self.assertEqual(wire['blocks'][0]['value']['x'],[0])
        wire['blocks'][0]['value']['x'][0]=2
        self.assertEqual(events[0]['proof']['history'][0]['x'],[0])

    def test_context_and_storage_id_do_not_merge_scope(self):
        events=[observation([{'same':'bytes'}])]
        first=c.pack(events,self.context)
        other=c.context(dict(owner='one protected owner',scope='other'))
        second=c.pack(events,other)
        self.assertNotEqual(first['blocks'][0]['ref'],second['blocks'][0]['ref'])
        with self.assertRaises(c.Invalid):c.unpack(first,other)
        changed=copy.deepcopy(first);changed['blocks']=second['blocks']
        with self.assertRaises(c.Invalid):c.unpack(changed,self.context)

    def test_closed_envelope_block_and_event_shapes(self):
        wire=c.pack([observation([{'a':1}])],self.context)
        for change in ('extra','missing','encoding','block-extra','event-extra','inline-hidden','bool-length'):
            bad=copy.deepcopy(wire)
            if change=='extra':bad['extra']=None
            elif change=='missing':bad.pop('context')
            elif change=='encoding':bad['encoding']='unknown'
            elif change=='block-extra':bad['blocks'][0]['extra']=None
            elif change=='event-extra':bad['events'][0]['extra']=None
            elif change=='inline-hidden':bad['events'][0]=dict(event=observation([{'a':1}]),history=None)
            else:bad['blocks'][0]['ref']['length']=True
            with self.subTest(change=change),self.assertRaises(c.Invalid):c.unpack(bad,self.context)

    def test_digest_length_and_payload_substitution_refuse(self):
        wire=c.pack([observation([{'a':1}])],self.context)
        for change in ('digest','length','payload','reference'):
            bad=copy.deepcopy(wire)
            if change=='digest':bad['blocks'][0]['ref']['digest']=c.BUDGET_CONTEXT
            elif change=='length':bad['blocks'][0]['ref']['length']+=1
            elif change=='payload':bad['blocks'][0]['value']['a']=2
            else:bad['events'][0]['history'][0]['length']+=1
            with self.subTest(change=change),self.assertRaises(c.Invalid):c.unpack(bad,self.context)

    def test_missing_extra_duplicate_and_unordered_blocks_refuse(self):
        wire=c.pack([observation([{'a':1},{'b':2}])],self.context)
        for change in ('missing','extra','duplicate','order'):
            bad=copy.deepcopy(wire)
            if change=='missing':bad['blocks'].pop()
            elif change=='extra':bad['events'][0]['history'].pop()
            elif change=='duplicate':bad['blocks'].insert(0,copy.deepcopy(bad['blocks'][0]))
            else:bad['blocks'].reverse()
            with self.subTest(change=change),self.assertRaises(c.Invalid):c.unpack(bad,self.context)

    def test_collision_cannot_merge_distinct_complete_values(self):
        with patch.object(c,'_digest',return_value=c.BUDGET_CONTEXT):
            with self.assertRaisesRegex(c.Invalid,'collision'):
                c.pack([observation([{'a':1},{'a':2}])],self.context)

    def test_native_payload_reference_lookalikes_stay_literal(self):
        value={'ref':{'digest':c.BUDGET_CONTEXT,'length':12},'history':[{'cycle-looking':c.BUDGET_CONTEXT}]}
        _,restored=self.roundtrip([observation([value])])
        self.assertEqual(restored[0]['proof']['history'][0],value)

    def test_false_and_zero_native_blocks_are_distinct(self):
        wire,_=self.roundtrip([observation([False,0])])
        self.assertEqual(len(wire['blocks']),2)

    def test_exact_physical_node_limits_and_closure_reserve(self):
        base=c.measure(c.pack([[]],self.context))[1]['nodes']
        for limit,closing in ((180000,False),(200000,True)):
            wire=c.pack([[None]*(limit-base)],self.context,closing=closing)
            self.assertEqual(c.measure(wire)[1]['nodes'],limit)
            with self.assertRaises(c.Capacity):c.pack([[None]*(limit-base+1)],self.context,closing=closing)
        event=[None]*(180001-base)
        self.assertFalse(c.room([],event,'observe'))
        self.assertTrue(c.room([],event,'invalidate'))

    def test_physical_byte_limit_does_not_hide_uncompressed_bytes(self):
        base=len(c.measure(c.pack([''],self.context))[0])
        event='x'*(30*c.MIB-base)
        self.assertEqual(len(c.measure(c.pack([event],self.context))[0]),30*c.MIB)
        with self.assertRaises(c.Capacity):c.pack([event+'x'],self.context)
        c.pack([event+'x'],self.context,closing=True)

    def test_depth_cycles_keys_and_unsupported_values_refuse(self):
        cycle=[];cycle.append(cycle)
        for value in (cycle,(),1.5,{False:1},2**53,object()):
            with self.subTest(kind=type(value).__name__),self.assertRaises(c.Invalid):c.pack([value],self.context)
        deep=0
        for _ in range(97):deep=[deep]
        with self.assertRaises(c.Capacity):c.pack([deep],self.context)

    def test_event_count_reserves_a_real_final_row(self):
        events=[{}]*23
        self.roundtrip(events)
        with self.assertRaises(c.Capacity):c.pack([*events,{}],self.context)
        self.roundtrip([*events,{}],closing=True)
        with self.assertRaises(c.Capacity):c.pack([*events,{},{}],self.context,closing=True)
        self.assertFalse(c.room(events,{},'observe'));self.assertTrue(c.room(events,{},'invalidate'))

    def test_native_ref_expansion_is_checked_before_copy(self):
        wire=c.pack([observation([[None]*100001])],self.context)
        wire['events'][0]['history']*=2
        with patch.object(c.copy,'deepcopy',side_effect=AssertionError('copied before bounds')):
            with self.assertRaisesRegex(c.Capacity,'native-nodes'):c.unpack(wire,self.context)

    def test_global_expansion_is_checked_before_copy(self):
        event=observation([[None]*99900])
        wire=c.pack([event]*10,self.context)
        wire['events'].append(copy.deepcopy(wire['events'][0]))
        with patch.object(c.copy,'deepcopy',side_effect=AssertionError('copied before bounds')):
            with self.assertRaisesRegex(c.Capacity,'expanded-nodes'):c.unpack(wire,self.context)

    def test_repeated_expanded_byte_cost_is_checked_before_copy(self):
        event=observation(['x'*(2*c.MIB)])
        wire=c.pack([event]*10,self.context)
        wire['events']*=2
        with patch.object(c.copy,'deepcopy',side_effect=AssertionError('copied before bounds')):
            with self.assertRaisesRegex(c.Capacity,'expanded-bytes'):c.unpack(wire,self.context)

    def test_failed_staging_leaves_complete_original_carriage_unchanged(self):
        events=[observation([{'known':'adverse'}])];wire=c.pack(events,self.context)
        before=c.dumps(wire,self.context)
        with self.assertRaises(c.Capacity):c.pack([*events,[None]*200000],self.context)
        self.assertEqual(c.dumps(wire,self.context),before)
        self.assertEqual(c.unpack(wire,self.context),events)

    def test_json_duplicate_keys_noncanonical_and_invalid_utf8_refuse(self):
        wire=c.pack([observation([{'x':'汉"\\[]{}'}])],self.context);data=c.dumps(wire,self.context)
        self.assertEqual(c.loads(data,self.context),wire)
        cases=[b' '+data,b'\xff',b'{"encoding":0,"encoding":1}',b'NaN',b'{"x":"\\ud800"}']
        for value in cases:
            with self.subTest(value=value[:40]),self.assertRaises(c.Invalid):c.loads(value,self.context)

    def test_wire_lexical_limits_precede_json_allocation(self):
        for value in (b'['*97+b'0'+b']'*97,b'['+b'0,'*180000+b'0]',b' '*(30*c.MIB+1)):
            with patch.object(c.json,'loads',side_effect=AssertionError('parsed before bounds')):
                with self.assertRaises(c.Capacity):c.loads(value,self.context)

    def test_scalar_token_bounds_precede_json_allocation(self):
        cases=(b'9'*100000,b'-' + b'9'*17,b'9007199254740992',b'-9007199254740992',
               b'01',b'1e2',b'1.5',b'truex',b'null0',b'false'*10000)
        for value in cases:
            with self.subTest(value=value[:24]),patch.object(c.json,'loads',side_effect=AssertionError('parsed before scalar bounds')):
                with self.assertRaises(c.Invalid):c.loads(value,self.context)
        wire=c.pack([9007199254740991,-9007199254740991,True,False,None],self.context)
        self.assertEqual(c.loads(c.dumps(wire,self.context),self.context),wire)

    def test_aggregate_byte_refusal_precedes_canonical_allocation(self):
        cases=[(['x'*1024]*1000,1024),
               (['汉'*512]*100,1024),
               (['\x00'*512]*100,1024),
               ({'汉':None},len(c.rfc8785.dumps({'汉':None}))-1),
               ({'a':[], 'b':{}},len(c.rfc8785.dumps({'a':[], 'b':{}}))-1),
               ([None]*100,500),
               ('𐀀'*4097,16389)]
        for value,limit in cases:
            with self.subTest(limit=limit),patch.object(c.rfc8785,'dumps',side_effect=AssertionError('encoded before aggregate bounds')):
                with self.assertRaisesRegex(c.Capacity,'bytes'):c.measure(value,size=limit)

    def test_exact_jcs_byte_preflight_boundaries_and_mismatch_refusal(self):
        strings=['','ascii','汉𐀀','"\\', ''.join(map(chr,range(32))),
                 'a'*4095+'汉𐀀\n'+'b'*4097]
        values=[None,True,False,0,9007199254740991,-9007199254740991,[],{}]
        values+=strings
        values+=[[s,False,None,{'\x00':s,'𐀀':[]}] for s in strings]
        values+=[{s:[s,{},[],i]} for i,s in enumerate(strings)]
        for value in values:
            expected=c.rfc8785.dumps(value)
            with self.subTest(value_type=type(value).__name__,length=len(expected)):
                actual,summary=c.measure(value,size=len(expected))
                self.assertEqual(actual,expected);self.assertEqual(summary['bytes'],len(expected))
                with patch.object(c.rfc8785,'dumps',side_effect=AssertionError('encoded before exact byte refusal')):
                    with self.assertRaises(c.Capacity):c.measure(value,size=len(expected)-1)
        for value in ('\ud800','x'*4096+'\udfff',{'\ud800':0}):
            with patch.object(c.rfc8785,'dumps',side_effect=AssertionError('encoded invalid unicode')):
                with self.assertRaises(c.Invalid):c.measure(value)
        with patch.object(c.rfc8785,'dumps',return_value=b'wrong'):
            with self.assertRaisesRegex(c.Invalid,'canonical-byte-accounting'):c.measure(None)

    def test_queued_siblings_are_bounded_before_stack_growth(self):
        value=[None]*100000+[[None]*100000]
        with patch.object(c,'require',wraps=c.require) as checked:
            with self.assertRaisesRegex(c.Capacity,'nodes'):c.measure(value)
            self.assertLess(checked.call_count,10)

    def test_near_expansion_limit_cpu_rss_and_alias_isolation(self):
        began=time.monotonic();block=[{'n':None} for _ in range(30000)]
        events=[observation([block])]*11
        wire,restored=self.roundtrip(events)
        self.assertGreater(c.measure(restored,nodes=c.EXPANDED_NODES)[1]['nodes'],990000)
        restored[0]['proof']['history'][0][0]['n']=False
        self.assertIsNone(restored[1]['proof']['history'][0][0]['n'])
        print('ct74 near-bound elapsed=%.3fs rss_bytes=%d'%(time.monotonic()-began,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),flush=True)


if __name__=='__main__':unittest.main(verbosity=2)
