'use client';

import React from 'react';
import { AlertCircle, ShieldAlert } from 'lucide-react';
import studioConfig from '@/studio.config';
import {
  resolveLocalizedText,
  type ExtensionPageDefinition,
  type StudioLocale,
} from '@/plugins/registry';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { StudioShell } from '@/components/navigation/StudioShell';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';

function ExtensionPageBody({
  page,
  sessionInfo,
  locale,
}: {
  page: ExtensionPageDefinition;
  sessionInfo: unknown;
  locale: StudioLocale;
}) {
  return <>{page.render({ sessionInfo, locale })}</>;
}

class ExtensionPageErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): { hasError: boolean } {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto max-w-3xl p-6">
          <Alert variant="destructive">
            <AlertCircle className="size-4" />
            <AlertTitle>Extension Page Render Error</AlertTitle>
            <AlertDescription>
              The registered extension page threw an unexpected runtime error. Inspect your extension module under{' '}
              <code>apps/web/extensions/</code>.
            </AlertDescription>
          </Alert>
        </div>
      );
    }
    return this.props.children;
  }
}

export function ExtensionSlugClient({ slug }: { slug: string }) {
  const { locale } = useI18n();
  const page = studioConfig.extensionPages.find((p) => p.slug === slug) ?? null;

  return (
    <StudioShell>
      {({ sessionInfo }) => {
        if (!page) {
          return (
            <div className="mx-auto max-w-3xl p-8">
              <Alert variant="destructive">
                <AlertCircle className="size-4" />
                <AlertTitle>{locale === 'zh-CN' ? '未找到扩展页面' : 'Extension Page Not Found'}</AlertTitle>
                <AlertDescription className="font-mono text-xs">/ext/{slug || '--'}</AlertDescription>
              </Alert>
            </div>
          );
        }

        const allPerms = new Set([
          ...(sessionInfo.tenantPermissions ?? []),
          ...(sessionInfo.platformPermissions ?? []),
        ]);
        if (!allPerms.has(page.permission)) {
          return (
            <div className="mx-auto max-w-3xl p-8">
              <Alert variant="destructive">
                <ShieldAlert className="size-4" />
                <AlertTitle>{locale === 'zh-CN' ? '权限不足（默认拒绝）' : 'Access Denied (Fail-Closed)'}</AlertTitle>
                <AlertDescription className="font-mono text-xs">
                  required_permission={page.permission}
                </AlertDescription>
              </Alert>
            </div>
          );
        }

        return (
          <div className="w-full px-4 py-6 lg:px-8">
            <div className="mb-4 border-b pb-3">
              <h1 className="text-lg font-semibold leading-snug tracking-tight text-foreground">
                {resolveLocalizedText(page.title, locale)}
              </h1>
              {page.description && (
                <p className="mt-1 text-[13px] leading-relaxed text-muted-foreground">
                  {resolveLocalizedText(page.description, locale)}
                </p>
              )}
            </div>
            <ExtensionPageErrorBoundary key={page.slug}>
              <ExtensionPageBody page={page} sessionInfo={sessionInfo} locale={locale} />
            </ExtensionPageErrorBoundary>
          </div>
        );
      }}
    </StudioShell>
  );
}
