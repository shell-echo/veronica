/**
 * Shared Boundary-2 site-normalization and cross-site verification utilities.
 *
 * Uses WHATWG `URL` parsing (for IDNA/Punycode and IPv6 literal canonicalization)
 * together with a maintained multi-label Public Suffix List (PSL) table so both
 * `apps/web/scripts/preview-server.ts` and `IsolatedPreview.tsx` make identical,
 * fail-closed cross-site decisions.
 */

const MULTI_LABEL_PUBLIC_SUFFIXES: ReadonlySet<string> = new Set([
  // United Kingdom
  'ac.uk', 'co.uk', 'gov.uk', 'ltd.uk', 'me.uk', 'net.uk', 'nhs.uk', 'org.uk', 'plc.uk', 'police.uk', 'sch.uk',
  // China
  'ac.cn', 'com.cn', 'edu.cn', 'gov.cn', 'mil.cn', 'net.cn', 'org.cn',
  // Hong Kong & Taiwan & Macau
  'com.hk', 'edu.hk', 'gov.hk', 'idv.hk', 'net.hk', 'org.hk',
  'club.tw', 'com.tw', 'ebiz.tw', 'edu.tw', 'game.tw', 'gov.tw', 'idv.tw', 'mil.tw', 'net.tw', 'org.tw',
  'com.mo', 'edu.mo', 'gov.mo', 'net.mo', 'org.mo',
  // Japan
  'ac.jp', 'ad.jp', 'co.jp', 'ed.jp', 'go.jp', 'gr.jp', 'lg.jp', 'ne.jp', 'or.jp',
  // South Korea
  'ac.kr', 'co.kr', 'es.kr', 'go.kr', 'hs.kr', 'kg.kr', 'mil.kr', 'ms.kr', 'ne.kr', 'or.kr', 'pe.kr', 're.kr', 'sc.kr',
  // Australia & New Zealand
  'asn.au', 'com.au', 'edu.au', 'gov.au', 'id.au', 'net.au', 'org.au',
  'ac.nz', 'co.nz', 'geek.nz', 'gen.nz', 'govt.nz', 'iwi.nz', 'kiwi.nz', 'maori.nz', 'mil.nz', 'net.nz', 'org.nz', 'parliament.nz', 'school.nz',
  // Singapore, Malaysia, Indonesia, Thailand, Vietnam, Philippines
  'com.sg', 'edu.sg', 'gov.sg', 'net.sg', 'org.sg', 'per.sg',
  'com.my', 'edu.my', 'gov.my', 'mil.my', 'name.my', 'net.my', 'org.my',
  'ac.id', 'biz.id', 'co.id', 'desa.id', 'go.id', 'mil.id', 'my.id', 'net.id', 'or.id', 'ponpes.id', 'sch.id', 'web.id',
  'ac.th', 'co.th', 'go.th', 'in.th', 'mi.th', 'net.th', 'or.th',
  'ac.vn', 'biz.vn', 'com.vn', 'edu.vn', 'gov.vn', 'health.vn', 'info.vn', 'int.vn', 'name.vn', 'net.vn', 'org.vn', 'pro.vn',
  'com.ph', 'edu.ph', 'gov.ph', 'i.ph', 'mil.ph', 'net.ph', 'ngo.ph', 'org.ph',
  // India, Pakistan, Bangladesh
  'ac.in', 'co.in', 'edu.in', 'ernet.in', 'firm.in', 'gen.in', 'gov.in', 'ind.in', 'mil.in', 'net.in', 'nic.in', 'org.in', 'res.in',
  'biz.pk', 'com.pk', 'edu.pk', 'fam.pk', 'gob.pk', 'gok.pk', 'gon.pk', 'gop.pk', 'gos.pk', 'gov.pk', 'net.pk', 'org.pk', 'web.pk',
  'ac.bd', 'com.bd', 'edu.bd', 'gov.bd', 'mil.bd', 'net.bd', 'org.bd',
  // Americas
  'agr.br', 'art.br', 'blog.br', 'com.br', 'dev.br', 'eco.br', 'edu.br', 'emp.br', 'eng.br', 'esp.br', 'etc.br', 'far.br', 'gov.br', 'ind.br', 'inf.br', 'jus.br', 'leg.br', 'med.br', 'mil.br', 'net.br', 'org.br', 'psi.br', 'rec.br', 'srv.br', 'tmp.br', 'tur.br', 'tv.br', 'vet.br',
  'com.mx', 'edu.mx', 'gob.mx', 'net.mx', 'org.mx',
  'com.ar', 'edu.ar', 'gob.ar', 'gov.ar', 'int.ar', 'mil.ar', 'musica.ar', 'net.ar', 'org.ar', 'tur.ar',
  'com.co', 'edu.co', 'gov.co', 'mil.co', 'net.co', 'nom.co', 'org.co',
  'com.pe', 'edu.pe', 'gob.pe', 'mil.pe', 'net.pe', 'nom.pe', 'org.pe',
  'co.ve', 'com.ve', 'edu.ve', 'gob.ve', 'gov.ve', 'info.ve', 'mil.ve', 'net.ve', 'org.ve', 'web.ve',
  'com.ec', 'edu.ec', 'fin.ec', 'gob.ec', 'gov.ec', 'info.ec', 'med.ec', 'mil.ec', 'net.ec', 'org.ec', 'pro.ec',
  'com.uy', 'edu.uy', 'gub.uy', 'mil.uy', 'net.uy', 'org.uy',
  'ac.cr', 'co.cr', 'ed.cr', 'fi.cr', 'go.cr', 'or.cr', 'sa.cr',
  'com.gt', 'edu.gt', 'gob.gt', 'ind.gt', 'mil.gt', 'net.gt', 'org.gt',
  'abo.pa', 'ac.pa', 'com.pa', 'edu.pa', 'gob.pa', 'ing.pa', 'med.pa', 'net.pa', 'nom.pa', 'org.pa', 'sld.pa',
  'art.do', 'com.do', 'edu.do', 'gob.do', 'gov.do', 'mil.do', 'net.do', 'org.do', 'sld.do', 'web.do',
  'biz.pr', 'com.pr', 'edu.pr', 'est.pr', 'gov.pr', 'info.pr', 'isla.pr', 'name.pr', 'net.pr', 'org.pr', 'pro.pr', 'prof.pr',
  // Europe, Middle East & Africa
  'ac.za', 'agric.za', 'alt.za', 'co.za', 'edu.za', 'gov.za', 'grondar.za', 'law.za', 'mil.za', 'net.za', 'ngo.za', 'nic.za', 'nis.za', 'nom.za', 'org.za', 'school.za', 'tm.za', 'web.za',
  'ac.il', 'co.il', 'gov.il', 'idf.il', 'k12.il', 'muni.il', 'net.il', 'org.il',
  'av.tr', 'bbs.tr', 'bel.tr', 'biz.tr', 'com.tr', 'dr.tr', 'edu.tr', 'gen.tr', 'gov.tr', 'info.tr', 'k12.tr', 'kep.tr', 'mil.tr', 'name.tr', 'net.tr', 'org.tr', 'pol.tr', 'tel.tr', 'tsk.tr', 'tv.tr', 'web.tr',
  'com.ua', 'edu.ua', 'gov.ua', 'in.ua', 'kiev.ua', 'kyiv.ua', 'net.ua', 'org.ua',
  'agro.pl', 'aid.pl', 'atm.pl', 'auto.pl', 'biz.pl', 'com.pl', 'edu.pl', 'gmina.pl', 'gov.pl', 'gsm.pl', 'info.pl', 'mail.pl', 'miasta.pl', 'media.pl', 'mil.pl', 'net.pl', 'ngo.pl', 'nom.pl', 'org.pl', 'pc.pl', 'powiat.pl', 'priv.pl', 'realestate.pl', 'rel.pl', 'shop.pl', 'sklep.pl', 'sos.pl', 'szkola.pl', 'targi.pl', 'tm.pl', 'tourism.pl', 'travel.pl', 'turystyka.pl',
  'com.es', 'edu.es', 'gob.es', 'nom.es', 'org.es',
  'com.gr', 'edu.gr', 'gov.gr', 'net.gr', 'org.gr',
  'com.pt', 'edu.pt', 'gov.pt', 'int.pt', 'net.pt', 'nome.pt', 'org.pt', 'publ.pt',
  'arts.ro', 'com.ro', 'firm.ro', 'info.ro', 'nom.ro', 'nt.ro', 'org.ro', 'rec.ro', 'store.ro', 'tm.ro', 'www.ro',
  'ac.cy', 'biz.cy', 'com.cy', 'ekloges.cy', 'gov.cy', 'ltd.cy', 'name.cy', 'net.cy', 'org.cy', 'parliament.cy', 'press.cy', 'pro.cy', 'tm.cy',
  'ac.ke', 'co.ke', 'go.ke', 'info.ke', 'me.ke', 'mobi.ke', 'ne.ke', 'or.ke', 'sc.ke',
  'com.ng', 'edu.ng', 'gov.ng', 'i.ng', 'mil.ng', 'mobi.ng', 'name.ng', 'net.ng', 'org.ng', 'sch.ng',
  'com.sa', 'edu.sa', 'gov.sa', 'med.sa', 'net.sa', 'org.sa', 'pub.sa', 'sch.sa',
  'ac.ae', 'co.ae', 'gov.ae', 'mil.ae', 'net.ae', 'org.ae', 'sch.ae',
  'com.eg', 'edu.eg', 'eun.eg', 'gov.eg', 'mil.eg', 'name.eg', 'net.eg', 'org.eg', 'sci.eg',
  'com.ru', 'msk.ru', 'net.ru', 'org.ru', 'pp.ru', 'spb.ru',
  'co.at', 'or.at', 'priv.at',
  'co.hu', 'edu.hu', 'gov.hu', 'info.hu', 'org.hu', 'priv.hu',
  'co.rs', 'edu.rs', 'gov.rs', 'in.rs', 'org.rs',
  // Common private/shared multi-tenant PSL entries where subdomains are isolated sites
  'eu.org', 'uk.com', 'us.com', 'eu.com', 'de.com', 'jpn.com', 'cn.com',
  'github.io', 'gitlab.io', 'pages.dev', 'workers.dev', 'vercel.app', 'netlify.app',
  'herokuapp.com', 'appspot.com', 'web.app', 'firebaseapp.com',
  'azurewebsites.net', 'azurestaticapps.net', 'cloudfront.net',
  's3.amazonaws.com', 'storage.googleapis.com', 'fly.dev', 'onrender.com',
  'railway.app', 'deno.dev', 'r2.dev', 'usercontent.dev', 'googleusercontent.com',
]);

