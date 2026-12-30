import { createVeronicaSpaConfig } from './vite.shared.ts';

const baseRaw = process.env.VITE_PUBLIC_SURFACES_BASE?.trim() || '/_public/';
const normalizedBase = baseRaw.endsWith('/') ? baseRaw : `${baseRaw}/`;

export default createVeronicaSpaConfig({
  appName: 'public-surfaces',
  base: normalizedBase,
  devPort: Number.parseInt(process.env.VERONICA_DEV_PUBLIC_PORT?.trim() || '3003', 10) || 3003,
  copyPublicDir: false,
});
