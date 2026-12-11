"""Stdlib HTTP JSON Adapter over FirstLoopPlatformRuntime (zero unlocked third-party deps)."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import signal
from typing import Optional

from veronica.first_loop_runtime import FirstLoopPlatformRuntime


def _make_handler(runtime: FirstLoopPlatformRuntime):
    class VeronicaHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            # Silence default stderr access logs during tests unless needed.
            return

        def _send_json(self, status: int, body: dict) -> None:
            raw = json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            try:
                if self.path == '/health':
                    self._send_json(200, runtime.health())
                    return
                if self.path == f'/v1/observations/workorders/{runtime.work_order_identity}':
                    self._send_json(200, runtime.derive_work_order_observation())
                    return
                self._send_json(404, {'error': 'not-found', 'path': self.path})
            except ValueError as exc:
                self._send_json(400, {'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'error': f'internal-error:{type(exc).__name__}'})

        def do_POST(self) -> None:
            try:
                length = int(self.headers.get('Content-Length', '0'))
                payload = json.loads(self.rfile.read(length).decode('utf-8')) if length > 0 else {}
            except Exception:
                self._send_json(400, {'error': 'invalid-json-body'})
                return

            try:
                if self.path == '/v1/first-loop/step1':
                    self._send_json(200, runtime.step1_admit_grant_and_create_work_order())
                    return
                if self.path == '/v1/first-loop/step2':
                    self._send_json(
                        200,
                        runtime.step2_governed_credential_and_capacity(
                            cross_tenant=bool(payload.get('cross_tenant', False)),
                        ),
                    )
                    return
                if self.path == '/v1/first-loop/step3':
                    self._send_json(200, runtime.step3_governed_context_and_handling())
                    return
                if self.path == '/v1/first-loop/step6-7':
                    self._send_json(200, runtime.step6_and_7_dispatch_cancel_and_convergence())
                    return
                if self.path == '/v1/first-loop/step8':
                    self._send_json(200, runtime.step8_handoff_and_protected_release())
                    return
                self._send_json(404, {'error': 'not-found', 'path': self.path})
            except ValueError as exc:
                self._send_json(400, {'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'error': f'internal-error:{type(exc).__name__}'})

    return VeronicaHandler


def serve_http(data_dir: Path, *, host: str = '127.0.0.1', port: int = 8080) -> None:
    runtime = FirstLoopPlatformRuntime(data_dir)
    server = ThreadingHTTPServer((host, port), _make_handler(runtime))

    def _handle_stop(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, _handle_stop)
    signal.signal(signal.SIGINT, _handle_stop)
    try:
        server.serve_forever(poll_interval=0.1)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        server.server_close()
        runtime.close()
