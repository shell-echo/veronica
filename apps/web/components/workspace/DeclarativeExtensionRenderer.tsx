'use client';

import React from 'react';
import { AlertTriangle, CheckCircle2, Info, ListChecks } from 'lucide-react';
import { resolveLocalizedText, type StudioLocale } from '@/plugins/registry';
import {
  extractSafeFieldPath,
  type DeclarativeExtensionSpec,
} from '@/lib/capabilities/runtimeCatalog';
import { cn } from '@/lib/utils';

const ACCENT_BORDER: Record<DeclarativeExtensionSpec['view_spec']['accent'], string> = {
  neutral: 'border-border/80 bg-card/70',
  indigo: 'border-indigo-500/30 bg-indigo-500/[0.04]',
  emerald: 'border-emerald-500/30 bg-emerald-500/[0.04]',
  amber: 'border-amber-500/30 bg-amber-500/[0.04]',
  rose: 'border-rose-500/30 bg-rose-500/[0.04]',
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
        'rounded-xl border transition-colors',
        ACCENT_BORDER[view.accent] ?? ACCENT_BORDER.neutral,
        compact ? 'p-3 space-y-2.5' : 'p-4 space-y-3',
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="text-sm font-semibold text-foreground">{title}</div>
          {subtitle && <div className="mt-0.5 text-xs text-muted-foreground">{subtitle}</div>}
        </div>
        {revisionLabel && (
          <span className="shrink-0 rounded border border-border/70 bg-background/80 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
            {revisionLabel}
          </span>
        )}
      </div>

      <div className="space-y-2.5">
        {view.blocks.map((block, idx) => {
          if (block.type === 'status_banner') {
            const toneStyle =
              block.tone === 'success'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
                : block.tone === 'warning'
                  ? 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300'
                  : 'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300';
            const Icon = block.tone === 'success' ? CheckCircle2 : block.tone === 'warning' ? AlertTriangle : Info;
            return (
              <div key={idx} className={cn('flex items-start gap-2 rounded-lg border px-3 py-2 text-xs', toneStyle)}>
                <Icon className="mt-0.5 size-3.5 shrink-0" />
                <span className="leading-relaxed">{resolveLocalizedText(block.text, locale)}</span>
              </div>
            );
          }

          if (block.type === 'markdown_note') {
            const bTitle = resolveLocalizedText(block.title, locale);
            return (
              <div key={idx} className="rounded-lg border border-border/60 bg-background/70 p-3">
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
              <div key={idx} className="rounded-lg border border-border/60 bg-background/70 p-3">
                {bTitle && (
                  <div className="mb-1.5 flex items-center gap-1.5 text-xs font-medium text-foreground">
                    <ListChecks className="size-3.5 text-primary" />
                    {bTitle}
                  </div>
                )}
                <ul className="space-y-1">
                  {block.items.map((item, i) => (
                    <li key={i} className="flex items-start gap-2 text-xs text-muted-foreground">
                      <span className="mt-1 size-1.5 shrink-0 rounded-full bg-primary/70" />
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
                    <div key={i} className="rounded-lg border border-border/60 bg-background/80 px-2.5 py-2">
                      <div className="truncate text-[10px] text-muted-foreground">
                        {resolveLocalizedText(item.label, locale)}
                      </div>
                      <div className="mt-0.5 truncate font-mono text-xs font-semibold text-foreground">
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
              <div key={idx} className="rounded-lg border border-border/60 bg-background/70 p-3">
                {bTitle && <div className="mb-1.5 text-xs font-medium text-foreground">{bTitle}</div>}
                <dl className="grid grid-cols-[minmax(90px,auto)_1fr] gap-x-3 gap-y-1 text-xs">
                  {block.fields.map((f, i) => {
                    const val = extractSafeFieldPath(payload, f.field_path);
                    return (
                      <React.Fragment key={i}>
                        <dt className="text-muted-foreground">{resolveLocalizedText(f.label, locale)}</dt>
                        <dd className="break-all font-mono text-foreground">{val === null ? '—' : String(val)}</dd>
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
