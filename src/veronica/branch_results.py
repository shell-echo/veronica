"""Reconstruct branch state only from admitted calls and their committed results."""
import json


def results(messages, name):
    pending = set()
    for msg in messages:
        turn = msg.get('turn_id')
        if not turn:
            continue
        if msg.get('role') == 'assistant':
            pending.update((turn, tc['call_id']) for tc in msg.get('tool_calls') or [] if tc.get('name') == name)
        key = (turn, msg.get('tool_call_id'))
        if msg.get('role') != 'tool' or key not in pending or not msg.get('entry_id'):
            continue
        pending.remove(key)
        try:
            value = json.loads(msg['content'])
        except (ValueError, TypeError):
            continue
        if isinstance(value, dict) and value.get('ok') is True:
            yield value


def branch_plan(messages):
    latest = None
    for value in results(messages, 'update_plan'):
        if isinstance(value.get('plan'), dict) and isinstance(value['plan'].get('steps'), list):
            latest = value['plan']
    return latest


def visual_verdicts(messages):
    return {v['revision_id']: v['visual_passed'] for v in results(messages, 'sandbox_view_image')
            if isinstance(v.get('revision_id'), str) and type(v.get('visual_passed')) is bool
            and v.get('vision_turn') and v.get('usage_receipt')}
