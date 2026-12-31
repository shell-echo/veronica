#!/usr/bin/env node
/**
 * Zero-dependency parallel npm/pnpm script runner.
 * Runs each passed script name (via `pnpm run <script>`) concurrently and exits
 * non-zero if any child fails, preserving clear per-task log prefixes.
 */
import { spawn } from 'node:child_process';

const scripts = process.argv.slice(2).filter((s) => s.trim().length > 0);
if (scripts.length === 0) {
  console.error('Usage: node scripts/run-parallel.mjs <script1> <script2> ...');
  process.exit(2);
}

const pnpmBin = process.platform === 'win32' ? 'pnpm.cmd' : 'pnpm';
const children = new Set();
let firstFailure = 0;

function runOne(scriptName) {
  return new Promise((resolve) => {
    const started = Date.now();
    const child = spawn(pnpmBin, ['run', scriptName], {
      cwd: process.cwd(),
      env: process.env,
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    children.add(child);
    let out = '';
    child.stdout.on('data', (chunk) => {
      out += chunk.toString();
    });
    child.stderr.on('data', (chunk) => {
      out += chunk.toString();
    });
    child.on('error', (err) => {
      children.delete(child);
      if (firstFailure === 0) firstFailure = 1;
      console.error(`[parallel:${scriptName}] spawn error: ${err.message}`);
      resolve({ scriptName, code: 1, ms: Date.now() - started, out });
    });
    child.on('close', (code) => {
      children.delete(child);
      const exitCode = code ?? 1;
      if (exitCode !== 0 && firstFailure === 0) {
        firstFailure = exitCode;
      }
      resolve({ scriptName, code: exitCode, ms: Date.now() - started, out });
    });
  });
}

const wallStart = Date.now();
const results = await Promise.all(scripts.map(runOne));
for (const r of results) {
  const status = r.code === 0 ? 'OK' : `FAIL(${r.code})`;
  console.log(`[parallel] ${status} ${r.scriptName} (${(r.ms / 1000).toFixed(2)}s)`);
  if (r.code !== 0) {
    process.stderr.write(`\n--- Output from ${r.scriptName} ---\n${r.out}\n`);
  }
}
console.log(`[parallel] Done in ${((Date.now() - wallStart) / 1000).toFixed(2)}s`);
process.exit(firstFailure);
