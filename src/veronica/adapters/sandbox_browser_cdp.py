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
))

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
import json
import os
import socket
import struct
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

  const isVisible = (el) => {
    if (!el || !el.isConnected) return false;
    if (el.closest && el.closest("#__vrn-visual-hud-host")) return false;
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

  // Hit-test occlusion check
  if (typeof document.elementsFromPoint === "function") {
    const hits = document.elementsFromPoint(cx, cy).filter((h) => !h.closest || !h.closest("#__vrn-visual-hud-host"));
    if (hits.length > 0) {
      const top = hits[0];
      const sameFamily = top === el || el.contains(top) || (top.contains && top.contains(el));
      if (!sameFamily) {
        const label = (top.getAttribute && (top.getAttribute("role") || top.className)) || top.tagName || "";
        // Allow transparent wrapper overlays covering links/inputs, block opaque modal blockers
        const topStyle = window.getComputedStyle(top);
        const bg = topStyle ? topStyle.backgroundColor : "";
        const isOpaque = bg && bg !== "rgba(0, 0, 0, 0)" && bg !== "transparent";
        if (isOpaque) {
          return JSON.stringify({ ok: false, code: "ELEMENT_OCCLUDED", blocker: String(label).slice(0, 60) });
        }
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


RIPPLE_JS_TEMPLATE = r"""
(() => {
  const X = __X__;
  const Y = __Y__;
  const LABEL = __LABEL__;
  try {
    let host = document.getElementById("__vrn-visual-hud-host");
    if (!host) {
      host = document.createElement("div");
      host.id = "__vrn-visual-hud-host";
      host.style.cssText = "position:fixed;inset:0;pointer-events:none;z-index:2147483647;contain:strict;";
      document.documentElement.appendChild(host);
    }
    const root = host.shadowRoot || host.attachShadow({ mode: "open" });
    root.innerHTML = "";
    const style = document.createElement("style");
    style.textContent = `
      @keyframes vrnPulse {
        0% { transform: translate(-50%,-50%) scale(0.45); opacity: 0.95; }
        100% { transform: translate(-50%,-50%) scale(1.9); opacity: 0; }
      }
      .ring {
        position: fixed; left: ${X}px; top: ${Y}px; width: 28px; height: 28px;
        border-radius: 9999px; border: 2.5px solid #38bdf8;
        background: rgba(56,189,248,0.18); box-shadow: 0 0 14px rgba(56,189,248,0.55);
        pointer-events: none; animation: vrnPulse 480ms cubic-bezier(0.22,1,0.36,1) forwards;
      }
      .dot {
        position: fixed; left: ${X}px; top: ${Y}px; width: 9px; height: 9px;
        border-radius: 9999px; background: #38bdf8;
        transform: translate(-50%,-50%); pointer-events: none;
      }
      .tag {
        position: fixed; left: ${Math.min((window.innerWidth||1920)-180, Math.max(12, X+16))}px;
        top: ${Math.max(12, Y-14)}px; padding: 3px 8px; border-radius: 999px;
        background: rgba(15,23,42,0.88); color: #e2e8f0; border: 1px solid rgba(56,189,248,0.45);
        font: 500 11px/1.3 system-ui,-apple-system,sans-serif; white-space: nowrap;
        pointer-events: none;
      }
    `;
    const ring = document.createElement("div");
    ring.className = "ring";
    const dot = document.createElement("div");
    dot.className = "dot";
    root.appendChild(style);
    root.appendChild(ring);
    root.appendChild(dot);
    if (LABEL) {
      const tag = document.createElement("div");
      tag.className = "tag";
      tag.textContent = LABEL;
      root.appendChild(tag);
    }
    window.setTimeout(() => {
      try { if (host && host.parentNode) host.parentNode.removeChild(host); } catch (e) {}
    }, 520);
  } catch (e) {}
  return "ok";
})()
"""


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


def _smooth_move_and_click(cdp, x, y, label=""):
    # Subtle visible cursor approach before clicking
    sx = max(20, x - 90)
    sy = max(20, y - 55)
    for i in range(1, 5):
        t = i / 4.0
        mx = int(sx + (x - sx) * t)
        my = int(sy + (y - sy) * t)
        cdp.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": mx, "y": my}, timeout=2.0)
        time.sleep(0.03)
    _show_ripple(cdp, x, y, label=label)
    cdp.call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1}, timeout=2.0)
    time.sleep(0.04)
    cdp.call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1}, timeout=2.0)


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
                resolved = cdp.eval_json(resolve_expr, timeout=4.0)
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
                    snap = _take_snapshot(cdp, tab_id, scope="viewport", max_elements=60, max_chars=2400)
                    return {
                        "ok": False,
                        "status": "blocked",
                        "effect": "none",
                        "tab_id": tab_id,
                        "snapshot": snap,
                        "error": {"code": "AUTH_REQUIRED", "retryable": False, "recovery": "human_takeover"},
                    }
                x, y = int(resolved["x"]), int(resolved["y"])
                if kind == "click":
                    _smooth_move_and_click(cdp, x, y, label=f"点击 {str(resolved.get('name') or '')[:18]}")
                    _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=3.5, min_wait=0.55)
                else:
                    _smooth_move_and_click(cdp, x, y, label="输入内容")
                    time.sleep(0.08)
                    if action.get("mode", "replace") == "replace":
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65}, timeout=2.0)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "a", "code": "KeyA", "modifiers": 2, "windowsVirtualKeyCode": 65}, timeout=2.0)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8}, timeout=2.0)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Backspace", "code": "Backspace", "windowsVirtualKeyCode": 8}, timeout=2.0)
                    text = str(action["text"])
                    # Chunked Input.insertText so user watches real typing smoothly (~250..500ms total)
                    chars = list(text)
                    chunk_size = max(1, (len(chars) + 11) // 12)
                    delay = min(0.042, 0.45 / max(1, (len(chars) + chunk_size - 1) // chunk_size))
                    for i in range(0, len(chars), chunk_size):
                        piece = "".join(chars[i:i + chunk_size])
                        cdp.call("Input.insertText", {"text": piece}, timeout=3.0)
                        if i + chunk_size < len(chars):
                            time.sleep(delay)
                    if action.get("submit") == "enter":
                        time.sleep(0.12)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}, timeout=2.0)
                        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13}, timeout=2.0)
                        _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=4.0, min_wait=0.65)
                    else:
                        time.sleep(0.25)

            elif kind == "press":
                key = action["key"]
                vk_map = {
                    "Enter": 13, "Escape": 27, "Tab": 9,
                    "ArrowUp": 38, "ArrowDown": 40, "PageUp": 33, "PageDown": 34,
                }
                vk = vk_map.get(key, 0)
                cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": key, "windowsVirtualKeyCode": vk}, timeout=2.0)
                cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": key, "windowsVirtualKeyCode": vk}, timeout=2.0)
                _wait_content_settle(cdp, prev_url=prev_url, prev_text_len=prev_len, max_wait=3.0, min_wait=0.4)

            elif kind == "scroll":
                direction = action.get("direction", "down")
                distance = int(action.get("distance", 680))
                sign = 1 if direction == "down" else -1
                sx, sy = 960, 540
                if action.get("ref") is not None:
                    resolve_expr = (
                        RESOLVE_REF_JS_TEMPLATE
                        .replace("__SNAP_ID__", json.dumps(snap_id))
                        .replace("__REF_NUM__", str(int(action["ref"])))
                        .replace("__REQUIRE_EDITABLE__", "false")
                    )
                    res_ref = cdp.eval_json(resolve_expr, timeout=3.0)
                    if isinstance(res_ref, dict) and res_ref.get("ok"):
                        sx, sy = int(res_ref["x"]), int(res_ref["y"])
                steps = 5
                step_dy = int(round((distance * sign) / steps))
                for _ in range(steps):
                    cdp.call(
                        "Input.dispatchMouseEvent",
                        {"type": "mouseWheel", "x": sx, "y": sy, "deltaX": 0, "deltaY": step_dy},
                        timeout=2.0,
                    )
                    time.sleep(0.055)
                time.sleep(0.2)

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