export interface ParsedAuthority {
  /** Canonical lowercased hostname (IDNA Punycode for DNS, bracketed for IPv6, no trailing dot). */
  hostname: string;
  /** Explicit port string, or '' when default/absent. */
  port: string;
  /** Canonical host[:port] string suitable for exact Host header comparison. */
  host: string;
  /** True when hostname is an IPv4 or IPv6 literal. */
  isIp: boolean;
}

const IPV4_RE = /^(?:\d{1,3}\.){3}\d{1,3}$/;

export function isIpLiteral(hostname: string): boolean {
  if (!hostname) return false;
  if (hostname.startsWith('[') && hostname.endsWith(']')) return true;
  if (hostname.includes(':')) return true;
  return IPV4_RE.test(hostname);
}

/**
 * Parse a `Host` header or authority string (`host` or `host:port`, including IPv6 `[::1]:3101`
 * and Unicode IDNA hostnames) using WHATWG `URL`. Returns `null` on malformed input.
 */
export function parseHostAndPort(rawAuthority: string | undefined): ParsedAuthority | null {
  if (typeof rawAuthority !== 'string') return null;
  const trimmed = rawAuthority.trim();
  if (!trimmed) return null;
  // Reject whitespace, path/query/fragment/userinfo delimiters, and control characters
  if (/[\s/?#@\\]/.test(trimmed) || /[\u0000-\u001f\u007f]/.test(trimmed)) {
    return null;
  }
  let parsed: URL;
  try {
    parsed = new URL(`http://${trimmed}`);
  } catch {
    return null;
  }
  if (parsed.username || parsed.password || parsed.pathname !== '/' || parsed.search || parsed.hash) {
    return null;
  }
  const rawHostname = parsed.hostname.toLowerCase();
  if (!rawHostname) return null;
  const isIp = isIpLiteral(rawHostname);
  const hostname = isIp ? rawHostname : rawHostname.replace(/\.+$/, '');
  if (!hostname) return null;

  // Preserve explicit port if supplied (even if it happens to be :80 which URL strips for http:)
  let port = parsed.port;
  if (!port) {
    const colonIdx = trimmed.startsWith('[')
      ? trimmed.indexOf(']:') >= 0
        ? trimmed.indexOf(']:') + 1
        : -1
      : trimmed.lastIndexOf(':');
    if (colonIdx > 0) {
      const explicitPort = trimmed.slice(colonIdx + 1);
      if (/^\d{1,5}$/.test(explicitPort)) {
        const portNum = Number(explicitPort);
        if (portNum >= 1 && portNum <= 65535) {
          port = String(portNum);
        } else {
          return null;
        }
      } else {
        return null;
      }
    }
  }
  const host = port ? `${hostname}:${port}` : hostname;
  return { hostname, port, host, isIp };
}

/**
 * Normalize a standalone hostname (IDNA/Punycode, IPv6 canonicalization, lowercase, strip trailing dot).
 * Returns `''` if invalid.
 */
export function normalizeHostname(rawHostname: string | undefined): string {
  if (typeof rawHostname !== 'string') return '';
  const trimmed = rawHostname.trim();
  if (!trimmed) return '';
  // Wrap bare IPv6 literal if caller passed `::1` without brackets
  const candidate = trimmed.includes(':') && !trimmed.startsWith('[') ? `[${trimmed}]` : trimmed;
  const parsed = parseHostAndPort(candidate);
  if (!parsed || parsed.port) return '';
  return parsed.hostname;
}

/**
 * Compute the registrable site key (eTLD+1) for a hostname using URL/IDNA normalization
 * and the maintained multi-label Public Suffix List table.
 *
 * - IPv4 and IPv6 literals return their canonical IP string.
 * - Multi-label public suffixes such as `co.uk`, `com.cn`, `github.io` return 3 labels
 *   (`foo.co.uk` vs `bar.co.uk` are distinct sites; `a.foo.co.uk` and `b.foo.co.uk` share `foo.co.uk`).
 * - Single-label hostnames (`localhost`) return themselves.
 */
export function registrableSiteKey(rawHostname: string): string {
  const hostname = normalizeHostname(rawHostname);
  if (!hostname) return '';
  if (isIpLiteral(hostname)) return hostname;
  const parts = hostname.split('.').filter(Boolean);
  if (parts.length <= 1) return hostname;

  // Longest-match lookup against multi-label public suffixes (up to 3 labels, e.g. s3.amazonaws.com)
  const maxSuffixLabels = Math.min(3, parts.length - 1);
  for (let suffixLen = maxSuffixLabels; suffixLen >= 2; suffixLen -= 1) {
    const suffix = parts.slice(-suffixLen).join('.');
    if (MULTI_LABEL_PUBLIC_SUFFIXES.has(suffix)) {
      return parts.slice(-(suffixLen + 1)).join('.');
    }
  }
  // If the hostname itself IS a known multi-label public suffix (e.g. "co.uk"), return it as-is
  if (MULTI_LABEL_PUBLIC_SUFFIXES.has(hostname)) {
    return hostname;
  }
  if (parts.length <= 2) return parts.join('.');
  return parts.slice(-2).join('.');
}

/**
 * Return true iff `hostOrAuthorityA` and `hostOrAuthorityB` are valid and belong to strictly
 * distinct registrable sites (Boundary-2 cookieless isolation invariant).
 */
export function areCrossSiteHosts(hostOrAuthorityA: string, hostOrAuthorityB: string): boolean {
  const hostA = parseHostAndPort(hostOrAuthorityA)?.hostname ?? normalizeHostname(hostOrAuthorityA);
  const hostB = parseHostAndPort(hostOrAuthorityB)?.hostname ?? normalizeHostname(hostOrAuthorityB);
  if (!hostA || !hostB) return false;
  if (hostA === hostB) return false;
  const siteA = registrableSiteKey(hostA);
  const siteB = registrableSiteKey(hostB);
  if (!siteA || !siteB) return false;
  return siteA !== siteB;
}

/**
 * Narrow-only validation for `PREVIEW_ALLOWED_PARENT_SITE`.
 * Accepts a registrable site or hostname (e.g. `example.co.uk` or `studio.example.co.uk`),
 * returning true iff `parentHostname` belongs to that exact site (or subdomain of it).
 * Never widens cross-site guarantees.
 */
export function matchesAllowedParentSite(parentHostname: string, allowedParentSite: string): boolean {
  const parentNorm = normalizeHostname(parentHostname);
  const allowedNorm = normalizeHostname(allowedParentSite);
  if (!parentNorm || !allowedNorm) return false;
  if (isIpLiteral(parentNorm) || isIpLiteral(allowedNorm)) {
    return parentNorm === allowedNorm;
  }
  const parentSite = registrableSiteKey(parentNorm);
  const allowedSite = registrableSiteKey(allowedNorm);
  if (!parentSite || !allowedSite || parentSite !== allowedSite) {
    return false;
  }
  return parentNorm === allowedNorm || parentNorm.endsWith(`.${allowedNorm}`);
}
