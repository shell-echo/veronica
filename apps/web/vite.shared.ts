import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type Plugin, type UserConfig } from 'vite';

export const WEB_ROOT = resolve(import.meta.dirname);

const BRAND_ICON_FILES = ['icon.png', 'logo.png'] as const;

/**
 * Emit ONLY tiny brand icon assets (`icon.png`, `logo.png`) for split SPAs that disable
 * `copyPublicDir` (so the ~3 MB `public/diagram-library` stays strictly inside `dist/studio`),
 * rewrite base-relative `./icon.png` links in `index.html` to `${base}icon.png`, and serve
 * them during Vite dev mode.
 */
function createBrandIconAssetsPlugin(base: string): Plugin {
  const normalizedBase = base.endsWith('/') ? base : `${base}/`;
  const iconFiles = new Map<string, string>(
    BRAND_ICON_FILES.map((name) => [name, resolve(WEB_ROOT, 'public', name)]),
  );

  return {
    name: 'veronica-brand-icon-assets',
    transformIndexHtml: {
      order: 'pre',
      handler(html) {
        return html.replace(/href=(["'])\.\/icon\.png\1/g, `href=$1${normalizedBase}icon.png$1`);
      },
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const rawPath = (req.url ?? '').split('?', 1)[0];
        for (const [name, absPath] of iconFiles) {
          if (rawPath === `${normalizedBase}${name}` || rawPath === `/${name}`) {
            if (!existsSync(absPath)) break;
            const buf = readFileSync(absPath);
            res.statusCode = 200;
            res.setHeader('Content-Type', 'image/png');
            res.setHeader('Content-Length', String(buf.byteLength));
            res.setHeader('Cache-Control', 'public, max-age=300');
            res.end(req.method?.toUpperCase() === 'HEAD' ? undefined : buf);
            return;
          }
        }
        next();
      });
    },
    generateBundle() {
      for (const [name, absPath] of iconFiles) {
        if (!existsSync(absPath)) {
          throw new Error(`veronica-brand-icon-missing:${name}`);
        }
        this.emitFile({
          type: 'asset',
          fileName: name,
          source: readFileSync(absPath),
        });
      }
    },
  };
}

export interface VeronicaSpaConfigOptions {
  /** Directory name under `apps/web/spa/` and `apps/web/dist/`. */
  appName: 'studio' | 'tenant-console' | 'control-plane' | 'public-surfaces';
  /** Vite public base URL (`'/'`, `'/tenant/'`, `'/admin/'`, `'/_public/'`). */
  base: string;
  /** Dev server port when running standalone. */
  devPort: number;
  /** Copy `apps/web/public` into this bundle's `dist/` output (enabled for studio only to avoid duplicating assets). */
  copyPublicDir?: boolean;
  /** Optional extra `server.proxy` entries. */
  extraProxy?: Record<string, string>;
}

function buildDevProxy(bffTarget: string, extra?: Record<string, string>) {
  return {
    '/api': { target: bffTarget, changeOrigin: false },
    '/healthz': { target: bffTarget, changeOrigin: false },
    '/diagram-library': { target: bffTarget, changeOrigin: false },
    ...(extra ?? {}),
  };
}

/**
 * Shared Vite 8 + React 19 + Tailwind CSS v4 configuration factory for Veronica's
 * 4 independently built SPAs (`studio`, `tenant-console`, `control-plane`, `public-surfaces`).
 */
export function createVeronicaSpaConfig(options: VeronicaSpaConfigOptions): UserConfig {
  const bffPort = process.env.BFF_PORT?.trim() || '3001';
  const bffTarget = process.env.VERONICA_DEV_BFF_URL?.trim() || `http://127.0.0.1:${bffPort}`;

  return defineConfig({
    root: resolve(WEB_ROOT, 'spa', options.appName),
    base: options.base,
    envDir: WEB_ROOT,
    envPrefix: ['VITE_', 'NEXT_PUBLIC_'],
    publicDir: options.copyPublicDir ? resolve(WEB_ROOT, 'public') : false,
    plugins: [
      react(),
      tailwindcss(),
      ...(!options.copyPublicDir ? [createBrandIconAssetsPlugin(options.base)] : []),
    ],
    resolve: {
      alias: {
        '@': WEB_ROOT,
      },
    },
    server: {
      host: '127.0.0.1',
      port: options.devPort,
      strictPort: false,
      fs: {
        allow: [WEB_ROOT],
      },
      proxy: buildDevProxy(bffTarget, options.extraProxy),
    },
    build: {
      outDir: resolve(WEB_ROOT, 'dist', options.appName),
      emptyOutDir: true,
      sourcemap: false,
      target: 'es2022',
    },
  });
}
