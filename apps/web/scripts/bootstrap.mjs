#!/usr/bin/env node
/**
 * One-command local development bootstrap for Veronica Web Studio + Veronica ASGI Runtime.
 *
 * Clearly runs in LOCAL DEVELOPMENT MODE with an ephemeral HMAC secret, temporary data dir,
 * and demo Platform/Tenant RBAC policies. Never writes secrets to the repository and cleans
 * up both child processes and temp files on exit.
 */

import { execFileSync, spawn } from 'node:child_process';
import { createHash, createHmac, randomBytes } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const webDir = path.resolve(__dirname, '..');
const repoRoot = path.resolve(webDir, '..', '..');

const cliArgs = new Set(process.argv.slice(2));
const withSandbox =
  cliArgs.has('--with-sandbox') ||
  process.env.VERONICA_DEV_WITH_SANDBOX === '1' ||
  process.env.VERONICA_DEV_WITH_SANDBOX === 'true';
const explicitNoOffice =
  cliArgs.has('--no-office') ||
  process.env.VERONICA_DEV_NO_OFFICE === '1' ||
  process.env.VERONICA_DEV_NO_OFFICE === 'true';
const explicitWithOffice =
  cliArgs.has('--with-office') ||
  process.env.VERONICA_DEV_WITH_OFFICE === '1' ||
  process.env.VERONICA_DEV_WITH_OFFICE === 'true';
const preflightOnly = cliArgs.has('--preflight-only');
const apiPort = Number(process.env.VERONICA_DEV_API_PORT || '8080');
const webPort = Number(process.env.VERONICA_DEV_WEB_PORT || '3000');
const sandboxPort = Number(process.env.VERONICA_DEV_SANDBOX_PORT || '8081');
const sandboxLivePort = Number(process.env.VERONICA_DEV_SANDBOX_LIVE_PORT || '8086');
const officePort = Number(process.env.VERONICA_DEV_OFFICE_PORT || '9980');
const officeImage = process.env.VERONICA_DEV_OFFICE_IMAGE || 'collabora/code:24.04.13.3.1';
const apiBase = `http://127.0.0.1:${apiPort}`;
const sandboxBase = `http://127.0.0.1:${sandboxPort}`;
const officeBase = `http://127.0.0.1:${officePort}`;
const officePublicOrigin = `http://localhost:${officePort}`;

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

function hasLocalDockerImage(imageName, dockerHost) {
  try {
    execFileSync('docker', ['image', 'inspect', imageName], {
      env: { ...process.env, ...(dockerHost ? { DOCKER_HOST: dockerHost } : {}) },
      stdio: 'ignore',
    });
    return true;
  } catch {
    return false;
  }
}

async function waitForOfficeReady(timeoutMs = 45000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${officeBase}/hosting/discovery`);
      if (res.ok) {
        const body = await res.text();
        if (body.includes('wopi-discovery') || body.includes('<action')) {
          return true;
        }
      }
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  return false;
}

async function signedPost(secret, reqPath, bodyObj, boundHeaders, { allowConflict = false } = {}) {
  return signedRequest(secret, 'POST', reqPath, bodyObj, boundHeaders, { allowConflict });
}

async function signedPut(secret, reqPath, bodyObj, boundHeaders, { allowConflict = false } = {}) {
  return signedRequest(secret, 'PUT', reqPath, bodyObj, boundHeaders, { allowConflict });
}

async function signedRequest(secret, method, reqPath, bodyObj, boundHeaders, { allowConflict = false } = {}) {
  const bodyStr = JSON.stringify(bodyObj);
  const headers = {
    ...signV2Hmac(secret, method, reqPath, bodyStr, boundHeaders),
    'Content-Type': 'application/json; charset=utf-8',
  };
  const res = await fetch(`${apiBase}${reqPath}`, { method, headers, body: bodyStr });
  if (allowConflict && res.status === 409) return;
  if (!res.ok) {
    const txt = await res.text();
    if (allowConflict && res.status === 400 && /conflict|already[_ -]?exists|duplicate/i.test(txt)) {
      return;
    }
    throw new Error(`Bootstrap seed failed ${method} ${reqPath} (${res.status}): ${txt}`);
  }
}

function resolveDockerHost() {
  if (process.env.DOCKER_HOST && process.env.DOCKER_HOST.trim()) {
    return process.env.DOCKER_HOST.trim();
  }
  try {
    const out = execFileSync('docker', ['context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'], {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    if (out) return out;
  } catch {
    // fallback below
  }
  if (!fs.existsSync('/var/run/docker.sock')) {
    const macSock = path.join(os.homedir(), '.docker', 'run', 'docker.sock');
    if (fs.existsSync(macSock)) return `unix://${macSock}`;
  }
  return '';
}

function checkDockerImage(image) {
  try {
    execFileSync('docker', ['image', 'inspect', image], { stdio: 'ignore' });
    return true;
  } catch {
    return false;
  }
}

function resolveSandboxBinary(workDir) {
  if (process.env.VERONICA_SANDBOX_BIN && fs.existsSync(process.env.VERONICA_SANDBOX_BIN)) {
    return process.env.VERONICA_SANDBOX_BIN;
  }
  const siblingRepo = path.resolve(repoRoot, '..', 'sandbox');
  const builtBin = path.join(workDir, 'sandbox-bin');
  if (fs.existsSync(builtBin)) return builtBin;
  if (fs.existsSync(path.join(siblingRepo, 'go.mod'))) {
    console.log(`[bootstrap] Building shell-echo/sandbox binary from ${siblingRepo}...`);
    execFileSync('go', ['build', '-o', builtBin, '.'], { cwd: siblingRepo, stdio: 'inherit' });
    return builtBin;
  }
  throw new Error(
    'Sandbox binary not found. Set VERONICA_SANDBOX_BIN or place the sandbox repository at ../sandbox.',
  );
}

