import { existsSync, statSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { dirname, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HOOKS_INSTALLED_SYMBOL = Symbol.for('veronica.standalone.tsAliasHooksInstalled');
const WEB_ROOT = resolve(import.meta.dirname, '..', '..');
const WEB_ROOT_PREFIX = WEB_ROOT.endsWith(sep) ? WEB_ROOT : `${WEB_ROOT}${sep}`;

const EXTENSION_CANDIDATES = ['', '.ts', '.tsx', '.mts', '.mjs', '/index.ts', '/index.tsx', '/index.mjs'];

function isRegularFile(filePath: string): boolean {
  try {
    return existsSync(filePath) && statSync(filePath).isFile();
  } catch {
    return false;
  }
}

function isWithinWebRoot(candidate: string): boolean {
  return candidate === WEB_ROOT || candidate.startsWith(WEB_ROOT_PREFIX);
}

function resolveCandidateFile(basePath: string): string | null {
  for (const suffix of EXTENSION_CANDIDATES) {
    const candidate = suffix ? `${basePath}${suffix}` : basePath;
    if (!isWithinWebRoot(candidate)) continue;
    if (isRegularFile(candidate)) {
      return candidate;
    }
  }
  return null;
}

/**
 * Register synchronous Node 26 module resolution hooks so standalone BFF execution can
 * directly import existing `apps/web/app/api/**` and `apps/web/server/**` TypeScript modules
 * that use `@/*` path aliases or extensionless relative `.ts` imports without external bundlers.
 */
export function ensureWebTsAliasHooks(): void {
  const g = globalThis as Record<symbol, unknown>;
  if (g[HOOKS_INSTALLED_SYMBOL]) return;

  registerHooks({
    resolve(specifier, context, nextResolve) {
      if (specifier.startsWith('@/')) {
        const relPath = specifier.slice(2);
        const basePath = resolve(WEB_ROOT, relPath);
        const resolved = resolveCandidateFile(basePath);
        if (resolved) {
          return nextResolve(pathToFileURL(resolved).href, context);
        }
      }

      if (
        (specifier.startsWith('./') || specifier.startsWith('../')) &&
        context.parentURL?.startsWith('file://')
      ) {
        try {
          return nextResolve(specifier, context);
        } catch (err) {
          const parentPath = fileURLToPath(context.parentURL);
          if (isWithinWebRoot(parentPath)) {
            const basePath = resolve(dirname(parentPath), specifier);
            const resolved = resolveCandidateFile(basePath);
            if (resolved) {
              return nextResolve(pathToFileURL(resolved).href, context);
            }
          }
          throw err;
        }
      }

      return nextResolve(specifier, context);
    },
  });

  g[HOOKS_INSTALLED_SYMBOL] = true;
}
