'use client';

import React from 'react';
import {
  ChevronsUpDown,
  ChevronDown,
  Languages,
  LogOut,
  Monitor,
  Moon,
  RefreshCw,
  Sun,
} from 'lucide-react';
import { type SessionInfoResponse } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { useTheme } from '@/lib/theme/ThemeProvider';
import { cn } from '@/lib/utils';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';

export interface UserAccountMenuProps {
  sessionInfo: SessionInfoResponse;
  /** `sidebar`: shadcn sidebar-08 NavUser footer button (bottom-left). `header`: compact top-bar trigger. */
  variant?: 'sidebar' | 'header';
  onRefreshSession?: () => Promise<void> | void;
  onLogout?: () => Promise<void> | void;
  className?: string;
}

export function UserAccountMenu({
  sessionInfo,
  variant = 'sidebar',
  onRefreshSession,
  onLogout,
  className,
}: UserAccountMenuProps) {
  const { locale, toggleLocale, t } = useI18n();
  const { theme, cycleTheme } = useTheme();

  if (!sessionInfo.authenticated || !sessionInfo.session) return null;

  const { principalId, tenantId } = sessionInfo.session;
  const initials = principalId.slice(0, 2).toUpperCase();
  const roleSummary =
    (sessionInfo.platformRoles?.length ?? 0) > 0
      ? `${tenantId} · ${sessionInfo.platformRoles?.join(', ')}`
      : tenantId;

  const ThemeIcon = theme === 'dark' ? Moon : theme === 'light' ? Sun : Monitor;
  const themeShortLabel =
    theme === 'dark'
      ? t('shell.theme.dark')
      : theme === 'light'
        ? t('shell.theme.light')
        : t('shell.theme.system');

  const isSidebar = variant === 'sidebar';

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        {isSidebar ? (
          <button
            type="button"
            className={cn(
              'flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground',
              className,
            )}
          >
            <Avatar className="size-7 shrink-0 rounded-lg">
              <AvatarFallback className="rounded-lg bg-primary/12 text-[11px] font-semibold text-foreground">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div className="grid min-w-0 flex-1 leading-tight">
              <span className="truncate text-[13px] font-medium text-foreground">{principalId}</span>
              <span className="truncate font-mono text-[11px] text-muted-foreground">{tenantId}</span>
            </div>
            <ChevronsUpDown className="ml-auto size-3.5 shrink-0 text-muted-foreground" />
          </button>
        ) : (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            className={cn('h-8 gap-2 rounded-full pr-2.5 pl-1.5 text-xs font-medium', className)}
          >
            <Avatar className="size-6">
              <AvatarFallback className="bg-primary/12 text-[11px] font-semibold text-foreground">
                {initials}
              </AvatarFallback>
            </Avatar>
            <span className="hidden max-w-[140px] truncate sm:inline">{principalId}</span>
            <ChevronDown className="size-3 opacity-60" />
          </Button>
        )}
      </DropdownMenuTrigger>
      <DropdownMenuContent
        side={isSidebar ? 'top' : 'bottom'}
        align={isSidebar ? 'start' : 'end'}
        sideOffset={6}
        className="w-56"
      >
        <DropdownMenuLabel className="p-2 font-normal">
          <div className="flex items-center gap-2.5">
            <Avatar className="size-7 shrink-0 rounded-lg">
              <AvatarFallback className="rounded-lg bg-primary/12 text-[11px] font-semibold text-foreground">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div className="grid min-w-0 flex-1 leading-tight">
              <span className="truncate text-[13px] font-semibold text-foreground">{principalId}</span>
              <span className="truncate font-mono text-[11px] text-muted-foreground">{roleSummary}</span>
            </div>
          </div>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={toggleLocale}>
          <Languages className="size-3.5" />
          <span className="flex-1">{locale === 'zh-CN' ? '语言' : 'Language'}</span>
          <span className="text-xs text-muted-foreground">{locale === 'zh-CN' ? '中文' : 'English'}</span>
        </DropdownMenuItem>
        <DropdownMenuItem onClick={cycleTheme}>
          <ThemeIcon className="size-3.5" />
          <span className="flex-1">{locale === 'zh-CN' ? '外观主题' : 'Theme'}</span>
          <span className="text-xs text-muted-foreground">{themeShortLabel}</span>
        </DropdownMenuItem>
        {onRefreshSession && (
          <DropdownMenuItem onClick={() => void onRefreshSession()}>
            <RefreshCw className="size-3.5" />
            <span>{locale === 'zh-CN' ? '刷新会话与权限' : 'Refresh session'}</span>
          </DropdownMenuItem>
        )}
        {onLogout && (
          <>
            <DropdownMenuSeparator />
            <DropdownMenuItem variant="destructive" onClick={() => void onLogout()}>
              <LogOut className="size-3.5" />
              <span>{t('shell.signOut')}</span>
            </DropdownMenuItem>
          </>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
