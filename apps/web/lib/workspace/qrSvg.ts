/**
 * Zero-dependency pure-TypeScript ISO/IEC 18004 QR Code encoder (Byte mode, ECC Level M).
 *
 * Supports Versions 1–10 (up to 213 UTF-8 bytes) so local QR handoff URLs render 100% offline
 * as crisp `<svg>` paths with ZERO external QR API calls or third-party dependencies.
 */

export interface QrMatrix {
  readonly version: number;
  readonly size: number;
  readonly mask: number;
  /** Row-major boolean grid (`true` = dark module). */
  readonly modules: readonly (readonly boolean[])[];
}

interface VersionSpecM {
  readonly version: number;
  readonly size: number;
  readonly dataCodewords: number;
  readonly ecPerBlock: number;
  readonly blocksGroup1: number;
  readonly dataPerBlock1: number;
  readonly blocksGroup2: number;
  readonly dataPerBlock2: number;
  readonly alignmentCenters: readonly number[];
  readonly maxBytePayload: number;
}

// ISO/IEC 18004 Table 9 — Error Correction Level M (Versions 1..10)
const VERSION_SPECS_M: readonly VersionSpecM[] = [
  { version: 1, size: 21, dataCodewords: 16, ecPerBlock: 10, blocksGroup1: 1, dataPerBlock1: 16, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [], maxBytePayload: 14 },
  { version: 2, size: 25, dataCodewords: 28, ecPerBlock: 16, blocksGroup1: 1, dataPerBlock1: 28, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [6, 18], maxBytePayload: 26 },
  { version: 3, size: 29, dataCodewords: 44, ecPerBlock: 26, blocksGroup1: 1, dataPerBlock1: 44, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [6, 22], maxBytePayload: 42 },
  { version: 4, size: 33, dataCodewords: 64, ecPerBlock: 18, blocksGroup1: 2, dataPerBlock1: 32, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [6, 26], maxBytePayload: 62 },
  { version: 5, size: 37, dataCodewords: 86, ecPerBlock: 24, blocksGroup1: 2, dataPerBlock1: 43, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [6, 30], maxBytePayload: 84 },
  { version: 6, size: 41, dataCodewords: 108, ecPerBlock: 16, blocksGroup1: 4, dataPerBlock1: 27, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [6, 34], maxBytePayload: 106 },
  { version: 7, size: 45, dataCodewords: 124, ecPerBlock: 18, blocksGroup1: 4, dataPerBlock1: 31, blocksGroup2: 0, dataPerBlock2: 0, alignmentCenters: [6, 22, 38], maxBytePayload: 122 },
  { version: 8, size: 49, dataCodewords: 154, ecPerBlock: 22, blocksGroup1: 2, dataPerBlock1: 38, blocksGroup2: 2, dataPerBlock2: 39, alignmentCenters: [6, 24, 42], maxBytePayload: 152 },
  { version: 9, size: 53, dataCodewords: 182, ecPerBlock: 22, blocksGroup1: 3, dataPerBlock1: 36, blocksGroup2: 2, dataPerBlock2: 37, alignmentCenters: [6, 26, 46], maxBytePayload: 180 },
  { version: 10, size: 57, dataCodewords: 216, ecPerBlock: 26, blocksGroup1: 4, dataPerBlock1: 43, blocksGroup2: 1, dataPerBlock2: 44, alignmentCenters: [6, 28, 50], maxBytePayload: 213 },
];

// GF(256) with primitive polynomial x^8 + x^4 + x^3 + x^2 + 1 (0x11d)
const GF_EXP = new Uint8Array(512);
const GF_LOG = new Uint8Array(256);
(() => {
  let x = 1;
  for (let i = 0; i < 255; i++) {
    GF_EXP[i] = x;
    GF_LOG[x] = i;
    x <<= 1;
    if (x & 0x100) x ^= 0x11d;
  }
  for (let i = 255; i < 512; i++) {
    GF_EXP[i] = GF_EXP[i - 255];
  }
})();

function gfMul(a: number, b: number): number {
  if (a === 0 || b === 0) return 0;
  return GF_EXP[GF_LOG[a] + GF_LOG[b]];
}

