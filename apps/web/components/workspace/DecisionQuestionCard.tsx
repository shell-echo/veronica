'use client';

import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Loader2,
  MessageSquareText,
  PenLine,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useI18n } from '@/lib/i18n/I18nProvider';
import type { Locale } from '@/lib/i18n';
import {
  formatClarificationAnswerMessage,
  hasValidClarificationAnswers,
  isClarificationQuestionAnswered,
  type ClarificationAnswersMap,
  type ClarificationQuestion,
  type NormalizedClarificationPrompt,
} from '@/lib/workspace/clarification';

export interface DecisionQuestionCardProps {
  prompt: NormalizedClarificationPrompt;
  locale: Locale;
  /** True when this card is the latest unanswered decision waiting for user input. */
  active: boolean;
  /** Optional text of the user's subsequent reply for the historical 1-line receipt. */
  answeredReplyText?: string;
  /** Disables submission when workspace cannot execute or another stream is running. */
  disabled?: boolean;
  /** Submit formatted reply; returning `false` keeps user selections intact for retry. */
  onSubmit: (formattedReply: string) => Promise<boolean> | boolean | void;
  /** Optional callback when user defers to composer. */
  onDefer?: () => void;
}

function summarizeAnsweredReply(replyText: string | undefined): string {
  if (!replyText) return '';
  const cleaned = replyText
    .replace(/^(?:我选择|我的想法|我的选择如下|I choose|My preference|My choices)\s*[:：]\s*/i, '')
    .split('\n')
    .map((line) => line.replace(/^[-*•]\s*/, '').trim())
    .filter(Boolean)
    .join(' · ');
  if (cleaned.length <= 84) return cleaned;
  return `${cleaned.slice(0, 83)}…`;
}

function isImeComposingEvent(
  e: React.KeyboardEvent<HTMLElement>,
  composingRef: React.RefObject<boolean>,
): boolean {
  const native = e.nativeEvent as KeyboardEvent & { keyCode?: number };
  return Boolean(composingRef.current || native.isComposing || native.keyCode === 229);
}

