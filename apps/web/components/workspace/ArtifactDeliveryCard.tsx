'use client';

import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { Download, Expand, Eye, Image as ImageIcon, Maximize2, Minimize2, PanelRight, X } from 'lucide-react';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { deliveryPath, deliveryReceipt, deliveryStates, type Delivery } from '@/lib/workspace/artifacts';

const SAFE_INLINE_IMAGE_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp', 'image/gif']);
const MAX_INLINE_IMAGE_BYTES = 8 * 1024 * 1024;
const inflightThumbFetches = new Map<string, Promise<Blob | null>>();

function formatByteSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function fetchInlineImageBlob(url: string, mediaType: string, cacheKey: string): Promise<Blob | null> {
  const existing = inflightThumbFetches.get(cacheKey);
  if (existing) return existing;
  // Do NOT pass an AbortSignal to window.fetch: Next.js 16 dev fetch instrumentation
  // surfaces aborted fetch reasons into the Runtime Error Overlay on React StrictMode
  // unmount/remount even when caught. Logical cancellation in the caller handles unmount cleanly.
  const pending = fetch(url, {
    credentials: 'same-origin',
    redirect: 'error',
    cache: 'no-store',
  })
    .then((res) => (res.ok ? res.arrayBuffer() : null))
    .then((buf) => (buf && buf.byteLength > 0 ? new Blob([buf], { type: mediaType }) : null))
    .catch(() => null)
    .finally(() => {
      if (inflightThumbFetches.get(cacheKey) === pending) {
        inflightThumbFetches.delete(cacheKey);
      }
    });
  inflightThumbFetches.set(cacheKey, pending);
  return pending;
}

