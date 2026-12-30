import { existsSync, lstatSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { startStandaloneBffServer } from './server.ts';

const __filename = fileURLToPath(import.meta.url);
const webRoot = resolve(__filename, '..', '..', '..');

function resolveExistingDir(candidate: string | undefined): string | undefined {
  if (!candidate || !candidate.trim()) return undefined;
  const abs = resolve(candidate.trim());
  try {
    return existsSync(abs) && lstatSync(abs).isDirectory() ? abs : undefined;
  } catch {
    return undefined;
  }
}

function resolveExistingFile(candidate: string | undefined): string | undefined {
  if (!candidate || !candidate.trim()) return undefined;
  const abs = resolve(candidate.trim());
  try {
    return existsSync(abs) && lstatSync(abs).isFile() ? abs : undefined;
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
  const publicSurfacesDir = apiOnly
    ? undefined
    : resolveExistingDir(
        process.env.BFF_PUBLIC_SURFACES_DIST_DIR ?? resolve(webRoot, 'dist/public-surfaces'),
      );

  const hasExplicitManifest = Boolean(
    process.env.VERONICA_UI_CAPABILITIES_MANIFEST_JSON?.trim() ||
      process.env.BFF_UI_CAPABILITIES_MANIFEST_JSON?.trim() ||
      process.env.VERONICA_UI_CAPABILITIES_MANIFEST_PATH?.trim() ||
      process.env.BFF_UI_CAPABILITIES_MANIFEST_PATH?.trim(),
  );
  const fallbackManifestPath = hasExplicitManifest
    ? undefined
    : resolveExistingFile(
        studioDir
          ? resolve(studioDir, 'ui-capabilities.manifest.json')
          : resolve(webRoot, 'dist/studio/ui-capabilities.manifest.json'),
      );

  const handle = await startStandaloneBffServer({
    host,
    port,
    studioDir,
    controlPlaneDir,
    publicSurfacesDir,
    ...(fallbackManifestPath ? { uiCapabilitiesManifestPath: fallbackManifestPath } : {}),
  });

  const mounts = [
    studioDir ? `studio=${studioDir}` : null,
    controlPlaneDir ? `control-plane=${controlPlaneDir}` : null,
    publicSurfacesDir ? `public-surfaces=${publicSurfacesDir}` : null,
  ]
    .filter(Boolean)
    .join(', ');

  process.stdout.write(
    `[veronica-bff] Listening on ${handle.baseUrl} (${apiOnly ? 'api-only' : mounts || 'no-spa-dist-mounted'})\n`,
  );

  let closing = false;
  const shutdown = (signal: string) => {
    if (closing) return;
    closing = true;
    process.stdout.write(`[veronica-bff] Received ${signal}, shutting down...\n`);
    void handle
      .close()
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
