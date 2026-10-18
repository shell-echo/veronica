"""Audit a retained complete counterexample without rebuilding any owner chain."""
import hashlib
import json
from pathlib import Path

import measure


def read(path,limit):
    if not path.is_file() or any(p.is_symlink() for p in (path,*path.parents)):
        raise RuntimeError('CT74 audit input path')
    with path.open('rb') as source:data=source.read(limit+1)
    if len(data)>limit:raise RuntimeError('CT74 audit input size')
    return data


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise RuntimeError('CT74 audit duplicate JSON key')
        result[key]=value
    return result


def crosscheck(value,expected):
    # A separate recursive count and standard-library JSON size cross-check the
    # iterative observer. JCS ordering changes no byte length for these JSON-only
    # values; authoritative canonical bytes/digests still use pinned RFC 8785.
    def visit(item,level):
        if type(item) is dict:children=[*item.keys(),*item.values()]
        elif type(item) is list:children=item
        else:return 1,level
        rows=[visit(child,level+1) for child in children]
        return 1+sum(row[0] for row in rows),max([level,*[row[1] for row in rows]])
    nodes,depth=visit(value,0)
    size=len(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())
    if (nodes,size,depth)!=(expected['nodes'],expected['bytes'],expected['depth']):
        raise RuntimeError('CT74 audit independent count/size/depth mismatch')


def audit(directory):
    directory=Path(directory)
    report=json.loads(read(directory/'measurement.json',1048576),object_pairs_hook=unique_object)
    data=read(directory/'complete-counterexample.json',32*1024*1024)
    if report['capture']!=dict(file='complete-counterexample.json',bytes=len(data),sha256=hashlib.sha256(data).hexdigest()):
        raise RuntimeError('CT74 audit complete capture identity')
    full=json.loads(data,object_pairs_hook=unique_object)
    if set(full)!={'config','history_before','pending','history_after'}:
        raise RuntimeError('CT74 audit complete capture shape')
    if measure.v.c.common.rfc8785.dumps(full)!=data:
        raise RuntimeError('CT74 audit complete capture is not canonical')
    prior,event,closed=full['history_before'],full['pending'],full['history_after']
    measured=dict(prior=measure.metrics(prior),event=measure.metrics(event),candidate=measure.metrics([prior,event]),closure=measure.metrics(closed))
    for name,value in (('prior',prior),('event',event),('candidate',[prior,event]),('closure',closed)):
        crosscheck(value,measured[name])
    if measured['candidate']['nodes']!=1+measured['prior']['nodes']+measured['event']['nodes'] or measured['candidate']['bytes']!=3+measured['prior']['bytes']+measured['event']['bytes']:
        raise RuntimeError('CT74 audit complete candidate arithmetic mismatch')
    if any(report[name]!=value for name,value in measured.items()):
        raise RuntimeError('CT74 audit original metrics mismatch')
    limits=dict(events=23,nodes=180000,bytes=30*1024*1024)
    if report['limits']!=limits or report['action']!='observe' or report['events_before']!=len(prior) or len(prior)!=4:
        raise RuntimeError('CT74 audit original observation boundary')
    if report['predicate_result'] is not False or report['original_test_passed'] is not False or report['original_error']!='history-limit':
        raise RuntimeError('CT74 audit original failure disposition')
    if measure.v.history_room(prior,event,'observe') is not False:
        raise RuntimeError('CT74 audit original refusal not reproduced')
    if closed[:-1]!=prior or closed[-1]!=dict(kind='ct72-capacity-closed',now=event['request']['now'],reason='capacity') or report['closure_replay'] is not True:
        raise RuntimeError('CT74 audit complete closure retention')
    failed=[name for name in ('nodes','bytes') if measured['candidate'][name]>limits[name]]
    if len(prior)>=23:failed.append('events')
    if report['failed_dimensions']!=failed:
        raise RuntimeError('CT74 audit original failed dimensions mismatch')
    # Unlike the one-shot observer report, audit explicitly includes native depth.
    if measured['candidate']['depth']>96:failed.append('depth')
    native_error=None
    try:measure.v.u.l.a.raw([prior,event])
    except measure.v.u.ERRORS as error:native_error=error.code
    observations=[row for row in [*prior,event] if row.get('kind')=='ct72-activation-observation']
    histories=[measure.metrics(row['proof']['history']) for row in observations]
    return dict(complete_capture_verified=True,original_test_passed=False,
        old_predicate=False,events_before=len(prior),events_pending=len(prior)+1,
        failed_dimensions=failed,limits=dict(limits,depth=96),**measured,
        excess_nodes=max(0,measured['candidate']['nodes']-limits['nodes']),
        native_hard_codec_error=native_error,complete_producer_histories=histories,
        all_producer_histories_identical=len({row['sha256'] for row in histories})==1,
        actual_closure_replay_in_original_diagnostic=True)