export function ArtifactDeliveryCard({ file, session, onPreview, compact = false }: {
  file: Delivery; session: string; onPreview: () => void; compact?: boolean;
}) {
  const zh = useI18n().locale === 'zh-CN';
  const proof = deliveryReceipt(file);
  const state = deliveryStates(file);
  const available = state.downloadable;
  const isInlineRasterImage =
    available &&
    SAFE_INLINE_IMAGE_TYPES.has((file.media_type || '').toLowerCase()) &&
    file.byte_length > 0 &&
    file.byte_length <= MAX_INLINE_IMAGE_BYTES;

  const [thumbUrl, setThumbUrl] = useState<string | null>(null);
  const [imgDims, setImgDims] = useState<{ w: number; h: number } | null>(null);
  const [lightboxOpen, setLightboxOpen] = useState(false);
  const [actualSize, setActualSize] = useState(false);

  const isTallImage = Boolean(imgDims && imgDims.h / Math.max(1, imgDims.w) > 1.8);
  const downloadHref = deliveryPath(session, file.revision_id, 'content');

  useEffect(() => {
    setImgDims(null);
    setLightboxOpen(false);
    setActualSize(false);
    if (!isInlineRasterImage || !session || !file.revision_id) {
      setThumbUrl(null);
      return;
    }
    let cancelled = false;
    let objectUrl: string | null = null;
    const key = `${session}:${file.revision_id}:${file.sha256 || ''}`;
    void fetchInlineImageBlob(downloadHref, file.media_type, key).then((blob) => {
      if (cancelled || !blob) return;
      objectUrl = URL.createObjectURL(blob);
      setThumbUrl(objectUrl);
    });
    return () => {
      cancelled = true;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [isInlineRasterImage, session, file.revision_id, file.media_type, file.sha256, downloadHref]);

  useEffect(() => {
    if (!lightboxOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setLightboxOpen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [lightboxOpen]);

  const statusBadges: Array<{ label: string; variant: 'secondary' | 'success' | 'warning' | 'outline' }> = [
    { label: zh ? '已生成' : 'Generated', variant: 'secondary' },
    {
      label: zh ? (state.structural ? '结构验收通过' : '结构验收失败') : 'Structure · ' + file.acceptance,
      variant: state.structural ? 'success' : 'warning',
    },
    ...(state.visual !== null
      ? [{
          label: zh ? (state.visual ? '视觉验收通过' : '视觉待修正') : (state.visual ? 'Visual passed' : 'Visual issues'),
          variant: (state.visual ? 'success' : 'warning') as 'success' | 'warning',
        }]
      : []),
    ...(!available
      ? [{
          label: zh ? '当前无法下载' : 'Download unavailable',
          variant: 'warning' as const,
        }]
      : []),
  ];

  const formatBadge = (() => {
    const ext = file.filename?.split('.').pop()?.trim().toUpperCase();
    if (ext && ext.length <= 6 && ext !== file.filename?.toUpperCase()) return ext;
    const sub = file.media_type?.split('/')[1]?.split('+')[0]?.trim().toUpperCase();
    return sub && sub.length <= 8 ? sub : 'FILE';
  })();

  return (
    <>
      <article
        data-testid="artifact-delivery-card"
        className="group/card flex flex-col gap-2 rounded-xl border border-border/80 bg-card/90 px-3 py-2.5 shadow-2xs transition-colors hover:border-foreground/25 hover:bg-card"
      >
        <div className="flex flex-wrap items-start gap-2.5">
          <button
            type="button"
            disabled={!available}
            onClick={available ? onPreview : undefined}
            className="mt-0.5 flex size-8 shrink-0 cursor-pointer items-center justify-center rounded-lg border border-border/75 bg-muted/55 text-foreground/85 transition-colors group-hover/card:border-foreground/20 disabled:cursor-default disabled:opacity-60"
            title={available ? (zh ? `在右侧预览 ${file.filename}` : `Preview ${file.filename}`) : undefined}
          >
            <FileTypeIcon filename={file.filename} mediaType={file.media_type} className="size-4" />
          </button>
          <div className="min-w-0 flex-1 basis-36 space-y-1">
            <div className="flex flex-wrap items-center gap-1.5">
              {available ? (
                <button
                  type="button"
                  onClick={onPreview}
                  className="max-w-full cursor-pointer truncate text-left text-xs font-medium text-foreground underline-offset-2 hover:underline"
                  title={file.filename}
                >
                  {file.filename}
                </button>
              ) : (
                <p className="truncate text-xs font-medium text-foreground" title={file.filename}>
                  {file.filename}
                </p>
              )}
              <Badge variant="secondary" className="h-4 px-1.5 font-mono text-[9.5px] font-medium uppercase">
                {formatBadge}
              </Badge>
              {file.alias && (
                <Badge variant="outline" className="h-4 px-1.5 font-mono text-[10px] font-normal">
                  {file.alias}
                </Badge>
              )}
            </div>
            {file.description && !compact && (
              <p className="line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">{file.description}</p>
            )}
            <p className="break-words font-mono text-[10.5px] text-muted-foreground">
              {formatByteSize(file.byte_length)}
              {imgDims ? ` · ${imgDims.w}×${imgDims.h}` : ''}
              {file.media_type ? ` · ${file.media_type}` : ''}
            </p>
            <ul className="flex flex-wrap gap-1 pt-0.5">
              {statusBadges.map((item, i) => (
                <li key={i}>
                  <Badge variant={item.variant} className="h-4 px-1.5 text-[10px] font-normal">
                    {item.label}
                  </Badge>
                </li>
              ))}
            </ul>
            {proof && (
              <details className="pt-0.5 break-all font-mono text-[10.5px] text-muted-foreground">
                <summary className="cursor-pointer select-none hover:text-foreground">
                  {proof.alias} {zh ? '文件读取凭据' : 'File read receipt'}
                </summary>
                <div className="mt-1 space-y-0.5 border-l border-border pl-2 text-[10px]">
                  <p>{proof.operation} · {proof.rule_version} · {zh ? '退出码' : 'Exit code'} {proof.exit_code}</p>
                  <p>{proof.execution_id} / {proof.tool_call_id}</p>
                  <p>{proof.revision_id}</p>
                  <p>{proof.input_digest} → {proof.output_digest}</p>
                </div>
              </details>
            )}
          </div>
          {available && (
            <div className="flex shrink-0 items-center gap-1.5">
              <Button type="button" variant="outline" size="xs" className="h-7 gap-1 px-2 text-[11px]" onClick={onPreview}>
                <Eye className="size-3" />
                {zh ? '预览' : 'Preview'}
              </Button>
              <Button asChild variant="secondary" size="xs" className="h-7 gap-1 px-2 text-[11px]">
                <a href={downloadHref} download={file.filename}>
                  <Download className="size-3" />
                  {zh ? '下载' : 'Download'}
                </a>
              </Button>
            </div>
          )}
        </div>

        {thumbUrl && !compact && (
          <button
            type="button"
            onClick={() => setLightboxOpen(true)}
            title={zh ? '点击查看完整原图' : 'Click to view full image'}
            className={`group relative flex w-full cursor-pointer items-center justify-center overflow-hidden rounded-lg border border-border/60 bg-zinc-950/85 transition-colors hover:border-primary/45 ${
              isTallImage ? 'h-56 p-0' : 'max-h-64 p-1.5'
            }`}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={thumbUrl}
              alt={file.filename}
              loading="lazy"
              onLoad={(e) => {
                const el = e.currentTarget;
                if (el.naturalWidth > 0 && el.naturalHeight > 0) {
                  setImgDims({ w: el.naturalWidth, h: el.naturalHeight });
                }
              }}
              className={
                isTallImage
                  ? 'h-full w-full object-cover object-top'
                  : 'max-h-[244px] w-auto max-w-full rounded object-contain'
              }
            />
            {isTallImage && (
              <span
                aria-hidden="true"
                className="pointer-events-none absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-zinc-950/90 via-zinc-950/45 to-transparent"
              />
            )}
            <span className="pointer-events-none absolute bottom-2 right-2 inline-flex items-center gap-1 rounded-md border border-white/15 bg-zinc-950/85 px-2 py-0.5 text-[10px] text-zinc-100 backdrop-blur-xs transition-colors group-hover:border-white/30 group-hover:bg-zinc-900">
              <Expand className="size-2.5" />
              {isTallImage && imgDims
                ? (zh ? `查看完整长图 · ${imgDims.w}×${imgDims.h}` : `View full image · ${imgDims.w}×${imgDims.h}`)
                : (zh ? '查看原图' : 'View full')}
            </span>
          </button>
        )}
      </article>

      {lightboxOpen && thumbUrl && typeof document !== 'undefined' && createPortal(
        <div
          role="dialog"
          aria-modal="true"
          aria-label={file.filename}
          className="fixed inset-0 z-50 flex flex-col bg-zinc-950/88 backdrop-blur-xs"
          onClick={(e) => {
            if (e.target === e.currentTarget) setLightboxOpen(false);
          }}
        >
          <div className="flex shrink-0 items-center justify-between gap-3 border-b border-white/10 bg-zinc-950/95 px-4 py-2.5 text-zinc-100">
            <div className="flex min-w-0 items-center gap-2">
              <ImageIcon className="size-4 shrink-0 text-zinc-400" />
              <span className="truncate text-xs font-medium">{file.filename}</span>
              <span className="shrink-0 font-mono text-[11px] text-zinc-400">
                {imgDims ? `${imgDims.w}×${imgDims.h} · ` : ''}{formatByteSize(file.byte_length)}
              </span>
            </div>
            <div className="flex shrink-0 items-center gap-1.5">
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-7 gap-1 border-white/15 bg-white/5 px-2 text-[11px] text-zinc-100 hover:bg-white/10"
                onClick={() => setActualSize((v) => !v)}
              >
                {actualSize ? <Minimize2 className="size-3" /> : <Maximize2 className="size-3" />}
                {actualSize ? (zh ? '适应宽度' : 'Fit width') : (zh ? '原始尺寸 1:1' : 'Actual size 1:1')}
              </Button>
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="h-7 gap-1 border-white/15 bg-white/5 px-2 text-[11px] text-zinc-100 hover:bg-white/10"
                onClick={() => {
                  setLightboxOpen(false);
                  onPreview();
                }}
              >
                <PanelRight className="size-3" />
                {zh ? '右侧打开' : 'Open in panel'}
              </Button>
              <Button
                asChild
                variant="secondary"
                size="xs"
                className="h-7 gap-1 px-2 text-[11px]"
              >
                <a href={downloadHref} download={file.filename}>
                  <Download className="size-3" />
                  {zh ? '完整下载' : 'Download'}
                </a>
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="icon-sm"
                className="size-7 text-zinc-300 hover:bg-white/10 hover:text-white"
                aria-label={zh ? '关闭预览' : 'Close viewer'}
                onClick={() => setLightboxOpen(false)}
              >
                <X className="size-4" />
              </Button>
            </div>
          </div>
          <div
            className="min-h-0 flex-1 overflow-auto p-4 sm:p-6"
            onClick={(e) => {
              if (e.target === e.currentTarget) setLightboxOpen(false);
            }}
          >
            <div className="mx-auto flex w-fit min-w-full justify-center">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={thumbUrl}
                alt={file.filename}
                className={
                  actualSize
                    ? 'block max-w-none rounded-md border border-white/10 bg-zinc-900 shadow-2xl'
                    : 'block h-auto w-auto max-w-[min(100%,1120px)] rounded-md border border-white/10 bg-zinc-900 shadow-2xl'
                }
              />
            </div>
          </div>
        </div>,
        document.body,
      )}
    </>
  );
}
