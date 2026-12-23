/** Serve only on a dedicated, cookieless site. Terminate TLS at the isolated ingress. */
import { createServer } from 'node:http';
import { randomBytes } from 'node:crypto';

export function previewServer(studio: string) {
  const parent = new URL(studio);
  if (parent.origin !== studio || !['https:', 'http:'].includes(parent.protocol)) throw Error('invalid-studio-origin');
  return createServer((req, res) => {
    if (req.url !== '/frame' || req.method !== 'GET' || req.headers.cookie || req.headers.authorization) {
      res.writeHead(403).end();
      return;
    }
    const nonce = randomBytes(24).toString('base64');
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store',
      'Content-Security-Policy': "default-src 'none'; sandbox allow-scripts; script-src 'nonce-" + nonce +
        "'; img-src data:; style-src 'unsafe-inline'; connect-src 'none'; frame-src 'none'; object-src 'none'; " +
        "base-uri 'none'; form-action 'none'; worker-src 'none'; frame-ancestors " + parent.origin,
      'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff',
      'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=()',
    });
    // Only this application-owned script runs. Documents can use disclosure widgets and data-toggle.
    res.end(`<!doctype html><meta charset="utf-8"><body><main></main><script nonce="${nonce}">
    (() => {
      const channel = new MessageChannel();
      const root = document.querySelector('main');
      channel.port1.onmessage = event => {
        channel.port1.close();
        if (typeof event.data !== 'string' || event.data.length > 50331648) return;
        const doc = new DOMParser().parseFromString(event.data, 'text/html');
        for (const el of doc.querySelectorAll('script,iframe,frame,portal,object,embed,form,base,meta,link,template,animate,set,foreignObject')) el.remove();
        for (const el of doc.querySelectorAll('*')) for (const attr of Array.from(el.attributes)) {
          if (/^on|href$|^ping$|^action$|^formaction$|^srcdoc$/i.test(attr.name)) el.removeAttributeNode(attr);
        }
        root.replaceChildren(...doc.head.querySelectorAll('style'), ...doc.body.childNodes);
        root.addEventListener('click', event => {
          const button = event.target.closest('[data-toggle]');
          if (!button) return;
          const panel = document.getElementById(button.getAttribute('data-toggle'));
          if (panel && root.contains(panel)) {
            panel.hidden = !panel.hidden;
            button.setAttribute('aria-expanded', String(!panel.hidden));
          }
        });
      };
      parent.postMessage('preview-ready', ${JSON.stringify(parent.origin)}, [channel.port2]);
    })();
    </script>`);
  });
}

if (process.argv[1] && import.meta.url === new URL('file://' + process.argv[1]).href) {
  previewServer(process.env.STUDIO_ORIGIN ?? '').listen(Number(process.env.PORT || 3101), '127.0.0.1');
}
