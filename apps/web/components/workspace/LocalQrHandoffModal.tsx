'use client';

/**
 * Domain-neutral Local QR & Mobile Handoff Modal (CAP-05 / CAP-14).
 *
 * Security & honesty invariants:
 * - Generates QR SVG 100% locally via `renderQrSvgString` (ZERO third-party QR image services).
 * - Automatically detects non-routable local/private hosts (`localhost`, RFC1918, `.local`)
 *   and highlights a governed ZIP download fallback.
 * - Displays live TTL countdown, one-click revocation, and honest 4-state progress where
 *   `user_confirmed` is clearly marked as caller self-reported (never third-party proof).
 */

import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Archive,
  Check,
  Clock,
  Copy,
  QrCode,
  ShieldOff,
  X,
} from 'lucide-react';
import { encodeQrMatrix, isPrivateOrLocalHandoffHost } from '@/lib/workspace/qrSvg';
import { cn } from '@/lib/utils';

export type HandoffLifecycleState =
  | 'ready'
  | 'handoff_issued'
  | 'launch_requested'
  | 'user_confirmed'
  | 'revoked'
  | 'expired';

export interface LocalQrHandoffModalProps {
  open: boolean;
  title: string;
  handoffUrl: string;
  expiresAtUnixSec: number;
  status: HandoffLifecycleState;
  locale?: 'zh' | 'en';
  busy?: boolean;
  onClose: () => void;
  onRevoke?: () => void;
  onConfirm?: () => void;
  onDownloadZipFallback?: () => void;
}

const STATE_STEPS: readonly HandoffLifecycleState[] = [
  'ready',
  'handoff_issued',
  'launch_requested',
  'user_confirmed',
];

