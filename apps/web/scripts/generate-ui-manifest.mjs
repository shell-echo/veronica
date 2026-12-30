import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { createServer } from 'vite';
import {
  buildUiCapabilityManifestFromCatalog,
  serializeUiCapabilityManifest,
} from '../lib/capabilities/uiCapabilityManifest.ts';
import { resolveEnabledOfficialPluginPackIds } from '../plugins/packs/selection.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const webRoot = resolve(__dirname, '..');

function parseArgs(argv) {
  let outPath = resolve(webRoot, 'dist/studio/ui-capabilities.manifest.json');
  let appId = (process.env.VERONICA_APP_ID || 'veronica-studio').trim() || 'veronica-studio';
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--out' && argv[i + 1]) {
      outPath = resolve(webRoot, argv[i + 1]);
      i += 1;
    } else if (argv[i] === '--app-id' && argv[i + 1]) {
      appId = argv[i + 1].trim();
      i += 1;
    }
  }
  return { outPath, appId };
}

async function main() {
  // Validate plugin pack selection fail-closed before loading Studio modules
  const enabledPacks = resolveEnabledOfficialPluginPackIds();
  const { outPath, appId } = parseArgs(process.argv.slice(2));

  const server = await createServer({
    configFile: false,
    root: webRoot,
    envDir: webRoot,
    envPrefix: ['VITE_', 'NEXT_PUBLIC_'],
    server: { middlewareMode: true, hmr: false },
    appType: 'custom',
    logLevel: 'error',
    plugins: [react()],
    resolve: {
      alias: {
        '@': webRoot,
      },
    },
  });

  try {
    const mod = await server.ssrLoadModule('/studio.config.ts');
    const studioConfig = mod?.default;
    if (!studioConfig || !Array.isArray(studioConfig.skills) || !Array.isArray(studioConfig.plugins)) {
      throw new Error('generate-ui-manifest-invalid-studio-config');
    }

    const manifest = buildUiCapabilityManifestFromCatalog({
      appId,
      generatedAt: new Date().toISOString(),
      skills: studioConfig.skills.map((sk) => ({
        id: sk.id,
        name: sk.name,
        category: sk.category,
        description: sk.description,
        slashCommand: sk.slashCommand,
        pluginId: sk.pluginId,
      })),
      plugins: studioConfig.plugins.map((pl) => ({
        id: pl.id,
        name: pl.name,
        description: pl.description,
      })),
      extensionPages: (studioConfig.extensionPages ?? []).map((pg) => ({
        slug: pg.slug,
        title: pg.title,
        description: pg.description,
      })),
    });

    const json = serializeUiCapabilityManifest(manifest, true) + '\n';
    mkdirSync(dirname(outPath), { recursive: true });
    writeFileSync(outPath, json, 'utf8');
    process.stdout.write(
      `[generate-ui-manifest] Wrote ${outPath} (packs=[${enabledPacks.join(',')}], skills=${manifest.ui_skills.length}, extensions=${manifest.ui_extensions.length})\n`,
    );
  } finally {
    await server.close();
  }
}

main().catch((err) => {
  process.stderr.write(`[generate-ui-manifest] Fatal error: ${err instanceof Error ? err.message : String(err)}\n`);
  process.exit(1);
});
