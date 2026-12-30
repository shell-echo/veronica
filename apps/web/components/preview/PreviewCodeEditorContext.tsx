import React, { createContext, useContext } from 'react';
import { cn } from '@/lib/utils';

export interface PreviewCodeEditorProps {
  value: string;
  language: string;
  readOnly?: boolean;
  wordWrap?: 'on' | 'off';
  height?: string | number;
  className?: string;
  onChange?: (next: string) => void;
  onSave?: () => void;
}

export type PreviewCodeEditorComponent = React.ComponentType<PreviewCodeEditorProps>;

const PreviewCodeEditorContext = createContext<PreviewCodeEditorComponent | null>(null);

/**
 * Injects an interactive code editor (such as `MonacoCodeView` in the Studio SPA) into
 * `PreviewHost` without creating a compile-time dependency on `monaco-editor` inside thin
 * read-only SPAs such as `spa/public-surfaces`.
 */
export function PreviewCodeEditorProvider({
  component,
  children,
}: {
  component: PreviewCodeEditorComponent | null;
  children: React.ReactNode;
}) {
  return (
    <PreviewCodeEditorContext.Provider value={component}>
      {children}
    </PreviewCodeEditorContext.Provider>
  );
}

export function usePreviewCodeEditor(): PreviewCodeEditorComponent | null {
  return useContext(PreviewCodeEditorContext);
}

/**
 * Lightweight zero-dependency read-only code viewer used as the fallback inside `PreviewHost`
 * when no interactive Monaco editor is mounted (e.g. `spa/public-surfaces` `/share/:token`).
 */
export function ReadOnlyCodeView({
  value,
  wordWrap = 'off',
  className,
}: PreviewCodeEditorProps) {
  return (
    <div
      data-testid="readonly-code-view"
      className={cn(
        'app-scroll-viewport min-h-0 min-w-0 flex-1 overflow-auto bg-background p-4 font-mono text-xs leading-relaxed text-foreground',
        className,
      )}
    >
      <pre className={cn('m-0', wordWrap === 'on' ? 'whitespace-pre-wrap break-words' : 'whitespace-pre')}>
        <code>{value}</code>
      </pre>
    </div>
  );
}
