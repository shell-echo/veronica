'use client';

import React, { useId, useState } from 'react';
import {
  AudioLines,
  Bot,
  Brain,
  Code2,
  Cpu,
  Eye,
  Film,
  Globe,
  Image as ImageIcon,
  Route,
  Scale,
  Sparkles,
  Zap,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import {
  AUTO_ROUTE_MODEL_ID,
  resolveEffectiveModelIcon,
  resolveModelRoleBadge,
  type BuiltinModelIconKey,
} from '@/lib/workspace/modelIcons';

export { AUTO_ROUTE_MODEL_ID, resolveModelRoleBadge };

const OPENAI_PETAL_PATH = 'M14.64 13.53V6.93A4.25 4.25 0 0 0 6.15 6.66';
const OPENAI_ROTATIONS = [0, 60, 120, 180, 240, 300] as const;

export function ModelPresetSvg({
  preset,
  className,
}: {
  preset: BuiltinModelIconKey;
  className?: string;
}) {
  const uid = useId();
  const cls = cn('size-3.5 shrink-0', className);

  switch (preset) {
    case 'auto':
      return <Route className={cn(cls, 'text-indigo-500 dark:text-indigo-400')} aria-hidden="true" />;

    case 'openai':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#10A37F] dark:text-[#34D399]')}
          aria-hidden="true"
        >
          {OPENAI_ROTATIONS.map((deg) => (
            <path
              key={deg}
              d={OPENAI_PETAL_PATH}
              transform={deg === 0 ? undefined : `rotate(${deg} 12 12)`}
              stroke="currentColor"
              strokeWidth="1.65"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          ))}
        </svg>
      );

    case 'claude':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#D97757] dark:text-[#E58A6B]')}
          aria-hidden="true"
        >
          <path
            d="M12.62 9.4L12.43 1.8Q12 1.25 11.57 1.8L11.38 9.4Z M13.74 10L16.5 4.9Q16.48 4.25 15.9 4.55L12.86 9.49Z M14.56 11.23L21.05 7.27Q21.31 6.63 20.62 6.53L13.94 10.17Z M14.6 12.51L20.4 12.35Q20.95 12 20.4 11.65L14.6 11.49Z M13.94 13.83L20.62 17.47Q21.31 17.38 21.05 16.73L14.56 12.77Z M12.86 14.51L15.9 19.45Q16.48 19.75 16.5 19.1L13.74 14Z M11.38 14.6L11.57 22.2Q12 22.75 12.43 22.2L12.62 14.6Z M10.26 14L7.5 19.1Q7.53 19.75 8.1 19.45L11.14 14.51Z M9.44 12.77L2.95 16.73Q2.69 17.38 3.38 17.47L10.06 13.83Z M9.4 11.49L3.6 11.65Q3.05 12 3.6 12.35L9.4 12.51Z M10.06 10.17L3.38 6.53Q2.69 6.62 2.95 7.27L9.44 11.23Z M11.14 9.49L8.1 4.55Q7.52 4.25 7.5 4.9L10.26 10Z"
            fill="currentColor"
          />
          <circle cx="12" cy="12" r="2.75" fill="currentColor" />
        </svg>
      );

    case 'anthropic':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#C26547] dark:text-[#E89B7E]')}
          aria-hidden="true"
        >
          <path
            d="M8.55 5.2h2.7L16.3 18.8h-2.75l-1.05-2.95H7.25L6.2 18.8H3.5L8.55 5.2Zm2.95 8.2L9.9 8.75 8.25 13.4h3.25Z"
            fill="currentColor"
          />
          <path d="M13.55 5.2h2.75l4.9 13.6h-2.75L13.55 5.2Z" fill="currentColor" />
        </svg>
      );

    case 'deepseek':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#4D6BFE] dark:text-[#708CFF]')}
          aria-hidden="true"
        >
          <path
            d="M21.2 10.3c-.65-2.65-3.2-4.65-6.55-4.65-3.75 0-6.8 2.45-7.65 5.95-.55.15-1.2.15-1.85-.1-.7-.28-1.15-1-1.35-1.85-.18-.6-.95-.65-1.15-.05-.5 1.45-.15 3.1.9 4.2-.8.7-1.15 1.65-.85 2.55.18.52.85.58 1.15.15.65-.92 1.7-1.35 2.85-1.2 1.4 2.2 4.1 3.5 7.2 3.5 4.35 0 7.7-2.8 7.7-6.4 0-.75-.15-1.4-.4-2.05Z"
            fill="currentColor"
          />
          <path
            d="M12.3 13.9c.75 1.25 2.05 1.9 3.55 1.7-.95-.35-1.6-1.05-1.85-2.05"
            stroke="#FFFFFF"
            strokeOpacity="0.88"
            strokeWidth="1.25"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="16.9" cy="10.8" r="1.25" fill="#FFFFFF" />
        </svg>
      );

    case 'deepseek-reasoner':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#4D6BFE] dark:text-[#819AFF]')}
          aria-hidden="true"
        >
          <path
            d="M19.8 11.7c-.55-2.35-2.85-4.1-5.85-4.1-3.35 0-6.05 2.15-6.8 5.25-.5.14-1.05.12-1.6-.1-.62-.25-1.02-.88-1.2-1.62-.16-.52-.84-.56-1.02-.04-.44 1.28-.14 2.74.78 3.72-.7.62-1 1.46-.74 2.26.16.46.75.52 1.02.14.58-.82 1.5-1.2 2.52-1.06 1.25 1.95 3.65 3.1 6.4 3.1 3.85 0 6.82-2.48 6.82-5.65 0-.66-.13-1.25-.33-1.8Z"
            fill="currentColor"
          />
          <circle cx="15.8" cy="12.2" r="1.15" fill="#FFFFFF" />
          <path
            d="M18.6 2.2c.3 1.75 1.45 2.9 3.2 3.2-1.75.3-2.9 1.45-3.2 3.2-.3-1.75-1.45-2.9-3.2-3.2 1.75-.3 2.9-1.45 3.2-3.2Z"
            fill="currentColor"
          />
        </svg>
      );

    case 'gemini':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cls} aria-hidden="true">
          <defs>
            <linearGradient id={uid} x1="2.5" y1="2.5" x2="21.5" y2="21.5" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#38BDF8" />
              <stop offset="52%" stopColor="#6366F1" />
              <stop offset="100%" stopColor="#A855F7" />
            </linearGradient>
          </defs>
          <path
            d="M12 2c.55 5.35 4.65 9.45 10 10-5.35.55-9.45 4.65-10 10-.55-5.35-4.65-9.45-10-10 5.35-.55 9.45-4.65 10-10Z"
            fill={`url(#${uid})`}
          />
        </svg>
      );

    case 'qwen':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#615CED] dark:text-[#8B85FF]')}
          aria-hidden="true"
        >
          <path
            d="M12 2.4 19.8 6.9v8.8l-7.8 4.5-7.8-4.5V6.9L12 2.4Z"
            stroke="currentColor"
            strokeWidth="1.9"
            strokeLinejoin="round"
          />
          <path
            d="M12 5.4 17.4 12 12 18.6 6.6 12 12 5.4Z"
            fill="currentColor"
            fillOpacity="0.22"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path
            d="M12 8.7 15.1 12 12 15.3 8.9 12 12 8.7Z"
            fill="currentColor"
          />
          <path d="M14.7 14.7 19.6 19.6" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" />
        </svg>
      );

    case 'glm':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#2B5AED] dark:text-[#638CFF]')}
          aria-hidden="true"
        >
          <rect
            x="3.2"
            y="3.2"
            width="17.6"
            height="17.6"
            rx="4.6"
            fill="currentColor"
            fillOpacity="0.12"
            stroke="currentColor"
            strokeWidth="1.75"
          />
          <path
            d="M7.6 8.4h8.8L7.6 15.6h8.8"
            stroke="currentColor"
            strokeWidth="2.05"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="7.6" cy="8.4" r="1.35" fill="currentColor" />
          <circle cx="16.4" cy="15.6" r="1.35" fill="currentColor" />
        </svg>
      );

    case 'moonshot':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-slate-800 dark:text-slate-100')}
          aria-hidden="true"
        >
          <path
            d="M19.8 14.6a8.2 8.2 0 0 1-10.4-10.4 8.4 8.4 0 1 0 10.4 10.4Z"
            fill="currentColor"
          />
          <path
            d="M17.2 4.2c.22 1.15.95 1.88 2.1 2.1-1.15.22-1.88.95-2.1 2.1-.22-1.15-.95-1.88-2.1-2.1 1.15-.22 1.88-.95 2.1-2.1Z"
            fill="currentColor"
          />
        </svg>
      );

    case 'kimi':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-slate-900 dark:text-slate-100')}
          aria-hidden="true"
        >
          <path
            d="M6.2 4.8h2.8v6.2l5.6-6.2h3.4l-6.1 6.7 6.5 7.7h-3.5l-5.9-7.1v7.1H6.2V4.8Z"
            fill="currentColor"
          />
          <path
            d="M18.6 3.1c.2 1.05.85 1.7 1.9 1.9-1.05.2-1.7.85-1.9 1.9-.2-1.05-.85-1.7-1.9-1.9 1.05-.2 1.7-.85 1.9-1.9Z"
            className="text-cyan-500 dark:text-cyan-400"
            fill="currentColor"
          />
        </svg>
      );

    case 'llama':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#0668E1] dark:text-[#4EA0FF]')}
          aria-hidden="true"
        >
          <path
            d="M3.1 14.3c0-3.45 1.9-6.6 4.45-6.6 2.05 0 3.35 1.85 4.45 4.05 1.1-2.2 2.4-4.05 4.45-4.05 2.55 0 4.45 3.15 4.45 6.6 0 2.4-1.45 3.95-3.4 3.95-2.05 0-3.5-1.85-5.5-5.1-2 3.25-3.45 5.1-5.5 5.1-1.95 0-3.4-1.55-3.4-3.95Z"
            stroke="currentColor"
            strokeWidth="2.15"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'mistral':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cls} aria-hidden="true">
          <rect x="3" y="4.5" width="3.6" height="2.8" rx="0.3" fill="#F7D046" />
          <rect x="17.4" y="4.5" width="3.6" height="2.8" rx="0.3" fill="#F7D046" />
          <rect x="3" y="7.6" width="6.2" height="2.8" rx="0.3" fill="#F2A73B" />
          <rect x="14.8" y="7.6" width="6.2" height="2.8" rx="0.3" fill="#F2A73B" />
          <rect x="3" y="10.7" width="18" height="2.8" rx="0.3" fill="#EE792F" />
          <rect x="3" y="13.8" width="3.6" height="2.8" rx="0.3" fill="#EB5829" />
          <rect x="10.2" y="13.8" width="3.6" height="2.8" rx="0.3" fill="#EB5829" />
          <rect x="17.4" y="13.8" width="3.6" height="2.8" rx="0.3" fill="#EB5829" />
          <rect x="2.5" y="16.9" width="5.2" height="2.8" rx="0.3" fill="#EA3326" />
          <rect x="16.3" y="16.9" width="5.2" height="2.8" rx="0.3" fill="#EA3326" />
        </svg>
      );

    case 'cohere':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#39594D] dark:text-[#5EEAD4]')}
          aria-hidden="true"
        >
          <path
            d="M4.2 7.5a3.5 3.5 0 0 1 3.5-3.5h7.6a4.5 4.5 0 0 1 0 9H9.5c-2.9 0-5.3-2.4-5.3-5.5Z"
            fill="currentColor"
          />
          <rect x="4.2" y="14.2" width="9.6" height="5.6" rx="2.8" fill="currentColor" fillOpacity="0.72" />
          <circle cx="17.4" cy="17" r="2.8" className="text-[#D18EE2] dark:text-[#E879F9]" fill="currentColor" />
        </svg>
      );

    case 'xai':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-foreground')} aria-hidden="true">
          <path d="M3.8 4.2h3.4l5.4 7.7-1.7 2.4-7.1-10.1Z" fill="currentColor" />
          <path d="M16.8 4.2h3.4L7.2 19.8H3.8L16.8 4.2Z" fill="currentColor" />
          <path d="M13.6 13.7l1.7-2.4 4.9 8.5h-3.4l-3.2-6.1Z" fill="currentColor" />
        </svg>
      );

    case 'grok':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-foreground')} aria-hidden="true">
          <path
            d="M18.4 8.2a7.5 7.5 0 1 0 1.1 3.8"
            stroke="currentColor"
            strokeWidth="2.1"
            strokeLinecap="round"
          />
          <path
            d="M4.2 19.8 19.8 4.2"
            stroke="currentColor"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <circle cx="19.2" cy="4.8" r="1.4" fill="currentColor" />
        </svg>
      );

    case 'minimax':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#F23F5D] dark:text-[#FF6B84]')}
          aria-hidden="true"
        >
          <rect x="3.2" y="8.4" width="2.5" height="7.2" rx="1.25" fill="currentColor" />
          <rect x="7.1" y="5.2" width="2.6" height="13.6" rx="1.3" fill="currentColor" />
          <rect x="11" y="8.8" width="2.5" height="6.4" rx="1.25" fill="currentColor" fillOpacity="0.72" />
          <rect x="14.6" y="5.2" width="2.6" height="13.6" rx="1.3" fill="currentColor" />
          <rect x="18.5" y="8.4" width="2.5" height="7.2" rx="1.25" fill="currentColor" />
        </svg>
      );

    case 'doubao':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#2563EB] dark:text-[#60A5FA]')}
          aria-hidden="true"
        >
          <circle cx="12" cy="12.4" r="8.4" fill="currentColor" fillOpacity="0.14" stroke="currentColor" strokeWidth="1.85" />
          <path
            d="M6.4 9.1c1.6-2.8 5.2-4.2 8.7-3.2 1.2.35 2.2 1 2.9 1.9-2.2-.8-4.7-.5-6.6.8-1.5 1-3.3 1.2-5 .5Z"
            fill="currentColor"
          />
          <circle cx="9.3" cy="12.6" r="1.25" fill="currentColor" />
          <circle cx="14.7" cy="12.6" r="1.25" fill="currentColor" />
          <path
            d="M9.4 15.6c.75 1 1.65 1.45 2.6 1.45s1.85-.45 2.6-1.45"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
        </svg>
      );

    case 'ollama':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-zinc-900 dark:text-zinc-100')}
          aria-hidden="true"
        >
          <path
            d="M8.5 9.2V4.8c0-1.15.8-1.8 1.55-1.8s1.55.65 1.55 1.8v3.1h.8V4.8c0-1.15.8-1.8 1.55-1.8s1.55.65 1.55 1.8v4.4c1.85 1 3 2.85 3 5.1 0 3.7-2.85 6.5-6.5 6.5S5.5 18 5.5 14.3c0-2.25 1.15-4.1 3-5.1Z"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinejoin="round"
          />
          <circle cx="9.6" cy="13.2" r="1.1" fill="currentColor" />
          <circle cx="14.4" cy="13.2" r="1.1" fill="currentColor" />
          <path
            d="M10.7 16.1c.45.55 1.15.8 1.3.8s.85-.25 1.3-.8M12 15.4v1.4"
            stroke="currentColor"
            strokeWidth="1.45"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'vllm':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#4F46E5] dark:text-[#818CF8]')}
          aria-hidden="true"
        >
          <path d="M3.5 5.2h3.5l4.4 11.4 1.6-4.1 2.2 1.8-2.6 5.5H9.4L3.5 5.2Z" fill="currentColor" />
          <path
            d="M16.4 3.5h4.1l-3.8 6.4h3.4l-6.6 9.8 1.8-6.4h-3.1l4.2-9.8Z"
            className="text-amber-500 dark:text-amber-400"
            fill="currentColor"
          />
        </svg>
      );

    case 'openrouter':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#6366F1] dark:text-[#818CF8]')}
          aria-hidden="true"
        >
          <path
            d="M3.5 12h4.2c1.8 0 2.9-.9 4-2.4l1.4-2c.8-1.1 1.7-1.6 3.1-1.6h3.4"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          />
          <path
            d="M7.7 12c1.8 0 2.9.9 4 2.4l1.4 2c.8 1.1 1.7 1.6 3.1 1.6h3.4"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          />
          <path
            d="M17.2 3.6 20.4 6l-3.2 2.4M17.2 15.6 20.4 18l-3.2 2.4"
            stroke="currentColor"
            strokeWidth="1.9"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'azure':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#0078D4] dark:text-[#38A9FF]')}
          aria-hidden="true"
        >
          <path d="M10.4 3.8 3.2 18.4h4.4l5.3-11.2-2.5-3.4Z" fill="currentColor" fillOpacity="0.82" />
          <path d="M13.3 3.8 9.9 11l4.8 4.9-7.1 2.5h13.2L13.3 3.8Z" fill="currentColor" />
        </svg>
      );

    case 'bedrock':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#01A88D] dark:text-[#2DD4BF]')}
          aria-hidden="true"
        >
          <path
            d="M12 2.8 19.8 7.2v9.6L12 21.2 4.2 16.8V7.2L12 2.8Z"
            stroke="currentColor"
            strokeWidth="1.85"
            strokeLinejoin="round"
          />
          <path d="M4.5 7.4 12 11.7l7.5-4.3M12 11.7v9.2" stroke="currentColor" strokeWidth="1.75" strokeLinejoin="round" />
          <path d="M7.6 13.8 12 16.3l4.4-2.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="12" cy="7.2" r="1.45" fill="currentColor" />
        </svg>
      );

    case 'vertex':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#4285F4] dark:text-[#60A5FA]')}
          aria-hidden="true"
        >
          <path
            d="M4.8 7.2 12 19.6 19.2 7.2M4.8 7.2h14.4M12 4.4v15.2"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="4.8" cy="7.2" r="1.75" fill="currentColor" />
          <circle cx="19.2" cy="7.2" r="1.75" fill="currentColor" />
          <circle cx="12" cy="4.4" r="1.65" fill="currentColor" />
          <circle cx="12" cy="19.6" r="1.85" fill="currentColor" />
        </svg>
      );

    case 'siliconflow':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#7C3AED] dark:text-[#A78BFA]')}
          aria-hidden="true"
        >
          <path
            d="M17.8 5.2H9.6a3.4 3.4 0 0 0-2.6 5.6l1.7 1.2h6.8a2.3 2.3 0 0 1 0 4.6H6.2"
            stroke="currentColor"
            strokeWidth="2.3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M6.2 18.8h8.2a3.4 3.4 0 0 0 2.6-5.6L15.3 12H8.5a2.3 2.3 0 0 1 0-4.6h9.3"
            stroke="currentColor"
            strokeWidth="2.3"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeOpacity="0.45"
          />
        </svg>
      );

    case 'volcengine':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#1664FF] dark:text-[#5B94FF]')}
          aria-hidden="true"
        >
          <path d="M12 3.2 21 19.2h-5.4L12 12.6l-3.6 6.6H3L12 3.2Z" fill="currentColor" />
          <path
            d="M12 13.8 14.9 19.2H9.1L12 13.8Z"
            className="text-cyan-400 dark:text-cyan-300"
            fill="currentColor"
          />
        </svg>
      );

    case 'aliyun':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#FF6A00] dark:text-[#FF8533]')}
          aria-hidden="true"
        >
          <path
            d="M7.8 6.8H5.2A2.2 2.2 0 0 0 3 9v6a2.2 2.2 0 0 0 2.2 2.2h2.6"
            stroke="currentColor"
            strokeWidth="2.3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M16.2 6.8h2.6A2.2 2.2 0 0 1 21 9v6a2.2 2.2 0 0 1-2.2 2.2h-2.6"
            stroke="currentColor"
            strokeWidth="2.3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path d="M8.8 12h6.4" stroke="currentColor" strokeWidth="2.35" strokeLinecap="round" />
        </svg>
      );

    case 'huggingface':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cls} aria-hidden="true">
          <circle
            cx="12"
            cy="11.2"
            r="7.8"
            className="fill-[#FFD21E] stroke-[#B45309] dark:fill-[#FACC15] dark:stroke-[#A16207]"
            strokeWidth="1.35"
          />
          <path
            d="M8.2 10.2c.4-.85 1.35-.85 1.75 0M14.05 10.2c.4-.85 1.35-.85 1.75 0"
            stroke="#78350F"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
          <path
            d="M8.7 13.1c.9 1.35 2.05 2 3.3 2s2.4-.65 3.3-2"
            stroke="#78350F"
            strokeWidth="1.55"
            strokeLinecap="round"
          />
          <path
            d="M5.2 15.8c-1.4-.3-2.2.55-1.9 1.8.3 1.15 1.8 2.15 3.8 2.15M18.8 15.8c1.4-.3 2.2.55 1.9 1.8-.3 1.15-1.8 2.15-3.8 2.15"
            className="stroke-[#B45309] dark:stroke-[#FACC15]"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
        </svg>
      );

    case 'perplexity':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#20808D] dark:text-[#38BDF8]')}
          aria-hidden="true"
        >
          <path d="M12 3v18M4.5 9.5h15M6.5 4.8 12 9.5l5.5-4.7M6.5 19.2 12 14.5l5.5 4.7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M6.5 4.8v14.4M17.5 4.8v14.4" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeOpacity="0.72" />
        </svg>
      );

    case 'nvidia':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#76B900] dark:text-[#8CE000]')}
          aria-hidden="true"
        >
          <path
            d="M2.5 12.2C4.7 7.6 8.6 5.4 13 5.4c3.9 0 7.1 2.1 8.6 5.6-2 4.6-5.7 7.4-10.1 7.4-3.6 0-6.8-2.1-9-6.2Z"
            stroke="currentColor"
            strokeWidth="1.85"
            strokeLinejoin="round"
          />
          <path
            d="M6.4 12.1c1.3-2.4 3.6-3.7 6.3-3.7 2.4 0 4.3 1.2 5.2 3.1-1.3 2.5-3.4 4-6 4-1.8 0-3.3-.9-4.1-2.3.8-1.3 2.1-2.1 3.7-2.1 1.2 0 2.2.6 2.7 1.5"
            stroke="currentColor"
            strokeWidth="1.75"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'hunyuan':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#0052D9] dark:text-[#4D8BFF]')}
          aria-hidden="true"
        >
          <path
            d="M12 3.4a8.6 8.6 0 0 1 7.45 12.9c-1.85-3.05-4.7-4.8-7.45-4.3-2.8.5-4.7 2.65-5.15 5.45A8.6 8.6 0 0 1 12 3.4Z"
            fill="currentColor"
          />
          <path
            d="M12 20.6a8.6 8.6 0 0 1-7.45-12.9c1.85 3.05 4.7 4.8 7.45 4.3 2.8-.5 4.7-2.65 5.15-5.45A8.6 8.6 0 0 1 12 20.6Z"
            fill="currentColor"
            fillOpacity="0.58"
          />
        </svg>
      );

    case 'stepfun':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#2563EB] dark:text-[#60A5FA]')}
          aria-hidden="true"
        >
          <path
            d="M4 18.5h4.5v-4.2H13v-4.2h4.2"
            stroke="currentColor"
            strokeWidth="2.15"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M17.8 3.2c.3 1.75 1.35 2.8 3.1 3.1-1.75.3-2.8 1.35-3.1 3.1-.3-1.75-1.35-2.8-3.1-3.1 1.75-.3 2.8-1.35 3.1-3.1Z"
            fill="currentColor"
          />
        </svg>
      );

    case 'yi':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#0F766E] dark:text-[#2DD4BF]')}
          aria-hidden="true"
        >
          <circle cx="9" cy="12" r="5.1" stroke="currentColor" strokeWidth="2.2" />
          <path d="M18.2 6.8v10.4" stroke="currentColor" strokeWidth="2.35" strokeLinecap="round" />
          <circle cx="18.2" cy="4.2" r="1.25" fill="currentColor" />
        </svg>
      );

    case 'baichuan':
      return (
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className={cn(cls, 'text-[#FF5A1F] dark:text-[#FF7A45]')}
          aria-hidden="true"
        >
          <path
            d="M6.4 5.2c.5 4.6-.2 9.4-2.2 13.6"
            stroke="currentColor"
            strokeWidth="2.35"
            strokeLinecap="round"
          />
          <path
            d="M12.3 4.8v14.4"
            stroke="currentColor"
            strokeWidth="2.35"
            strokeLinecap="round"
          />
          <path
            d="M18.4 4.8v14.4"
            stroke="currentColor"
            strokeWidth="2.35"
            strokeLinecap="round"
          />
        </svg>
      );

    case 'vision':
      return <Eye className={cn(cls, 'text-cyan-600 dark:text-cyan-400')} aria-hidden="true" />;
    case 'image':
      return <ImageIcon className={cn(cls, 'text-pink-600 dark:text-pink-400')} aria-hidden="true" />;
    case 'arbiter':
      return <Scale className={cn(cls, 'text-amber-600 dark:text-amber-400')} aria-hidden="true" />;
    case 'reasoning':
      return <Brain className={cn(cls, 'text-purple-600 dark:text-purple-400')} aria-hidden="true" />;
    case 'audio':
      return <AudioLines className={cn(cls, 'text-emerald-600 dark:text-emerald-400')} aria-hidden="true" />;
    case 'video':
      return <Film className={cn(cls, 'text-fuchsia-600 dark:text-fuchsia-400')} aria-hidden="true" />;
    case 'code':
      return <Code2 className={cn(cls, 'text-sky-600 dark:text-sky-400')} aria-hidden="true" />;
    case 'sparkle':
      return <Sparkles className={cn(cls, 'text-sky-500 dark:text-sky-400')} aria-hidden="true" />;
    case 'globe':
      return <Globe className={cn(cls, 'text-blue-600 dark:text-blue-400')} aria-hidden="true" />;
    case 'bot':
      return <Bot className={cn(cls, 'text-primary')} aria-hidden="true" />;
    case 'zap':
      return <Zap className={cn(cls, 'text-amber-500 dark:text-amber-400')} aria-hidden="true" />;
    case 'cpu':
    default:
      return <Cpu className={cn(cls, 'text-muted-foreground')} aria-hidden="true" />;
  }
}

export function ModelIcon({
  modelId,
  icon,
  offeringIcon,
  providerIcon,
  modelRole,
  className,
}: {
  modelId: string;
  /** Convenience alias for `offeringIcon` (or single configured icon on a provider). */
  icon?: string | null;
  offeringIcon?: string | null;
  providerIcon?: string | null;
  modelRole?: string | null;
  className?: string;
}) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null);
  const resolved = resolveEffectiveModelIcon({
    modelId,
    offeringIcon: offeringIcon !== undefined ? offeringIcon : icon,
    providerIcon,
    modelRole,
  });

  if (resolved.kind === 'url' && failedUrl !== resolved.url) {
    return (
      /* eslint-disable-next-line @next/next/no-img-element */
      <img
        src={resolved.url}
        alt=""
        aria-hidden="true"
        referrerPolicy="no-referrer"
        loading="lazy"
        onError={() => setFailedUrl(resolved.url)}
        className={cn('size-3.5 shrink-0 rounded-sm object-contain', className)}
      />
    );
  }

  const preset = resolved.kind === 'url' ? resolved.fallbackPreset : resolved.preset;
  return <ModelPresetSvg preset={preset} className={className} />;
}