function rsGeneratorPoly(degree: number): Uint8Array {
  let poly = new Uint8Array([1]);
  for (let i = 0; i < degree; i++) {
    const next = new Uint8Array(poly.length + 1);
    const factor = GF_EXP[i];
    for (let j = 0; j < poly.length; j++) {
      next[j] ^= poly[j];
      next[j + 1] ^= gfMul(poly[j], factor);
    }
    poly = next;
  }
  return poly;
}

function rsComputeEc(data: Uint8Array, ecCount: number): Uint8Array {
  const gen = rsGeneratorPoly(ecCount);
  const rem = new Uint8Array(ecCount);
  for (let i = 0; i < data.length; i++) {
    const factor = data[i] ^ rem[0];
    rem.copyWithin(0, 1);
    rem[ecCount - 1] = 0;
    if (factor !== 0) {
      for (let j = 0; j < ecCount; j++) {
        rem[j] ^= gfMul(gen[j + 1], factor);
      }
    }
  }
  return rem;
}

function buildDataCodewords(bytes: Uint8Array, spec: VersionSpecM): Uint8Array {
  const bits: number[] = [];
  const pushBits = (val: number, len: number) => {
    for (let i = len - 1; i >= 0; i--) {
      bits.push((val >>> i) & 1);
    }
  };
  // Byte mode indicator: 0100
  pushBits(0b0100, 4);
  // Character count indicator: 8 bits for V1-V9, 16 bits for V10+
  const countBits = spec.version >= 10 ? 16 : 8;
  pushBits(bytes.length, countBits);
  for (const b of bytes) {
    pushBits(b, 8);
  }
  const capacityBits = spec.dataCodewords * 8;
  const termLen = Math.min(4, capacityBits - bits.length);
  for (let i = 0; i < termLen; i++) bits.push(0);
  while (bits.length % 8 !== 0) bits.push(0);

  const out = new Uint8Array(spec.dataCodewords);
  let byteIdx = 0;
  for (let i = 0; i < bits.length; i += 8) {
    let val = 0;
    for (let b = 0; b < 8; b++) val = (val << 1) | bits[i + b];
    out[byteIdx++] = val;
  }
  let padToggle = true;
  while (byteIdx < spec.dataCodewords) {
    out[byteIdx++] = padToggle ? 0xec : 0x11;
    padToggle = !padToggle;
  }
  return out;
}

function interleaveCodewords(data: Uint8Array, spec: VersionSpecM): Uint8Array {
  const dataBlocks: Uint8Array[] = [];
  const ecBlocks: Uint8Array[] = [];
  let offset = 0;
  for (let i = 0; i < spec.blocksGroup1; i++) {
    const slice = data.slice(offset, offset + spec.dataPerBlock1);
    offset += spec.dataPerBlock1;
    dataBlocks.push(slice);
    ecBlocks.push(rsComputeEc(slice, spec.ecPerBlock));
  }
  for (let i = 0; i < spec.blocksGroup2; i++) {
    const slice = data.slice(offset, offset + spec.dataPerBlock2);
    offset += spec.dataPerBlock2;
    dataBlocks.push(slice);
    ecBlocks.push(rsComputeEc(slice, spec.ecPerBlock));
  }

  const totalBlocks = dataBlocks.length;
  const maxDataLen = Math.max(spec.dataPerBlock1, spec.dataPerBlock2);
  const result = new Uint8Array(spec.dataCodewords + totalBlocks * spec.ecPerBlock);
  let idx = 0;
  for (let col = 0; col < maxDataLen; col++) {
    for (let b = 0; b < totalBlocks; b++) {
      if (col < dataBlocks[b].length) {
        result[idx++] = dataBlocks[b][col];
      }
    }
  }
  for (let col = 0; col < spec.ecPerBlock; col++) {
    for (let b = 0; b < totalBlocks; b++) {
      result[idx++] = ecBlocks[b][col];
    }
  }
  return result;
}

