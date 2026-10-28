"""Pure, unissued CT08 adapters. Projection never grants access or performs recovery."""
import copy
import validate_conversation as v

c, need = v.c, v.need
v.launcher.checked(v.ROOT.parent/'execution_v1/schemas/execution.schema.json', v.E_SCHEMA_SHA)
ex = v.launcher.load_checked('validate_execution', v.ROOT.parent/'execution_v1/validate_execution.py', v.E_SHA)


def provenance(ref):
    # Distinct namespace and exact identity bytes, not a reference to an invented owner fact.
    return {'kind':'provenance', 'id':'ct08:'+c.digest(ref), 'revision':'1', 'digest':c.digest(ref)}


def project_sources(database, subject):
    """Structural export only. A future CT07 consume needs new exact owner predicates."""
    db=v.Database(database,v.Schemas());db.closure(subject)
    if subject['kind']=='history':
        body=v.history(db,subject)
        inputs=[(mr,db.resolve(mr,'message')['content']) for mr in body['messages']]
        session=None;origin='history'
    else:
        need(subject['kind']=='memory','projection-subject')
        body=v.memory(db,subject)
        inputs=([(entry['message'],entry['source']) for entry in body['history_entries']] if body['history'] is not None
                else [(subject,s) for s in c.cut(db,body['cut'])['sources']])
        session=body['origin_session'];origin='memory'
    records=[];sources=[]
    for i,(identity,source) in enumerate(inputs):
        p,depth=c.source(db,source);p=copy.deepcopy(p)
        old=p['derivation'];uncertainty=old['uncertainty'].copy() if old else []
        p.update(origin=origin,session=session,invocation=None,completeness='not-output')
        p['provenance'] += [provenance(subject),provenance(identity)]
        # Preserve all original output semantics in the exact ancestor. Do not turn
        # output completeness into a Conversation/Memory completion declaration.
        p['derivation']={'sources':[source], 'coverage':[{'source':source,'retained':[u['id'] for u in p['units']],'omitted':[]}],
                         'operations':['projection'],'loss':'lossless','reason':'CT08 exact source projection',
                         'uncertainty':uncertainty,'depth':str(depth+1)}
        r=c.record('source','ct08:'+c.digest([subject,identity,str(i)]),p)
        records.append(r);sources.append(r['ref'])
    cut=c.record('cut','ct08:'+c.digest(subject),{'lineage':body['lineage'],'sources':sources})
    records.append(cut)
    check=v.Database({'records':database['records']+records,'current':database['current']},v.Schemas())
    check.closure(cut['ref']);c.cut(check,cut['ref'])
    return copy.deepcopy({'records':records,'cut':cut['ref'],'operation_authorized':False,'platform_gate':False})


def check_source_composition(model, source_envelope, consumer_envelope):
    """Require a current exact native read/reuse and the distinct CT07 consumption."""
    q=source_envelope['request']
    need(q['operation'] in ('conversation.read','memory.retrieve','memory.reuse','memory.export'),'source-operation')
    subject=q['history'] if q['operation']=='conversation.read' else q['memory']
    projected=project_sources(source_envelope['database'],subject)
    need(consumer_envelope['request']['operation']=='consume','source-consumer-operation')
    native=c.Database(consumer_envelope['database'],c.Schemas())
    context=native.resolve(consumer_envelope['request']['subject'],'context')
    need(context['cut']==projected['cut'],'source-projection-cut')
    for r in projected['records']:
        need(native.resolve(r['ref'])==r['payload'],'source-projection-bytes')
    result=c.validate(consumer_envelope)
    source_result=model.check_read(source_envelope)
    need(source_result['disposition']=='read' and source_result['source']==subject,'source-current')
    return copy.deepcopy(result | {'native_source_correspondence':True})


def bundle_cut(ref):
    need(ref['kind']=='source-bundle','bundle-kind')
    return {'kind':'cut','id':'ct08/bundle/'+ref['id'],'revision':ref['revision'],'digest':ref['digest']}


