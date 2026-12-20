import type { Metadata } from 'next';
import React from 'react';
import studioConfig from '@/studio.config';
import { I18nProvider } from '@/lib/i18n/I18nProvider';
import { ThemeProvider } from '@/lib/theme/ThemeProvider';
import './globals.css';

export const metadata: Metadata = {
  title: studioConfig.branding.productName,
  description: studioConfig.branding.tagline,
};

/**
 * Prevents initial light/dark flash on load by synchronizing the saved preference
 * (defaulting to OS `prefers-color-scheme`) before React hydration.
 */
const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('veronica_studio_theme')||'system';var d=t==='dark'||(t==='system'&&window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.classList.toggle('dark',d);document.documentElement.style.colorScheme=d?'dark':'light';}catch(e){}})();`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning style={studioConfig.themeTokens as React.CSSProperties}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-screen bg-background text-foreground antialiased">
        <ThemeProvider>
          <I18nProvider overrides={studioConfig.i18nOverrides}>{children}</I18nProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
