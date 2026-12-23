import unittest
from veronica.tool_execution_guard import ToolExecutionGuard


class ProgressTests(unittest.TestCase):
    def test_progress_extends_only_to_authorized_ceiling(self):
        guard = ToolExecutionGuard()
        self.assertLess(guard.step_limit(24),24)
        for n in range(14):
            result = dict(ok=True,path='file',sha256='a',next_offset=(n+1)*20)
            self.assertEqual(guard.after_result('sandbox_read_file', dict(offset=n*20),result).action,'allow')
        self.assertEqual(guard.step_limit(24),24)
        self.assertEqual(guard.step_limit(4),4)
        for n in range(10):
            last = guard.after_result('sandbox_read_file',dict(offset=n), dict(result,next_offset=200))
        self.assertEqual(last.reason,'no-effective-progress')
        self.assertEqual(last.action,'blocked')

    def test_no_progress_from_fresh_ids_or_timestamps(self):
        for tool, make in [
            ('update_plan', lambda i: dict(plan=dict(steps=[dict(id=str(i),title='report',status='done')]))),
            ('sandbox_write_file',lambda i:dict(path='file',sha256='same')),
            ('web_search',lambda i:dict(sources=[dict(source_id=str(i),url='https://example.org')])),
            ('sandbox_list_files',lambda i:dict(entries=[])),
        ]:
            guard = ToolExecutionGuard()
            for i in range(24):
                decision = guard.after_result(tool,{},dict(ok=True,**make(i)))
                if decision.action=='blocked':
                    break
            self.assertEqual(decision.action,'blocked', tool)

    def test_evidence_includes_partial_batch_plan_and_sources(self):
        guard = ToolExecutionGuard()
        guard.after_result('update_plan',{},dict(ok=True,plan=dict(steps=[dict(id='a',title='x',status='pending')])))
        guard.after_result('update_plan',{},dict(ok=True,plan=dict(steps=[dict(id='a',title='x',status='done')])))
        guard.after_result('present_files',{},dict(ok=False,files=[dict(acceptance='passed',sha256='digest')]))
        guard.after_result('web_fetch',{},dict(ok=True,sources=[dict(url='https://example.org',source_id='source')]))
        self.assertEqual(guard.step_limit(24),21)

    def test_restored_plan_distinguishes_outputs(self):
        steps = [dict(title='Review',id=k,status='pending',expected_deliverable=k) for k in ('a','b')]
        guard = ToolExecutionGuard(initial_plan=dict(steps=steps))
        guard.after_result('update_plan',{},dict(ok=True,plan=dict(steps=[dict(s,status='done') for s in steps])))
        self.assertEqual(guard.step_limit(24),18)
