"""Bounded Collector transport and one loopback capture thread; no external network."""
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import secrets
import socket
import stat
import threading
import time

import boundary
import control

MAX_BODY = 128 << 10
MAX_CAPTURE = 2 << 20


def capture_nonce():
    return secrets.token_hex(16)


class Capture:
    def __init__(self, token):
        self.records = []
        self.errors = []
        self.mode = 'ok'
        self.total = 0
        self.token = token
        self.idle = threading.Event()
        self.idle.set()
        self.server = None
        self.thread = None
        owner = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.0'

            def log_message(self, *args):
                pass

            def do_POST(self):
                owner.idle.clear()
                try:
                    self.connection.settimeout(1)
                    length = int(self.headers.get('Content-Length', '-1'))
                    if (self.path != '/v1/traces' or self.headers.get('X-Fixture-Token') != owner.token
                            or self.headers.get('Content-Encoding') not in (None, '', 'identity')
                            or not 0 <= length <= MAX_BODY):
                        raise ValueError('unexpected capture request')
                    data = self.rfile.read(length)
                    if len(data) != length:
                        raise ValueError('short capture request')
                    owner.total += len(data)
                    if owner.total > MAX_CAPTURE or len(owner.records) >= 64:
                        raise ValueError('capture cap')
                    payload = json.loads(data)
                    boundary.flatten(payload)
                    mode = owner.mode
                    owner.records.append({'mode': mode, 'payload': payload, 'bytes': len(data)})
                    if mode == 'connection-loss':
                        self.connection.shutdown(socket.SHUT_RDWR)
                        return
                    if mode == 'timeout':
                        time.sleep(.4)
                    code = {'ok': 200, 'reject': 400, 'unavailable': 503,
                            'backpressure': 429, 'timeout': 200}[mode]
                    self.send_response(code)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', '2')
                    self.end_headers()
                    self.wfile.write(b'{}')
                except (BrokenPipeError, ConnectionResetError):
                    pass  # expected after the explicit short exporter deadline
                except Exception as exc:
                    owner.errors.append(type(exc).__name__ + ': ' + str(exc))
                    self.close_connection = True
                finally:
                    owner.idle.set()

        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.server.server_address[1]
        try:
            self.thread = threading.Thread(target=self.server.serve_forever,
                kwargs={'poll_interval': .05}, name='t7-capture', daemon=True)
            self.thread.start()
        except BaseException:
            self.server.server_close()
            raise

    def close(self):
        if self.thread and self.thread.is_alive():
            self.server.shutdown()
            self.thread.join(2)
        if self.server:
            self.server.server_close()
        if self.thread and self.thread.is_alive():
            raise RuntimeError('capture thread remains alive')
        with socket.socket() as proof:
            proof.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            proof.bind(('127.0.0.1', self.port))


def policy(executable, state, port, probe=False):
    reads = [control.HOST_PYTHON.parent.parent.parent] if probe else [executable]
    text = control.policy(executable, reads, state, network=False, inbound=False,
                          native_files=None if probe else [executable])
    text += '(allow network-inbound network-outbound (literal ' + control.literal(state / 'receiver.sock') + '))\n'
    text += '(allow network-outbound (remote tcp "localhost:%d"))\n' % port
    return text


def config(port, token):
    # JSON is a YAML subset, avoiding a YAML dependency and text interpolation.
    return {
        'receivers': {'otlp': {'protocols': {'http': {
            'transport': 'unix', 'endpoint': 'receiver.sock', 'max_request_body_size': MAX_BODY,
            'read_timeout': '1s', 'read_header_timeout': '1s', 'write_timeout': '1s',
            'compression_algorithms': [''],
        }}}},
        'exporters': {'otlp_http': {
            'endpoint': 'http://127.0.0.1:%d' % port, 'encoding': 'json', 'compression': 'none',
            'timeout': '200ms', 'headers': {'X-Fixture-Token': token},
            'retry_on_failure': {'enabled': False}, 'sending_queue': {'enabled': False},
        }},
        'service': {'telemetry': {
            'logs': {'level': 'error', 'encoding': 'json'},
            'metrics': {'level': 'none', 'readers': []}, 'traces': {'processors': []},
        }, 'pipelines': {'traces': {'receivers': ['otlp'], 'exporters': ['otlp_http']}}},
    }


