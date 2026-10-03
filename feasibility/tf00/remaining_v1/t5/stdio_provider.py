"""Independent synthetic stdio provider: process-owned in-memory command state."""
import json
import sys


def apply(jobs,req):
    identity=req['id'];text=req['payload']
    if identity in jobs:
        old=jobs[identity]
        answer=dict(old['reply']) if old['text']==text else dict(id=identity,status='conflict',output='')
    else:
        answer=dict(id=identity,status=('cancelled' if req['op']=='cancel' else 'completed'),
                    output=('' if req['op']=='cancel' else 'OK:'+''.join(c.upper() for c in text)))
        jobs[identity]={'text':text,'reply':dict(answer)}
    if text=='INJECT_PRIVATE':answer['worker_pid']='private'
    if text=='INJECT_WRONG_ID':answer['id']='foreign'
    return answer


def main():
    jobs={};sequence=0
    print(json.dumps({'ready':True}),flush=True)
    while True:
        line=sys.stdin.buffer.readline(4097)
        if not line:return
        if len(line)>4096:raise ValueError('command size')
        req=json.loads(line)
        if set(req)!={'id','payload','op'} or req['op'] not in ('invoke','cancel'):raise ValueError('command shape')
        sequence+=1
        answer=apply(jobs,req)
        print(json.dumps({'reply':answer,'process_sequence':sequence}),flush=True)


if __name__=='__main__':main()