function formatRemaining(expiresAtUnixSec: number, nowMs: number): string {
  const sec = Math.max(0, Math.floor(expiresAtUnixSec - nowMs / 1000));
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function LocalQrHandoffModal({
  open,
  title,
  handoffUrl,
  expiresAtUnixSec,
  status,
  locale = 'en',
  busy = false,
  onClose,
  onRevoke,
  onConfirm,
  onDownloadZipFallback,
}: LocalQrHandoffModalProps) {
  const zh = locale === 'zh';
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!open) return;
    const id = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [open]);

  const privateHost = useMemo(() => isPrivateOrLocalHandoffHost(handoffUrl), [handoffUrl]);

  const qrMatrix = useMemo(() => {
    if (!open || !handoffUrl) return null;
    try {
      return encodeQrMatrix(handoffUrl);
    } catch {
      return null;
    }
  }, [open, handoffUrl]);

  const qrPathData = useMemo(() => {
    if (!qrMatrix) return '';
    const quiet = 4;
    const cmds: string[] = [];
    for (let r = 0; r < qrMatrix.size; r++) {
      const row = qrMatrix.modules[r];
      for (let c = 0; c < qrMatrix.size; c++) {
        if (row[c]) cmds.push(`M${c + quiet},${r + quiet}h1v1h-1z`);
      }
    }
    return cmds.join('');
  }, [qrMatrix]);

  const handleCopy = useCallback(async () => {
    if (!handoffUrl) return;
    try {
      await navigator.clipboard.writeText(handoffUrl);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard error
    }
  }, [handoffUrl]);

  if (!open) return null;

  const isTerminal = status === 'revoked' || status === 'expired' || expiresAtUnixSec * 1000 <= nowMs;
  const activeStepIdx = STATE_STEPS.indexOf(status);

  const labelForStep = (step: HandoffLifecycleState): string => {
    if (zh) {
      switch (step) {
        case 'ready': return '已就绪';
        case 'handoff_issued': return '凭证已签发';
        case 'launch_requested': return '移动端已拉起';
        case 'user_confirmed': return '用户自述完成';
        default: return step;
      }
    }
    switch (step) {
      case 'ready': return 'Ready';
      case 'handoff_issued': return 'Issued';
      case 'launch_requested': return 'Opened';
      case 'user_confirmed': return 'Self-Confirmed';
      default: return step;
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      data-testid="local-qr-handoff-modal"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs"
    >
      <div className="w-full max-w-md space-y-4 rounded-2xl border border-zinc-800 bg-zinc-950 p-5 text-zinc-100 shadow-2xl">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2">
            <QrCode className="size-4 text-sky-400" />
            <h2 className="text-sm font-semibold">{title}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-zinc-400 hover:bg-zinc-800 hover:text-zinc-100"
            aria-label={zh ? '关闭' : 'Close'}
          >
            <X className="size-4" />
          </button>
        </div>

        {/* 4-state indicator */}
        <ol className="grid grid-cols-4 gap-1.5 text-center text-[10px]">
          {STATE_STEPS.map((step, idx) => {
            const reached = !isTerminal && activeStepIdx >= idx;
            return (
              <li
                key={step}
                className={cn(
                  'rounded-md border px-1.5 py-1 font-medium',
                  reached
                    ? 'border-sky-500/50 bg-sky-500/15 text-sky-200'
                    : 'border-zinc-800 bg-zinc-900 text-zinc-500',
                )}
              >
                {labelForStep(step)}
              </li>
            );
          })}
        </ol>

        {privateHost && (
          <div
            data-testid="qr-private-host-warning"
            className="flex items-start gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200"
          >
            <AlertTriangle className="mt-0.5 size-4 shrink-0 text-amber-400" />
            <div className="space-y-1">
              <p className="font-medium">
                {zh ? '当前为本地/私网地址，手机外网无法直连' : 'Local or private network URL detected'}
              </p>
              <p className="text-amber-300/90">
                {zh
                  ? '请确保手机与当前主机处于同一可达网络，或直接降级使用治理型 ZIP 打包下载。'
                  : 'Mobile devices outside your LAN cannot reach this host. Use the governed ZIP export fallback instead.'}
              </p>
            </div>
          </div>
        )}

        {/* Local offline QR SVG */}
        <div className="flex flex-col items-center gap-2 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
          {qrMatrix && !isTerminal ? (
            <svg
              viewBox={`0 0 ${qrMatrix.size + 8} ${qrMatrix.size + 8}`}
              width={216}
              height={216}
              shapeRendering="crispEdges"
              role="img"
              aria-label="Handoff QR Code"
              className="rounded-lg bg-white p-1"
            >
              <rect width={qrMatrix.size + 8} height={qrMatrix.size + 8} fill="#ffffff" />
              <path d={qrPathData} fill="#111827" />
            </svg>
          ) : (
            <div className="flex h-[216px] w-[216px] items-center justify-center rounded-lg border border-dashed border-zinc-700 text-xs text-zinc-400">
              {isTerminal
                ? zh ? '交接凭证已失效或已撤销' : 'Handoff expired or revoked'
                : zh ? '链接超出本地 QR 长度上限' : 'URL exceeds QR capacity'}
            </div>
          )}

          <div className="flex items-center gap-2 text-xs text-zinc-400">
            <Clock className="size-3.5 text-sky-400" />
            <span className="font-mono">
              {isTerminal
                ? zh ? '已失效' : 'Expired'
                : `${zh ? '剩余有效期' : 'Expires in'} ${formatRemaining(expiresAtUnixSec, nowMs)}`}
            </span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <input
            type="text"
            readOnly
            value={handoffUrl}
            aria-label="Handoff URL"
            className="min-w-0 flex-1 rounded-lg border border-zinc-800 bg-zinc-900 px-2.5 py-1.5 font-mono text-[11px] text-zinc-300"
          />
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-zinc-700 bg-zinc-900 px-2.5 py-1.5 text-xs text-zinc-100 hover:bg-zinc-800"
          >
            {copied ? <Check className="size-3.5 text-emerald-400" /> : <Copy className="size-3.5" />}
            {copied ? (zh ? '已复制' : 'Copied') : (zh ? '复制' : 'Copy')}
          </button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-zinc-800 pt-3">
          <div className="flex items-center gap-2">
            {onDownloadZipFallback && (
              <button
                type="button"
                onClick={onDownloadZipFallback}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs font-medium text-zinc-100 hover:bg-zinc-800 disabled:opacity-50"
              >
                <Archive className="size-3.5 text-sky-400" />
                {zh ? 'ZIP 降级下载' : 'ZIP Fallback'}
              </button>
            )}
            {onRevoke && !isTerminal && (
              <button
                type="button"
                onClick={onRevoke}
                disabled={busy}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-200 hover:bg-rose-500/20 disabled:opacity-50"
              >
                <ShieldOff className="size-3.5" />
                {zh ? '立即撤权' : 'Revoke'}
              </button>
            )}
          </div>

          {onConfirm && !isTerminal && status !== 'user_confirmed' && (
            <button
              type="button"
              onClick={onConfirm}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-sky-500 disabled:opacity-50"
            >
              <Check className="size-3.5" />
              {zh ? '标记已完成' : 'Mark Confirmed'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
