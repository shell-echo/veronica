import type { Metadata, Viewport } from 'next';
import React from 'react';
import studioConfig from '@/studio.config';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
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
 * Prevents initial light/dark flash and workspace splitter width jump on load
 * by synchronizing saved preferences before React hydration.
 */
const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('veronica_studio_theme')||'system';var d=t==='dark'||(t==='system'&&window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.classList.toggle('dark',d);document.documentElement.style.colorScheme=d?'dark':'light';var lw=localStorage.getItem('veronica_ws_layout_css');if(lw){var p=JSON.parse(lw);if(p&&typeof p.left==='number'&&p.left>=210&&p.left<=420&&p.left!==264){document.documentElement.style.setProperty('--ws-left-w',Math.round(p.left)+'px');}if(p&&typeof p.right==='number'&&p.right>=340&&p.right<=2400&&p.right!==468){document.documentElement.style.setProperty('--ws-right-w',Math.round(p.right)+'px');}}}catch(e){}})();`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning style={studioConfig.themeTokens as React.CSSProperties}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-screen bg-background text-foreground antialiased">
        <ThemeProvider>
          <TooltipProvider delayDuration={250}>
            <I18nProvider overrides={studioConfig.i18nOverrides}>
              {children}
              <Toaster />
            </I18nProvider>
          </TooltipProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
