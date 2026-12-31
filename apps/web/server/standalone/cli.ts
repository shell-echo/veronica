import { existsSync, lstatSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  resolveAutoUiCapabilitiesManifestPath,
  startStandaloneBffServer,
} from './server.ts';

const __filename = fileURLToPath(import.meta.url);
const webRoot = resolve(__filename, '..', '..', '..');
const DEFAULT_CLI_SHUTDOWN_TIMEOUT_MS = 5000;

function resolveExistingDir(candidate: string | undefined): string | undefined {
  if (!candidate || !candidate.trim()) return undefined;
  const abs = resolve(candidate.trim());
  try {
    return existsSync(abs) && lstatSync(abs).isDirectory() ? abs : undefined;
  } catch {
    return undefined;
  }
}

async function main() {
  const apiOnly =
    process.env.BFF_API_ONLY === '1' || process.env.BFF_API_ONLY?.trim().toLowerCase() === 'true';
  const host =
    process.env.BFF_HOST?.trim() ||
    process.env.HOSTNAME?.trim() ||
    (process.env.NODE_ENV === 'production' ? '0.0.0.0' : '127.0.0.1');
  const portRaw = process.env.BFF_PORT ?? process.env.PORT ?? '3000';
  const port = Number.parseInt(portRaw, 10);
  if (!Number.isFinite(port) || port < 0 || port > 65535) {
    throw new Error(`invalid-bff-port:${portRaw}`);
  }

  const studioDir = apiOnly
    ? undefined
    : resolveExistingDir(process.env.BFF_STUDIO_DIST_DIR ?? resolve(webRoot, 'dist/studio'));
  const controlPlaneDir = apiOnly
    ? undefined
    : resolveExistingDir(
        process.env.BFF_CONTROL_PLANE_DIST_DIR ?? resolve(webRoot, 'dist/control-plane'),
      );
  const tenantConsoleDir = apiOnly
    ? undefined
    : resolveExistingDir(
        process.env.BFF_TENANT_CONSOLE_DIST_DIR ?? resolve(webRoot, 'dist/tenant-console'),
      );
  const publicSurfacesDir = apiOnly
    ? undefined
    : resolveExistingDir(
        process.env.BFF_PUBLIC_SURFACES_DIST_DIR ?? resolve(webRoot, 'dist/public-surfaces'),
      );

  const fallbackManifestPath = resolveAutoUiCapabilitiesManifestPath({
    env: process.env,
    studioDir,
    fallbackStudioDir: resolve(webRoot, 'dist/studio'),
  });

  const handle = await startStandaloneBffServer({
    host,
    port,
    studioDir,
    controlPlaneDir,
    tenantConsoleDir,
    publicSurfacesDir,
    ...(fallbackManifestPath ? { uiCapabilitiesManifestPath: fallbackManifestPath } : {}),
  });

  const mounts = [
    studioDir ? `studio=${studioDir}` : null,
    controlPlaneDir ? `control-plane=${controlPlaneDir}` : null,
    tenantConsoleDir ? `tenant-console=${tenantConsoleDir}` : null,
    publicSurfacesDir ? `public-surfaces=${publicSurfacesDir}` : null,
  ]
    .filter(Boolean)
    .join(', ');

  process.stdout.write(
    `[veronica-bff] Listening on ${handle.baseUrl} (${apiOnly ? 'api-only' : mounts || 'no-spa-dist-mounted'})\n`,
  );

  const rawShutdownTimeout = process.env.BFF_SHUTDOWN_TIMEOUT_MS?.trim();
  const parsedShutdownTimeout = rawShutdownTimeout ? Number.parseInt(rawShutdownTimeout, 10) : NaN;
  const shutdownForceTimeoutMs =
    Number.isFinite(parsedShutdownTimeout) && parsedShutdownTimeout >= 0
      ? parsedShutdownTimeout
      : DEFAULT_CLI_SHUTDOWN_TIMEOUT_MS;

  let closing = false;
  const shutdown = (signal: string) => {
    if (closing) return;
    closing = true;
    process.stdout.write(`[veronica-bff] Received ${signal}, shutting down...\n`);
    void handle
      .close({ forceTimeoutMs: shutdownForceTimeoutMs })
      .then(() => process.exit(0))
      .catch(() => process.exit(1));
  };

  process.on('SIGINT', () => shutdown('SIGINT'));
  process.on('SIGTERM', () => shutdown('SIGTERM'));
}

main().catch((err) => {
  process.stderr.write(
    `[veronica-bff] Fatal startup error: ${err instanceof Error ? err.message : String(err)}\n`,
  );
  process.exit(1);
});
