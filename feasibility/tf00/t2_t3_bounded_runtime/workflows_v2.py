"""Temporal-owned scheduling only; owner projections live outside workflow history."""
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy


@workflow.defn(name='veronica-tf00-t2-lifecycle-v1')
class OwnerWorkflow:
    def __init__(self):
        self.pending = []
        self.acks = {}
        self.stopped = False

    @workflow.run
    async def run(self, subject: str):
        while not self.stopped:
            await workflow.wait_condition(lambda: self.pending or self.stopped)
            while self.pending:
                command = self.pending.pop(0)
                if command.get('timer'):
                    await workflow.sleep(timedelta(milliseconds=200))
                # Patch decisions are memoized; an old command must not pin later commands to v1.
                v2 = workflow.patched('tf00-owner-checkpoint-v2-' + command['identity'])
                result = await workflow.execute_activity(
                    'apply_owner', args=[subject, command, 'veronica-tf00-t2-checkpoint-v2' if v2 else 'veronica-tf00-t2-checkpoint-v1'],
                    start_to_close_timeout=timedelta(seconds=5),
                    retry_policy=RetryPolicy(initial_interval=timedelta(milliseconds=100), maximum_attempts=3))
                self.acks[command['identity']] = result
        return self.acks

    @workflow.signal
    async def command(self, command: dict):
        if len(self.pending) >= 16 or len(self.acks) >= 32:
            raise ValueError('workflow fixture capacity')
        self.pending.append(command)

    @workflow.signal
    def stop(self):
        self.stopped = True

    @workflow.query
    def receipts(self) -> dict:
        return self.acks
