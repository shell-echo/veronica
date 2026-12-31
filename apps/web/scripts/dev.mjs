import { spawn, spawnSync } from 'node:child_process';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const webRoot = resolve(__dirname, '..');

const webPort = process.env.VERONICA_DEV_WEB_PORT?.trim() || '3000';
const bffPort = process.env.BFF_PORT?.trim() || '3001';
const controlPlanePort = process.env.VERONICA_DEV_CONTROL_PLANE_PORT?.trim() || '3002';
const publicPort = process.env.VERONICA_DEV_PUBLIC_PORT?.trim() || '3003';
const tenantConsolePort = process.env.VERONICA_DEV_TENANT_CONSOLE_PORT?.trim() || '3004';

function runStep(label, scriptRel) {
  const res = spawnSync(process.execPath, [resolve(webRoot, scriptRel)], {
    cwd: webRoot,
    env: process.env,
    stdio: 'inherit',
  });
  if (res.status !== 0) {
    throw new Error(`${label}-failed:${res.status ?? 1}`);
  }
}

runStep('prepare-assets', 'scripts/prepare-assets.mjs');
runStep('generate-ui-manifest', 'scripts/generate-ui-manifest.mjs');

const children = [];
let shuttingDown = false;

function shutdown(exitCode = 0) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const child of children) {
    if (!child.killed) {
      try {
        child.kill('SIGTERM');
      } catch {
        // ignore
      }
    }
  }
  setTimeout(() => {
    for (const child of children) {
      if (!child.killed) {
        try {
          child.kill('SIGKILL');
        } catch {
          // ignore
        }
      }
    }
    process.exit(exitCode);
  }, 500).unref();
}

const viteBin = resolve(webRoot, 'node_modules/.bin/vite');
const sharedEnv = {
  ...process.env,
  BFF_PORT: bffPort,
  VERONICA_DEV_WEB_PORT: webPort,
  VERONICA_DEV_CONTROL_PLANE_PORT: controlPlanePort,
  VERONICA_DEV_PUBLIC_PORT: publicPort,
  VERONICA_DEV_TENANT_CONSOLE_PORT: tenantConsolePort,
};

const processes = [
  {
    name: 'bff',
    cmd: process.execPath,
    args: [resolve(webRoot, 'server/standalone/cli.ts')],
    env: {
      ...sharedEnv,
      BFF_API_ONLY: '1',
      BFF_HOST: '127.0.0.1',
      BFF_PORT: bffPort,
    },
  },
  {
    name: 'vite-tenant-console',
    cmd: viteBin,
    args: ['--config', 'vite.tenant-console.config.ts', '--host', '127.0.0.1', '--port', tenantConsolePort],
    env: sharedEnv,
  },
  {
    name: 'vite-control-plane',
    cmd: viteBin,
    args: ['--config', 'vite.control-plane.config.ts', '--host', '127.0.0.1', '--port', controlPlanePort],
    env: sharedEnv,
  },
  {
    name: 'vite-public-surfaces',
    cmd: viteBin,
    args: ['--config', 'vite.public-surfaces.config.ts', '--host', '127.0.0.1', '--port', publicPort],
    env: sharedEnv,
  },
  {
    name: 'vite-studio',
    cmd: viteBin,
    args: ['--config', 'vite.studio.config.ts', '--host', '127.0.0.1', '--port', webPort],
    env: sharedEnv,
  },
];

for (const spec of processes) {
  const child = spawn(spec.cmd, spec.args, {
    cwd: webRoot,
    env: spec.env,
    stdio: 'inherit',
  });
  children.push(child);
  child.on('exit', (code) => {
    if (!shuttingDown) {
      process.stderr.write(`[dev] Process ${spec.name} exited with code ${code ?? 0}; stopping dev stack.\n`);
      shutdown(code ?? 0);
    }
  });
}

process.on('SIGINT', () => shutdown(0));
process.on('SIGTERM', () => shutdown(0));
