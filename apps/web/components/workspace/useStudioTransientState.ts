import { useCallback, useEffect, useRef, useState } from 'react';
import {
  AsyncExportGenerationController,
  type AsyncExportTaskHandle,
} from '../../lib/workspace/asyncExportGuard.ts';

export type { AsyncExportTaskHandle };

/**
 * Transient feedback state (e.g. copy confirmation badge) that automatically clears
 * after a timeout, on document scope change, and on unmount.
 */
export function useScopedTransientFeedback<T extends string>(scopeKey: string) {
  const [active, setActive] = useState<T | null>(null);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const scopeRef = useRef(scopeKey);
  scopeRef.current = scopeKey;

  const clear = useCallback(() => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    setActive(null);
  }, []);

  useEffect(() => {
    clear();
  }, [scopeKey, clear]);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
    };
  }, []);

  const flash = useCallback((value: T, durationMs = 2200) => {
    if (timerRef.current !== null) {
      clearTimeout(timerRef.current);
    }
    setActive(value);
    timerRef.current = setTimeout(() => {
      setActive(null);
      timerRef.current = null;
    }, durationMs);
  }, []);

  return {
    active,
    flash,
    clear,
    isScopeCurrent: useCallback((capturedScope: string) => scopeRef.current === capturedScope, []),
  };
}

/**
 * Document-scoped state value (such as visual theme override) that resets cleanly
 * whenever `scopeKey` transitions to a different document lineage or session.
 */
export function useScopedResetState<T>(scopeKey: string, initialValue: T) {
  const [value, setValue] = useState<T>(initialValue);
  const prevScopeRef = useRef(scopeKey);
  const initialRef = useRef(initialValue);
  initialRef.current = initialValue;

  useEffect(() => {
    if (prevScopeRef.current !== scopeKey) {
      prevScopeRef.current = scopeKey;
      setValue(initialRef.current);
    }
  }, [scopeKey]);

  return [value, setValue] as const;
}

/**
 * React binding over `AsyncExportGenerationController` (`CAP-05`).
 *
 * Bind `exportFingerprint` to `scopeKey`, `sessionId`, `documentId`, `revision`, `theme`,
 * and `canExportCommitted` so any change or unmount immediately aborts in-flight exports
 * (including A -> B -> A toggles) and prevents stale completions or `finally` races.
 */
export function useAsyncExportGuard(exportFingerprint: string) {
  const [busy, setBusy] = useState(false);
  const controllerRef = useRef<AsyncExportGenerationController | null>(null);

  if (controllerRef.current === null) {
    controllerRef.current = new AsyncExportGenerationController(exportFingerprint, setBusy);
  }

  const fingerprintRef = useRef(exportFingerprint);
  fingerprintRef.current = exportFingerprint;

  useEffect(() => {
    controllerRef.current?.updateFingerprint(exportFingerprint);
  }, [exportFingerprint]);

  useEffect(() => {
    const ctrl = controllerRef.current;
    ctrl?.mount(fingerprintRef.current);
    return () => {
      ctrl?.dispose();
    };
  }, []);

  const begin = useCallback((): AsyncExportTaskHandle => {
    return controllerRef.current!.begin();
  }, []);

  const finish = useCallback((generation: number) => {
    controllerRef.current?.finish(generation);
  }, []);

  const cancel = useCallback(() => {
    controllerRef.current?.cancel();
  }, []);

  return {
    busy,
    begin,
    finish,
    cancel,
  };
}
