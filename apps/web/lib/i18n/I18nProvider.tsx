'use client';

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import {
  LOCALE_STORAGE_KEY,
  SUPPORTED_LOCALES,
  normalizeLocale,
  translate,
  type Locale,
  type LocaleInfo,
  type MessageCatalog,
  type MessageKey,
} from './index';

interface I18nContextValue {
  locale: Locale;
  setLocale: (next: Locale) => void;
  toggleLocale: () => void;
  t: (key: MessageKey, params?: Record<string, string | number>) => string;
  locales: readonly LocaleInfo[];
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
  const [locale, setLocaleState] = useState<Locale>(defaultLocale);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(LOCALE_STORAGE_KEY);
      if (saved) {
        const resolved = normalizeLocale(saved, defaultLocale);
        setLocaleState(resolved);
        document.documentElement.lang = resolved;
        return;
      }
      const browserLang = navigator.language || navigator.languages?.[0];
      const detected = normalizeLocale(browserLang, defaultLocale);
      setLocaleState(detected);
      document.documentElement.lang = detected;
    } catch {
      // storage unavailable; keep defaultLocale
    }
  }, [defaultLocale]);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    try {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, next);
      document.documentElement.lang = next;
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

  const value = useMemo<I18nContextValue>(
    () => ({ locale, setLocale, toggleLocale, t, locales: SUPPORTED_LOCALES }),
    [locale, setLocale, toggleLocale, t],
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
    };
  }
  return ctx;
}
