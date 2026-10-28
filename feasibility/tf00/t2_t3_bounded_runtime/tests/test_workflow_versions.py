"""Run the authored workflow against a host-only replay/memoization API double."""
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parents[1]


class WorkflowVersions(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, version, notified=()):
        api=types.ModuleType('temporalio.workflow')
        api.defn=lambda **kw:lambda cls:cls
        api.run=api.signal=api.query=lambda fn:fn
        memo={};activity_formats=[];state={'replaying':True};instance=None
        async def wait(predicate):
            self.assertTrue(predicate())
        api.wait_condition=wait
        def patched(identity):
            if identity not in memo:
                memo[identity]=not state['replaying'] or identity in notified
            return memo[identity]
        api.patched=patched
        async def activity(name,*,args,**kw):
            activity_formats.append(args[2])
            if len(activity_formats)==1:
                state['replaying']=False
                instance.pending.append({'identity':'new-command','event':{'op':'complete'}})
            else:
                instance.stopped=True
            return {'outcome':'applied'}
        api.execute_activity=activity
        package=types.ModuleType('temporalio');package.workflow=api
        common=types.ModuleType('temporalio.common');common.RetryPolicy=lambda **kw:kw
        spec=importlib.util.spec_from_file_location('host_workflow',HERE/('workflows_v'+str(version)+'.py'))
        module=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'temporalio':package,'temporalio.workflow':api,'temporalio.common':common}):
            spec.loader.exec_module(module)
            instance=module.OwnerWorkflow()
            instance.pending.append({'identity':'old-command','event':{'op':'checkpoint'}})
            await instance.run('synthetic')
        return activity_formats,memo

    async def test_v2_replays_old_command_then_upgrades_new_command(self):
        formats,memo=await self.exercise(2)
        self.assertEqual(formats,['veronica-tf00-t2-checkpoint-v1','veronica-tf00-t2-checkpoint-v2'])
        self.assertEqual(memo,{'tf00-owner-checkpoint-v2-old-command':False,
                               'tf00-owner-checkpoint-v2-new-command':True})

    async def test_previously_marked_v2_command_keeps_v2_on_replay(self):
        formats,_=await self.exercise(2,{'tf00-owner-checkpoint-v2-old-command'})
        self.assertEqual(formats,['veronica-tf00-t2-checkpoint-v2']*2)

    async def test_v1_still_uses_only_v1_format(self):
        formats,memo=await self.exercise(1)
        self.assertEqual(formats,['veronica-tf00-t2-checkpoint-v1']*2)
        self.assertEqual(memo,{})


if __name__=='__main__':unittest.main()
