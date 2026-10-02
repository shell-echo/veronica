"""Hand-written behavioral oracles shared by transport adapters.

The assertions use required outcomes/field values, not evolve() to predict them.
Each fixture gets a fresh subject. Adapters separately report physical faults.
"""
import json
import model


def fenced(op, revision=0, generation=1, fence='synthetic-fence-1'):
    return dict(op=op, expected_revision=revision, generation=generation, fencing_token=fence)


def check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def t2(name, adapter):
    apply = adapter.apply
    if name in ('durable-wait', 'timer-observation'):
        before = adapter.state()
        adapter.wait(name == 'timer-observation')
        check(adapter.state() == before, 'timer/wait changed owner state')
        r = apply(fenced('checkpoint'))
        check(r['after']['platform_watermark'] == 1, 'checkpoint after wait')
    elif name.startswith('wall-clock-skew'):
        clock = 10**9 if name.endswith('forward') else -10**9
        r = apply({'op':'observe','wall_clock':clock,'temporal_timer_state':'fired'})
        check(r['before']==r['after'], 'skew became authority')
        check(apply(fenced('complete',generation=0))['outcome']=='stale-fence','skew bypassed fence')
    elif name == 'pause-resume':
        apply(fenced('pause'))
        adapter.pause_process()
        check(apply(fenced('complete',1))['outcome']=='lifecycle-rejected','paused completion')
        apply(fenced('resume',1))
        check(apply(fenced('complete',2))['after']['completion_revision']==3,'resume completion')
    elif name == 'cancel-revoke-race':
        adapter.race(fenced('cancel'),fenced('complete'))
        state=adapter.state()
        check(bool(state['cancellation_revision']) != bool(state['completion_revision']), 'race has zero or two winners')
        check(state['lifecycle_revision']==1 and state['platform_watermark']==1,'race revision multiplied')
    elif name == 'late-result':
        apply(fenced('cancel'))
        check(apply(fenced('complete'))['outcome']=='stale-fence','old token after revoke')
        r=apply(fenced('complete',1,2,'synthetic-fence-2'))
        check(r['outcome']=='lifecycle-rejected' and r['after']['completion_revision']==0,'late completion after cancel')
    elif name in ('crash-before-checkpoint','crash-after-checkpoint'):
        stage='before-commit' if name=='crash-before-checkpoint' else 'after-commit'
        r=apply(fenced('checkpoint'),fault=stage)
        check(r['after']['platform_watermark']==1 and adapter.state()['platform_watermark']==1,'crash repeated/lost checkpoint')
    elif name == 'worker-workflow-version-migration':
        apply(fenced('checkpoint'))
        before=adapter.state()
        adapter.migrate()
        check(adapter.state()==before,'migration rewrote owner state')
        r=apply(fenced('complete',1))
        check(r['after']['completion_revision']==2,'migration failed completion')
        adapter.check_migration_format(r)
    elif name == 'exportable-platform-watermark':
        apply(fenced('checkpoint'))
        state=adapter.state()
        exported=json.loads(json.dumps(state))
        check(not any(k.startswith('temporal') for k in exported),'private history in exported owner state')
        adapter.export_check(exported)
        check(exported['platform_watermark']==1,'export watermark')
    elif name == 'stale-generation-fencing-rejection':
        check(apply(fenced('complete',generation=0))['outcome']=='stale-fence','stale generation')
        check(apply(fenced('complete',fence='foreign'))['outcome']=='stale-fence','foreign token')
    else:
        raise ValueError('unknown T2 case')


