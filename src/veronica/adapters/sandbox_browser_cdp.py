"""Managed Chromium CDP driver for Veronica's visual browser toolkit.

Runs zero-dependency Python inside the isolated `full` sandbox container against
Chromium's loopback DevTools endpoint (`127.0.0.1:9222`).

Key reliability & safety properties:
- Proper RFC 6455 WebSocket framing (HTTP 101 boundary preservation, persistent
  read buffer, fragmentation/continuation, ping/pong, 16-bit & 64-bit lengths,
  8 MiB message cap).
- 3 minimal governed operations: `open`, `snapshot`, `action`
  (`click`, `type`, `press`, `scroll`, `extract`, `back`, `switch_tab`, `wait`).
- Semantic snapshot refs bound via `WeakRef` + semantic fingerprint validation
  (returns `STALE_SNAPSHOT` on ambiguity; checks visibility & occlusion before
  clicking; never exposes raw CDP URLs/Target IDs or arbitrary JS eval).
- Smooth, visible browser interactions (mouse move + ephemeral Shadow DOM click
  ripple, chunked `Input.insertText` typing, smooth wheel scrolling).
- Fail-closed CAPTCHA / anti-bot gate detection (`CAPTCHA_REQUIRED` ->
  `recovery: human_takeover`).
"""

from __future__ import annotations

import base64
import ipaddress
import json
import re
import urllib.parse
import zlib
from typing import Any, Dict, Optional

ALLOWED_PRESS_KEYS = frozenset((
    'Enter',
    'Escape',
    'Tab',
    'ArrowUp',
    'ArrowDown',
    'PageUp',
    'PageDown',
))

ALLOWED_ACTION_KINDS = frozenset((
    'click',
    'type',
    'press',
    'scroll',
    'extract',
    'back',
    'switch_tab',
    'wait',
    'screenshot',
))

ALLOWED_SCREENSHOT_FORMATS = frozenset(('png', 'jpeg', 'webp'))

ALLOWED_WAIT_CONDITIONS = frozenset((
    'content_changed',
    'navigation_complete',
    'element_visible',
))

MAX_BROWSER_URL_CHARS = 4096
MAX_TYPE_TEXT_CHARS = 2000


_SCHEME_PREFIX_RE = re.compile(r'^[a-zA-Z][a-zA-Z0-9+.-]*:')


def validate_browser_url(raw_url: str) -> str:
    url = str(raw_url or '').strip()
    if not url:
        raise ValueError('sandbox-browser-empty-url')
    if len(url) > MAX_BROWSER_URL_CHARS:
        raise ValueError('sandbox-browser-url-too-long')
    if any(ch in url for ch in ('\x00', '\r', '\n')):
        raise ValueError('sandbox-browser-invalid-url')
    low = url.lower()
    if low.startswith(('http://', 'https://')):
        pass
    elif _SCHEME_PREFIX_RE.match(url):
        # Reject javascript:, file:, data:, chrome:, about:, etc.
        raise ValueError('sandbox-browser-invalid-url')
    else:
        url = 'https://' + url
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise ValueError('sandbox-browser-invalid-url')
    if parsed.username is not None or parsed.password is not None:
        raise ValueError('sandbox-browser-url-userinfo-forbidden')
    host = (parsed.hostname or '').strip().lower().rstrip('.')
    if not host:
        raise ValueError('sandbox-browser-invalid-url')
    if host in ('localhost', 'metadata.google.internal') or host.endswith(('.localhost', '.local', '.internal')):
        raise ValueError('sandbox-browser-url-host-forbidden')
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise ValueError('sandbox-browser-url-host-forbidden')
    except ValueError as exc:
        if str(exc) == 'sandbox-browser-url-host-forbidden':
            raise
    return url


