'use client';

/**
 * Deterministic 3:4 Xiaohongshu slide card renderer:
 *  - React live preview component (`XiaohongshuCardLiveView`) covering all 7 card types
 *    and 4 editorial themes (`cream-editorial`, `red-magazine`, `minimal-clean`, `dark-aesthetic`).
 *  - Re-exports zero-script standalone 900x1200 SVG exporter (`renderXiaohongshuSlideSvg`,
 *    `renderAllXiaohongshuSlideSvgs`, `buildXiaohongshuOfflineBundleHtml`) from `svgCardExporter.ts`.
 */

import React from 'react';
import { Check, X } from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  XIAOHONGSHU_THEMES,
  type XiaohongshuCard,
  type XiaohongshuNoteMeta,
  type XiaohongshuThemeId,
  type XiaohongshuThemePalette,
} from './noteSchema';

export {
  buildXiaohongshuOfflineBundleBodyHtml,
  buildXiaohongshuOfflineBundleHtml,
  measureSvgUnits,
  renderAllXiaohongshuSlideSvgs,
  renderXiaohongshuSlideSvg,
  wrapCardLines,
} from './svgCardExporter';

export interface XiaohongshuCardLiveViewProps {
  card: XiaohongshuCard;
  themeId: XiaohongshuThemeId;
  slideIndex: number;
  totalSlides: number;
  meta?: Pick<XiaohongshuNoteMeta, 'author' | 'title'>;
  compact?: boolean;
  isHighlighted?: boolean;
}

function SlideFrame({
  palette,
  isCover,
  badge,
  slideIndex,
  totalSlides,
  author,
  footerNote,
  compact,
  isHighlighted,
  children,
}: {
  palette: XiaohongshuThemePalette;
  isCover: boolean;
  badge?: string;
  slideIndex: number;
  totalSlides: number;
  author: string;
  footerNote?: string;
  compact?: boolean;
  isHighlighted?: boolean;
  children: React.ReactNode;
}) {
  const pageTag = `${String(slideIndex + 1).padStart(2, '0')}/${String(Math.max(1, totalSlides)).padStart(2, '0')}`;
  const bg = isCover ? palette.coverBg : palette.cardBg;
  const accent = isCover ? palette.coverAccent : palette.accent;
  const borderCol = isCover ? 'rgba(255,255,255,0.22)' : palette.border;
  const muted = isCover ? palette.coverMuted : palette.inkMuted;

  return (
    <div
      style={{
        backgroundColor: bg,
        color: isCover ? palette.coverInk : palette.inkPrimary,
      }}
      className={cn(
        'relative flex aspect-[3/4] w-full flex-col overflow-hidden select-none',
        compact ? 'p-2 text-[9px]' : 'p-4 sm:p-5',
        isHighlighted && 'ring-2 ring-rose-500/70 ring-inset',
      )}
    >
      {/* Subtle decorative editorial circles */}
      <div
        aria-hidden="true"
        style={{ backgroundColor: accent, opacity: isCover ? 0.16 : 0.08 }}
        className="pointer-events-none absolute -top-10 -right-10 size-36 rounded-full"
      />
      <div
        aria-hidden="true"
        style={{ backgroundColor: palette.accentSecondary, opacity: isCover ? 0.14 : 0.06 }}
        className="pointer-events-none absolute -bottom-10 -left-10 size-32 rounded-full"
      />

      {/* Inner frame border */}
      <div
        style={{ borderColor: borderCol }}
        className={cn(
          'relative z-10 flex h-full min-h-0 flex-1 flex-col justify-between rounded-2xl border',
          compact ? 'p-2' : 'p-3.5 sm:p-4',
        )}
      >
        {/* Top bar */}
        <div className="flex shrink-0 items-center justify-between gap-2">
          {badge ? (
            <span
              style={{
                backgroundColor: isCover ? palette.coverBadgeBg : palette.accentSoft,
                color: isCover ? palette.coverBadgeInk : palette.accentInk,
              }}
              className={cn(
                'max-w-[70%] truncate rounded-full font-bold',
                compact ? 'px-1.5 py-0.5 text-[7.5px]' : 'px-2.5 py-0.5 text-[10.5px]',
              )}
            >
              {badge}
            </span>
          ) : (
            <span
              style={{ backgroundColor: accent }}
              className={cn('rounded-full', compact ? 'h-1 w-6' : 'h-1.5 w-10')}
            />
          )}
          <span
            style={{
              backgroundColor: isCover ? palette.coverSurface : palette.cardSurfaceAlt,
              color: isCover ? palette.coverInk : palette.inkSecondary,
            }}
            className={cn(
              'shrink-0 rounded-full font-mono font-bold tabular-nums',
              compact ? 'px-1.5 py-0.5 text-[7px]' : 'px-2 py-0.5 text-[10px]',
            )}
          >
            {pageTag}
          </span>
        </div>

        {/* Body */}
        <div className={cn('flex min-h-0 flex-1 flex-col justify-center overflow-hidden', compact ? 'my-1.5' : 'my-3')}>
          {children}
        </div>

        {/* Footer */}
        <div
          style={{ borderColor: borderCol, color: muted }}
          className={cn(
            'flex shrink-0 items-center justify-between gap-2 border-t pt-2',
            compact ? 'text-[7px]' : 'text-[10.5px]',
          )}
        >
          <span className="truncate font-medium">
            {footerNote || (author ? `@${author}` : 'RED EDITORIAL')}
          </span>
          <span style={{ color: accent }} className="shrink-0 font-bold tracking-wide">
            {isCover ? 'SWIPE →' : 'NOTE'}
          </span>
        </div>
      </div>
    </div>
  );
}

