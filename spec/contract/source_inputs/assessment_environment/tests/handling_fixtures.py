"""Untrusted synthetic handling inputs. Policy order, registry and currentness unproved."""
import copy
import contract as c
from test_contract import ref,identity

def basis(q,context,source):
    request=c.decode(c.handling_request(c.encode(q,'Query'),source,read_context_raw=context),'HandlingRequest')
    classification=dict(decision=ref('DataClassificationDecision','Data Classification Authority','classification-'+source['identity']['local_identity']),
        source=copy.deepcopy(source),representation=request['read_query']['context']['representation'],
        classifier_policy=ref('fixture.classifier-policy','unselected-classifier-policy-owner'),
        class_registry=ref('fixture.class-registry','unselected-registry-owner'),outcome='classified',
        outputs=[dict(type='DataClassRef',authority='unselected-registry-owner',identity=identity('DataClassRef','unregistered-class'),digest='sha256:'+'a'*64)],
        status='reported_current',cut_token='unverified-classification-cut')
    predicates={}
    for group,kind,owner in [('privacy','PrivacyBasisDecision','Privacy Access Authority'),('lifecycle','DataRetentionDecision','Data Lifecycle Authority'),('export','ExportEligibilityDecision','Export Governance Authority'),('content_safety','ContentSafetyDecision','Content Safety Authority')]:
        binding=dict(kind='applicable_refs',references=[copy.deepcopy(classification['decision'])]) if group=='content_safety' else dict(kind='full_sequence',sequence=[copy.deepcopy(classification)])
        predicates[group]=[dict(reference=ref(kind,owner,group+'-'+source['identity']['local_identity']),classification_snapshot=[copy.deepcopy(classification)],classification_dependency='reported_dependent',source_binding=binding,evaluation='reported_allowed',status='reported_current',cut_token='unverified-'+group+'-cut')]
    return dict(encoding='veronica-contract-handling-basis-jcs-v1',request=request,
                policy=ref('fixture.handling-policy','unselected-handling-policy-owner'),policy_status='reported_current',policy_cut='unverified-policy-cut',
                classifications=[classification],predicates=predicates)

def sync_classifications(b):
    """Synthetic consumer snapshots, not copied fields in original predicate facts."""
    for group,entries in b['predicates'].items():
        if type(entries) is not list:continue
        for entry in entries:
            entry['classification_snapshot']=copy.deepcopy(b['classifications'])
            if group=='content_safety':entry['source_binding']=dict(kind='applicable_refs',references=[copy.deepcopy(x['decision']) for x in b['classifications']])
            else:entry['source_binding']=dict(kind='full_sequence',sequence=copy.deepcopy(b['classifications']))

def decision(b,outcome='allowed'):
    name='handling-'+b['request']['read_query']['source']['identity']['local_identity']
    return dict(encoding='veronica-data-handling-decision-candidate-jcs-v1',type='DataHandlingDecision',authority='Data Handling Authority',
                identity=identity('DataHandlingDecision',name,'2'),basis=copy.deepcopy(b),idempotency='synthetic-'+name,reason='unverified candidate, not a granted read',
                predecessor=ref('DataHandlingDecision','Data Handling Authority',name,revision='1'),payload_digest=c.digest(c.encode(b,'HandlingBasis')),outcome=outcome)

def current(b,d,status='reported_current'):
    ref=c.handling_ref(c.encode(d,'HandlingDecision'));request=c.handling_read_query(c.encode(b,'HandlingBasis'),ref)
    return dict(encoding='veronica-handling-read-candidate-jcs-v1',issuer='Data Handling Authority',request_digest=c.digest(request),
                source=copy.deepcopy(b['request']['read_query']['source']),decision=ref,status=status,current_head=copy.deepcopy(ref) if status=='reported_current' else None,
                cut_token='unverified-handling-current-cut' if status=='reported_current' else None)

def inputs(q,d,context):
    bases=[];decisions=[];reads=[]
    if context is None:return dict(handling_bases=(),handling_decisions=(),handling_reads=())
    for entry in d['source_cuts']:
        if entry['source'] not in q['required_sources']:continue
        if not any(x['encoding']==c.CONTRACT_CONTENT for x in entry['cuts']):continue
        b=basis(q,context,entry['source']);h=decision(b);r=current(b,h)
        bases.append(c.encode(b,'HandlingBasis'));decisions.append(c.encode(h,'HandlingDecision'));reads.append(c.encode(r,'HandlingReadCandidate'))
    return dict(handling_bases=tuple(bases),handling_decisions=tuple(decisions),handling_reads=tuple(reads))

def source_reads(q,d,context):
    reads=[]
    for entry in d['source_cuts']:
        if entry['source'] not in q['required_sources']:continue
        if not any(x['encoding']==c.CONTRACT_CONTENT for x in entry['cuts']):continue
        source=entry['source'];query=c.contract_read_query(c.encode(q,'Query'),source,read_context_raw=context)
        reads.append(c.encode(dict(encoding='veronica-contract-source-read-candidate-jcs-v1',request_digest=c.digest(query),issuer='Contract revision authority',source=source,
                                  status='reported_usable',read_access='reported_allowed',cut_token='unverified-source-cut'),'ContractReadCandidate'))
    return tuple(reads)
