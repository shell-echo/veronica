import { env } from 'node:process';

// Vite 8 compiles React 19 TSX natively via Oxc (automatic JSX runtime).
// Forward `/api` and `/healthz` to the Veronica BFF with `changeOrigin: false`
// so the browser `Host` and `Origin` stay aligned for BFF `verifySameOrigin` checks.
const bffTarget = env.VERONICA_BFF_URL?.trim() || 'http://127.0.0.1:3000';

export default {
  oxc: {
    jsx: {
      runtime: 'automatic' as const,
    },
  },
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: bffTarget,
        changeOrigin: false,
      },
      '/healthz': {
        target: bffTarget,
        changeOrigin: false,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
  },
};
