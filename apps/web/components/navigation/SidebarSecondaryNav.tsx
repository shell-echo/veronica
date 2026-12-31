import React from 'react';
import { Link } from 'react-router';
import {
  BookOpen,
  Layers2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import {
  canAccessPlatformConsole,
  canAccessTenantConsole,
  isCrossSpaHref,
  useShellConfig,
  type SpaAppId,
} from '@/lib/shellConfig';
import { prefetchSpaPlane } from '@/lib/prefetchSpaPlane';
import { handleSpaPlaneAnchorClick } from '@/lib/spaPlaneHost';
import { type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { resolveCatalogLocalizedText } from '@/lib/i18n/catalogLabels';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar';

export interface SidebarSecondaryNavProps {
  scope: 'workspace' | 'tenant' | 'admin';
  sessionInfo: SessionInfoResponse;
  className?: string;
}

/**
 * Shared shadcn/ui sidebar-08 secondary navigation group pinned above SidebarFooter.
 * Hosts authorized custom extension links (respecting tenant/platform role gates)
 * and the compact runtime/governance status popover.
 */
export function SidebarSecondaryNav({
  scope,
  sessionInfo,
  className,
}: SidebarSecondaryNavProps) {
  const { t, locale } = useI18n();
  const { navigation, platformApiEnabled, tenantConsoleUrl } = useShellConfig();
  const showWorkspaceDevDocs = scope === 'workspace' && canAccessTenantConsole(sessionInfo);
  const devDocsHref = `${tenantConsoleUrl.replace(/\/$/, '')}/api-docs?view=guide`;

  const allPerms = new Set([
    ...(sessionInfo.tenantPermissions ?? []),
    ...(sessionInfo.platformPermissions ?? []),
  ]);

  const customNavItems = navigation.filter((item) => {
    if (
      item.id === 'workspace' ||
      item.id === 'capabilities' ||
      item.id === 'tenant' ||
      item.id === 'admin'
    ) {
      return false;
    }
    if (item.href === '/tenant' || item.href.startsWith('/tenant/')) {
      if (!canAccessTenantConsole(sessionInfo)) return false;
    }
    if (item.href === '/admin' || item.href.startsWith('/admin/')) {
      if (!canAccessPlatformConsole(sessionInfo, platformApiEnabled)) return false;
    }
    if (item.permission && !allPerms.has(item.permission)) return false;
    return true;
  });

  const maturity = (sessionInfo.health?.maturity as Record<string, unknown> | undefined) ?? {};
  const healthOk = sessionInfo.health?.status === 'ok';
  const readyOk = sessionInfo.ready?.status === 'ready';
  const productionApproved = maturity.production_approved === true;
  const formalContractPassed = maturity.formal_contract_gate_passed === true;
  const formalStatusRaw = String(maturity.r36_49_formal_status ?? 'not_executed');
  const currentApp: SpaAppId =
    scope === 'admin' ? 'control-plane' : scope === 'tenant' ? 'tenant-console' : 'studio';

  return (
    <div className={cn('px-1 pt-2', className)}>
      <SidebarMenu>
        {customNavItems.map((item) => {
          const rawLabel = item.localizedLabel ?? item.label;
          const labelText = resolveCatalogLocalizedText(rawLabel, locale) || item.label;
          const useAnchor = item.external || isCrossSpaHref(item.href, currentApp);
          return (
            <SidebarMenuItem key={item.id}>
              <SidebarMenuButton asChild size="sm" className="text-muted-foreground hover:text-sidebar-foreground">
                {useAnchor ? (
                  <a
                    href={item.href}
                    onClick={(e) => handleSpaPlaneAnchorClick(e, item.href)}
                    onPointerEnter={() => void prefetchSpaPlane(item.href)}
                    onFocus={() => void prefetchSpaPlane(item.href)}
                  >
                    <Layers2 className="size-3.5" />
                    <span>{labelText}</span>
                  </a>
                ) : (
                  <Link to={item.href}>
                    <Layers2 className="size-3.5" />
                    <span>{labelText}</span>
                  </Link>
                )}
              </SidebarMenuButton>
            </SidebarMenuItem>
          );
        })}

        {showWorkspaceDevDocs && (
          <SidebarMenuItem>
            <SidebarMenuButton asChild size="sm" className="text-muted-foreground hover:text-sidebar-foreground">
              <a
                href={devDocsHref}
                data-testid="workspace-sidebar-dev-docs"
                onClick={(e) => handleSpaPlaneAnchorClick(e, devDocsHref)}
                onPointerEnter={() => prefetchSpaPlane(devDocsHref)}
                onFocus={() => prefetchSpaPlane(devDocsHref)}
              >
                <BookOpen className="size-3.5 shrink-0" aria-hidden="true" />
                <span className="truncate">{t('tenant.tab.apiDocs')}</span>
              </a>
            </SidebarMenuButton>
          </SidebarMenuItem>
        )}

        <SidebarMenuItem>
          <Popover>
            <PopoverTrigger asChild>
              <SidebarMenuButton
                size="sm"
                className="text-muted-foreground hover:text-sidebar-foreground"
                title={t('shell.envBadgeHint')}
              >
                <span
                  className={cn(
                    'size-2 shrink-0 rounded-full',
                    !healthOk ? 'bg-destructive' : readyOk ? 'bg-emerald-500' : 'bg-amber-500',
                  )}
                />
                <span className="truncate">
                  {productionApproved ? t('shell.envProdBadge') : t('shell.envPreviewBadge')}
                </span>
              </SidebarMenuButton>
            </PopoverTrigger>
            <PopoverContent side="right" align="end" sideOffset={8} className="w-80 p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 font-semibold text-foreground">
                  {productionApproved ? (
                    <ShieldCheck className="size-3.5 text-emerald-500" />
                  ) : (
                    <ShieldAlert className="size-3.5 text-amber-500" />
                  )}
                  <span>{t('shell.envPopoverTitle')}</span>
                </div>
                <div className="flex items-center gap-1">
                  <Badge variant={healthOk ? 'success' : 'destructive'} className="h-5 gap-1 px-1.5 font-mono text-[10px]">
                    {healthOk ? t('shell.health.ok') : t('shell.health.offline')}
                  </Badge>
                  <Badge variant={readyOk ? 'secondary' : 'warning'} className="h-5 px-1.5 font-mono text-[10px]">
                    {readyOk ? t('shell.ready.ok') : t('shell.ready.degraded')}
                  </Badge>
                </div>
              </div>
              <p className="mt-1.5 text-[11px] leading-relaxed text-muted-foreground">
                {productionApproved ? t('shell.envPopoverDescProd') : t('shell.envPopoverDescPreview')}
              </p>
              <div className="mt-2.5 space-y-1.5 rounded-lg border bg-muted/40 p-2.5 text-[11px]">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-muted-foreground">{t('shell.gateProduction')}</span>
                  <span
                    className={cn(
                      'font-medium',
                      productionApproved ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400',
                    )}
                  >
                    {productionApproved ? t('shell.gatePassed') : t('shell.gateNotApproved')}
                  </span>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-muted-foreground">{t('shell.gateContract')}</span>
                  <span className="font-medium text-foreground">
                    {formalContractPassed ? t('shell.gatePassed') : t('shell.gatePending')}
                  </span>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <span className="text-muted-foreground">{t('shell.gateFormalVerify')}</span>
                  <span className="font-medium text-foreground">
                    {formalStatusRaw === 'not_executed' ? t('shell.gateNotExecuted') : formalStatusRaw}
                  </span>
                </div>
              </div>
              <div className="mt-2 border-t pt-2 font-mono text-[10px] text-muted-foreground">
                {t('shell.zeroCdnHint')}
              </div>
            </PopoverContent>
          </Popover>
        </SidebarMenuItem>
      </SidebarMenu>
    </div>
  );
}
