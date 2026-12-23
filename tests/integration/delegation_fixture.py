"""Build an independently admitted disposable r36 parent for delegation tests."""
from dataclasses import replace
import time
from capability_grant_r36 import grant_store as gs
from execution_lifecycle_r36 import execution_store as es
from technical_accounting_r36 import common as acc
from veronica.delegation import ParentAuthority, ChildRun
from veronica.trust_runtime import make_ref as ref, seal_with


def admitted_parent(folder, authorize):
    now = int(time.time())
    line = acc.AccountingLineage(*(ref(acc.LINEAGE_OWNER,k) for k in ('business','studio','acme','alice')))
    ex_line = es.ExecutionLineage(line.business_application,line.client_application,line.tenant,line.principal)
    ga, scope = ref(gs.GRANT_OWNER,'ga'), ref('BP03 Grant Domain','gs')
    ea, exe = ref(es.BP01_OWNER,'ea'), ref('BP01 Execution Scope','es')
    ctrl = ref(es.CONTROL_OWNER,'control')
    actor = ref('Operation Actor Authority','alice')
    bounds = gs.GrantBounds(('review','write'),('read','write'),('m',),4,now,now+800)
    snap = seal_with(gs.CommercialGrantSnapshot(ref(gs.COMMERCIAL_PROJECTION_OWNER,'snap'),
        ref(gs.COMMERCIAL_PROJECTION_OWNER,'projection'),ref('BusinessApplication Authority','issuer'),
        line,bounds,'active',now,now+800),gs.grant_digest)
    grants = gs.TwoTierGrantStore(folder/'grant.sqlite', scope=scope, authority=ga,
        work_order_identity='wo', lineage=line,create=True)
    execution = es.ExecutionLifecycleStore(folder/'execution.sqlite',scope=exe,authority=ea,
        control_authority=ctrl,lineage=ex_line,create=True)
    heads = {}
    def tracking(fn):
        def apply(**args):
            receipt = fn(**args)
            heads.update((state.identity,state.reference) for state in receipt.affected_runs)
            return receipt
        return apply
    for operation in ('spawn_child','activate_run','apply_control','settle_run'):
        setattr(execution,operation,tracking(getattr(execution,operation)))
    authority = ParentAuthority(execution,grants,None,exe,ea,scope,ga,snap,authorize,ctrl,None,heads.get)
    binding = ChildRun(authority,lambda:None)
    def issue(cmd, fn, purpose):
        cmd = seal_with(cmd,gs.grant_digest)
        auth = seal_with(gs.GrantGovernanceAuthorization(ref(gs.GRANT_OWNER,'auth-'+cmd.request),ga,
            cmd.reference,line,now,now+30,'allowed'),gs.grant_digest)
        return fn(selected=cmd,observed=cmd,authorization=auth,commercial_snapshot=snap,
            auth_frame=binding.frame(True,cmd.reference,auth.reference,'grant-authorization',purpose,now),
            lineage_ref=line.principal,now=now,verify=binding.trust.verify).grant.reference
    with binding.trust.frame_scope():
        wo = issue(gs.IssueWorkOrderGrantCommand(ref(gs.GRANT_OWNER,'wo-command'),scope,ga,line,
            'wo','wo-grant',snap.reference,actor,ref('BP01 Proposal','pwo'),bounds,'admit','wog',now),
            grants.issue_work_order_grant,gs.ISSUE_WO_PURPOSE)
        root = issue(gs.IssueRunGrantCommand(ref(gs.GRANT_OWNER,'root-command'),scope,ga,line,'wo',
            'root','root',None,'root-grant',snap.reference,wo,None,actor,ref('BP01 Proposal','pr'),
            bounds,'admit','rg',now),grants.issue_run_grant,gs.ISSUE_RUN_PURPOSE)
        adm = seal_with(es.AdmissionDecision(ref(es.BP01_OWNER,'admission'),ea,exe,ex_line,
            wo,root,'admitted',now,now+10),es.content_digest)
        cmd = seal_with(es.CreateWorkOrderCommand(*binding.prefix('create'),adm.reference,wo,root,
            'wo','root','create',None,now),es.content_digest)
        created = binding.execute(execution.create_work_order,cmd,es.CREATE_PURPOSE,admission=adm,
            admission_frame=binding.frame(False,cmd.reference,adm.reference,'execution-admission',es.CREATE_PURPOSE,now))
        def activate(**kw):
            nonlocal work
            receipt = execution.activate_run(**kw)
            work = receipt.work_order.reference
            return receipt
        work = None
        active = binding.execute(activate,es.ActivateRunCommand(*binding.prefix('activate'),
            'wo','root','activate',created.reference,now),es.ACTIVATE_PURPOSE)
        return replace(authority,parent=active.reference,work_order_head=work)