def validate_browser_action_args(args: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize flat or nested `sandbox_browser_action` arguments."""
    tab_id = str(args.get('tab_id') or '').strip()
    snapshot_id = str(args.get('snapshot_id') or '').strip()
    raw_action = args.get('action')
    if isinstance(raw_action, dict):
        act = dict(raw_action)
    else:
        # Support flat LLM tool arguments as well as nested `action: {...}`
        act = {k: v for k, v in args.items() if k not in ('tab_id', 'snapshot_id', 'timeout_ms')}
    kind = str(act.get('kind') or '').strip().lower()
    if kind not in ALLOWED_ACTION_KINDS:
        raise ValueError(f'sandbox-browser-invalid-action-kind:{kind}')

    timeout_ms = 12000
    if args.get('timeout_ms') is not None:
        try:
            timeout_ms = max(1000, min(int(args['timeout_ms']), 18000))
        except (TypeError, ValueError) as exc:
            raise ValueError('sandbox-browser-invalid-timeout') from exc

    normalized: Dict[str, Any] = {'kind': kind}
    if kind == 'click':
        ref = _require_positive_int(act.get('ref'), 'sandbox-browser-invalid-ref')
        normalized['ref'] = ref
    elif kind == 'type':
        ref = _require_positive_int(act.get('ref'), 'sandbox-browser-invalid-ref')
        text = str(act.get('text') or '')
        if not text or len(text) > MAX_TYPE_TEXT_CHARS or '\x00' in text:
            raise ValueError('sandbox-browser-invalid-type-text')
        mode = str(act.get('mode') or 'replace').strip().lower()
        if mode not in ('replace', 'append'):
            raise ValueError('sandbox-browser-invalid-type-mode')
        submit = str(act.get('submit') or 'none').strip().lower()
        if submit not in ('none', 'enter'):
            raise ValueError('sandbox-browser-invalid-submit')
        normalized.update({'ref': ref, 'text': text, 'mode': mode, 'submit': submit})
    elif kind == 'press':
        key = str(act.get('key') or '').strip()
        if key not in ALLOWED_PRESS_KEYS:
            raise ValueError('sandbox-browser-invalid-key')
        normalized['key'] = key
    elif kind == 'scroll':
        direction = str(act.get('direction') or 'down').strip().lower()
        if direction not in ('up', 'down'):
            raise ValueError('sandbox-browser-invalid-scroll-direction')
        try:
            distance = max(100, min(int(act.get('distance', 680)), 2400))
        except (TypeError, ValueError) as exc:
            raise ValueError('sandbox-browser-invalid-scroll-distance') from exc
        normalized.update({'direction': direction, 'distance': distance})
        if act.get('ref') is not None:
            normalized['ref'] = _require_positive_int(act.get('ref'), 'sandbox-browser-invalid-ref')
    elif kind == 'extract':
        if act.get('ref') is not None:
            normalized['ref'] = _require_positive_int(act.get('ref'), 'sandbox-browser-invalid-ref')
        try:
            max_chars = max(256, min(int(act.get('max_chars', 4000)), 12000))
        except (TypeError, ValueError) as exc:
            raise ValueError('sandbox-browser-invalid-max-chars') from exc
        normalized['max_chars'] = max_chars
    elif kind == 'switch_tab':
        target_tab_id = str(act.get('target_tab_id') or '').strip()
        if not target_tab_id:
            raise ValueError('sandbox-browser-invalid-target-tab')
        normalized['target_tab_id'] = target_tab_id
    elif kind == 'wait':
        cond = str(act.get('condition') or 'content_changed').strip().lower()
        if cond not in ALLOWED_WAIT_CONDITIONS:
            raise ValueError('sandbox-browser-invalid-wait-condition')
        normalized['condition'] = cond
        if cond == 'element_visible':
            normalized['ref'] = _require_positive_int(act.get('ref'), 'sandbox-browser-invalid-ref')
    elif kind == 'back':
        pass
    elif kind == 'screenshot':
        from veronica.adapters.sandbox_boundary import normalize_sandbox_workspace_path
        full_page = bool(act.get('full_page', False))
        raw_path = str(act.get('output_path') or '/mnt/user-data/outputs/screenshot.png').strip()
        norm_path = normalize_sandbox_workspace_path(
            raw_path,
            allowed_roots=('/mnt/user-data/outputs', '/mnt/user-data/workspace'),
        )
        raw_fmt = str(act.get('format') or '').strip().lower()
        if not raw_fmt:
            low_p = norm_path.lower()
            if low_p.endswith('.webp'):
                raw_fmt = 'webp'
            elif low_p.endswith('.jpg') or low_p.endswith('.jpeg'):
                raw_fmt = 'jpeg'
            else:
                raw_fmt = 'png'
        if raw_fmt == 'jpg':
            raw_fmt = 'jpeg'
        if raw_fmt not in ALLOWED_SCREENSHOT_FORMATS:
            raise ValueError(f'sandbox-browser-invalid-screenshot-format:{raw_fmt}')
        try:
            quality = max(40, min(int(act.get('quality', 88)), 95))
        except (TypeError, ValueError) as exc:
            raise ValueError('sandbox-browser-invalid-screenshot-quality') from exc
        normalized.update({
            'full_page': full_page,
            'output_path': norm_path,
            'format': raw_fmt,
            'quality': quality,
        })
        if args.get('timeout_ms') is None:
            timeout_ms = 20000

    return {
        'tab_id': tab_id,
        'snapshot_id': snapshot_id,
        'action': normalized,
        'timeout_ms': timeout_ms,
    }


def _require_positive_int(val: Any, err_code: str) -> int:
    try:
        n = int(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(err_code) from exc
    if n <= 0:
        raise ValueError(err_code)
    return n


# Self-contained container-side CDP driver (Python 3 stdlib only, zero external deps).
_CONTAINER_CDP_DRIVER = r'''
import base64
import hashlib
import json
import math
import os
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.request

MAX_WS_MSG_BYTES = 16 * 1024 * 1024
CDP_HOST = "127.0.0.1"
CDP_PORT = 9222

CAPTCHA_URL_HINTS = (
    "wappass.baidu.com",
    "seccaptcha",
    "ds_svcp.html",
    "captcha",
    "verify.baidu",
    "challenge",
    "cdn-cgi/challenge-platform",
    "recaptcha",
    "hcaptcha",
    "turnstile",
    "geetest",
    "validate.perfdrive.com",
)
CAPTCHA_TEXT_HINTS = (
    "请完成安全验证",
    "安全验证",
    "安全验证码",
    "滑动拼图",
    "拖动滑块",
    "人机验证",
    "verify you are human",
    "are you a robot",
    "unusual traffic",
    "checking your browser",
    "just a moment",
    "access to this page has been denied",
)


def _http_json(path, method="GET", timeout=5.0):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(f"http://{CDP_HOST}:{CDP_PORT}{path}", method=method)
    with opener.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


class CdpSocket:
    def __init__(self, ws_url, connect_timeout=5.0):
        # ws://127.0.0.1:9222/devtools/page/...
        prefix = f"ws://{CDP_HOST}:{CDP_PORT}"
        if not ws_url.startswith(prefix):
            raise RuntimeError("unexpected-cdp-ws-url")
        ws_path = ws_url[len(prefix):]
        self.sock = socket.create_connection((CDP_HOST, CDP_PORT), timeout=connect_timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._buf = bytearray()
        self._next_id = 1
        self._handshake(ws_path)

    def _handshake(self, ws_path):
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {ws_path} HTTP/1.1\r\n"
            f"Host: {CDP_HOST}:{CDP_PORT}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        self.sock.sendall(req)
        self.sock.settimeout(5.0)
        while b"\r\n\r\n" not in self._buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("cdp-handshake-eof")
            self._buf.extend(chunk)
            if len(self._buf) > 65536:
                raise RuntimeError("cdp-handshake-header-too-large")
        idx = self._buf.index(b"\r\n\r\n")
        header_bytes = bytes(self._buf[:idx])
        del self._buf[:idx + 4]
        status_line = header_bytes.split(b"\r\n", 1)[0].decode("latin1", "replace")
        if " 101 " not in status_line:
            raise RuntimeError(f"cdp-handshake-rejected:{status_line[:80]}")

    def _read_exact(self, n, deadline):
        while len(self._buf) < n:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise TimeoutError("cdp-read-timeout")
            self.sock.settimeout(max(0.05, rem))
            chunk = self.sock.recv(max(4096, min(65536, n - len(self._buf))))
            if not chunk:
                raise ConnectionError("cdp-eof")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode, payload):
        mask = os.urandom(4)
        ln = len(payload)
        hdr = bytearray([0x80 | (opcode & 0x0F)])
        if ln < 126:
            hdr.append(0x80 | ln)
        elif ln < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", ln))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", ln))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def _recv_message(self, deadline):
        fragments = bytearray()
        msg_opcode = None
        while True:
            b0, b1 = self._read_exact(2, deadline)
            fin = (b0 & 0x80) != 0
            opcode = b0 & 0x0F
            masked = (b1 & 0x80) != 0
            ln = b1 & 0x7F
            if ln == 126:
                ln = struct.unpack("!H", self._read_exact(2, deadline))[0]
            elif ln == 127:
                ln = struct.unpack("!Q", self._read_exact(8, deadline))[0]
            if ln > MAX_WS_MSG_BYTES:
                raise RuntimeError("cdp-message-too-large")
            mask_key = self._read_exact(4, deadline) if masked else None
            payload = self._read_exact(ln, deadline) if ln > 0 else b""
            if mask_key:
                payload = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))

            if opcode == 0x9:  # ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode == 0x8:  # close
                raise ConnectionError("cdp-closed")

            if opcode != 0x0:
                msg_opcode = opcode
                fragments = bytearray(payload)
            else:
                fragments.extend(payload)
                if len(fragments) > MAX_WS_MSG_BYTES:
                    raise RuntimeError("cdp-message-too-large")
            if fin:
                if msg_opcode == 0x1:
                    return fragments.decode("utf-8", "replace")
                return ""

    def call(self, method, params=None, timeout=6.0):
        cid = self._next_id
        self._next_id += 1
        req = {"id": cid, "method": method}
        if params is not None:
            req["params"] = params
        self._send_frame(0x1, json.dumps(req, ensure_ascii=False).encode("utf-8"))
        deadline = time.monotonic() + timeout
        while True:
            raw = self._recv_message(deadline)
            if not raw:
                continue
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            if msg.get("id") == cid:
                if "error" in msg:
                    err = msg["error"]
                    raise RuntimeError(f"cdp-error:{err.get('message', err)}")
                return msg.get("result") or {}

    def eval_json(self, expression, timeout=6.0):
        res = self.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": True,
            },
            timeout=timeout,
        )
        if "exceptionDetails" in res:
            ex = res["exceptionDetails"]
            txt = ex.get("text") or ((ex.get("exception") or {}).get("description")) or "js-exception"
            raise RuntimeError(f"js-exception:{str(txt)[:200]}")
        val = (res.get("result") or {}).get("value")
        if isinstance(val, str):
            return json.loads(val)
        return val

    def close(self):
        try:
            self._send_frame(0x8, b"")
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


def _list_page_targets(wait_ready_seconds=0.0):
    deadline = time.monotonic() + max(0.0, float(wait_ready_seconds))
    last_exc = None
    while True:
        try:
            targets = _http_json("/json/list")
            pages = [
                t for t in targets
                if t.get("type") == "page"
                and t.get("webSocketDebuggerUrl")
                and not str(t.get("url") or "").startswith("devtools://")
            ]
            if pages or time.monotonic() >= deadline:
                return pages
        except Exception as exc:
            last_exc = exc
            if time.monotonic() >= deadline:
                raise
        time.sleep(0.25)
    if last_exc is not None:
        raise last_exc
    return []


def _tab_id_for_target(target):
    tid = str(target.get("id") or "")
    return f"tab_{tid[:8]}" if tid else "tab_main"


def _select_target(pages, preferred_tab_id=""):
    if not pages:
        raise RuntimeError("no-browser-page-target")
    if preferred_tab_id:
        for p in pages:
            if _tab_id_for_target(p) == preferred_tab_id:
                return p
        raise RuntimeError("TAB_CLOSED")
    # Prefer non-blank page if multiple pages exist
    for p in pages:
        u = str(p.get("url") or "")
        if u and u not in ("about:blank", "chrome://newtab/"):
            return p
    return pages[0]


def _activate_target(target):
    tid = target.get("id")
    if not tid:
        return
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        opener.open(f"http://{CDP_HOST}:{CDP_PORT}/json/activate/{tid}", timeout=3.0).read()
    except Exception:
        pass


def _ensure_window_fills_desktop(cdp, target):
    """Best-effort CDP window resize so visible Chromium fills the full X11 desktop (no right gray gap).

    Strictly fail-safe: silently no-ops in headless mode or when Browser domain is unavailable.
    """
    tid = target.get("id")
    if not tid:
        return
    try:
        ver = _http_json("/json/version")
        browser_ws = str(ver.get("webSocketDebuggerUrl") or "").strip()
        if not browser_ws:
            return
        screen = cdp.eval_json(
            "JSON.stringify({w:Math.round(window.screen&&window.screen.width||0),h:Math.round(window.screen&&window.screen.height||0)})",
            timeout=1.5,
        )
        sw = int(screen.get("w") or 0)
        sh = int(screen.get("h") or 0)
        if sw < 640 or sh < 480 or sw > 4096 or sh > 2560:
            return
        bcdp = CdpSocket(browser_ws)
        try:
            win_info = bcdp.call("Browser.getWindowForTarget", {"targetId": tid}, timeout=1.5)
            wid = win_info.get("windowId")
            bounds = win_info.get("bounds") or {}
            if not isinstance(wid, int):
                return
            cur_w = int(bounds.get("width") or 0)
            cur_h = int(bounds.get("height") or 0)
            cur_l = int(bounds.get("left") or 0)
            cur_t = int(bounds.get("top") or 0)
            if cur_w >= sw and cur_h >= sh and cur_l == 0 and cur_t == 0:
                return
            if str(bounds.get("windowState") or "") in ("maximized", "minimized", "fullscreen"):
                try:
                    bcdp.call("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}}, timeout=1.5)
                except Exception:
                    pass
            bcdp.call(
                "Browser.setWindowBounds",
                {"windowId": wid, "bounds": {"left": 0, "top": 0, "width": sw, "height": sh}},
                timeout=1.5,
            )
        finally:
            bcdp.close()
    except Exception:
        pass


def _detect_captcha(url, title, visible_text):
    low_url = (url or "").lower()
    low_title = (title or "").lower()
    low_text = (visible_text or "").lower()
    for h in CAPTCHA_URL_HINTS:
        if h in low_url:
            return True
    if any(h in low_title for h in ("安全验证", "安全验证码", "人机验证", "captcha", "verify", "just a moment", "attention required")):
        return True
    if len(low_text) < 1200:
        for h in CAPTCHA_TEXT_HINTS:
            if h in low_text:
                return True
    return False


AUTH_URL_HINTS = ("/login", "/signin", "/sign-in", "/auth/", "/oauth", "/sso", "/accounts/login", "/checkpoint")
AUTH_TEXT_HINTS = ("two-factor", "2fa", "one-time password", "验证码登录", "扫码登录", "请输入密码", "sign in to continue")


def _detect_auth_wall(url, title, visible_text, elements=None):
    low_url = (url or "").lower()
    low_title = (title or "").lower()
    low_text = (visible_text or "").lower()
    has_pw = any(isinstance(e, dict) and e.get("is_password") for e in (elements or []))
    if has_pw:
        if any(h in low_url for h in AUTH_URL_HINTS) or any(h in low_title for h in ("login", "sign in", "登录", "认证")):
            return True
        if len(low_text) < 1600 and any(h in low_text for h in ("password", "密码", "sign in", "log in", "登录")):
            return True
    if len(low_text) < 1200 and any(h in low_text for h in AUTH_TEXT_HINTS):
        return True
    return False


def _detect_sensitive_gate(snap):
    if not isinstance(snap, dict):
        return None
    if _detect_captcha(snap.get("url"), snap.get("title"), snap.get("visible_text")):
        return "CAPTCHA_REQUIRED"
    if _detect_auth_wall(snap.get("url"), snap.get("title"), snap.get("visible_text"), snap.get("elements")):
        return "AUTH_REQUIRED"
    return None


def _precheck_page_gate(cdp):
    try:
        meta = cdp.eval_json(
            'JSON.stringify({url:location.href||"",title:document.title||"",text:(document.body&&document.body.innerText?document.body.innerText.slice(0,1200):""),has_pw:!!document.querySelector("input[type=password]")})',
            timeout=2.0,
        )
    except Exception:
        # Fail-closed (P0-2): never proceed with blind clicks/typing if page gate precheck fails
        return "AUTH_REQUIRED"
    if not isinstance(meta, dict):
        return "AUTH_REQUIRED"
    if _detect_captcha(meta.get("url"), meta.get("title"), meta.get("text")):
        return "CAPTCHA_REQUIRED"
    fake_els = [{"is_password": True}] if meta.get("has_pw") else []
    if _detect_auth_wall(meta.get("url"), meta.get("title"), meta.get("text"), fake_els):
        return "AUTH_REQUIRED"
    return None


SNAPSHOT_JS_TEMPLATE = r"""
(() => {
  const SCOPE = __SCOPE__;
  const MAX_ELEMENTS = __MAX_ELEMENTS__;
  const MAX_CHARS = __MAX_CHARS__;
  const ROOT_KEY = "__vrnSnap";

  const ensureStore = () => {
    if (!window[ROOT_KEY] || typeof window[ROOT_KEY] !== "object") {
      Object.defineProperty(window, ROOT_KEY, {
        value: { seq: 0, rev: 0, order: [], byId: Object.create(null) },
        writable: true,
        configurable: true,
        enumerable: false,
      });
    }
    return window[ROOT_KEY];
  };

  const store = ensureStore();
  store.seq += 1;
  store.rev += 1;
  const snapId = "snap_" + store.seq + "_" + Date.now().toString(36).slice(-4);
  const now = Date.now();

  const isDriverHudNode = (el) => {
    if (!el) return false;
    const ch = store._cursorHost;
    const rh = store._rippleHost;
    if (ch && (el === ch || (ch.contains && ch.contains(el)))) return true;
    if (rh && (el === rh || (rh.contains && rh.contains(el)))) return true;
    return false;
  };

  const isVisible = (el) => {
    if (!el || !el.isConnected) return false;
    if (isDriverHudNode(el)) return false;
    const style = window.getComputedStyle(el);
    if (!style || style.display === "none" || style.visibility === "hidden" || parseFloat(style.opacity || "1") <= 0.02) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    if (rect.width < 3 || rect.height < 3) return false;
    if (SCOPE === "viewport") {
      const vw = window.innerWidth || 1920;
      const vh = window.innerHeight || 1080;
      if (rect.bottom < -40 || rect.top > vh + 120 || rect.right < -40 || rect.left > vw + 40) {
        return false;
      }
    }
    return true;
  };

  const getRole = (el) => {
    const explicit = (el.getAttribute("role") || "").trim().toLowerCase();
    if (explicit) return explicit;
    const tag = (el.tagName || "").toLowerCase();
    if (tag === "a") return "link";
    if (tag === "button") return "button";
    if (tag === "textarea") return "textbox";
    if (tag === "select") return "combobox";
    if (tag === "input") {
      const tp = (el.getAttribute("type") || "text").toLowerCase();
      if (tp === "search") return "searchbox";
      if (tp === "submit" || tp === "button" || tp === "reset") return "button";
      if (tp === "checkbox") return "checkbox";
      if (tp === "radio") return "radio";
      return "textbox";
    }
    if (el.isContentEditable) return "textbox";
    return tag || "generic";
  };

  const getName = (el) => {
    const isContentEdit = Boolean(el.isContentEditable);
    const parts = [
      el.getAttribute("aria-label"),
      el.getAttribute("placeholder"),
      el.getAttribute("title"),
      el.getAttribute("alt"),
      el.tagName === "INPUT" && (el.type === "submit" || el.type === "button") ? el.value : "",
      isContentEdit ? "" : (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim(),
    ];
    for (const p of parts) {
      const s = (p || "").trim();
      if (s) return s.slice(0, 90);
    }
    return "";
  };

  const isEditable = (el) => {
    const tag = (el.tagName || "").toLowerCase();
    if (el.isContentEditable) return true;
    if (tag === "textarea") return !el.disabled && !el.readOnly;
    if (tag === "input") {
      const tp = (el.getAttribute("type") || "text").toLowerCase();
      if (["button", "submit", "reset", "checkbox", "radio", "file", "hidden", "image"].includes(tp)) return false;
      return !el.disabled && !el.readOnly;
    }
    return false;
  };

  const selector = [
    "input:not([type='hidden'])",
    "textarea",
    "select",
    "button",
    "a[href]",
    "[role='button']",
    "[role='link']",
    "[role='searchbox']",
    "[role='textbox']",
    "[role='tab']",
    "[role='menuitem']",
    "[contenteditable='true']",
  ].join(",");

  const nodes = Array.from(document.querySelectorAll(selector));
  const elements = [];
  const bindings = Object.create(null);
  let refNum = 0, elementsCut = false;

  for (const el of nodes) {

    if (!isVisible(el)) continue;
    const role = getRole(el);
    const name = getName(el);
    const editable = isEditable(el);
    const enabled = !el.disabled && el.getAttribute("aria-disabled") !== "true";
    if (!editable && !name && role !== "searchbox" && role !== "textbox") continue;

    if (refNum >= MAX_ELEMENTS) { elementsCut = true; break; }
    refNum += 1;
    const tag = (el.tagName || "").toLowerCase();
    const inputType = tag === "input" ? (el.getAttribute("type") || "text").toLowerCase() : "";
    const href = tag === "a" ? (el.getAttribute("href") || "").slice(0, 180) : "";
    const fp = `${tag}|${role}|${inputType}|${name.slice(0, 50)}`;

    bindings[refNum] = {
      ref: refNum,
      weak: typeof WeakRef === "function" ? new WeakRef(el) : { deref: () => el },
      tag,
      role,
      name,
      inputType,
      href,
      fp,
      editable,
      enabled,
    };

    const item = { ref: refNum, role, name: name || (editable ? (el.id || inputType || "input") : role) };
    if (editable) item.editable = true;
    if (inputType === "password") item.is_password = true;
    if (!enabled) item.enabled = false;
    if (href && /^https?:\/\//i.test(href)) item.href = href;
    // Privacy-at-source: never leak typed input values into DOM snapshots, tool results, or telemetry
    if (editable) {
      const curValLen = (el.value || "").length;
      if (curValLen > 0) item.value_length = curValLen;
    }
    elements.push(item);
  }

  store.byId[snapId] = {
    createdAt: now,
    url: location.href,
    rev: store.rev,
    bindings,
  };
  store.order.push(snapId);
  while (store.order.length > 3) {
    const oldId = store.order.shift();
    delete store.byId[oldId];
  }

  const rawText = (document.body && document.body.innerText ? document.body.innerText : "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
  const truncated = rawText.length > MAX_CHARS;
  const visibleText = truncated ? rawText.slice(0, MAX_CHARS) : rawText;

  const docEl = document.documentElement || document.body;
  const scrollY = Math.round(window.scrollY || window.pageYOffset || 0);
  const maxScrollY = Math.max(0, (docEl ? docEl.scrollHeight : 0) - (window.innerHeight || 1080));

  return JSON.stringify({
    snapshot_id: snapId,
    document_revision: store.rev,
    url: location.href || "",
    title: document.title || "",
    elements,
    visible_text: visibleText,
    truncated: truncated || elementsCut,
    scroll: {
      y: scrollY,
      max_y: maxScrollY,
      can_scroll_down: scrollY + 24 < maxScrollY,
    },
    page_state: document.readyState || "complete",
  });
})()
"""


RESOLVE_REF_JS_TEMPLATE = r"""
(() => {
  const SNAP_ID = __SNAP_ID__;
  const REF_NUM = __REF_NUM__;
  const REQUIRE_EDITABLE = __REQUIRE_EDITABLE__;
  const ROOT_KEY = "__vrnSnap";
  const store = window[ROOT_KEY];
  if (!store || !store.byId || !store.byId[SNAP_ID]) {
    return JSON.stringify({ ok: false, code: "STALE_SNAPSHOT" });
  }
  const snap = store.byId[SNAP_ID];
  if (Date.now() - snap.createdAt > 120000) {
    return JSON.stringify({ ok: false, code: "STALE_SNAPSHOT" });
  }
  const b = snap.bindings[REF_NUM];
  if (!b) {
    return JSON.stringify({ ok: false, code: "ELEMENT_NOT_FOUND" });
  }

  let el = b.weak ? b.weak.deref() : null;
  if (!el || !el.isConnected) {
    // Attempt strict unique semantic rebind inside same document for React/Vue re-renders
    const candidates = Array.from(document.querySelectorAll(b.tag || "*")).filter((cand) => {
      if (!cand.isConnected) return false;
      const st = window.getComputedStyle(cand);
      if (!st || st.display === "none" || st.visibility === "hidden") return false;
      const r = cand.getBoundingClientRect();
      if (r.width < 3 || r.height < 3) return false;
      const nm = (
        cand.getAttribute("aria-label") ||
        cand.getAttribute("placeholder") ||
        cand.getAttribute("title") ||
        (cand.tagName === "INPUT" && (cand.type === "submit" || cand.type === "button") ? cand.value : "") ||
        (cand.innerText || cand.textContent || "").replace(/\s+/g, " ").trim()
      ).slice(0, 90);
      const tp = cand.tagName.toLowerCase() === "input" ? (cand.getAttribute("type") || "text").toLowerCase() : "";
      return nm === b.name && tp === b.inputType;
    });
    if (candidates.length === 1) {
      el = candidates[0];
    } else {
      return JSON.stringify({ ok: false, code: "STALE_SNAPSHOT" });
    }
  }

  if (el.disabled || el.getAttribute("aria-disabled") === "true") {
    return JSON.stringify({ ok: false, code: "ELEMENT_DISABLED" });
  }
  if (REQUIRE_EDITABLE && !b.editable && !el.isContentEditable) {
    return JSON.stringify({ ok: false, code: "ELEMENT_NOT_EDITABLE" });
  }

  try {
    el.scrollIntoView({ block: "center", inline: "center", behavior: "instant" });
  } catch (e) {}

  const rect = el.getBoundingClientRect();
  if (rect.width < 2 || rect.height < 2) {
    return JSON.stringify({ ok: false, code: "ELEMENT_NOT_FOUND" });
  }
  const cx = Math.max(4, Math.min((window.innerWidth || 1920) - 4, rect.left + rect.width / 2));
  const cy = Math.max(4, Math.min((window.innerHeight || 1080) - 4, rect.top + rect.height / 2));

  // Hit-test occlusion check (excludes ONLY driver-owned Shadow DOM cursor/ripple node references)
  if (typeof document.elementsFromPoint === "function") {
    const ch = store._cursorHost;
    const rh = store._rippleHost;
    const isHud = (h) => Boolean((ch && (h === ch || (ch.contains && ch.contains(h)))) || (rh && (h === rh || (rh.contains && rh.contains(h)))));
    const hits = document.elementsFromPoint(cx, cy).filter((h) => !isHud(h));
    if (hits.length > 0) {
      const top = hits[0];
      const sameFamily = top === el || el.contains(top) || (top.contains && top.contains(el));
      if (!sameFamily) {
        const label = (top.getAttribute && (top.getAttribute("role") || top.className)) || top.tagName || "";
        return JSON.stringify({ ok: false, code: "ELEMENT_OCCLUDED", blocker: String(label).slice(0, 60) });
      }
    }
  }

  return JSON.stringify({
    ok: true,
    x: Math.round(cx),
    y: Math.round(cy),
    role: b.role,
    name: b.name,
    is_password: b.inputType === "password",
  });
})()
"""


AI_CURSOR_JS_TEMPLATE = r"""
(() => {
  const OP = __OP__;
  const X = __X__;
  const Y = __Y__;
  const PRESSED = __PRESSED__;
  const ROOT_KEY = "__vrnSnap";
  try {
    if (!window[ROOT_KEY] || typeof window[ROOT_KEY] !== "object") {
      Object.defineProperty(window, ROOT_KEY, {
        value: { seq: 0, rev: 0, order: [], byId: Object.create(null) },
        writable: true,
        configurable: true,
        enumerable: false,
      });
    }
    const store = window[ROOT_KEY];
    if (OP === "hide") {
      if (store._cursorHost && store._cursorHost.parentNode) {
        store._cursorHost.parentNode.removeChild(store._cursorHost);
      }
      store._cursorHost = null;
      return JSON.stringify({ ok: true });
    }
    if (OP === "get") {
      const pos = store._cursorPos;
      const vw = Math.round(window.innerWidth || 1280);
      const vh = Math.round(window.innerHeight || 720);
      return JSON.stringify({
        ok: true,
        has_pos: Boolean(pos && typeof pos.x === "number" && typeof pos.y === "number"),
        x: pos ? Math.round(pos.x) : Math.round(vw * 0.5),
        y: pos ? Math.round(pos.y) : Math.round(vh * 0.32),
        vw,
        vh,
        focused: Boolean(document.hasFocus && document.hasFocus()),
        sx: Math.round(window.screenX || window.screenLeft || 0),
        sy: Math.round(window.screenY || window.screenTop || 0),
        ow: Math.round(window.outerWidth || 0),
        oh: Math.round(window.outerHeight || 0),
        sw: Math.round((window.screen && window.screen.width) || 0),
        sh: Math.round((window.screen && window.screen.height) || 0),
      });
    }
    let host = store._cursorHost;
    if (!host || !host.isConnected) {
      host = document.createElement("div");
      host.setAttribute("aria-hidden", "true");
      host.style.cssText = "position:fixed;inset:0;pointer-events:none!important;z-index:2147483647;contain:strict;";
      const root = host.attachShadow({ mode: "closed" });
      const style = document.createElement("style");
      style.textContent = `
        * { pointer-events: none !important; user-select: none !important; }
        .ptr {
          position: fixed; left: 0; top: 0; width: 24px; height: 24px;
          will-change: transform;
          transition: transform 28ms linear;
          filter: drop-shadow(0 2px 5px rgba(0,0,0,0.45));
        }
        .ptr svg { width: 22px; height: 22px; display: block; transition: transform 90ms ease-out; transform-origin: 3px 3px; }
        .ptr[data-pressed="1"] svg { transform: scale(0.84); }
        .halo {
          position: absolute; left: 1px; top: 1px; width: 12px; height: 12px;
          border-radius: 9999px; transform: translate(-50%,-50%);
          background: radial-gradient(circle, rgba(56,189,248,0.45) 0%, rgba(56,189,248,0) 70%);
        }
      `;
      const ptr = document.createElement("div");
      ptr.className = "ptr";
      ptr.innerHTML = `<span class="halo"></span><svg viewBox="0 0 24 24" fill="none"><path d="M4.2 3.2L18.8 11.4L12.4 13.1L9.6 19.4L4.2 3.2Z" fill="#0f172a" stroke="#f8fafc" stroke-width="1.8" stroke-linejoin="round"/></svg>`;
      root.appendChild(style);
      root.appendChild(ptr);
      document.documentElement.appendChild(host);
      store._cursorHost = host;
      store._cursorPtr = ptr;
    }
    const ptr = store._cursorPtr;
    if (ptr) {
      ptr.style.transform = `translate3d(${X}px, ${Y}px, 0)`;
      ptr.setAttribute("data-pressed", PRESSED ? "1" : "0");
    }
    store._cursorPos = { x: X, y: Y };
    return JSON.stringify({ ok: true });
  } catch (e) {
    return JSON.stringify({ ok: false });
  }
})()
"""


RIPPLE_JS_TEMPLATE = r"""
(() => {
  const X = __X__;
  const Y = __Y__;
  const LABEL = __LABEL__;
  const ROOT_KEY = "__vrnSnap";
  try {
    if (!window[ROOT_KEY] || typeof window[ROOT_KEY] !== "object") {
      Object.defineProperty(window, ROOT_KEY, {
        value: { seq: 0, rev: 0, order: [], byId: Object.create(null) },
        writable: true,
        configurable: true,
        enumerable: false,
      });
    }
    const store = window[ROOT_KEY];
    if (store._rippleTimer) {
      try { window.clearTimeout(store._rippleTimer); } catch (e) {}
      store._rippleTimer = null;
    }
    if (store._rippleHost && store._rippleHost.parentNode) {
      store._rippleHost.parentNode.removeChild(store._rippleHost);
    }
    const host = document.createElement("div");
    host.setAttribute("aria-hidden", "true");
    host.style.cssText = "position:fixed;inset:0;pointer-events:none!important;z-index:2147483646;contain:strict;";
    const root = host.attachShadow({ mode: "closed" });
    const style = document.createElement("style");
    style.textContent = `
      * { pointer-events: none !important; }
      @keyframes vrnPulse {
        0% { transform: translate(-50%,-50%) scale(0.45); opacity: 0.95; }
        100% { transform: translate(-50%,-50%) scale(1.9); opacity: 0; }
      }
      .ring {
        position: fixed; left: ${X}px; top: ${Y}px; width: 28px; height: 28px;
        border-radius: 9999px; border: 2.5px solid #38bdf8;
        background: rgba(56,189,248,0.18); box-shadow: 0 0 14px rgba(56,189,248,0.55);
        animation: vrnPulse 480ms cubic-bezier(0.22,1,0.36,1) forwards;
      }
      .tag {
        position: fixed; left: ${Math.min((window.innerWidth||1920)-180, Math.max(12, X+20))}px;
        top: ${Math.max(12, Y-14)}px; padding: 3px 8px; border-radius: 999px;
        background: rgba(15,23,42,0.88); color: #e2e8f0; border: 1px solid rgba(56,189,248,0.45);
        font: 500 11px/1.3 system-ui,-apple-system,sans-serif; white-space: nowrap;
      }
    `;
    const ring = document.createElement("div");
    ring.className = "ring";
    root.appendChild(style);
    root.appendChild(ring);
    if (LABEL) {
      const tag = document.createElement("div");
      tag.className = "tag";
      tag.textContent = LABEL;
      root.appendChild(tag);
    }
    document.documentElement.appendChild(host);
    store._rippleHost = host;
    store._rippleTimer = window.setTimeout(() => {
      try {
        if (store._rippleHost === host) store._rippleHost = null;
        if (host.parentNode) host.parentNode.removeChild(host);
      } catch (e) {}
    }, 520);
  } catch (e) {}
  return "ok";
})()
"""


def _normalize_interaction(raw):
    cfg = raw if isinstance(raw, dict) else {}
    vis = str(cfg.get("cursor_visibility") or "page").strip().lower()
    if vis not in ("hidden", "page", "desktop_preferred"):
        vis = "page"
    mot = str(cfg.get("cursor_motion") or "smooth").strip().lower()
    if mot not in ("instant", "smooth", "bezier"):
        mot = "smooth"
    cad = str(cfg.get("typing_cadence") or "chunked").strip().lower()
    if cad not in ("instant", "chunked", "human"):
        cad = "chunked"
    scr = str(cfg.get("scroll_motion") or "smooth").strip().lower()
    if scr not in ("instant", "smooth"):
        scr = "smooth"
    try:
        pause_ms = max(0, min(500, int(cfg.get("pre_action_pause_ms", 0))))
    except Exception:
        pause_ms = 0
    return {
        "cursor_visibility": vis,
        "cursor_motion": mot,
        "click_feedback": bool(cfg.get("click_feedback", True)),
        "typing_cadence": cad,
        "scroll_motion": scr,
        "pre_action_pause_ms": pause_ms,
    }


def _remaining_budget(deadline, reserve=1.6):
    return max(0.0, deadline - time.monotonic() - reserve)


def _cursor_eval(cdp, op, x=0, y=0, pressed=False, timeout=1.2):
    try:
        expr = (
            AI_CURSOR_JS_TEMPLATE
            .replace("__OP__", json.dumps(op))
            .replace("__X__", str(int(x)))
            .replace("__Y__", str(int(y)))
            .replace("__PRESSED__", "true" if pressed else "false")
        )
        res = cdp.eval_json(expr, timeout=timeout)
        return res if isinstance(res, dict) else {}
    except Exception:
        return {}


_XDOTOOL_BIN = shutil.which("xdotool")


def _compute_safe_x11_origin(meta):
    """Return `(origin_x, origin_y, sw, sh)` if window is focused & viewport maps safely to X11 screen."""
    if not _XDOTOOL_BIN or not os.environ.get("DISPLAY"):
        return None
    if not meta.get("focused"):
        return None
    sw = int(meta.get("sw") or 0)
    sh = int(meta.get("sh") or 0)
    vw = int(meta.get("vw") or 0)
    vh = int(meta.get("vh") or 0)
    ow = int(meta.get("ow") or 0)
    oh = int(meta.get("oh") or 0)
    sx = int(meta.get("sx") or 0)
    sy = int(meta.get("sy") or 0)
    if sw < 320 or sh < 240 or vw <= 0 or vh <= 0 or ow <= 0 or oh <= 0:
        return None
    if abs(ow - vw) > 64 or oh < vh or (oh - vh) > 220:
        return None
    chrome_top = max(0, oh - vh)
    chrome_left = max(0, (ow - vw) // 2)
    ox = sx + chrome_left
    oy = sy + chrome_top
    if ox < 0 or oy < 0 or ox + vw > sw + 16 or oy + vh > sh + 16:
        return None
    return (ox, oy, sw, sh)


def _sync_x11_pointer_best_effort(x11_origin, vx, vy):
    if not x11_origin or not _XDOTOOL_BIN:
        return
    ox, oy, sw, sh = x11_origin
    tx = max(1, min(sw - 2, int(ox + vx)))
    ty = max(1, min(sh - 2, int(oy + vy)))
    try:
        subprocess.run(
            [_XDOTOOL_BIN, "mousemove", "--", str(tx), str(ty)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=0.12,
            check=False,
        )
    except Exception:
        pass


def _verify_live_typing_target(cdp, timeout=1.5):
    """Verify right before clear/type/submit that live activeElement is still editable and non-password."""
    try:
        info = cdp.eval_json(
            'JSON.stringify((() => {'
            'const el = document.activeElement;'
            'if (!el || el === document.body || el === document.documentElement) return {ok:false,code:"FOCUS_LOST"};'
            'const tag = (el.tagName || "").toLowerCase();'
            'const t = tag === "input" ? String(el.type || "text").toLowerCase() : "";'
            'if (t === "password") return {ok:false,code:"PASSWORD_FIELD_DETECTED"};'
            'const ed = tag === "textarea" || el.isContentEditable || (tag === "input" && !["hidden","submit","button","checkbox","radio","file","image","reset"].includes(t));'
            'if (!ed) return {ok:false,code:"FOCUS_LOST"};'
            'return {ok:true};'
            '})())',
            timeout=timeout,
        )
        if not isinstance(info, dict) or not info.get("ok"):
            return str((info or {}).get("code") or "FOCUS_LOST")
        return None
    except Exception:
        return "FOCUS_LOST"


def _take_snapshot(cdp, tab_id, scope="viewport", max_elements=80, max_chars=4000):
    expr = (
        SNAPSHOT_JS_TEMPLATE
        .replace("__SCOPE__", json.dumps(scope))
        .replace("__MAX_ELEMENTS__", str(int(max_elements)))
        .replace("__MAX_CHARS__", str(max(65536, int(max_chars))))
    )
    snap = cdp.eval_json(expr, timeout=6.0)
    if not isinstance(snap, dict):
        snap = {"url": "", "title": "", "elements": [], "visible_text": ""}
    snap["tab_id"] = tab_id
    return snap


def _show_ripple(cdp, x, y, label=""):
    try:
        expr = (
            RIPPLE_JS_TEMPLATE
            .replace("__X__", str(int(x)))
            .replace("__Y__", str(int(y)))
            .replace("__LABEL__", json.dumps(str(label or "")[:36], ensure_ascii=False))
        )
        cdp.call("Runtime.evaluate", {"expression": expr}, timeout=1.5)
    except Exception:
        pass


def _move_cursor_to_target(cdp, x, y, interaction, deadline):
    """Move cursor smoothly according to policy within strict monotonic time budget."""
    vis = interaction["cursor_visibility"]
    motion = interaction["cursor_motion"]
    if vis == "hidden":
        _cursor_eval(cdp, "hide")
        cdp.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y}, timeout=min(1.5, max(0.3, _remaining_budget(deadline, 0.8))))
        return

    meta = _cursor_eval(cdp, "get")
    x0 = int(meta.get("x") if meta.get("has_pos") else max(24, x - 140))
    y0 = int(meta.get("y") if meta.get("has_pos") else max(24, y - 90))
    x11_origin = _compute_safe_x11_origin(meta) if vis == "desktop_preferred" else None

    dist = math.hypot(x - x0, y - y0)
    avail = _remaining_budget(deadline)
    if motion == "instant" or dist < 12 or avail < 0.4:
        _cursor_eval(cdp, "move", x, y, pressed=False)
        cdp.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y}, timeout=1.5)
        if x11_origin:
            _sync_x11_pointer_best_effort(x11_origin, x, y)
        return

    max_glide_s = min(0.34, avail * 0.35)
    steps = max(5, min(14 if motion == "bezier" else 10, int(dist / 65) + 4))
    step_sleep = max(0.014, min(0.028, max_glide_s / steps))

    # Gentle cubic Bezier control points perpendicular to travel vector for natural human arc
    dx, dy = (x - x0), (y - y0)
    if motion == "bezier" and dist > 25:
        nx, ny = -dy / dist, dx / dist
        arc = max(16.0, min(64.0, dist * 0.14))
        if (x0 + y0) % 2 == 1:
            arc = -arc
        cx1 = x0 + dx * 0.32 + nx * arc
        cy1 = y0 + dy * 0.32 + ny * arc
        cx2 = x0 + dx * 0.72 + nx * (arc * 0.55)
        cy2 = y0 + dy * 0.72 + ny * (arc * 0.55)
    else:
        cx1 = x0 + dx * 0.33
        cy1 = y0 + dy * 0.33
        cx2 = x0 + dx * 0.67
        cy2 = y0 + dy * 0.67

    vw = max(320, int(meta.get("vw") or 1920))
    vh = max(240, int(meta.get("vh") or 1080))
    glide_start = time.monotonic()

    for i in range(1, steps + 1):
        if time.monotonic() - glide_start >= max_glide_s and i < steps:
            t = 1.0
        else:
            raw_t = i / float(steps)
            # Ease-out cubic: natural deceleration into target
            t = 1.0 - ((1.0 - raw_t) ** 3)
        u = 1.0 - t
        bx = (u ** 3) * x0 + 3 * (u ** 2) * t * cx1 + 3 * u * (t ** 2) * cx2 + (t ** 3) * x
        by = (u ** 3) * y0 + 3 * (u ** 2) * t * cy1 + 3 * u * (t ** 2) * cy2 + (t ** 3) * y
        mx = max(2, min(vw - 2, int(round(bx))))
        my = max(2, min(vh - 2, int(round(by))))
        _cursor_eval(cdp, "move", mx, my, pressed=False)
        cdp.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": mx, "y": my}, timeout=1.2)
        if x11_origin and (i == steps or i % 3 == 0):
            _sync_x11_pointer_best_effort(x11_origin, mx, my)
        if i < steps:
            if _remaining_budget(deadline) < 0.25:
                break
            time.sleep(step_sleep)

    _cursor_eval(cdp, "move", x, y, pressed=False)
    cdp.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y}, timeout=1.2)
    if x11_origin:
        _sync_x11_pointer_best_effort(x11_origin, x, y)


def _perform_click(cdp, x, y, interaction, label=""):
    vis = interaction["cursor_visibility"]
    if vis != "hidden":
        _cursor_eval(cdp, "move", x, y, pressed=True)
    if interaction["click_feedback"]:
        _show_ripple(cdp, x, y, label=label)
    cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1}, timeout=1.8)
    time.sleep(0.035)
    cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1}, timeout=1.8)
    if vis != "hidden":
        _cursor_eval(cdp, "move", x, y, pressed=False)


def _wait_content_settle(cdp, prev_url="", prev_text_len=0, expected_host="", max_wait=6.0, min_wait=0.6):
    start = time.monotonic()
    time.sleep(min_wait)
    last_sig = None
    stable_ticks = 0
    exp_host_low = (expected_host or "").lower()
    while time.monotonic() - start < max_wait:
        try:
            state = cdp.eval_json(
                'JSON.stringify({rs:document.readyState,u:location.href,h:location.hostname,l:(document.body&&document.body.innerText?document.body.innerText.trim().length:0),n:document.querySelectorAll("a,button,input,textarea").length})',
                timeout=2.0,
            )
            cur_u = str(state.get("u") or "")
            cur_h = str(state.get("h") or "").lower()
            cur_l = int(state.get("l") or 0)
            cur_n = int(state.get("n") or 0)
            rs = str(state.get("rs") or "")
            sig = (rs, cur_u, cur_l, cur_n)

            host_ready = (not exp_host_low) or (exp_host_low in cur_h) or (cur_h in exp_host_low and bool(cur_h))
            not_blank = bool(cur_u) and cur_u not in ("about:blank", "chrome://newtab/")
            elapsed = time.monotonic() - start
            # Give client-rendered SPAs (e.g. financial dashboards) extra time if initial DOM text is still tiny.
            has_dom = (cur_l >= 120) or ((cur_l > 0 or cur_n > 0) and elapsed >= 2.8)
            changed = (cur_u != prev_url) or (abs(cur_l - prev_text_len) > 40)

            if not_blank and host_ready and has_dom and rs in ("interactive", "complete") and (changed or elapsed > 1.5):
                if sig == last_sig:
                    stable_ticks += 1
                    if stable_ticks >= 2:
                        break
                else:
                    stable_ticks = 0
            last_sig = sig
        except Exception:
            pass
        time.sleep(0.28)


def _run_op(req):
    op = req.get("op")
    pages = _list_page_targets(wait_ready_seconds=6.0 if op == "open" else 2.5)
    before_ids = {p.get("id") for p in pages}

    if op == "open":
        url = req["url"]
        disposition = req.get("disposition") or "current"
        timeout_sec = max(2.0, min(float(req.get("timeout_ms") or 12000) / 1000.0, 20.0))
        if disposition == "new_tab":
            new_target = _http_json(f"/json/new?{urllib.request.quote(url, safe=':/?&=%#')}", method="PUT")
            pages = _list_page_targets()
            target = next((p for p in pages if p.get("id") == new_target.get("id")), pages[-1])
        else:
            target = _select_target(pages, req.get("tab_id") or "")
        _activate_target(target)
        tab_id = _tab_id_for_target(target)
        cdp = CdpSocket(target["webSocketDebuggerUrl"])
        try:
            _ensure_window_fills_desktop(cdp, target)
            prev_url = str(target.get("url") or "")
            expected_host = ""
            try:
                expected_host = urllib.request.urlparse(url).hostname or ""
            except Exception:
                expected_host = ""
            nav = cdp.call("Page.navigate", {"url": url}, timeout=min(8.0, timeout_sec))
            err_text = str(nav.get("errorText") or "")
            if err_text:
                return {
                    "ok": False,
                    "status": "failed",
                    "tab_id": tab_id,
                    "error": {"code": "NAVIGATION_FAILED", "detail": err_text[:200], "retryable": True, "recovery": "wait"},
                }
            wait_sec = req.get("wait_seconds")
            if wait_sec is not None:
                _wait_content_settle(cdp, prev_url=prev_url, expected_host=expected_host, max_wait=max(2.0, min(float(wait_sec), 8.0)), min_wait=0.8)
            else:
                _wait_content_settle(cdp, prev_url=prev_url, expected_host=expected_host, max_wait=min(7.5, timeout_sec * 0.65), min_wait=0.8)
            snap = _take_snapshot(cdp, tab_id, scope="viewport", max_elements=80, max_chars=4000)
            gate_code = _detect_sensitive_gate(snap)
            if gate_code:
                return {
                    "ok": False,
                    "status": "blocked",
                    "tab_id": tab_id,
                    "snapshot": snap,
                    "error": {"code": gate_code, "retryable": False, "recovery": "human_takeover"},
                }
            return {
                "ok": True,
                "status": "succeeded",
                "effect": "observed",
                "tab_id": tab_id,
                "snapshot": snap,
            }
        finally:
            cdp.close()

    if op == "snapshot":
        target = _select_target(pages, req.get("tab_id") or "")
        _activate_target(target)
        tab_id = _tab_id_for_target(target)
        cdp = CdpSocket(target["webSocketDebuggerUrl"])
        try:
            snap = _take_snapshot(
                cdp,
                tab_id,
                scope=req.get("scope") or "viewport",
                max_elements=int(req.get("max_elements") or 80),
                max_chars=int(req.get("max_chars") or 4000),
            )
            tabs = [{"tab_id": _tab_id_for_target(p), "title": str(p.get("title") or "")[:80], "url": str(p.get("url") or "")[:180]} for p in pages[:8]]
            gate_code = _detect_sensitive_gate(snap)
            if gate_code:
                return {
                    "ok": False,
                    "status": "blocked",
                    "tab_id": tab_id,
                    "snapshot": snap,
                    "tabs": tabs,
                    "error": {"code": gate_code, "retryable": False, "recovery": "human_takeover"},
                }
            return {
                "ok": True,
                "status": "succeeded",
                "effect": "none",
                "tab_id": tab_id,
                "snapshot": snap,
                "tabs": tabs,
            }
        finally:
            cdp.close()

    if op == "action":
        action = req["action"]
        kind = str(action.get("kind") or "").strip().lower()
        if kind == "switch_tab":
            target_tab_id = action["target_tab_id"]
            match = next((p for p in pages if _tab_id_for_target(p) == target_tab_id), None)
            if not match:
                return {
                    "ok": False,
                    "status": "failed",
                    "error": {"code": "TAB_CLOSED", "retryable": False, "recovery": "switch_tab"},
                }
            _activate_target(match)
            cdp = CdpSocket(match["webSocketDebuggerUrl"])
            try:
                snap = _take_snapshot(cdp, target_tab_id)
                gate_code = _detect_sensitive_gate(snap)
                if gate_code:
                    return {
                        "ok": False,
                        "status": "blocked",
                        "tab_id": target_tab_id,
                        "snapshot": snap,
                        "error": {"code": gate_code, "retryable": False, "recovery": "human_takeover"},
                    }
                return {"ok": True, "status": "succeeded", "effect": "observed", "tab_id": target_tab_id, "snapshot": snap}
            finally:
                cdp.close()

        target = _select_target(pages, req.get("tab_id") or "")
        _activate_target(target)
        tab_id = _tab_id_for_target(target)
        snap_id = req.get("snapshot_id") or ""
        interaction = _normalize_interaction(req.get("interaction"))
        action_timeout_s = max(4.0, min(float(req.get("timeout_ms") or 12000) / 1000.0, 18.0))
        deadline = time.monotonic() + action_timeout_s
        cdp = CdpSocket(target["webSocketDebuggerUrl"])
        try:
            # Fail-closed pre-action gate check before performing clicks, typing, or key presses
            if kind in ("click", "type", "press"):
                pre_gate = _precheck_page_gate(cdp)
                if pre_gate:
                    snap = _take_snapshot(cdp, tab_id, scope="viewport", max_elements=60, max_chars=2400)
                    return {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "snapshot": snap,
                        "error": {"code": pre_gate, "retryable": False, "recovery": "human_takeover"},
                    }

            prev_url = str(target.get("url") or "")
            prev_len = 0
            try:
                prev_len = int(cdp.eval_json('(document.body&&document.body.innerText?document.body.innerText.length:0)', timeout=1.5) or 0)
            except Exception:
                prev_len = 0

            if kind in ("click", "type"):
                resolve_expr = (
                    RESOLVE_REF_JS_TEMPLATE
                    .replace("__SNAP_ID__", json.dumps(snap_id))
                    .replace("__REF_NUM__", str(int(action["ref"])))
                    .replace("__REQUIRE_EDITABLE__", "true" if kind == "type" else "false")
                )
                resolved = cdp.eval_json(resolve_expr, timeout=3.0)
                if not isinstance(resolved, dict) or not resolved.get("ok"):
                    code = (resolved or {}).get("code") if isinstance(resolved, dict) else "ELEMENT_NOT_FOUND"
                    snap = _take_snapshot(cdp, tab_id)
                    return {
                        "ok": False,
                        "status": "failed",
                        "effect": "none",
                        "tab_id": tab_id,
                        "snapshot": snap,
                        "error": {
                            "code": code,
                            "retryable": code in ("STALE_SNAPSHOT", "ELEMENT_NOT_FOUND"),
                            "recovery": "refresh_snapshot",
                        },
                    }
                if kind == "type" and resolved.get("is_password"):
                    return {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": "AUTH_REQUIRED", "retryable": False, "recovery": "human_takeover"},
                    }
                x, y = int(resolved["x"]), int(resolved["y"])

                # Step 1: Glide visible AI cursor toward target + optional pre-action hover pause
                _move_cursor_to_target(cdp, x, y, interaction, deadline)
                pause_ms = interaction["pre_action_pause_ms"]
                if pause_ms > 0 and _remaining_budget(deadline) > (pause_ms / 1000.0) + 0.5:
                    time.sleep(pause_ms / 1000.0)

                # Step 2 (P0): Re-verify page gate + target hit-test right before clicking (prevents clickjacking/modal swap during glide)
                post_glide_gate = _precheck_page_gate(cdp)
                if post_glide_gate:
                    err_resp = {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": post_glide_gate, "retryable": False, "recovery": "human_takeover"},
                    }
                    if kind != "type":
                        err_resp["snapshot"] = _take_snapshot(cdp, tab_id, scope="viewport", max_elements=60, max_chars=2400)
                    return err_resp

                recheck = cdp.eval_json(resolve_expr, timeout=2.0)
                if not isinstance(recheck, dict) or not recheck.get("ok"):
                    code = (recheck or {}).get("code") if isinstance(recheck, dict) else "ELEMENT_NOT_FOUND"
                    err_resp = {
                        "ok": False,
                        "status": "failed",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {
                            "code": code,
                            "retryable": code in ("STALE_SNAPSHOT", "ELEMENT_NOT_FOUND"),
                            "recovery": "refresh_snapshot",
                        },
                    }
                    if kind != "type":
                        err_resp["snapshot"] = _take_snapshot(cdp, tab_id)
                    return err_resp
                if kind == "type" and recheck.get("is_password"):
                    return {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": "AUTH_REQUIRED", "retryable": False, "recovery": "human_takeover"},
                    }
                x, y = int(recheck["x"]), int(recheck["y"])

                if kind == "click":
                    _perform_click(cdp, x, y, interaction, label=f"点击 {str(recheck.get('name') or '')[:18]}")
                    settle_budget = min(3.5, max(0.4, _remaining_budget(deadline, 1.2)))
                    _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=settle_budget, min_wait=min(0.55, settle_budget))
                else:
                    _perform_click(cdp, x, y, interaction, label="输入内容")
                    time.sleep(0.06)

                    # P0: Verify live activeElement is editable & non-password before modifying value
                    focus_err = _verify_live_typing_target(cdp)
                    if focus_err:
                        code = "AUTH_REQUIRED" if focus_err == "PASSWORD_FIELD_DETECTED" else focus_err
                        return {
                            "ok": False,
                            "status": "blocked" if code == "AUTH_REQUIRED" else "failed",
                            "effect": "none",
                            "tab_id": tab_id,
                            "error": {
                                "code": code,
                                "retryable": False,
                                "recovery": "human_takeover" if code == "AUTH_REQUIRED" else "refresh_snapshot",
                            },
                        }

                    partial_write = False
                    if action.get("mode", "replace") == "replace":
                        partial_write = True
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65}, timeout=1.5)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65}, timeout=1.5)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8}, timeout=1.5)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8}, timeout=1.5)

                    text = str(action["text"])
                    cadence = interaction["typing_cadence"]
                    chars = list(text)
                    if cadence == "instant" or len(chars) <= 1 or _remaining_budget(deadline) < 0.7:
                        pieces = [text] if text else []
                        chunk_delay = 0.0
                    elif cadence == "human":
                        max_chunks = min(14, max(2, len(chars)))
                        chunk_size = max(1, (len(chars) + max_chunks - 1) // max_chunks)
                        pieces = ["".join(chars[i:i + chunk_size]) for i in range(0, len(chars), chunk_size)]
                        max_type_s = min(0.62, max(0.12, _remaining_budget(deadline) * 0.35))
                        chunk_delay = min(0.055, max_type_s / max(1, len(pieces)))
                    else:
                        max_chunks = min(10, max(2, len(chars)))
                        chunk_size = max(1, (len(chars) + max_chunks - 1) // max_chunks)
                        pieces = ["".join(chars[i:i + chunk_size]) for i in range(0, len(chars), chunk_size)]
                        max_type_s = min(0.38, max(0.08, _remaining_budget(deadline) * 0.25))
                        chunk_delay = min(0.036, max_type_s / max(1, len(pieces)))

                    for idx_p, piece in enumerate(pieces):
                        if idx_p > 0:
                            if _remaining_budget(deadline) < 0.45:
                                return {
                                    "ok": False,
                                    "status": "failed",
                                    "effect": "partial",
                                    "partial_write": True,
                                    "tab_id": tab_id,
                                    "error": {"code": "ACTION_TIMEOUT", "retryable": False, "recovery": "refresh_snapshot"},
                                }
                            mid_gate = _precheck_page_gate(cdp)
                            if mid_gate:
                                return {
                                    "ok": False,
                                    "status": "blocked",
                                    "effect": "partial",
                                    "partial_write": True,
                                    "tab_id": tab_id,
                                    "error": {"code": mid_gate, "retryable": False, "recovery": "human_takeover"},
                                }
                            mid_focus = _verify_live_typing_target(cdp)
                            if mid_focus:
                                code = "AUTH_REQUIRED" if mid_focus == "PASSWORD_FIELD_DETECTED" else mid_focus
                                return {
                                    "ok": False,
                                    "status": "blocked" if code == "AUTH_REQUIRED" else "failed",
                                    "effect": "partial",
                                    "partial_write": True,
                                    "tab_id": tab_id,
                                    "error": {
                                        "code": code,
                                        "retryable": False,
                                        "recovery": "human_takeover" if code == "AUTH_REQUIRED" else "refresh_snapshot",
                                    },
                                }
                        partial_write = True
                        cdp.call("Input.insertText", {"text": piece}, timeout=min(2.0, max(0.5, _remaining_budget(deadline, 0.8))))
                        if chunk_delay > 0 and idx_p + 1 < len(pieces):
                            time.sleep(chunk_delay)

                    if action.get("submit") == "enter":
                        pre_enter_gate = _precheck_page_gate(cdp)
                        pre_enter_focus = _verify_live_typing_target(cdp)
                        if pre_enter_gate or pre_enter_focus:
                            code = pre_enter_gate or ("AUTH_REQUIRED" if pre_enter_focus == "PASSWORD_FIELD_DETECTED" else pre_enter_focus)
                            return {
                                "ok": False,
                                "status": "blocked" if code in ("CAPTCHA_REQUIRED", "AUTH_REQUIRED") else "failed",
                                "effect": "partial" if partial_write else "none",
                                "partial_write": partial_write,
                                "tab_id": tab_id,
                                "error": {
                                    "code": code,
                                    "retryable": False,
                                    "recovery": "human_takeover" if code in ("CAPTCHA_REQUIRED", "AUTH_REQUIRED") else "refresh_snapshot",
                                },
                            }
                        if cadence != "instant" and _remaining_budget(deadline) > 0.5:
                            time.sleep(0.09)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}, timeout=1.5)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}, timeout=1.5)
                        settle_budget = min(4.0, max(0.5, _remaining_budget(deadline, 1.2)))
                        _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=settle_budget, min_wait=min(0.6, settle_budget))
                    else:
                        if cadence != "instant" and _remaining_budget(deadline) > 0.4:
                            time.sleep(0.18)

            elif kind == "press":
                key = action["key"]
                vk_map = {
                    "Enter": 13, "Escape": 27, "Tab": 9,
                    "ArrowUp": 38, "ArrowDown": 40, "PageUp": 33, "PageDown": 34,
                }
                vk = vk_map.get(key, 0)
                cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": key, "windowsVirtualKeyCode": vk}, timeout=2.0)
                cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": key, "windowsVirtualKeyCode": vk}, timeout=2.0)
                settle_budget = min(3.0, max(0.3, _remaining_budget(deadline, 1.0)))
                _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=settle_budget, min_wait=min(0.35, settle_budget))

            elif kind == "scroll":
                direction = action.get("direction", "down")
                distance = int(action.get("distance", 680))
                sign = 1 if direction == "down" else -1
                sx, sy = 640, 420
                if action.get("ref") is not None:
                    resolve_expr = (
                        RESOLVE_REF_JS_TEMPLATE
                        .replace("__SNAP_ID__", json.dumps(snap_id))
                        .replace("__REF_NUM__", str(int(action["ref"])))
                        .replace("__REQUIRE_EDITABLE__", "false")
                    )
                    res_ref = cdp.eval_json(resolve_expr, timeout=2.5)
                    if isinstance(res_ref, dict) and res_ref.get("ok"):
                        sx, sy = int(res_ref["x"]), int(res_ref["y"])
                if interaction["scroll_motion"] == "instant" or _remaining_budget(deadline) < 0.5:
                    cdp.call(
                        "Input.dispatchMouseEvent",
                        {"type": "mouseWheel", "x": sx, "y": sy, "deltaX": 0, "deltaY": int(distance * sign)},
                        timeout=1.8,
                    )
                else:
                    steps = 6
                    weights = (0.12, 0.22, 0.24, 0.20, 0.14, 0.08)
                    sent = 0
                    for idx_s, w in enumerate(weights):
                        dy_step = int(round(distance * sign * w)) if idx_s < steps - 1 else (distance * sign - sent)
                        sent += dy_step
                        cdp.call(
                            "Input.dispatchMouseEvent",
                            {"type": "mouseWheel", "x": sx, "y": sy, "deltaX": 0, "deltaY": dy_step},
                            timeout=1.5,
                        )
                        if idx_s + 1 < steps and _remaining_budget(deadline) > 0.35:
                            time.sleep(0.045)
                    if _remaining_budget(deadline) > 0.3:
                        time.sleep(0.14)

            elif kind == "extract":
                max_chars = int(action.get("max_chars", 4000))
                snap = _take_snapshot(cdp, tab_id, scope="document", max_elements=60, max_chars=max_chars)
                gate_code = _detect_sensitive_gate(snap)
                if gate_code:
                    return {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "snapshot": snap,
                        "error": {"code": gate_code, "retryable": False, "recovery": "human_takeover"},
                    }
                return {
                    "ok": True,
                    "status": "succeeded",
                    "effect": "none",
                    "tab_id": tab_id,
                    "extracted_text": snap.get("visible_text", ""),
                    "snapshot": snap,
                }

            elif kind == "back":
                hist = cdp.call("Page.getNavigationHistory", timeout=3.0)
                cur_idx = int(hist.get("currentIndex") or 0)
                entries = hist.get("entries") or []
                if cur_idx > 0 and cur_idx - 1 < len(entries):
                    cdp.call("Page.navigateToHistoryEntry", {"entryId": entries[cur_idx - 1]["id"]}, timeout=4.0)
                    _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=3.5, min_wait=0.5)

            elif kind == "wait":
                _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=3.5, min_wait=0.6)

            elif kind == "screenshot":
                pre_gate = _precheck_page_gate(cdp)
                if pre_gate:
                    return {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": pre_gate, "retryable": False, "recovery": "human_takeover"},
                    }
                full_page = bool(action.get("full_page", False))
                fmt = str(action.get("format") or "png").strip().lower()
                if fmt not in ("png", "jpeg", "webp"):
                    fmt = "png"
                quality = max(40, min(int(action.get("quality", 88)), 95))
                out_path = str(action.get("output_path") or "/mnt/user-data/outputs/screenshot.png").strip()
                allowed_prefixes = ("/mnt/user-data/outputs/", "/mnt/user-data/workspace/")
                norm_out = os.path.normpath(out_path)
                if not any(norm_out.startswith(p) for p in allowed_prefixes) or "\x00" in norm_out:
                    return {
                        "ok": False,
                        "status": "failed",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": "INVALID_OUTPUT_PATH", "retryable": False},
                    }
                # Hide transient AI cursor/ripple so the saved deliverable screenshot is clean
                _cursor_eval(cdp, "hide")
                width_px = 1440
                height_px = 900
                cap_params = {"format": fmt, "fromSurface": True}
                if fmt in ("jpeg", "webp"):
                    cap_params["quality"] = quality
                if full_page:
                    # Sweep viewport to trigger lazy-loaded sections/images, wait boundedly for fonts & images, then reset to top
                    try:
                        dims = cdp.eval_json(
                            'JSON.stringify({w:Math.max(document.documentElement.scrollWidth||0,window.innerWidth||1280),'
                            'h:Math.max(document.documentElement.scrollHeight||0,document.body?document.body.scrollHeight:0,window.innerHeight||720),'
                            'vh:window.innerHeight||720})',
                            timeout=2.0,
                        ) or {}
                        total_h = min(16000, max(200, int(dims.get("h") or 900)))
                        vh = max(200, int(dims.get("vh") or 720))
                        if total_h > vh + 120:
                            hops = min(10, max(2, total_h // max(400, vh)))
                            for hi in range(1, hops + 1):
                                y_pos = int((total_h - vh) * (hi / float(hops)))
                                cdp.call("Runtime.evaluate", {"expression": f"window.scrollTo(0,{y_pos})"}, timeout=1.5)
                                time.sleep(0.18)
                            cdp.call("Runtime.evaluate", {"expression": "window.scrollTo(0,0)"}, timeout=1.5)
                        cdp.call(
                            "Runtime.evaluate",
                            {
                                "expression": (
                                    "(async()=>{"
                                    "const wait=(ms)=>new Promise(r=>setTimeout(r,ms));"
                                    "const tasks=[];"
                                    "if(document.fonts&&document.fonts.ready){tasks.push(document.fonts.ready.catch(()=>{}));}"
                                    "for(const img of Array.from(document.querySelectorAll('img')).slice(0,120)){"
                                    "  if(!img.complete&&img.src){"
                                    "    tasks.push(new Promise(r=>{img.addEventListener('load',r,{once:true});img.addEventListener('error',r,{once:true});}));"
                                    "  }"
                                    "}"
                                    "await Promise.race([Promise.all(tasks),wait(1600)]);"
                                    "return true;"
                                    "})()"
                                ),
                                "awaitPromise": True,
                            },
                            timeout=2.5,
                        )
                        time.sleep(0.15)
                    except Exception:
                        pass
                    metrics = cdp.call("Page.getLayoutMetrics", timeout=3.0)
                    css_size = metrics.get("cssContentSize") or metrics.get("contentSize") or {}
                    width_px = max(320, min(2560, int(round(float(css_size.get("width") or 1280)))))
                    height_px = max(200, min(16000, int(round(float(css_size.get("height") or 720)))))
                    cap_params["captureBeyondViewport"] = True
                    cap_params["clip"] = {
                        "x": 0,
                        "y": 0,
                        "width": width_px,
                        "height": height_px,
                        "scale": 1,
                    }
                else:
                    try:
                        vdims = cdp.eval_json(
                            'JSON.stringify({w:window.innerWidth||1280,h:window.innerHeight||720})',
                            timeout=1.5,
                        ) or {}
                        width_px = max(200, int(vdims.get("w") or 1280))
                        height_px = max(200, int(vdims.get("h") or 720))
                    except Exception:
                        pass

                media_status = None
                try:
                    ms = cdp.eval_json(
                        "JSON.stringify((()=>{"
                        "const isVis=(el)=>{const s=getComputedStyle(el);if(s.display==='none'||s.visibility==='hidden'||parseFloat(s.opacity||'1')<=0.02)return false;const r=el.getBoundingClientRect();return r.width>=24&&r.height>=24;};"
                        "let bi=0,uv=0;"
                        "for(const img of document.querySelectorAll('img')){if(isVis(img)&&img.complete&&img.naturalWidth===0)bi++;}"
                        "for(const v of document.querySelectorAll('video')){if(isVis(v)&&(v.error||v.readyState<2||v.videoWidth===0))uv++;}"
                        "return {broken_images:bi,unrendered_videos:uv};"
                        "})())",
                        timeout=1.5,
                    ) or {}
                    bi = int(ms.get("broken_images") or 0)
                    uv = int(ms.get("unrendered_videos") or 0)
                    if bi > 0 or uv > 0:
                        media_status = {"broken_images": bi, "unrendered_videos": uv}
                except Exception:
                    pass

                cap_res = cdp.call("Page.captureScreenshot", cap_params, timeout=12.0)
                raw_b64 = str(cap_res.get("data") or "")
                if not raw_b64:
                    return {
                        "ok": False,
                        "status": "failed",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": "SCREENSHOT_EMPTY", "retryable": True},
                    }
                img_bytes = base64.b64decode(raw_b64)
                if len(img_bytes) > 14 * 1024 * 1024:
                    return {
                        "ok": False,
                        "status": "failed",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": "SCREENSHOT_TOO_LARGE", "retryable": False},
                    }
                parent_dir = os.path.dirname(norm_out)
                os.makedirs(parent_dir, exist_ok=True)
                real_parent = os.path.realpath(parent_dir)
                allowed_real_roots = (os.path.realpath("/mnt/user-data/outputs"), os.path.realpath("/mnt/user-data/workspace"))
                if not any(real_parent == r or real_parent.startswith(r + os.sep) for r in allowed_real_roots):
                    return {
                        "ok": False,
                        "status": "failed",
                        "effect": "none",
                        "tab_id": tab_id,
                        "error": {"code": "INVALID_OUTPUT_PATH", "retryable": False},
                    }
                tmp_out = f"{norm_out}.tmp.{os.getpid()}"
                with open(tmp_out, "wb") as fh:
                    fh.write(img_bytes)
                os.replace(tmp_out, norm_out)
                sha256_hex = hashlib.sha256(img_bytes).hexdigest()
                snap = _take_snapshot(cdp, tab_id, scope="viewport", max_elements=40, max_chars=2000)
                shot_info = {
                    "path": norm_out,
                    "format": fmt,
                    "full_page": full_page,
                    "width": width_px,
                    "height": height_px,
                    "byte_length": len(img_bytes),
                    "sha256": sha256_hex,
                }
                if media_status is not None:
                    shot_info["media_status"] = media_status
                return {
                    "ok": True,
                    "status": "succeeded",
                    "effect": "observed",
                    "tab_id": tab_id,
                    "screenshot": shot_info,
                    "snapshot": snap,
                }

            # Detect newly opened tabs (e.g. target="_blank" links on Baidu search results!)
            after_pages = _list_page_targets()
            new_pages = [p for p in after_pages if p.get("id") not in before_ids]
            opened_tabs = [
                {"tab_id": _tab_id_for_target(p), "title": str(p.get("title") or "")[:80], "url": str(p.get("url") or "")[:180]}
                for p in new_pages
            ]
            active_cdp = cdp
            active_tab_id = tab_id
            opened_cdp = None
            if len(new_pages) == 1 and kind == "click":
                # Auto-focus single popup tab opened by user's click (e.g. Baidu result link)
                _activate_target(new_pages[0])
                active_tab_id = _tab_id_for_target(new_pages[0])
                opened_cdp = CdpSocket(new_pages[0]["webSocketDebuggerUrl"])
                active_cdp = opened_cdp
                _wait_content_settle(active_cdp, prev_url="", prev_text_len=0, max_wait=3.5, min_wait=0.6)
            try:
                snap = _take_snapshot(active_cdp, active_tab_id, scope="viewport", max_elements=80, max_chars=4000)
            finally:
                if opened_cdp is not None:
                    opened_cdp.close()

            # P0-3: Redact typed input from post-type page snapshot visible_text so contenteditable/echoed text never leaks
            if kind == "type":
                typed_val = str(action.get("text") or "").strip()
                if len(typed_val) >= 3 and isinstance(snap, dict) and isinstance(snap.get("visible_text"), str):
                    snap["visible_text"] = snap["visible_text"].replace(typed_val, "[REDACTED_INPUT]")

            gate_code = _detect_sensitive_gate(snap)
            if gate_code:
                return {
                    "ok": False,
                    "status": "blocked",
                    "effect": "observed",
                    "tab_id": active_tab_id,
                    "snapshot": snap,
                    "opened_tabs": opened_tabs,
                    "error": {"code": gate_code, "retryable": False, "recovery": "human_takeover"},
                }
            return {
                "ok": True,
                "status": "succeeded",
                "effect": "observed",
                "tab_id": active_tab_id,
                "snapshot": snap,
                "opened_tabs": opened_tabs,
            }
        finally:
            cdp.close()

    return {"ok": False, "status": "failed", "error": {"code": "UNKNOWN_OP", "retryable": False, "recovery": "stop"}}


def _encode_result(out):
    # Leave room for the stdout newline and transport metadata.
    limit = 248 * 1024
    snap = out.get("snapshot") or {}
    if "extracted_text" in out and out["extracted_text"] == snap.get("visible_text"):
        out.pop("extracted_text")
        out["extract_from_snapshot"] = True

    def encode():
        return json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "replace")

    raw = encode()
    if len(raw) > limit and snap:
        snap["truncated"] = True
        text = snap.pop("visible_text", "")
        while snap.get("elements") and len(encode()) > limit - 1024:
            snap["elements"].pop()
        budget = max(0, limit - len(encode()) - 32)
        quoted = json.dumps(text, ensure_ascii=False)[1:-1].encode("utf-8", "replace")
        prefix = quoted[:budget].decode("utf-8", "ignore")
        for end in range(len(prefix), max(-1, len(prefix) - 7), -1):
            try:
                snap["visible_text"] = json.loads('"' + prefix[:end] + '"')
                break
            except ValueError:
                continue
        raw = encode()
    if len(raw) > limit:
        return json.dumps({"ok": False, "snapshot": {"truncated": True}, "error": {"code": "RESULT_TOO_LARGE"}})
    return raw.decode("utf-8")


def main():
    req = json.loads(base64.b64decode(os.environ["VRN_BROWSER_REQ_B64"]).decode("utf-8"))
    try:
        out = _run_op(req)
    except Exception as exc:
        err_str = str(exc)
        is_tab_closed = err_str == "TAB_CLOSED"
        out = {
            "ok": False,
            "status": "failed",
            "effect": "none" if is_tab_closed else "unknown",
            "error": {
                "code": "TAB_CLOSED" if is_tab_closed else "CDP_EXECUTION_ERROR",
                "detail": err_str[:240],
                "retryable": not is_tab_closed,
                "recovery": "switch_tab" if is_tab_closed else "refresh_snapshot",
            },
        }
    print(_encode_result(out))


if __name__ == "__main__":
    main()
'''


_COMPRESSED_DRIVER_B64 = base64.b64encode(
    zlib.compress(_CONTAINER_CDP_DRIVER.encode('utf-8'), level=9)
).decode('ascii')


def build_container_browser_command(req_payload: Dict[str, Any]) -> str:
    """Build a bounded shell command (<32 KiB) running the managed CDP driver in `full`."""
    req_b64 = base64.b64encode(json.dumps(req_payload, ensure_ascii=False).encode('utf-8')).decode('ascii')
    return (
        f"VRN_BROWSER_REQ_B64='{req_b64}' "
        f"python3 -c \"import base64,zlib;exec(zlib.decompress(base64.b64decode('{_COMPRESSED_DRIVER_B64}')).decode('utf-8'))\""
    )


def parse_driver_stdout(stdout_raw: str) -> Optional[Dict[str, Any]]:
    if not stdout_raw:
        return None
    for line in reversed(stdout_raw.strip().split('\n')):
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                if parsed.pop('extract_from_snapshot', False):
                    parsed['extracted_text'] = parsed['snapshot']['visible_text']
                return parsed
        except Exception:
            continue
    return None
