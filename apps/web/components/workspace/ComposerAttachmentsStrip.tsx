'use client';

import React, { useState } from 'react';
import { AlertCircle, CheckCircle2, Loader2, X } from 'lucide-react';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import {
  formatAttachmentBytes,
  type StagedAttachment,
} from '@/lib/workspace/composerAttachments';

export interface ComposerAttachmentsStripProps {
  attachments: readonly StagedAttachment[];
  disabled?: boolean;
  onRemove: (id: string) => void;
}

function AttachmentThumbnail({ item }: { item: StagedAttachment }) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  if (item.isImage && item.previewUrl && failedUrl !== item.previewUrl) {
    return (
      <img
        src={item.previewUrl}
        alt={item.name}
        onError={() => setFailedUrl(item.previewUrl)}
        className="size-7 shrink-0 rounded-md border border-border/60 bg-background object-cover"
      />
    );
  }
  return (
    <div className="flex size-7 shrink-0 items-center justify-center rounded-md border border-border/60 bg-background/80">
      <FileTypeIcon filename={item.name} mediaType={item.mediaType} className="size-4" />
    </div>
  );
}

export function ComposerAttachmentsStrip({
  attachments,
  disabled = false,
  onRemove,
}: ComposerAttachmentsStripProps) {
  const { t } = useI18n();

  if (attachments.length === 0) return null;

  return (
    <div
      data-testid="composer-attachments-strip"
      className="flex max-h-28 w-full flex-wrap items-center gap-1.5 overflow-y-auto px-2.5 pt-2 pb-0.5"
    >
      {attachments.map((item) => {
        const isBusy = item.status === 'uploading' || item.status === 'converting';
        const isError = item.status === 'error';
        const isUploaded = item.status === 'uploaded';
        return (
          <div
            key={item.id}
            data-testid="composer-attachment-item"
            data-status={item.status}
            title={isError && item.error ? `${item.name} — ${item.error}` : item.name}
            className={cn(
              'group relative flex max-w-[224px] items-center gap-2 rounded-xl border px-2 py-1.5 text-xs transition-colors',
              isError
                ? 'border-destructive/50 bg-destructive/[0.06]'
                : isUploaded
                  ? 'border-emerald-500/35 bg-emerald-500/[0.06]'
                  : 'border-border/75 bg-muted/40',
            )}
          >
            <AttachmentThumbnail item={item} />

            <div className="min-w-0 flex-1">
              <div className="truncate text-[11.5px] font-medium leading-tight text-foreground">
                {item.name}
              </div>
              <div className="mt-0.5 flex items-center gap-1 text-[10px] leading-none text-muted-foreground">
                <span className="shrink-0 tabular-nums">{formatAttachmentBytes(item.size)}</span>
                {isBusy && (
                  <>
                    <span aria-hidden="true">·</span>
                    <Loader2 className="size-2.5 shrink-0 animate-spin text-primary" />
                    <span className="truncate text-foreground/80">
                      {item.status === 'converting'
                        ? t('workspace.attachments.statusConverting')
                        : t('workspace.attachments.statusUploading')}
                    </span>
                  </>
                )}
                {isUploaded && (
                  <>
                    <span aria-hidden="true">·</span>
                    <CheckCircle2 className="size-2.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                    <span className="truncate text-emerald-700 dark:text-emerald-400">
                      {t('workspace.attachments.statusUploaded')}
                    </span>
                  </>
                )}
                {isError && (
                  <>
                    <span aria-hidden="true">·</span>
                    <AlertCircle className="size-2.5 shrink-0 text-destructive" />
                    <span className="truncate text-destructive">
                      {t('workspace.attachments.statusError')}
                    </span>
                  </>
                )}
              </div>
            </div>

            <button
              type="button"
              disabled={disabled || isBusy}
              onClick={() => onRemove(item.id)}
              aria-label={t('workspace.attachments.remove', { name: item.name })}
              title={t('workspace.attachments.remove', { name: item.name })}
              className={cn(
                'flex size-5 shrink-0 items-center justify-center rounded-full text-muted-foreground transition-colors',
                disabled || isBusy
                  ? 'cursor-not-allowed opacity-40'
                  : 'cursor-pointer hover:bg-background/90 hover:text-foreground',
              )}
            >
              <X className="size-3" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
