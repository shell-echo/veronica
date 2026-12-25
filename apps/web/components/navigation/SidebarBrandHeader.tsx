'use client';

import React from 'react';
import Link from 'next/link';
import { Layers2, PanelsTopLeft } from 'lucide-react';
import studioConfig from '@/studio.config';
import { type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';

export interface SidebarBrandHeaderProps {
  scope: 'workspace' | 'admin';
  sessionInfo: SessionInfoResponse;
  trailing?: React.ReactNode;
  className?: string;
}

export function canAccessControlPlane(sessionInfo: SessionInfoResponse): boolean {
  if (!sessionInfo.rbacEnabled) return true;
  if ((sessionInfo.platformPermissions?.length ?? 0) > 0) return true;
  const tenantPerms = new Set(sessionInfo.tenantPermissions ?? []);
  return (
    tenantPerms.has('agent:grant:read') ||
    tenantPerms.has('agent:grant:write') ||
    tenantPerms.has('module:read') ||
    tenantPerms.has('module:manage') ||
    tenantPerms.has('application:read') ||
    tenantPerms.has('application:manage') ||
    tenantPerms.has('sandbox:provider:manage')
  );
}

/**
 * Shared shadcn/ui sidebar-08 brand anchor & segmented Workspace / Control Plane switcher.
 * The brand mark itself is intentionally non-navigable; authorized operators switch planes
 * via the symmetrical 2-option segmented control directly beneath it.
 */
export function SidebarBrandHeader({
  scope,
  sessionInfo,
  trailing,
  className,
}: SidebarBrandHeaderProps) {
  const { t } = useI18n();
  const showPlaneSwitcher = canAccessControlPlane(sessionInfo);
  const subtitle = showPlaneSwitcher
    ? (sessionInfo.session?.tenantId ?? t('shell.nav.workspace'))
    : scope === 'admin'
      ? t('shell.nav.admin')
      : t('shell.nav.workspace');

  const activePillClass =
    'bg-background text-foreground shadow-2xs dark:bg-sidebar-accent dark:text-sidebar-foreground';
  const inactivePillClass =
    'text-muted-foreground hover:text-sidebar-foreground';

  return (
    <div className={cn('space-y-2', className)}>
      <div className="flex items-center gap-1">
        <div className="flex min-w-0 flex-1 select-none items-center gap-2.5 rounded-lg px-2 py-1 text-left">
          {studioConfig.branding.logoImageUrl ? (
            /* eslint-disable-next-line @next/next/no-img-element */
            <img
              src={studioConfig.branding.logoImageUrl}
              alt={studioConfig.branding.productName}
              className="size-7 shrink-0 rounded-lg object-contain"
            />
          ) : (
            <div className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground shadow-2xs">
              {studioConfig.branding.logoText}
            </div>
          )}
          <div className="grid min-w-0 flex-1 text-left leading-tight">
            <span className="truncate text-sm font-semibold tracking-tight text-sidebar-foreground">
              {studioConfig.branding.productName}
            </span>
            <span className="truncate font-mono text-[11px] text-muted-foreground">{subtitle}</span>
          </div>
        </div>
        {trailing}
      </div>

      {showPlaneSwitcher && (
        <nav
          aria-label={t('shell.nav.workspace')}
          className="grid grid-cols-2 gap-0.5 rounded-lg border border-sidebar-border/80 bg-black/[0.04] p-0.5 dark:bg-black/30"
        >
          {scope === 'workspace' ? (
            <span
              aria-current="page"
              className={cn(
                'inline-flex h-7 items-center justify-center gap-1.5 rounded-md px-2 text-xs font-medium select-none',
                activePillClass,
              )}
            >
              <PanelsTopLeft className="size-3.5 shrink-0" />
              <span className="truncate">{t('shell.nav.workspace')}</span>
            </span>
          ) : (
            <Link
              href="/chat"
              className={cn(
                'inline-flex h-7 items-center justify-center gap-1.5 rounded-md px-2 text-xs font-medium transition-colors',
                inactivePillClass,
              )}
            >
              <PanelsTopLeft className="size-3.5 shrink-0" />
              <span className="truncate">{t('shell.nav.workspace')}</span>
            </Link>
          )}

          {scope === 'admin' ? (
            <span
              aria-current="page"
              className={cn(
                'inline-flex h-7 items-center justify-center gap-1.5 rounded-md px-2 text-xs font-medium select-none',
                activePillClass,
              )}
            >
              <Layers2 className="size-3.5 shrink-0" />
              <span className="truncate">{t('shell.nav.admin')}</span>
            </span>
          ) : (
            <Link
              href="/admin"
              className={cn(
                'inline-flex h-7 items-center justify-center gap-1.5 rounded-md px-2 text-xs font-medium transition-colors',
                inactivePillClass,
              )}
            >
              <Layers2 className="size-3.5 shrink-0" />
              <span className="truncate">{t('shell.nav.admin')}</span>
            </Link>
          )}
        </nav>
      )}
    </div>
  );
}