class Collector:
    def __init__(self, ps, root, binary, registry):
        self.ps = ps
        self.root = root
        self.child = None
        self.capture = None
        self.calls = 0
        self.statuses = []
        self.available = True
        registry.append(self)  # ownership survives a partially failed constructor
        root.mkdir()
        try:
            token = capture_nonce()
            self.nonce_digest = boundary.digest(token)
            self.capture = Capture(token)
            self.port = self.capture.port
            path = root / 'collector.json'
            path.write_text(json.dumps(config(self.port, token)))
            self.child = ps.start([binary, '--config=file:' + str(path)],
                 policy_text=policy(binary, root, self.port), state=root)
            deadline = time.monotonic() + 12
            while not (root / 'receiver.sock').exists():
                ps.tick()
                if self.child.poll() is not None:
                    raise RuntimeError('Collector exited: ' + bytes(ps.logs[self.child.pid][1]).decode('utf8', 'replace'))
                if time.monotonic() > deadline:
                    raise TimeoutError('Collector Unix receiver readiness')
            if not stat.S_ISSOCK((root / 'receiver.sock').lstat().st_mode):
                raise ValueError('receiver is not socket')
            self.check()
        except BaseException:
            self.close()
            raise

    @property
    def records(self):
        return self.capture.records

    @property
    def mode(self):
        return self.capture.mode

    @mode.setter
    def mode(self, value):
        self.capture.mode = value

    def check(self):
        self.ps.tick()
        if self.ps.stats.get('peak_scratch', 0) > 512 << 20:
            raise RuntimeError('512 MiB scratch threshold')
        if self.capture.errors:
            raise RuntimeError('capture errors: ' + str(self.capture.errors))
        if self.child.poll() is None and self.ps.listeners(self.child):
            raise RuntimeError('unexpected Collector TCP listener')

    def request(self, data):
        if len(data) > MAX_BODY:
            raise ValueError('request cap')
        self.calls += 1
        client = http.client.HTTPConnection('localhost', timeout=1)
        try:
            client.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            client.sock.settimeout(1)
            previous = os.open('.', os.O_RDONLY)
            try:
                os.chdir(self.root)
                client.sock.connect('receiver.sock')
            finally:
                os.fchdir(previous)
                os.close(previous)
            client.request('POST', '/v1/traces', data, {'Content-Type': 'application/json', 'Connection': 'close'})
            response = client.getresponse()
            body = response.read(8193)
            if len(body) > 8192:
                raise ValueError('response cap')
            self.statuses.append(response.status)
            return response.status
        finally:
            client.close()
            end = time.monotonic() + 1
            while not self.capture.idle.is_set():
                self.ps.tick()
                if time.monotonic() > end:
                    raise TimeoutError('capture did not finish bounded fault')
            self.check()

    def send(self, payload):
        if self.request(boundary.canonical(payload)) != 200:
            raise RuntimeError('OTLP export rejected')
        # Timeout fixture's sink finishes after exporter deadline; drain before next mode.

    def malformed(self):
        return self.request(b'{malformed') == 400

    def unavailable(self):
        self.ps.stop(self.child, kill=True)
        if self.child.returncode != -9:
            raise RuntimeError('Collector physical death not established')
        self.available = False

    def close(self):
        errors = []
        if self.child:
            try:
                self.ps.stop(self.child)
            except Exception as exc:
                errors.append(str(exc))
        if self.capture:
            try:
                self.capture.close()
            except Exception as exc:
                errors.append(str(exc))
        if errors:
            raise RuntimeError('transport cleanup: ' + str(errors))


def sandbox_checks(ps, root, port):
    state = root / 'policy-probe'; state.mkdir()
    canary = root / 'forbidden'; canary.write_text('synthetic')
    source = Path(__file__).resolve().parents[2] / 't5/probe.py'
    script = state / 'probe.py'; shutil.copyfile(source, script)
    child = ps.start([control.HOST_PYTHON, '-I', '-S', '-B', script, canary, 'False'],
                     policy_text=policy(control.HOST_PYTHON, state, port, probe=True), state=state)
    observed = json.loads(ps.collect(child, 5))
    if observed != {'denied': 5} or canary.read_text() != 'synthetic':
        raise RuntimeError('sandbox boundary probe failed')
    return observed
