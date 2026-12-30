import { createVeronicaSpaConfig } from './vite.shared.ts';

const baseRaw = process.env.VITE_CONTROL_PLANE_BASE?.trim() || '/admin/';
const normalizedBase = baseRaw.endsWith('/') ? baseRaw : `${baseRaw}/`;

export default createVeronicaSpaConfig({
  appName: 'control-plane',
  base: normalizedBase,
  devPort: Number.parseInt(process.env.VERONICA_DEV_CONTROL_PLANE_PORT?.trim() || '3002', 10) || 3002,
  copyPublicDir: false,
});
