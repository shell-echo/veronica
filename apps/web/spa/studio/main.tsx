import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import 'katex/dist/katex.min.css';
import '@/styles/globals.css';
import { StudioApp } from './App';

const rootEl = document.getElementById('root');
if (!rootEl) {
  throw new Error('veronica-studio-root-missing');
}

createRoot(rootEl).render(
  <React.StrictMode>
    <BrowserRouter>
      <StudioApp />
    </BrowserRouter>
  </React.StrictMode>,
);
