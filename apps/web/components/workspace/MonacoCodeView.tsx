'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

type MonacoModule = typeof import('monaco-editor');

let monacoPromise: Promise<MonacoModule> | null = null;
let workerEnvConfigured = false;
let fallbackWorkerUrl: string | null = null;

function createFallbackWorker(): Worker {
  if (!fallbackWorkerUrl) {
    const blob = new Blob(['self.onmessage = function() {};'], { type: 'application/javascript' });
    fallbackWorkerUrl = URL.createObjectURL(blob);
  }
  return new Worker(fallbackWorkerUrl);
}

function ensureMonacoEnvironment() {
  if (workerEnvConfigured || typeof window === 'undefined') return;
  workerEnvConfigured = true;
  const g = window as unknown as {
    MonacoEnvironment?: { getWorker?: (workerId: string, label: string) => Worker };
  };
  g.MonacoEnvironment = {
    getWorker(_workerId: string, label: string) {
      try {
        if (label === 'json') {
          return new Worker(new URL('monaco-editor/language/json/json.worker.js', import.meta.url), {
            type: 'module',
          });
        }
        if (label === 'css' || label === 'scss' || label === 'less') {
          return new Worker(new URL('monaco-editor/language/css/css.worker.js', import.meta.url), {
            type: 'module',
          });
        }
        if (label === 'html' || label === 'handlebars' || label === 'razor') {
          return new Worker(new URL('monaco-editor/language/html/html.worker.js', import.meta.url), {
            type: 'module',
          });
        }
        if (label === 'typescript' || label === 'javascript') {
          return new Worker(new URL('monaco-editor/language/typescript/ts.worker.js', import.meta.url), {
            type: 'module',
          });
        }
        return new Worker(new URL('monaco-editor/editor/editor.worker.js', import.meta.url), {
          type: 'module',
        });
      } catch {
        return createFallbackWorker();
      }
    },
  };
}

function loadMonaco(): Promise<MonacoModule> {
  if (!monacoPromise) {
    ensureMonacoEnvironment();
    monacoPromise = import('monaco-editor');
  }
  return monacoPromise;
}

function isDocumentDark(): boolean {
  if (typeof document === 'undefined') return true;
  return document.documentElement.classList.contains('dark');
}

export interface MonacoCodeViewProps {
  value: string;
  language: string;
  readOnly?: boolean;
  wordWrap?: 'on' | 'off';
  onChange?: (nextValue: string) => void;
  onSave?: () => void;
  className?: string;
}

export function MonacoCodeView({
  value,
  language,
  readOnly = true,
  wordWrap = 'on',
  onChange,
  onSave,
  className,
}: MonacoCodeViewProps) {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const monacoRef = useRef<MonacoModule | null>(null);
  const editorRef = useRef<import('monaco-editor').editor.IStandaloneCodeEditor | null>(null);
  const suppressChangeRef = useRef(false);
  const onChangeRef = useRef(onChange);
  const onSaveRef = useRef(onSave);
  const readOnlyRef = useRef(readOnly);
  const initialValueRef = useRef(value);
  const initialLangRef = useRef(language);

  const [status, setStatus] = useState<'loading' | 'ready' | 'fallback'>('loading');

  onChangeRef.current = onChange;
  onSaveRef.current = onSave;
  readOnlyRef.current = readOnly;

  useEffect(() => {
    let cancelled = false;
    let disposeChange: { dispose: () => void } | null = null;
    let themeObserver: MutationObserver | null = null;

    void loadMonaco()
      .then((monaco) => {
        if (cancelled || !hostRef.current) return;
        monacoRef.current = monaco;

        const applyTheme = () => {
          monaco.editor.setTheme(isDocumentDark() ? 'vs-dark' : 'vs');
        };
        applyTheme();

        const model = monaco.editor.createModel(initialValueRef.current, initialLangRef.current || 'plaintext');
        const editor = monaco.editor.create(hostRef.current, {
          model,
          readOnly: readOnlyRef.current,
          automaticLayout: true,
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          wordWrap,
          fontSize: 12,
          lineHeight: 19,
          tabSize: 2,
          folding: true,
          lineNumbersMinChars: 3,
          glyphMargin: false,
          renderLineHighlight: readOnlyRef.current ? 'none' : 'line',
          overviewRulerBorder: false,
          scrollbar: {
            verticalScrollbarSize: 8,
            horizontalScrollbarSize: 8,
          },
          padding: { top: 8, bottom: 8 },
        });
        editorRef.current = editor;

        disposeChange = editor.onDidChangeModelContent(() => {
          if (suppressChangeRef.current) return;
          onChangeRef.current?.(editor.getValue());
        });

        editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => {
          if (!readOnlyRef.current) {
            onSaveRef.current?.();
          }
        });

        if (typeof MutationObserver !== 'undefined') {
          themeObserver = new MutationObserver(() => applyTheme());
          themeObserver.observe(document.documentElement, {
            attributes: true,
            attributeFilter: ['class'],
          });
        }

        setStatus('ready');
      })
      .catch(() => {
        if (!cancelled) setStatus('fallback');
      });

    return () => {
      cancelled = true;
      themeObserver?.disconnect();
      disposeChange?.dispose();
      const ed = editorRef.current;
      editorRef.current = null;
      if (ed) {
        const model = ed.getModel();
        ed.dispose();
        model?.dispose();
      }
    };
  }, []);

  // Sync external value changes (e.g. file switch or cancel edit)
  useEffect(() => {
    initialValueRef.current = value;
    const ed = editorRef.current;
    if (!ed) return;
    if (ed.getValue() !== value) {
      suppressChangeRef.current = true;
      try {
        ed.setValue(value);
        ed.setScrollTop(0);
      } finally {
        suppressChangeRef.current = false;
      }
    }
  }, [value]);

  // Sync language changes
  useEffect(() => {
    initialLangRef.current = language;
    const monaco = monacoRef.current;
    const ed = editorRef.current;
    if (!monaco || !ed) return;
    const model = ed.getModel();
    if (model) {
      monaco.editor.setModelLanguage(model, language || 'plaintext');
    }
  }, [language]);

  // Sync readOnly & wordWrap changes
  useEffect(() => {
    const ed = editorRef.current;
    if (!ed) return;
    ed.updateOptions({
      readOnly,
      wordWrap,
      renderLineHighlight: readOnly ? 'none' : 'line',
    });
  }, [readOnly, wordWrap]);

  if (status === 'fallback') {
    return readOnly ? (
      <pre
        className={cn(
          'min-h-0 flex-1 overflow-auto bg-background p-3 font-mono text-[11.5px] leading-relaxed text-foreground whitespace-pre-wrap break-words',
          className,
        )}
      >
        {value}
      </pre>
    ) : (
      <textarea
        value={value}
        onChange={(e) => onChange?.(e.target.value)}
        onKeyDown={(e) => {
          if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
            e.preventDefault();
            onSave?.();
          }
        }}
        spellCheck={false}
        className={cn(
          'min-h-0 flex-1 resize-none bg-background p-3 font-mono text-[11.5px] leading-relaxed text-foreground outline-none',
          className,
        )}
      />
    );
  }

  return (
    <div className={cn('relative min-h-0 flex-1 overflow-hidden', className)}>
      <div ref={hostRef} className="h-full w-full" />
      {status === 'loading' && (
        <div className="absolute inset-0 flex items-center justify-center gap-2 bg-background/90 text-[11px] text-muted-foreground">
          <Loader2 className="size-3.5 animate-spin" />
          <span>Monaco…</span>
        </div>
      )}
    </div>
  );
}
