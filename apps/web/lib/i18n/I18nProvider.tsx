import React, { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useState } from 'react';
import {
  LOCALE_STORAGE_KEY,
  SUPPORTED_LOCALES,
  normalizeLocale,
  translate,
  type Locale,
  type LocaleInfo,
  type MessageKey,
} from './index';

const useIsomorphicLayoutEffect = typeof window !== 'undefined' ? useLayoutEffect : useEffect;
const LOCALE_COOKIE_MAX_AGE = 60 * 60 * 24 * 365;

function readLocaleCookie(): string | null {
  if (typeof document === 'undefined' || !document.cookie) return null;
  try {
    for (const part of document.cookie.split(';')) {
      const idx = part.indexOf('=');
      if (idx === -1) continue;
      if (part.slice(0, idx).trim() === LOCALE_STORAGE_KEY) {
        return decodeURIComponent(part.slice(idx + 1).trim());
      }
    }
  } catch {
    // ignore malformed cookie values
  }
  return null;
}

function persistLocaleCookie(locale: Locale): void {
  if (typeof document === 'undefined') return;
  try {
    const secure = typeof window !== 'undefined' && window.location?.protocol === 'https:' ? '; Secure' : '';
    document.cookie = `${LOCALE_STORAGE_KEY}=${encodeURIComponent(locale)}; Path=/; Max-Age=${LOCALE_COOKIE_MAX_AGE}; SameSite=Lax${secure}`;
  } catch {
    // ignore cookie errors in restricted environments
  }
}

/**
 * Resolve initial client locale synchronously on first render (pure SPA: zero hydration mismatch,
 * eliminating cold-load EN -> zh-CN text flashes).
 */
export function resolveInitialClientLocale(defaultLocale: Locale = 'en'): Locale {
  if (typeof window === 'undefined') return defaultLocale;
  try {
    const saved = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    if (saved) {
      return normalizeLocale(saved, defaultLocale);
    }
  } catch {
    // storage unavailable; fall through
  }
  const fromCookie = readLocaleCookie();
  if (fromCookie) {
    return normalizeLocale(fromCookie, defaultLocale);
  }
  try {
    const browserLang = navigator.language || navigator.languages?.[0];
    if (browserLang) {
      return normalizeLocale(browserLang, defaultLocale);
    }
  } catch {
    // navigator unavailable
  }
  return defaultLocale;
}

const EMPTY_OVERRIDES: Readonly<Partial<Record<string, string>>> = Object.freeze({});

interface I18nContextValue {
  locale: Locale;
  setLocale: (next: Locale) => void;
  toggleLocale: () => void;
  t: (key: MessageKey, params?: Record<string, string | number>) => string;
  locales: readonly LocaleInfo[];
  /** Active locale's downstream UI/catalog copy overrides (read-only). */
  overrides: Readonly<Partial<Record<string, string>>>;
}

const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({
  children,
  defaultLocale = 'en',
  overrides,
}: {
  children: React.ReactNode;
  defaultLocale?: Locale;
  overrides?: Partial<Record<Locale, Partial<Record<string, string>>>>;
}) {
  const [locale, setLocaleState] = useState<Locale>(() => resolveInitialClientLocale(defaultLocale));

  useIsomorphicLayoutEffect(() => {
    try {
      document.documentElement.lang = locale;
      persistLocaleCookie(locale);
    } catch {
      // ignore restricted DOM environments
    }
  }, [locale]);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    try {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, next);
      document.documentElement.lang = next;
      persistLocaleCookie(next);
    } catch {
      // ignore
    }
  }, []);

  const toggleLocale = useCallback(() => {
    setLocale(locale === 'zh-CN' ? 'en' : 'zh-CN');
  }, [locale, setLocale]);

  const t = useCallback(
    (key: MessageKey, params?: Record<string, string | number>) => translate(locale, key, params, overrides),
    [locale, overrides],
  );

  const activeOverrides = useMemo<Readonly<Partial<Record<string, string>>>>(() => {
    const map = overrides?.[locale];
    return map ? Object.freeze({ ...map }) : EMPTY_OVERRIDES;
  }, [locale, overrides]);

  const value = useMemo<I18nContextValue>(
    () => ({ locale, setLocale, toggleLocale, t, locales: SUPPORTED_LOCALES, overrides: activeOverrides }),
    [locale, setLocale, toggleLocale, t, activeOverrides],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    return {
      locale: 'en',
      setLocale: () => {},
      toggleLocale: () => {},
      t: (key, params) => translate('en', key, params),
      locales: SUPPORTED_LOCALES,
      overrides: EMPTY_OVERRIDES,
    };
  }
  return ctx;
}
