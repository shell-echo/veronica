'use client';

import React, { useEffect, useRef, useState } from 'react';
import {
  Check,
  Copy,
  Download,
  GitBranch,
  PenLine,
  RotateCcw,
  ThumbsDown,
  ThumbsUp,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { copyTextToClipboard, downloadMarkdownReply } from '@/lib/workspace/messageActions';

export type MessageFeedbackValue = 'up' | 'down' | null;

export interface MessageActionBarProps {
  role: 'user' | 'assistant';
  copyText: string;
  /** Optional raw Markdown content for .md export (assistant messages) */
  exportFilename?: string;
  /** Model label shown subtly on assistant responses */
  modelLabel?: string;
  /** Whether this is the latest message in its role / conversation (slightly higher resting opacity) */
  emphasize?: boolean;
  /** User action: fill composer with this message for quick edit / resend */
  onReuseInComposer?: () => void;
  /** User action: switch branch to parent_entry_id and prefill composer to edit & fork */
  onEditAndBranch?: () => void;
  /** Assistant action: regenerate latest reply cleanly (branch from preceding user turn's parent) */
  onRegenerate?: () => void;
  /** Assistant action: switch active branch to this reply's entry_id */
  onBranchFromHere?: () => void;
  /** Assistant feedback state */
  feedback?: MessageFeedbackValue;
  onFeedbackChange?: (next: MessageFeedbackValue) => void;
  /** Disable mutating actions while streaming or read-only */
  actionsDisabled?: boolean;
  className?: string;
}

const ACTION_BTN_CLASS =
  'inline-flex h-6 items-center gap-1 rounded-md px-1.5 text-[11px] font-medium text-muted-foreground/85 transition-colors hover:bg-muted/80 hover:text-foreground focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-40';

export function MessageActionBar({
  role,
  copyText,
  exportFilename,
  modelLabel,
  emphasize = false,
  onReuseInComposer,
  onEditAndBranch,
  onRegenerate,
  onBranchFromHere,
  feedback = null,
  onFeedbackChange,
  actionsDisabled = false,
  className,
}: MessageActionBarProps) {
  const { t } = useI18n();
  const [copied, setCopied] = useState(false);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  const handleCopy = async () => {
    const ok = await copyTextToClipboard(copyText);
    if (!ok) return;
    setCopied(true);
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
    }
    timerRef.current = window.setTimeout(() => {
      setCopied(false);
      timerRef.current = null;
    }, 1800);
  };

  const handleExport = () => {
    if (!exportFilename || !copyText.trim()) return;
    downloadMarkdownReply(copyText, exportFilename);
  };

  const hasCopyable = copyText.trim().length > 0;
  if (!hasCopyable && !onRegenerate && !onBranchFromHere && !onReuseInComposer) {
    return null;
  }

  return (
    <div
      className={cn(
        'flex flex-wrap items-center gap-0.5 transition-opacity duration-150',
        role === 'user' ? 'justify-end' : 'justify-start',
        emphasize || copied
          ? 'opacity-90 hover:opacity-100'
          : 'opacity-80 hover:opacity-100 group-hover/msg:opacity-100 focus-within:opacity-100',
        className,
      )}
      role="toolbar"
      aria-label={t('workspace.msgActions.toolbarLabel')}
    >
      {hasCopyable && (
        <button
          type="button"
          className={cn(ACTION_BTN_CLASS, copied && 'text-emerald-500 hover:text-emerald-500')}
          onClick={() => void handleCopy()}
          title={copied ? t('workspace.msgActions.copied') : t('workspace.msgActions.copy')}
          aria-label={copied ? t('workspace.msgActions.copied') : t('workspace.msgActions.copy')}
          data-testid={`msg-action-copy-${role}`}
        >
          {copied ? <Check className="size-3.5" /> : <Copy className="size-3.5" />}
          {copied && <span>{t('workspace.msgActions.copied')}</span>}
        </button>
      )}

      {role === 'user' && onReuseInComposer && (
        <button
          type="button"
          className={ACTION_BTN_CLASS}
          disabled={actionsDisabled}
          onClick={onReuseInComposer}
          title={t('workspace.msgActions.reuse')}
          aria-label={t('workspace.msgActions.reuse')}
          data-testid="msg-action-reuse"
        >
          <PenLine className="size-3.5" />
        </button>
      )}

      {role === 'user' && onEditAndBranch && (
        <button
          type="button"
          className={ACTION_BTN_CLASS}
          disabled={actionsDisabled}
          onClick={onEditAndBranch}
          title={t('workspace.msgActions.editBranch')}
          aria-label={t('workspace.msgActions.editBranch')}
          data-testid="msg-action-edit-branch"
        >
          <GitBranch className="size-3.5" />
        </button>
      )}

      {role === 'assistant' && onRegenerate && (
        <button
          type="button"
          className={ACTION_BTN_CLASS}
          disabled={actionsDisabled}
          onClick={onRegenerate}
          title={t('workspace.msgActions.regenerate')}
          aria-label={t('workspace.msgActions.regenerate')}
          data-testid="msg-action-regenerate"
        >
          <RotateCcw className="size-3.5" />
        </button>
      )}

      {role === 'assistant' && onBranchFromHere && (
        <button
          type="button"
          className={ACTION_BTN_CLASS}
          disabled={actionsDisabled}
          onClick={onBranchFromHere}
          title={t('workspace.msgActions.branchHere')}
          aria-label={t('workspace.msgActions.branchHere')}
          data-testid="msg-action-branch-here"
        >
          <GitBranch className="size-3.5" />
        </button>
      )}

      {role === 'assistant' && exportFilename && hasCopyable && (
        <button
          type="button"
          className={ACTION_BTN_CLASS}
          onClick={handleExport}
          title={t('workspace.msgActions.exportMd')}
          aria-label={t('workspace.msgActions.exportMd')}
          data-testid="msg-action-export"
        >
          <Download className="size-3.5" />
        </button>
      )}

      {role === 'assistant' && onFeedbackChange && (
        <>
          <span className="mx-0.5 h-3 w-px bg-border/60" aria-hidden="true" />
          <button
            type="button"
            className={cn(
              ACTION_BTN_CLASS,
              feedback === 'up' && 'bg-emerald-500/12 text-emerald-500 hover:bg-emerald-500/20 hover:text-emerald-500',
            )}
            onClick={() => onFeedbackChange(feedback === 'up' ? null : 'up')}
            title={t('workspace.msgActions.helpful')}
            aria-label={t('workspace.msgActions.helpful')}
            aria-pressed={feedback === 'up'}
            data-testid="msg-action-thumb-up"
          >
            <ThumbsUp className="size-3.5" />
          </button>
          <button
            type="button"
            className={cn(
              ACTION_BTN_CLASS,
              feedback === 'down' && 'bg-amber-500/12 text-amber-500 hover:bg-amber-500/20 hover:text-amber-500',
            )}
            onClick={() => onFeedbackChange(feedback === 'down' ? null : 'down')}
            title={t('workspace.msgActions.unhelpful')}
            aria-label={t('workspace.msgActions.unhelpful')}
            aria-pressed={feedback === 'down'}
            data-testid="msg-action-thumb-down"
          >
            <ThumbsDown className="size-3.5" />
          </button>
        </>
      )}

      {role === 'assistant' && modelLabel && (
        <span
          className="ml-1.5 select-none font-mono text-[10.5px] text-muted-foreground/55"
          title={modelLabel}
        >
          {modelLabel}
        </span>
      )}
    </div>
  );
}
