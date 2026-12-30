import type { Metadata, Viewport } from 'next';
import { cookies, headers } from 'next/headers';
import React from 'react';
import studioConfig from '@/studio.config';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
import { LOCALE_STORAGE_KEY, normalizeLocale, type Locale } from '@/lib/i18n';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import { TooltipProvider } from '@/components/ui/tooltip';
import { Toaster } from '@/components/ui/toaster';
import 'katex/dist/katex.min.css';
import './globals.css';

export const metadata: Metadata = {
  title: studioConfig.branding.productName,
  description: studioConfig.branding.tagline,
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
};

/**
 * Prevents initial light/dark flash, locale cookie lag, and workspace splitter width jump
 * on load by synchronizing saved preferences before React hydration.
 */
const THEME_INIT_SCRIPT = `(function(){try{var dEl=document.documentElement;var t=localStorage.getItem('veronica_studio_theme')||'system';var d=t==='dark'||(t==='system'&&window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches);dEl.classList.toggle('dark',d);dEl.style.colorScheme=d?'dark':'light';var savedLoc=localStorage.getItem('veronica_studio_locale');if(savedLoc){var l=savedLoc.trim().toLowerCase().replace(/_/g,'-');var norm=l==='zh'||l.indexOf('zh-')===0?'zh-CN':(l==='en'||l.indexOf('en-')===0?'en':null);if(norm){dEl.lang=norm;var targetCookie='veronica_studio_locale='+encodeURIComponent(norm);if(document.cookie.indexOf(targetCookie)===-1){document.cookie=targetCookie+'; Path=/; Max-Age=31536000; SameSite=Lax'+(location.protocol==='https:'?'; Secure':'');}}}var p=null;var lw=localStorage.getItem('veronica_ws_layout_css');if(lw){p=JSON.parse(lw);}var vw=window.innerWidth||0;if(p&&typeof p.left==='number'&&p.left>=210&&p.left<=420){dEl.style.setProperty('--ws-left-w',Math.round(p.left)+'px');}else if(vw>=1024){dEl.style.setProperty('--ws-left-w',Math.round(Math.max(236,Math.min(312,vw*0.145)))+'px');}if(p&&typeof p.right==='number'&&p.right>=340&&p.right<=2400){dEl.style.setProperty('--ws-right-w',Math.round(p.right)+'px');}else if(vw>=1024){var rr=vw>=2200?0.44:vw>=1600?0.42:vw>=1360?0.39:0.375;dEl.style.setProperty('--ws-right-w',Math.round(Math.max(380,Math.min(1520,vw*rr)))+'px');}}catch(e){}})();`;

function resolveLocaleFromAcceptLanguage(header: string | null | undefined, fallback: Locale = 'en'): Locale {
  if (!header) return fallback;
  const weighted = header
    .split(',')
    .map((part, idx) => {
      const [rawTag, ...params] = part.split(';');
      const tag = rawTag?.trim().toLowerCase().replaceAll('_', '-') ?? '';
      const qParam = params.find((p) => p.trim().toLowerCase().startsWith('q='));
      const qParsed = qParam ? Number.parseFloat(qParam.trim().slice(2)) : 1;
      const q = Number.isFinite(qParsed) ? qParsed : 0;
      return { tag, q, idx };
    })
    .filter((entry) => entry.tag && entry.q > 0)
    .sort((a, b) => b.q - a.q || a.idx - b.idx);
  for (const { tag } of weighted) {
    if (tag === 'zh' || tag.startsWith('zh-')) return 'zh-CN';
    if (tag === 'en' || tag.startsWith('en-')) return 'en';
  }
  return fallback;
}

async function resolveInitialLocale(): Promise<Locale> {
  const cookieStore = await cookies();
  const cookieLocale = cookieStore.get(LOCALE_STORAGE_KEY)?.value;
  if (cookieLocale) {
    return normalizeLocale(cookieLocale, 'en');
  }
  const headerStore = await headers();
  return resolveLocaleFromAcceptLanguage(headerStore.get('accept-language'), 'en');
}

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const initialLocale = await resolveInitialLocale();
  return (
    <html lang={initialLocale} suppressHydrationWarning style={studioConfig.themeTokens as React.CSSProperties}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-screen bg-background text-foreground antialiased">
        <ThemeProvider>
          <TooltipProvider delayDuration={250}>
            <I18nProvider defaultLocale={initialLocale} overrides={studioConfig.i18nOverrides}>
              {children}
              <Toaster />
            </I18nProvider>
          </TooltipProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
