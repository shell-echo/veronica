import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import '@/styles/globals.css';
import { ControlPlaneApp } from './App';

const rootEl = document.getElementById('root');
if (!rootEl) {
  throw new Error('veronica-control-plane-root-missing');
}

const pathname = window.location.pathname;
const basename = pathname === '/admin' || pathname.startsWith('/admin/') ? '/admin' : '/';

createRoot(rootEl).render(
  <React.StrictMode>
    <BrowserRouter basename={basename}>
      <ControlPlaneApp />
    </BrowserRouter>
  </React.StrictMode>,
);
