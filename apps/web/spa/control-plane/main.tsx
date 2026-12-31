import React from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import '@/styles/globals.css';
import { registerSpaPlane } from '@/lib/spaPlaneHost';
import { ControlPlaneApp } from './App';

let activeRoot: Root | null = null;

registerSpaPlane('control-plane', {
  title: 'Veronica Control Plane',
  mount(container) {
    if (activeRoot) {
      activeRoot.unmount();
      activeRoot = null;
    }
    const pathname = window.location.pathname;
    const basename = pathname === '/admin' || pathname.startsWith('/admin/') ? '/admin' : '/';
    activeRoot = createRoot(container);
    activeRoot.render(
      <React.StrictMode>
        <BrowserRouter basename={basename}>
          <ControlPlaneApp />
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
