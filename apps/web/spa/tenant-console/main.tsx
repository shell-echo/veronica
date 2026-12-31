import React from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import '@/styles/globals.css';
import { registerSpaPlane } from '@/lib/spaPlaneHost';
import { TenantConsoleApp } from './App';

let activeRoot: Root | null = null;

registerSpaPlane('tenant-console', {
  title: 'Veronica Tenant Console',
  mount(container) {
    if (activeRoot) {
      activeRoot.unmount();
      activeRoot = null;
    }
    const pathname = window.location.pathname;
    const basename = pathname === '/tenant' || pathname.startsWith('/tenant/') ? '/tenant' : '/';
    activeRoot = createRoot(container);
    activeRoot.render(
      <React.StrictMode>
        <BrowserRouter basename={basename}>
          <TenantConsoleApp />
        </BrowserRouter>
      </React.StrictMode>,
    );
  },
  unmount() {
    if (activeRoot) {
      activeRoot.unmount();
      activeRoot = null;
    }
  },
});
