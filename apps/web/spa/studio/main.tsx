import React from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { BrowserRouter } from 'react-router';
import 'katex/dist/katex.min.css';
import '@/styles/globals.css';
import { registerSpaPlane } from '@/lib/spaPlaneHost';
import { StudioApp } from './App';

let activeRoot: Root | null = null;

registerSpaPlane('studio', {
  title: 'Veronica Studio',
  mount(container) {
    if (activeRoot) {
      activeRoot.unmount();
      activeRoot = null;
    }
    activeRoot = createRoot(container);
    activeRoot.render(
      <React.StrictMode>
        <BrowserRouter>
          <StudioApp />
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