/** BCH(15,5) format bits for ECC Level M (`00`) + mask (0..7) XOR `0x5412`. */
export function computeQrFormatBitsM(mask: number): number {
  const data = (0b00 << 3) | (mask & 0b111);
  let rem = data << 10;
  for (let i = 14; i >= 10; i--) {
    if ((rem >>> i) & 1) {
      rem ^= 0b10100110111 << (i - 10);
    }
  }
  return ((data << 10) | rem) ^ 0x5412;
}

/** BCH(18,6) version info bits for Versions 7..10. */
function computeQrVersionBits(version: number): number {
  let rem = version << 12;
  for (let i = 17; i >= 12; i--) {
    if ((rem >>> i) & 1) {
      rem ^= 0b1111100100101 << (i - 12);
    }
  }
  return (version << 12) | rem;
}

function createFunctionGrid(spec: VersionSpecM): { modules: boolean[][]; isFunction: boolean[][] } {
  const n = spec.size;
  const modules = Array.from({ length: n }, () => Array<boolean>(n).fill(false));
  const isFunction = Array.from({ length: n }, () => Array<boolean>(n).fill(false));

  const setFunc = (r: number, c: number, dark: boolean) => {
    if (r >= 0 && r < n && c >= 0 && c < n) {
      modules[r][c] = dark;
      isFunction[r][c] = true;
    }
  };

  // Finder patterns + 1-module white separator
  const drawFinder = (top: number, left: number) => {
    for (let dr = -1; dr <= 7; dr++) {
      for (let dc = -1; dc <= 7; dc++) {
        const r = top + dr;
        const c = left + dc;
        if (r < 0 || r >= n || c < 0 || c >= n) continue;
        const inOuter = dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6;
        const onBorder = dr === 0 || dr === 6 || dc === 0 || dc === 6;
        const inCenter = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4;
        setFunc(r, c, inOuter && (onBorder || inCenter));
      }
    }
  };
  drawFinder(0, 0);
  drawFinder(0, n - 7);
  drawFinder(n - 7, 0);

  // Timing patterns
  for (let i = 8; i < n - 8; i++) {
    setFunc(6, i, i % 2 === 0);
    setFunc(i, 6, i % 2 === 0);
  }

  // Alignment patterns
  const centers = spec.alignmentCenters;
  for (let i = 0; i < centers.length; i++) {
    for (let j = 0; j < centers.length; j++) {
      if ((i === 0 && j === 0) || (i === 0 && j === centers.length - 1) || (i === centers.length - 1 && j === 0)) {
        continue;
      }
      const cr = centers[i];
      const cc = centers[j];
      for (let dr = -2; dr <= 2; dr++) {
        for (let dc = -2; dc <= 2; dc++) {
          const dist = Math.max(Math.abs(dr), Math.abs(dc));
          setFunc(cr + dr, cc + dc, dist !== 1);
        }
      }
    }
  }

  // Reserve format info areas & dark module
  for (let i = 0; i <= 8; i++) {
    if (i !== 6) {
      setFunc(8, i, false);
      setFunc(i, 8, false);
    }
  }
  for (let i = n - 8; i < n; i++) {
    setFunc(8, i, false);
    setFunc(i, 8, false);
  }
  setFunc(n - 8, 8, true);

  // Version info blocks for V7+
  if (spec.version >= 7) {
    const vBits = computeQrVersionBits(spec.version);
    for (let i = 0; i < 18; i++) {
      const bit = Boolean((vBits >>> i) & 1);
      const r = Math.floor(i / 3);
      const c = n - 11 + (i % 3);
      setFunc(r, c, bit);
      setFunc(c, r, bit);
    }
  }

  return { modules, isFunction };
}

