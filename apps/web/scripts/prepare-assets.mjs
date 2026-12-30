import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const webRoot = resolve(__dirname, '..');

const mermaidPath = resolve(webRoot, 'node_modules/mermaid/dist/mermaid.min.js');
const outputPath = resolve(webRoot, 'public/diagram-library');

const bundle = readFileSync(mermaidPath);
const base64 = bundle.toString('base64');
if (!/^[A-Za-z0-9+/]+=*$/.test(base64) || base64.length === 0) {
  throw new Error('prepare-assets-invalid-mermaid-base64');
}

mkdirSync(dirname(outputPath), { recursive: true });
writeFileSync(outputPath, base64, 'utf8');
process.stdout.write(
  `[prepare-assets] Wrote ${outputPath} (${bundle.byteLength} bytes raw -> ${base64.length} chars base64)\n`,
);
