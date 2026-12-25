'use client';

import React, { useEffect, useState } from 'react';
import { safeAbort } from '@/lib/studioApi';
import katex from 'katex';
import { deliveryPath, type Delivery } from '@/lib/workspace/artifacts';
import { readVerified } from '@/lib/workspace/closedPreview';


export function MathText({ code, display = false }: { code: string; display?: boolean }) {
  if (code.length > 4096) return <code>{code}</code>;
  try {
    const html = katex.renderToString(code, { displayMode: display, strict: 'error', trust: false, maxExpand: 250, maxSize: 10 });
    return <span className="inline-block max-w-full overflow-x-auto align-middle" dangerouslySetInnerHTML={{ __html: html }} />;
  } catch { return <code>{code}</code>; }
}

let library: Promise<string> | undefined;

function normalizeMermaidSource(raw: string): string | null {
  if (raw.length > 12000) return null;
  if (!/^\s*(flowchart|graph|sequenceDiagram|stateDiagram-v2|classDiagram|pie|gantt|erDiagram)\b/.test(raw)) {
    return null;
  }
  // Convert only harmless `<br>` / `<br/>` line-break tokens into Mermaid-native `\n`
  // BEFORE running the strict HTML-tag / active-directive fail-closed check.
  const normalized = raw.replace(/<br\s*\/?>/gi, '\n');
  if (/%%|<|\b(click|href|link|callback|icon|image|classDef|style)\b|url\s*\(|:\/\//i.test(normalized)) {
    return null;
  }
  return normalized;
}

export function Diagram({ code }: { code: string }) {
  const [frame, setFrame] = useState({ code: '', html: '' });
  useEffect(() => {
    let live = true;
    const safeCode = normalizeMermaidSource(code);
    if (!safeCode) return;
    const isDark =
      typeof document !== 'undefined' && document.documentElement.classList.contains('dark');
    library ??= fetch('/diagram-library', { credentials: 'omit', redirect: 'error' }).then(async response => {
      const data = await response.text();
      if (!response.ok || !/^[A-Za-z0-9+/]+=*$/.test(data)) throw Error('diagram-library-unavailable');
      return data;
    }).catch(error => { library = undefined; throw error; });
    void library.then(data => {
      if (!live) return;
      const nonce = crypto.randomUUID();
      const bg = isDark ? '#111114' : '#ffffff';
      const fg = isDark ? '#e4e4e7' : '#18181b';
      const html = `<!doctype html><meta charset="utf-8">
        <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-${nonce}'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
        <style>
          html,body{margin:0;padding:12px;background:${bg};color:${fg};font-family:system-ui,-apple-system,sans-serif;box-sizing:border-box;width:100%;height:100%;overflow:auto}
          pre{margin:0;width:100%;min-height:100%;display:flex;align-items:center;justify-content:center;white-space:pre-wrap;font-size:12px}
          svg{width:100%!important;max-width:100%!important;max-height:100%;height:auto!important;display:block}
        </style>
        <pre></pre><script nonce="${nonce}" src="data:text/javascript;base64,${data}"></script>
        <script nonce="${nonce}">
          const output = document.querySelector("pre");
          const code = ${JSON.stringify(safeCode)};
          output.textContent = code;
          mermaid.initialize({startOnLoad:false,securityLevel:'strict',htmlLabels:false,theme:${JSON.stringify(isDark ? 'dark' : 'default')},maxEdges:240,
            flowchart:{useMaxWidth:true},sequence:{useMaxWidth:true},suppressErrorRendering:true,maxTextSize:12000});
          mermaid.render('diagram',code).then(result => {
            output.innerHTML = result.svg;
            const svg = output.querySelector('svg');
            if (svg) {
              svg.removeAttribute('height');
              svg.style.width = '100%';
              svg.style.maxWidth = '100%';
              svg.style.height = 'auto';
            }
          });
        </script>`;
      setFrame({ code, html });
    }).catch(() => {});
    return () => { live = false; };
  }, [code]);
  return frame.html && frame.code === code ? (
    <iframe
      title="Mermaid"
      sandbox="allow-scripts"
      referrerPolicy="no-referrer"
      className="my-2 h-80 w-full rounded-lg border border-border/70 bg-card"
      srcDoc={frame.html}
    />
  ) : (
    <pre className="overflow-auto rounded-lg border bg-muted/40 p-3 text-xs">{code}</pre>
  );
}

export function InlineImage({ session, file, alt }: { session: string; file: Delivery; alt: string }) {
  const [image, setImage] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    let url = '';
    readVerified(deliveryPath(session, file.revision_id, 'content'), file, controller.signal).then(data => {
      if (controller.signal.aborted) return;
      url = URL.createObjectURL(new Blob([data], { type: file.media_type }));
      setImage(url);
    }).catch(() => { if (!controller.signal.aborted) setImage(''); });
    return () => { safeAbort(controller); if (url) URL.revokeObjectURL(url); };
  }, [session, file.revision_id, file.media_type, file.sha256]);
  return image ? <img className="h-auto max-w-full object-contain" src={image} alt={alt} /> : <span>{alt}</span>;
}