function preflightSandboxEnvironment({ dryRun = false } = {}) {
  try {
    execFileSync('docker', ['info'], { stdio: 'ignore' });
  } catch {
    throw new Error('Docker daemon is not reachable. Start Docker Desktop / dockerd before running with --with-sandbox.');
  }
  const fullImage =
    process.env.VERONICA_SANDBOX_FULL_IMAGE ||
    (checkDockerImage('sandbox/full:veronica') ? 'sandbox/full:veronica' : 'sandbox/full:local');
  const codingImage = process.env.VERONICA_SANDBOX_CODING_IMAGE || 'sandbox/coding-dev:local';
  const officeImage =
    process.env.VERONICA_SANDBOX_OFFICE_IMAGE ||
    (checkDockerImage('sandbox/office:veronica') ? 'sandbox/office:veronica' : 'sandbox/office:local');
  const browserImage =
    process.env.VERONICA_SANDBOX_BROWSER_IMAGE ||
    (checkDockerImage('sandbox/browser:veronica') ? 'sandbox/browser:veronica' : 'sandbox/browser:local');
  const egressImage = process.env.VERONICA_SANDBOX_EGRESS_IMAGE || 'sandbox/egress-gateway:local';

  // Minimal startup only requires lightweight coding + egress-gateway; heavier capabilities
  // (`office`, `full`, `browser`) are dynamically loaded on demand when their images are present.
  const missing = [codingImage, egressImage].filter((img) => !checkDockerImage(img));
  if (missing.length > 0) {
    throw new Error(
      `Missing required Docker images: ${missing.join(', ')}. Build profiles/coding-dev and profiles/egress-gateway in ../sandbox first.`,
    );
  }
  const hasOfficeImage = checkDockerImage(officeImage);
  const hasFullImage = checkDockerImage(fullImage);
  const hasBrowserImage = checkDockerImage(browserImage);
  const uplinkNet = process.env.VERONICA_SANDBOX_UPLINK_NETWORK || 'veronica-uplink';
  let uplinkNetworkExists = true;
  try {
    execFileSync('docker', ['network', 'inspect', uplinkNet], { stdio: 'ignore' });
  } catch {
    uplinkNetworkExists = false;
    if (!dryRun) {
      console.log(`[bootstrap] Creating Docker uplink network "${uplinkNet}"...`);
      execFileSync('docker', ['network', 'create', uplinkNet], { stdio: 'inherit' });
      uplinkNetworkExists = true;
    }
  }
  return {
    fullImage,
    codingImage,
    officeImage,
    browserImage,
    egressImage,
    hasOfficeImage,
    hasFullImage,
    hasBrowserImage,
    uplinkNet,
    uplinkNetworkExists,
  };
}

