'use client';

import React from 'react';
import Link from 'next/link';
import {
  Layers2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import studioConfig from '@/studio.config';
import { resolveLocalizedText } from '@/plugins/registry';
import { type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar';

export interface SidebarSecondaryNavProps {
  scope: 'workspace' | 'admin';
  sessionInfo: SessionInfoResponse;
  className?: string;
}

/**
 * Shared shadcn/ui sidebar-08 secondary navigation group pinned above SidebarFooter.
 * Hosts authorized custom extension links and the compact runtime/governance status popover.
 */
export function SidebarSecondaryNav({
  sessionInfo,
  className,
}: SidebarSecondaryNavProps) {
  const { t, locale } = useI18n();

  const allPerms = new Set([
    ...(sessionInfo.tenantPermissions ?? []),
    ...(sessionInfo.platformPermissions ?? []),
  ]);

  const customNavItems = studioConfig.navigation.filter((item) => {
    if (item.id === 'workspace' || item.id === 'capabilities' || item.id === 'admin') return false;
    if (item.permission && !allPerms.has(item.permission)) return false;
    return true;
  });

  const maturity = (sessionInfo.health?.maturity as Record<string, unknown> | undefined) ?? {};
  const healthOk = sessionInfo.health?.status === 'ok';
  const readyOk = sessionInfo.ready?.status === 'ready';
  const productionApproved = maturity.production_approved === true;
  const formalContractPassed = maturity.formal_contract_gate_passed === true;
  const formalStatusRaw = String(maturity.r36_49_formal_status ?? 'not_executed');

  return (
    <div className={cn('px-1 pt-2', className)}>
      <SidebarMenu>
        {customNavItems.map((item) => (
          <SidebarMenuItem key={item.id}>
            <SidebarMenuButton asChild size="sm" className="text-muted-foreground hover:text-sidebar-foreground">
              <Link href={item.href}>
                <Layers2 className="size-3.5" />
                <span>{resolveLocalizedText(item.localizedLabel ?? item.label, locale)}</span>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        ))}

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