export function DecisionQuestionCard({
  prompt,
  locale,
  active,
  answeredReplyText,
  disabled = false,
  onSubmit,
  onDefer,
}: DecisionQuestionCardProps) {
  const { t } = useI18n();
  const [answers, setAnswers] = useState<ClarificationAnswersMap>({});
  const [stepIdx, setStepIdx] = useState(0);
  const [customOpenMap, setCustomOpenMap] = useState<Record<string, boolean>>({});
  const [deferred, setDeferred] = useState(false);
  const [showOriginal, setShowOriginal] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const submittingRef = useRef(false);
  const composingRef = useRef(false);
  const lastRequestIdRef = useRef(prompt.requestId);
  const optionRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const customInputRef = useRef<HTMLInputElement | null>(null);
  const textAreaRef = useRef<HTMLTextAreaElement | null>(null);

  // Reset local draft state only when switching to a different clarification prompt
  useEffect(() => {
    if (lastRequestIdRef.current !== prompt.requestId) {
      lastRequestIdRef.current = prompt.requestId;
      setAnswers({});
      setStepIdx(0);
      setCustomOpenMap({});
      setDeferred(false);
      setShowOriginal(false);
      setSubmitting(false);
      submittingRef.current = false;
    }
  }, [prompt.requestId]);

  const totalSteps = prompt.questions.length;
  const safeStepIdx = Math.min(Math.max(0, stepIdx), Math.max(0, totalSteps - 1));
  const currentQuestion: ClarificationQuestion | undefined = prompt.questions[safeStepIdx];

  const currentAnswer = currentQuestion
    ? answers[currentQuestion.id] ?? { selectedOptionIds: [], customText: '' }
    : { selectedOptionIds: [], customText: '' };

  const currentAnswered = currentQuestion
    ? isClarificationQuestionAnswered(currentQuestion, currentAnswer)
    : false;
  const canSubmit = useMemo(
    () => hasValidClarificationAnswers(prompt, answers),
    [prompt, answers],
  );

  const isCustomOpen = Boolean(currentQuestion && customOpenMap[currentQuestion.id]);

  const selectOption = useCallback(
    (question: ClarificationQuestion, optionId: string) => {
      if (disabled || submittingRef.current) return;
      setAnswers((prev) => {
        const cur = prev[question.id] ?? { selectedOptionIds: [], customText: '' };
        if (question.selection === 'single') {
          return {
            ...prev,
            [question.id]: {
              ...cur,
              selectedOptionIds: [optionId],
            },
          };
        }
        const exists = cur.selectedOptionIds.includes(optionId);
        const nextIds = exists
          ? cur.selectedOptionIds.filter((id) => id !== optionId)
          : [...cur.selectedOptionIds, optionId];
        return {
          ...prev,
          [question.id]: {
            ...cur,
            selectedOptionIds: nextIds,
          },
        };
      });
      if (question.selection === 'single') {
        setCustomOpenMap((prev) => {
          const curText = (answers[question.id]?.customText ?? '').trim();
          if (curText) return prev;
          return { ...prev, [question.id]: false };
        });
      }
    },
    [answers, disabled],
  );

  const openCustomInput = useCallback(
    (question: ClarificationQuestion) => {
      if (disabled || submittingRef.current) return;
      setCustomOpenMap((prev) => ({ ...prev, [question.id]: true }));
      if (question.selection === 'single') {
        setAnswers((prev) => {
          const cur = prev[question.id] ?? { selectedOptionIds: [], customText: '' };
          return {
            ...prev,
            [question.id]: {
              ...cur,
              selectedOptionIds: [],
            },
          };
        });
      }
      requestAnimationFrame(() => {
        customInputRef.current?.focus();
      });
    },
    [disabled],
  );

  const updateCustomText = useCallback((questionId: string, nextText: string) => {
    setAnswers((prev) => {
      const cur = prev[questionId] ?? { selectedOptionIds: [], customText: '' };
      return {
        ...prev,
        [questionId]: {
          ...cur,
          customText: nextText,
        },
      };
    });
  }, []);

  const handleSubmit = useCallback(async () => {
    if (submittingRef.current || disabled || !canSubmit) return;
    const formatted = formatClarificationAnswerMessage(prompt, answers, locale);
    if (!formatted) return;
    submittingRef.current = true;
    setSubmitting(true);
    try {
      await onSubmit(formatted);
    } finally {
      submittingRef.current = false;
      setSubmitting(false);
    }
  }, [answers, canSubmit, disabled, locale, onSubmit, prompt]);

  const handleNextOrSubmit = useCallback(() => {
    if (submittingRef.current || disabled) return;
    if (safeStepIdx < totalSteps - 1) {
      if (prompt.version === 2 && !currentAnswered) return;
      setStepIdx((idx) => Math.min(totalSteps - 1, idx + 1));
      return;
    }
    if (canSubmit) {
      void handleSubmit();
    }
  }, [canSubmit, currentAnswered, disabled, handleSubmit, prompt.version, safeStepIdx, totalSteps]);

  const handleDefer = useCallback(() => {
    setDeferred(true);
    onDefer?.();
  }, [onDefer]);

  const handleCardKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLDivElement>) => {
      if (!active || deferred || disabled || submittingRef.current || !currentQuestion) return;
      if (isImeComposingEvent(e, composingRef)) return;

      const target = e.target as HTMLElement | null;
      const inEditable = Boolean(
        target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable),
      );

      if (inEditable) {
        if (e.key === 'Escape') {
          e.preventDefault();
          e.stopPropagation();
          if (currentQuestion.selection !== 'text' && isCustomOpen) {
            setCustomOpenMap((prev) => ({ ...prev, [currentQuestion.id]: false }));
            target?.blur();
          } else {
            target?.blur();
          }
          return;
        }
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          e.stopPropagation();
          handleNextOrSubmit();
        }
        return;
      }

      if (e.key === 'Escape') {
        e.preventDefault();
        if (isCustomOpen) {
          setCustomOpenMap((prev) => ({ ...prev, [currentQuestion.id]: false }));
        } else {
          handleDefer();
        }
        return;
      }

      if (currentQuestion.selection !== 'text') {
        if (/^[1-6]$/.test(e.key) && !e.metaKey && !e.ctrlKey && !e.altKey) {
          const idx = Number(e.key) - 1;
          if (idx >= 0 && idx < currentQuestion.options.length) {
            e.preventDefault();
            selectOption(currentQuestion, currentQuestion.options[idx].id);
            optionRefs.current[idx]?.focus();
            return;
          }
        }

        const totalRows = currentQuestion.options.length + (currentQuestion.allowCustom ? 1 : 0);
        if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && totalRows > 0) {
          e.preventDefault();
          const curIdx = optionRefs.current.findIndex((el) => el === document.activeElement);
          const delta = e.key === 'ArrowDown' ? 1 : -1;
          const nextIdx =
            curIdx === -1
              ? (delta > 0 ? 0 : totalRows - 1)
              : (curIdx + delta + totalRows) % totalRows;
          optionRefs.current[nextIdx]?.focus();
          return;
        }
      }

      if (e.key === 'Enter' && !e.shiftKey) {
        const isActionButton =
          Boolean(target && target.tagName === 'BUTTON' && target.dataset.decisionOption !== 'true');
        if (isActionButton) {
          return;
        }
        const isOptionButton = Boolean(target && target.dataset.decisionOption === 'true');
        if (isOptionButton && !currentAnswered) {
          // Allow native click on an unselected option button so keyboard users can select via Enter first
          return;
        }
        if (safeStepIdx < totalSteps - 1) {
          if (prompt.version === 1 || currentAnswered) {
            e.preventDefault();
            setStepIdx((idx) => Math.min(totalSteps - 1, idx + 1));
          }
        } else if (canSubmit) {
          e.preventDefault();
          void handleSubmit();
        }
      }
    },
    [
      active,
      canSubmit,
      currentAnswered,
      currentQuestion,
      deferred,
      disabled,
      handleDefer,
      handleNextOrSubmit,
      handleSubmit,
      isCustomOpen,
      prompt.version,
      safeStepIdx,
      selectOption,
      totalSteps,
    ],
  );

  // Historical / answered compact 1-line receipt
  if (!active) {
    const summary = summarizeAnsweredReply(answeredReplyText);
    return (
      <div
        data-testid="decision-card-answered"
        className="rounded-xl border border-border/70 bg-muted/25 px-3.5 py-2 text-xs text-muted-foreground"
      >
        <div className="flex items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-2">
            <CheckCircle2 className="size-3.5 shrink-0 text-foreground/60" />
            <span className="truncate font-medium text-foreground/85">
              {summary
                ? t('workspace.decision.answeredPrefix', { summary })
                : t('workspace.decision.answered')}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setShowOriginal((v) => !v)}
            className="inline-flex shrink-0 items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
          >
            <span>
              {showOriginal ? t('workspace.decision.hideOriginal') : t('workspace.decision.viewOriginal')}
            </span>
            {showOriginal ? <ChevronUp className="size-3" /> : <ChevronDown className="size-3" />}
          </button>
        </div>

        {showOriginal && (
          <div className="mt-2.5 space-y-2.5 border-t border-border/60 pt-2.5 text-xs">
            {prompt.questions.map((q, qIdx) => (
              <div key={q.id} className="space-y-1">
                <div className="font-medium text-foreground/90">
                  {totalSteps > 1 ? `${qIdx + 1}. ` : ''}
                  {q.prompt}
                </div>
                {q.options.length > 0 && (
                  <ul className="space-y-0.5 pl-3 text-[11px] text-muted-foreground">
                    {q.options.map((opt, oIdx) => (
                      <li key={opt.id} className="flex items-baseline gap-1.5">
                        <span className="font-mono text-[10px] text-muted-foreground/80">
                          {oIdx + 1}.
                        </span>
                        <span className="text-foreground/80">{opt.label}</span>
                        {opt.description && (
                          <span className="text-muted-foreground">— {opt.description}</span>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  // Collapsed / deferred compact expandable pill so user can type freely in composer
  if (deferred) {
    const firstPrompt = prompt.questions[0]?.prompt ?? '';
    return (
      <div
        data-testid="decision-card-deferred"
        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border/80 bg-card/80 px-3.5 py-2 text-xs shadow-2xs"
      >
        <div className="flex min-w-0 items-center gap-2">
          <MessageSquareText className="size-3.5 shrink-0 text-muted-foreground" />
          <span className="shrink-0 font-medium text-foreground">
            {prompt.heading || (prompt.version === 1 ? t('workspace.decision.titleV1') : t('workspace.decision.title'))}
          </span>
          {firstPrompt && (
            <span className="truncate text-muted-foreground">· {firstPrompt}</span>
          )}
        </div>
        <Button
          type="button"
          variant="outline"
          size="xs"
          className="h-6 px-2.5 text-[11px]"
          onClick={() => setDeferred(false)}
        >
          {t('workspace.decision.resume')}
        </Button>
      </div>
    );
  }

  if (!currentQuestion) return null;

  const headerTitle =
    prompt.heading ||
    (prompt.version === 1 ? t('workspace.decision.titleV1') : t('workspace.decision.title'));
  const showOtherRow = currentQuestion.selection !== 'text' && currentQuestion.allowCustom;
  const customActive =
    isCustomOpen ||
    (currentQuestion.selection === 'single' &&
      currentAnswer.selectedOptionIds.length === 0 &&
      currentAnswer.customText.trim().length > 0) ||
    (currentQuestion.selection === 'multiple' && currentAnswer.customText.trim().length > 0);
  const canAdvance = prompt.version === 1 || currentAnswered;

  return (
    <div
      data-testid="decision-question-card"
      tabIndex={-1}
      onKeyDown={handleCardKeyDown}
      className="rounded-xl border border-border/80 bg-card text-foreground shadow-xs outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/60 px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium tracking-tight text-foreground">
            {headerTitle}
          </span>
          {currentQuestion.selection === 'multiple' && (
            <span className="rounded-full border border-border/70 bg-muted/60 px-2 py-0.5 text-[10px] font-medium text-muted-foreground">
              {t('workspace.decision.multiHint')}
            </span>
          )}
        </div>

        {totalSteps > 1 && (
          <div className="flex items-center gap-1.5">
            <div className="flex items-center gap-1" role="tablist" aria-label={headerTitle}>
              {prompt.questions.map((q, idx) => {
                const answered = isClarificationQuestionAnswered(q, answers[q.id]);
                const isCurrent = idx === safeStepIdx;
                return (
                  <button
                    key={q.id}
                    type="button"
                    role="tab"
                    aria-selected={isCurrent}
                    onClick={() => setStepIdx(idx)}
                    className={cn(
                      'inline-flex h-5 min-w-5 items-center justify-center rounded-full border px-1.5 font-mono text-[10px] transition-colors',
                      isCurrent
                        ? 'border-foreground/40 bg-foreground text-background'
                        : answered
                          ? 'border-border bg-muted text-foreground'
                          : 'border-border/70 bg-background text-muted-foreground hover:border-border hover:text-foreground',
                    )}
                  >
                    {answered && !isCurrent ? <Check className="size-2.5" /> : idx + 1}
                  </button>
                );
              })}
            </div>
            <span className="font-mono text-[11px] text-muted-foreground">
              {t('workspace.decision.stepProgress', { current: safeStepIdx + 1, total: totalSteps })}
            </span>
          </div>
        )}
      </div>

      {/* Body */}
      <div className="space-y-3 px-4 py-3.5">
        <div className="text-[14px] font-medium leading-6 text-foreground">
          {currentQuestion.prompt}
        </div>

        {currentQuestion.selection === 'text' ? (
          <div>
            <textarea
              ref={textAreaRef}
              rows={2}
              value={currentAnswer.customText}
              disabled={disabled || submitting}
              placeholder={t('workspace.decision.textPlaceholder')}
              onCompositionStart={() => {
                composingRef.current = true;
              }}
              onCompositionEnd={() => {
                composingRef.current = false;
              }}
              onChange={(e) => updateCustomText(currentQuestion.id, e.target.value)}
              className="w-full resize-none rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground transition-colors outline-none focus:border-ring focus:ring-2 focus:ring-ring/30 disabled:cursor-not-allowed disabled:opacity-50"
            />
          </div>
        ) : (
          <div
            role={currentQuestion.selection === 'single' ? 'radiogroup' : 'group'}
            aria-label={currentQuestion.prompt}
            className="space-y-1.5"
          >
            {currentQuestion.options.map((opt, idx) => {
              const selected = currentAnswer.selectedOptionIds.includes(opt.id);
              const isRecommended = currentQuestion.recommendedOptionId === opt.id;
              return (
                <button
                  key={opt.id}
                  ref={(el) => {
                    optionRefs.current[idx] = el;
                  }}
                  type="button"
                  data-decision-option="true"
                  role={currentQuestion.selection === 'single' ? 'radio' : 'checkbox'}
                  aria-checked={selected}
                  disabled={disabled || submitting}
                  onClick={() => selectOption(currentQuestion, opt.id)}
                  className={cn(
                    'group flex w-full items-start gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring/40 disabled:cursor-not-allowed disabled:opacity-50',
                    selected
                      ? 'border-foreground/35 bg-accent/65 text-foreground'
                      : 'border-border/70 bg-background/60 text-foreground hover:border-border hover:bg-accent/35',
                  )}
                >
                  {/* Number keycap + radio/checkbox indicator */}
                  <span
                    className={cn(
                      'mt-0.5 inline-flex size-5 shrink-0 items-center justify-center rounded-md border font-mono text-[11px] font-medium transition-colors',
                      selected
                        ? 'border-foreground bg-foreground text-background'
                        : 'border-border/80 bg-muted/50 text-muted-foreground group-hover:border-foreground/30 group-hover:text-foreground',
                    )}
                  >
                    {selected ? <Check className="size-3" /> : idx + 1}
                  </span>

                  <span className="min-w-0 flex-1 space-y-0.5">
                    <span className="flex flex-wrap items-center gap-1.5">
                      <span className="text-[13.5px] font-medium leading-5 text-foreground">
                        {opt.label}
                      </span>
                      {isRecommended && (
                        <span className="inline-flex items-center rounded-full border border-border/80 bg-muted/80 px-1.5 py-0.25 text-[10px] font-medium leading-4 text-muted-foreground">
                          {t('workspace.decision.recommended')}
                        </span>
                      )}
                    </span>
                    {opt.description && (
                      <span className="block text-xs leading-relaxed text-muted-foreground">
                        {opt.description}
                      </span>
                    )}
                  </span>
                </button>
              );
            })}

            {showOtherRow && (
              <div
                className={cn(
                  'rounded-lg border transition-colors',
                  customActive
                    ? 'border-foreground/35 bg-accent/50'
                    : 'border-border/70 bg-background/60 hover:border-border hover:bg-accent/30',
                )}
              >
                <button
                  ref={(el) => {
                    optionRefs.current[currentQuestion.options.length] = el;
                  }}
                  type="button"
                  data-decision-option="true"
                  role={currentQuestion.selection === 'single' ? 'radio' : 'checkbox'}
                  aria-checked={
                    currentQuestion.selection === 'single'
                      ? customActive && currentAnswer.selectedOptionIds.length === 0
                      : currentAnswer.customText.trim().length > 0
                  }
                  disabled={disabled || submitting}
                  onClick={() => openCustomInput(currentQuestion)}
                  className="flex w-full items-center gap-3 px-3 py-2 text-left text-[13px] outline-none focus-visible:ring-2 focus-visible:ring-ring/40 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <span
                    className={cn(
                      'inline-flex size-5 shrink-0 items-center justify-center rounded-md border transition-colors',
                      customActive
                        ? 'border-foreground bg-foreground text-background'
                        : 'border-border/80 bg-muted/50 text-muted-foreground',
                    )}
                  >
                    <PenLine className="size-3" />
                  </span>
                  <span className="font-medium text-foreground/90">
                    {t('workspace.decision.otherLabel')}
                  </span>
                </button>

                {customActive && (
                  <div className="px-3 pb-2.5 pl-11">
                    <Input
                      ref={customInputRef}
                      type="text"
                      value={currentAnswer.customText}
                      disabled={disabled || submitting}
                      placeholder={t('workspace.decision.otherPlaceholder')}
                      onCompositionStart={() => {
                        composingRef.current = true;
                      }}
                      onCompositionEnd={() => {
                        composingRef.current = false;
                      }}
                      onChange={(e) => updateCustomText(currentQuestion.id, e.target.value)}
                      className="h-8 bg-background text-xs"
                    />
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/60 bg-muted/20 px-4 py-2.5">
        <div className="flex items-center gap-1.5">
          {totalSteps > 1 && safeStepIdx > 0 && (
            <Button
              type="button"
              variant="ghost"
              size="xs"
              disabled={disabled || submitting}
              onClick={() => setStepIdx((idx) => Math.max(0, idx - 1))}
              className="h-7 gap-1 px-2 text-xs text-muted-foreground hover:text-foreground"
            >
              <ArrowLeft className="size-3" />
              {t('workspace.decision.back')}
            </Button>
          )}
          <Button
            type="button"
            variant="ghost"
            size="xs"
            disabled={submitting}
            onClick={handleDefer}
            className="h-7 px-2 text-xs text-muted-foreground hover:text-foreground"
          >
            {t('workspace.decision.defer')}
          </Button>
        </div>

        <div className="flex items-center gap-3">
          {currentQuestion.selection !== 'text' && currentQuestion.options.length > 0 && (
            <span className="hidden text-[11px] text-muted-foreground/80 sm:inline">
              {t('workspace.decision.keyboardHint', { count: currentQuestion.options.length })}
            </span>
          )}
          {safeStepIdx < totalSteps - 1 ? (
            <Button
              type="button"
              size="xs"
              disabled={disabled || submitting || !canAdvance}
              onClick={() => setStepIdx((idx) => Math.min(totalSteps - 1, idx + 1))}
              className="h-7 gap-1 px-3 text-xs"
            >
              {t('workspace.decision.next')}
              <ArrowRight className="size-3" />
            </Button>
          ) : (
            <Button
              type="button"
              size="xs"
              disabled={disabled || submitting || !canSubmit}
              onClick={() => void handleSubmit()}
              className="h-7 gap-1.5 px-3 text-xs"
            >
              {submitting ? (
                <>
                  <Loader2 className="size-3 animate-spin" />
                  {t('workspace.decision.submitting')}
                </>
              ) : (
                <>
                  {t('workspace.decision.continue')}
                  <ArrowRight className="size-3" />
                </>
              )}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
