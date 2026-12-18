export type ThemeMode = 'system' | 'light' | 'dark';
export type ResolvedTheme = 'light' | 'dark';

export const THEME_STORAGE_KEY = 'veronica_studio_theme';
export const THEME_ORDER: readonly ThemeMode[] = ['system', 'light', 'dark'];

export function normalizeThemeMode(input: string | null | undefined): ThemeMode {
  if (input === 'light' || input === 'dark' || input === 'system') return input;
  return 'system';
}

export function resolveThemeMode(mode: ThemeMode, systemPrefersDark: boolean): ResolvedTheme {
  if (mode === 'system') return systemPrefersDark ? 'dark' : 'light';
  return mode;
}

export function nextThemeMode(current: ThemeMode): ThemeMode {
  const idx = THEME_ORDER.indexOf(current);
  return THEME_ORDER[(idx + 1) % THEME_ORDER.length];
}
