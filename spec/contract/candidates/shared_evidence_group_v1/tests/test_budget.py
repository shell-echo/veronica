"""Lossless capacity accounting, separate from complete integrity encoding."""
import copy
import unittest
import admission as a


def nodes(value):
    pending=[value];count=0
    while pending:
        item=pending.pop();count+=1
        if type(item) is dict:pending.extend(item);pending.extend(item.values())
        elif type(item) in (list,tuple):pending.extend(item)
    return count


def restore(value):
    if type(value) is not list:return value
    kind,body=value
    if kind=='dict':return {key:restore(child) for key,child in body.items()}
    if kind=='map':return {restore(key):restore(child) for key,child in body}
    return (tuple if kind=='tuple' else list)(restore(child) for child in body)


class BudgetProjectionTests(unittest.TestCase):
    def test_types_keys_complete_fields_and_mutation_remain_distinct(self):
        values=[None,False,0,True,1,'1',[],(),{},['tuple',[]],
                {1:'a'},{'1':'a'},{('head','1'):{'events':[None,True,7,'all retained']}}]
        encoded=[a.raw(a.bounds.budget_state(value)) for value in values]
        self.assertEqual(len(encoded),len(set(encoded)))
        for value in values:
            projected=a.bounds.budget_state(value)
            self.assertEqual(a.state(restore(projected)),a.state(value))
            self.assertGreaterEqual(nodes(projected),nodes(value))
        source={'events':[{'proof':{'journal':['first','second']}}],'owner':{('result','1'):False}}
        detached=copy.deepcopy(source);detached['events'][0]['proof']['journal'][1]='changed'
        self.assertNotEqual(a.raw(a.bounds.budget_state(source)),a.raw(a.bounds.budget_state(detached)))
        self.assertNotEqual(a.digest(a.state(source)),a.digest(a.state(detached)))
        reordered=dict(reversed(list(source.items())))
        self.assertEqual(a.raw(a.bounds.budget_state(source)),a.raw(a.bounds.budget_state(reordered)))
        self.assertEqual(a.state({'x':1}),['dict',[[['str','x'],['int',1]]]])

    def test_unchanged_node_byte_limits_and_closure_reserve(self):
        # Root list adds three projection nodes; all scalar leaves remain present.
        self.assertEqual(nodes(a.bounds.budget_state([None]*179997)),180000)
        self.assertTrue(a.bounds.within_state([None]*179997))
        self.assertFalse(a.bounds.within_state([None]*179998))
        self.assertTrue(a.bounds.within_state([None]*179998,closing=True))
        self.assertFalse(a.bounds.within_state([None]*199998,closing=True))
        large={'complete':'x'*(31*1024*1024)}
        self.assertFalse(a.bounds.within_state(large))
        self.assertTrue(a.bounds.within_state(large,closing=True))
        self.assertEqual(restore(a.bounds.budget_state(large)),large)

    def test_unsupported_cycles_and_depth_cannot_hide_state(self):
        class UnknownKey:
            def __repr__(self):raise AssertionError('must reject without executing unknown repr')
        for value in (1.5,b'bytes',object(),{frozenset({1}):'value'},{UnknownKey():'value'}):
            with self.assertRaises(a.ERRORS):a.bounds.budget_state(value)
        cycle=[];cycle.append(cycle)
        with self.assertRaises(a.ERRORS):a.bounds.budget_state(cycle)
        deep=None
        for _ in range(98):deep=[deep]
        self.assertFalse(a.bounds.within_state(deep))


if __name__=='__main__':unittest.main()
