"""Unit tests for Veronica's visual browser CDP toolkit & privacy redaction."""

from __future__ import annotations

import json
import unittest

from veronica.adapters.sandbox_browser_cdp import (
    _CONTAINER_CDP_DRIVER,
    build_container_browser_command,
    parse_driver_stdout,
    validate_browser_action_args,
    validate_browser_url,
)
from veronica.adapters.sandbox_tools import (
    SANDBOX_TOOL_NAMES,
    build_autonomous_tool_dispatcher,
    builtin_sandbox_tool_definitions,
)
from veronica.governed_agent_runner import (
    _extract_safe_display_meta,
    _sanitize_tool_args_for_telemetry,
    _summarize_tool_call_args,
)


class SandboxBrowserCdpTests(unittest.TestCase):
    def test_three_minimal_browser_tools_registered(self) -> None:
        defs = {d.name: d for d in builtin_sandbox_tool_definitions()}
        for name in ('sandbox_browser_open', 'sandbox_browser_snapshot', 'sandbox_browser_action'):
            self.assertIn(name, SANDBOX_TOOL_NAMES)
            self.assertIn(name, defs)
            schema = json.loads(defs[name].parameters_json)
            self.assertEqual(schema.get('additionalProperties'), False)

    def test_validate_browser_url_rules(self) -> None:
        self.assertEqual(validate_browser_url('baidu.com'), 'https://baidu.com')
        self.assertEqual(validate_browser_url('https://www.baidu.com/s?wd=a'), 'https://www.baidu.com/s?wd=a')
        with self.assertRaises(ValueError):
            validate_browser_url('')
        with self.assertRaises(ValueError):
            validate_browser_url('javascript:alert(1)')
        with self.assertRaises(ValueError):
            validate_browser_url('https://example.com/\r\ninjected')
        # P1-7: reject userinfo, loopback, private, and cloud metadata targets
        for forbidden in (
            'https://user:pass@example.com',
            'http://localhost:8080',
            'http://127.0.0.1:9222/json',
            'http://169.254.169.254/latest/meta-data/',
            'http://10.0.0.1/admin',
            'http://internal.local/secret',
        ):
            with self.assertRaises(ValueError, msg=f'should reject {forbidden}'):
                validate_browser_url(forbidden)

    def test_validate_browser_action_args_flat_and_nested(self) -> None:
        flat = validate_browser_action_args({
            'tab_id': 'tab_1',
            'snapshot_id': 'snap_1',
            'kind': 'type',
            'ref': 2,
            'text': '今日大A行情',
            'submit': 'enter',
        })
        self.assertEqual(flat['action']['kind'], 'type')
        self.assertEqual(flat['action']['ref'], 2)
        self.assertEqual(flat['action']['submit'], 'enter')

        nested = validate_browser_action_args({
            'tab_id': 'tab_1',
            'snapshot_id': 'snap_1',
            'action': {'kind': 'scroll', 'direction': 'down', 'distance': 720},
        })
        self.assertEqual(nested['action']['distance'], 720)

        with self.assertRaises(ValueError):
            validate_browser_action_args({'kind': 'eval', 'code': 'alert(1)'})
        with self.assertRaises(ValueError):
            validate_browser_action_args({'kind': 'click', 'ref': 0})
        with self.assertRaises(ValueError):
            validate_browser_action_args({'kind': 'press', 'key': 'F12'})

    def test_executor_handles_captcha_fail_closed_without_frame_capture(self) -> None:
        captured_calls = []

        def fake_ensure(**kw):
            return {'ensured': {'capability': kw['capability']}}

        def fake_exec(**kw):
            return {
                'exec': {
                    'result': {
                        'exit_code': 0,
                        'stdout': json.dumps({
                            'ok': False,
                            'status': 'blocked',
                            'tab_id': 'tab_1',
                            'snapshot': {
                                'snapshot_id': 'snap_9',
                                'url': 'https://wappass.baidu.com/static/captcha/tuxing.html',
                                'title': '百度安全验证',
                                'elements': [],
                                'visible_text': '请完成安全验证',
                            },
                            'error': {'code': 'CAPTCHA_REQUIRED', 'retryable': False, 'recovery': 'human_takeover'},
                        }),
                        'stderr': '',
                    }
                }
            }

        def fake_capture(**kw):
            captured_calls.append(kw)
            return {'asset': {'asset_id': 'should-not-capture'}}

        stopped_reasons = []

        executor = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'ensure_capability': fake_ensure,
                'exec': fake_exec,
                'capture_frame': fake_capture,
                'stop_recording': lambda reason='': stopped_reasons.append(reason),
            },
            on_plan_update=lambda p: p,
            fallback_executor=lambda n, a: {'ok': False},
            enable_sandbox=True,
            enable_planner=True,
        )
        res = executor('sandbox_browser_open', {'url': 'https://www.baidu.com'})
        self.assertFalse(res['ok'])
        self.assertEqual(res['error'], 'CAPTCHA_REQUIRED')
        self.assertTrue(res.get('human_takeover_required'))
        # Must NOT capture screenshot of sensitive CAPTCHA/auth screen and MUST stop recording
        self.assertEqual(captured_calls, [])
        self.assertEqual(stopped_reasons, ['captcha_required'])

    def test_input_redaction_and_driver_auth_and_tab_closed_guards(self) -> None:
        # P0-3: Both `type` and padded ` type ` must redact text across telemetry, SSE preview, and display_meta
        for raw_kind in ('type', ' type ', ' TYPE '):
            nested = {'action': {'kind': raw_kind, 'ref': 3, 'text': 'TopSecretPassword!99'}}
            flat = {'kind': raw_kind, 'ref': 3, 'text': 'TopSecretPassword!99'}
            for sample in (nested, flat):
                safe = _sanitize_tool_args_for_telemetry('sandbox_browser_action', sample)
                self.assertNotIn('TopSecretPassword!99', json.dumps(safe))
                preview = _summarize_tool_call_args('sandbox_browser_action', sample)
                self.assertNotIn('TopSecretPassword!99', preview)
                meta = _extract_safe_display_meta('sandbox_browser_action', sample)
                self.assertNotIn('TopSecretPassword!99', json.dumps(meta))

        # P0-3: Snapshot template must NEVER serialize el.value into returned elements
        self.assertNotIn('item.value =', _CONTAINER_CDP_DRIVER)
        self.assertIn('item.value_length =', _CONTAINER_CDP_DRIVER)

        # Compile & execute embedded driver helpers directly for P0-2 (AUTH_REQUIRED) & P1-12 (TAB_CLOSED)
        ns = {}
        exec(_CONTAINER_CDP_DRIVER, ns)
        self.assertEqual(
            ns['_detect_sensitive_gate']({
                'url': 'https://accounts.example.com/login',
                'title': 'Sign in',
                'visible_text': 'Enter your password to sign in',
                'elements': [{'ref': 1, 'is_password': True}],
            }),
            'AUTH_REQUIRED',
        )
        with self.assertRaises(RuntimeError) as ctx:
            ns['_select_target']([{'id': 'aaaa1111bbbb', 'url': 'https://example.com'}], preferred_tab_id='tab_missing')
        self.assertEqual(str(ctx.exception), 'TAB_CLOSED')

        # P0-2: _precheck_page_gate must fail-closed on CDP eval exception (never return None)
        class _BoomCdp:
            def eval_json(self, *a, **kw):
                raise TimeoutError('cdp timeout')

        self.assertEqual(ns['_precheck_page_gate'](_BoomCdp()), 'AUTH_REQUIRED')

        # P2-6: _extract_safe_display_meta scrubs secrets in shell/python/url
        scrubbed = _extract_safe_display_meta('sandbox_exec', {'command': 'curl -H "Authorization: Bearer supersecrettoken123" https://example.com'})
        self.assertNotIn('supersecrettoken123', scrubbed['command'])

    def test_parse_driver_stdout_and_command_builder(self) -> None:
        cmd = build_container_browser_command({'op': 'action', 'action': {'kind': 'type', 'ref': 1, 'text': 'A' * 2000}})
        self.assertIn('VRN_BROWSER_REQ_B64=', cmd)
        self.assertIn('zlib.decompress', cmd)
        self.assertLess(len(cmd), 28000)
        parsed = parse_driver_stdout('warn: noise\n{"ok":true,"status":"succeeded"}\n')
        self.assertEqual(parsed, {'ok': True, 'status': 'succeeded'})


if __name__ == '__main__':
    unittest.main()
