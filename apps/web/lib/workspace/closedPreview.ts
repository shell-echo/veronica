import type { Delivery } from './artifacts.ts';
import { deliveryPath } from './artifacts.ts';

/** Hard resource & expansion budgets protecting browser memory from CSS/data-URL bombs. */
export const MAX_CLOSED_PREVIEW_ASSETS = 64;
export const MAX_CLOSED_PREVIEW_RAW_BYTES = 16 * 1024 * 1024; // 16 MiB total raw asset bytes
export const MAX_CLOSED_PREVIEW_EXPANDED_CHARS = 48 * 1024 * 1024; // 48 MiB expanded HTML/CSS budget
export const MAX_CLOSED_PREVIEW_IMPORT_DEPTH = 4;

export function assetPath(session: string, file: Delivery, assetId: string) {
  return deliveryPath(session, file.revision_id) + '/assets/' + encodeURIComponent(assetId);
}

export async function readVerified(url: string, item: { byte_length: number; sha256: string }, signal: AbortSignal) {
  if (signal.aborted) throw Error('asset-aborted');
  const res = await fetch(url, { credentials: 'same-origin', redirect: 'error', cache: 'no-store' });
  if (signal.aborted) throw Error('asset-aborted');
  if (!res.ok || Number(res.headers.get('content-length')) !== item.byte_length) throw Error('asset-unavailable');
  const data = await res.arrayBuffer();
  if (signal.aborted) throw Error('asset-aborted');
  const hash = await crypto.subtle.digest('SHA-256', data);
  if (
    data.byteLength !== item.byte_length ||
    Array.from(new Uint8Array(hash), (b) => b.toString(16).padStart(2, '0')).join('') !== item.sha256
  ) {
    throw Error('asset-mismatch');
  }
  return data;
}

function dataUrl(type: string, buffer: ArrayBuffer) {
  const bytes = new Uint8Array(buffer);
  let raw = '';
  for (let i = 0; i < bytes.length; i += 8192) raw += String.fromCharCode(...bytes.subarray(i, i + 8192));
  return 'data:' + type + ';base64,' + btoa(raw);
}

export async function closedDocument(
  session: string,
  file: Delivery,
  html: string,
  signal: AbortSignal,
  budgets?: {
    maxAssets?: number;
    maxRawBytes?: number;
    maxExpandedChars?: number;
  },
) {
  if (!file.assets?.length) return html;

  const maxAssets = budgets?.maxAssets ?? MAX_CLOSED_PREVIEW_ASSETS;
  const maxRawBytes = budgets?.maxRawBytes ?? MAX_CLOSED_PREVIEW_RAW_BYTES;
  const maxExpandedChars = budgets?.maxExpandedChars ?? MAX_CLOSED_PREVIEW_EXPANDED_CHARS;

  if (file.assets.length > maxAssets) {
    throw Error('closed-preview-asset-count-exceeded');
  }

  let totalRawBytes = 0;
  for (const asset of file.assets) {
    if (!Number.isFinite(asset.byte_length) || asset.byte_length < 0) {
      throw Error('invalid-asset-length');
    }
    totalRawBytes += asset.byte_length;
    if (totalRawBytes > maxRawBytes) {
      throw Error('closed-preview-raw-byte-budget-exceeded');
    }
  }

  const files = new Map<string, { type: string; value: string }>();
  for (const asset of file.assets) {
    const bytes = await readVerified(assetPath(session, file, asset.asset_id), asset, signal);
    const isCss = asset.media_type === 'text/css';
    if (!isCss && !['image/png', 'image/jpeg', 'image/webp', 'image/svg+xml'].includes(asset.media_type)) {
      throw Error('invalid-asset');
    }
    files.set(asset.relative, {
      type: asset.media_type,
      value: isCss ? new TextDecoder().decode(bytes) : dataUrl(asset.media_type, bytes),
    });
  }

  let expandedBudget = maxExpandedChars - html.length;
  if (expandedBudget < 0) {
    throw Error('closed-preview-expansion-budget-exceeded');
  }

  const resolve = (ref: string, base = '') => {
    const key = decodeURIComponent(new URL(ref, 'https://preview.invalid/' + base).pathname.slice(1));
    const entry = files.get(key);
    if (!entry) throw Error('invalid-asset-reference');
    expandedBudget -= entry.value.length;
    if (expandedBudget < 0) throw Error('closed-preview-expansion-budget-exceeded');
    return { ...entry, key };
  };

  const css = (text: string, base = '', depth = 0, stack = new Set<string>()): string => {
    if (depth > MAX_CLOSED_PREVIEW_IMPORT_DEPTH) throw Error('resource-depth-limit');
    return text.replace(
      /@import\s+(?:url\(\s*)?["']?([^"'()\s;]+)["']?\s*\)?\s*([^;{}]*)?;|url\(\s*['"]?([^'"()\s]+)['"]?\s*\)/gi,
      (_, imported, media, image) => {
        if (image?.startsWith('#')) return _;
        const f = resolve(imported || image, base);
        if (imported && f.type === 'text/css') {
          if (stack.has(f.key)) throw Error('resource-import-cycle');
          const nextStack = new Set(stack);
          nextStack.add(f.key);
          const content = css(f.value, f.key, depth + 1, nextStack);
          return media ? '@media ' + media + '{' + content + '}' : content;
        }
        if (!imported && f.type.startsWith('image/')) return 'url("' + f.value + '")';
        throw Error('resource-kind-mismatch');
      },
    );
  };

  const doc = document.implementation.createHTMLDocument('');
  doc.documentElement.innerHTML = html;
  for (const el of doc.querySelectorAll('style')) el.textContent = css(el.textContent ?? '');
  for (const el of doc.querySelectorAll('[style]')) el.setAttribute('style', css(el.getAttribute('style')!));
  for (const el of doc.querySelectorAll('link[rel="stylesheet"][href]')) {
    const f = resolve(el.getAttribute('href')!);
    if (f.type !== 'text/css') throw Error('invalid-stylesheet');
    const style = doc.createElement('style');
    style.textContent = css(f.value, f.key, 1, new Set([f.key])).replace(/<\/style/gi, '');
    el.replaceWith(style);
  }
  for (const node of doc.querySelectorAll('img,source')) {
    const src = node.getAttribute('src');
    if (src) node.setAttribute('src', resolve(src).value);
    const set = node.getAttribute('srcset');
    if (set) {
      node.setAttribute(
        'srcset',
        set
          .split(',')
          .map((pair) => {
            const [url, descriptor] = pair.trim().split(/\s+/);
            return resolve(url).value + ' ' + (descriptor || '1x');
          })
          .join(', '),
      );
    }
  }
  const output = doc.documentElement.outerHTML;
  if (output.length > maxExpandedChars) {
    throw Error('closed-preview-expansion-budget-exceeded');
  }
  return output;
}
