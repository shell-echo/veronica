import React from 'react';
import { Building2, Layers2, PanelsTopLeft } from 'lucide-react';
import {
  canAccessPlatformConsole,
  canAccessTenantConsole,
  useShellConfig,
} from '@/lib/shellConfig';
import { prefetchSpaPlane } from '@/lib/prefetchSpaPlane';
import { handleSpaPlaneAnchorClick } from '@/lib/spaPlaneHost';
import { type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';

export interface SidebarBrandHeaderProps {
  scope: 'workspace' | 'tenant' | 'admin';
  sessionInfo: SessionInfoResponse;
  trailing?: React.ReactNode;
  className?: string;
}

/**
 * Backward-compatible alias indicating whether the current principal can enter
 * any governance surface beyond the end-user Workspace.
 */
export function canAccessControlPlane(sessionInfo: SessionInfoResponse): boolean {
  return canAccessTenantConsole(sessionInfo);
}

/**
 * Shared shadcn/ui sidebar-08 brand anchor & role-aware 3-plane segmented switcher
 * (`Workspace` / `Tenant Console` / `Platform Ops`).
 * Cross-plane links use standard document anchors (`<a>`) so switching between the
 * Studio SPA (`/`), Tenant Console SPA (`/tenant`), and Platform Control Plane SPA
 * (`/admin` or split-origin `controlPlaneUrl`) loads the target bundle cleanly.
 */
export function SidebarBrandHeader({
  scope,
  sessionInfo,
  trailing,
  className,
}: SidebarBrandHeaderProps) {
  const { t } = useI18n();
  const { branding, workspaceUrl, tenantConsoleUrl, controlPlaneUrl, platformApiEnabled } =
    useShellConfig();

  const canTenant = canAccessTenantConsole(sessionInfo);
  const canPlatform = canAccessPlatformConsole(sessionInfo, platformApiEnabled);

  const showTenantPill = canTenant || scope === 'tenant' || scope === 'admin';
  const showPlatformPill = canPlatform || scope === 'admin';

  const pills: Array<{
    id: 'workspace' | 'tenant' | 'admin';
    href: string;
    label: string;
    fullLabel: string;
    Icon: React.ComponentType<{ className?: string }>;
    active: boolean;
  }> = [
    {
      id: 'workspace',
      href: workspaceUrl,
      label: t('shell.nav.workspace'),
      fullLabel: t('shell.nav.workspace'),
      Icon: PanelsTopLeft,
      active: scope === 'workspace',
    },
  ];

  const isThreePlane = showTenantPill && showPlatformPill;

  if (showTenantPill) {
    pills.push({
      id: 'tenant',
      href: tenantConsoleUrl,
      label: isThreePlane ? t('shell.nav.tenantShort') : t('shell.nav.tenant'),
      fullLabel: t('shell.nav.tenant'),
      Icon: Building2,
      active: scope === 'tenant',
    });
  }

  if (showPlatformPill) {
    pills.push({
      id: 'admin',
      href: controlPlaneUrl,
      label: isThreePlane ? t('shell.nav.platformShort') : t('shell.nav.platform'),
      fullLabel: t('shell.nav.admin'),
      Icon: Layers2,
      active: scope === 'admin',
    });
  }

  const showPlaneSwitcher = pills.length > 1;
  const subtitle = showPlaneSwitcher
    ? (sessionInfo.session?.tenantId ?? t('shell.nav.workspace'))
    : scope === 'admin'
      ? t('shell.nav.admin')
      : scope === 'tenant'
        ? t('shell.nav.tenant')
        : t('shell.nav.workspace');

  const activePillClass =
    'bg-background text-foreground shadow-2xs dark:bg-sidebar-accent dark:text-sidebar-foreground';
  const inactivePillClass = 'text-muted-foreground hover:text-sidebar-foreground';

  return (
    <div className={cn('space-y-2', className)}>
      <div className="flex items-center gap-1">
        <div className="flex min-w-0 flex-1 select-none items-center gap-2.5 rounded-lg px-2 py-1 text-left">
          {branding.logoImageUrl ? (
            <img
              src={branding.logoImageUrl}
              alt={branding.productName}
              className="size-7 shrink-0 rounded-lg object-contain"
            />
          ) : (
            <div className="flex size-7 shrink-0 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground shadow-2xs">
              {branding.logoText}
            </div>
          )}
          <div className="grid min-w-0 flex-1 text-left leading-tight">
            <span className="truncate text-sm font-semibold tracking-tight text-sidebar-foreground">
              {branding.productName}
            </span>
            <span className="truncate font-mono text-[11px] text-muted-foreground">{subtitle}</span>
          </div>
        </div>
        {trailing}
      </div>

      {showPlaneSwitcher && (
        <nav
          aria-label={t('shell.nav.workspace')}
          className={cn(
            'grid gap-0.5 rounded-lg border border-sidebar-border/80 bg-black/[0.04] p-0.5 dark:bg-black/30',
            pills.length === 3 ? 'grid-cols-3' : 'grid-cols-2',
          )}
        >
          {pills.map(({ id, href, label, fullLabel, Icon, active }) => {
            const compact = pills.length === 3;
            const pillClass = cn(
              'inline-flex h-7 min-w-0 items-center justify-center rounded-md font-medium',
              compact ? 'px-1 text-[11px]' : 'gap-1.5 px-2 text-xs',
              active ? cn('select-none', activePillClass) : cn('transition-colors', inactivePillClass),
            );
            if (active) {
              return (
                <span key={id} aria-current="page" title={fullLabel} className={pillClass}>
                  {!compact && <Icon className="size-3.5 shrink-0" />}
                  <span className="truncate">{label}</span>
                </span>
              );
            }
            return (
              <a
                key={id}
                href={href}
                title={fullLabel}
                className={pillClass}
                onClick={(e) => handleSpaPlaneAnchorClick(e, href)}
                onPointerEnter={() => void prefetchSpaPlane(href)}
                onFocus={() => void prefetchSpaPlane(href)}
              >
                {!compact && <Icon className="size-3.5 shrink-0" />}
                <span className="truncate">{label}</span>
              </a>
            );
          })}
        </nav>
      )}
    </div>
  );
}
