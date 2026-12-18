import type { Metadata } from 'next';
import React from 'react';
import studioConfig from '@/studio.config';
import './globals.css';

export const metadata: Metadata = {
  title: studioConfig.branding.productName,
  description: studioConfig.branding.tagline,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning style={studioConfig.themeTokens as React.CSSProperties}>
      <body className="min-h-screen bg-background text-foreground antialiased">{children}</body>
    </html>
  );
}
