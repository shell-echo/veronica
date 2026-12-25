'use client';

import React from 'react';
import { AlertTriangle, CheckCircle2, Info, ListChecks } from 'lucide-react';
import { resolveLocalizedText, type StudioLocale } from '@/plugins/registry';
import {
  extractSafeFieldPath,
  type DeclarativeExtensionSpec,
} from '@/lib/capabilities/runtimeCatalog';
import { cn } from '@/lib/utils';

const ACCENT_DOT: Record<DeclarativeExtensionSpec['view_spec']['accent'], string> = {
  neutral: 'bg-muted-foreground/45',
  indigo: 'bg-indigo-400/75 dark:bg-indigo-300/70',
  emerald: 'bg-emerald-500/75 dark:bg-emerald-400/70',
  amber: 'bg-amber-500/75 dark:bg-amber-400/70',
  rose: 'bg-rose-500/75 dark:bg-rose-400/70',
};

function formatMetricValue(val: string | number | boolean | null, fmt: 'text' | 'number' | 'percent' | 'badge'): string {
  if (val === null) return '—';
  if (typeof val === 'boolean') return val ? 'true' : 'false';
  if (fmt === 'percent' && typeof val === 'number') {
    return `${Number.isFinite(val) ? (val <= 1 && val >= 0 ? Math.round(val * 100) : Math.round(val)) : val}%`;
  }
  return String(val);
}

/**
 * Strictly non-executable, safe declarative UI renderer for tenant extensions.
 * Renders typed view blocks via React text nodes only (zero raw HTML, zero eval, zero remote scripts).
 */
export function DeclarativeExtensionRenderer({
  spec,
  locale,
  payload,
  revisionLabel,
  compact = false,
}: {
  spec: DeclarativeExtensionSpec;
  locale: StudioLocale;
  payload?: unknown;
  revisionLabel?: string;
  compact?: boolean;
}) {
  const view = spec.view_spec;
  const title = resolveLocalizedText(view.title, locale);
  const subtitle = resolveLocalizedText(view.subtitle, locale);

  return (
    <div
      className={cn(
        'rounded-xl border border-border/80 bg-card/80 transition-colors',
        compact ? 'space-y-2.5 p-3' : 'space-y-3 p-4',
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            {view.accent !== 'neutral' && (
              <span
                aria-hidden="true"
                className={cn('size-1.5 shrink-0 rounded-full', ACCENT_DOT[view.accent] ?? ACCENT_DOT.neutral)}
              />
            )}
            <div className="truncate text-sm font-medium tracking-tight text-foreground">{title}</div>
          </div>
          {subtitle && <div className="mt-0.5 text-xs text-muted-foreground">{subtitle}</div>}
        </div>
        {revisionLabel && (
          <span className="shrink-0 rounded-md border border-border/70 bg-muted/45 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
            {revisionLabel}
          </span>
        )}
      </div>

      <div className="space-y-2.5">
        {view.blocks.map((block, idx) => {
          if (block.type === 'status_banner') {
            const iconTone =
              block.tone === 'success'
                ? 'text-emerald-600 dark:text-emerald-400/85'
                : block.tone === 'warning'
                  ? 'text-amber-600 dark:text-amber-400/85'
                  : 'text-muted-foreground';
            const Icon = block.tone === 'success' ? CheckCircle2 : block.tone === 'warning' ? AlertTriangle : Info;
            return (
              <div
                key={idx}
                className="flex items-start gap-2 rounded-lg border border-border/70 bg-muted/45 px-3 py-2 text-xs text-foreground/90"
              >
                <Icon className={cn('mt-0.5 size-3.5 shrink-0', iconTone)} />
                <span className="leading-relaxed">{resolveLocalizedText(block.text, locale)}</span>
              </div>
            );
          }

          if (block.type === 'markdown_note') {
            const bTitle = resolveLocalizedText(block.title, locale);
            return (
              <div key={idx} className="rounded-lg border border-border/60 bg-background/50 p-3">
                {bTitle && <div className="mb-1 text-xs font-medium text-foreground">{bTitle}</div>}
                <p className="whitespace-pre-wrap text-xs leading-relaxed text-muted-foreground">
                  {resolveLocalizedText(block.body, locale)}
                </p>
              </div>
            );
          }

          if (block.type === 'checklist') {
            const bTitle = resolveLocalizedText(block.title, locale);
            return (
              <div key={idx} className="rounded-lg border border-border/60 bg-background/50 p-3">
                {bTitle && (
                  <div className="mb-2 flex items-center gap-1.5 text-xs font-medium text-foreground">
                    <ListChecks className="size-3.5 text-muted-foreground" />
                    {bTitle}
                  </div>
                )}
                <ul className="space-y-1.5">
                  {block.items.map((item, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs leading-relaxed text-foreground/80">
                      <span className="mt-1.5 size-1 shrink-0 rounded-full bg-muted-foreground/55" />
                      <span>{resolveLocalizedText(item, locale)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            );
          }

          if (block.type === 'metric_grid') {
            return (
              <div key={idx} className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                {block.items.map((item, i) => {
                  const val = extractSafeFieldPath(payload, item.field_path);
                  return (
                    <div key={i} className="rounded-lg border border-border/60 bg-background/50 px-3 py-2">
                      <div className="truncate text-[10px] text-muted-foreground">
                        {resolveLocalizedText(item.label, locale)}
                      </div>
                      <div className="mt-0.5 truncate font-mono text-xs font-medium text-foreground">
                        {formatMetricValue(val, item.format)}
                      </div>
                    </div>
                  );
                })}
              </div>
            );
          }

          if (block.type === 'key_value') {
            const bTitle = resolveLocalizedText(block.title, locale);
            return (
              <div key={idx} className="rounded-lg border border-border/60 bg-background/50 p-3">
                {bTitle && <div className="mb-1.5 text-xs font-medium text-foreground">{bTitle}</div>}
                <dl className="grid grid-cols-[minmax(90px,auto)_1fr] gap-x-3 gap-y-1.5 text-xs">
                  {block.fields.map((f, i) => {
                    const val = extractSafeFieldPath(payload, f.field_path);
                    return (
                      <React.Fragment key={i}>
                        <dt className="text-muted-foreground">{resolveLocalizedText(f.label, locale)}</dt>
                        <dd className="break-all font-mono text-foreground/90">{val === null ? '—' : String(val)}</dd>
                      </React.Fragment>
                    );
                  })}
                </dl>
              </div>
            );
          }

          return null;
        })}
      </div>
    </div>
  );
}