export function XiaohongshuCardLiveView({
  card,
  themeId,
  slideIndex,
  totalSlides,
  meta,
  compact = false,
  isHighlighted = false,
}: XiaohongshuCardLiveViewProps) {
  const palette = XIAOHONGSHU_THEMES[themeId] ?? XIAOHONGSHU_THEMES['cream-editorial'];
  const isCover = card.type === 'cover_poster';

  return (
    <SlideFrame
      palette={palette}
      isCover={isCover}
      badge={card.badge}
      slideIndex={slideIndex}
      totalSlides={totalSlides}
      author={meta?.author ?? ''}
      footerNote={card.footerNote}
      compact={compact}
      isHighlighted={isHighlighted}
    >
      {card.type === 'cover_poster' && (
        <div className={cn('flex h-full flex-col justify-between', compact ? 'gap-1.5' : 'gap-3 py-1')}>
          <div className={cn('space-y-2', compact && 'space-y-1')}>
            {card.kicker && (
              <div
                style={{ color: palette.coverAccent }}
                className={cn(
                  'font-bold tracking-widest uppercase',
                  compact ? 'text-[7px]' : 'text-[11px]',
                )}
              >
                {card.kicker}
              </div>
            )}
            <h2
              style={{ color: palette.coverInk }}
              className={cn(
                'font-extrabold tracking-tight leading-[1.18] break-words',
                compact ? 'line-clamp-3 text-[11px]' : 'text-[24px] sm:text-[27px]',
              )}
            >
              {card.headline}
            </h2>
            <div
              style={{ backgroundColor: palette.coverAccent }}
              className={cn('rounded-full', compact ? 'h-1 w-8' : 'h-1.5 w-14')}
            />
            {card.subtitle && (
              <p
                style={{ color: palette.coverMuted }}
                className={cn(
                  'leading-relaxed',
                  compact ? 'line-clamp-2 text-[7.5px]' : 'text-[13px]',
                )}
              >
                {card.subtitle}
              </p>
            )}
          </div>

          {card.highlights && card.highlights.length > 0 && !compact && (
            <div
              style={{
                backgroundColor: palette.coverSurface,
                borderColor: 'rgba(128,128,128,0.16)',
              }}
              className="space-y-2 rounded-xl border p-3"
            >
              {card.highlights.slice(0, 3).map((hl, idx) => (
                <div key={idx} className="flex items-center gap-2 text-[12px] font-semibold">
                  <span
                    style={{ backgroundColor: palette.coverAccent }}
                    className="size-2 shrink-0 rounded-full"
                  />
                  <span style={{ color: palette.coverInk }} className="line-clamp-1">
                    {hl}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {card.type === 'list_card' && (
        <div className={cn('flex h-full flex-col', compact ? 'gap-1' : 'gap-2.5')}>
          <div>
            <h3
              style={{ color: palette.inkPrimary }}
              className={cn('font-extrabold leading-snug', compact ? 'line-clamp-2 text-[10px]' : 'text-[18px]')}
            >
              {card.title}
            </h3>
            {card.subtitle && !compact && (
              <p style={{ color: palette.inkMuted }} className="mt-0.5 text-[11.5px]">
                {card.subtitle}
              </p>
            )}
          </div>
          <div className={cn('flex flex-1 flex-col justify-center', compact ? 'gap-1' : 'gap-2')}>
            {card.items.slice(0, compact ? 3 : 5).map((item, idx) => (
              <div
                key={idx}
                style={{ backgroundColor: palette.cardSurface, borderColor: palette.border }}
                className={cn('flex items-start gap-2.5 rounded-xl border', compact ? 'p-1' : 'p-2.5')}
              >
                <span
                  style={{ backgroundColor: palette.accentSoft, color: palette.accent }}
                  className={cn(
                    'flex shrink-0 items-center justify-center rounded-lg font-mono font-extrabold',
                    compact ? 'size-4 text-[7px]' : 'size-7 text-[11.5px]',
                  )}
                >
                  {item.index || String(idx + 1).padStart(2, '0')}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-1.5">
                    <span
                      style={{ color: palette.inkPrimary }}
                      className={cn('truncate font-bold', compact ? 'text-[8px]' : 'text-[12.5px]')}
                    >
                      {item.heading}
                    </span>
                    {item.tag && !compact && (
                      <span
                        style={{ backgroundColor: palette.accentSoft, color: palette.accentInk }}
                        className="shrink-0 rounded-full px-1.5 py-0.5 text-[9.5px] font-semibold"
                      >
                        {item.tag}
                      </span>
                    )}
                  </div>
                  {item.detail && !compact && (
                    <p style={{ color: palette.inkSecondary }} className="mt-0.5 line-clamp-2 text-[11px] leading-snug">
                      {item.detail}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {card.type === 'comparison_card' && (
        <div className={cn('flex h-full flex-col', compact ? 'gap-1' : 'gap-2.5')}>
          <h3
            style={{ color: palette.inkPrimary }}
            className={cn('font-extrabold leading-snug', compact ? 'line-clamp-2 text-[10px]' : 'text-[18px]')}
          >
            {card.title}
          </h3>
          <div className={cn('grid min-w-0 flex-1 grid-cols-2', compact ? 'gap-1' : 'gap-2')}>
            {/* Left column */}
            <div
              style={{ backgroundColor: palette.cardSurfaceAlt, borderColor: palette.border }}
              className={cn('flex min-w-0 flex-col rounded-xl border', compact ? 'p-1' : 'p-2.5')}
            >
              <div
                style={{ backgroundColor: palette.cardSurface, color: palette.inkSecondary }}
                className={cn(
                  'mb-2 truncate rounded-lg text-center font-bold',
                  compact ? 'px-1 py-0.5 text-[7px]' : 'px-2 py-1 text-[11.5px]',
                )}
              >
                {card.leftTitle}
              </div>
              <ul className={cn('space-y-1.5', compact && 'space-y-0.5')}>
                {card.leftItems.slice(0, compact ? 3 : 5).map((item, idx) => (
                  <li key={idx} className="flex items-start gap-1">
                    <X style={{ color: palette.inkMuted }} className={cn('mt-0.5 shrink-0', compact ? 'size-2' : 'size-3')} />
                    <span
                      style={{ color: palette.inkSecondary }}
                      className={cn('leading-snug', compact ? 'line-clamp-1 text-[7px]' : 'text-[11px]')}
                    >
                      {item}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Right column */}
            <div
              style={{ backgroundColor: palette.cardSurface, borderColor: palette.accent }}
              className={cn('flex min-w-0 flex-col rounded-xl border-2', compact ? 'p-1' : 'p-2.5')}
            >
              <div
                style={{ backgroundColor: palette.accent, color: '#ffffff' }}
                className={cn(
                  'mb-2 truncate rounded-lg text-center font-bold',
                  compact ? 'px-1 py-0.5 text-[7px]' : 'px-2 py-1 text-[11.5px]',
                )}
              >
                {card.rightTitle}
              </div>
              <ul className={cn('space-y-1.5', compact && 'space-y-0.5')}>
                {card.rightItems.slice(0, compact ? 3 : 5).map((item, idx) => (
                  <li key={idx} className="flex items-start gap-1">
                    <Check style={{ color: palette.accent }} className={cn('mt-0.5 shrink-0', compact ? 'size-2' : 'size-3')} />
                    <span
                      style={{ color: palette.inkPrimary }}
                      className={cn('font-medium leading-snug', compact ? 'line-clamp-1 text-[7px]' : 'text-[11px]')}
                    >
                      {item}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {card.verdict && !compact && (
            <div
              style={{ backgroundColor: palette.accentSoft, color: palette.accentInk }}
              className="rounded-xl px-3 py-2 text-[11.5px] font-bold leading-snug"
            >
              {card.verdict}
            </div>
          )}
        </div>
      )}

      {card.type === 'quote_card' && (
        <div className={cn('flex h-full flex-col justify-between', compact ? 'gap-1' : 'gap-3')}>
          <div
            style={{ backgroundColor: palette.cardSurface, borderColor: palette.border }}
            className={cn('flex flex-1 flex-col justify-center rounded-2xl border', compact ? 'p-2' : 'p-5')}
          >
            <div
              style={{ color: palette.accent }}
              className={cn('font-serif leading-none opacity-35', compact ? 'text-[22px]' : 'text-[52px]')}
            >
              “
            </div>
            <blockquote
              style={{ color: palette.inkPrimary }}
              className={cn(
                'font-extrabold leading-relaxed',
                compact ? 'line-clamp-4 text-[9px]' : 'text-[19px]',
              )}
            >
              {card.quote}
            </blockquote>
            {(card.author || card.context) && (
              <div
                style={{ color: palette.inkMuted }}
                className={cn('mt-3 font-medium', compact ? 'text-[7px]' : 'text-[12px]')}
              >
                {[card.author ? `— ${card.author}` : '', card.context ?? ''].filter(Boolean).join(' · ')}
              </div>
            )}
          </div>
          {card.takeaway && !compact && (
            <div
              style={{ backgroundColor: palette.accentSoft, color: palette.accentInk }}
              className="rounded-xl px-3.5 py-2.5 text-[12px] font-bold leading-snug"
            >
              {card.takeaway}
            </div>
          )}
        </div>
      )}

      {card.type === 'steps_card' && (
        <div className={cn('flex h-full flex-col', compact ? 'gap-1' : 'gap-2.5')}>
          <div>
            <h3
              style={{ color: palette.inkPrimary }}
              className={cn('font-extrabold leading-snug', compact ? 'line-clamp-2 text-[10px]' : 'text-[18px]')}
            >
              {card.title}
            </h3>
            {card.subtitle && !compact && (
              <p style={{ color: palette.inkMuted }} className="mt-0.5 text-[11.5px]">
                {card.subtitle}
              </p>
            )}
          </div>
          <div className={cn('relative flex flex-1 flex-col justify-center', compact ? 'gap-1' : 'gap-2')}>
            {card.steps.slice(0, compact ? 3 : 5).map((st, idx) => (
              <div key={idx} className="flex items-start gap-2.5">
                <div className="flex flex-col items-center">
                  <span
                    style={{ backgroundColor: palette.accent, color: '#ffffff' }}
                    className={cn(
                      'flex shrink-0 items-center justify-center rounded-full font-bold',
                      compact ? 'size-3.5 text-[7px]' : 'size-6 text-[11px]',
                    )}
                  >
                    {idx + 1}
                  </span>
                </div>
                <div
                  style={{ backgroundColor: palette.cardSurface, borderColor: palette.border }}
                  className={cn('min-w-0 flex-1 rounded-xl border', compact ? 'p-1' : 'px-3 py-2')}
                >
                  <div
                    style={{ color: palette.inkPrimary }}
                    className={cn('truncate font-bold', compact ? 'text-[7.5px]' : 'text-[12.5px]')}
                  >
                    {st.title}
                  </div>
                  {st.detail && !compact && (
                    <p style={{ color: palette.inkSecondary }} className="mt-0.5 line-clamp-2 text-[11px] leading-snug">
                      {st.detail}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {card.type === 'stat_card' && (
        <div className={cn('flex h-full flex-col', compact ? 'gap-1' : 'gap-2.5')}>
          <div>
            <h3
              style={{ color: palette.inkPrimary }}
              className={cn('font-extrabold leading-snug', compact ? 'line-clamp-2 text-[10px]' : 'text-[18px]')}
            >
              {card.title}
            </h3>
            {card.subtitle && !compact && (
              <p style={{ color: palette.inkMuted }} className="mt-0.5 text-[11.5px]">
                {card.subtitle}
              </p>
            )}
          </div>
          <div
            className={cn(
              'grid flex-1 items-stretch',
              card.stats.length <= 2 ? 'grid-cols-1' : 'grid-cols-2',
              compact ? 'gap-1' : 'gap-2.5',
            )}
          >
            {card.stats.slice(0, 4).map((st, idx) => {
              const hi = st.highlight === true;
              return (
                <div
                  key={idx}
                  style={{
                    backgroundColor: hi ? palette.accent : palette.cardSurface,
                    borderColor: hi ? palette.accent : palette.border,
                  }}
                  className={cn('flex min-w-0 flex-col justify-center rounded-xl border', compact ? 'p-1.5' : 'p-3')}
                >
                  <div
                    style={{ color: hi ? '#ffffff' : palette.accent }}
                    className={cn('font-extrabold tracking-tight tabular-nums leading-none', compact ? 'text-[11px]' : 'text-[26px]')}
                  >
                    {st.value}
                  </div>
                  <div
                    style={{ color: hi ? '#ffffff' : palette.inkPrimary }}
                    className={cn('mt-1.5 font-bold', compact ? 'truncate text-[7px]' : 'text-[12px]')}
                  >
                    {st.label}
                  </div>
                  {st.note && !compact && (
                    <div
                      style={{ color: hi ? 'rgba(255,255,255,0.85)' : palette.inkMuted }}
                      className="mt-0.5 line-clamp-2 text-[10.5px]"
                    >
                      {st.note}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
          {card.takeaway && !compact && (
            <div
              style={{ backgroundColor: palette.accentSoft, color: palette.accentInk }}
              className="rounded-xl px-3 py-2 text-[11.5px] font-bold leading-snug"
            >
              {card.takeaway}
            </div>
          )}
        </div>
      )}

      {card.type === 'checklist_card' && (
        <div className={cn('flex h-full flex-col', compact ? 'gap-1' : 'gap-2')}>
          <div>
            <h3
              style={{ color: palette.inkPrimary }}
              className={cn('font-extrabold leading-snug', compact ? 'line-clamp-2 text-[10px]' : 'text-[18px]')}
            >
              {card.title}
            </h3>
            {card.subtitle && !compact && (
              <p style={{ color: palette.inkMuted }} className="mt-0.5 text-[11.5px]">
                {card.subtitle}
              </p>
            )}
          </div>
          <div className={cn('flex flex-1 flex-col justify-center', compact ? 'gap-1' : 'gap-1.5')}>
            {card.items.slice(0, compact ? 4 : 7).map((it, idx) => {
              const checked = it.checked !== false;
              return (
                <div
                  key={idx}
                  style={{ backgroundColor: palette.cardSurface, borderColor: palette.border }}
                  className={cn('flex items-start gap-2 rounded-xl border', compact ? 'p-1' : 'px-2.5 py-2')}
                >
                  <span
                    style={{
                      backgroundColor: checked ? palette.accent : palette.cardSurfaceAlt,
                      borderColor: checked ? palette.accent : palette.border,
                    }}
                    className={cn(
                      'mt-0.5 flex shrink-0 items-center justify-center rounded-md border',
                      compact ? 'size-3' : 'size-4.5',
                    )}
                  >
                    {checked && <Check className={cn('text-white', compact ? 'size-2' : 'size-3')} />}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div
                      style={{ color: palette.inkPrimary }}
                      className={cn('font-bold leading-snug', compact ? 'truncate text-[7.5px]' : 'text-[12px]')}
                    >
                      {it.text}
                    </div>
                    {it.note && !compact && (
                      <div style={{ color: palette.inkMuted }} className="text-[10.5px] leading-snug">
                        {it.note}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
          {card.tip && !compact && (
            <div
              style={{ backgroundColor: palette.accentSoft, color: palette.accentInk }}
              className="rounded-xl px-3 py-2 text-[11.5px] font-bold leading-snug"
            >
              {card.tip}
            </div>
          )}
        </div>
      )}
    </SlideFrame>
  );
}
