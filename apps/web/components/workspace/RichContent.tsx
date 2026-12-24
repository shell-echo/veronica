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

export function Diagram({ code }: { code: string }) {
  const [frame, setFrame] = useState({ code: '', html: '' });
  useEffect(() => {
    let live = true;
    if (code.length > 12000 || !/^\s*(flowchart|graph|sequenceDiagram|stateDiagram-v2|classDiagram|pie|gantt|erDiagram)\b/.test(code)
        || /%%|<|\b(click|href|link|callback|icon|image|classDef|style)\b|url\s*\(|:\/\//i.test(code)) return;
    library ??= fetch('/diagram-library', { credentials: 'omit', redirect: 'error' }).then(async response => {
      const data = await response.text();
      if (!response.ok || !/^[A-Za-z0-9+/]+=*$/.test(data)) throw Error('diagram-library-unavailable');
      return data;
    }).catch(error => { library = undefined; throw error; });
    void library.then(data => {
      if (!live) return;
      const nonce = crypto.randomUUID();
      const html = `<!doctype html><meta charset="utf-8">
        <meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-${nonce}'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
        <pre></pre><script nonce="${nonce}" src="data:text/javascript;base64,${data}"></script>
        <script nonce="${nonce}">
          const output = document.querySelector("pre");
          const code = ${JSON.stringify(code)};
          output.textContent = code;
          mermaid.initialize({startOnLoad:false,securityLevel:'strict',htmlLabels:false,maxEdges:240,
            suppressErrorRendering:true,maxTextSize:12000});
          mermaid.render('diagram',code).then(result => {output.innerHTML=result.svg});
        </script>`;
      setFrame({ code, html });
    }).catch(() => {});
    return () => { live = false; };
  }, [code]);
  return frame.html && frame.code === code ? <iframe title="Mermaid" sandbox="allow-scripts" referrerPolicy="no-referrer"
    className="my-2 h-80 w-full rounded border bg-white" srcDoc={frame.html} />
    : <pre className="overflow-auto text-xs">{code}</pre>;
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