async function waitForSandboxReady(token, timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${sandboxBase}/composable/capabilities`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const body = await res.json();
        const caps = Array.isArray(body?.data) ? body.data : Array.isArray(body) ? body : [];
        const codingCap = caps.find((c) => c && c.id === 'coding');
        if (!codingCap) {
          throw new Error('Sandbox preflight failed: minimal "coding" capability is not registered.');
        }
        return caps;
      }
    } catch (err) {
      if (err instanceof Error && err.message.startsWith('Sandbox preflight failed')) {
        throw err;
      }
    }
    await new Promise((r) => setTimeout(r, 300));
  }
  throw new Error(`Timed out waiting for Sandbox API at ${sandboxBase}/composable/capabilities`);
}

const OFFICE_MANIFEST_DEFAULT_IMAGE = 'sandbox/office:local';
const WORKLOAD_USER_RE = /^([1-9][0-9]{0,9}):([1-9][0-9]{0,9})$/;
const MAX_POSIX_ID = 2147483647;
const MACOS_ROOT_SYMLINK_TARGETS = new Map([
  ['/var', '/private/var'],
  ['/tmp', '/private/tmp'],
]);

export function assertNoSymlinksInPluginsPath(rawPluginsDir) {
  const absDir = path.resolve(String(rawPluginsDir || ''));
  if (!absDir || !fs.existsSync(absDir)) {
    throw new Error(`Sandbox plugins_dir does not exist: ${absDir}`);
  }
  // Check every path component from root down to plugins_dir (matching sandbox LoadDir: exempt only macOS /var -> /private/var and /tmp -> /private/tmp).
  const parts = absDir.split(path.sep).filter(Boolean);
  let cur = path.sep;
  for (const part of parts) {
    cur = path.join(cur, part);
    const st = fs.lstatSync(cur);
    if (st.isSymbolicLink()) {
      const allowedTarget = process.platform === 'darwin' ? MACOS_ROOT_SYMLINK_TARGETS.get(cur) : undefined;
      if (allowedTarget && path.resolve(path.dirname(cur), fs.readlinkSync(cur)) === allowedTarget) {
        continue;
      }
      throw new Error(`Sandbox plugins_dir contains disallowed symlink component: ${cur}`);
    }
  }
  const dirStat = fs.lstatSync(absDir);
  if (!dirStat.isDirectory()) {
    throw new Error(`Sandbox plugins_dir must be a directory: ${absDir}`);
  }
  // Verify zero symlinks FIRST (including hidden top-level entries), matching sandbox capabilities.LoadDir().
  const walk = (dir, isTopLevel) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      const st = fs.lstatSync(full);
      if (st.isSymbolicLink()) {
        throw new Error(`Sandbox plugins_dir contains disallowed symlink: ${full}`);
      }
      if (isTopLevel && entry.name.startsWith('.')) continue;
      if (st.isDirectory()) {
        walk(full, false);
      } else if (isTopLevel) {
        const lower = entry.name.toLowerCase();
        if (!lower.endsWith('.yaml') && !lower.endsWith('.yml') && !lower.endsWith('.json')) {
          throw new Error(`Sandbox plugins_dir top-level contains non-manifest file: ${full}`);
        }
      }
    }
  };
  walk(absDir, true);
  return absDir;
}

export function validateComposableSandboxConfig({
  workloadUser,
  workspaceStorageMode = 'posix',
  processEuid,
}) {
  const mode = String(workspaceStorageMode || 'posix').trim().toLowerCase();
  if (mode === 's3') {
    throw new Error(
      'Invalid sandbox workspace_storage.mode="s3": Composable mode forbids s3 storage (use "posix" or "docker_volume").',
    );
  }
  if (mode !== 'posix' && mode !== 'docker_volume') {
    throw new Error(
      `Invalid sandbox workspace_storage.mode=${JSON.stringify(mode)}: expected "posix" or "docker_volume".`,
    );
  }
  const userStr = String(workloadUser || '').trim();
  const match = WORKLOAD_USER_RE.exec(userStr);
  if (!match) {
    throw new Error(
      `Invalid sandbox workload user ${JSON.stringify(userStr)}: must be "<uid>:<gid>" with uid > 0 and gid > 0.`,
    );
  }
  const uid = Number.parseInt(match[1], 10);
  const gid = Number.parseInt(match[2], 10);
  if (
    !Number.isInteger(uid) ||
    !Number.isInteger(gid) ||
    uid <= 0 ||
    gid <= 0 ||
    uid > MAX_POSIX_ID ||
    gid > MAX_POSIX_ID
  ) {
    throw new Error(
      `Invalid sandbox workload user ${JSON.stringify(userStr)}: uid and gid must be in 1..${MAX_POSIX_ID}.`,
    );
  }
  if (mode === 'posix' && typeof processEuid === 'number') {
    if (!Number.isInteger(processEuid) || processEuid <= 0) {
      throw new Error(
        `Invalid sandbox serve process euid ${String(processEuid)} for POSIX workspace storage: must be > 0.`,
      );
    }
    if (uid !== processEuid) {
      throw new Error(
        `POSIX workspace storage requires workload user UID (${uid}) to match sandbox serve process euid (${processEuid}).`,
      );
    }
  }
  return { workloadUser: `${uid}:${gid}`, uid, gid, workspaceStorageMode: mode };
}

export function appendEnabledPlugins(existingPlugins, pluginId) {
  const result = [];
  for (const raw of existingPlugins || []) {
    const trimmed = String(raw || '').trim();
    if (trimmed && !result.includes(trimmed)) {
      result.push(trimmed);
    }
  }
  const target = String(pluginId || '').trim();
  if (target && !result.includes(target)) {
    result.push(target);
  }
  return result;
}

export function buildSandboxDevToml({
  authPath,
  statePath,
  wsRoot,
  images,
  pluginsDir,
  enableOfficePlugin,
  existingEnabledPlugins = [],
  workloadUser,
  workspaceStorageMode = 'posix',
  processEuid,
  allowedOrigins,
  apiPort = sandboxPort,
  livePort = sandboxLivePort,
  slotIdleTtlSeconds,
}) {
  const validated = validateComposableSandboxConfig({
    workloadUser,
    workspaceStorageMode,
    processEuid,
  });
  const officeEnabled =
    typeof enableOfficePlugin === 'boolean'
      ? Boolean(enableOfficePlugin && pluginsDir)
      : Boolean(pluginsDir && images.hasOfficeImage !== false);
  const enabledPlugins = officeEnabled
    ? appendEnabledPlugins(existingEnabledPlugins, 'office')
    : appendEnabledPlugins(existingEnabledPlugins, '');
  const enableFullComposite = Boolean(images.hasFullImage && images.hasBrowserImage);
  const needsOfficeImageOverride = Boolean(
    officeEnabled &&
      images.officeImage &&
      String(images.officeImage).trim() !== OFFICE_MANIFEST_DEFAULT_IMAGE,
  );
  const rawTtl =
    slotIdleTtlSeconds !== undefined
      ? String(slotIdleTtlSeconds).trim()
      : (
          process.env.VERONICA_SANDBOX_SLOT_IDLE_TTL_SECONDS ||
          process.env.VERONICA_SANDBOX_OFFICE_IDLE_TTL_SECONDS ||
          '600'
        ).trim();
  const parsedTtl = /^\d+$/.test(rawTtl) ? Number.parseInt(rawTtl, 10) : 600;
  const safeTtl = Number.isInteger(parsedTtl) && parsedTtl >= 30 && parsedTtl <= 86400 ? parsedTtl : 600;

  return [
    '[application]',
    'name = "sandbox"',
    'mode = "development"',
    '',
    '[server.api]',
    'host = "127.0.0.1"',
    `port = ${apiPort}`,
    '',
    '[server.api_auth]',
    'mode = "bearer_file"',
    `credentials_file = ${JSON.stringify(authPath)}`,
    '',
    '[repository]',
    'driver = "file"',
    '',
    '[repository.file]',
    `path = ${JSON.stringify(statePath)}`,
    '',
    '[runtime]',
    'driver = "docker"',
    '',
    '[runtime.docker]',
    `image = ${JSON.stringify(images.codingImage)}`,
    'pull_policy = "never"',
    'memory_bytes = 1073741824',
    'nano_cpus = 2000000000',
    'pids_limit = 512',
    'operation_timeout_seconds = 30',
    'pull_timeout_seconds = 120',
    'stop_timeout_seconds = 5',
    `user = ${JSON.stringify(validated.workloadUser)}`,
    'command = ["/bin/sh", "-c", "trap \'exit 0\' TERM INT; while :; do sleep 3600 & wait $!; done"]',
    'namespace = "veronica-local"',
    'controller_id = "veronica-local-dev"',
    '',
    '[runtime.docker.workspace_storage]',
    `mode = ${JSON.stringify(validated.workspaceStorageMode)}`,
    ...(validated.workspaceStorageMode === 'posix'
      ? [
          '',
          '[runtime.docker.workspace_storage.posix]',
          `root = ${JSON.stringify(wsRoot)}`,
          'require_mount = false',
        ]
      : []),
    '',
    '[composable]',
    'enabled = true',
    `default_workload_user = ${JSON.stringify(validated.workloadUser)}`,
    ...(pluginsDir ? [`plugins_dir = ${JSON.stringify(pluginsDir)}`] : []),
    ...(pluginsDir && enabledPlugins.length > 0 ? [`enabled_plugins = ${JSON.stringify(enabledPlugins)}`] : []),
    'max_total_slots = 16',
    'max_total_memory_bytes = 17179869184',
    // Global idle detach TTL for all unprotected non-`coding` capability slots (strict positive integer 30..86400s).
    'max_workspace_slots = 4',
    'max_workspace_memory_bytes = 6442450944',
    `slot_idle_ttl_seconds = ${safeTtl}`,
    'slot_idle_protected_capabilities = ["coding"]',
    '',
    '[composable.egress_gateway]',
    'enabled = true',
    `image = ${JSON.stringify(images.egressImage)}`,
    `uplink_network = ${JSON.stringify(images.uplinkNet)}`,
    'supernet = "10.220.0.0/16"',
    'drain_timeout_seconds = 3',
    'memory_bytes = 67108864',
    'nano_cpus = 500000000',
    'pids_limit = 128',
    '',
    '[composable.network_policies.public-web]',
    'mode = "public_web"',
    'allowed_ports = [80, 443]',
    'allow_redirects = true',
    'max_response_bytes = 33554432',
    'timeout_seconds = 30',
    '',
    '[composable.live]',
    'enabled = true',
    'rfb_enabled = true',
    'webrtc_enabled = true',
    'host = "127.0.0.1"',
    `port = ${livePort}`,
    `allowed_origins = ${JSON.stringify(allowedOrigins)}`,
    'ticket_ttl_seconds = 60',
    'control_lease_ttl_seconds = 30',
    'max_connections_per_slot = 8',
    'max_total_connections = 64',
    'idle_timeout_seconds = 120',
    '',
    '[composable.frame_capture]',
    'enabled = true',
    'max_fps_per_slot = 2',
    'max_concurrent_per_tenant = 4',
    'max_concurrent_global = 8',
    'default_max_width = 1280',
    'max_frame_bytes = 2097152',
    'timeout_seconds = 10',
    '',
    '[composable.recording]',
    'enabled = true',
    '',
    '[capabilities.coding]',
    `image = ${JSON.stringify(images.codingImage)}`,
    'enabled = true',
    `user = ${JSON.stringify(validated.workloadUser)}`,
    'warm_min_ready = 0',
    'warm_max_idle = 0',
    '',
    // Enable/disable external plugins strictly via [composable].enabled_plugins.
    // Never set enabled/user/lifecycle/env/tmpfs here; only override `image` when switching image ref/digest.
    ...(needsOfficeImageOverride
      ? [
          '[capabilities.office]',
          `image = ${JSON.stringify(images.officeImage)}`,
          '',
        ]
      : []),
    ...(images.hasBrowserImage
      ? [
          '[capabilities.browser]',
          `image = ${JSON.stringify(images.browserImage)}`,
          'enabled = true',
          `user = ${JSON.stringify(validated.workloadUser)}`,
          'warm_min_ready = 0',
          'warm_max_idle = 0',
          'idle_detach_ttl_seconds = 600',
          '',
        ]
      : []),
    ...(enableFullComposite
      ? [
          '[capabilities.desktop]',
          'enabled = true',
          'warm_min_ready = 0',
          'warm_max_idle = 0',
          'idle_detach_ttl_seconds = 600',
          '',
          '[capabilities.full]',
          'enabled = true',
          `image = ${JSON.stringify(images.fullImage)}`,
          `user = ${JSON.stringify(validated.workloadUser)}`,
          'workspace_mount_mode = "rw"',
          'memory_bytes = 2147483648',
          'env = { FULL_ENABLE_X11 = "1", FULL_ENABLE_CDP = "1", FULL_SCREEN = "1280x800x24" }',
          'warm_min_ready = 0',
          'warm_max_idle = 0',
          'idle_detach_ttl_seconds = 600',
          '',
        ]
      : []),
  ].join('\n');
}

function writeSandboxDevConfig(sbDir, images, token) {
  fs.mkdirSync(path.join(sbDir, 'state'), { recursive: true });
  fs.mkdirSync(path.join(sbDir, 'workspaces'), { recursive: true });
  const authPath = path.join(sbDir, 'auth.json');
  const tokenSha = createHash('sha256').update(Buffer.from(token, 'utf8')).digest('hex');
  fs.writeFileSync(
    authPath,
    JSON.stringify(
      {
        version: 1,
        principals: [
          {
            subject: 'veronica-local',
            tenant_id: 'veronica-local',
            token_sha256: tokenSha,
            scopes: ['instances:admin', 'composable:read', 'composable:rw', 'composable:grant', 'composable:metering'],
          },
        ],
      },
      null,
      2,
    ),
    { mode: 0o600 },
  );

  const processEuid =
    typeof process.geteuid === 'function'
      ? process.geteuid()
      : typeof process.getuid === 'function'
        ? process.getuid()
        : 1000;
  const processEgid =
    typeof process.getegid === 'function'
      ? process.getegid()
      : typeof process.getgid === 'function'
        ? process.getgid()
        : 1000;
  const workloadUser = process.env.VERONICA_SANDBOX_USER || `${processEuid}:${processEgid}`;
  const workspaceStorageMode = process.env.VERONICA_SANDBOX_WORKSPACE_STORAGE_MODE || 'posix';
  const existingEnabledPlugins = String(process.env.VERONICA_SANDBOX_ENABLED_PLUGINS || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
  const statePath = path.join(sbDir, 'state', 'instances.json');
  const wsRoot = path.join(sbDir, 'workspaces');
  const allowedOrigins = Array.from(
    new Set([`http://127.0.0.1:${webPort}`, `http://localhost:${webPort}`]),
  );
  const rawPluginsDir = path.join(repoRoot, 'deploy', 'sandbox', 'plugins');
  const officeManifest = path.join(rawPluginsDir, 'office', 'capability.yaml');
  const pluginsDir = fs.existsSync(rawPluginsDir) ? assertNoSymlinksInPluginsPath(rawPluginsDir) : '';
  const enableOfficePlugin = Boolean(pluginsDir && images.hasOfficeImage && fs.existsSync(officeManifest));
  if (images.hasFullImage && !images.hasBrowserImage) {
    console.warn(
      `[bootstrap] Skipping composite "full" capability because required dependency image "${images.browserImage}" is missing; minimal "coding"${enableOfficePlugin ? ' and "office"' : ''} remain enabled.`,
    );
  }
  const configPath = path.join(sbDir, 'sandbox-dev.toml');
  const toml = buildSandboxDevToml({
    authPath,
    statePath,
    wsRoot,
    images,
    pluginsDir,
    enableOfficePlugin,
    existingEnabledPlugins,
    workloadUser,
    workspaceStorageMode,
    processEuid,
    allowedOrigins,
  });
  fs.writeFileSync(configPath, toml, { mode: 0o600 });
  return configPath;
}

