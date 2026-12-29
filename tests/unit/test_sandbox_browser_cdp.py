"""Unit tests for Veronica's visual browser CDP toolkit & privacy redaction."""

from __future__ import annotations

import base64
import json
import unittest

from veronica.adapters.sandbox_browser_cdp import (
    _CONTAINER_CDP_DRIVER,
    build_container_browser_command,
    parse_driver_stdout,
    validate_browser_action_args,
    validate_browser_url,
)
from veronica.adapters.sandbox_boundary import SandboxBoundaryError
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

    def test_validate_browser_screenshot_action_args(self) -> None:
        png = validate_browser_action_args({
            'tab_id': 'tab_1',
            'kind': 'screenshot',
            'full_page': True,
            'output_path': '/mnt/user-data/outputs/yiban_fullpage.png',
        })
        self.assertEqual(png['action']['kind'], 'screenshot')
        self.assertTrue(png['action']['full_page'])
        self.assertEqual(png['action']['output_path'], '/mnt/user-data/outputs/yiban_fullpage.png')
        self.assertEqual(png['action']['format'], 'png')
        self.assertEqual(png['timeout_ms'], 20000)

        webp = validate_browser_action_args({
            'kind': 'screenshot',
            'output_path': '/mnt/user-data/workspace/shot.webp',
            'quality': 80,
        })
        self.assertEqual(webp['action']['format'], 'webp')
        self.assertEqual(webp['action']['quality'], 80)

        jpg = validate_browser_action_args({
            'kind': 'screenshot',
            'output_path': '/mnt/user-data/outputs/shot.jpg',
        })
        self.assertEqual(jpg['action']['format'], 'jpeg')

        clamped_low = validate_browser_action_args({'kind': 'screenshot', 'quality': 10})
        self.assertEqual(clamped_low['action']['quality'], 40)
        clamped_high = validate_browser_action_args({'kind': 'screenshot', 'quality': 100})
        self.assertEqual(clamped_high['action']['quality'], 95)

        for bad in (
            {'kind': 'screenshot', 'output_path': '/etc/passwd'},
            {'kind': 'screenshot', 'output_path': '/mnt/user-data/outputs/../../etc/passwd'},
            {'kind': 'screenshot', 'output_path': '/tmp/outside.png'},
            {'kind': 'screenshot', 'format': 'svg'},
            {'kind': 'screenshot', 'quality': 'high'},
        ):
            with self.assertRaises(ValueError, msg=f'should reject {bad}'):
                validate_browser_action_args(bad)

    def test_browser_screenshot_executor_surfaces_metadata(self) -> None:
        payload = {
            'ok': True,
            'status': 'succeeded',
            'tab_id': 'tab_1',
            'screenshot': {
                'path': '/mnt/user-data/outputs/yiban_fullpage.png',
                'format': 'png',
                'full_page': True,
                'width': 1280,
                'height': 4200,
                'byte_length': 482190,
                'sha256': 'a' * 64,
            },
            'snapshot': {
                'snapshot_id': 'snap_2',
                'url': 'https://yiban.io/',
                'title': 'Yiban',
                'elements': [],
                'visible_text': 'Yiban Home',
            },
        }
        executor = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'ensure_capability': lambda **kw: {'ensured': {'capability': 'full'}},
                'exec': lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(payload)}}},
            },
            on_plan_update=lambda p: p,
            fallback_executor=lambda *a: {},
            enable_sandbox=True,
        )
        res = executor(
            'sandbox_browser_action',
            {'kind': 'screenshot', 'full_page': True, 'output_path': '/mnt/user-data/outputs/yiban_fullpage.png'},
        )
        self.assertTrue(res['ok'])
        self.assertEqual(res['path'], '/mnt/user-data/outputs/yiban_fullpage.png')
        self.assertEqual(res['sha256'], 'a' * 64)
        self.assertEqual(res['screenshot']['height'], 4200)

    def test_unavailable_full_slot_does_not_run_in_standalone_browser(self) -> None:
        def reject(**kw):
            self.assertEqual(kw['capability'], 'full')
            raise SandboxBoundaryError(400, 'sandbox-upstream-error')

        for capabilities, expected in [
            ([{'id': 'browser'}], 'sandbox-full-capability-unavailable'),
            ([{'id': 'full'}], 'sandbox-upstream-error'),
        ]:
            executor = build_autonomous_tool_dispatcher(
                sandbox_ops={'ensure_capability': reject, 'list_capabilities': lambda: capabilities,
                             'exec': lambda **kw: self.fail('unexpected exec')},
                on_plan_update=lambda p: p, fallback_executor=lambda *a: {}, enable_sandbox=True)
            self.assertEqual(executor('sandbox_browser_open', {'url': 'https://finance.baidu.com'})['error'],
                             expected)

    def test_source_verification_is_not_a_live_browser_handoff(self) -> None:
        body = {'Result': {'code': 403, 'isCaptchaEnabled': True, 'msg': 'hit risk'}}
        executor = build_autonomous_tool_dispatcher(
            sandbox_ops={'exec': lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': kw['command']}}},
                         'python': lambda **kw: {'python': {'stdout': '', 'stderr': '', 'result': json.dumps(body)}}},
            on_plan_update=lambda p: p, fallback_executor=lambda *a: {}, enable_sandbox=True)
        for response in ('403 111\n' + json.dumps(body), '403 ' + json.dumps(body, indent=2),
                         '<title>安全验证码-独立验证</title>'):
            out = executor('sandbox_exec', {'command': response})
            self.assertEqual(out['error'], 'SOURCE_VERIFICATION_REQUIRED')
            self.assertNotIn('human_takeover_required', out)
            self.assertNotIn('stdout', out)
        self.assertEqual(executor('sandbox_python', {'code': 'read()'})['error'], 'SOURCE_VERIFICATION_REQUIRED')
        for text in ('403 Forbidden', 'captcha', '{"example":"<title>百度安全验证</title>"}',
                     json.dumps({'Result': dict(body['Result'], isCaptchaEnabled=False)})):
            self.assertTrue(executor('sandbox_exec', {'command': text})['ok'])

        # Generalized anti-bot / verification challenges across Cloudflare, redirects, generic JSON, and stderr
        for challenge in (
            'HTTP/2 403\r\ncontent-type: text/html\r\n\r\n<!doctype html><html><head><title>Just a moment...</title></head><body>/cdn-cgi/challenge-platform</body></html>',
            'HTTP/1.1 302 Found\r\nLocation: https://wappass.baidu.com/static/captcha/tuxing.html?ak=123\r\n\r\n',
            json.dumps({'status': 403, 'captcha_required': True, 'verify_url': 'https://verify.example.com/captcha'}),
            json.dumps({'code': 429, 'blocked': True, 'challenge_url': 'https://site.example.com/cdn-cgi/challenge-platform'}),
            json.dumps({'code': 403, 'redirect_url': 'https://wappass.baidu.com/static/captcha/tuxing.html'}),
            'HTTP/1.1 302 Found\r\nLocation: /cdn-cgi/challenge-platform/h/b/orchestrate\r\n\r\n',
        ):
            out = executor('sandbox_exec', {'command': challenge})
            self.assertEqual(out['error'], 'SOURCE_VERIFICATION_REQUIRED', challenge[:80])
            self.assertNotIn('stdout', out)

        stderr_exec = build_autonomous_tool_dispatcher(
            sandbox_ops={'exec': lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': '', 'stderr': '< Location: https://wappass.baidu.com/static/captcha/tuxing.html\n'}}}},
            on_plan_update=lambda p: p, fallback_executor=lambda *a: {}, enable_sandbox=True)
        self.assertEqual(stderr_exec('sandbox_exec', {'command': 'curl -v https://baidu.com'})['error'], 'SOURCE_VERIFICATION_REQUIRED')

    def test_spilled_browser_snapshot_preserves_url_title_and_readable_text(self) -> None:
        from veronica.adapters.tool_result_store import ToolResultStore

        store = ToolResultStore()
        self.addCleanup(store.close)
        big_text = '上证指数 3420.55 (+0.85%) 深证成指 10820.12\n' * 300
        payload = {
            'ok': True,
            'status': 'succeeded',
            'tab_id': 'tab_1',
            'snapshot': {
                'snapshot_id': 'snap_1',
                'url': 'https://finance.example.com/cn',
                'title': 'A股行情总览',
                'elements': [{'ref': i, 'role': 'link', 'name': f'Item {i}'} for i in range(1, 40)],
                'visible_text': big_text,
                'scroll': {'y': 0, 'max_y': 2000, 'can_scroll_down': True},
            },
        }
        executor = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'ensure_capability': lambda **kw: {'ensured': {'capability': 'full'}},
                'exec': lambda **kw: {'exec': {'result': {'exit_code': 0, 'stdout': json.dumps(payload, ensure_ascii=False)}}},
            },
            result_store=store.session('t', 'p', 's'),
            on_plan_update=lambda p: p,
            fallback_executor=lambda *a: {},
            enable_sandbox=True,
        )
        res = executor('sandbox_browser_open', {'url': 'https://finance.example.com/cn'})
        self.assertTrue(res['ok'])
        self.assertEqual(res['url'], 'https://finance.example.com/cn')
        self.assertEqual(res['title'], 'A股行情总览')
        self.assertIn('上证指数 3420.55', res['visible_text'])
        self.assertGreater(len(res['visible_text']), 400)
        self.assertIn('result_ref', res)
        # Reconstruct full spilled JSON via `content` pagination — must not silently drop bytes or split UTF-8
        pieces = []
        offset = 0
        while True:
            page = executor('sandbox_read_tool_result', {'result_ref': res['result_ref'], 'offset': offset, 'limit': 4096})
            self.assertTrue(page['ok'])
            self.assertIn('content', page)
            self.assertIn('content_base64', page)
            self.assertLessEqual(len(json.dumps(page)), 8192)
            self.assertNotIn('\ufffd', page['content'])
            self.assertEqual(page['content'].encode('utf-8'), base64.b64decode(page['content_base64']))
            pieces.append(page['content'])
            self.assertGreater(page['next_offset'], offset)
            offset = page['next_offset']
            if page['eof']:
                break
        reconstructed = json.loads(''.join(pieces))
        self.assertEqual(reconstructed['title'], 'A股行情总览')
        self.assertIn('上证指数 3420.55', reconstructed['visible_text'])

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

    def test_verification_response_string_and_dict_parity(self) -> None:
        from veronica.adapters.sandbox_tools import _verification_response

        sample = {'code': 403, 'url': 'https://example.org/captcha'}
        self.assertTrue(_verification_response(sample))
        self.assertTrue(_verification_response(json.dumps(sample)))
        geetest_sample = {'status': 429, 'redirect_url': 'https://auth.example.org/geetest/check'}
        self.assertTrue(_verification_response(geetest_sample))
        self.assertTrue(_verification_response(json.dumps(geetest_sample)))
        plain_403 = {'code': 403, 'message': 'Forbidden'}
        self.assertFalse(_verification_response(plain_403))
        self.assertFalse(_verification_response(json.dumps(plain_403)))
        # Normal article page with embedded comment-form reCAPTCHA widget must NOT be falsely discarded
        normal_article_with_widget = (
            '<!doctype html><html><head><title>Daily Market Recap</title></head>'
            '<body><article><h1>Daily Market Recap</h1><p>Index closed at 3420.</p></article>'
            '<form><div class="g-recaptcha" data-sitekey="abc"></div></form></body></html>'
        )
        self.assertFalse(_verification_response(normal_article_with_widget))
        # Genuine 403 challenge interstitial with Turnstile widget MUST trigger
        blocked_turnstile = (
            'HTTP/1.1 403 Forbidden\r\nContent-Type: text/html\r\n\r\n'
            '<!doctype html><html><head><title>Verify</title></head>'
            '<body><div class="cf-turnstile"></div><p>Verify you are human</p></body></html>'
        )
        self.assertTrue(_verification_response(blocked_turnstile))


if __name__ == '__main__':
    unittest.main()
