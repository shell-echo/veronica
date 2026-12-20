import { enMessages, type MessageCatalog, type MessageKey } from './en.ts';
import { zhCnMessages } from './zh-CN.ts';

export type Locale = 'en' | 'zh-CN';

export interface LocaleInfo {
  code: Locale;
  shortLabel: string;
  nativeLabel: string;
}

export const SUPPORTED_LOCALES: readonly LocaleInfo[] = [
  { code: 'zh-CN', shortLabel: '中文', nativeLabel: '简体中文' },
  { code: 'en', shortLabel: 'EN', nativeLabel: 'English' },
] as const;

export const LOCALE_STORAGE_KEY = 'veronica_studio_locale';

export const MESSAGE_CATALOGS: Record<Locale, MessageCatalog> = {
  en: enMessages,
  'zh-CN': zhCnMessages,
};

export function normalizeLocale(input: string | null | undefined, fallback: Locale = 'en'): Locale {
  if (!input) return fallback;
  const lower = input.trim().toLowerCase().replaceAll('_', '-');
  if (lower === 'zh' || lower.startsWith('zh-')) return 'zh-CN';
  if (lower === 'en' || lower.startsWith('en-')) return 'en';
  return fallback;
}

export function translate(
  locale: Locale,
  key: MessageKey,
  params?: Record<string, string | number>,
  overrides?: Partial<Record<Locale, Partial<Record<string, string>>>>,
): string {
  const custom = overrides?.[locale]?.[key];
  let template = custom ?? MESSAGE_CATALOGS[locale]?.[key] ?? enMessages[key] ?? key;
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      template = template.replaceAll(`{${k}}`, String(v));
    }
  }
  return template;
}

export type { MessageCatalog, MessageKey };
