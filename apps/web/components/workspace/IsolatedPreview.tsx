'use client';

import React, { useEffect, useRef, useState } from 'react';
import { buildSandboxedPreviewDoc } from '@/lib/workspace/filePreview';

function dedicatedSite() {
  try {
    const site = new URL(process.env.NEXT_PUBLIC_ISOLATED_PREVIEW_ORIGIN || '');
    if (!['https:'].includes(site.protocol) || site.username || site.password ||
        site.hostname === window.location.hostname || site.search || site.hash || site.pathname !== '/') return '';
    return site.origin;
  } catch { return ''; }
}

export function IsolatedPreview({ html, title, permitted }: { html: string; title: string; permitted: boolean }) {
  const ref = useRef<HTMLIFrameElement>(null);
  const [src, setSrc] = useState('');
  const [ready, setReady] = useState(false);
  const safe = React.useMemo(() => buildSandboxedPreviewDoc(html), [html]);
  useEffect(() => {
    const site = permitted && dedicatedSite();
    if (!site || !('credentialless' in HTMLIFrameElement.prototype)) return;
    function receive(event: MessageEvent) {
      if (event.source !== ref.current?.contentWindow || event.origin !== 'null' ||
          event.data !== 'preview-ready' || !event.ports[0]) return;
      event.ports[0].postMessage(safe);
      event.ports[0].close();
      window.removeEventListener('message', receive);
      setReady(true);
    }
    window.addEventListener('message', receive);
    setSrc(site + '/frame');
    return () => window.removeEventListener('message', receive);
  }, [safe, permitted]);
  return <>
    {(!ready || !permitted) && <iframe title={title} sandbox="" referrerPolicy="no-referrer"
      srcDoc={safe} className="min-h-0 w-full flex-1 bg-white" />}
    {src && permitted && <iframe ref={ref} title={title} sandbox="allow-scripts" referrerPolicy="no-referrer"
      {...{ credentialless: '' }} src={src} className={ready ? 'min-h-0 w-full flex-1 bg-white' : 'hidden'} />}
  </>;
}