function writeFormatInfo(modules: boolean[][], mask: number): void {
  const n = modules.length;
  const bits = computeQrFormatBitsM(mask);
  const bitAt = (idx: number) => Boolean((bits >>> idx) & 1);

  // Around top-left finder
  const coords1: [number, number][] = [
    [8, 0], [8, 1], [8, 2], [8, 3], [8, 4], [8, 5], [8, 7], [8, 8],
    [7, 8], [5, 8], [4, 8], [3, 8], [2, 8], [1, 8], [0, 8],
  ];
  for (let i = 0; i < 15; i++) {
    const [r, c] = coords1[i];
    modules[r][c] = bitAt(14 - i);
  }
  // Split across bottom-left & top-right finders
  for (let i = 0; i < 7; i++) {
    modules[n - 1 - i][8] = bitAt(14 - i);
  }
  for (let i = 0; i < 8; i++) {
    modules[8][n - 8 + i] = bitAt(7 - i);
  }
}

function maskCondition(mask: number, r: number, c: number): boolean {
  switch (mask) {
    case 0: return (r + c) % 2 === 0;
    case 1: return r % 2 === 0;
    case 2: return c % 3 === 0;
    case 3: return (r + c) % 3 === 0;
    case 4: return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0;
    case 5: return ((r * c) % 2) + ((r * c) % 3) === 0;
    case 6: return (((r * c) % 2) + ((r * c) % 3)) % 2 === 0;
    case 7: return (((r + c) % 2) + ((r * c) % 3)) % 2 === 0;
    default: return false;
  }
}

function placeDataWithMask(
  baseModules: boolean[][],
  isFunction: boolean[][],
  codewords: Uint8Array,
  mask: number,
): boolean[][] {
  const n = baseModules.length;
  const modules = baseModules.map((row) => row.slice());
  const totalBits = codewords.length * 8;
  let bitIndex = 0;
  let upward = true;

  for (let rightCol = n - 1; rightCol >= 1; rightCol -= 2) {
    if (rightCol === 6) rightCol = 5; // Skip vertical timing column
    for (let step = 0; step < n; step++) {
      const r = upward ? n - 1 - step : step;
      for (let dc = 0; dc < 2; dc++) {
        const c = rightCol - dc;
        if (isFunction[r][c]) continue;
        let dark = false;
        if (bitIndex < totalBits) {
          const byteVal = codewords[bitIndex >>> 3];
          dark = Boolean((byteVal >>> (7 - (bitIndex & 7))) & 1);
          bitIndex++;
        }
        if (maskCondition(mask, r, c)) {
          dark = !dark;
        }
        modules[r][c] = dark;
      }
    }
    upward = !upward;
  }
  writeFormatInfo(modules, mask);
  return modules;
}

function scorePenalty(modules: boolean[][]): number {
  const n = modules.length;
  let penalty = 0;

  // Rule 1: 5+ consecutive same-color modules in rows and columns
  for (let r = 0; r < n; r++) {
    let runColor = modules[r][0];
    let runLen = 1;
    for (let c = 1; c < n; c++) {
      if (modules[r][c] === runColor) {
        runLen++;
      } else {
        if (runLen >= 5) penalty += 3 + (runLen - 5);
        runColor = modules[r][c];
        runLen = 1;
      }
    }
    if (runLen >= 5) penalty += 3 + (runLen - 5);
  }
  for (let c = 0; c < n; c++) {
    let runColor = modules[0][c];
    let runLen = 1;
    for (let r = 1; r < n; r++) {
      if (modules[r][c] === runColor) {
        runLen++;
      } else {
        if (runLen >= 5) penalty += 3 + (runLen - 5);
        runColor = modules[r][c];
        runLen = 1;
      }
    }
    if (runLen >= 5) penalty += 3 + (runLen - 5);
  }

  // Rule 2: 2x2 solid blocks
  for (let r = 0; r < n - 1; r++) {
    for (let c = 0; c < n - 1; c++) {
      const color = modules[r][c];
      if (color === modules[r][c + 1] && color === modules[r + 1][c] && color === modules[r + 1][c + 1]) {
        penalty += 3;
      }
    }
  }

  // Rule 3: finder-like 1:1:3:1:1 patterns with 4 light modules on either side
  const pA = [true, false, true, true, true, false, true, false, false, false, false];
  const pB = [false, false, false, false, true, false, true, true, true, false, true];
  for (let r = 0; r < n; r++) {
    for (let c = 0; c <= n - 11; c++) {
      let mA = true;
      let mB = true;
      for (let k = 0; k < 11; k++) {
        if (modules[r][c + k] !== pA[k]) mA = false;
        if (modules[r][c + k] !== pB[k]) mB = false;
      }
      if (mA || mB) penalty += 40;
    }
  }
  for (let c = 0; c < n; c++) {
    for (let r = 0; r <= n - 11; r++) {
      let mA = true;
      let mB = true;
      for (let k = 0; k < 11; k++) {
        if (modules[r + k][c] !== pA[k]) mA = false;
        if (modules[r + k][c] !== pB[k]) mB = false;
      }
      if (mA || mB) penalty += 40;
    }
  }

  // Rule 4: dark/light balance
  let darkCount = 0;
  for (let r = 0; r < n; r++) {
    for (let c = 0; c < n; c++) {
      if (modules[r][c]) darkCount++;
    }
  }
  const pct = (darkCount * 100) / (n * n);
  const k = Math.floor(Math.abs(pct - 50) / 5);
  penalty += k * 10;

  return penalty;
}

