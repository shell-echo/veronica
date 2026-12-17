"""Zero-CDN built-in Governed Operator & Agent Workbench UI (CT718).

Pure Python standard library static HTML/CSS/JS shell served at `GET /ui` over
both the stdlib HTTP runtime (`tenant_runtime.py`) and the ASGI 3.0 adapter
(`adapters/http_boundary.py`).

Security & Honesty Invariants:
  - Zero external CDN links (`http://` / `https://` script/style/font/image refs forbidden).
  - Strict CSP (`default-src 'none'`), `X-Content-Type-Options: nosniff`,
    `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
  - Zero persistent client storage (no `localStorage`, `sessionStorage`, or cookies).
  - Zero `innerHTML` interpolation of API data (all dynamic fields rendered via `textContent`).
  - Zero PII embedded in static shell; all tenant data requires normal `/v1/tenants/...` auth.
  - Honest r36 maturity banner rendered live from `/health` (never claims formal Gate pass).
"""

from __future__ import annotations

import base64
import hashlib
import re
from typing import Tuple


WORKBENCH_CONTENT_TYPE = 'text/html; charset=utf-8'

_WORKBENCH_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Veronica Governed Agent &amp; Operator Workbench</title>
  <style>
    :root {
      --bg: #0b1120;
      --panel: #111827;
      --panel-2: #1e293b;
      --border: #263449;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #10b981;
      --accent-2: #38bdf8;
      --warn: #f59e0b;
      --danger: #ef4444;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--sans);
      background: radial-gradient(circle at top right, #132238 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.45;
      min-height: 100vh;
    }
    header {
      padding: 16px 24px;
      border-bottom: 1px solid var(--border);
      background: rgba(15, 23, 42, 0.92);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand-dot {
      width: 12px; height: 12px; border-radius: 50%;
      background: var(--accent); box-shadow: 0 0 12px var(--accent);
    }
    h1 { margin: 0; font-size: 18px; letter-spacing: 0.2px; }
    .subtitle { font-size: 12px; color: var(--muted); }
    .status-pills { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .pill {
      font-family: var(--mono); font-size: 11px; padding: 4px 10px;
      border-radius: 999px; border: 1px solid var(--border); background: var(--panel-2);
      color: var(--text);
    }
    .pill.ok { border-color: rgba(16, 185, 129, 0.5); color: #6ee7b7; background: rgba(16, 185, 129, 0.12); }
    .pill.warn { border-color: rgba(245, 158, 11, 0.5); color: #fcd34d; background: rgba(245, 158, 11, 0.12); }
    .pill.err { border-color: rgba(239, 68, 68, 0.5); color: #fca5a5; background: rgba(239, 68, 68, 0.12); }
    .maturity-banner {
      padding: 8px 24px;
      background: rgba(245, 158, 11, 0.09);
      border-bottom: 1px solid rgba(245, 158, 11, 0.25);
      font-size: 12px; color: #fde68a;
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
    }
    .context-bar {
      padding: 12px 24px;
      background: rgba(17, 24, 39, 0.85);
      border-bottom: 1px solid var(--border);
      display: flex; flex-wrap: wrap; gap: 10px; align-items: end;
    }
    .field { display: flex; flex-direction: column; gap: 4px; }
    label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.4px; }
    input, select, textarea {
      background: #0f172a; border: 1px solid var(--border); border-radius: 6px;
      color: var(--text); padding: 7px 10px; font-size: 13px; font-family: var(--sans);
    }
    input.mono, textarea.mono { font-family: var(--mono); font-size: 12px; }
    button {
      background: var(--panel-2); color: var(--text); border: 1px solid var(--border);
      border-radius: 6px; padding: 7px 12px; font-size: 12px; font-weight: 600;
      cursor: pointer;
    }
    button:hover { border-color: var(--accent-2); }
    button.primary { background: #059669; border-color: #10b981; color: #ecfdf5; }
    button.primary:hover { background: #10b981; }
    button.danger { background: rgba(239, 68, 68, 0.15); border-color: rgba(239, 68, 68, 0.5); color: #fecaca; }
    button.danger:hover { background: rgba(239, 68, 68, 0.3); }
    button.small { padding: 4px 8px; font-size: 11px; }
    main {
      max-width: 1440px; margin: 0 auto; padding: 18px 24px 36px;
      display: grid; grid-template-columns: repeat(12, 1fr); gap: 16px;
    }
    .card {
      background: rgba(17, 24, 39, 0.9);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      display: flex; flex-direction: column; gap: 12px;
    }
    .span-4 { grid-column: span 4; }
    .span-5 { grid-column: span 5; }
    .span-6 { grid-column: span 6; }
    .span-7 { grid-column: span 7; }
    .span-8 { grid-column: span 8; }
    .span-12 { grid-column: span 12; }
    @media (max-width: 1040px) {
      .span-4, .span-5, .span-6, .span-7, .span-8 { grid-column: span 12; }
    }
    .card-head {
      display: flex; justify-content: space-between; align-items: center; gap: 8px;
      border-bottom: 1px solid var(--border); padding-bottom: 8px;
    }
    .card-head h2 { margin: 0; font-size: 14px; font-weight: 700; }
    .list { display: flex; flex-direction: column; gap: 8px; max-height: 290px; overflow-y: auto; }
    .row {
      background: #0f172a; border: 1px solid var(--border); border-radius: 8px;
      padding: 8px 10px; display: flex; flex-direction: column; gap: 6px;
    }
    .row.active-sel { border-color: var(--accent-2); background: rgba(56, 189, 248, 0.08); }
    .row-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
    .row-title { font-family: var(--mono); font-size: 12px; font-weight: 700; }
    .row-meta { font-family: var(--mono); font-size: 11px; color: var(--muted); word-break: break-all; }
    .actions { display: flex; gap: 6px; flex-wrap: wrap; }
    .bar-bg { height: 6px; background: #1e293b; border-radius: 999px; overflow: hidden; }
    .bar-fill { height: 100%; background: var(--accent); transition: width 0.2s ease; }
    .bar-fill.high { background: var(--warn); }
    .bar-fill.full { background: var(--danger); }
    .inline-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; align-items: end; }
    .chat-box {
      background: #090e1a; border: 1px solid var(--border); border-radius: 8px;
      padding: 10px; min-height: 220px; max-height: 360px; overflow-y: auto;
      display: flex; flex-direction: column; gap: 8px;
    }
    .msg {
      padding: 8px 10px; border-radius: 8px; border: 1px solid var(--border);
      font-size: 13px; white-space: pre-wrap; word-break: break-word;
    }
    .msg.user { background: rgba(56, 189, 248, 0.1); border-color: rgba(56, 189, 248, 0.35); }
    .msg.assistant { background: rgba(16, 185, 129, 0.09); border-color: rgba(16, 185, 129, 0.35); }
    .msg.tool { background: rgba(245, 158, 11, 0.08); border-color: rgba(245, 158, 11, 0.3); font-family: var(--mono); font-size: 11px; }
    .msg-role { font-family: var(--mono); font-size: 10px; text-transform: uppercase; color: var(--muted); margin-bottom: 4px; }
    .tool-checks { display: flex; flex-wrap: wrap; gap: 12px; font-size: 12px; }
    .tool-checks label { text-transform: none; color: var(--text); display: flex; align-items: center; gap: 5px; cursor: pointer; }
    pre.out {
      margin: 0; background: #090e1a; border: 1px solid var(--border); border-radius: 8px;
      padding: 10px; font-family: var(--mono); font-size: 11px; color: #cbd5e1;
      max-height: 220px; overflow: auto; white-space: pre-wrap; word-break: break-all;
    }
    #toast {
      position: fixed; bottom: 16px; right: 16px; max-width: 440px;
      padding: 10px 14px; border-radius: 8px; font-size: 12px; font-family: var(--mono);
      background: #1e293b; border: 1px solid var(--accent-2); color: var(--text);
      display: none; z-index: 99; box-shadow: 0 8px 24px rgba(0,0,0,0.45);
    }
    #toast.err { border-color: var(--danger); color: #fecaca; }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="brand-dot" id="healthDot"></div>
      <div>
        <h1>Veronica Governed Agent &amp; Operator Workbench</h1>
        <div class="subtitle">Zero-CDN · Strict CSP · In-Memory Auth Only · BP03/B08/BP03R2 Live Control Plane</div>
      </div>
    </div>
    <div class="status-pills">
      <span class="pill" id="healthPill">health: checking...</span>
      <span class="pill" id="readyPill">ready: checking...</span>
      <span class="pill" id="rbacPill">rbac: --</span>
    </div>
  </header>

  <div class="maturity-banner" id="maturityBanner">
    <span><strong>Honest Maturity Disclosure (r36 Prototype):</strong> loading live maturity flags from /health...</span>
    <span class="pill warn" id="gateFlagPill">formal_contract_gate_passed: false</span>
  </div>

  <section class="context-bar" aria-label="Caller Context">
    <div class="field">
      <label for="tenantInput">Tenant ID</label>
      <input id="tenantInput" class="mono" value="tenant-demo" autocomplete="off" />
    </div>
    <div class="field">
      <label for="principalInput">Principal ID</label>
      <input id="principalInput" class="mono" value="principal-demo" autocomplete="off" />
    </div>
    <div class="field" style="min-width: 240px;">
      <label for="hmacInput">Optional HMAC Secret (RAM Only, Never Stored)</label>
      <input id="hmacInput" class="mono" type="password" placeholder="leave empty if HMAC disabled" autocomplete="off" />
    </div>
    <button class="primary" id="refreshAllBtn" type="button">Connect / Refresh All</button>
    <button id="openApiBtn" type="button">Inspect /openapi.json</button>
  </section>

  <main>
    <!-- Panel 1: RBAC & B08 Governed Modules -->
    <section class="card span-5" aria-label="B08 Governed Modules and RBAC">
      <div class="card-head">
        <h2>B08 Governed Modules &amp; Caller RBAC</h2>
        <button class="small" id="refreshModulesBtn" type="button">Refresh</button>
      </div>
      <div class="row-meta" id="rbacPermsBox">Permissions: --</div>
      <div class="list" id="modulesList"></div>
    </section>

    <!-- Panel 2: BP03 Grants & Live Remaining Budget -->
    <section class="card span-7" aria-label="BP03 Agent Grants">
      <div class="card-head">
        <h2>BP03 Grants &amp; Live Remaining Budget</h2>
        <button class="small" id="refreshGrantsBtn" type="button">Refresh</button>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="grantIdInput">Grant ID</label>
          <input id="grantIdInput" class="mono" value="grant-ui-1" />
        </div>
        <div class="field">
          <label for="grantModelsInput">Allowed Models (CSV)</label>
          <input id="grantModelsInput" class="mono" value="gpt-4o-mini,deepseek-chat" />
        </div>
        <div class="field">
          <label for="grantBudgetInput">Budget Tokens</label>
          <input id="grantBudgetInput" class="mono" type="number" value="2000" min="1" />
        </div>
        <div class="field">
          <label for="grantMaxCallInput">Max / Call</label>
          <input id="grantMaxCallInput" class="mono" type="number" value="512" min="1" />
        </div>
        <button class="primary" id="issueGrantBtn" type="button">Issue Grant</button>
      </div>
      <div class="list" id="grantsList"></div>
    </section>

    <!-- Panel 3: Persistent Multi-Turn Sessions & BP03R2 Erasure -->
    <section class="card span-4" aria-label="Persistent Agent Sessions">
      <div class="card-head">
        <h2>BP01 Sessions &amp; BP03R2 Erase</h2>
        <button class="small" id="refreshSessionsBtn" type="button">Refresh</button>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="sessionIdInput">Session ID</label>
          <input id="sessionIdInput" class="mono" value="sess-ui-1" />
        </div>
        <div class="field">
          <label for="sessionGrantInput">Bound Grant ID</label>
          <input id="sessionGrantInput" class="mono" value="grant-ui-1" />
        </div>
      </div>
      <div class="field">
        <label for="sessionSysPromptInput">System Prompt (Optional)</label>
        <input id="sessionSysPromptInput" value="You are a governed Veronica assistant." />
      </div>
      <div class="actions">
        <button class="primary" id="createSessionBtn" type="button">Create Session</button>
        <button class="danger" id="eraseSessionBtn" type="button">BP03R2 Erase Selected</button>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="branchSelect">Tree Branch Node</label>
          <select id="branchSelect" class="mono"></select>
        </div>
        <button class="small" id="switchBranchBtn" type="button">Switch Branch</button>
      </div>
      <div class="list" id="sessionsList"></div>
    </section>

    <!-- Panel 4: Multi-Turn Governed Agent Chat & B08 Tool Calling -->
    <section class="card span-8" aria-label="Governed Agent Turn Workbench">
      <div class="card-head">
        <h2 id="activeSessionHeading">Active Session: (none selected)</h2>
        <span class="pill" id="activeSessionStatePill">state: --</span>
      </div>
      <div class="chat-box" id="chatStream"></div>
      <div class="tool-checks" aria-label="Governed B08 Tools">
        <label><input type="checkbox" class="toolChk" value="echo_governed_module" checked /> echo_governed_module</label>
        <label><input type="checkbox" class="toolChk" value="workspace_search_module" checked /> workspace_search_module</label>
        <label><input type="checkbox" class="toolChk" value="json_policy_eval_module" checked /> json_policy_eval_module</label>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="turnModelInput">Model</label>
          <input id="turnModelInput" class="mono" value="gpt-4o-mini" />
        </div>
        <div class="field">
          <label for="turnWorkOrderInput">Work Order ID</label>
          <input id="turnWorkOrderInput" class="mono" value="wo-ui-1" />
        </div>
        <div class="field">
          <label for="turnMaxTokensInput">Max Tokens</label>
          <input id="turnMaxTokensInput" class="mono" type="number" value="256" min="1" />
        </div>
      </div>
      <div class="field">
        <label for="turnMessageInput">Prompt Message</label>
        <textarea id="turnMessageInput" rows="2" placeholder="Ask the governed agent to inspect workspace or verify JSON policy..."></textarea>
      </div>
      <div class="actions">
        <button class="primary" id="sendTurnBtn" type="button">Send Governed Turn</button>
        <button class="danger" id="stopTurnBtn" type="button" disabled>Stop Stream</button>
        <label style="display:flex;align-items:center;gap:5px;text-transform:none;color:var(--text);">
          <input type="checkbox" id="streamTurnChk" checked /> Stream SSE
        </label>
        <span class="row-meta" id="lastTurnMeta"></span>
      </div>
    </section>

    <!-- Panel 5: Tamper-Evident Audit Snapshots & Offline Witness Commands -->
    <section class="card span-12" aria-label="Tamper-Evident Audit Snapshots">
      <div class="card-head">
        <h2>Tamper-Evident Audit Snapshots &amp; Offline Go/Python Witness</h2>
        <div class="actions">
          <button class="primary small" id="exportAgentAuditBtn" type="button">Export Agent Audit</button>
          <button class="small" id="exportModuleAuditBtn" type="button">Export Module Audit</button>
          <button class="small" id="downloadAuditBtn" type="button" disabled>Download JSON</button>
        </div>
      </div>
      <div class="row-meta" id="auditDigestLine">Snapshot digest: (not exported yet)</div>
      <div class="row-meta" id="witnessCmdLine">Offline Go Witness: cd tools/witness_go &amp;&amp; go run . verify-agent-audit /path/to/agent_audit.json</div>
      <pre class="out" id="auditOutput">Click "Export Agent Audit" or "Export Module Audit" to fetch a tamper-evident snapshot.</pre>
    </section>

    <!-- Panel 6: External Ecosystem Connect (OpenAI SDK & MCP, zero plaintext secrets) -->
    <section class="card span-12" aria-label="External Ecosystem Connect">
      <div class="card-head">
        <h2>Connect External Clients (OpenAI SDK &amp; MCP JSON-RPC 2.0)</h2>
        <div class="actions">
          <button class="small" id="probeOpenAiBtn" type="button">Probe OpenAI /v1/models</button>
          <button class="small" id="probeMcpBtn" type="button">Probe MCP tools/list</button>
        </div>
      </div>
      <div class="row-meta">Read-only snippets derived from current origin &amp; caller IDs (no HMAC/Ed25519 secrets are ever rendered or stored).</div>
      <div class="inline-form">
        <div class="field">
          <label>OpenAI-Compatible Gateway Snippet (Python SDK)</label>
          <pre class="out" id="openAiConnectSnippet"></pre>
        </div>
        <div class="field">
          <label>MCP Client Config (stdio + HTTP JSON-RPC 2.0)</label>
          <pre class="out" id="mcpConnectSnippet"></pre>
        </div>
      </div>
      <pre class="out" id="ecoProbeOutput">Click "Probe OpenAI /v1/models" or "Probe MCP tools/list" to test live ecosystem gateway endpoints.</pre>
    </section>
  </main>

  <div id="toast" role="status" aria-live="polite"></div>

  <script>
    (function () {
      'use strict';

      var state = {
        activeSessionId: '',
        activeSessionVersion: null,
        activeRunId: '',
        activeAbortController: null,
        lastAuditJson: null,
        lastAuditFilename: 'veronica_audit.json',
        turnSeq: 1
      };

      var TOOL_SCHEMAS = {
        echo_governed_module: {
          name: 'echo_governed_module',
          description: 'Governed B08 echo verification module.',
          parameters: { type: 'object', properties: { message: { type: 'string' } }, required: ['message'] }
        },
        workspace_search_module: {
          name: 'workspace_search_module',
          description: 'Sandboxed read-only workspace list/read/search module inside VERONICA_WORKSPACE_SEARCH_ROOT.',
          parameters: {
            type: 'object',
            properties: {
              action: { type: 'string', enum: ['list', 'read', 'search'] },
              path: { type: 'string' },
              query: { type: 'string' }
            },
            required: ['action']
          }
        },
        json_policy_eval_module: {
          name: 'json_policy_eval_module',
          description: 'Deterministic strict-JSON digest, required-key check, and structural key diff module.',
          parameters: {
            type: 'object',
            properties: {
              action: { type: 'string', enum: ['digest', 'check_required_keys', 'diff_keys'] },
              document: { type: 'object' },
              required_keys: { type: 'array', items: { type: 'string' } },
              forbidden_keys: { type: 'array', items: { type: 'string' } },
              left: { type: 'object' },
              right: { type: 'object' }
            },
            required: ['action']
          }
        }
      };

      function $(id) { return document.getElementById(id); }

      function toast(msg, isErr) {
        var el = $('toast');
        el.textContent = String(msg);
        el.className = isErr ? 'err' : '';
        el.style.display = 'block';
        clearTimeout(el._t);
        el._t = setTimeout(function () { el.style.display = 'none'; }, 4500);
      }

      function hexOf(buf) {
        var bytes = new Uint8Array(buf);
        var out = '';
        for (var i = 0; i < bytes.length; i++) {
          out += bytes[i].toString(16).padStart(2, '0');
        }
        return out;
      }

      function randomNonceHex() {
        var arr = new Uint8Array(16);
        window.crypto.getRandomValues(arr);
        return hexOf(arr.buffer);
      }

      function parsePositiveInt(raw, label) {
        var s = String(raw || '').trim();
        if (!/^[1-9][0-9]*$/.test(s)) {
          throw new Error(label + ' must be a positive integer');
        }
        return parseInt(s, 10);
      }

      async function buildSignedHeaders(method, path, bodyBytes, tenantId, principalId, includeCaller, sigVersion) {
        var headers = {};
        if (!includeCaller) {
          return headers;
        }
        headers['X-Veronica-Tenant-Id'] = tenantId;
        headers['X-Veronica-Principal-Id'] = principalId;
        var secret = $('hmacInput').value;
        if (secret) {
          if (!window.crypto || !window.crypto.subtle || !window.crypto.getRandomValues) {
            throw new Error('WebCrypto HMAC signing requires a secure context (HTTPS or localhost); refusing to send unsigned request');
          }
          var enc = new TextEncoder();
          var ts = String(Math.floor(Date.now() / 1000));
          var nonce = randomNonceHex();
          var bodyHash = hexOf(await window.crypto.subtle.digest('SHA-256', bodyBytes));
          var useV2 = (sigVersion === 2);
          var canonical = '';
          if (useV2) {
            var signedList = 'x-veronica-principal-id,x-veronica-tenant-id';
            canonical = 'veronica-hmac-req-v2\\n' + method.toUpperCase() + '\\n' + path + '\\n' + ts + '\\n' + nonce + '\\n' + bodyHash +
              '\\nx-veronica-principal-id:' + principalId +
              '\\nx-veronica-sig-version:2' +
              '\\nx-veronica-signed-headers:' + signedList +
              '\\nx-veronica-tenant-id:' + tenantId;
            headers['X-Veronica-Sig-Version'] = '2';
            headers['X-Veronica-Signed-Headers'] = signedList;
          } else {
            canonical = method.toUpperCase() + '\\n' + path + '\\n' + ts + '\\n' + nonce + '\\n' + bodyHash +
              '\\nx-veronica-principal-id:' + principalId + '\\nx-veronica-tenant-id:' + tenantId;
          }
          var key = await window.crypto.subtle.importKey(
            'raw', enc.encode(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']
          );
          var sigBuf = await window.crypto.subtle.sign('HMAC', key, enc.encode(canonical));
          headers['X-Veronica-Timestamp'] = ts;
          headers['X-Veronica-Nonce'] = nonce;
          headers['X-Veronica-Signature'] = 'sha256:' + hexOf(sigBuf);
        }
        return headers;
      }

      function safeAction(fn) {
        return function () {
          Promise.resolve().then(fn).catch(function (err) {
            toast(err && err.message ? err.message : String(err), true);
          });
        };
      }

      function callerIds() {
        return {
          tenant: ($('tenantInput').value || '').trim(),
          principal: ($('principalInput').value || '').trim()
        };
      }

      async function apiCall(method, path, payload, includeCaller, sigVersion) {
        var ids = callerIds();
        var bodyText = payload !== undefined && payload !== null ? JSON.stringify(payload) : '';
        var bodyBytes = new TextEncoder().encode(bodyText);
        var headers = await buildSignedHeaders(method, path, bodyBytes, ids.tenant, ids.principal, includeCaller, sigVersion);
        var opts = { method: method, headers: headers };
        if (method === 'POST' || (method === 'DELETE' && bodyText)) {
          headers['Content-Type'] = 'application/json';
          opts.body = bodyText;
        }
        var res = await fetch(path, opts);
        var text = await res.text();
        var data = null;
        try { data = JSON.parse(text); } catch (_e) { data = { raw: text }; }
        return { ok: res.ok, status: res.status, data: data };
      }

      function setPill(el, text, cls) {
        el.textContent = text;
        el.className = 'pill ' + (cls || '');
      }

      function clearNode(el) {
        while (el.firstChild) { el.removeChild(el.firstChild); }
      }

      function makeEl(tag, cls, text) {
        var el = document.createElement(tag);
        if (cls) { el.className = cls; }
        if (text !== undefined && text !== null) { el.textContent = String(text); }
        return el;
      }

      async function loadHealthAndReady() {
        try {
          var h = await apiCall('GET', '/health', null, false);
          if (h.ok && h.data) {
            setPill($('healthPill'), 'health: ' + (h.data.status || 'ok'), 'ok');
            var m = h.data.maturity || {};
            var banner = $('maturityBanner');
            clearNode(banner);
            banner.appendChild(makeEl('span', '',
              'Honest Maturity Disclosure (r36): formal_contract_gate_passed=' + String(m.formal_contract_gate_passed) +
              ' | production_approved=' + String(m.production_approved) +
              ' | original_parents_open=' + String(m.original_parents_open) +
              ' | r36_49_formal_status=' + String(m.r36_49_formal_status)
            ));
            banner.appendChild(makeEl('span', 'pill warn', 'prototype_only / non-production'));
          } else {
            setPill($('healthPill'), 'health: HTTP ' + h.status, 'err');
          }
        } catch (err) {
          setPill($('healthPill'), 'health: error', 'err');
        }
        try {
          var r = await apiCall('GET', '/ready', null, false);
          if (r.ok && r.data && r.data.status === 'ready') {
            setPill($('readyPill'), 'ready: 200 (' + (r.data.agent_store_backend || r.data.storage_backend || 'sqlite') + ')', 'ok');
          } else {
            setPill($('readyPill'), 'ready: HTTP ' + r.status, 'err');
          }
        } catch (err) {
          setPill($('readyPill'), 'ready: error', 'err');
        }
      }

      async function loadRbacAndModules() {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var who = await apiCall('GET', '/v1/tenants/' + t + '/rbac/whoami', null, true);
        if (who.ok && who.data) {
          var perms = who.data.permissions || [];
          setPill($('rbacPill'), 'rbac: ' + (who.data.rbac_enabled ? 'enforced' : 'open-dev'), who.data.rbac_enabled ? 'ok' : 'warn');
          $('rbacPermsBox').textContent = 'Principal "' + ids.principal + '" permissions (' + perms.length + '): ' + perms.join(', ');
        } else {
          setPill($('rbacPill'), 'rbac: HTTP ' + who.status, 'err');
          $('rbacPermsBox').textContent = 'RBAC check failed: ' + JSON.stringify(who.data);
        }

        var mods = await apiCall('GET', '/v1/tenants/' + t + '/modules', null, true);
        var container = $('modulesList');
        clearNode(container);
        if (!mods.ok || !mods.data || !Array.isArray(mods.data.modules)) {
          container.appendChild(makeEl('div', 'row-meta', 'Unable to load modules: HTTP ' + mods.status + ' ' + JSON.stringify(mods.data)));
          return;
        }
        mods.data.modules.forEach(function (m) {
          var row = makeEl('div', 'row');
          var top = makeEl('div', 'row-top');
          top.appendChild(makeEl('span', 'row-title', m.module_dir + ' (' + m.module_id + ')'));
          var stCls = m.state === 'active' ? 'ok' : (m.state === 'revoked' ? 'err' : 'warn');
          top.appendChild(makeEl('span', 'pill ' + stCls, m.state));
          row.appendChild(top);
          row.appendChild(makeEl('div', 'row-meta', 'v' + (m.version || '0.1.0') + ' | deps: ' + ((m.dependency_ids || []).join(', ') || 'none')));
          var acts = makeEl('div', 'actions');
          ['admit', 'deprecate', 'revoke'].forEach(function (act) {
            var btn = makeEl('button', 'small' + (act === 'revoke' ? ' danger' : ''), act);
            btn.type = 'button';
            btn.addEventListener('click', safeAction(async function () {
              var res = await apiCall('POST', '/v1/tenants/' + t + '/modules/' + encodeURIComponent(m.module_dir) + '/' + act, {}, true);
              if (res.ok) {
                toast('Module ' + m.module_dir + ' -> ' + act + ' OK');
                await loadRbacAndModules();
              } else {
                toast('Module ' + act + ' failed (' + res.status + '): ' + JSON.stringify(res.data), true);
              }
            }));
            acts.appendChild(btn);
          });
          row.appendChild(acts);
          container.appendChild(row);
        });
      }

      async function loadGrants() {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var res = await apiCall('GET', '/v1/tenants/' + t + '/agent/grants', null, true);
        var container = $('grantsList');
        clearNode(container);
        if (!res.ok || !res.data || !Array.isArray(res.data.grants)) {
          container.appendChild(makeEl('div', 'row-meta', 'Unable to load grants: HTTP ' + res.status + ' ' + JSON.stringify(res.data)));
          return;
        }
        if (res.data.grants.length === 0) {
          container.appendChild(makeEl('div', 'row-meta', 'No BP03 grants issued yet for this caller.'));
          return;
        }
        res.data.grants.forEach(function (g) {
          var row = makeEl('div', 'row');
          var top = makeEl('div', 'row-top');
          top.appendChild(makeEl('span', 'row-title', g.grant_id));
          top.appendChild(makeEl('span', 'pill ' + (g.state === 'active' ? 'ok' : 'err'), g.state));
          row.appendChild(top);
          var used = Number(g.used_tokens || 0);
          var lim = Math.max(1, Number(g.budget_token_limit || 1));
          var pct = Math.min(100, Math.round((used / lim) * 100));
          row.appendChild(makeEl('div', 'row-meta',
            'used: ' + used + ' / ' + lim + ' tokens (remaining: ' + g.remaining_tokens + ', max/call: ' + g.max_tokens_per_call + ') | models: ' + (g.allowed_models || []).join(', ')
          ));
          var barBg = makeEl('div', 'bar-bg');
          var fill = makeEl('div', 'bar-fill' + (pct >= 100 ? ' full' : (pct >= 75 ? ' high' : '')));
          fill.style.width = pct + '%';
          barBg.appendChild(fill);
          row.appendChild(barBg);
          if (g.state === 'active') {
            var acts = makeEl('div', 'actions');
            var revBtn = makeEl('button', 'small danger', 'Emergency Revoke');
            revBtn.type = 'button';
            revBtn.addEventListener('click', safeAction(async function () {
              var rr = await apiCall('POST', '/v1/tenants/' + t + '/agent/grants/' + encodeURIComponent(g.grant_id) + '/revoke', { reason: 'workbench-emergency-revoke' }, true);
              if (rr.ok) {
                toast('Grant ' + g.grant_id + ' revoked');
                await loadGrants();
              } else {
                toast('Revoke failed (' + rr.status + '): ' + JSON.stringify(rr.data), true);
              }
            }));
            acts.appendChild(revBtn);
            row.appendChild(acts);
          }
          container.appendChild(row);
        });
      }

      async function loadSessions() {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var res = await apiCall('GET', '/v1/tenants/' + t + '/agent/sessions', null, true);
        var container = $('sessionsList');
        clearNode(container);
        if (!res.ok || !res.data || !Array.isArray(res.data.sessions)) {
          container.appendChild(makeEl('div', 'row-meta', 'Unable to load sessions: HTTP ' + res.status + ' ' + JSON.stringify(res.data)));
          return;
        }
        if (res.data.sessions.length === 0) {
          container.appendChild(makeEl('div', 'row-meta', 'No persistent sessions yet. Create one above.'));
          return;
        }
        res.data.sessions.forEach(function (s) {
          var row = makeEl('div', 'row' + (s.session_id === state.activeSessionId ? ' active-sel' : ''));
          row.style.cursor = 'pointer';
          var top = makeEl('div', 'row-top');
          top.appendChild(makeEl('span', 'row-title', s.session_id));
          top.appendChild(makeEl('span', 'pill ' + (s.state === 'active' ? 'ok' : 'err'), s.state));
          row.appendChild(top);
          var meta = 'grant: ' + s.grant_id + ' | msgs: ' + s.message_count;
          if (s.state !== 'active' && s.tombstone_digest) {
            meta += ' | erased: ' + s.erased_message_count + ' | tombstone: ' + s.tombstone_digest.slice(0, 24) + '...';
          }
          row.appendChild(makeEl('div', 'row-meta', meta));
          row.addEventListener('click', safeAction(async function () {
            state.activeSessionId = s.session_id;
            await loadSessions();
            await loadActiveSession();
          }));
          container.appendChild(row);
        });
      }

      async function loadActiveSession() {
        var stream = $('chatStream');
        clearNode(stream);
        if (!state.activeSessionId) {
          $('activeSessionHeading').textContent = 'Active Session: (none selected)';
          setPill($('activeSessionStatePill'), 'state: --', '');
          stream.appendChild(makeEl('div', 'row-meta', 'Select or create a session on the left to start multi-turn governed conversation.'));
          return;
        }
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var sid = encodeURIComponent(state.activeSessionId);
        var res = await apiCall('GET', '/v1/tenants/' + t + '/agent/sessions/' + sid, null, true);
        if (!res.ok || !res.data) {
          stream.appendChild(makeEl('div', 'row-meta', 'Failed to load session: HTTP ' + res.status + ' ' + JSON.stringify(res.data)));
          return;
        }
        var d = res.data;
        state.activeSessionVersion = (typeof d.version === 'number') ? d.version : null;
        $('activeSessionHeading').textContent = 'Active Session: ' + d.session_id + ' (grant: ' + d.grant_id + ')';
        setPill($('activeSessionStatePill'), 'state: ' + d.state + (state.activeSessionVersion ? ' v' + state.activeSessionVersion : ''), d.state === 'active' ? 'ok' : 'err');
        var branchSel = $('branchSelect');
        clearNode(branchSel);
        if (d.state === 'active') {
          var tr = await apiCall('GET', '/v1/tenants/' + t + '/agent/sessions/' + sid + '/tree', null, true, 2);
          if (tr.ok && tr.data && Array.isArray(tr.data.entries)) {
            if (typeof tr.data.version === 'number') {
              state.activeSessionVersion = tr.data.version;
            }
            var rootOpt = document.createElement('option');
            rootOpt.value = '';
            rootOpt.textContent = '(root / empty leaf)';
            if (!tr.data.active_leaf_id) { rootOpt.selected = true; }
            branchSel.appendChild(rootOpt);
            tr.data.entries.forEach(function (ent) {
              var opt = document.createElement('option');
              opt.value = ent.entry_id;
              var snip = String(ent.content || '').slice(0, 36);
              opt.textContent = ent.created_seq + ': ' + ent.role + ' — ' + snip;
              if (ent.entry_id === tr.data.active_leaf_id) { opt.selected = true; }
              branchSel.appendChild(opt);
            });
          }
        }
        if (d.state !== 'active') {
          var tomb = makeEl('div', 'msg tool');
          tomb.appendChild(makeEl('div', 'msg-role', 'BP03R2 IMMUTABLE DELETION TOMBSTONE'));
          tomb.appendChild(makeEl('div', '',
            'Messages physically erased: ' + d.erased_message_count +
            '\\nDeleted by: ' + (d.deleted_by_principal_id || 'unknown') +
            '\\nReason: ' + (d.deleted_reason || '') +
            '\\nTombstone digest: ' + (d.tombstone_digest || '')
          ));
          stream.appendChild(tomb);
          return;
        }
        var msgs = d.messages || [];
        if (msgs.length === 0) {
          stream.appendChild(makeEl('div', 'row-meta', 'Session ready. Send a prompt below to execute a governed multi-turn step.'));
        }
        msgs.forEach(function (m) {
          var cls = m.role === 'user' ? 'user' : (m.role === 'tool' ? 'tool' : 'assistant');
          var box = makeEl('div', 'msg ' + cls);
          var roleText = m.role + (m.tool_call_id ? ' [call_id: ' + m.tool_call_id + ']' : '');
          box.appendChild(makeEl('div', 'msg-role', roleText));
          if (m.content) {
            box.appendChild(makeEl('div', '', m.content));
          }
          if (Array.isArray(m.tool_calls) && m.tool_calls.length > 0) {
            box.appendChild(makeEl('div', 'row-meta', 'Tool calls: ' + JSON.stringify(m.tool_calls)));
          }
          stream.appendChild(box);
        });
        stream.scrollTop = stream.scrollHeight;
      }

      async function refreshAll() {
        renderConnectSnippets();
        await loadHealthAndReady();
        var steps = [loadRbacAndModules, loadGrants, loadSessions, loadActiveSession];
        for (var i = 0; i < steps.length; i++) {
          try {
            await steps[i]();
          } catch (err) {
            toast(err && err.message ? err.message : String(err), true);
          }
        }
      }

      $('refreshAllBtn').addEventListener('click', safeAction(refreshAll));
      $('refreshModulesBtn').addEventListener('click', safeAction(loadRbacAndModules));
      $('refreshGrantsBtn').addEventListener('click', safeAction(loadGrants));
      $('refreshSessionsBtn').addEventListener('click', safeAction(loadSessions));

      $('openApiBtn').addEventListener('click', safeAction(async function () {
        var r = await apiCall('GET', '/openapi.json', null, false);
        $('auditDigestLine').textContent = 'OpenAPI 3.1.0 paths: ' + (r.data && r.data.paths ? Object.keys(r.data.paths).length : 0);
        $('auditOutput').textContent = JSON.stringify(r.data, null, 2);
      }));

      $('issueGrantBtn').addEventListener('click', safeAction(async function () {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var models = $('grantModelsInput').value.split(',').map(function (x) { return x.trim(); }).filter(Boolean);
        var payload = {
          grant_id: $('grantIdInput').value.trim(),
          allowed_models: models,
          budget_token_limit: parsePositiveInt($('grantBudgetInput').value, 'Budget Tokens'),
          max_tokens_per_call: parsePositiveInt($('grantMaxCallInput').value, 'Max / Call')
        };
        var r = await apiCall('POST', '/v1/tenants/' + t + '/agent/grants', payload, true);
        if (r.ok) {
          toast('Grant ' + payload.grant_id + ' issued');
          $('sessionGrantInput').value = payload.grant_id;
          renderConnectSnippets();
          await loadGrants();
        } else {
          toast('Issue grant failed (' + r.status + '): ' + JSON.stringify(r.data), true);
        }
      }));

      $('createSessionBtn').addEventListener('click', safeAction(async function () {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var payload = {
          session_id: $('sessionIdInput').value.trim(),
          grant_id: $('sessionGrantInput').value.trim(),
          system_prompt: $('sessionSysPromptInput').value
        };
        var r = await apiCall('POST', '/v1/tenants/' + t + '/agent/sessions', payload, true);
        if (r.ok) {
          state.activeSessionId = payload.session_id;
          toast('Session ' + payload.session_id + ' created');
          await loadSessions();
          await loadActiveSession();
        } else {
          toast('Create session failed (' + r.status + '): ' + JSON.stringify(r.data), true);
        }
      }));

      $('eraseSessionBtn').addEventListener('click', safeAction(async function () {
        if (!state.activeSessionId) {
          toast('Select a session first', true);
          return;
        }
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var sid = encodeURIComponent(state.activeSessionId);
        var r = await apiCall('DELETE', '/v1/tenants/' + t + '/agent/sessions/' + sid, { reason: 'workbench-bp03r2-erasure' }, true);
        if (r.ok) {
          toast('BP03R2 erased session ' + state.activeSessionId + ' (tombstone recorded)');
          await loadSessions();
          await loadActiveSession();
        } else {
          toast('Erase failed (' + r.status + '): ' + JSON.stringify(r.data), true);
        }
      }));

      $('switchBranchBtn').addEventListener('click', safeAction(async function () {
        if (!state.activeSessionId) {
          toast('Select a session first', true);
          return;
        }
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var sid = encodeURIComponent(state.activeSessionId);
        var target = $('branchSelect').value || null;
        var payload = { target_entry_id: target };
        if (typeof state.activeSessionVersion === 'number') {
          payload.expected_version = state.activeSessionVersion;
        }
        var r = await apiCall('POST', '/v1/tenants/' + t + '/agent/sessions/' + sid + '/branch', payload, true, 2);
        if (r.ok) {
          toast('Switched branch leaf');
          await loadActiveSession();
        } else {
          toast('Branch switch failed (' + r.status + '): ' + JSON.stringify(r.data), true);
        }
      }));

      $('stopTurnBtn').addEventListener('click', safeAction(async function () {
        if (state.activeAbortController) {
          state.activeAbortController.abort();
        }
        if (state.activeRunId) {
          var ids = callerIds();
          var t = encodeURIComponent(ids.tenant);
          var rid = encodeURIComponent(state.activeRunId);
          await apiCall('POST', '/v1/tenants/' + t + '/agent/runs/' + rid + '/cancel', { reason: 'workbench-stop-clicked' }, true, 2);
          toast('Cancellation requested for ' + state.activeRunId);
        }
      }));

      $('sendTurnBtn').addEventListener('click', safeAction(async function () {
        if (!state.activeSessionId) {
          toast('Create or select a session first', true);
          return;
        }
        var msg = $('turnMessageInput').value.trim();
        if (!msg) {
          toast('Enter a prompt message', true);
          return;
        }
        var tools = [];
        document.querySelectorAll('.toolChk').forEach(function (chk) {
          if (chk.checked && TOOL_SCHEMAS[chk.value]) {
            tools.push(TOOL_SCHEMAS[chk.value]);
          }
        });
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var sid = encodeURIComponent(state.activeSessionId);
        var woBase = $('turnWorkOrderInput').value.trim() || 'wo-ui';
        var runId = 'run-ui-' + String(Date.now()) + '-' + String(state.turnSeq);
        var payload = {
          work_order_id: woBase + '-t' + String(state.turnSeq++),
          model: $('turnModelInput').value.trim(),
          message: msg,
          max_tokens: parsePositiveInt($('turnMaxTokensInput').value, 'Max Tokens'),
          tools: tools,
          run_id: runId
        };
        var useStream = Boolean($('streamTurnChk').checked);
        $('sendTurnBtn').disabled = true;
        $('stopTurnBtn').disabled = !useStream;
        state.activeRunId = runId;
        state.activeAbortController = new AbortController();
        try {
          if (!useStream) {
            var r = await apiCall('POST', '/v1/tenants/' + t + '/agent/sessions/' + sid + '/turns', payload, true);
            if (r.ok && r.data) {
              $('turnMessageInput').value = '';
              var totalTokens = (typeof r.data.total_tokens_used_in_loop === 'number')
                ? r.data.total_tokens_used_in_loop
                : ((r.data.response && r.data.response.usage && r.data.response.usage.total_tokens) || 0);
              var tc = Array.isArray(r.data.tool_invocations) ? r.data.tool_invocations.length : 0;
              $('lastTurnMeta').textContent =
                'Last turn: status=' + r.data.status + ' | tokens=' + totalTokens +
                ' | tool_calls=' + tc + ' | msgs=' + (r.data.message_count || 0);
              toast('Turn completed (tokens=' + totalTokens + ', tools=' + tc + ')');
              await loadGrants();
              await loadSessions();
              await loadActiveSession();
            } else {
              toast('Turn blocked (' + r.status + '): ' + JSON.stringify(r.data), true);
            }
            return;
          }

          var path = '/v1/tenants/' + t + '/agent/sessions/' + sid + '/turns/stream';
          var bodyText = JSON.stringify(payload);
          var bodyBytes = new TextEncoder().encode(bodyText);
          var headers = await buildSignedHeaders('POST', path, bodyBytes, ids.tenant, ids.principal, true, 2);
          headers['Content-Type'] = 'application/json';
          headers['Accept'] = 'text/event-stream';
          var res = await fetch(path, {
            method: 'POST',
            headers: headers,
            body: bodyText,
            signal: state.activeAbortController.signal
          });
          if (!res.ok) {
            var errTxt = await res.text();
            toast('Stream blocked (' + res.status + '): ' + errTxt, true);
            return;
          }
          var streamEl = $('chatStream');
          var userBox = makeEl('div', 'msg user');
          userBox.appendChild(makeEl('div', 'msg-role', 'user'));
          userBox.appendChild(makeEl('div', '', msg));
          streamEl.appendChild(userBox);
          var liveBox = makeEl('div', 'msg assistant');
          liveBox.appendChild(makeEl('div', 'msg-role', 'assistant (streaming)'));
          var liveBody = makeEl('div', '', '');
          liveBox.appendChild(liveBody);
          streamEl.appendChild(liveBox);
          streamEl.scrollTop = streamEl.scrollHeight;
          $('turnMessageInput').value = '';

          var reader = res.body ? res.body.getReader() : null;
          if (!reader) {
            await loadActiveSession();
            return;
          }
          var decoder = new TextDecoder('utf-8');
          var sseBuf = '';
          while (true) {
            var step = await reader.read();
            if (step.done) { break; }
            sseBuf += decoder.decode(step.value, { stream: true }).replace(/\\r\\n/g, '\\n');
            var parts = sseBuf.split('\\n\\n');
            sseBuf = parts.pop() || '';
            for (var pIdx = 0; pIdx < parts.length; pIdx++) {
              var blockLines = parts[pIdx].split('\\n');
              var dataLines = [];
              for (var lIdx = 0; lIdx < blockLines.length; lIdx++) {
                if (blockLines[lIdx].indexOf('data:') === 0) {
                  var dVal = blockLines[lIdx].slice(5);
                  if (dVal.charAt(0) === ' ') { dVal = dVal.slice(1); }
                  dataLines.push(dVal);
                }
              }
              if (!dataLines.length) { continue; }
              var rawData = dataLines.join('\\n').trim();
              if (rawData === '[DONE]') { continue; }
              try {
                var evObj = JSON.parse(rawData);
                if (evObj.type === 'text_delta' && evObj.payload) {
                  liveBody.textContent += String(evObj.payload.delta || '');
                  streamEl.scrollTop = streamEl.scrollHeight;
                } else if (evObj.type === 'tool_call_start' && evObj.payload) {
                  var tBox = makeEl('div', 'msg tool', 'Tool call: ' + (evObj.payload.tool_name || ''));
                  streamEl.appendChild(tBox);
                } else if (evObj.type === 'error' || evObj.type === 'cancelled') {
                  toast('Stream ' + evObj.type + ': ' + JSON.stringify(evObj.payload || {}), true);
                } else if (evObj.type === 'agent_end' && evObj.payload && evObj.payload.turn_result) {
                  var tr = evObj.payload.turn_result;
                  var uTok = (tr.response && tr.response.usage && tr.response.usage.total_tokens) || 0;
                  $('lastTurnMeta').textContent = 'Stream finished: status=' + tr.status + ' | tokens=' + uTok;
                }
              } catch (_jsonErr) {}
            }
          }
          await loadGrants();
          await loadSessions();
          await loadActiveSession();
        } catch (err) {
          if (err && err.name === 'AbortError') {
            toast('Stream aborted by user');
          } else {
            throw err;
          }
        } finally {
          state.activeAbortController = null;
          state.activeRunId = '';
          $('sendTurnBtn').disabled = false;
          $('stopTurnBtn').disabled = true;
        }
      }));

      async function exportAudit(kind) {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var path = kind === 'agent' ? ('/v1/tenants/' + t + '/agent/audit') : ('/v1/tenants/' + t + '/modules/audit');
        var r = await apiCall('GET', path, null, true);
        if (!r.ok || !r.data) {
          toast('Export audit failed (' + r.status + '): ' + JSON.stringify(r.data), true);
          return;
        }
        state.lastAuditJson = r.data;
        state.lastAuditFilename = kind === 'agent' ? 'agent_audit.json' : 'module_audit.json';
        $('downloadAuditBtn').disabled = false;
        var dig = kind === 'agent' ? r.data.agent_audit_snapshot_digest : r.data.module_audit_snapshot_digest;
        $('auditDigestLine').textContent = 'Snapshot digest (' + kind + '): ' + (dig || 'n/a');
        $('witnessCmdLine').textContent =
          'Offline Go Witness: cd tools/witness_go && go run . ' +
          (kind === 'agent' ? 'verify-agent-audit' : 'verify-module-audit') +
          ' /path/to/' + state.lastAuditFilename;
        $('auditOutput').textContent = JSON.stringify(r.data, null, 2);
        toast('Exported ' + kind + ' audit snapshot');
      }

      $('exportAgentAuditBtn').addEventListener('click', safeAction(function () { return exportAudit('agent'); }));
      $('exportModuleAuditBtn').addEventListener('click', safeAction(function () { return exportAudit('module'); }));
      $('downloadAuditBtn').addEventListener('click', function () {
        if (!state.lastAuditJson) { return; }
        var blob = new Blob([JSON.stringify(state.lastAuditJson, null, 2) + '\\n'], { type: 'application/json' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = state.lastAuditFilename;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
      });

      function renderConnectSnippets() {
        var ids = callerIds();
        var tenant = ids.tenant || 'tenant-demo';
        var principal = ids.principal || 'principal-demo';
        var t = encodeURIComponent(tenant);
        var grantId = ($('grantIdInput').value || '').trim() || 'grant-ui-1';
        var origin = window.location.origin;
        var openAiBase = origin + '/v1/tenants/' + t + '/openai/v1';
        var mcpHttp = origin + '/v1/tenants/' + t + '/mcp';
        $('openAiConnectSnippet').textContent =
          '# OpenAI-compatible governed gateway (BP03 budget + RBAC + 3-store audit)\\n' +
          'base_url = ' + JSON.stringify(openAiBase) + '\\n' +
          'api_key  = ' + JSON.stringify(grantId) + '  # BP03 grant_id via Authorization: Bearer\\n' +
          'default_headers = {\\n' +
          '  "X-Veronica-Tenant-Id": ' + JSON.stringify(tenant) + ',\\n' +
          '  "X-Veronica-Principal-Id": ' + JSON.stringify(principal) + '\\n' +
          '  # Add HMAC/Ed25519 signature headers when server auth is enabled\\n' +
          '}';
        var mcpCfg = {
          mcpServers: {
            'veronica-governed-stdio': {
              command: 'python3',
              args: [
                '-B', '-m', 'veronica.cli', 'serve-mcp',
                '--data-dir', '/path/to/veronica-data',
                '--tenant-id', tenant,
                '--principal-id', principal,
                '--admit', 'workspace_search_module',
                '--admit', 'json_policy_eval_module'
              ],
              env: {
                PYTHONPATH: 'src',
                VERONICA_WORKSPACE_SEARCH_ROOT: '/path/to/safe-sandbox'
              }
            },
            'veronica-governed-http': {
              url: mcpHttp,
              headers: {
                'X-Veronica-Tenant-Id': tenant,
                'X-Veronica-Principal-Id': principal
              }
            }
          }
        };
        $('mcpConnectSnippet').textContent = JSON.stringify(mcpCfg, null, 2);
      }

      $('probeOpenAiBtn').addEventListener('click', safeAction(async function () {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var r = await apiCall('GET', '/v1/tenants/' + t + '/openai/v1/models', null, true);
        $('ecoProbeOutput').textContent = 'HTTP ' + r.status + '\\n' + JSON.stringify(r.data, null, 2);
        toast('OpenAI /v1/models -> HTTP ' + r.status, !r.ok);
      }));

      $('probeMcpBtn').addEventListener('click', safeAction(async function () {
        var ids = callerIds();
        var t = encodeURIComponent(ids.tenant);
        var r = await apiCall('POST', '/v1/tenants/' + t + '/mcp', { jsonrpc: '2.0', id: 'ui-probe', method: 'tools/list' }, true);
        $('ecoProbeOutput').textContent = 'HTTP ' + r.status + '\\n' + JSON.stringify(r.data, null, 2);
        toast('MCP tools/list -> HTTP ' + r.status, !r.ok);
      }));

      ['tenantInput', 'principalInput', 'grantIdInput'].forEach(function (id) {
        $(id).addEventListener('input', renderConnectSnippets);
        $(id).addEventListener('change', renderConnectSnippets);
      });

      renderConnectSnippets();
      refreshAll();
    })();
  </script>
</body>
</html>
"""


def render_workbench_html() -> str:
    """Return the deterministic zero-CDN Governed Agent & Operator Workbench HTML."""
    return _WORKBENCH_HTML


def _build_workbench_csp(html: str) -> str:
    style_m = re.search(r'<style>(.*?)</style>', html, flags=re.DOTALL)
    script_m = re.search(r'<script>(.*?)</script>', html, flags=re.DOTALL)
    style_src = "'none'"
    script_src = "'none'"
    if style_m is not None:
        style_dig = base64.b64encode(hashlib.sha256(style_m.group(1).encode('utf-8')).digest()).decode('ascii')
        style_src = f"'sha256-{style_dig}'"
    if script_m is not None:
        script_dig = base64.b64encode(hashlib.sha256(script_m.group(1).encode('utf-8')).digest()).decode('ascii')
        script_src = f"'sha256-{script_dig}'"
    return (
        "default-src 'none'; "
        f'script-src {script_src}; '
        f'style-src {style_src}; '
        "connect-src 'self'; "
        "img-src 'self' data:; "
        "form-action 'self'; "
        "base-uri 'none'; "
        "frame-ancestors 'none'"
    )


WORKBENCH_CSP = _build_workbench_csp(_WORKBENCH_HTML)

WORKBENCH_SECURITY_HEADERS: Tuple[Tuple[str, str], ...] = (
    ('content-security-policy', WORKBENCH_CSP),
    ('x-content-type-options', 'nosniff'),
    ('x-frame-options', 'DENY'),
    ('referrer-policy', 'no-referrer'),
    ('cache-control', 'no-store'),
)
