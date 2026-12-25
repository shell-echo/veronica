export type ToastVariant = 'default' | 'success' | 'info' | 'warning' | 'error';

export interface ToastAction {
  label: string;
  onClick: () => void;
}

export interface ToastOptions {
  id?: string;
  description?: string;
  durationMs?: number;
  action?: ToastAction;
}

export interface ToastItem {
  id: string;
  variant: ToastVariant;
  title: string;
  description?: string;
  durationMs: number;
  action?: ToastAction;
  createdAt: number;
}

const MAX_TOASTS = 5;
const DEDUPE_WINDOW_MS = 1200;

const DEFAULT_DURATION_MS: Record<ToastVariant, number> = {
  default: 3200,
  info: 3400,
  success: 3000,
  warning: 4600,
  error: 5600,
};

type Listener = () => void;

let toastsState: ToastItem[] = [];
const listeners = new Set<Listener>();
let seqCounter = 0;

function emit(): void {
  for (const listener of listeners) {
    listener();
  }
}

export function getToastSnapshot(): ToastItem[] {
  return toastsState;
}

export function subscribeToasts(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

function pushToast(variant: ToastVariant, title: string, options: ToastOptions = {}): string {
  const cleanTitle = title.trim();
  const cleanDescription = options.description?.trim() || undefined;
  if (!cleanTitle) return '';

  const now = Date.now();
  const durationMs =
    typeof options.durationMs === 'number' && Number.isFinite(options.durationMs)
      ? Math.max(0, options.durationMs)
      : DEFAULT_DURATION_MS[variant];

  // Replace existing toast with the same explicit id
  if (options.id) {
    const idx = toastsState.findIndex((item) => item.id === options.id);
    if (idx !== -1) {
      const updated: ToastItem = {
        id: options.id,
        variant,
        title: cleanTitle,
        description: cleanDescription,
        durationMs,
        action: options.action,
        createdAt: now,
      };
      const next = toastsState.slice();
      next[idx] = updated;
      toastsState = next;
      emit();
      return options.id;
    }
  } else {
    // Deduplicate rapid identical notifications (e.g. double-clicks or retries)
    const dupIdx = toastsState.findIndex(
      (item) =>
        item.variant === variant &&
        item.title === cleanTitle &&
        item.description === cleanDescription &&
        now - item.createdAt <= DEDUPE_WINDOW_MS,
    );
    if (dupIdx !== -1) {
      const existing = toastsState[dupIdx];
      const refreshed: ToastItem = {
        ...existing,
        durationMs,
        action: options.action ?? existing.action,
        createdAt: now,
      };
      const next = toastsState.slice();
      next[dupIdx] = refreshed;
      toastsState = next;
      emit();
      return existing.id;
    }
  }

  const id = options.id || `toast-${now}-${++seqCounter}`;
  const entry: ToastItem = {
    id,
    variant,
    title: cleanTitle,
    description: cleanDescription,
    durationMs,
    action: options.action,
    createdAt: now,
  };

  const next = [...toastsState, entry];
  toastsState = next.length > MAX_TOASTS ? next.slice(next.length - MAX_TOASTS) : next;
  emit();
  return id;
}

export function dismissToast(id?: string): void {
  if (!id) {
    if (toastsState.length === 0) return;
    toastsState = [];
    emit();
    return;
  }
  const next = toastsState.filter((item) => item.id !== id);
  if (next.length === toastsState.length) return;
  toastsState = next;
  emit();
}

export interface ToastApi {
  (title: string, options?: ToastOptions): string;
  success: (title: string, options?: ToastOptions) => string;
  info: (title: string, options?: ToastOptions) => string;
  warning: (title: string, options?: ToastOptions) => string;
  error: (title: string, options?: ToastOptions) => string;
  dismiss: (id?: string) => void;
}

export const toast: ToastApi = Object.assign(
  (title: string, options?: ToastOptions) => pushToast('default', title, options),
  {
    success: (title: string, options?: ToastOptions) => pushToast('success', title, options),
    info: (title: string, options?: ToastOptions) => pushToast('info', title, options),
    warning: (title: string, options?: ToastOptions) => pushToast('warning', title, options),
    error: (title: string, options?: ToastOptions) => pushToast('error', title, options),
    dismiss: dismissToast,
  },
);