def replay(trace,database):
    """Re-execute actual CT06 envelopes and project only emitted immutable facts."""
    need(type(trace) is list and 0<len(trace)<=256,'trace-size')
    db=v.Database(database,v.Schemas())
    bundles={c.key(bundle_cut(r['ref'])):r for r in db.data['records'] if r['ref']['kind']=='source-bundle'}
    def bundle(cuts,lineage):
        need(len(cuts)==1,'bundle-cut-count')
        r=bundles.get(c.key(cuts[0]));need(r is not None and bundle_cut(r['ref'])==cuts[0],'bundle-cut-binding')
        db.closure(r['ref']);p=r['payload'];need(p['lineage']==lineage,'bundle-lineage')
        for name in ('context','history','workspace'):
            if p[name] is not None:
                s=db.resolve(p[name]);need(c.same_tenant(s['lineage'],lineage),'bundle-source-lineage')
                if name=='context':c.context(db,p[name])
                elif name=='history':c.cut(db,p[name])
                else:c.workspace(db,p[name])
        effects=db.resolve(p['effects'],'effects')
        v.unique(effects['pending']);v.unique(effects['reconciled'])
        need(not set(map(c.key,effects['pending'])) & set(map(c.key,effects['reconciled'])),'effect-coverage')
        need(p['provider_checkpoint'] is None or p['provider'] is not None,'provider-checkpoint-binding')
        v.unique([x['fencing'] for x in p['leases']]);v.unique([x['lease'] for x in p['leases']])
        return p
    def lease(p,fence):
        if fence is None:return None
        matches=[x['lease'] for x in p['leases'] if x['fencing']==fence]
        need(len(matches)==1,'bundle-fencing');return matches[0]
    machine=ex.Machine();records=[];runs={};checkpoints={};current={};actual={};results=[]
    for envelope in trace:
        before=len(machine.snapshot()['history']);result=machine.apply(envelope);results.append(result)
        state=machine.snapshot()
        for r in state['history'][before:]:
            rr,p=r['ref'],r['payload'];actual[c.key(rr)]=r
            if rr['kind']!='run':continue
            fact=p['fact'];lineage=dict(zip(('business','client','tenant','principal'),fact['lineage']))
            b=bundle(fact['cuts'],lineage)
            predecessor=None if p['predecessor'] is None else runs[c.key(p['predecessor'])]
            checkpoint=None
            if fact['checkpoint'] is not None:
                compact=state['checkpoints'][fact['checkpoint']['id']];cp=compact['payload']
                need(compact['ref']==fact['checkpoint'],'compact-checkpoint')
                if c.key(compact['ref']) not in checkpoints:
                    source=actual[c.key(cp['run'])]['payload']['fact']
                    cb=bundle(cp['cuts'],lineage)
                    need(cp['cuts']==source['cuts'],'checkpoint-bundle-drift')
                    need((cp['ownership'],cp['fencing'])==(source['ownership'],source['fencing']),'checkpoint-source-owner')
                    need(cp['side_effects']=='preserved-unresolved-until-owner-reconciliation','checkpoint-effects')
                    full=c.record('checkpoint','ct06/'+compact['ref']['id'],{'lineage':lineage,'source':runs[c.key(cp['run'])],
                         **{name:cb[name] for name in ('context','history','workspace','effects','plan','step','provider','provider_checkpoint')},
                         'old_lease':lease(cb,cp['fencing']),'old_fencing':cp['fencing']},compact['ref']['revision'])
                    checkpoints[c.key(compact['ref'])]=full['ref'];records.append(full)
                checkpoint=checkpoints[c.key(compact['ref'])]
            output=c.record('execution','ct06/'+rr['id'],{'lineage':lineage,'workorder':state['current']['workorder:'+fact['workorder']],
                'phase':fact['phase'],'outcome':fact['outcome'],'ownership':fact['ownership'],'predecessor':predecessor,
                **{name:b[name] for name in ('context','history','workspace')},'lease':lease(b,fact['fencing']),
                'fencing':fact['fencing'],'checkpoint':checkpoint},rr['revision'])
            records.append(output);runs[c.key(rr)]=output['ref'];current[c.slot(output['ref'])]=output['ref']
    check=v.Database({'records':database['records']+records,'current':[]},v.Schemas())
    for r in records:
        check.closure(r['ref'])
        if r['ref']['kind']=='execution':c.execution(check,r['ref'])
    return copy.deepcopy({'records':records,'current':list(current.values()),'execution_map':runs,'checkpoint_map':checkpoints,
                          'state':machine.snapshot(),'results':results,'operation_authorized':False,'platform_gate':False})


def check_composition(trace,database,envelope):
    """Check exact projection bytes before the existing CT07 recovery/observation oracle."""
    expected=replay(trace,database);native=c.Database(envelope['database'],c.Schemas())
    expected_records={c.key(r['ref']):r for r in expected['records']}
    current={c.slot(r):r for r in expected['current']}
    q=envelope['request'];need(q['operation'] in ('recover','reconnect'),'composition-operation')
    for ref in native.closure(q):
        if ref['kind'] in ('execution','checkpoint'):
            r=expected_records.get(c.key(ref))
            need(r is not None and r['ref']==ref and r['payload']==native.resolve(ref),'execution-projection')
            if native.current.get(c.slot(ref))==ref and ref['kind']=='execution':
                need(current.get(c.slot(ref))==ref,'execution-current')
    result=c.validate(envelope)
    return copy.deepcopy(result | {'ct06_correspondence':True})
