'use client';

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  THEME_STORAGE_KEY,
  nextThemeMode,
  normalizeThemeMode,
  resolveThemeMode,
  type ResolvedTheme,
  type ThemeMode,
} from './mode';

export { THEME_STORAGE_KEY, nextThemeMode, normalizeThemeMode, resolveThemeMode, type ResolvedTheme, type ThemeMode };

interface ThemeContextValue {
  theme: ThemeMode;
  resolvedTheme: ResolvedTheme;
  setTheme: (next: ThemeMode) => void;
  cycleTheme: () => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

function resolveSystemTheme(): ResolvedTheme {
  if (typeof window === 'undefined' || !window.matchMedia) return 'light';
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function applyThemeToDom(resolved: ResolvedTheme): void {
  if (typeof document === 'undefined') return;
  document.documentElement.classList.toggle('dark', resolved === 'dark');
  document.documentElement.style.colorScheme = resolved;
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<ThemeMode>('system');
  const [resolvedTheme, setResolvedTheme] = useState<ResolvedTheme>('light');

  const syncResolved = useCallback((mode: ThemeMode) => {
    const resolved = resolveThemeMode(mode, resolveSystemTheme() === 'dark');
    setResolvedTheme(resolved);
    applyThemeToDom(resolved);
  }, []);

  useEffect(() => {
    let initial: ThemeMode = 'system';
    try {
      initial = normalizeThemeMode(window.localStorage.getItem(THEME_STORAGE_KEY));
    } catch {
      initial = 'system';
    }
    setThemeState(initial);
    syncResolved(initial);

    if (typeof window === 'undefined' || !window.matchMedia) return;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const onSystemChange = () => {
      let currentMode: ThemeMode = 'system';
      try {
        currentMode = normalizeThemeMode(window.localStorage.getItem(THEME_STORAGE_KEY));
      } catch {
        currentMode = 'system';
      }
      if (currentMode === 'system') {
        syncResolved('system');
      }
    };
    mq.addEventListener('change', onSystemChange);
    return () => mq.removeEventListener('change', onSystemChange);
  }, [syncResolved]);

  const setTheme = useCallback(
    (next: ThemeMode) => {
      setThemeState(next);
      try {
        window.localStorage.setItem(THEME_STORAGE_KEY, next);
      } catch {
        // ignore storage restrictions
      }
      syncResolved(next);
    },
    [syncResolved],
  );

  const cycleTheme = useCallback(() => {
    setTheme(nextThemeMode(theme));
  }, [theme, setTheme]);

  const value = useMemo<ThemeContextValue>(
    () => ({ theme, resolvedTheme, setTheme, cycleTheme }),
    [theme, resolvedTheme, setTheme, cycleTheme],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    return {
      theme: 'system',
      resolvedTheme: 'light',
      setTheme: () => {},
      cycleTheme: () => {},
    };
  }
  return ctx;
}
