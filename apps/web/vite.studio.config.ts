import { resolveEnabledOfficialPluginPackIds } from './plugins/packs/selection.ts';
import { createVeronicaSpaConfig } from './vite.shared.ts';

// Fail closed at build time if an unknown or malformed plugin pack token is configured.
resolveEnabledOfficialPluginPackIds();

const controlPlanePort = process.env.VERONICA_DEV_CONTROL_PLANE_PORT?.trim() || '3002';
const publicSurfacesPort = process.env.VERONICA_DEV_PUBLIC_PORT?.trim() || '3003';

export default createVeronicaSpaConfig({
  appName: 'studio',
  base: '/',
  devPort: Number.parseInt(process.env.VERONICA_DEV_WEB_PORT?.trim() || '3000', 10) || 3000,
  copyPublicDir: true,
  extraProxy: {
    '/admin': `http://127.0.0.1:${controlPlanePort}`,
    '/share': `http://127.0.0.1:${publicSurfacesPort}`,
    '/p': `http://127.0.0.1:${publicSurfacesPort}`,
    '/_public': `http://127.0.0.1:${publicSurfacesPort}`,
  },
});
