import { resolve } from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type UserConfig } from 'vite';

export const WEB_ROOT = resolve(import.meta.dirname);

export interface VeronicaSpaConfigOptions {
  /** Directory name under `apps/web/spa/` and `apps/web/dist/`. */
  appName: 'studio' | 'control-plane' | 'public-surfaces';
  /** Vite public base URL (`'/'`, `'/admin/'`, `'/_public/'`). */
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
 * 3 independently built SPAs (`studio`, `control-plane`, `public-surfaces`).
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
    plugins: [react(), tailwindcss()],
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
