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
      color-scheme: light dark;
      --background: #ffffff;
      --foreground: #09090b;
      --card: #ffffff;
      --card-foreground: #09090b;
      --muted: #f4f4f5;
      --muted-foreground: #71717a;
      --secondary: #f4f4f5;
      --secondary-foreground: #18181b;
      --accent: #f4f4f5;
      --accent-foreground: #18181b;
      --primary: #18181b;
      --primary-foreground: #fafafa;
      --border: #e4e4e7;
      --input: #e4e4e7;
      --ring: #a1a1aa;
      --code-bg: #f4f4f5;
      --header-bg: rgba(255, 255, 255, 0.85);
      --ok-text: #047857;
      --ok-bg: rgba(16, 185, 129, 0.12);
      --ok-border: rgba(16, 185, 129, 0.30);
      --warn-text: #b45309;
      --warn-bg: rgba(245, 158, 11, 0.12);
      --warn-border: rgba(245, 158, 11, 0.30);
      --err-text: #b91c1c;
      --err-bg: rgba(239, 68, 68, 0.10);
      --err-border: rgba(239, 68, 68, 0.30);
      --bar-ok: #059669;
      --bar-warn: #d97706;
      --bar-err: #dc2626;
      --radius: 10px;
      --radius-sm: 6px;
      --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.05);
      --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.12);
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    @media (prefers-color-scheme: dark) {
      :root:not([data-theme="light"]) {
        color-scheme: dark;
        --background: #09090b;
        --foreground: #fafafa;
        --card: #121215;
        --card-foreground: #fafafa;
        --muted: #18181b;
        --muted-foreground: #a1a1aa;
        --secondary: #27272a;
        --secondary-foreground: #fafafa;
        --accent: #27272a;
        --accent-foreground: #fafafa;
        --primary: #fafafa;
        --primary-foreground: #18181b;
        --border: rgba(255, 255, 255, 0.10);
        --input: rgba(255, 255, 255, 0.14);
        --ring: #71717a;
        --code-bg: #0c0c0e;
        --header-bg: rgba(9, 9, 11, 0.85);
        --ok-text: #34d399;
        --ok-bg: rgba(16, 185, 129, 0.14);
        --ok-border: rgba(16, 185, 129, 0.32);
        --warn-text: #fbbf24;
        --warn-bg: rgba(245, 158, 11, 0.12);
        --warn-border: rgba(245, 158, 11, 0.30);
        --err-text: #f87171;
        --err-bg: rgba(239, 68, 68, 0.14);
        --err-border: rgba(239, 68, 68, 0.34);
        --bar-ok: #10b981;
        --bar-warn: #f59e0b;
        --bar-err: #ef4444;
        --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.35);
        --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.55);
      }
    }
    :root[data-theme="dark"] {
      color-scheme: dark;
      --background: #09090b;
      --foreground: #fafafa;
      --card: #121215;
      --card-foreground: #fafafa;
      --muted: #18181b;
      --muted-foreground: #a1a1aa;
      --secondary: #27272a;
      --secondary-foreground: #fafafa;
      --accent: #27272a;
      --accent-foreground: #fafafa;
      --primary: #fafafa;
      --primary-foreground: #18181b;
      --border: rgba(255, 255, 255, 0.10);
      --input: rgba(255, 255, 255, 0.14);
      --ring: #71717a;
      --code-bg: #0c0c0e;
      --header-bg: rgba(9, 9, 11, 0.85);
      --ok-text: #34d399;
      --ok-bg: rgba(16, 185, 129, 0.14);
      --ok-border: rgba(16, 185, 129, 0.32);
      --warn-text: #fbbf24;
      --warn-bg: rgba(245, 158, 11, 0.12);
      --warn-border: rgba(245, 158, 11, 0.30);
      --err-text: #f87171;
      --err-bg: rgba(239, 68, 68, 0.14);
      --err-border: rgba(239, 68, 68, 0.34);
      --bar-ok: #10b981;
      --bar-warn: #f59e0b;
      --bar-err: #ef4444;
      --shadow-xs: 0 1px 2px rgba(0, 0, 0, 0.35);
      --shadow-md: 0 12px 32px rgba(0, 0, 0, 0.55);
    }
    :root[data-theme="light"] {
      color-scheme: light;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--sans);
      background: var(--background);
      color: var(--foreground);
      line-height: 1.5;
      min-height: 100vh;
      -webkit-font-smoothing: antialiased;
    }
    header {
      position: sticky;
      top: 0;
      z-index: 30;
      padding: 12px 24px;
      border-bottom: 1px solid var(--border);
      background: var(--header-bg);
      backdrop-filter: blur(12px);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .brand-mark {
      width: 30px;
      height: 30px;
      border-radius: 7px;
      background: var(--primary);
      color: var(--primary-foreground);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 700;
      font-size: 13px;
      letter-spacing: -0.02em;
      flex-shrink: 0;
    }
    .brand-dot {
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--bar-ok);
      display: inline-block;
      margin-right: 5px;
      vertical-align: middle;
    }
    h1 { margin: 0; font-size: 15px; font-weight: 600; letter-spacing: -0.015em; line-height: 1.25; }
    .subtitle { font-size: 11px; color: var(--muted-foreground); margin-top: 1px; }
    .status-pills { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .pill {
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 500;
      padding: 3px 9px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--secondary);
      color: var(--secondary-foreground);
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    .pill.ok { border-color: var(--ok-border); color: var(--ok-text); background: var(--ok-bg); }
    .pill.warn { border-color: var(--warn-border); color: var(--warn-text); background: var(--warn-bg); }
    .pill.err { border-color: var(--err-border); color: var(--err-text); background: var(--err-bg); }
    .maturity-banner {
      padding: 7px 24px;
      background: var(--muted);
      border-bottom: 1px solid var(--border);
      font-size: 11px;
      color: var(--muted-foreground);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-family: var(--mono);
    }
    .maturity-banner strong { color: var(--foreground); font-family: var(--sans); font-weight: 600; }
    .context-bar {
      padding: 12px 24px;
      background: var(--card);
      border-bottom: 1px solid var(--border);
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: end;
    }
    .field { display: flex; flex-direction: column; gap: 5px; }
    .field-hmac { min-width: 240px; }
    label {
      font-size: 11px;
      font-weight: 500;
      color: var(--muted-foreground);
      letter-spacing: 0.01em;
    }
    input, select, textarea {
      background: var(--background);
      border: 1px solid var(--input);
      border-radius: var(--radius-sm);
      color: var(--foreground);
      padding: 7px 10px;
      font-size: 13px;
      font-family: var(--sans);
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
      box-shadow: var(--shadow-xs);
    }
    input:focus, select:focus, textarea:focus {
      outline: none;
      border-color: var(--ring);
      box-shadow: 0 0 0 2px rgba(161, 161, 170, 0.22);
    }
    input.mono, select.mono, textarea.mono { font-family: var(--mono); font-size: 12px; }
    button {
      background: var(--background);
      color: var(--foreground);
      border: 1px solid var(--input);
      border-radius: var(--radius-sm);
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 500;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      transition: background-color 0.15s ease, border-color 0.15s ease, opacity 0.15s ease;
      box-shadow: var(--shadow-xs);
    }
    button:hover:not(:disabled) { background: var(--accent); color: var(--accent-foreground); }
    button:disabled { opacity: 0.45; cursor: not-allowed; }
    button.ghost {
      background: transparent;
      border-color: transparent;
      box-shadow: none;
      color: var(--muted-foreground);
      padding: 5px 8px;
      font-size: 11px;
    }
    button.ghost:hover:not(:disabled) { background: var(--accent); color: var(--foreground); }
    button.primary {
      background: var(--primary);
      border-color: var(--primary);
      color: var(--primary-foreground);
    }
    button.primary:hover:not(:disabled) { opacity: 0.9; background: var(--primary); color: var(--primary-foreground); }
    button.danger {
      background: var(--err-bg);
      border-color: var(--err-border);
      color: var(--err-text);
      box-shadow: none;
    }
    button.danger:hover:not(:disabled) { background: rgba(239, 68, 68, 0.22); }
    button.small { padding: 4px 9px; font-size: 11px; }
    main {
      max-width: 1440px;
      margin: 0 auto;
      padding: 20px 24px 40px;
      display: grid;
      grid-template-columns: repeat(12, 1fr);
      gap: 16px;
    }
    .card {
      background: var(--card);
      color: var(--card-foreground);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      box-shadow: var(--shadow-xs);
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
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
    }
    .card-head h2 { margin: 0; font-size: 14px; font-weight: 600; letter-spacing: -0.01em; }
    .list { display: flex; flex-direction: column; gap: 8px; max-height: 290px; overflow-y: auto; }
    .row {
      background: var(--background);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 12px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      transition: border-color 0.15s ease, background-color 0.15s ease;
    }
    .row:hover { border-color: var(--ring); }
    .row.active-sel { border-color: var(--foreground); background: var(--muted); }
    .row-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
    .row-title { font-family: var(--mono); font-size: 12px; font-weight: 600; color: var(--foreground); }
    .row-meta { font-family: var(--mono); font-size: 11px; color: var(--muted-foreground); word-break: break-all; }
    .actions { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
    .bar-bg { height: 6px; background: var(--secondary); border-radius: 999px; overflow: hidden; }
    .bar-fill { height: 100%; background: var(--bar-ok); transition: width 0.2s ease; }
    .bar-fill.high { background: var(--bar-warn); }
    .bar-fill.full { background: var(--bar-err); }
    .inline-form { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px; align-items: end; }
    .inline-check {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--foreground);
      font-size: 12px;
      cursor: pointer;
    }
    .chat-box {
      background: var(--code-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      min-height: 220px;
      max-height: 360px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .msg {
      padding: 10px 12px;
      border-radius: 8px;
      border: 1px solid var(--border);
      font-size: 13px;
      white-space: pre-wrap;
      word-break: break-word;
      background: var(--card);
    }
    .msg.user {
      background: var(--primary);
      border-color: var(--primary);
      color: var(--primary-foreground);
    }
    .msg.user .msg-role { color: var(--primary-foreground); opacity: 0.72; }
    .msg.assistant { background: var(--card); border-color: var(--border); color: var(--card-foreground); }
    .msg.tool {
      background: var(--muted);
      border-color: var(--border);
      font-family: var(--mono);
      font-size: 11px;
      color: var(--muted-foreground);
    }
    .msg-role {
      font-family: var(--mono);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted-foreground);
      margin-bottom: 4px;
    }
    .tool-checks { display: flex; flex-wrap: wrap; gap: 10px; font-size: 12px; }
    .tool-checks label {
      color: var(--foreground);
      display: inline-flex;
      align-items: center;
      gap: 5px;
      cursor: pointer;
      padding: 4px 8px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--background);
      font-family: var(--mono);
      font-size: 11px;
    }
    pre.out {
      margin: 0;
      background: var(--code-bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      font-family: var(--mono);
      font-size: 11px;
      color: var(--foreground);
      max-height: 220px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-all;
    }
    .sep-v { width: 1px; height: 18px; background: var(--border); margin: 0 2px; }
    #toast {
      position: fixed;
      bottom: 16px;
      right: 16px;
      max-width: 440px;
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 12px;
      font-family: var(--mono);
      background: var(--card);
      border: 1px solid var(--border);
      color: var(--foreground);
      display: none;
      z-index: 99;
      box-shadow: var(--shadow-md);
    }
    #toast.err { border-color: var(--err-border); color: var(--err-text); background: var(--card); }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="brand-mark" aria-hidden="true">V</div>
      <div>
        <h1 data-i18n="title">Veronica Governed Agent &amp; Operator Workbench</h1>
        <div class="subtitle" data-i18n="subtitle"><span class="brand-dot" id="healthDot"></span>Zero-CDN · Strict CSP · In-Memory Auth Only · Grants, Modules &amp; Erasure Live Control Plane</div>
      </div>
    </div>
    <div class="status-pills">
      <span class="pill" id="healthPill">health: checking...</span>
      <span class="pill" id="readyPill">ready: checking...</span>
      <span class="pill" id="rbacPill">rbac: --</span>
      <span class="sep-v" aria-hidden="true"></span>
      <button class="ghost" id="langToggleBtn" type="button" title="Switch language (EN / 中文)">EN</button>
      <button class="ghost" id="themeToggleBtn" type="button" title="Theme mode (System / Light / Dark)">System</button>
    </div>
  </header>

  <div class="maturity-banner" id="maturityBanner">
    <span><strong>Honest Maturity Disclosure (r36 Prototype):</strong> loading live maturity flags from /health...</span>
    <span class="pill warn" id="gateFlagPill">formal_contract_gate_passed: false</span>
  </div>

  <section class="context-bar" aria-label="Caller Context">
    <div class="field">
      <label for="tenantInput" data-i18n="lblTenant">Tenant ID</label>
      <input id="tenantInput" class="mono" value="tenant-demo" autocomplete="off" />
    </div>
    <div class="field">
      <label for="principalInput" data-i18n="lblPrincipal">Principal ID</label>
      <input id="principalInput" class="mono" value="principal-demo" autocomplete="off" />
    </div>
    <div class="field field-hmac">
      <label for="hmacInput" data-i18n="lblHmac">Optional HMAC Secret (RAM Only, Never Stored)</label>
      <input id="hmacInput" class="mono" type="password" placeholder="leave empty if HMAC disabled" autocomplete="off" />
    </div>
    <button class="primary" id="refreshAllBtn" type="button" data-i18n="btnConnect">Connect / Refresh All</button>
    <button id="openApiBtn" type="button" data-i18n="btnOpenApi">Inspect /openapi.json</button>
  </section>

  <main>
    <!-- Panel 1: RBAC & Governed Modules -->
    <section class="card span-5" aria-label="Governed Modules and RBAC">
      <div class="card-head">
        <h2 data-i18n="hModules">Governed Modules &amp; Caller RBAC</h2>
        <button class="small" id="refreshModulesBtn" type="button" data-i18n="btnRefresh">Refresh</button>
      </div>
      <div class="row-meta" id="rbacPermsBox">Permissions: --</div>
      <div class="list" id="modulesList"></div>
    </section>

    <!-- Panel 2: Agent Grants & Live Remaining Budget -->
    <section class="card span-7" aria-label="Agent Grants">
      <div class="card-head">
        <h2 data-i18n="hGrants">Agent Grants &amp; Live Remaining Budget</h2>
        <button class="small" id="refreshGrantsBtn" type="button" data-i18n="btnRefresh">Refresh</button>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="grantIdInput" data-i18n="lblGrantId">Grant ID</label>
          <input id="grantIdInput" class="mono" value="grant-ui-1" />
        </div>
        <div class="field">
          <label for="grantModelsInput" data-i18n="lblModels">Allowed Models (CSV)</label>
          <input id="grantModelsInput" class="mono" value="gpt-4o-mini,deepseek-chat" />
        </div>
        <div class="field">
          <label for="grantBudgetInput" data-i18n="lblBudget">Budget Tokens</label>
          <input id="grantBudgetInput" class="mono" type="number" value="2000" min="1" />
        </div>
        <div class="field">
          <label for="grantMaxCallInput" data-i18n="lblMaxCall">Max / Call</label>
          <input id="grantMaxCallInput" class="mono" type="number" value="512" min="1" />
        </div>
        <button class="primary" id="issueGrantBtn" type="button" data-i18n="btnIssueGrant">Issue Grant</button>
      </div>
      <div class="list" id="grantsList"></div>
    </section>

    <!-- Panel 3: Persistent Multi-Turn Sessions & Verified Erasure -->
    <section class="card span-4" aria-label="Persistent Agent Sessions">
      <div class="card-head">
        <h2 data-i18n="hSessions">Sessions &amp; Verified Erasure</h2>
        <button class="small" id="refreshSessionsBtn" type="button" data-i18n="btnRefresh">Refresh</button>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="sessionIdInput" data-i18n="lblSessionId">Session ID</label>
          <input id="sessionIdInput" class="mono" value="sess-ui-1" />
        </div>
        <div class="field">
          <label for="sessionGrantInput" data-i18n="lblBoundGrant">Bound Grant ID</label>
          <input id="sessionGrantInput" class="mono" value="grant-ui-1" />
        </div>
      </div>
      <div class="field">
        <label for="sessionSysPromptInput" data-i18n="lblSysPrompt">System Prompt (Optional)</label>
        <input id="sessionSysPromptInput" value="You are a governed Veronica assistant." />
      </div>
      <div class="actions">
        <button class="primary" id="createSessionBtn" type="button" data-i18n="btnCreateSession">Create Session</button>
        <button class="danger" id="eraseSessionBtn" type="button" data-i18n="btnEraseSession">Erase Selected Session</button>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="branchSelect" data-i18n="lblBranch">Tree Branch Node</label>
          <select id="branchSelect" class="mono"></select>
        </div>
        <button class="small" id="switchBranchBtn" type="button" data-i18n="btnSwitchBranch">Switch Branch</button>
      </div>
      <div class="list" id="sessionsList"></div>
    </section>

    <!-- Panel 4: Multi-Turn Governed Agent Chat & Governed Tool Calling -->
    <section class="card span-8" aria-label="Governed Agent Turn Workbench">
      <div class="card-head">
        <h2 id="activeSessionHeading">Active Session: (none selected)</h2>
        <span class="pill" id="activeSessionStatePill">state: --</span>
      </div>
      <div class="chat-box" id="chatStream"></div>
      <div class="tool-checks" aria-label="Governed Module Tools">
        <label><input type="checkbox" class="toolChk" value="echo_governed_module" checked /> echo_governed_module</label>
        <label><input type="checkbox" class="toolChk" value="workspace_search_module" checked /> workspace_search_module</label>
        <label><input type="checkbox" class="toolChk" value="json_policy_eval_module" checked /> json_policy_eval_module</label>
      </div>
      <div class="inline-form">
        <div class="field">
          <label for="turnModelInput" data-i18n="lblModel">Model</label>
          <input id="turnModelInput" class="mono" value="gpt-4o-mini" />
        </div>
        <div class="field">
          <label for="turnWorkOrderInput" data-i18n="lblWorkOrder">Work Order ID</label>
          <input id="turnWorkOrderInput" class="mono" value="wo-ui-1" />
        </div>
        <div class="field">
          <label for="turnMaxTokensInput" data-i18n="lblMaxTokens">Max Tokens</label>
          <input id="turnMaxTokensInput" class="mono" type="number" value="256" min="1" />
        </div>
      </div>
      <div class="field">
        <label for="turnMessageInput" data-i18n="lblPrompt">Prompt Message</label>
        <textarea id="turnMessageInput" rows="2" placeholder="Ask the governed agent to inspect workspace or verify JSON policy..."></textarea>
      </div>
      <div class="actions">
        <button class="primary" id="sendTurnBtn" type="button" data-i18n="btnSendTurn">Send Governed Turn</button>
        <button class="danger" id="stopTurnBtn" type="button" disabled data-i18n="btnStopTurn">Stop Stream</button>
        <label class="inline-check">
          <input type="checkbox" id="streamTurnChk" checked /> <span data-i18n="lblStreamSse">Stream SSE</span>
        </label>
        <span class="row-meta" id="lastTurnMeta"></span>
      </div>
    </section>

    <!-- Panel 5: Tamper-Evident Audit Snapshots & Offline Witness Commands -->
    <section class="card span-12" aria-label="Tamper-Evident Audit Snapshots">
      <div class="card-head">
        <h2 data-i18n="hAudit">Tamper-Evident Audit Snapshots &amp; Offline Go/Python Witness</h2>
        <div class="actions">
          <button class="primary small" id="exportAgentAuditBtn" type="button" data-i18n="btnExportAgent">Export Agent Audit</button>
          <button class="small" id="exportModuleAuditBtn" type="button" data-i18n="btnExportModule">Export Module Audit</button>
          <button class="small" id="downloadAuditBtn" type="button" disabled data-i18n="btnDownloadJson">Download JSON</button>
        </div>
      </div>
      <div class="row-meta" id="auditDigestLine">Snapshot digest: (not exported yet)</div>
      <div class="row-meta" id="witnessCmdLine">Offline Go Witness: cd tools/witness_go &amp;&amp; go run . verify-agent-audit /path/to/agent_audit.json</div>
      <pre class="out" id="auditOutput">Click "Export Agent Audit" or "Export Module Audit" to fetch a tamper-evident snapshot.</pre>
    </section>

    <!-- Panel 6: External Ecosystem Connect (OpenAI SDK & MCP, zero plaintext secrets) -->
    <section class="card span-12" aria-label="External Ecosystem Connect">
      <div class="card-head">
        <h2 data-i18n="hExternal">Connect External Clients (OpenAI SDK &amp; MCP JSON-RPC 2.0)</h2>
        <div class="actions">
          <button class="small" id="probeOpenAiBtn" type="button" data-i18n="btnProbeOpenAi">Probe OpenAI /v1/models</button>
          <button class="small" id="probeMcpBtn" type="button" data-i18n="btnProbeMcp">Probe MCP tools/list</button>
        </div>
      </div>
      <div class="row-meta" data-i18n="externalHint">Read-only snippets derived from current origin &amp; caller IDs (no HMAC/Ed25519 secrets are ever rendered or stored).</div>
      <div class="inline-form">
        <div class="field">
          <label data-i18n="lblOpenAiSnippet">OpenAI-Compatible Gateway Snippet (Python SDK)</label>
          <pre class="out" id="openAiConnectSnippet"></pre>
        </div>
        <div class="field">
          <label data-i18n="lblMcpSnippet">MCP Client Config (stdio + HTTP JSON-RPC 2.0)</label>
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
          description: 'Governed echo verification module.',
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
          container.appendChild(makeEl('div', 'row-meta', 'No agent grants issued yet for this caller.'));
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
          tomb.appendChild(makeEl('div', 'msg-role', 'VERIFIED IMMUTABLE DELETION TOMBSTONE'));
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
        var r = await apiCall('DELETE', '/v1/tenants/' + t + '/agent/sessions/' + sid, { reason: 'workbench-verified-erasure' }, true);
        if (r.ok) {
          toast('Erased session ' + state.activeSessionId + ' (deletion tombstone recorded)');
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
          '# OpenAI-compatible governed gateway (budget governance + RBAC + 3-store audit)\\n' +
          'base_url = ' + JSON.stringify(openAiBase) + '\\n' +
          'api_key  = ' + JSON.stringify(grantId) + '  # Agent grant_id via Authorization: Bearer\\n' +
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

      var UI_STRINGS = {
        en: {
          title: 'Veronica Governed Agent & Operator Workbench',
          subtitle: 'Zero-CDN · Strict CSP · In-Memory Auth Only · Grants, Modules & Erasure Live Control Plane',
          lblTenant: 'Tenant ID',
          lblPrincipal: 'Principal ID',
          lblHmac: 'Optional HMAC Secret (RAM Only, Never Stored)',
          btnConnect: 'Connect / Refresh All',
          btnOpenApi: 'Inspect /openapi.json',
          hModules: 'Governed Modules & Caller RBAC',
          hGrants: 'Agent Grants & Live Remaining Budget',
          hSessions: 'Sessions & Verified Erasure',
          hAudit: 'Tamper-Evident Audit Snapshots & Offline Go/Python Witness',
          hExternal: 'Connect External Clients (OpenAI SDK & MCP JSON-RPC 2.0)',
          btnRefresh: 'Refresh',
          lblGrantId: 'Grant ID',
          lblModels: 'Allowed Models (CSV)',
          lblBudget: 'Budget Tokens',
          lblMaxCall: 'Max / Call',
          btnIssueGrant: 'Issue Grant',
          lblSessionId: 'Session ID',
          lblBoundGrant: 'Bound Grant ID',
          lblSysPrompt: 'System Prompt (Optional)',
          btnCreateSession: 'Create Session',
          btnEraseSession: 'Erase Selected Session',
          lblBranch: 'Tree Branch Node',
          btnSwitchBranch: 'Switch Branch',
          lblModel: 'Model',
          lblWorkOrder: 'Work Order ID',
          lblMaxTokens: 'Max Tokens',
          lblPrompt: 'Prompt Message',
          btnSendTurn: 'Send Governed Turn',
          btnStopTurn: 'Stop Stream',
          lblStreamSse: 'Stream SSE',
          btnExportAgent: 'Export Agent Audit',
          btnExportModule: 'Export Module Audit',
          btnDownloadJson: 'Download JSON',
          btnProbeOpenAi: 'Probe OpenAI /v1/models',
          btnProbeMcp: 'Probe MCP tools/list',
          externalHint: 'Read-only snippets derived from current origin & caller IDs (no HMAC/Ed25519 secrets are ever rendered or stored).',
          lblOpenAiSnippet: 'OpenAI-Compatible Gateway Snippet (Python SDK)',
          lblMcpSnippet: 'MCP Client Config (stdio + HTTP JSON-RPC 2.0)',
          themeSystem: 'System',
          themeLight: 'Light',
          themeDark: 'Dark',
          langBtn: 'EN'
        },
        zh: {
          title: 'Veronica 受治理 Agent 与诊断工作台',
          subtitle: '零 CDN · 严格 CSP · 仅内存态认证 · 授权、受治理模块与会话擦除实时控制面',
          lblTenant: '租户 ID',
          lblPrincipal: '主体 ID',
          lblHmac: '可选 HMAC 密钥（仅内存态，绝不落盘）',
          btnConnect: '连接 / 全部刷新',
          btnOpenApi: '查看 /openapi.json',
          hModules: '受治理模块与当前主体 RBAC',
          hGrants: 'Agent 授权与实时剩余预算',
          hSessions: '会话与安全擦除',
          hAudit: '防篡改审计快照与离线 Go/Python 校验',
          hExternal: '接入外部客户端（OpenAI SDK 与 MCP JSON-RPC 2.0）',
          btnRefresh: '刷新',
          lblGrantId: '授权 ID',
          lblModels: '允许模型列表（逗号分隔）',
          lblBudget: 'Token 预算上限',
          lblMaxCall: '单次上限',
          btnIssueGrant: '签发授权',
          lblSessionId: '会话 ID',
          lblBoundGrant: '绑定授权 ID',
          lblSysPrompt: '系统提示词（可选）',
          btnCreateSession: '创建会话',
          btnEraseSession: '彻底擦除所选会话',
          lblBranch: '树形分支节点',
          btnSwitchBranch: '切换分支',
          lblModel: '模型',
          lblWorkOrder: '工单 ID',
          lblMaxTokens: '最大 Token 数',
          lblPrompt: '输入消息',
          btnSendTurn: '发送受治理轮次',
          btnStopTurn: '停止流式',
          lblStreamSse: 'SSE 流式输出',
          btnExportAgent: '导出 Agent 审计',
          btnExportModule: '导出模块审计',
          btnDownloadJson: '下载 JSON',
          btnProbeOpenAi: '探测 OpenAI /v1/models',
          btnProbeMcp: '探测 MCP tools/list',
          externalHint: '基于当前域名与调用方 ID 生成的只读代码片段（绝不展示或存储任何 HMAC/Ed25519 密钥）。',
          lblOpenAiSnippet: 'OpenAI 兼容网关示例（Python SDK）',
          lblMcpSnippet: 'MCP 客户端配置（stdio + HTTP JSON-RPC 2.0）',
          themeSystem: '跟随系统',
          themeLight: '浅色',
          themeDark: '深色',
          langBtn: '中文'
        }
      };

      var uiLocale = (navigator.language || '').toLowerCase().indexOf('zh') === 0 ? 'zh' : 'en';
      var uiTheme = 'system';

      function applyThemeUi() {
        var root = document.documentElement;
        if (uiTheme === 'system') {
          root.removeAttribute('data-theme');
        } else {
          root.setAttribute('data-theme', uiTheme);
        }
        var dict = UI_STRINGS[uiLocale] || UI_STRINGS.en;
        var label = uiTheme === 'dark' ? dict.themeDark : (uiTheme === 'light' ? dict.themeLight : dict.themeSystem);
        $('themeToggleBtn').textContent = label;
      }

      function applyLocaleUi() {
        var dict = UI_STRINGS[uiLocale] || UI_STRINGS.en;
        document.documentElement.lang = uiLocale === 'zh' ? 'zh-CN' : 'en';
        var nodes = document.querySelectorAll('[data-i18n]');
        for (var i = 0; i < nodes.length; i++) {
          var key = nodes[i].getAttribute('data-i18n');
          if (key && dict[key]) {
            if (key === 'subtitle') {
              clearNode(nodes[i]);
              nodes[i].appendChild(makeEl('span', 'brand-dot', ''));
              nodes[i].appendChild(document.createTextNode(dict[key]));
            } else {
              nodes[i].textContent = dict[key];
            }
          }
        }
        $('langToggleBtn').textContent = dict.langBtn;
        applyThemeUi();
      }

      $('langToggleBtn').addEventListener('click', function () {
        uiLocale = uiLocale === 'zh' ? 'en' : 'zh';
        applyLocaleUi();
      });

      $('themeToggleBtn').addEventListener('click', function () {
        uiTheme = uiTheme === 'system' ? 'light' : (uiTheme === 'light' ? 'dark' : 'system');
        applyThemeUi();
      });

      applyLocaleUi();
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