async function main() {
  const pythonBin = resolvePythonBin();
  if (preflightOnly) {
    if (withSandbox) {
      const images = preflightSandboxEnvironment({ dryRun: true });
      console.log('[bootstrap] Sandbox preflight OK (read-only):', JSON.stringify(images));
    } else {
      console.log('[bootstrap] Preflight OK (read-only, python):', pythonBin);
    }
    return;
  }

  const persistentDir = process.env.VERONICA_DEV_STATE_DIR ? path.resolve(process.env.VERONICA_DEV_STATE_DIR) : '';
  const tmpDir = persistentDir || fs.mkdtempSync(path.join(os.tmpdir(), 'veronica-studio-dev-'));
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

  const children = [];
  let officeContainerName = null;
  let officeDockerHost = null;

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
    if (officeContainerName) {
      try {
        execFileSync('docker', ['rm', '-f', officeContainerName], {
          env: { ...process.env, ...(officeDockerHost ? { DOCKER_HOST: officeDockerHost } : {}) },
          stdio: 'ignore',
        });
      } catch {
        // ignore
      }
      officeContainerName = null;
    }
    if (!persistentDir) {
      try {
        fs.rmSync(tmpDir, { recursive: true, force: true });
      } catch {
        // ignore
      }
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

  try {
    let sandboxEnv = {};
    if (withSandbox) {
    const images = preflightSandboxEnvironment({ dryRun: false });
    const sbDir = path.join(tmpDir, 'sandbox');
    fs.mkdirSync(sbDir, { recursive: true });
    const sandboxBin = resolveSandboxBinary(sbDir);
    const sandboxToken = `sbx-dev-${randomBytes(24).toString('hex')}`;
    const sbConfigPath = writeSandboxDevConfig(sbDir, images, sandboxToken);
    const dockerHost = resolveDockerHost();
    console.log(`[bootstrap] Starting shell-echo/sandbox on ${sandboxBase} (live :${sandboxLivePort})...`);
    const sbProc = spawn(sandboxBin, ['serve', '--config', sbConfigPath], {
      cwd: sbDir,
      env: { ...process.env, ...(dockerHost ? { DOCKER_HOST: dockerHost } : {}) },
      stdio: 'inherit',
    });
    children.push(sbProc);
    const caps = await waitForSandboxReady(sandboxToken);
    const capIds = caps.map((c) => c && c.id).filter(Boolean).join(', ');
    console.log(
      `[bootstrap] Sandbox preflight OK (minimal start: coding; ${caps.length} dynamic capabilities ready: ${capIds}).`,
    );
    sandboxEnv = {
      VERONICA_SANDBOX_BASE_URL: sandboxBase,
      VERONICA_SANDBOX_TOKEN: sandboxToken,
      VERONICA_SANDBOX_NETWORK_POLICY_REF: 'public-web',
      VERONICA_SANDBOX_LIVE_ALLOWED_HOSTS: `127.0.0.1:${sandboxLivePort},localhost:${sandboxLivePort}`,
    };
  } else if (preflightOnly) {
    console.log('[bootstrap] Preflight OK (without sandbox).');
    cleanup();
    return;
  }

  // Optional Boundary-4 Professional Office Engine (Collabora Online WOPI):
  // Automatically enabled when `collabora/code:24.04.13.3.1` is locally present in Docker unless `--no-office` is set.
  let officeEngineReady = false;
  let officeThemeName = 'veronica';
  if (!explicitNoOffice) {
    const dockerHost = resolveDockerHost();
    const imageAvailable = hasLocalDockerImage(officeImage, dockerHost);
    if (imageAvailable || explicitWithOffice) {
      const cname = `veronica-dev-office-${process.pid}`;
      officeDockerHost = dockerHost;
      // Remove any stale dev container holding the port
      try {
        execFileSync('docker', ['rm', '-f', cname], {
          env: { ...process.env, ...(dockerHost ? { DOCKER_HOST: dockerHost } : {}) },
          stdio: 'ignore',
        });
      } catch {
        // ignore
      }
      console.log(`[bootstrap] Starting Collabora Online Office Engine (${officeImage}) on ${officeBase}...`);
      const officeThemeCss = path.join(repoRoot, 'deploy', 'office', 'veronica-collabora-theme.css');
      const officeBrandingJs = path.join(repoRoot, 'deploy', 'office', 'veronica-collabora-branding.js');
      const officeFontsConf = path.join(repoRoot, 'deploy', 'office', 'veronica-collabora-fonts.conf');
      const officeDarkIconsDir = path.join(repoRoot, 'deploy', 'office', 'dark-icons');
      const officeDarkIcons = [
        'lc_convertformulatovalue.svg',
        'lc_notesmode.svg',
        'lc_presenterconsole.svg',
      ].filter((name) => fs.existsSync(path.join(officeDarkIconsDir, name)));
      const hasOfficeThemeCss = fs.existsSync(officeThemeCss);
      const hasOfficeBrandingJs = fs.existsSync(officeBrandingJs);
      const hasOfficeFontsConf = fs.existsSync(officeFontsConf);
      const officeThemeHash = hasOfficeThemeCss
        ? createHash('sha256')
            .update(fs.readFileSync(officeThemeCss))
            .update(hasOfficeBrandingJs ? fs.readFileSync(officeBrandingJs) : '')
            .digest('hex')
            .slice(0, 8)
        : '';
      const officeThemeSuffix = officeThemeHash ? `vrn${officeThemeHash}` : '';
      officeThemeName = officeThemeHash ? `veronica_${officeThemeHash}` : 'veronica';
      const officeArgs = [
        'run',
        '--rm',
        '--name',
        cname,
        '--memory',
        '2048m',
        '--cap-add',
        'MKNOD',
        '-p',
        `127.0.0.1:${officePort}:9980`,
        ...(hasOfficeThemeCss
          ? [
              '-v',
              `${officeThemeCss}:/usr/share/coolwsd/browser/dist/branding-desktop.css:ro`,
              '-v',
              `${officeThemeCss}:/usr/share/coolwsd/browser/dist/veronica/branding.css:ro`,
              '-v',
              `${officeThemeCss}:/usr/share/coolwsd/browser/dist/veronica/branding-desktop.css:ro`,
              '-v',
              `${officeThemeCss}:/usr/share/coolwsd/browser/dist/veronica/branding-tablet.css:ro`,
              '-v',
              `${officeThemeCss}:/usr/share/coolwsd/browser/dist/veronica/branding-mobile.css:ro`,
              ...(officeThemeName !== 'veronica'
                ? [
                    '-v',
                    `${officeThemeCss}:/usr/share/coolwsd/browser/dist/${officeThemeName}/branding.css:ro`,
                    '-v',
                    `${officeThemeCss}:/usr/share/coolwsd/browser/dist/${officeThemeName}/branding-desktop.css:ro`,
                    '-v',
                    `${officeThemeCss}:/usr/share/coolwsd/browser/dist/${officeThemeName}/branding-tablet.css:ro`,
                    '-v',
                    `${officeThemeCss}:/usr/share/coolwsd/browser/dist/${officeThemeName}/branding-mobile.css:ro`,
                  ]
                : []),
            ]
          : []),
        ...(hasOfficeBrandingJs
          ? [
              '-v',
              `${officeBrandingJs}:/usr/share/coolwsd/browser/dist/branding.js:ro`,
              '-v',
              `${officeBrandingJs}:/usr/share/coolwsd/browser/dist/veronica/branding.js:ro`,
              ...(officeThemeName !== 'veronica'
                ? ['-v', `${officeBrandingJs}:/usr/share/coolwsd/browser/dist/${officeThemeName}/branding.js:ro`]
                : []),
            ]
          : []),
        ...(hasOfficeFontsConf
          ? ['-v', `${officeFontsConf}:/etc/fonts/local.conf:ro`]
          : []),
        ...officeDarkIcons.flatMap((name) => [
          '-v',
          `${path.join(officeDarkIconsDir, name)}:/usr/share/coolwsd/browser/dist/images/dark/${name}:ro`,
        ]),
        '-e',
        `aliasgroup1=http://host.docker.internal:${apiPort},http://127.0.0.1:${apiPort}`,
        '-e',
        `extra_params=--o:ssl.enable=false --o:ssl.termination=false --o:home_mode.enable=true --o:net.frame_ancestors=http://localhost:${webPort} http://127.0.0.1:${webPort}${officeThemeSuffix ? ` --o:ver_suffix=${officeThemeSuffix}` : ''}`,
        '-e',
        'DONT_GEN_SSL_CERT=1',
        '-e',
        'NO_PROXY=localhost,127.0.0.1,host.docker.internal',
        '-e',
        'no_proxy=localhost,127.0.0.1,host.docker.internal',
        officeImage,
      ];
      const officeProc = spawn('docker', officeArgs, {
        cwd: repoRoot,
        env: { ...process.env, ...(dockerHost ? { DOCKER_HOST: dockerHost } : {}) },
        stdio: 'ignore',
      });
      children.push(officeProc);
      officeContainerName = cname;
      officeEngineReady = await waitForOfficeReady(45000);
      if (officeEngineReady) {
        console.log(`[bootstrap] Professional Office Engine ready (${officePublicOrigin}; WOPI -> host.docker.internal:${apiPort}).`);
      } else {
        console.warn('[bootstrap] Professional Office Engine did not become ready in time; continuing with fallback preview.');
      }
    }
  }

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
      ...sandboxEnv,
      ...(officeEngineReady
        ? {
            VERONICA_OFFICE_ENGINE_ALLOWED_ORIGINS: `${officeBase},${officePublicOrigin}`,
            VERONICA_OFFICE_POSTMESSAGE_ORIGIN: `http://localhost:${webPort}`,
            VERONICA_OFFICE_THEME_NAME: officeThemeName,
          }
        : {}),
      PYTHONPATH: path.join(repoRoot, 'src'),
      PYTHONDONTWRITEBYTECODE: '1',
      VERONICA_INTERSERVICE_SECRET: hmacSecret,
      VERONICA_PREVIEW_WORKER_MODE: process.env.VERONICA_PREVIEW_WORKER_MODE || 'local_full_dev',
    },
    stdio: 'inherit',
  });
  children.push(apiProc);

  await waitForHealth();
  console.log('[bootstrap] Seeding demo tenant (acme), B08 modules, and BP03 starter grants...');

  const idempotent = { allowConflict: Boolean(persistentDir) };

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
    idempotent,
  );

  // Strict default-deny: explicitly provision capability entitlements for acme before admitting modules
  await signedPut(
    hmacSecret,
    '/v1/platform/tenants/acme/capabilities/entitlements',
    {
      expected_version: 0,
      sandbox_enabled: true,
      allowed_sandbox_profiles: [
        'workspace',
        'exec',
        'files',
        'code_interpreter',
        'document_render',
        'browser',
        'observation',
        'takeover',
        'recording',
      ],
      max_sandbox_connections: 5,
      allowed_module_ids: [
        'echo_governed_module',
        'audit_summary_module',
        'json_policy_eval_module',
        'workspace_search_module',
      ],
      allow_tenant_custom_modules: false,
      allow_tenant_custom_skills: true,
      max_tenant_custom_skills: 20,
      allow_tenant_custom_extensions: true,
      max_tenant_custom_extensions: 20,
      allowed_skill_packages: [
        'deep-research',
        'frontend-design',
        'data-analysis-viz',
        'ppt-generation',
        'document-export',
      ],
      allowed_ui_skills: [
        'skill.governance.audit',
        'skill.template.brief',
        'skill.template.research',
        'skill.template.deck',
        'skill.template.workflow',
      ],
      allowed_ui_extensions: ['builtin.governance', 'plugin.starter-templates'],
      reason: 'dev bootstrap initial tenant entitlements',
    },
    { 'X-Veronica-Principal-Id': 'plat-admin' },
    idempotent,
  );

  // Seed a published tenant declarative skill and declarative inspector panel to showcase hot-update
  await signedPost(
    hmacSecret,
    '/v1/tenants/acme/capabilities/definitions/skill/contract-review/draft',
    {
      expected_generation: 0,
      change_note: 'initial seeded tenant skill',
      spec: {
        display_name: { en: 'Contract Review', 'zh-CN': '合同审查' },
        description: {
          en: 'Tenant-authored structured legal contract risk review (hot-updatable).',
          'zh-CN': '租户自定义的结构化法务合同风险审查技能（支持在线热更新）。',
        },
        category: 'governance',
        slash_command: '/contract',
        methodology:
          '1. Identify governing law, liability cap, IP ownership, and termination clauses.\n' +
          '2. Classify each risk as High / Medium / Low with exact clause references.\n' +
          '3. Provide concrete redline wording suggestions.',
        output_hint: 'Output a Risk Matrix table followed by Top 3 Redline Recommendations.',
        intent_keywords: ['contract', 'nda', 'legal', '合同', '保密协议'],
        starter_prompts: [
          {
            en: 'Review this SaaS MSA for liability cap and IP ownership risks.',
            'zh-CN': '审查这份 SaaS 主服务协议的赔偿上限与知识产权条款风险。',
          },
        ],
        intake_questions: [
          {
            id: 'strictness',
            label: { en: 'Review Posture', 'zh-CN': '审查立场' },
            multi_select: false,
            options: [
              { value: 'balanced', label: { en: 'Balanced', 'zh-CN': '平衡推进' } },
              { value: 'strict', label: { en: 'Strict Risk-Averse', 'zh-CN': '严格风控' } },
            ],
          },
        ],
        required_tools: [],
        recommended_tools: ['audit_summary_module'],
      },
    },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
  );
  await signedPost(
    hmacSecret,
    '/v1/tenants/acme/capabilities/definitions/skill/contract-review/publish',
    { expected_generation: 1, revision_id: 'rev-1', reason: 'dev bootstrap publish' },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
  );

  await signedPost(
    hmacSecret,
    '/v1/tenants/acme/capabilities/definitions/extension/legal-checklist/draft',
    {
      expected_generation: 0,
      change_note: 'initial seeded declarative inspector panel',
      spec: {
        extension_mode: 'declarative',
        display_name: { en: 'Legal Checklist', 'zh-CN': '法务核查' },
        description: {
          en: 'Safe declarative Workspace Canvas panel for contract review checkpoints.',
          'zh-CN': '面向合同审查场景的安全声明式侧边栏核查面板（支持热更新）。',
        },
        surface: 'inspector_panel',
        placement: 'primary',
        target_tool_names: [],
        match_skill_categories: ['governance'],
        view_spec: {
          title: { en: 'Contract Review Checklist', 'zh-CN': '合同审查核查清单' },
          subtitle: {
            en: 'Tenant declarative extension · zero runtime JS',
            'zh-CN': '租户声明式扩展 · 零脚本安全渲染',
          },
          accent: 'indigo',
          blocks: [
            {
              type: 'status_banner',
              tone: 'info',
              text: {
                en: 'Always verify liability cap, data residency, and unilateral termination notice.',
                'zh-CN': '请重点核对赔偿责任上限、数据驻留要求与单方解约通知期。',
              },
            },
            {
              type: 'checklist',
              title: { en: 'Mandatory Clauses', 'zh-CN': '必查核心条款' },
              items: [
                { en: 'Limitation of liability & indemnity carve-outs', 'zh-CN': '违约金与赔偿责任上限及例外情形' },
                { en: 'Intellectual property & foreground ownership', 'zh-CN': '知识产权归属与交付物许可范围' },
                { en: 'Confidentiality survival period & security breach SLA', 'zh-CN': '保密义务存续期与安全事件通知时限' },
              ],
            },
          ],
        },
      },
    },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
  );
  await signedPost(
    hmacSecret,
    '/v1/tenants/acme/capabilities/definitions/extension/legal-checklist/publish',
    { expected_generation: 1, revision_id: 'rev-1', reason: 'dev bootstrap publish' },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
  );

  // Seed two upper-layer Application Profiles showcasing per-app capability narrowing
  await signedPost(
    hmacSecret,
    '/v1/tenants/acme/applications',
    {
      app_id: 'dev-copilot',
      expected_version: 0,
      display_name: 'Engineering Copilot',
      description: 'Code execution, file workspace, workflow & research templates',
      allowed_sandbox_profiles: ['workspace', 'exec', 'files', 'code_interpreter', 'observation'],
      allowed_module_ids: ['echo_governed_module', 'workspace_search_module'],
      allowed_skill_packages: ['frontend-design', 'data-analysis-viz'],
      allowed_ui_skills: ['skill.template.workflow', 'skill.template.research', 'skill.template.brief'],
      default_ui_skill_id: 'skill.template.workflow',
      allowed_ui_extensions: ['builtin.governance', 'plugin.starter-templates'],
      allowed_tenant_skills: ['contract-review'],
      allowed_tenant_extensions: [],
      reason: 'dev bootstrap application profile',
    },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
  );

  await signedPost(
    hmacSecret,
    '/v1/tenants/acme/applications',
    {
      app_id: 'readonly-analyst',
      expected_version: 0,
      display_name: 'Read-Only Governance Analyst',
      description: 'Zero-sandbox audit, contract review & declarative checklist workspace',
      allowed_sandbox_profiles: [],
      allowed_module_ids: ['audit_summary_module', 'json_policy_eval_module'],
      allowed_skill_packages: ['deep-research'],
      allowed_ui_skills: ['skill.governance.audit', 'skill.template.brief'],
      default_ui_skill_id: 'skill.governance.audit',
      allowed_ui_extensions: ['builtin.governance'],
      allowed_tenant_skills: ['contract-review'],
      allowed_tenant_extensions: ['legal-checklist'],
      reason: 'dev bootstrap readonly application profile',
    },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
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
      idempotent,
    );
  }

  // Seed governed Office Suite product preset (Preview + Professional WYSIWYG Edit + Watermarked Tenant/External Share)
  await signedPut(
    hmacSecret,
    '/v1/tenants/acme/preview/policy',
    {
      expected_version: 0,
      reason: 'dev bootstrap enable office suite product preset',
      policy: {
        allow_external_share: true,
        allow_public_link_share: true,
        allow_share_download: false,
        max_share_ttl_seconds: 86400,
        watermark: {
          enabled: true,
          apply_to_workspace: false,
          apply_to_share: true,
          enforced: true,
          mode: 'client_overlay_deterrent',
          include_timestamp: true,
          include_viewer_id: true,
          include_share_id: true,
        },
        ...(officeEngineReady
          ? {
              office_engine: {
                provider: 'collabora_wopi',
                endpoint_url: officeBase,
                public_frame_origin: officePublicOrigin,
                wopi_host_base_url: `http://host.docker.internal:${apiPort}`,
                fallback_policy: 'fallback_to_minimal',
                allow_office_edit: true,
                allow_office_present: true,
              },
            }
          : {}),
        formats: {
          docx: { allow_preview: true, allow_edit: true, allow_download: true },
          pptx: { allow_preview: true, allow_edit: true, allow_download: true },
          xlsx: { allow_preview: true, allow_edit: true, allow_download: true },
        },
      },
    },
    { 'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice' },
    idempotent,
  );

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
      idempotent,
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
      icon: 'cpu',
      enabled: true,
    },
    { 'X-Veronica-Principal-Id': 'plat-admin' },
    idempotent,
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
        icon: 'deepseek',
        enabled: true,
      },
      { 'X-Veronica-Principal-Id': 'plat-admin' },
      idempotent,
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
            context_window: 128000,
            tier: 'balanced',
            cost_per_1k_tokens: 0.0004,
            latency_ms_p50: 850,
            metadata: {
              capabilities: {
                wire_protocol: 'openai_chat',
                capture_reasoning: false,
                reasoning_replay: 'disabled',
                expose_reasoning_to_client: false,
                temperature_policy: 'optional',
                prompt_cache_mode: 'implicit_prefix',
                max_output_tokens: 8192,
                first_byte_timeout_seconds: 60,
                chunk_idle_timeout_seconds: 45,
                total_stream_timeout_seconds: 300,
              },
            },
          },
          {
            offering_id: 'off-deepseek-reasoner-live',
            provider_id: 'deepseek-official',
            model_id: 'deepseek-reasoner',
            display_name: 'DeepSeek Reasoner (Live)',
            model_role: 'text_chat',
            icon: 'deepseek-reasoner',
            priority: 5,
            context_window: 128000,
            tier: 'frontier',
            cost_per_1k_tokens: 0.002,
            latency_ms_p50: 1800,
            metadata: {
              capabilities: {
                wire_protocol: 'openai_chat',
                capture_reasoning: true,
                reasoning_replay: 'required_for_tool_continuation',
                expose_reasoning_to_client: false,
                temperature_policy: 'omitted',
                prompt_cache_mode: 'implicit_prefix',
                max_output_tokens: 32768,
                first_byte_timeout_seconds: 120,
                chunk_idle_timeout_seconds: 60,
                total_stream_timeout_seconds: 600,
              },
            },
          },
        ]
      : [
          {
            offering_id: 'off-deepseek-chat-fallback',
            provider_id: 'demo-stub-primary',
            model_id: 'deepseek-chat',
            display_name: 'DeepSeek Chat Economy Fallback',
            model_role: 'text_chat',
            icon: 'deepseek',
            priority: 20,
            context_window: 128000,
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
      icon: 'openai',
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
      icon: 'vision',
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
      icon: 'arbiter',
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
      icon: 'image',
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
      idempotent,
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
      idempotent,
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

  const webMode =
    process.env.VERONICA_DEV_WEB_MODE === 'start' || process.env.VERONICA_DEV_NEXT_MODE === 'start'
      ? 'start'
      : 'dev';
  const webEntry =
    webMode === 'start'
      ? path.join(webDir, 'server', 'standalone', 'cli.ts')
      : path.join(webDir, 'scripts', 'dev.mjs');
  const webProc = spawn(process.execPath, [webEntry], {
    cwd: webDir,
    env: {
      ...process.env,
      VERONICA_DEV_WEB_PORT: String(webPort),
      PORT: String(webPort),
      VERONICA_API_BASE_URL: apiBase,
      VERONICA_INTERSERVICE_SECRET: hmacSecret,
      STUDIO_SESSION_SECRET: sessionSecret,
      STUDIO_AUTH_MODE: 'local-dev',
      STUDIO_ENABLE_LOCAL_DEV_AUTH: '1',
      STUDIO_ALLOW_INSECURE_HTTP_COOKIE: '1',
      VERONICA_ALLOW_SANDBOXED_HTML_INTERACTION: '1',
      VITE_ALLOW_SANDBOXED_HTML_INTERACTION: '1',
      ...(officeEngineReady ? { VERONICA_OFFICE_PUBLIC_ORIGIN: officePublicOrigin } : {}),
    },
    stdio: 'inherit',
  });
  children.push(webProc);

    webProc.on('exit', (code) => {
      cleanup();
      process.exit(code ?? 0);
    });
  } catch (err) {
    cleanup();
    throw err;
  }
}

const isDirectInvocation =
  Boolean(process.argv[1]) && path.resolve(process.argv[1]) === __filename;

if (isDirectInvocation) {
  main().catch((err) => {
    console.error('[bootstrap] Fatal error:', err);
    process.exit(1);
  });
}
