#!/usr/bin/env python3
"""Verify TF00's self-contained Stage 3 terminal report without Git, network, or candidate execution."""
import argparse, hashlib, json, os, stat, subprocess, sys
from pathlib import Path, PurePosixPath

EXPECTED_INPUT_LOCKS = {'feasibility/tf00/CANDIDATES.md': {'bytes': 6737,
                                    'sha256': 'fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4'},
 'feasibility/tf00/README.md': {'bytes': 3888,
                                'sha256': '09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303'},
 'feasibility/tf00/f2/F2_RESULT.json': {'bytes': 4075,
                                        'sha256': '0c1e9f7d58fc3a914c15f5075900cf2519afb1ef08ebb12a596535ac4932bced'},
 'feasibility/tf00/f2/LOCKS.md': {'bytes': 3548,
                                  'sha256': 'baa3f880e4bc7f6d8a5b3ec9442f3d344f186dccef1adc2d02215d39d542de37'},
 'feasibility/tf00/f2/POSTGRES_OBSERVATION.json': {'bytes': 15798,
                                                   'sha256': 'd3297764f5e42e068211632f121660f892312298d5597785445db78d0025602e'},
 'feasibility/tf00/f2/REFERENCE_OBSERVATION.json': {'bytes': 12411,
                                                    'sha256': '26cc367c47fedba900d443cd97fdf22140f4ef662b2d8dae29b5abb2d5efec0f'},
 'feasibility/tf00/f3/artifacts.lock.json': {'bytes': 4694,
                                             'sha256': '8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c'},
 'feasibility/tf00/f3b1_successor_r4/RUNTIME_OBSERVATION.json': {'bytes': 13862,
                                                                 'sha256': 'b7f9d6cf34d967e27cfada39b1b75319e239eb1ff4c9dfb2a61437c7bf3e0a6e'},
 'feasibility/tf00/f5_r6/F5_OBSERVATION.json': {'bytes': 62375,
                                                'sha256': 'cc8a4ccb3c140cd9098ebb65f37cc965f263eb660590c8085c4355fae81f182b'},
 'feasibility/tf00/f5_r6/F5_RESULT.json': {'bytes': 1580,
                                           'sha256': '831aa93ff23dee56784fe1cd07c2f27c3298239a0ee13320298b7c226524ad1b'},
 'feasibility/tf00/f5_r6/LOCKS.json': {'bytes': 6476,
                                       'sha256': '70208e72bb08b511edb04e27e2835542efebadfc9963578a0a287b403bbab5de'},
 'feasibility/tf00/f6_t7_admission_v1/ATTEMPT_STARTED.json': {'bytes': 461,
                                                              'sha256': '5ab9ddcb7d8efe834415d518c06cb8ac1d6776d03dad082222999f643c2cdf69'},
 'feasibility/tf00/f6_t7_admission_v1/EVIDENCE_MANIFEST.json': {'bytes': 2561,
                                                                'sha256': '96c4a67868afdbae92b0467fe2992572964a84f4115ba0a2de2e33347ff1f6ae'},
 'feasibility/tf00/f6_t7_admission_v1/OFFICIAL_EVIDENCE.bundle': {'bytes': 925979,
                                                                  'sha256': '1b8bd731e4b0cb31888c41ff5f46ca35e6854e9a7a8f5e312d6055e02c65b4ab'},
 'feasibility/tf00/f6_t7_admission_v1/PREEXECUTION_OUTCOME.json': {'bytes': 329,
                                                                   'sha256': 'e8048ba5f8ee76695a48b9259c7d5c98d8fc18705d631631d0df17470d54a06a'},
 'feasibility/tf00/f6_t7_admission_v1/REQUEST_POLICY.json': {'bytes': 2875,
                                                             'sha256': '0351edfd371fb0103520ad3ce3fc985d3d4208ed38dadd34b4acd033ef2525de'},
 'feasibility/tf00/runner.py': {'bytes': 18116,
                                'sha256': '94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323'},
 'plans/TF00_F4_CONTROLLER_STATIC_INVENTORY_ASSESSMENT.md': {'bytes': 61664,
                                                             'sha256': 'ee2256537e24698116ced602e4a54bf58a31e3c34743db62b0b9c6734524f065'},
 'plans/TF00_F5_R6_CONTAINER_RECONCILIATION_CORRECTION.md': {'bytes': 10602,
                                                             'sha256': 'd6e8645d65ef2accba2d49ada03d60486c97e6b307b19278cdf32ba34d3c451a'},
 'plans/TF00_F5_ROUTE_DISPOSITION_AND_F6_SELECTION.md': {'bytes': 8940,
                                                         'sha256': 'ee3c51e8131d2c6140f55fe1a9c89135577f639549c74a4eb17f31ddad385c03'},
 'plans/TF00_F6_T7_ARTIFACT_ADMISSION_OFFLINE_CANDIDATE.md': {'bytes': 36046,
                                                              'sha256': 'd137c3f35bfd151d5eb59241db02598c4a93b5ba1930e054af023de0453bed8a'},
 'plans/TF00_STAGE2_U2_T2_T3_ROUTE_DISPOSITION.md': {'bytes': 11349,
                                                     'sha256': '7e8ad1992c3d7988deda414d21c46fa359ab5768db5323490ac3c7a6f7936810'},
 'plans/TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md': {'bytes': 29214,
                                                                            'sha256': '7130b4f569fb2877de528f1204be4f371cdd41e69ab26b6a15b6607936b4e3ea'},
 'plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md': {'bytes': 10297,
                                                       'sha256': '69a27c5a0252fc5212a299f723ed3917c5c123676ff0ad5050d02670be1bfe6b'},
 'plans/TF00_T6_APPLE_CONTAINER_U4_RESULT_CORRECTION.md': {'bytes': 7920,
                                                           'sha256': 'a4ad1bce10cbac48dd9a994a6faed9e08b36a04d7b486c1b078e4f9f64ed386f'},
 'plans/TF00_UNKNOWN_RESOLUTION_AND_BP05_READINESS.md': {'bytes': 18036,
                                                         'sha256': 'e0c3a51718811f8b674c9759a56d2888e8a89dfcb45ec30f4f66c64da154f6bb'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/00_ARCHITECTURE_BASELINE.md': {'bytes': 24219,
                                                                                                     'sha256': 'aca9c95cfe4352ebf2b35a0d9289b4b4e27328a2d01c49b9e4c8703e88ca10d6'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md': {'bytes': 31731,
                                                                                                                'sha256': 'e42a4996ca8daae0d8729fc81b107b75ef0e373dd9202748a1d0e642ddc763ce'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md': {'bytes': 9187,
                                                                                                                                 'sha256': '0e110ff2bb8e4ccbac6ebe7937f8eac28c78f1a184161a8263b4014468615854'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md': {'bytes': 26194,
                                                                                                                   'sha256': 'a60bca9b51801a39ac2115f252462bd713e5a0cef3b5a016e6e77ce81b25111f'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md': {'bytes': 19613,
                                                                                                                    'sha256': '68fb385b90d15e0767f6de351bdf03dfb9e174006f2aa857b6d84574f964c233'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md': {'bytes': 19854,
                                                                                                                     'sha256': '814db19e8cf0fc216be1c239852a924bf26c4b4a1d1732efdaa251bbc37172a9'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md': {'bytes': 16056,
                                                                                                                                'sha256': '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md': {'bytes': 19915,
                                                                                                                             'sha256': '86efe781feaf520e2dc8aeef94cea4b5bb46cfd73492583a768c5ede81addde8'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md': {'bytes': 21243,
                                                                                                                         'sha256': '385261cd70ade908578b2ba0d4a58cb8a3b4ca2b9f0d663d8a20a1b948879c25'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD': {'bytes': 5558,
                                                                                           'sha256': 'ab132fb5b578214885ebcfa7f58caa8e2730bdaa47620f9bfeb4bb88d92276fd'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/DECISIONS.md': {'bytes': 183063,
                                                                                      'sha256': '19445c5f7b73202f5f47b15748036a6fc1770d64d874fa02b4d6c402afd5b5eb'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/README.md': {'bytes': 9351,
                                                                                   'sha256': '725035164a593967b2885ec2e1207c2a1725d62364a150e1e012bb082e5e4960'},
 'spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/verify_revision.py': {'bytes': 45865,
                                                                                            'sha256': '04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d'}}
EXPECTED_IDS = ["T1","T2","T3","T4","T5","T6","T7"]
EXPECTED_DISPOSITIONS = {"T1":"pass","T2":"unknown","T3":"unknown","T4":"pass","T5":"unknown","T6":"unknown","T7":"unknown"}
EXPECTED_SOURCES = {"T1":"feasibility/tf00/f2/F2_RESULT.json","T2":"plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md","T3":"plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md","T4":"feasibility/tf00/f2/F2_RESULT.json","T5":"plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md","T6":"feasibility/tf00/f5_r6/F5_RESULT.json","T7":"feasibility/tf00/f6_t7_admission_v1/PREEXECUTION_OUTCOME.json"}
EXPECTED_LIMITATIONS = ['candidate-disposition-is-not-technology-selection',
 'hypothesis-disposition-is-not-gate-or-maturity',
 't2-t3-t5-have-no-run-records-or-formed-candidate-dispositions',
 't6-remains-unknown-despite-reference-pass',
 't7-stopped-before-candidate-execution',
 'stage2-route-disposition-does-not-change-hypothesis-results']
EXPECTED_STAGE2 = {'packet_states': {'U1-T6': 'terminal-reviewed-unknown',
                   'U2-T2-T3': 'terminal-route-retired',
                   'U3-T7': 'not-dispatched',
                   'U4-T5': 'not-dispatched'},
 'route_token': 'tf00-stage2-u2-t2-t3-route-disposition-reviewed-terminal-blocked-v1',
 'state': 'terminal-blocked-reviewed'}
BLUEPRINT = {'acceptance_record_digest': 'sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332',
 'acceptance_record_id': 'acc91327-c65a-45dd-a99b-c8e9f7ce74d0',
 'authority_id': 'veronica-repository-owner',
 'blueprint_digest': 'sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607',
 'revision_id': 'veronica-blueprint-kernel-v1-revision-0024'}
REASONS = {"T1":"eligible-mature-postgresql-candidate-passed-three-runs","T2":"no-admitted-temporal-candidate-and-no-run-records","T3":"streaming-lifecycle-route-ended-before-run-records","T4":"eligible-mature-postgresql-candidate-passed-three-runs","T5":"provider-pair-remained-definition-only-with-no-run-records","T6":"mature-pass-rule-unsatisfied-and-cleanup-was-later-reconciled","T7":"native-artifact-unavailable-before-candidate-execution"}

class VerificationError(Exception): pass
def fail(msg): raise VerificationError(msg)
def digest(data): return hashlib.sha256(data).hexdigest()
def strict_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: fail("duplicate JSON key: "+k)
        out[k]=v
    return out
def load_json(path):
    try: return json.loads(path.read_text(),object_pairs_hook=strict_pairs)
    except VerificationError: raise
    except Exception as exc: fail(f"invalid JSON {path}: {exc}")
def safe_path(root,rel):
    p=PurePosixPath(rel)
    if not rel or "\\" in rel or "\x00" in rel or "//" in rel or p.is_absolute() or str(p)!=rel or any(x in ("",".","..") for x in p.parts): fail("unsafe path: "+rel)
    cur=root
    for i,part in enumerate(p.parts):
        cur=cur/part
        try: mode=cur.lstat().st_mode
        except OSError as exc: fail(f"missing input {rel}: {exc}")
        if stat.S_ISLNK(mode): fail("symlink forbidden: "+rel)
        if i<len(p.parts)-1 and not stat.S_ISDIR(mode): fail("non-directory component: "+rel)
    if not stat.S_ISREG(cur.lstat().st_mode): fail("regular file required: "+rel)
    resolved=cur.resolve(strict=True)
    if os.path.commonpath((str(root),str(resolved)))!=str(root): fail("path escapes root: "+rel)
    return resolved
def exact_keys(obj,keys,label):
    if set(obj)!=set(keys): fail(label+" keys mismatch")
def require_once(text,token,label):
    if text.count(token)!=1: fail(label+": "+token)

def verify(root, run_r24=True):
    root=Path(root).resolve(strict=True)
    manifest_path=safe_path(root,"feasibility/tf00/REPORT_INPUTS.json")
    result_path=safe_path(root,"feasibility/tf00/TF00_RESULT.json")
    report_path=safe_path(root,"feasibility/tf00/REPORT.md")
    manifest=load_json(manifest_path); exact_keys(manifest,["input_count","inputs","schema"],"manifest")
    if manifest["schema"]!="veronica-tf00-report-inputs-v2" or manifest["input_count"]!=39 or not isinstance(manifest["inputs"],list): fail("manifest header")
    paths=[x.get("path") if isinstance(x,dict) else None for x in manifest["inputs"]]
    if paths!=sorted(EXPECTED_INPUT_LOCKS) or len(paths)!=len(set(paths)): fail("manifest exact path set/order")
    for item in manifest["inputs"]:
        exact_keys(item,["bytes","path","sha256"],"manifest item")
        rel=item["path"]; expected=EXPECTED_INPUT_LOCKS[rel]
        if item!={"bytes":expected["bytes"],"path":rel,"sha256":expected["sha256"]}: fail("manifest lock mismatch: "+rel)
        data=safe_path(root,rel).read_bytes()
        if len(data)!=item["bytes"] or digest(data)!=item["sha256"]: fail("input drift: "+rel)
    manifest_sha="sha256:"+digest(manifest_path.read_bytes())
    result=load_json(result_path)
    exact_keys(result,["blueprint","bp04_revision_required","bp05_authorized","counts","hypotheses","limitations","project_closeout_state","remaining_project_macro_stages","report_inputs_sha256","schema","stage2_closeout","tf00_state","tf00_state_reason"],"result")
    if result["schema"]!="veronica-tf00-result-v2" or result["blueprint"]!=BLUEPRINT or result["report_inputs_sha256"]!=manifest_sha: fail("result binding")
    if result["counts"]!={"fail":0,"pass":2,"unknown":5} or result["limitations"]!=EXPECTED_LIMITATIONS: fail("result counts/limitations")
    if result["tf00_state"]!="blocked-terminal" or result["tf00_state_reason"]!="five-hypotheses-remain-unknown-after-stage2-terminal-closeout": fail("TF00 reduction")
    if result["bp05_authorized"] is not False or result["bp04_revision_required"] is not False or result["project_closeout_state"]!="blocked-terminal" or result["remaining_project_macro_stages"]!=0: fail("closeout decision")
    if result["stage2_closeout"]!=EXPECTED_STAGE2: fail("Stage 2 closeout")
    hs=result["hypotheses"]
    if not isinstance(hs,list) or [x.get("hypothesis_id") for x in hs]!=EXPECTED_IDS: fail("hypothesis exact order/set")
    f2=load_json(safe_path(root,"feasibility/tf00/f2/F2_RESULT.json")); f5=load_json(safe_path(root,"feasibility/tf00/f5_r6/F5_RESULT.json")); f6=load_json(safe_path(root,"feasibility/tf00/f6_t7_admission_v1/PREEXECUTION_OUTCOME.json"))
    audit=safe_path(root,"plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md").read_text(); f4=safe_path(root,"plans/TF00_F4_CONTROLLER_STATIC_INVENTORY_ASSESSMENT.md").read_text(); f6plan=safe_path(root,"plans/TF00_F6_T7_ARTIFACT_ADMISSION_OFFLINE_CANDIDATE.md").read_text()
    readiness=safe_path(root,"plans/TF00_UNKNOWN_RESOLUTION_AND_BP05_READINESS.md").read_text(); t6plan=safe_path(root,"plans/TF00_T6_APPLE_CONTAINER_U4_RESULT_CORRECTION.md").read_text(); t23plan=safe_path(root,"plans/TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md").read_text(); route=safe_path(root,"plans/TF00_STAGE2_U2_T2_T3_ROUTE_DISPOSITION.md").read_text()
    if f2["hypotheses"]!={"T1":{"disposition":"pass","reason":"f1-eligible-mature-pass-with-normalized-reference-boundary"},"T4":{"disposition":"pass","reason":"f1-eligible-mature-pass-with-normalized-reference-boundary"}}: fail("F2 hypothesis source")
    if f5["reduction"]["hypothesis_id"]!="T6" or f5["reduction"]["disposition"]!="unknown": fail("F5 hypothesis source")
    if f6.get("reason")!="native-artifact-unavailable" or f6.get("candidate_execution_count")!=0 or f6.get("candidate_root_present") is not False: fail("F6 source")
    for token in ["T2HypothesisDisposition=unknown","T3HypothesisDisposition=unknown","T5HypothesisDisposition=unknown","T2CandidateDispositionState=not-formed","T3CandidateDispositionState=not-formed","T5CandidateDispositionState=not-formed"]: require_once(audit,token,"terminal audit binding")
    if "bounded-universe-inconclusive" not in f4 or "GateBLatestStableTag=v0.161.0" not in f6plan or "GateBMatchingDarwinArm64AssetCount=0" not in f6plan: fail("legacy ProjectControl source binding")
    require_once(readiness,"CurrentTF00UnknownResolutionBP05Readiness={tf00-unknown-resolution-bp05-readiness, accepted, five-unknown-resolution-route-reviewed, four-path-ProjectControl}; token=tf00-unknown-resolution-bp05-readiness-reviewed-v1","readiness tuple binding")
    readiness_detail_prefix="`Input=f7-reviewed-tf00-blocked-closeout-v1; DispositionVector=T1-pass,T2-unknown,T3-unknown,T4-pass,T5-unknown,T6-unknown,T7-unknown;"
    if sum(line.startswith(readiness_detail_prefix) for line in readiness.splitlines())!=1: fail("readiness detail binding")
    for token in ["CurrentTF00T6AppleContainerU4ResultCorrection={tf00-t6-apple-container-u4-result-correction, accepted, correction-result-reviewed-unknown","T6Disposition=unknown","TF00State=blocked","RemainingUserVisibleSteps=0"]: require_once(t6plan,token,"T6 Stage 2 binding")
    for token in ["CandidateReviewCounts=5/3/0","CorrectionCandidateState=rejected-preserved","T2Disposition=unknown","T3Disposition=unknown","RouteDisposition=closed-no-automatic-correction"]: require_once(t23plan,token,"T2/T3 Stage 2 binding")
    for token in [EXPECTED_STAGE2["route_token"],"Stage2State=terminal-blocked-reviewed","U2RouteDisposition=retired-no-successor","U3ExecutionDecision=not-dispatched-no-BP05-eligibility-effect","U4ExecutionDecision=not-dispatched-no-BP05-eligibility-effect","CorrectedPlanReviewCounts=0/0/0"]: require_once(route,token,"Stage 2 route binding")
    for h in hs:
        exact_keys(h,["candidate_disposition_state","candidate_summaries","disposition","hypothesis_id","reason","run_ids","source"],"hypothesis")
        tid=h["hypothesis_id"]
        if h["disposition"]!=EXPECTED_DISPOSITIONS[tid] or h["reason"]!=REASONS[tid] or h["source"]!=EXPECTED_SOURCES[tid]: fail("hypothesis disposition/reason/source: "+tid)
        if tid in ("T1","T4"):
            candidates=[x for x in f2["candidates"] if x["hypothesis_id"]==tid]; runs=[r for c in candidates for r in c["run_ids"]]; state="formed"
        elif tid=="T6": candidates=f5["reduction"]["candidate_summary"]; runs=[r for c in candidates for r in c["run_ids"]]; state="formed"
        else: candidates=[]; runs=[]; state="not-formed"
        if h["candidate_summaries"]!=candidates or h["run_ids"]!=runs or h["candidate_disposition_state"]!=state: fail("candidate/run binding: "+tid)
    report=report_path.read_text(); result_sha="sha256:"+digest(result_path.read_bytes())
    required_once=[manifest_sha,result_sha,"T1=pass, T2=unknown, T3=unknown, T4=pass, T5=unknown, T6=unknown, T7=unknown","pass=2, unknown=5, fail=0","TF00 is **blocked-terminal**","Stage 2 is **terminal-blocked**","BP05Authorization=not-granted","BP04RevisionRequired=false","RemainingProjectMacroStages=0",EXPECTED_STAGE2["route_token"],"candidate_disposition_state=not-formed","candidate_execution_count=0","## Reproduction"]
    if any(report.count(x)!=1 for x in required_once) or "v0.161.0" not in report: fail("report/result binding")
    if run_r24:
        verifier=safe_path(root,"spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/verify_revision.py")
        cmd=[sys.executable,str(verifier),"--root",str(root),"--expected-revision-id",BLUEPRINT["revision_id"],"--expected-blueprint-digest",BLUEPRINT["blueprint_digest"],"--require-accepted","--trusted-authority-id",BLUEPRINT["authority_id"],"--trusted-record-id",BLUEPRINT["acceptance_record_id"],"--trusted-record-digest",BLUEPRINT["acceptance_record_digest"]]
        cp=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=60,env={"PATH":os.environ.get("PATH","")})
        if cp.returncode!=0 or "AcceptedConsumption verified" not in cp.stdout: fail("r24 accepted verification")
    return {"inputs":39,"hypotheses":7,"counts":result["counts"],"tf00_state":"blocked-terminal","remaining_project_macro_stages":0}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--root",default=str(Path(__file__).resolve().parents[2])); args=p.parse_args()
    try: summary=verify(args.root); print(json.dumps(summary,sort_keys=True)); return 0
    except (VerificationError,OSError,subprocess.SubprocessError) as exc: print("verification failed: "+str(exc),file=sys.stderr); return 1
if __name__=="__main__": raise SystemExit(main())
