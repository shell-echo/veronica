'use client';

import React, { useState } from 'react';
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
  Moon,
  Route,
  Scale,
  Server,
  Sparkles,
  Terminal,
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

export function ModelPresetSvg({
  preset,
  className,
}: {
  preset: BuiltinModelIconKey;
  className?: string;
}) {
  const cls = cn('size-3.5 shrink-0', className);

  switch (preset) {
    case 'auto':
      return <Route className={cn(cls, 'text-indigo-500 dark:text-indigo-400')} aria-hidden="true" />;
    case 'deepseek':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-[#4D6BFE] dark:text-[#708CFF]')} aria-hidden="true">
          <path
            d="M4.2 13.4c.5-4.3 4.2-7.4 8.7-7.4 3.4 0 6.1 1.7 7.1 4.4-1.3-.3-2.5-.2-3.5.4.8 1.2.9 2.7.2 4.1-1 2.1-3.4 3.4-6.4 3.4-2.8 0-5.1-1.3-6.1-3.4-.1-.5-.1-1 0-1.5Z"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinejoin="round"
          />
          <path
            d="M3 16.4c1.6.9 3.6 1 5.4.3 1.4-.5 2.7-.5 4.1 0"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
          <circle cx="14.5" cy="10.8" r="1.15" fill="currentColor" />
        </svg>
      );
    case 'deepseek-reasoner':
      return <Brain className={cn(cls, 'text-[#4D6BFE] dark:text-[#819AFF]')} aria-hidden="true" />;
    case 'openai':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-emerald-600 dark:text-emerald-400')} aria-hidden="true">
          <circle cx="12" cy="12" r="3.2" stroke="currentColor" strokeWidth="1.7" />
          <path
            d="M12 3.5v5.3M12 15.2v5.3M4.6 7.8l4.6 2.6M14.8 13.6l4.6 2.6M19.4 7.8l-4.6 2.6M9.2 13.6l-4.6 2.6"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
          />
        </svg>
      );
    case 'anthropic':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-amber-700 dark:text-amber-400')} aria-hidden="true">
          <path
            d="M4.5 18.5 9.8 5.5h2.4l5.3 13M7.2 14h6.8M15 5.5h2.2l2.8 13"
            stroke="currentColor"
            strokeWidth="1.85"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'claude':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-amber-600 dark:text-amber-400')} aria-hidden="true">
          <path
            d="M12 3v18M3 12h18M5.6 5.6l12.8 12.8M18.4 5.6L5.6 18.4"
            stroke="currentColor"
            strokeWidth="1.85"
            strokeLinecap="round"
          />
        </svg>
      );
    case 'gemini':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-sky-500 dark:text-sky-400')} aria-hidden="true">
          <path
            d="M12 3c.7 4.9 4.1 8.3 9 9-4.9.7-8.3 4.1-9 9-.7-4.9-4.1-8.3-9-9 4.9-.7 8.3-4.1 9-9Z"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'qwen':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-violet-600 dark:text-violet-400')} aria-hidden="true">
          <polygon
            points="12,3 19.5,7.3 19.5,16.7 12,21 4.5,16.7 4.5,7.3"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinejoin="round"
          />
          <circle cx="12" cy="12" r="2.6" stroke="currentColor" strokeWidth="1.7" />
          <path d="M14.2 14.2 17.5 17.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
        </svg>
      );
    case 'glm':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-blue-600 dark:text-blue-400')} aria-hidden="true">
          <rect x="4" y="4" width="16" height="16" rx="4" stroke="currentColor" strokeWidth="1.8" />
          <path
            d="M8.5 9h7l-7 6h7"
            stroke="currentColor"
            strokeWidth="1.85"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'moonshot':
      return <Moon className={cn(cls, 'text-slate-700 dark:text-slate-200')} aria-hidden="true" />;
    case 'kimi':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-cyan-600 dark:text-cyan-300')} aria-hidden="true">
          <path
            d="M7 5v14M16.5 5 9.5 12l7.5 7"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="17.5" cy="6.2" r="1.4" fill="currentColor" />
        </svg>
      );
    case 'llama':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-blue-500 dark:text-sky-400')} aria-hidden="true">
          <path
            d="M4.2 14.2c0-3 1.7-5.7 4-5.7 1.8 0 3 1.6 3.8 3.5.8-1.9 2-3.5 3.8-3.5 2.3 0 4 2.7 4 5.7 0 2.1-1.3 3.3-3 3.3-1.8 0-3.1-1.6-4.8-4.5-1.7 2.9-3 4.5-4.8 4.5-1.7 0-3-1.2-3-3.3Z"
            stroke="currentColor"
            strokeWidth="1.85"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'mistral':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-orange-500 dark:text-orange-400')} aria-hidden="true">
          <path
            d="M4 6h4v4h8V6h4v12h-4v-4h-3v4h-2v-4H8v4H4V6Z"
            stroke="currentColor"
            strokeWidth="1.75"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'cohere':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-teal-600 dark:text-teal-400')} aria-hidden="true">
          <rect x="4" y="5" width="14" height="6" rx="3" stroke="currentColor" strokeWidth="1.8" />
          <rect x="4" y="13" width="9" height="6" rx="3" stroke="currentColor" strokeWidth="1.8" />
          <circle cx="17.5" cy="16" r="2.5" stroke="currentColor" strokeWidth="1.8" />
        </svg>
      );
    case 'xai':
    case 'grok':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-foreground')} aria-hidden="true">
          <path
            d="M5 5l14 14M19 5 5 19"
            stroke="currentColor"
            strokeWidth="2.1"
            strokeLinecap="round"
          />
          {preset === 'grok' && <circle cx="17.5" cy="6.5" r="2" fill="currentColor" />}
        </svg>
      );
    case 'minimax':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-rose-500 dark:text-rose-400')} aria-hidden="true">
          <path
            d="M4 17V7l4.5 6L12 8.5 15.5 13 20 7v10"
            stroke="currentColor"
            strokeWidth="1.9"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case 'doubao':
      return (
        <svg viewBox="0 0 24 24" fill="none" className={cn(cls, 'text-sky-600 dark:text-sky-400')} aria-hidden="true">
          <circle cx="12" cy="12" r="8" stroke="currentColor" strokeWidth="1.8" />
          <circle cx="9.2" cy="10.8" r="1.2" fill="currentColor" />
          <circle cx="14.8" cy="10.8" r="1.2" fill="currentColor" />
          <path d="M9 14.5c.8 1.2 2 1.8 3 1.8s2.2-.6 3-1.8" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
        </svg>
      );
    case 'ollama':
      return <Terminal className={cn(cls, 'text-zinc-700 dark:text-zinc-200')} aria-hidden="true" />;
    case 'vllm':
      return <Server className={cn(cls, 'text-indigo-600 dark:text-indigo-400')} aria-hidden="true" />;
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
