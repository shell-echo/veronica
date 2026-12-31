import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import '@/styles/globals.css';
import { TenantConsoleApp } from './App';

const rootEl = document.getElementById('root');
if (!rootEl) {
  throw new Error('veronica-tenant-console-root-missing');
}

const pathname = window.location.pathname;
const basename = pathname === '/tenant' || pathname.startsWith('/tenant/') ? '/tenant' : '/';

createRoot(rootEl).render(
  <React.StrictMode>
    <BrowserRouter basename={basename}>
      <TenantConsoleApp />
    </BrowserRouter>
  </React.StrictMode>,
);
