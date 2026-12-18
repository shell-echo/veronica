import type { ReactNode } from 'react';

export interface StudioBranding {
  productName: string;
  tagline: string;
  logoText: string;
  accentColor: string;
  accentMuted: string;
}

export interface StudioNavItem {
  id: string;
  href: string;
  label: string;
  description?: string;
  /** Optional permission key required in either tenant or platform permissions to highlight/show this tab. */
  permission?: string;
  /** Optional platform-only badge. */
  scope?: 'workspace' | 'tenant' | 'platform' | 'plugin';
}

export interface ToolResultContext {
  toolName: string;
  payload: unknown;
}

export interface ToolResultRenderer {
  id: string;
  /** Return true when `payload` matches the renderer's expected runtime shape. */
  validate: (payload: unknown) => boolean;
  render: (ctx: ToolResultContext) => ReactNode;
}

export interface StudioPlugin {
  id: string;
  name: string;
  description?: string;
  nav?: StudioNavItem[];
  toolResultRenderers?: Record<string, ToolResultRenderer>;
  themeTokens?: Record<string, string>;
}

export interface StudioConfig {
  branding: StudioBranding;
  navigation: StudioNavItem[];
  plugins: StudioPlugin[];
  toolResultRenderers: Record<string, ToolResultRenderer>;
  themeTokens: Record<string, string>;
  /** B08 module / tool names requiring explicit Human-in-the-Loop approval before execution. */
  hitlApprovalTools: string[];
}

export function defineStudioConfig(input: {
  branding: StudioBranding;
  navigation: StudioNavItem[];
  plugins?: StudioPlugin[];
  toolResultRenderers?: Record<string, ToolResultRenderer>;
  themeTokens?: Record<string, string>;
  hitlApprovalTools?: string[];
}): StudioConfig {
  const plugins = input.plugins ?? [];
  const mergedNav: StudioNavItem[] = [...input.navigation];
  const mergedRenderers: Record<string, ToolResultRenderer> = {
    ...(input.toolResultRenderers ?? {}),
  };
  const mergedTokens: Record<string, string> = {
    '--studio-accent': input.branding.accentColor,
    '--studio-accent-muted': input.branding.accentMuted,
    ...(input.themeTokens ?? {}),
  };

  for (const plugin of plugins) {
    if (!plugin.id || !/^[a-z0-9][a-z0-9._-]{0,63}$/.test(plugin.id)) {
      throw new Error(`studio-plugin-invalid-id:${plugin.id}`);
    }
    if (plugin.nav) {
      for (const item of plugin.nav) {
        if (!item.permission) {
          throw new Error(`studio-plugin-nav-requires-permission:${plugin.id}:${item.id}`);
        }
        mergedNav.push({ ...item, scope: item.scope ?? 'plugin' });
      }
    }
    if (plugin.toolResultRenderers) {
      Object.assign(mergedRenderers, plugin.toolResultRenderers);
    }
    if (plugin.themeTokens) {
      Object.assign(mergedTokens, plugin.themeTokens);
    }
  }

  return {
    branding: input.branding,
    navigation: mergedNav,
    plugins,
    toolResultRenderers: mergedRenderers,
    themeTokens: mergedTokens,
    hitlApprovalTools: input.hitlApprovalTools ?? [],
  };
}

export function resolveToolResultRenderer(
  config: StudioConfig,
  toolName: string,
  payload: unknown,
): ToolResultRenderer | null {
  const candidate = config.toolResultRenderers[toolName];
  if (!candidate) return null;
  try {
    return candidate.validate(payload) ? candidate : null;
  } catch {
    return null;
  }
}
