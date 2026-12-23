#!/usr/bin/env node
/**
 * One-command local development bootstrap for Veronica Web Studio + Veronica ASGI Runtime.
 *
 * Clearly runs in LOCAL DEVELOPMENT MODE with an ephemeral HMAC secret, temporary data dir,
 * and demo Platform/Tenant RBAC policies. Never writes secrets to the repository and cleans
 * up both child processes and temp files on exit.
 */

import { spawn } from 'node:child_process';
import { createHash, createHmac, randomBytes } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(webDir, '..', '..');

const apiPort = Number(process.env.VERONICA_DEV_API_PORT || '8080');
const webPort = Number(process.env.VERONICA_DEV_WEB_PORT || '3000');
const apiBase = `http://127.0.0.1:${apiPort}`;

function resolvePythonBin() {
  const venvPy = path.join(repoRoot, 'tools', 'runtime', '.venv', 'bin', 'python');
  if (fs.existsSync(venvPy)) return venvPy;
  return process.env.PYTHON || 'python3';
}

function signV2Hmac(secret, method, reqPath, bodyStr, boundHeaders) {
  const ts = String(Math.floor(Date.now() / 1000));
  const nonce = randomBytes(16).toString('hex');
  const bodySha = createHash('sha256').update(Buffer.from(bodyStr, 'utf8')).digest('hex');
  const norm = {};
  for (const [k, v] of Object.entries(boundHeaders)) {
    norm[k.toLowerCase()] = String(v).trim();
  }
  const declared = Object.keys(norm).sort();
  const signedHeaders = declared.join(',');
  const bound = {
    'x-veronica-sig-version': '2',
    'x-veronica-signed-headers': signedHeaders,
    ...norm,
  };
  const lines = [
    'veronica-hmac-req-v2',
    method.toUpperCase(),
    reqPath,
    ts,
    nonce,
    bodySha,
    ...Object.keys(bound)
      .sort()
      .map((k) => `${k}:${bound[k]}`),
  ];
  const sig = createHmac('sha256', Buffer.from(secret, 'utf8'))
    .update(Buffer.from(lines.join('\n'), 'utf8'))
    .digest('hex');
  return {
    'X-Veronica-Sig-Version': '2',
    'X-Veronica-Signed-Headers': signedHeaders,
    'X-Veronica-Timestamp': ts,
    'X-Veronica-Nonce': nonce,
    'X-Veronica-Signature': `sha256:${sig}`,
    ...boundHeaders,
  };
}

async function waitForHealth(timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${apiBase}/health`);
      if (res.ok) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for Veronica runtime at ${apiBase}/health`);
}

async function signedPost(secret, reqPath, bodyObj, boundHeaders) {
  const bodyStr = JSON.stringify(bodyObj);
  const headers = {
    ...signV2Hmac(secret, 'POST', reqPath, bodyStr, boundHeaders),
    'Content-Type': 'application/json; charset=utf-8',
  };
  const res = await fetch(`${apiBase}${reqPath}`, { method: 'POST', headers, body: bodyStr });
  if (!res.ok) {
    const txt = await res.text();
    throw new Error(`Bootstrap seed failed ${reqPath} (${res.status}): ${txt}`);
  }
}

