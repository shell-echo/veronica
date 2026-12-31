import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import {
  DEFAULT_CLIENT_RUNTIME_CONFIG,
  fetchRuntimeConfig,
  getCachedRuntimeConfig,
  type ClientRuntimeConfig,
} from '@/lib/runtimeConfigClient';
import type { CatalogLocalizedText } from '@/lib/i18n/catalogLabels';
import type { SessionInfoResponse } from '@/lib/studioApi';

export type SpaAppId = 'studio' | 'tenant-console' | 'control-plane';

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
  localizedLabel?: CatalogLocalizedText;
  permission?: string;
  /** Render a full document anchor (`<a>`) instead of an intra-SPA `<Link>` when crossing SPA boundaries. */
  external?: boolean;
}

export interface ShellConfigValue {
  branding: ShellBrandingConfig;
  navigation: readonly ShellNavEntry[];
  currentApp: SpaAppId;
  workspaceUrl: string;
  tenantConsoleUrl: string;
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

export const TENANT_CONSOLE_BRANDING: ShellBrandingConfig = {
  productName: 'Veronica Tenant',
  tagline: 'Tenant Agent Grants, Modules, Capabilities, Sandboxes, Preview & Developer API Reference',
  logoText: 'V',
  logoImageUrl: resolveSpaBaseAssetUrl('logo.png'),
};

export const CONTROL_PLANE_BRANDING: ShellBrandingConfig = {
  productName: 'Veronica Control Plane',
  tagline: 'Enterprise Multi-Tenant Governance, RBAC, Model Routing & Audit Control Plane',
  logoText: 'V',
  logoImageUrl: resolveSpaBaseAssetUrl('logo.png'),
};

/**
 * Determine whether the signed-in principal should see the Tenant Console (`/tenant`).
 * Regular workspace end users (e.g. agent operators without management/audit roles) return `false`.
 */
export function canAccessTenantConsole(sessionInfo: SessionInfoResponse): boolean {
  if (!sessionInfo.rbacEnabled) return true;
  if ((sessionInfo.platformPermissions?.length ?? 0) > 0) return true;
  const tenantPerms = new Set(sessionInfo.tenantPermissions ?? []);
  return (
    tenantPerms.has('agent:grant:write') ||
    tenantPerms.has('module:read') ||
    tenantPerms.has('module:manage') ||
    tenantPerms.has('module:audit') ||
    tenantPerms.has('capability:manage') ||
    tenantPerms.has('application:manage') ||
    tenantPerms.has('sandbox:provider:manage')
  );
}

/**
 * Determine whether the signed-in principal should see the Platform Operations Control Plane (`/admin`).
 * Requires BOTH live platform permissions AND an active platform API gate (`platformApiEnabled !== false`).
 */
export function canAccessPlatformConsole(
  sessionInfo: SessionInfoResponse,
  platformApiEnabled = true,
): boolean {
  if (!platformApiEnabled) return false;
  return (sessionInfo.platformPermissions?.length ?? 0) > 0;
}

const DEFAULT_SHELL_CONFIG: ShellConfigValue = {
  branding: DEFAULT_SHELL_BRANDING,
  navigation: [
    { id: 'workspace', href: '/workspace', label: 'Workspace' },
    { id: 'tenant', href: '/tenant', label: 'Tenant Console', external: true },
    { id: 'admin', href: '/admin', label: 'Control Plane', external: true },
  ],
  currentApp: 'studio',
  workspaceUrl: '/chat',
  tenantConsoleUrl: '/tenant',
  controlPlaneUrl: '/admin',
  platformApiEnabled: true,
  runtimeConfig: DEFAULT_CLIENT_RUNTIME_CONFIG,
};

const ShellConfigContext = createContext<ShellConfigValue>(DEFAULT_SHELL_CONFIG);

export function ShellConfigProvider({
  branding = DEFAULT_SHELL_BRANDING,
  navigation = DEFAULT_SHELL_CONFIG.navigation,
  currentApp = 'studio',
  workspaceUrl = '/chat',
  tenantConsoleUrlOverride,
  controlPlaneUrlOverride,
  children,
}: {
  branding?: ShellBrandingConfig;
  navigation?: readonly ShellNavEntry[];
  currentApp?: SpaAppId;
  workspaceUrl?: string;
  tenantConsoleUrlOverride?: string;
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
    const resolvedTenantConsoleUrl = tenantConsoleUrlOverride || '/tenant';
    const resolvedControlPlaneUrl = controlPlaneUrlOverride || runtimeConfig.controlPlaneUrl || '/admin';
    return {
      branding,
      navigation,
      currentApp,
      workspaceUrl,
      tenantConsoleUrl: resolvedTenantConsoleUrl,
      controlPlaneUrl: resolvedControlPlaneUrl,
      platformApiEnabled: runtimeConfig.platformApiEnabled,
      runtimeConfig,
    };
  }, [
    branding,
    navigation,
    currentApp,
    workspaceUrl,
    tenantConsoleUrlOverride,
    controlPlaneUrlOverride,
    runtimeConfig,
  ]);

  return <ShellConfigContext.Provider value={value}>{children}</ShellConfigContext.Provider>;
}

export function useShellConfig(): ShellConfigValue {
  return useContext(ShellConfigContext);
}

/**
 * Determine whether an href crosses out of the current SPA into another origin or SPA mount.
 */
export function isCrossSpaHref(href: string, currentApp: SpaAppId = 'studio'): boolean {
  if (/^https?:\/\//i.test(href)) return true;
  if (currentApp === 'studio') {
    return (
      href === '/admin' ||
      href.startsWith('/admin/') ||
      href === '/tenant' ||
      href.startsWith('/tenant/') ||
      href.startsWith('/share/') ||
      href.startsWith('/p/')
    );
  }
  if (currentApp === 'tenant-console') {
    return !(href === '/tenant' || href.startsWith('/tenant/'));
  }
  // Control Plane owns `/admin` and `/admin/*`; everything else crosses SPA boundaries
  return !(href === '/admin' || href.startsWith('/admin/'));
}
