import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');

import {
  appendEnabledPlugins,
  assertNoSymlinksInPluginsPath,
  buildSandboxDevToml,
  validateComposableSandboxConfig,
} from '../scripts/bootstrap.mjs';

const BASE_IMAGES = {
  codingImage: 'sandbox/coding-dev:local',
  officeImage: 'sandbox/office:local',
  browserImage: 'sandbox/browser:local',
  fullImage: 'sandbox/full:local',
  egressImage: 'sandbox/egress-gateway:local',
  uplinkNet: 'veronica-uplink',
  hasOfficeImage: true,
  hasBrowserImage: false,
  hasFullImage: false,
};

test('appendEnabledPlugins appends office without overwriting existing plugins', () => {
  assert.deepEqual(appendEnabledPlugins(['golang', 'flutter'], 'office'), ['golang', 'flutter', 'office']);
  assert.deepEqual(appendEnabledPlugins(['office', 'golang'], 'office'), ['office', 'golang']);
  assert.deepEqual(appendEnabledPlugins([], 'office'), ['office']);
});

test('validateComposableSandboxConfig enforces positive uid/gid, POSIX euid alignment, and forbids s3', () => {
  const ok = validateComposableSandboxConfig({
    workloadUser: '1001:1001',
    workspaceStorageMode: 'posix',
    processEuid: 1001,
  });
  assert.equal(ok.workloadUser, '1001:1001');
  assert.equal(ok.workspaceStorageMode, 'posix');

  assert.throws(
    () => validateComposableSandboxConfig({ workloadUser: '0:1000', workspaceStorageMode: 'posix', processEuid: 1000 }),
    /uid > 0/i,
  );
  assert.throws(
    () => validateComposableSandboxConfig({ workloadUser: '1000:0', workspaceStorageMode: 'posix', processEuid: 1000 }),
    /gid > 0/i,
  );
  assert.throws(
    () => validateComposableSandboxConfig({ workloadUser: '1001:1001', workspaceStorageMode: 'posix', processEuid: 501 }),
    /process euid/i,
  );
  assert.throws(
    () => validateComposableSandboxConfig({ workloadUser: '1001:1001', workspaceStorageMode: 's3', processEuid: 1001 }),
    /forbids s3/i,
  );

  // docker_volume mode does not require matching process euid
  const dv = validateComposableSandboxConfig({
    workloadUser: '1001:1001',
    workspaceStorageMode: 'docker_volume',
    processEuid: 501,
  });
  assert.equal(dv.workspaceStorageMode, 'docker_volume');
});