async function main() {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'veronica-studio-dev-'));
  const dataDir = path.join(tmpDir, 'data');
  fs.mkdirSync(dataDir, { recursive: true });

  const hmacSecret = `dev-ephemeral-${randomBytes(24).toString('hex')}`;
  const sessionSecret = `dev-session-${randomBytes(24).toString('hex')}`;

  const tenantRbacPath = path.join(tmpDir, 'tenant_rbac.json');
  fs.writeFileSync(
    tenantRbacPath,
    JSON.stringify(
      {
        format: 'veronica-rbac-policy-v1',
        tenants: {
          acme: {
            'plat-admin': ['tenant_admin'],
            alice: ['tenant_admin'],
            bob: ['agent_operator'],
            carol: ['auditor'],
          },
        },
      },
      null,
      2,
    ),
  );

  const platformPolicyPath = path.join(tmpDir, 'platform_rbac.json');
  fs.writeFileSync(
    platformPolicyPath,
    JSON.stringify(
      {
        format: 'veronica-platform-admin-policy-v1',
        principals: {
          'plat-admin': ['platform_admin'],
        },
      },
      null,
      2,
    ),
  );

  const pythonBin = resolvePythonBin();
  const children = [];

  const cleanup = () => {
    for (const child of children) {
      if (!child.killed) {
        try {
          child.kill('SIGTERM');
        } catch {
          // ignore
        }
      }
    }
    try {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    } catch {
      // ignore
    }
  };

  process.on('SIGINT', () => {
    cleanup();
    process.exit(0);
  });
  process.on('SIGTERM', () => {
    cleanup();
    process.exit(0);
  });

  console.log(`[bootstrap] Starting Veronica ASGI runtime on ${apiBase} using ${pythonBin}...`);
  const useAsgi = fs.existsSync(path.join(repoRoot, 'tools', 'runtime', '.venv', 'bin', 'python'));
  const apiArgs = useAsgi
    ? [
        '-B',
        '-m',
        'veronica.cli',
        'serve-asgi',
        '--data-dir',
        dataDir,
        '--host',
        '127.0.0.1',
        '--port',
        String(apiPort),
        '--require-hmac',
        '--rbac-policy-file',
        tenantRbacPath,
        '--platform-admin-policy-file',
        platformPolicyPath,
      ]
    : [
        '-B',
        '-m',
        'veronica.cli',
        'serve-multitenant',
        '--data-dir',
        dataDir,
        '--host',
        '127.0.0.1',
        '--port',
        String(apiPort),
        '--require-hmac',
        '--rbac-policy-file',
        tenantRbacPath,
        '--platform-admin-policy-file',
        platformPolicyPath,
      ];

  const apiProc = spawn(pythonBin, apiArgs, {
    cwd: repoRoot,
    env: {
      ...process.env,
      PYTHONPATH: path.join(repoRoot, 'src'),
      PYTHONDONTWRITEBYTECODE: '1',
      VERONICA_INTERSERVICE_SECRET: hmacSecret,
    },
    stdio: 'inherit',
  });
  children.push(apiProc);

  await waitForHealth();
  console.log('[bootstrap] Seeding demo tenant (acme), B08 modules, and BP03 starter grants...');

  await signedPost(
    hmacSecret,
    '/v1/platform/tenants',
    {
      tenant_id: 'acme',
      display_name: 'Acme Enterprise Demo',
      metadata: { region: 'local', plan: 'prototype', labels: { env: 'dev' } },
      quota: { max_active_streams: 16 },
    },
    { 'X-Veronica-Principal-Id': 'plat-admin' },
  );

  for (const mod of [
    'echo_governed_module',
    'audit_summary_module',
    'json_policy_eval_module',
    'workspace_search_module',
  ]) {
    await signedPost(
      hmacSecret,
      `/v1/tenants/acme/modules/${mod}/admit`,
      {},
      { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    );
  }

  const hasLiveDeepSeek = Boolean(process.env.DEEPSEEK_API_KEY && process.env.DEEPSEEK_API_KEY.trim());
  const defaultAllowedModels = hasLiveDeepSeek
    ? ['deepseek-chat', 'deepseek-reasoner', 'gpt-4o-mini', 'jev-arbiter-v1', 'vision-pro-v1', 'imagen-studio-v1']
    : ['gpt-4o-mini', 'deepseek-chat', 'jev-arbiter-v1', 'vision-pro-v1', 'imagen-studio-v1'];

  for (const [grantId, principal] of [
    ['grant-plat-admin', 'plat-admin'],
    ['grant-alice', 'alice'],
    ['grant-bob', 'bob'],
  ]) {
    await signedPost(
      hmacSecret,
      '/v1/tenants/acme/agent/grants',
      {
        grant_id: grantId,
        principal_id: principal,
        allowed_models: defaultAllowedModels,
        budget_token_limit: hasLiveDeepSeek ? 5000000 : 20000,
        max_tokens_per_call: hasLiveDeepSeek ? 32768 : 8192,
      },
      { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    );
  }

  console.log('[bootstrap] Seeding demo model providers and role-based model offerings...');
  const stubModels = hasLiveDeepSeek
    ? ['gpt-4o-mini', 'jev-arbiter-v1', 'vision-pro-v1', 'imagen-studio-v1']
    : ['gpt-4o-mini', 'deepseek-chat', 'jev-arbiter-v1', 'vision-pro-v1', 'imagen-studio-v1'];
  await signedPost(
    hmacSecret,
    '/v1/platform/providers',
    {
      provider_id: 'demo-stub-primary',
      display_name: 'Veronica Local Deterministic Stub',
      provider_kind: 'stub',
      models: stubModels,
      enabled: true,
    },
    { 'X-Veronica-Principal-Id': 'plat-admin' },
  );

  if (hasLiveDeepSeek) {
    console.log('[bootstrap] Detected DEEPSEEK_API_KEY in env -> registering live DeepSeek provider...');
    await signedPost(
      hmacSecret,
      '/v1/platform/providers',
      {
        provider_id: 'deepseek-official',
        display_name: 'DeepSeek Official API',
        provider_kind: 'openai_compat',
        base_url: 'https://api.deepseek.com/v1',
        api_key_env_var: 'DEEPSEEK_API_KEY',
        models: ['deepseek-chat', 'deepseek-reasoner'],
        enabled: true,
      },
      { 'X-Veronica-Principal-Id': 'plat-admin' },
    );
  }

  const seededOfferings = [
    ...(hasLiveDeepSeek
      ? [
          {
            offering_id: 'off-deepseek-chat-live',
            provider_id: 'deepseek-official',
            model_id: 'deepseek-chat',
            display_name: 'DeepSeek Chat (Live)',
            model_role: 'text_chat',
            priority: 1,
            context_window: 64000,
            tier: 'balanced',
            cost_per_1k_tokens: 0.0004,
            latency_ms_p50: 850,
          },
          {
            offering_id: 'off-deepseek-reasoner-live',
            provider_id: 'deepseek-official',
            model_id: 'deepseek-reasoner',
            display_name: 'DeepSeek Reasoner (Live)',
            model_role: 'text_chat',
            priority: 5,
            context_window: 64000,
            tier: 'frontier',
            cost_per_1k_tokens: 0.002,
            latency_ms_p50: 1800,
          },
        ]
      : [
          {
            offering_id: 'off-deepseek-chat-fallback',
            provider_id: 'demo-stub-primary',
            model_id: 'deepseek-chat',
            display_name: 'DeepSeek Chat Economy Fallback',
            model_role: 'text_chat',
            priority: 20,
            context_window: 64000,
            tier: 'economy',
            cost_per_1k_tokens: 0.0004,
            latency_ms_p50: 260,
          },
        ]),
    {
      offering_id: 'off-gpt4o-mini-chat',
      provider_id: 'demo-stub-primary',
      model_id: 'gpt-4o-mini',
      display_name: 'GPT-4o Mini Primary Chat',
      model_role: 'text_chat',
      priority: 10,
      context_window: 128000,
      tier: 'balanced',
      cost_per_1k_tokens: 0.0015,
      latency_ms_p50: 380,
    },
    {
      offering_id: 'off-vision-pro',
      provider_id: 'demo-stub-primary',
      model_id: 'vision-pro-v1',
      display_name: 'Vision Pro Multimodal Reader',
      model_role: 'vision_understand',
      priority: 10,
      context_window: 128000,
      tier: 'frontier',
      cost_per_1k_tokens: 0.006,
      latency_ms_p50: 820,
    },
    {
      offering_id: 'off-jev-arbiter',
      provider_id: 'demo-stub-primary',
      model_id: 'jev-arbiter-v1',
      display_name: 'JEV Deterministic Judge Arbiter',
      model_role: 'judge_arbiter',
      priority: 10,
      context_window: 64000,
      tier: 'frontier',
      cost_per_1k_tokens: 0.005,
      latency_ms_p50: 640,
      allow_tool_calls: false,
    },
    {
      offering_id: 'off-imagen-studio',
      provider_id: 'demo-stub-primary',
      model_id: 'imagen-studio-v1',
      display_name: 'Imagen Studio Asset Generator',
      model_role: 'image_generation',
      priority: 10,
      context_window: 8192,
      tier: 'balanced',
      cost_per_1k_tokens: 0.02,
      latency_ms_p50: 2400,
      allow_tool_calls: false,
    },
  ];
  for (const offering of seededOfferings) {
    await signedPost(
      hmacSecret,
      '/v1/platform/model-offerings',
      offering,
      { 'X-Veronica-Principal-Id': 'plat-admin' },
    );
  }

  for (const rule of [
    {
      rule_id: 'rule-compliance-judge',
      display_name: 'Compliance Evaluation -> Judge Arbiter (Sync)',
      description: 'Route sync compliance_eval tasks to judge_arbiter with strict tool-free structured output',
      priority: 10,
      match: { task_tag: 'compliance_eval', execution_surface: 'sync' },
      target_model_role: 'judge_arbiter',
      selection_strategy: 'priority',
    },
    {
      rule_id: 'rule-deep-analysis',
      display_name: 'Deep Analysis -> Highest Capacity Chat',
      description: 'Route deep_analysis tasks to the highest-capacity SSE-compatible text_chat offering',
      priority: 15,
      match: { task_tag: 'deep_analysis' },
      target_model_role: 'text_chat',
      selection_strategy: 'highest_capacity',
    },
    {
      rule_id: 'rule-fast-triage',
      display_name: 'Fast Triage -> Lowest Latency Chat',
      description: 'Route fast_triage tasks to the lowest P50 latency text_chat offering',
      priority: 20,
      match: { task_tag: 'fast_triage' },
      target_model_role: 'text_chat',
      selection_strategy: 'lowest_latency',
    },
    {
      rule_id: 'rule-long-context',
      display_name: 'Long Prompt -> Highest Capacity',
      description: 'Route prompts >= 4000 chars to the highest-capacity context window offering',
      priority: 30,
      match: { min_prompt_chars: 4000 },
      target_model_role: 'text_chat',
      selection_strategy: 'highest_capacity',
      min_context_window: 100000,
    },
    {
      rule_id: 'rule-default-chat',
      display_name: 'Default Catch-All -> Lowest Cost Chat',
      description: 'Fallback deterministic rule for auto_route traffic without specialized predicates',
      priority: 1000,
      match: {},
      target_model_role: 'text_chat',
      selection_strategy: 'lowest_cost',
    },
  ]) {
    await signedPost(
      hmacSecret,
      '/v1/platform/routing-rules',
      rule,
      { 'X-Veronica-Principal-Id': 'plat-admin' },
    );
  }

  console.log(`[bootstrap] Starting Veronica Web Studio on http://127.0.0.1:${webPort} (DEV MODE)...`);
  console.log('------------------------------------------------------------------------');
  console.log(`  Web Studio URL : http://127.0.0.1:${webPort}`);
  console.log(`  Veronica API   : ${apiBase}  (zero-CDN workbench: ${apiBase}/ui)`);
  console.log('  Demo Personas  : plat-admin (Platform+Tenant), alice (Tenant Admin),');
  console.log('                   bob (Agent Operator), carol (Read-Only Auditor)');
  console.log('  NOTE: Ephemeral LOCAL DEV MODE — Press Ctrl+C to stop and clean up.');
  console.log('------------------------------------------------------------------------');

  const webProc = spawn('pnpm', ['exec', 'next', 'dev', '--hostname', '127.0.0.1', '--port', String(webPort)], {
    cwd: webDir,
    env: {
      ...process.env,
      VERONICA_API_BASE_URL: apiBase,
      VERONICA_INTERSERVICE_SECRET: hmacSecret,
      STUDIO_SESSION_SECRET: sessionSecret,
      STUDIO_AUTH_MODE: 'local-dev',
      STUDIO_ALLOW_INSECURE_HTTP_COOKIE: '1',
    },
    stdio: 'inherit',
  });
  children.push(webProc);

  webProc.on('exit', (code) => {
    cleanup();
    process.exit(code ?? 0);
  });
}

main().catch((err) => {
  console.error('[bootstrap] Fatal error:', err);
  process.exit(1);
});
