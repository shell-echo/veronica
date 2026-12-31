import { createVeronicaSpaConfig } from './vite.shared.ts';

const baseRaw = process.env.VITE_TENANT_CONSOLE_BASE?.trim() || '/tenant/';
const normalizedBase = baseRaw.endsWith('/') ? baseRaw : `${baseRaw}/`;

export default createVeronicaSpaConfig({
  appName: 'tenant-console',
  base: normalizedBase,
  devPort: Number.parseInt(process.env.VERONICA_DEV_TENANT_CONSOLE_PORT?.trim() || '3004', 10) || 3004,
  copyPublicDir: false,
});
