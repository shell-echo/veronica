"""Digest-bound one-shot T6 build, lifecycle experiment and raw-first result."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import host
import adapter
import fixtures
import reference

HERE=Path(__file__).resolve().parent; BASE=HERE.parents[1]; ROOT=BASE.parents[1]
sys.path.append(str(BASE/'t2_t3_bounded_runtime'))
import terminal
CANDIDATES={'apple-container':('apple-container-1.4.1-vminit',),'boxlite':('boxlite-unavailable',),
            'docker-desktop':('docker-desktop-unavailable',),'t6-reference-harness':('independent-memory-reference',)}


def candidate_digest():
    h=hashlib.sha256()
    for p in sorted([*HERE.rglob('*.py'),HERE/'probe.go',HERE/'INPUTS.json',HERE/'SPEC.md']):
        h.update(p.relative_to(HERE).as_posix().encode()+b'\0'+p.read_bytes()+b'\0')
    return h.hexdigest()


def reducer():
    spec=importlib.util.spec_from_file_location('t6_baseline',BASE/'f5_baseline_v1/t6_reducer.py')
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m


def preflight():
    if sys.version_info[:3]!=(3,9,6): raise ValueError('host Python drift')
    inputs=json.loads((HERE/'INPUTS.json').read_text())
    for name,expected in inputs['repository'].items():
        if host.sha(ROOT/name)!=expected: raise ValueError('repository input drift: '+name)
    for name,expected in inputs['host'].items():
        if host.sha(name)!=expected: raise ValueError('host input drift: '+name)
    for name,expected in inputs['go_trees'].items():
        if host.tree_digest(host.GOROOT/name)!=expected: raise ValueError('Go tree drift: '+name)
    host.cached_inputs()
    state=json.loads((host.APP/'state.json').read_text())
    if state.get(host.IMAGE,{}).get('digest')!='sha256:aa6ab59d0938f7fadb54ac27e80959bdd2f1dafa8050011086d5f8ab1350fd6c':
        raise ValueError('cached image reference drift')
    p=subprocess.run([sys.executable,'-B',str(BASE/'t2_t3_bounded_runtime/run.py')],capture_output=True,timeout=30)
    if p.returncode: raise ValueError('accepted r24 consumption failed')
    return inputs


def reduce_result(record):
    if record['errors'] or not record['cleanup']: return 'unknown'
    m=reducer(); candidates=[]
    if len(record['runs'])!=12: return 'unknown'
    for family,(candidate,) in CANDIDATES.items():
        rows=[r for r in record['runs'] if r['family']==family]
        if [r['index'] for r in rows]!=[0,1,2] or [r['run_id'] for r in rows]!=['t6-'+family+'-'+str(i) for i in range(3)]:
            return 'unknown'
        runs=[]
        available=family in ('apple-container','t6-reference-harness')
        for row in rows:
            if row['outcome']!=('pass' if available else 'unknown') or row['candidate_available']!=available: return 'unknown'
            observations=row['observations']
            if set(o['fixture'] for o in observations)!=set(m.REQUIRED_FIXTURES) or len(observations)!=14: return 'unknown'
            fs=[]
            for name in m.REQUIRED_FIXTURES:
                o=next(x for x in observations if x['fixture']==name)
                negative=name in m.NEGATIVE_PRE_CLI_FIXTURES
                timeout=name=='destroy-timeout-unknown'
                fs.append(m.FixtureRecord(name,m.RunOutcome.PASS if available else m.RunOutcome.UNKNOWN,
                    None if available else 'candidate-unavailable',host.digest(o),
                    o['adapter_rejected'] if available and negative else None,
                    o['cli_invocations_before'] if available and negative else (None if available else 0),
                    o['cli_invocations_after'] if available and negative else (None if available else 0),
                    o['expected_unknown_observed'] if available and timeout else None,
                    o['resource_treated_absent'] if available and timeout else None))
            runs.append(m.RunRecord('T6',family,candidate,row['run_id'],row['index'],available,tuple(fs),
                        m.CleanupState.SUCCEEDED,host.digest(observations)))
        candidates.append(m.CandidateRecord('T6',family,candidate,tuple(runs)))
    return m.derive_t6(candidates,CANDIDATES,True,False,None,False).value


class TerminalTimeout(BaseException): pass

def terminal_expired(signum,frame): raise TerminalTimeout('T6 terminal deadline; manual residue inspection required')


def finish(record, supervisor, root, owned, authorities, shared_before, foreign):
    signal.signal(signal.SIGALRM,terminal_expired);signal.setitimer(signal.ITIMER_REAL,60)
    failures=[]
    if supervisor:
        supervisor.deadline=time.monotonic()+60
        for runtime in reversed(owned):
            try: runtime.destroy(cleanup=True)
            except Exception as e: failures.append('resource: '+str(e))
        for a in authorities:
            try: a.close()
            except Exception as e: failures.append('lease: '+str(e))
        try:
            supervisor.stop_groups()
            for child in supervisor.children: supervisor.stop(child)
            while supervisor.selector.get_map(): supervisor.tick()
            record['output_eof']=True
            record['foreign_unchanged']=host.digest([x for x in supervisor.listing() if x['id'] not in supervisor.ids])==foreign
            record['shared_unchanged']=host.sha(host.APP/'state.json')==shared_before
            host.cached_inputs()
            if not record['foreign_unchanged'] or not record['shared_unchanged']: failures.append('shared/foreign drift')
        except Exception as e: failures.append('host cleanup: '+str(e))
        # Dedicated terminal BaseException bypasses remaining work; never restart its budget.
        supervisor.close()
        record['children_reaped']=len(supervisor.children)
        record['resources']=supervisor.stats
        record['commands']=supervisor.commands
    if root and not failures:
        shutil.rmtree(root)
    record['cleanup']=not failures and (root is None or not root.exists())
    record['errors']+=failures
    terminal.exclusive_json(HERE/'OBSERVATION.json',record)
    result=dict(record,proposed_T6='unknown')
    try: result['proposed_T6']=reduce_result(record)
    except Exception as e: result['errors']=record['errors']+['reduction: '+str(e)]
    terminal.exclusive_json(HERE/'RESULT.json',result)
    return 0 if result['proposed_T6']=='pass' else 2


def execute(reviewed):
    preflight()
    if reviewed!=candidate_digest(): raise ValueError('reviewed digest mismatch')
    if shutil.disk_usage(BASE).free<8<<30: raise ValueError('8 GiB free required')
    if any((HERE/n).exists() for n in ('START.json','OBSERVATION.json','RESULT.json')): raise ValueError('consumed invocation')
    token=secrets.token_hex(8);ids=['tf00-t6-'+token+'-'+str(i) for i in range(3)]
    terminal.exclusive_json(HERE/'START.json',dict(candidate_digest=reviewed,owned_ids=ids,label=token))
    record=dict(candidate_digest=reviewed,runs=[],errors=[],cleanup=False,owned_ids=ids)
    root=None;supervisor=None;owned=[];authorities=[];shared_before=None;foreign=None
    with terminal.Signals() as sig:
        sig.previous[signal.SIGHUP]=signal.signal(signal.SIGHUP,sig.interrupted)
        try:
            signal.setitimer(signal.ITIMER_REAL,600)
            root=Path(tempfile.mkdtemp(prefix='.tf00-remaining-t6-',dir=BASE)).resolve();record['scratch']=str(root)
            supervisor=host.Host(root,ids)
            rows=supervisor.listing();foreign=host.digest(rows);shared_before=host.sha(host.APP/'state.json')
            if any(x['id'] in ids for x in rows) or any((host.APP/'containers'/i).exists() for i in ids): raise RuntimeError('owned ID collision')
            record['foreign_fingerprint']=foreign;record['shared_fingerprint']=shared_before
            canary=root/'host-only-canary';canary.write_text('synthetic-host-only\n')
            # Reference proceeds independently and never claims a real VM/physical controller kill.
            for i in range(3):
                a=reference.Reference();r=adapter.ModelResource()
                observations=fixtures.matrix(a,r,'t6-reference-'+str(i),canary)
                record['runs'].append(dict(family='t6-reference-harness',index=i,run_id='t6-t6-reference-harness-'+str(i),
                    candidate_available=True,outcome='pass',observations=observations))
            m=reducer()
            for family in ('boxlite','docker-desktop'):
                for i in range(3):
                    record['runs'].append(dict(family=family,index=i,run_id='t6-'+family+'-'+str(i),candidate_available=False,
                        outcome='unknown',observations=[dict(fixture=f,reason='candidate-unavailable',executed=False) for f in m.REQUIRED_FIXTURES]))
            mount=host.build(supervisor);record['guest_elf_sha256']=host.sha(mount/'probe')
            for i,identity in enumerate(ids):
                a=adapter.Durable(supervisor,root/('lease-'+str(i)));authorities.append(a)
                r=adapter.Apple(supervisor,identity,token,mount,foreign);owned.append(r)
                row=dict(family='apple-container',index=i,run_id='t6-apple-container-'+str(i),candidate_available=True,
                         outcome='unknown',observations=[]);record['runs'].append(row)
                row['observations']=fixtures.matrix(a,r,identity,canary);row['outcome']='pass';a.close()
        except BaseException as e: record['errors'].append(type(e).__name__+': '+str(e))
        finally: sig.finalizing()
        return finish(record,supervisor,root,owned,authorities,shared_before,foreign)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');parser.add_argument('--reviewed-digest')
    args=parser.parse_args()
    if args.execute: raise SystemExit(execute(args.reviewed_digest))
    preflight();print(json.dumps(dict(candidate_digest=candidate_digest(),executed_target=False)))