def t3(name, adapter):
    apply=adapter.apply
    chunk=dict(op='chunk',chunk_id='a',offset=0,payload='AB')
    if name=='stream-disconnect':
        adapter.disconnect(chunk)
        # Reconnect retransmits the same stable semantic chunk identity.
        apply(chunk)
        check(adapter.state()['delivery_revision']==1,'disconnect duplicated delivery')
    elif name=='stop-cancel-acknowledgement':
        r=apply({'op':'cancel'})
        check(r['after']['cancellation_revision']==1,'cancel acknowledgement missing')
        check(apply(chunk)['outcome']=='lifecycle-rejected','post-cancel chunk')
    elif name=='late-usage-after-cancel':
        apply({'op':'cancel'})
        r=apply({'op':'usage','usage_id':'u'})
        check(r['after']['usage_revision']==1 and r['after']['delivery_revision']==0,'late usage ownership')
        check(r['after']['final_receipt_digest'] is None,'usage created delivery receipt')
    elif name=='partial-delivery':
        r=apply(chunk)
        check(r['after']['resume_cursor']==2 and r['after']['final_receipt_digest'] is None,'partial promoted to final')
    elif name=='final-receipt':
        apply(chunk)
        state=adapter.state()
        check(apply({'op':'final','cursor':2,'digest':'wrong'})['outcome']=='final-rejected','final payload mismatch accepted')
        r=apply({'op':'final','cursor':2,'digest':state['partial_delivery_digest']})
        check(r['outcome']=='final-applied' and r['after']['final_receipt_digest'] is not None,'final missing')
    elif name=='duplicate-chunk':
        apply(chunk)
        check(apply(chunk)['outcome']=='duplicate-chunk','duplicate effect')
        check(apply(dict(chunk,payload='AC'))['outcome']=='chunk-conflict','conflicting duplicate')
        check(adapter.state()['delivery_revision']==1,'duplicate revision')
    elif name in ('reordered-chunk','overlapping-chunk'):
        if name=='overlapping-chunk':
            apply(chunk)
        offset=1 if name=='overlapping-chunk' else 2
        check(apply(dict(chunk,chunk_id='b',offset=offset))['outcome']=='offset-mismatch','bad ordering accepted')
    elif name=='resume-cursor-mismatch':
        apply(chunk)
        state=adapter.state()
        check(apply({'op':'resume','cursor':1,'digest':state['partial_delivery_digest']})['outcome']=='cursor-mismatch','cursor mismatch')
        check(apply({'op':'resume','cursor':2,'digest':state['partial_delivery_digest']})['outcome']=='resume-accepted','valid resume rejected')
    elif name=='backpressure-capacity-exhaustion':
        for i in range(2):
            apply({'op':'enqueue','chunk':str(i)})
        check(apply({'op':'enqueue','chunk':'overflow'})['outcome']=='backpressure','unbounded queue')
        check(adapter.state()['delivery_revision']==0,'queueing became delivery')
    elif name=='consumer-crash-cleanup':
        apply({'op':'enqueue','chunk':'queued'})
        apply(chunk,fault='before-commit')
        apply({'op':'usage','usage_id':'u'},fault='after-commit')
        apply({'op':'drop-queue'})
        state=adapter.state()
        check(state['queue']==[] and state['delivery_revision']==1 and state['usage_revision']==1,'crash cleanup or duplicate effect')
    else:
        raise ValueError('unknown T3 case')


class Reference:
    """Explicit model comparison; exceptions simulate crash windows, not worker death."""
    def __init__(self, store, subject, hypothesis):
        self.store,self.subject,self.hypothesis=store,subject,hypothesis
        self.sequence=0
        self.trace=[]
        store.create(subject,hypothesis)

    def apply(self,event,fault=None,timer=False):
        self.sequence+=1
        identity=str(self.sequence)
        if fault:
            def crash(stage):
                if stage==fault:
                    raise RuntimeError('synthetic crash')
            try:
                self.store.apply(self.subject,identity,event,crash)
            except RuntimeError:
                pass
        result=self.store.apply(self.subject,identity,event)
        self.trace.append({'event':event,'result':result,'fault':fault,'physical_fault':False})
        return result

    def race(self,left,right):
        self.apply(left)
        self.apply(right)

    def pause_process(self):
        self.trace.append({'model_pause':True,'physical_fault':False})

    def state(self):
        return self.store.read(self.subject)[1]

    def wait(self,timer):
        self.apply({'op':'observe','timer':timer})

    def migrate(self):
        self.trace.append({'model_migration':True,'physical_fault':False})

    def check_migration_format(self,result):
        pass

    def disconnect(self,event):
        self.apply(event)

    def export_check(self,state):
        target=self.subject+'-export'
        self.store.restore(target,self.hypothesis,state)
        check(self.store.read(target)[1]==state,'portable state import mismatch')
        try:
            self.store.restore(target+'-bad',self.hypothesis,dict(state,checkpoint_format='unsupported'))
        except ValueError:
            pass
        else:
            raise AssertionError('invalid checkpoint accepted')
        try:
            self.store.restore(target+'-absent',self.hypothesis,None)
        except ValueError:
            self.trace.append({'export_unavailable':'rejected-without-history-fallback'})
            return
        raise AssertionError('missing export accepted')
