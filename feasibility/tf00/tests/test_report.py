import importlib.util,json,shutil,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve(); ROOT=HERE.parents[3]
spec=importlib.util.spec_from_file_location("verify_report",ROOT/"feasibility/tf00/verify_report.py"); vr=importlib.util.module_from_spec(spec); spec.loader.exec_module(vr)
OUTPUTS=["feasibility/tf00/REPORT.md","feasibility/tf00/REPORT_INPUTS.json","feasibility/tf00/TF00_RESULT.json","feasibility/tf00/verify_report.py","feasibility/tf00/tests/test_report.py"]
class ReportTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls): cls.inputs=sorted(vr.EXPECTED_INPUT_LOCKS)
 def export(self):
  td=tempfile.TemporaryDirectory(); dst=Path(td.name)
  for rel in self.inputs+OUTPUTS:
   p=dst/rel; p.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(ROOT/rel,p)
  self.assertFalse((dst/".git").exists()); return td,dst
 def mutate_json(self,path,fn):
  obj=json.loads(path.read_text()); fn(obj); path.write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
 def rejected(self,fn):
  td,dst=self.export()
  try: fn(dst); self.assertRaises(vr.VerificationError,vr.verify,dst,False)
  finally: td.cleanup()
 def test_current(self): self.assertEqual(vr.verify(ROOT),{"counts":{"fail":0,"pass":2,"unknown":5},"hypotheses":7,"inputs":39,"remaining_project_macro_stages":0,"tf00_state":"blocked-terminal"})
 def test_no_git_export(self):
  td,dst=self.export()
  try: self.assertEqual(vr.verify(dst)["tf00_state"],"blocked-terminal")
  finally: td.cleanup()
 def test_missing_input_path(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/REPORT_INPUTS.json",lambda o:o["inputs"].pop()))
 def test_extra_input_path(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/REPORT_INPUTS.json",lambda o:o["inputs"].append({"bytes":1,"path":"extra","sha256":"0"*64})))
 def test_duplicate_input_path(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/REPORT_INPUTS.json",lambda o:o["inputs"].append(o["inputs"][0])))
 def test_duplicate_json_key(self):
  def f(d):
   p=d/"feasibility/tf00/REPORT_INPUTS.json"; p.write_text(p.read_text().replace('{\n  "input_count"','{\n  "schema": "duplicate",\n  "input_count"',1))
  self.rejected(f)
 def test_symlink_input(self):
  def f(d):
   p=d/self.inputs[0]; p.unlink(); p.symlink_to(d/self.inputs[1])
  self.rejected(f)
 def test_traversal_path(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/REPORT_INPUTS.json",lambda o:o["inputs"][0].update(path="../escape")))
 def test_source_tamper(self): self.rejected(lambda d:(d/"feasibility/tf00/f2/F2_RESULT.json").write_text("{}\n"))
 def test_stage2_input_tamper(self): self.rejected(lambda d:(d/"plans/TF00_STAGE2_U2_T2_T3_ROUTE_DISPOSITION.md").write_text("tampered\n"))
 def test_digest_mismatch(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/REPORT_INPUTS.json",lambda o:o["inputs"][0].update(sha256="0"*64)))
 def test_missing_hypothesis(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["hypotheses"].pop()))
 def test_extra_hypothesis(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["hypotheses"].append(dict(o["hypotheses"][-1],hypothesis_id="T8"))))
 def test_duplicate_hypothesis(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["hypotheses"].append(o["hypotheses"][-1])))
 def test_wrong_disposition(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["hypotheses"][0].update(disposition="unknown")))
 def test_wrong_source(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["hypotheses"][0].update(source="plans/TF00_T2_T3_T5_TERMINAL_DISPOSITION_AUDIT.md")))
 def test_wrong_candidate(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["hypotheses"][0].update(candidate_summaries=[])))
 def test_wrong_limitations(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o.update(limitations=[])))
 def test_manifest_result_swap(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o.update(report_inputs_sha256="sha256:"+"0"*64)))
 def test_stage2_packet_state(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o["stage2_closeout"]["packet_states"].update({"U2-T2-T3":"passed"})))
 def test_wrong_bp04_revision_required(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o.update(bp04_revision_required=True)))
 def test_wrong_remaining_macro_stages(self): self.rejected(lambda d:self.mutate_json(d/"feasibility/tf00/TF00_RESULT.json",lambda o:o.update(remaining_project_macro_stages=1)))
 def test_report_result_unbinding(self):
  def f(d):
   p=d/"feasibility/tf00/REPORT.md"; p.write_text(p.read_text().replace("TF00 machine result: `sha256:","TF00 machine result: `sha256:0",1))
  self.rejected(f)
if __name__=="__main__": unittest.main()
