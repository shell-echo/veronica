"""Invoked only by the reviewed controller in the target's OS sandbox.

This module is not imported by offline tests. Input is fixed task JSON, bounded
by the controller. No target import occurs until bootstrap has checked roots.
"""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
import os
from pathlib import Path
import signal
import sys
import time

import model
import polling
import temporalio
import google.protobuf
from temporalio import activity
from temporalio.api.workflowservice.v1 import GetClusterInfoRequest
from temporalio.client import Client
from temporalio.runtime import Runtime, TelemetryConfig
from temporalio.worker import Worker
from temporalio.service import RPCError

STATE = Path(sys.argv[2])
REQUEST = json.loads(Path(sys.argv[3]).read_text())


def runtime():
    Runtime.prevent_default()
    try:
        Runtime.default()
    except RuntimeError:
        pass
    else:
        raise RuntimeError('default-runtime-was-not-rejected')
    return Runtime(telemetry=TelemetryConfig(logging=None, metrics=None), disable_environment_info=True)


@activity.defn(name='apply_owner')
def apply_owner(subject: str, command: dict, checkpoint_format: str) -> dict:
    marker = STATE / ('fault-' + command['identity'])
    def crash_window(stage):
        if stage == command.get('fault') and not marker.exists():
            with marker.open('x') as out:
                out.write(stage)
                out.flush()
                os.fsync(out.fileno())
            # Parent observes the explicit window and kills this worker process.
            # Recovered attempts see the preserved marker and do not wait again.
            time.sleep(30)
            raise RuntimeError('fault-window-not-killed')
    store = model.Store(STATE / REQUEST.get('owner_db','owner.sqlite'))
    try:
        result = store.apply(subject, command['identity'], command['event'], crash_window, checkpoint_format)
        result['worker_checkpoint_format'] = checkpoint_format
        return result
    finally:
        store.close()


async def main():
    rt = runtime()
    client = await Client.connect(REQUEST['address'], namespace='veronica-tf00-t2t3-v1',
                                  runtime=rt, tls=False, identity='veronica-tf00-synthetic')
    mode = sys.argv[1]
    if mode == 'worker':
        version = REQUEST['version']
        if version == 1:
            from workflows_v1 import OwnerWorkflow
        elif version == 2:
            from workflows_v2 import OwnerWorkflow
        else:
            raise ValueError('worker version')
        done = asyncio.Event()
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, done.set)
        with ThreadPoolExecutor(max_workers=2) as executor:
            async with Worker(client, task_queue=REQUEST['queue'], workflows=[OwnerWorkflow],
                              activities=[apply_owner], activity_executor=executor,
                              max_concurrent_activities=2, max_concurrent_workflow_tasks=2,
                              max_concurrent_workflow_task_polls=2, max_concurrent_activity_task_polls=1,
                              max_cached_workflows=0, build_id='tf00-fixture-version-' + str(version),
                              graceful_shutdown_timeout=timedelta(seconds=1)):
                print(json.dumps({'worker': 'ready', 'version': version}), flush=True)
                await done.wait()
        return
    action = REQUEST['action']
    if action == 'probe':
        info = await client.workflow_service.get_cluster_info(GetClusterInfoRequest())
        print(json.dumps({'server_version': info.server_version, 'default_runtime_rejected': True,
                          'sdk_version': temporalio.__version__, 'protobuf_version': google.protobuf.__version__}), flush=True)
        return
    workflow_id = REQUEST['workflow_id']
    if action == 'start':
        await client.start_workflow('veronica-tf00-t2-lifecycle-v1', REQUEST['subject'],
                                    id=workflow_id, task_queue=REQUEST['queue'],
                                    execution_timeout=timedelta(minutes=10))
        result = {'started': True}
    elif action in ('event', 'disconnect'):
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal('command', REQUEST['command'])
        if action == 'disconnect':
            print(json.dumps({'disconnected_after_signal': True}), flush=True)
            return
        async def query(timeout):
            return await handle.query('receipts', rpc_timeout=timedelta(seconds=timeout))
        query_observations = []
        result = await polling.receipt(query,REQUEST['command']['identity'],
            lambda exc: isinstance(exc,RPCError) and polling.query_transient(
                exc.status,exc.message,exc.raw_grpc_status), observations=query_observations)
        result['query_transport'] = query_observations
    elif action == 'stop':
        handle = client.get_workflow_handle(workflow_id)
        await handle.signal('stop')
        await handle.result()
        result = {'stopped': True}
    else:
        raise ValueError('unsupported client action')
    print(json.dumps(result, sort_keys=True), flush=True)


asyncio.run(main())
