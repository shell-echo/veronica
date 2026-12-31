import React, { useMemo } from 'react';
import { ShieldAlert } from 'lucide-react';
import {
  CONSERVATIVE_SCRIPTLESS_POLICY,
  TRACK2_SCRIPTLESS_CSP,
  verifyCompiledFragmentInBrowserDom,
  type CompiledScriptlessFragment,
  type CompilerOutputPolicy,
} from '@/lib/workspace/compilerOutputGuard';

/**
 * Track 2 Compiler-Only Scriptless Preview Frame.
 *
 * Security & Honesty Boundaries:
 * - Strictly accepts deterministic compiler-emitted `CompiledScriptlessFragment` payloads
 *   (NEVER raw user or model HTML) and verifies them through both structural and browser
 *   standard `DOMParser` validation before rendering.
 * - NEVER weakens `buildSandboxedPreviewDoc()` or static Boundary-2 `/frame`.
 * - Enforces `<iframe sandbox="" referrerPolicy="no-referrer">` with strict zero-network,
 *   zero-script CSP (`TRACK2_SCRIPTLESS_CSP`).
 */
export function CompilerOnlyScriptlessFrame({
  fragment,
  policy = CONSERVATIVE_SCRIPTLESS_POLICY,
  wrapperCss,
  viewportWidth,
  title,
  disclaimer,
  blockedTitle,
  frameless = false,
  fillHeight = false,
  heightClassName = 'h-[540px]',
}: {
  fragment: CompiledScriptlessFragment;
  policy?: CompilerOutputPolicy;
  wrapperCss: string;
  viewportWidth: number;
  title: string;
  disclaimer?: string;
  blockedTitle: string;
  frameless?: boolean;
  fillHeight?: boolean;
  heightClassName?: string;
}) {
  const safety = useMemo(
    () => verifyCompiledFragmentInBrowserDom(fragment.html, policy),
    [fragment.html, policy],
  );

  const srcDoc = useMemo(() => {
    if (!safety.safe) return '';
    return [
      '<!doctype html><html><head><meta charset="utf-8">',
      `<meta http-equiv="Content-Security-Policy" content="${TRACK2_SCRIPTLESS_CSP}">`,
      `<style>${wrapperCss}</style>`,
      `</head><body>${fragment.html}</body></html>`,
    ].join('');
  }, [fragment.html, safety.safe, wrapperCss]);

  if (!safety.safe) {
    return (
      <div
        role="alert"
        data-testid="track2-scriptless-blocked"
        className="rounded-xl border border-destructive/40 bg-destructive/5 p-3 text-xs text-destructive"
      >
        <div className="flex items-center gap-1.5 font-semibold">
          <ShieldAlert className="size-4 shrink-0" />
          <span>{blockedTitle}</span>
        </div>
        <ul className="mt-1.5 list-disc space-y-0.5 pl-4 font-mono text-[10.5px]">
          {safety.reasons.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
      </div>
    );
  }

  return (
    <div
      className={
        frameless
          ? fillHeight
            ? 'flex h-full min-h-0 w-full flex-1 flex-col'
            : 'flex w-full flex-col'
          : 'flex flex-col items-center gap-2'
      }
    >
      <div
        style={frameless ? undefined : { width: `min(100%, ${viewportWidth}px)` }}
        className={
          frameless
            ? fillHeight
              ? 'min-h-0 w-full flex-1 overflow-hidden'
              : 'w-full overflow-hidden'
            : 'overflow-hidden rounded-2xl border border-border/80 bg-background shadow-sm transition-[width] duration-200'
        }
      >
        <iframe
          title={title || 'Scriptless Compiled Preview'}
          sandbox=""
          referrerPolicy="no-referrer"
          srcDoc={srcDoc}
          className={`${fillHeight ? 'h-full' : heightClassName} w-full border-0`}
        />
      </div>
      {disclaimer && (
        <p className="px-2 pt-2 text-center text-[10.5px] leading-relaxed text-muted-foreground">
          {disclaimer}
        </p>
      )}
    </div>
  );
}
