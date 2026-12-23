import type { Delivery } from './artifacts';
import { deliveryPath } from './artifacts';

export function assetPath(session: string, file: Delivery, assetId: string) {
  return deliveryPath(session, file.revision_id) + '/assets/' + encodeURIComponent(assetId);
}

export async function readVerified(url: string, item: { byte_length: number; sha256: string }, signal: AbortSignal) {
  const res = await fetch(url, { signal, credentials: 'same-origin', redirect: 'error', cache: 'no-store' });
  if (!res.ok || Number(res.headers.get('content-length')) !== item.byte_length) throw Error('asset-unavailable');
  const data = await res.arrayBuffer();
  const hash = await crypto.subtle.digest('SHA-256', data);
  if (data.byteLength !== item.byte_length || Array.from(new Uint8Array(hash), b =>
    b.toString(16).padStart(2, '0')).join('') !== item.sha256) throw Error('asset-mismatch');
  return data;
}

function dataUrl(type: string, buffer: ArrayBuffer) {
  const bytes = new Uint8Array(buffer);
  let raw = '';
  for (let i = 0; i < bytes.length; i += 8192) raw += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return 'data:' + type + ';base64,' + btoa(raw);
}

export async function closedDocument(session: string, file: Delivery, html: string, signal: AbortSignal) {
  if (!file.assets?.length) return html;
  const files = new Map<string, { type: string; value: string }>();
  for (const asset of file.assets) {
    const bytes = await readVerified(assetPath(session, file, asset.asset_id), asset, signal);
    const isCss = asset.media_type === 'text/css';
    if (!isCss && !['image/png', 'image/jpeg', 'image/svg+xml'].includes(asset.media_type)) throw Error('invalid-asset');
    files.set(asset.relative, { type: asset.media_type, value: isCss ? new TextDecoder().decode(bytes) : dataUrl(asset.media_type, bytes) });
  }
  let budget = 48 * 1024 * 1024;
  const resolve = (ref: string, base = '') => {
    const key = decodeURIComponent(new URL(ref, 'https://preview.invalid/' + base).pathname.slice(1));
    const file = files.get(key);
    if (!file || (budget -= file.value.length) < 0) throw Error('invalid-asset-reference');
    return { ...file, key };
  };
  const css = (text: string, base = '', depth = 0): string => {
    if (depth > 4) throw Error('resource-depth-limit');
    return text.replace(/@import\s+(?:url\(\s*)?["']?([^"'()\s;]+)["']?\s*\)?\s*([^;{}]*)?;|url\(\s*['"]?([^'"()\s]+)['"]?\s*\)/gi,
      (_, imported, media, image) => {
        if (image?.startsWith('#')) return _;
        const f = resolve(imported || image, base);
        if (imported && f.type === 'text/css') {
          const content = css(f.value, f.key, depth + 1);
          return media ? '@media ' + media + '{' + content + '}' : content;
        }
        if (!imported && f.type.startsWith('image/')) return 'url("' + f.value + '")';
        throw Error('resource-kind-mismatch');
      });
  };
  const doc = document.implementation.createHTMLDocument('');
  doc.documentElement.innerHTML = html;
  for (const el of doc.querySelectorAll('style')) el.textContent = css(el.textContent ?? '');
  for (const el of doc.querySelectorAll('[style]')) el.setAttribute('style', css(el.getAttribute('style')!));
  for (const el of doc.querySelectorAll('link[rel="stylesheet"][href]')) {
    const f = resolve(el.getAttribute('href')!);
    if (f.type !== 'text/css') throw Error('invalid-stylesheet');
    const style = doc.createElement('style');
    style.textContent = css(f.value, f.key).replace(/<\/style/gi, '');
    el.replaceWith(style);
  }
  for (const node of doc.querySelectorAll('img,source')) {
    const src = node.getAttribute('src');
    if (src) node.setAttribute('src', resolve(src).value);
    const set = node.getAttribute('srcset');
    if (set) node.setAttribute('srcset', set.split(',').map(pair => {
      const [url, descriptor] = pair.trim().split(/\s+/);
      return resolve(url).value + ' ' + (descriptor || '1x');
    }).join(', '));
  }
  return doc.documentElement.outerHTML;
}
