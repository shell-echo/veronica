'use client';

import React, { useEffect, useId, useRef, useState } from 'react';
import type { DynamicWatermarkPayload } from '@/lib/preview/contract';

export interface DynamicWatermarkOverlayProps {
  watermark?: DynamicWatermarkPayload | null;
  /** Compact tiling density for small policy preview swatches. */
  compact?: boolean;
  className?: string;
}

/**
 * Policy-controlled dynamic anti-leak watermark overlay.
 *
 * Renders a crisp diagonal SVG-tiled non-interactive overlay (`pointer-events-none select-none`).
 * When `watermark.enforced` is true, attaches a lightweight `MutationObserver` to resist trivial
 * DOM removal or visibility tampering (visual deterrence — not OS/hardware DRM).
 */
export function DynamicWatermarkOverlay({
  watermark,
  compact = false,
  className = '',
}: DynamicWatermarkOverlayProps) {
  const rawId = useId();
  const patternId = `vrn-wm-${rawId.replace(/[^a-zA-Z0-9_-]/g, '')}`;
  const overlayRef = useRef<HTMLDivElement | null>(null);
  // P1-15: Persist repair counter across remounts in a component-level ref so DOM removal loops hit MAX_REPAIRS cleanly.
  const repairsRef = useRef(0);
  const [remountTick, setRemountTick] = useState(0);

  const enabled = Boolean(watermark?.enabled && watermark.primary_text);
  const enforced = Boolean(enabled && watermark?.enforced);

  const opacity = watermark ? Math.max(0.04, Math.min(0.35, Number(watermark.opacity) || 0.14)) : 0.14;
  const angleDeg = watermark ? Math.max(-60, Math.min(60, Math.round(Number(watermark.angle_deg) || -28))) : -28;
  const primaryText = watermark?.primary_text ?? '';
  const secondaryText = watermark?.secondary_text ?? '';

  // Reset cumulative repair budget only when enforcement is disabled
  useEffect(() => {
    if (!enforced) {
      repairsRef.current = 0;
    }
  }, [enforced]);

  // Lightweight tamper resilience when enforced=true (bounded remounts to avoid runaway loops)
  useEffect(() => {
    if (!enforced) return undefined;
    const MAX_REPAIRS = 25;
    if (repairsRef.current >= MAX_REPAIRS) return undefined;
    const node = overlayRef.current;
    const parent = node?.parentElement;
    if (!node || !parent || typeof MutationObserver === 'undefined') return undefined;

    const restoreStyles = (el: HTMLDivElement) => {
      el.style.position = 'absolute';
      el.style.inset = '0';
      el.style.pointerEvents = 'none';
      el.style.userSelect = 'none';
      el.style.display = 'block';
      el.style.visibility = 'visible';
      el.style.opacity = '1';
      el.style.zIndex = '40';
      el.removeAttribute('hidden');
    };

    const obs = new MutationObserver((records) => {
      if (repairsRef.current >= MAX_REPAIRS) {
        obs.disconnect();
        return;
      }
      for (const rec of records) {
        if (repairsRef.current >= MAX_REPAIRS) {
          obs.disconnect();
          return;
        }
        if (rec.type === 'childList') {
          if (!parent.contains(node)) {
            repairsRef.current += 1;
            if (repairsRef.current >= MAX_REPAIRS) {
              obs.disconnect();
            }
            setRemountTick((t) => t + 1);
            return;
          }
        } else if (rec.type === 'attributes' && rec.target === node) {
          const cs = typeof window !== 'undefined' ? window.getComputedStyle(node) : null;
          const tampered =
            node.hasAttribute('hidden') ||
            (cs && (cs.display === 'none' || cs.visibility === 'hidden' || Number.parseFloat(cs.opacity) < 0.9));
          if (tampered) {
            repairsRef.current += 1;
            restoreStyles(node);
            if (repairsRef.current >= MAX_REPAIRS) {
              obs.disconnect();
              return;
            }
          }
        }
      }
    });

    obs.observe(parent, { childList: true });
    obs.observe(node, { attributes: true, attributeFilter: ['style', 'class', 'hidden'] });
    return () => obs.disconnect();
  }, [enforced, remountTick]);

  if (!enabled || !watermark) return null;

  const tileWidth = compact ? 220 : 340;
  const tileHeight = compact ? 110 : 180;
  const primaryFontSize = compact ? 10.5 : 13;
  const secondaryFontSize = compact ? 8.5 : 10.5;
  const cx = tileWidth / 2;
  const cy = tileHeight / 2;

  return (
    <div
      key={remountTick}
      ref={overlayRef}
      data-testid="dynamic-watermark-overlay"
      data-watermark-enforced={enforced ? 'true' : 'false'}
      aria-hidden="true"
      className={`pointer-events-none absolute inset-0 z-40 overflow-hidden select-none ${className}`}
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
        userSelect: 'none',
        zIndex: 40,
      }}
    >
      <svg
        width="100%"
        height="100%"
        xmlns="http://www.w3.org/2000/svg"
        className="h-full w-full"
        style={{ display: 'block', pointerEvents: 'none' }}
      >
        <defs>
          <pattern
            id={patternId}
            width={tileWidth}
            height={tileHeight}
            patternUnits="userSpaceOnUse"
            patternTransform={`rotate(${angleDeg})`}
          >
            <text
              x={cx}
              y={secondaryText ? cy - 6 : cy + 4}
              textAnchor="middle"
              fill="currentColor"
              fillOpacity={opacity}
              fontSize={primaryFontSize}
              fontWeight="600"
              fontFamily="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
              letterSpacing="0.03em"
            >
              {primaryText}
            </text>
            {secondaryText && (
              <text
                x={cx}
                y={cy + 12}
                textAnchor="middle"
                fill="currentColor"
                fillOpacity={Math.max(0.03, opacity * 0.85)}
                fontSize={secondaryFontSize}
                fontWeight="500"
                fontFamily="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
              >
                {secondaryText}
              </text>
            )}
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill={`url(#${patternId})`} />
      </svg>
    </div>
  );
}
