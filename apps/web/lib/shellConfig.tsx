import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import {
  DEFAULT_CLIENT_RUNTIME_CONFIG,
  fetchRuntimeConfig,
  getCachedRuntimeConfig,
  type ClientRuntimeConfig,
} from '@/lib/runtimeConfigClient';

export interface ShellBrandingConfig {
  productName: string;
  tagline: string;
  logoText: string;
  logoImageUrl?: string;
}

export interface ShellNavEntry {
  id: string;
  href: string;
  label: string;
  localizedLabel?: string | { en: string; 'zh-CN': string };
  permission?: string;
  /** Render a full document anchor (`<a>`) instead of an intra-SPA `<Link>` when crossing SPA boundaries. */
  external?: boolean;
}

export interface ShellConfigValue {
  branding: ShellBrandingConfig;
  navigation: readonly ShellNavEntry[];
  workspaceUrl: string;
  controlPlaneUrl: string;
  platformApiEnabled: boolean;
  runtimeConfig: ClientRuntimeConfig;
}

function resolveSpaBaseAssetUrl(filename: string): string {
  const rawBase =
    typeof import.meta.env !== 'undefined' && typeof import.meta.env.BASE_URL === 'string'
      ? import.meta.env.BASE_URL
      : '/';
  const normalizedBase = rawBase.endsWith('/') ? rawBase : `${rawBase}/`;
  return `${normalizedBase}${filename.replace(/^\/+/, '')}`;
}

export const DEFAULT_SHELL_BRANDING: ShellBrandingConfig = {
  productName: 'Veronica Studio',
  tagline: 'Governed Multi-Tenant Agent Workspace & Enterprise Control Plane',
  logoText: 'V',
  logoImageUrl: resolveSpaBaseAssetUrl('logo.png'),
};

export const CONTROL_PLANE_BRANDING: ShellBrandingConfig = {
  productName: 'Veronica Control Plane',
  tagline: 'Enterprise Multi-Tenant Governance, RBAC, Model Routing & Audit Control Plane',
  logoText: 'V',
  logoImageUrl: resolveSpaBaseAssetUrl('logo.png'),
};

const DEFAULT_SHELL_CONFIG: ShellConfigValue = {
  branding: DEFAULT_SHELL_BRANDING,
  navigation: [
    { id: 'workspace', href: '/workspace', label: 'Workspace' },
    { id: 'admin', href: '/admin', label: 'Control Plane', external: true },
  ],
  workspaceUrl: '/chat',
  controlPlaneUrl: '/admin',
  platformApiEnabled: true,
  runtimeConfig: DEFAULT_CLIENT_RUNTIME_CONFIG,
};

const ShellConfigContext = createContext<ShellConfigValue>(DEFAULT_SHELL_CONFIG);

export function ShellConfigProvider({
  branding = DEFAULT_SHELL_BRANDING,
  navigation = DEFAULT_SHELL_CONFIG.navigation,
  workspaceUrl = '/chat',
  controlPlaneUrlOverride,
  children,
}: {
  branding?: ShellBrandingConfig;
  navigation?: readonly ShellNavEntry[];
  workspaceUrl?: string;
  controlPlaneUrlOverride?: string;
  children: React.ReactNode;
}) {
  const [runtimeConfig, setRuntimeConfig] = useState<ClientRuntimeConfig>(() =>
    getCachedRuntimeConfig(),
  );

  useEffect(() => {
    let active = true;
    void fetchRuntimeConfig().then((cfg) => {
      if (active) setRuntimeConfig(cfg);
    });
    return () => {
      active = false;
    };
  }, []);

  const value = useMemo<ShellConfigValue>(() => {
    const resolvedControlPlaneUrl = controlPlaneUrlOverride || runtimeConfig.controlPlaneUrl || '/admin';
    return {
      branding,
      navigation,
      workspaceUrl,
      controlPlaneUrl: resolvedControlPlaneUrl,
      platformApiEnabled: runtimeConfig.platformApiEnabled,
      runtimeConfig,
    };
  }, [branding, navigation, workspaceUrl, controlPlaneUrlOverride, runtimeConfig]);

  return <ShellConfigContext.Provider value={value}>{children}</ShellConfigContext.Provider>;
}

export function useShellConfig(): ShellConfigValue {
  return useContext(ShellConfigContext);
}

/**
 * Determine whether an href crosses out of the current SPA into another origin or SPA mount.
 */
export function isCrossSpaHref(href: string, currentApp: 'studio' | 'control-plane' = 'studio'): boolean {
  if (/^https?:\/\//i.test(href)) return true;
  if (currentApp === 'studio') {
    return (
      href === '/admin' ||
      href.startsWith('/admin/') ||
      href.startsWith('/share/') ||
      href.startsWith('/p/')
    );
  }
  // Control Plane owns `/admin` and `/admin/*`; everything else navigates to the Studio SPA
  return !(href === '/admin' || href.startsWith('/admin/'));
}