/** Encode UTF-8 text into a verified ISO/IEC 18004 QR matrix (Byte mode, ECC Level M, Versions 1..10). */
export function encodeQrMatrix(text: string): QrMatrix {
  const bytes = new TextEncoder().encode(text);
  if (bytes.length === 0) {
    throw new Error('qr-empty-payload');
  }
  const spec = VERSION_SPECS_M.find((v) => bytes.length <= v.maxBytePayload);
  if (!spec) {
    throw new Error('qr-payload-too-long');
  }
  const dataCodewords = buildDataCodewords(bytes, spec);
  const finalCodewords = interleaveCodewords(dataCodewords, spec);
  const { modules: baseModules, isFunction } = createFunctionGrid(spec);

  let bestMask = 0;
  let bestScore = Number.POSITIVE_INFINITY;
  let bestModules: boolean[][] = [];
  for (let mask = 0; mask < 8; mask++) {
    const candidate = placeDataWithMask(baseModules, isFunction, finalCodewords, mask);
    const score = scorePenalty(candidate);
    if (score < bestScore) {
      bestScore = score;
      bestMask = mask;
      bestModules = candidate;
    }
  }

  return {
    version: spec.version,
    size: spec.size,
    mask: bestMask,
    modules: bestModules,
  };
}

/** Render a self-contained crisp SVG string for the QR matrix with 4-module quiet zone. */
export function renderQrSvgString(
  text: string,
  options?: { quietZone?: number; fgColor?: string; bgColor?: string; sizePx?: number },
): string {
  const qr = encodeQrMatrix(text);
  const quiet = Math.max(2, Math.min(8, Math.floor(options?.quietZone ?? 4)));
  const fg = options?.fgColor ?? '#111827';
  const bg = options?.bgColor ?? '#ffffff';
  const sizePx = Math.max(120, Math.min(512, Math.floor(options?.sizePx ?? 220)));
  const viewSize = qr.size + quiet * 2;
  const cmds: string[] = [];
  for (let r = 0; r < qr.size; r++) {
    const row = qr.modules[r];
    for (let c = 0; c < qr.size; c++) {
      if (row[c]) {
        cmds.push(`M${c + quiet},${r + quiet}h1v1h-1z`);
      }
    }
  }
  return [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${viewSize} ${viewSize}" width="${sizePx}" height="${sizePx}" shape-rendering="crispEdges" role="img" aria-label="QR Code">`,
    `<rect width="${viewSize}" height="${viewSize}" fill="${bg}"/>`,
    `<path d="${cmds.join('')}" fill="${fg}"/>`,
    `</svg>`,
  ].join('');
}

function parseIpv4Octets(host: string): [number, number, number, number] | null {
  const parts = host.split('.');
  if (parts.length !== 4) return null;
  const nums: number[] = [];
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null;
    const val = Number(part);
    if (!Number.isInteger(val) || val < 0 || val > 255) return null;
    nums.push(val);
  }
  return [nums[0], nums[1], nums[2], nums[3]];
}

