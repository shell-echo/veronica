"""Observe the original full third proof, never override its admission result."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import validate_production_activation as v
import test_consumption


def metrics(value):
    pending=[(value,0,False)];active=set();nodes=0;depth=0
    while pending:
        item,level,leave=pending.pop()
        if leave:active.remove(id(item));continue
        nodes+=1;depth=max(depth,level)
        if nodes>24*200000 or level>100:raise RuntimeError('CT74 diagnostic traversal bound')
        if type(item) in (dict,list):
            if id(item) in active:raise RuntimeError('CT74 diagnostic cyclic input')
            active.add(id(item));pending.append((item,level,True))
            children=list(item.keys())+list(item.values()) if type(item) is dict else item
            pending.extend((child,level+1,False) for child in children)
        elif not (item is None or type(item) in (str,bool,int)):
            raise RuntimeError('CT74 diagnostic unsupported value')
    data=v.c.common.rfc8785.dumps(value)
    if len(data)>32*1024*1024:raise RuntimeError('CT74 diagnostic dump exceeds unchanged 32-MiB bound')
    return dict(nodes=nodes,bytes=len(data),depth=depth,sha256=hashlib.sha256(data).hexdigest())


def main(directory):
    if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('CT74 native diagnostic requires -I -S -B')
    output=Path(directory);original=v.history_room;rejected=[];calls=[]
    case=test_consumption.ActualConsumptionTests('test_00_actual_two_member_dependency_qualification_evaluation_readiness_and_approval')
    def observed(history,event,action):
        admitted=original(history,event,action)
        # Preserve the native/old predicate result before any diagnostic work.
        if not admitted and not rejected:
            prior=copy.deepcopy(history);candidate=copy.deepcopy(event)
            row=dict(action=action,events_before=len(history),predicate_result=admitted,
                prior=metrics(history),event=metrics(event),candidate=metrics([history,event]))
            row['limits']=dict(events=24 if action=='invalidate' else 23,
                nodes=200000 if action=='invalidate' else 180000,
                bytes=(32 if action=='invalidate' else 30)*1024*1024)
            row['failed_dimensions']=[name for name in ('nodes','bytes') if row['candidate'][name]>row['limits'][name]]
            if len(history)>=row['limits']['events']:row['failed_dimensions'].append('events')
            rejected.append(dict(metrics=row,history=prior,pending=candidate))
            print('ct74 exact rejected '+json.dumps(row,sort_keys=True),file=sys.stderr,flush=True)
        calls.append(dict(action=action,events_before=len(history),result=admitted))
        return admitted
    class Result(unittest.TextTestResult):
        def addError(self,test,error):
            self.original_error=error[1];super().addError(test,error);self.stop()
        def addFailure(self,test,error):super().addFailure(test,error);self.stop()
    with v.u.base.validation_construction_cache():
        with patch.object(v,'history_room',side_effect=observed):
            result=unittest.TextTestRunner(verbosity=2,resultclass=Result).run(unittest.TestSuite([case]))
            if result.testsRun!=1 or len(result.errors)!=1 or result.failures or len(rejected)!=1:
                raise RuntimeError('CT74 diagnostic did not reproduce one exact original rejection')
            error=result.original_error
            if not isinstance(error,v.u.ERRORS) or getattr(error,'code',None)!='history-limit':
                raise RuntimeError('CT74 diagnostic encountered a different failure')
            measured=rejected[0];owner=case.h.model
            if measured['metrics']['action']!='observe' or measured['metrics']['events_before']!=4:
                raise RuntimeError('CT74 diagnostic did not reach third observation')
            history=owner.history()
            if not owner._closed or history[:-1]!=measured['history'] or history[-1]!=dict(kind='ct72-capacity-closed',now=case.chain.now,reason='capacity'):
                raise RuntimeError('CT74 diagnostic closure did not retain exact committed history')
            restored=v.Model(owner.config,history)
            if not v.u.m.same(restored.snapshot(),owner.snapshot()):
                raise RuntimeError('CT74 diagnostic actual closure replay mismatch')
            full=dict(config=owner.config,history_before=measured['history'],pending=measured['pending'],history_after=history)
            data=v.c.common.rfc8785.dumps(full)
            if len(data)>32*1024*1024:raise RuntimeError('CT74 complete diagnostic capture exceeds bound')
            path=output/'complete-counterexample.json';path.write_bytes(data)
            report=dict(measured['metrics'],closure=metrics(history),closure_replay=True,
                capture=dict(file=path.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()),
                predicate_calls=calls,original_error=error.code,original_test_passed=False)
            (output/'measurement.json').write_text(json.dumps(report,indent=2)+'\n')
            print('ct74 measurement complete '+json.dumps(report,sort_keys=True),file=sys.stderr,flush=True)
    assert v.u.base._DRAFT.__dict__['check_schema'] is v.u.base._META_DESCRIPTOR
    assert all(module.canonical is v.u.base._GATE_CANONICAL for module in v.u.base._CANONICAL_MODULES)
    return 0
