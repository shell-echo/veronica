import { readFile } from 'node:fs/promises';
import path from 'node:path';

export const dynamic = 'force-static';

export async function GET() {
  const bundle = await readFile(path.join(process.cwd(), 'node_modules/mermaid/dist/mermaid.min.js'));
  return new Response(bundle.toString('base64'), { headers: { 'Content-Type': 'text/plain' } });
}