function isPrivateIpv4Octets(o: readonly [number, number, number, number]): boolean {
  const [a, b] = o;
  if (a === 0 || a === 10 || a === 127) return true;
  if (a === 169 && b === 254) return true;
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 100 && b >= 64 && b <= 127) return true; // RFC 6598 CGNAT
  return false;
}

function expandIpv6Hextets(raw: string): number[] | null {
  const noZone = raw.split('%', 1)[0].toLowerCase();
  if (!noZone.includes(':')) return null;
  const dblIdx = noZone.indexOf('::');
  if (dblIdx !== -1 && noZone.indexOf('::', dblIdx + 2) !== -1) return null;
  const parsePart = (seg: string): number[] | null => {
    if (!seg) return [];
    const tokens = seg.split(':');
    const out: number[] = [];
    for (let i = 0; i < tokens.length; i++) {
      const tok = tokens[i];
      if (tok.includes('.')) {
        if (i !== tokens.length - 1) return null;
        const v4 = parseIpv4Octets(tok);
        if (!v4) return null;
        out.push((v4[0] << 8) | v4[1], (v4[2] << 8) | v4[3]);
      } else {
        if (!/^[0-9a-f]{1,4}$/.test(tok)) return null;
        out.push(Number.parseInt(tok, 16));
      }
    }
    return out;
  };
  if (dblIdx === -1) {
    const all = parsePart(noZone);
    return all && all.length === 8 ? all : null;
  }
  const left = parsePart(noZone.slice(0, dblIdx));
  const right = parsePart(noZone.slice(dblIdx + 2));
  if (!left || !right || left.length + right.length >= 8) return null;
  const zeros = Array<number>(8 - left.length - right.length).fill(0);
  return [...left, ...zeros, ...right];
}

function isPrivateIpv6(host: string): boolean {
  const h = expandIpv6Hextets(host);
  if (!h) return false;
  // Unspecified :: or loopback ::1
  const allZeroPrefix = h[0] === 0 && h[1] === 0 && h[2] === 0 && h[3] === 0 && h[4] === 0 && h[5] === 0;
  if (allZeroPrefix && h[6] === 0 && (h[7] === 0 || h[7] === 1)) return true;
  // IPv4-mapped IPv6 ::ffff:a.b.c.d / ::ffff:xxxx:yyyy
  if (h[0] === 0 && h[1] === 0 && h[2] === 0 && h[3] === 0 && h[4] === 0 && h[5] === 0xffff) {
    const octets: [number, number, number, number] = [
      (h[6] >>> 8) & 0xff,
      h[6] & 0xff,
      (h[7] >>> 8) & 0xff,
      h[7] & 0xff,
    ];
    return isPrivateIpv4Octets(octets);
  }
  // ULA fc00::/7
  if ((h[0] & 0xfe00) === 0xfc00) return true;
  // Link-local fe80::/10 (fe80..febf)
  if ((h[0] & 0xffc0) === 0xfe80) return true;
  return false;
}

/**
 * Detect whether a handoff URL targets a non-routable local/private host where external mobile
 * devices typically cannot connect directly (triggering a visible warning + ZIP fallback).
 */
export function isPrivateOrLocalHandoffHost(urlString: string): boolean {
  try {
    const parsed = new URL(urlString);
    const rawHost = parsed.hostname.toLowerCase().replace(/^\[|\]$/g, '');
    const host = rawHost.replace(/\.+$/, '');
    if (!host) return true;

    // 1. IPv4 literal check first (prevents domain names like `10.example.org` from false positives)
    const v4 = parseIpv4Octets(host);
    if (v4) return isPrivateIpv4Octets(v4);

    // 2. IPv6 literal check (including IPv4-mapped `::ffff:*`, `::1`, `fc00::/7`, `fe80::/10`)
    if (host.includes(':')) return isPrivateIpv6(host);

    // 3. Local-only hostnames (trailing dot already stripped)
    if (
      host === 'localhost' ||
      host.endsWith('.local') ||
      host.endsWith('.localhost') ||
      host.endsWith('.internal')
    ) {
      return true;
    }
    return false;
  } catch {
    return true;
  }
}
