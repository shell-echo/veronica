'use client';

import React, { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from 'lucide-react';
import {
  dismissToast,
  getToastSnapshot,
  subscribeToasts,
  type ToastItem,
  type ToastVariant,
} from '@/lib/toast';
import { cn } from '@/lib/utils';

const EMPTY_TOASTS: ToastItem[] = [];

function getServerSnapshot(): ToastItem[] {
  return EMPTY_TOASTS;
}

function variantIcon(variant: ToastVariant): React.ReactNode {
  switch (variant) {
    case 'success':
      return <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-emerald-600 dark:text-emerald-400" />;
    case 'error':
      return <AlertCircle className="mt-0.5 size-4 shrink-0 text-destructive" />;
    case 'warning':
      return <AlertTriangle className="mt-0.5 size-4 shrink-0 text-amber-600 dark:text-amber-400" />;
    case 'info':
      return <Info className="mt-0.5 size-4 shrink-0 text-sky-600 dark:text-sky-400" />;
    default:
      return <Info className="mt-0.5 size-4 shrink-0 text-muted-foreground" />;
  }
}

function variantCardClasses(variant: ToastVariant): string {
  switch (variant) {
    case 'error':
      return 'border-destructive/35 bg-popover/95 text-popover-foreground';
    case 'warning':
      return 'border-amber-500/35 bg-popover/95 text-popover-foreground';
    case 'success':
      return 'border-emerald-500/30 bg-popover/95 text-popover-foreground';
    default:
      return 'border-border/80 bg-popover/95 text-popover-foreground';
  }
}

function ToastCard({ item }: { item: ToastItem }) {
  const [paused, setPaused] = useState(false);
  const remainingRef = useRef<number>(item.durationMs);
  const startedAtRef = useRef<number>(Date.now());
  const lastCreatedAtRef = useRef<number>(item.createdAt);

  // Reset countdown when a deduplicated or explicit-id toast is refreshed
  if (lastCreatedAtRef.current !== item.createdAt) {
    lastCreatedAtRef.current = item.createdAt;
    remainingRef.current = item.durationMs;
    startedAtRef.current = Date.now();
  }

  useEffect(() => {
    if (item.durationMs <= 0 || paused) return;
    startedAtRef.current = Date.now();
    const delay = Math.max(250, remainingRef.current);
    const timer = window.setTimeout(() => {
      dismissToast(item.id);
    }, delay);
    return () => {
      window.clearTimeout(timer);
      const elapsed = Date.now() - startedAtRef.current;
      remainingRef.current = Math.max(1200, remainingRef.current - elapsed);
    };
  }, [item.id, item.durationMs, item.createdAt, paused]);

  const isAssertive = item.variant === 'error' || item.variant === 'warning';

  return (
    <div
      data-slot="toast"
      data-variant={item.variant}
      role={isAssertive ? 'alert' : 'status'}
      aria-live={isAssertive ? 'assertive' : 'polite'}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
      className={cn(
        'pointer-events-auto flex w-full items-start gap-2.5 rounded-xl border px-3.5 py-2.5 shadow-lg shadow-black/10 backdrop-blur-md transition-all dark:shadow-black/40',
        'animate-[toast-in_170ms_cubic-bezier(0.16,1,0.3,1)]',
        variantCardClasses(item.variant),
      )}
    >
      {variantIcon(item.variant)}
      <div className="min-w-0 flex-1">
        <p className="text-[13px] font-medium leading-snug break-words">{item.title}</p>
        {item.description && (
          <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground break-words">
            {item.description}
          </p>
        )}
        {item.action && (
          <div className="mt-2">
            <button
              type="button"
              onClick={() => {
                item.action?.onClick();
                dismissToast(item.id);
              }}
              className="inline-flex h-6 items-center rounded-md bg-primary px-2 text-[11px] font-medium text-primary-foreground transition-opacity hover:opacity-90"
            >
              {item.action.label}
            </button>
          </div>
        )}
      </div>
      <button
        type="button"
        onClick={() => dismissToast(item.id)}
        aria-label="Dismiss notification"
        className="mt-0.5 inline-flex size-5 shrink-0 items-center justify-center rounded-md text-muted-foreground/75 transition-colors hover:bg-accent hover:text-foreground"
      >
        <X className="size-3.5" />
      </button>
    </div>
  );
}

export function Toaster() {
  const toasts = useSyncExternalStore(subscribeToasts, getToastSnapshot, getServerSnapshot);

  if (toasts.length === 0) return null;

  return (
    <div
      data-slot="toaster"
      aria-label="Notifications"
      className="pointer-events-none fixed top-[max(1rem,env(safe-area-inset-top))] left-1/2 z-[120] flex w-[min(420px,calc(100vw-1.5rem))] -translate-x-1/2 flex-col gap-2"
    >
      {toasts.map((item) => (
        <ToastCard key={item.id} item={item} />
      ))}
    </div>
  );
}