test('buildSandboxDevToml uses enabled_plugins and never emits conflicting [capabilities.office] fields', () => {
  const tomlDefaultImg = buildSandboxDevToml({
    authPath: '/tmp/auth.json',
    statePath: '/tmp/instances.json',
    wsRoot: '/tmp/workspaces',
    images: BASE_IMAGES,
    pluginsDir: '/abs/deploy/sandbox/plugins',
    existingEnabledPlugins: ['golang'],
    workloadUser: '501:20',
    workspaceStorageMode: 'posix',
    processEuid: 501,
    allowedOrigins: ['http://127.0.0.1:3000'],
  });

  assert.match(tomlDefaultImg, /\[runtime\.docker\][\s\S]*?user = "501:20"/);
  assert.match(tomlDefaultImg, /\[composable\][\s\S]*?default_workload_user = "501:20"/);
  assert.match(tomlDefaultImg, /enabled_plugins = \["golang","office"\]/);
  assert.doesNotMatch(tomlDefaultImg, /\[capabilities\.office\]/);

  // Switching to pinned digest or custom local image emits ONLY image = "..." under [capabilities.office]
  const pinnedImg = 'registry.example.com/sandbox/office@sha256:' + 'a'.repeat(64);
  const tomlPinned = buildSandboxDevToml({
    authPath: '/tmp/auth.json',
    statePath: '/tmp/instances.json',
    wsRoot: '/tmp/workspaces',
    images: { ...BASE_IMAGES, officeImage: pinnedImg },
    pluginsDir: '/abs/deploy/sandbox/plugins',
    existingEnabledPlugins: ['golang'],
    workloadUser: '501:20',
    workspaceStorageMode: 'posix',
    processEuid: 501,
    allowedOrigins: ['http://127.0.0.1:3000'],
  });

  const officeBlockMatch = tomlPinned.match(/\[capabilities\.office\]([\s\S]*?)(?:\n\[|$)/);
  assert.ok(officeBlockMatch, 'expected [capabilities.office] section for custom image');
  const officeBlock = officeBlockMatch[1];
  assert.match(officeBlock, new RegExp(`image = "${pinnedImg}"`));
  assert.doesNotMatch(officeBlock, /\benabled\s*=/);
  assert.doesNotMatch(officeBlock, /\buser\s*=/);
  assert.doesNotMatch(officeBlock, /\bwarm_min_ready\s*=/);
  assert.doesNotMatch(officeBlock, /\bwarm_max_idle\s*=/);
  assert.doesNotMatch(officeBlock, /\bidle_detach_ttl_seconds\s*=/);
  assert.doesNotMatch(officeBlock, /\benv\s*=/);
  assert.doesNotMatch(officeBlock, /\btmpfs\s*=/);
  // P1-07: Never write shared-workspace cache env overrides under coding or full.
  assert.doesNotMatch(tomlDefaultImg, /\/mnt\/user-data\/\.pip-cache/);
  assert.doesNotMatch(tomlDefaultImg, /\/mnt\/user-data\/\.mpl/);
});

test('buildSandboxDevToml preserves plugins_dir and other enabled_plugins when office image is absent (P2-01)', () => {
  const toml = buildSandboxDevToml({
    authPath: '/tmp/auth.json',
    statePath: '/tmp/instances.json',
    wsRoot: '/tmp/workspaces',
    images: { ...BASE_IMAGES, hasOfficeImage: false, hasFullImage: true, hasBrowserImage: true },
    pluginsDir: '/abs/deploy/sandbox/plugins',
    enableOfficePlugin: false,
    existingEnabledPlugins: ['golang'],
    workloadUser: '501:20',
    workspaceStorageMode: 'posix',
    processEuid: 501,
    allowedOrigins: ['http://127.0.0.1:3000'],
  });

  assert.match(toml, /plugins_dir = "\/abs\/deploy\/sandbox\/plugins"/);
  assert.match(toml, /enabled_plugins = \["golang"\]/);
  assert.doesNotMatch(toml, /\[capabilities\.office\]/);
  assert.doesNotMatch(toml, /\/mnt\/user-data\/\.pip-cache/);
  assert.doesNotMatch(toml, /\/mnt\/user-data\/\.mpl/);
});

test('assertNoSymlinksInPluginsPath rejects symlinks and top-level non-manifest files (P2-02)', () => {
  const realPluginsDir = path.resolve(REPO_ROOT, 'deploy/sandbox/plugins');
  assert.equal(assertNoSymlinksInPluginsPath(realPluginsDir), realPluginsDir);

  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'veronica-plugins-symlink-test-'));
  try {
    const cleanDir = path.join(tmp, 'clean');
    fs.mkdirSync(path.join(cleanDir, 'office'), { recursive: true });
    fs.writeFileSync(path.join(cleanDir, 'office', 'capability.yaml'), 'apiVersion: sandbox.capability/v1\n');
    const linkPath = path.join(tmp, 'via-link');
    fs.symlinkSync(cleanDir, linkPath);
    assert.throws(() => assertNoSymlinksInPluginsPath(linkPath), /symlink/i);

    // Top-level hidden symlink must be rejected BEFORE dotfile skipping (P2-1).
    const hiddenLink = path.join(cleanDir, '.hidden-link');
    fs.symlinkSync(path.join(cleanDir, 'office'), hiddenLink);
    assert.throws(() => assertNoSymlinksInPluginsPath(cleanDir), /symlink/i);
    fs.unlinkSync(hiddenLink);

    fs.writeFileSync(path.join(cleanDir, 'README.md'), '# bad top-level file\n');
    assert.throws(() => assertNoSymlinksInPluginsPath(cleanDir), /non-manifest/i);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});
