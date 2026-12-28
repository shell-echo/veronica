'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Lock,
  Save,
  Search,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import {
  fetchTextWindow,
  searchTextByUrl,
  type SearchMatchItem,
  type TextWindowPayload,
} from '@/lib/preview/api';

function formatDuration(sec: unknown): string | null {
  const n = typeof sec === 'number' ? sec : Number(sec);
  if (!Number.isFinite(n) || n <= 0) return null;
  const total = Math.round(n);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
    : `${m}:${String(s).padStart(2, '0')}`;
}

function formatBytesCompact(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes < 0) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

// ── 1. Boundary-4 Office Engine Frame (WOPI Collabora / ONLYOFFICE / WPS) ────

export { OfficeEngineFrame } from './OfficeEngineFrame';
export { ProImageViewer, ProMediaPlayer } from './MediaViewer';
export { NativeSlidePlayer, ProDocumentReader } from './PagedDocumentViewer';

function parseSimpleYamlToObject(src: string): unknown {
  // Lightweight safe YAML-subset parser (maps/lists/scalars) purely for read-only tree navigation
  const lines = src.split('\n');
  const root: Record<string, unknown> = {};
  const stack: Array<{ indent: number; obj: Record<string, unknown> }> = [{ indent: -1, obj: root }];
  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed || trimmed.startsWith('#') || trimmed === '---' || trimmed === '...') continue;
    const indent = rawLine.length - rawLine.trimStart().length;
    const colonIdx = trimmed.indexOf(':');
    if (colonIdx <= 0) continue;
    const key = trimmed.slice(0, colonIdx).trim().replace(/^["']|["']$/g, '');
    const rest = trimmed.slice(colonIdx + 1).trim();
    while (stack.length > 1 && stack[stack.length - 1].indent >= indent) {
      stack.pop();
    }
    const parent = stack[stack.length - 1].obj;
    if (!rest) {
      const child: Record<string, unknown> = {};
      parent[key] = child;
      stack.push({ indent, obj: child });
    } else if (rest === 'true' || rest === 'false') {
      parent[key] = rest === 'true';
    } else if (rest === 'null' || rest === '~') {
      parent[key] = null;
    } else if (/^-?\d+(\.\d+)?$/.test(rest)) {
      parent[key] = Number(rest);
    } else {
      parent[key] = rest.replace(/^["']|["']$/g, '');
    }
  }
  return root;
}

function JsonTreeNode({
  name,
  value,
  path,
  depth,
  query,
  defaultExpanded,
  onCopyPath,
}: {
  name?: string;
  value: unknown;
  path: string;
  depth: number;
  query: string;
  defaultExpanded: boolean;
  onCopyPath: (p: string) => void;
}) {
  const isObj = value !== null && typeof value === 'object';
  const isArr = Array.isArray(value);
  const [open, setOpen] = useState(defaultExpanded || depth < 2);

  useEffect(() => {
    if (query) setOpen(true);
    else setOpen(defaultExpanded || depth < 2);
  }, [defaultExpanded, query, depth]);

  const q = query.trim().toLowerCase();
  const selfMatch = Boolean(
    q &&
      ((name && name.toLowerCase().includes(q)) ||
        (!isObj && String(value).toLowerCase().includes(q)) ||
        path.toLowerCase().includes(q)),
  );

  if (!isObj) {
    const valClass =
      value === null
        ? 'text-muted-foreground italic'
        : typeof value === 'number'
          ? 'text-sky-600 dark:text-sky-400'
          : typeof value === 'boolean'
            ? 'text-violet-600 dark:text-violet-400'
            : 'text-emerald-700 dark:text-emerald-300';
    return (
      <div
        className={cn(
          'group flex items-baseline gap-1.5 rounded px-1 py-0.5 font-mono text-[11px] hover:bg-muted/40',
          selfMatch && 'bg-amber-500/20',
        )}
        style={{ paddingLeft: `${depth * 14 + 6}px` }}
      >
        {name !== undefined && <span className="font-medium text-foreground/85">{name}:</span>}
        <span className={cn('break-all', valClass)}>
          {typeof value === 'string' ? JSON.stringify(value) : String(value)}
        </span>
        <button
          type="button"
          onClick={() => onCopyPath(path)}
          className="ml-auto hidden cursor-pointer text-[9.5px] text-muted-foreground hover:text-foreground group-hover:inline"
          title={path}
        >
          {path}
        </button>
      </div>
    );
  }

  const entries: Array<[string, unknown]> = isArr
    ? (value as unknown[]).map((v, i) => [String(i), v])
    : Object.entries(value as Record<string, unknown>);

  return (
    <div>
      <div
        className={cn(
          'group flex cursor-pointer items-center gap-1 rounded px-1 py-0.5 font-mono text-[11px] hover:bg-muted/40',
          selfMatch && 'bg-amber-500/20',
        )}
        style={{ paddingLeft: `${depth * 14 + 4}px` }}
        onClick={() => setOpen((o) => !o)}
      >
        {open ? <ChevronDown className="size-3 shrink-0 text-muted-foreground" /> : <ChevronRight className="size-3 shrink-0 text-muted-foreground" />}
        {name !== undefined && <span className="font-medium text-foreground">{name}:</span>}
        <span className="text-muted-foreground">
          {isArr ? `[${entries.length}]` : `{${entries.length}}`}
        </span>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onCopyPath(path);
          }}
          className="ml-auto hidden cursor-pointer text-[9.5px] text-muted-foreground hover:text-foreground group-hover:inline"
        >
          {path}
        </button>
      </div>
      {open && (
        <div>
          {entries.slice(0, 500).map(([k, v]) => (
            <JsonTreeNode
              key={k}
              name={isArr ? `[${k}]` : k}
              value={v}
              path={isArr ? `${path}[${k}]` : `${path}.${k}`}
              depth={depth + 1}
              query={query}
              defaultExpanded={defaultExpanded}
              onCopyPath={onCopyPath}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export function JsonYamlTreeViewer({
  content,
  format,
  zh,
}: {
  content: string;
  format: 'json' | 'yaml';
  zh: boolean;
}) {
  const [query, setQuery] = useState('');
  const [expandAll, setExpandAll] = useState(false);
  const [copiedPath, setCopiedPath] = useState<string | null>(null);

  const parsed = useMemo(() => {
    if (format === 'json') {
      try {
        return { ok: true as const, data: JSON.parse(content) as unknown };
      } catch (err) {
        return { ok: false as const, error: err instanceof Error ? err.message : 'Invalid JSON' };
      }
    }
    try {
      return { ok: true as const, data: parseSimpleYamlToObject(content) };
    } catch {
      return { ok: false as const, error: 'YAML parse fallback' };
    }
  }, [content, format]);

  const handleCopyPath = (p: string) => {
    void navigator.clipboard.writeText(p).catch(() => undefined);
    setCopiedPath(p);
    window.setTimeout(() => setCopiedPath(null), 1500);
  };

  if (!parsed.ok) {
    return (
      <div className="min-h-0 flex-1 overflow-auto p-3 font-mono text-[11.5px]">
        <div className="mb-2 text-[11px] text-amber-600">{parsed.error}</div>
        <pre className="whitespace-pre-wrap break-words">{content}</pre>
      </div>
    );
  }

  return (
    <div data-testid="json-yaml-tree-viewer" className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/20 px-2.5 py-1">
        <div className="relative w-56 max-w-full">
          <Search className="pointer-events-none absolute top-1.5 left-2 size-3 text-muted-foreground" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={zh ? '搜索键名、值或路径…' : 'Search keys, values, or paths…'}
            className="h-6 w-full rounded border bg-background pr-2 pl-6 text-[11px] outline-none focus:border-primary"
          />
        </div>
        <div className="flex items-center gap-1.5">
          {copiedPath && (
            <span className="font-mono text-[10px] text-emerald-600 dark:text-emerald-400">
              {zh ? '已复制' : 'Copied'} {copiedPath}
            </span>
          )}
          <Button type="button" variant="outline" size="xs" className="h-6 text-[10px]" onClick={() => setExpandAll((e) => !e)}>
            {expandAll ? (zh ? '折叠' : 'Collapse') : zh ? '全部展开' : 'Expand All'}
          </Button>
        </div>
      </div>
      <div className="min-h-0 flex-1 overflow-auto p-2">
        <JsonTreeNode
          value={parsed.data}
          path="$"
          depth={0}
          query={query}
          defaultExpanded={expandAll}
          onCopyPath={handleCopyPath}
        />
      </div>
    </div>
  );
}

// ── 6. Pre-Save / Conflict Line Diff Preview ─────────────────────────────────

export function LineDiffPreview({
  original,
  modified,
  zh,
}: {
  original: string;
  modified: string;
  zh: boolean;
}) {
  const diffRows = useMemo(() => {
    const a = original.split('\n');
    const b = modified.split('\n');
    const maxLen = Math.max(a.length, b.length);
    const out: Array<{ kind: 'same' | 'removed' | 'added'; lineNo: number; text: string }> = [];
    for (let i = 0; i < Math.min(maxLen, 2000); i++) {
      const la = a[i];
      const lb = b[i];
      if (la === lb && la !== undefined) {
        out.push({ kind: 'same', lineNo: i + 1, text: la });
      } else {
        if (la !== undefined) out.push({ kind: 'removed', lineNo: i + 1, text: la });
        if (lb !== undefined) out.push({ kind: 'added', lineNo: i + 1, text: lb });
      }
    }
    return out;
  }, [original, modified]);

  const addedCount = diffRows.filter((r) => r.kind === 'added').length;
  const removedCount = diffRows.filter((r) => r.kind === 'removed').length;

  return (
    <div data-testid="pre-save-diff-preview" className="flex min-h-0 flex-1 flex-col overflow-hidden">
      <div className="flex shrink-0 items-center justify-between border-b bg-muted/25 px-3 py-1 text-[10.5px]">
        <span className="font-medium">{zh ? '保存前变更对比（Diff）' : 'Pre-Save Diff Preview'}</span>
        <div className="flex items-center gap-2 font-mono text-[10px]">
          <span className="text-emerald-600 dark:text-emerald-400">+{addedCount}</span>
          <span className="text-rose-600 dark:text-rose-400">-{removedCount}</span>
        </div>
      </div>
      <div className="min-h-0 flex-1 overflow-auto font-mono text-[11px]">
        {diffRows.map((row, idx) => (
          <div
            key={idx}
            className={cn(
              'flex gap-2 px-3 py-0.5 whitespace-pre-wrap break-all',
              row.kind === 'added' && 'bg-emerald-500/15 text-emerald-900 dark:text-emerald-200',
              row.kind === 'removed' && 'bg-rose-500/15 text-rose-900 dark:text-rose-200',
            )}
          >
            <span className="w-8 shrink-0 select-none text-right text-[10px] text-muted-foreground">{row.lineNo}</span>
            <span className="w-3 shrink-0 select-none font-bold">
              {row.kind === 'added' ? '+' : row.kind === 'removed' ? '-' : ' '}
            </span>
            <span className="flex-1">{row.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ── 7. Markdown Heading TOC Helper ───────────────────────────────────────────

export function extractMarkdownHeadings(markdown: string): Array<{ level: number; text: string }> {
  const out: Array<{ level: number; text: string }> = [];
  for (const line of markdown.split('\n')) {
    const m = /^(#{1,3})\s+(.+?)\s*#*$/.exec(line.trim());
    if (m) {
      out.push({ level: m[1].length, text: m[2].trim() });
      if (out.length >= 60) break;
    }
  }
  return out;
}

// ── 8. Large Text / Log / JSON Server-Windowed Reader (O(1) DOM RAM) ─────────

export function LargeTextWindowViewer({
  windowUrl,
  searchUrl,
  totalBytes,
  csrfToken,
  scopeKey,
  zh,
  structureValidated,
  degradedReason,
}: {
  windowUrl: string;
  searchUrl?: string | null;
  totalBytes: number;
  csrfToken?: string;
  scopeKey: string;
  zh: boolean;
  structureValidated?: boolean | null;
  degradedReason?: string | null;
}) {
  const WINDOW_SIZE = 64 * 1024;
  const [win, setWin] = useState<TextWindowPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [wrap, setWrap] = useState(true);
  const [query, setQuery] = useState('');
  const [caseSensitive, setCaseSensitive] = useState(true);
  const [searching, setSearching] = useState(false);
  const [matches, setMatches] = useState<SearchMatchItem[]>([]);
  const [matchesCapped, setMatchesCapped] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const [searchCursor, setSearchCursor] = useState<number>(0);
  const [searchEof, setSearchEof] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const reqSeqRef = useRef(0);
  const searchSeqRef = useRef(0);
  const activeSearchSigRef = useRef<string>('');
  const scopeRef = useRef(scopeKey);
  scopeRef.current = scopeKey;

  const loadWindow = useCallback(
    async (mode: 'head' | 'tail' | 'window', offset = 0) => {
      const seq = ++reqSeqRef.current;
      const expectedScope = scopeKey;
      setLoading(true);
      setError(null);
      const res = await fetchTextWindow(windowUrl, { mode, offset, limit: WINDOW_SIZE });
      if (reqSeqRef.current !== seq || scopeRef.current !== expectedScope) return;
      setLoading(false);
      if (!res.ok) {
        setError(res.error || 'text-window-failed');
        return;
      }
      setWin(res.data);
    },
    [windowUrl, scopeKey],
  );

  useEffect(() => {
    searchSeqRef.current += 1;
    activeSearchSigRef.current = '';
    setWin(null);
    setError(null);
    setSearching(false);
    setHasSearched(false);
    setMatches([]);
    setMatchesCapped(false);
    setSearchCursor(0);
    setSearchEof(false);
    setSearchError(null);
    void loadWindow('head', 0);
  }, [scopeKey, loadWindow]);

  const runSearch = useCallback(
    async (startOffset: number, append: boolean) => {
      const qTrim = query.trim();
      if (!searchUrl || !qTrim) return;
      const sig = `${caseSensitive ? 'cs' : 'ci'}:${qTrim}`;
      const effectiveOffset = append && activeSearchSigRef.current === sig ? startOffset : 0;
      const effectiveAppend = append && activeSearchSigRef.current === sig;
      activeSearchSigRef.current = sig;
      const mySeq = ++searchSeqRef.current;
      setSearching(true);
      setHasSearched(true);
      setSearchError(null);
      const expectedScope = scopeKey;
      const res = await searchTextByUrl(
        searchUrl,
        { query: qTrim, offset: effectiveOffset, case_sensitive: caseSensitive, max_matches: 50, scan_budget_bytes: 16 * 1024 * 1024 },
        csrfToken,
      );
      if (searchSeqRef.current !== mySeq || scopeRef.current !== expectedScope) return;
      setSearching(false);
      if (!res.ok) {
        setSearchError(res.error || 'search-failed');
        return;
      }
      setMatches((prev) => {
        if (!effectiveAppend) {
          setMatchesCapped(res.data.matches.length > 500);
          return res.data.matches.slice(0, 500);
        }
        // Rolling 500-match window: preserve 100% of newly scanned matches while dropping oldest hits (P1-18)
        const merged = [...prev, ...res.data.matches];
        if (merged.length > 500) {
          setMatchesCapped(true);
          return merged.slice(-500);
        }
        return merged;
      });
      setSearchCursor(res.data.next_offset);
      setSearchEof(res.data.eof);
    },
    [searchUrl, query, caseSensitive, scopeKey, csrfToken],
  );

  const pct = win && totalBytes > 0 ? Math.round((win.start_byte / totalBytes) * 100) : 0;

  return (
    <div data-testid="large-text-window-viewer" className="flex min-h-0 flex-1 flex-col bg-background">
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b bg-muted/25 px-2.5 py-1.5 text-[11px]">
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge variant="outline" className="h-5 gap-1 font-mono text-[9.5px]">
            <Lock className="size-2.5" />
            {zh ? '大文件流式窗口只读' : 'Streamed Read-Only Window'}
          </Badge>
          {structureValidated === false && (
            <Badge variant="outline" className="h-5 border-amber-500/40 bg-amber-500/10 text-[9.5px] text-amber-700 dark:text-amber-300">
              {zh ? '超大 JSON（结构未全量校验）' : 'Large JSON (structure unvalidated)'}
            </Badge>
          )}
          {degradedReason === 'large-json-windowed-readonly' && structureValidated !== false && (
            <span className="font-mono text-[10px] text-amber-600 dark:text-amber-400">{degradedReason}</span>
          )}
          <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
            {win
              ? `${formatBytesCompact(win.start_byte)} – ${formatBytesCompact(win.end_byte)} / ${formatBytesCompact(win.total_bytes || totalBytes)}`
              : formatBytesCompact(totalBytes)}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-1">
          <Button type="button" variant="outline" size="xs" className="h-6 px-2 text-[10px]" disabled={loading || Boolean(win?.bof)} onClick={() => void loadWindow('head', 0)}>
            {zh ? '开头' : 'Head'}
          </Button>
          <Button type="button" variant="outline" size="xs" className="h-6 px-1.5 text-[10px]" disabled={loading || Boolean(win?.bof)} onClick={() => void loadWindow('window', win?.prev_offset ?? 0)}>
            <ChevronLeft className="size-3" />
          </Button>
          <Button type="button" variant="outline" size="xs" className="h-6 px-1.5 text-[10px]" disabled={loading || Boolean(win?.eof)} onClick={() => void loadWindow('window', win?.next_offset ?? 0)}>
            <ChevronRight className="size-3" />
          </Button>
          <Button type="button" variant="outline" size="xs" className="h-6 px-2 text-[10px]" disabled={loading || Boolean(win?.eof)} onClick={() => void loadWindow('tail', 0)}>
            {zh ? '末尾' : 'Tail'}
          </Button>
          <Button type="button" variant={wrap ? 'secondary' : 'outline'} size="xs" className="h-6 px-2 text-[10px]" onClick={() => setWrap((w) => !w)}>
            {zh ? '换行' : 'Wrap'}
          </Button>
        </div>
      </div>

      {/* Byte-offset scrubber + POST literal search bar */}
      <div className="flex shrink-0 flex-wrap items-center gap-2 border-b bg-muted/15 px-2.5 py-1.5 text-[10.5px]">
        <div className="flex min-w-36 flex-1 items-center gap-2">
          <input
            type="range"
            min={0}
            max={Math.max(0, totalBytes - WINDOW_SIZE)}
            step={Math.max(1024, Math.floor(totalBytes / 200))}
            value={Math.min(win?.start_byte ?? 0, Math.max(0, totalBytes - WINDOW_SIZE))}
            onChange={(e) => void loadWindow('window', Number(e.target.value))}
            className="h-1.5 flex-1 accent-primary"
          />
          <span className="w-9 text-right font-mono text-[10px] tabular-nums text-muted-foreground">{pct}%</span>
        </div>

        {searchUrl && (
          <form
            className="flex flex-wrap items-center gap-1"
            onSubmit={(e) => {
              e.preventDefault();
              void runSearch(0, false);
            }}
          >
            <input
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setHasSearched(false);
                setSearchCursor(0);
                setSearchEof(false);
              }}
              placeholder={zh ? '流式检索（字面量）…' : 'Search literal…'}
              className="h-6 w-40 rounded border bg-background px-2 text-[11px] outline-none focus:border-primary"
            />
            <Button
              type="button"
              variant={caseSensitive ? 'secondary' : 'outline'}
              size="xs"
              className="h-6 px-1.5 font-mono text-[9.5px]"
              onClick={() => {
                setCaseSensitive((c) => !c);
                setHasSearched(false);
                setSearchCursor(0);
                setSearchEof(false);
              }}
              title={zh ? '区分大小写（关闭仅支持 ASCII 折叠）' : 'Case sensitive (off = ASCII fold)'}
            >
              Aa
            </Button>
            <Button type="submit" variant="outline" size="xs" className="h-6 gap-1 px-2 text-[10px]" disabled={searching || !query.trim()}>
              {searching ? <Loader2 className="size-2.5 animate-spin" /> : <Search className="size-2.5" />}
              {zh ? '检索' : 'Find'}
            </Button>
            {hasSearched && !searchEof && (
              <Button type="button" variant="ghost" size="xs" className="h-6 px-2 text-[10px]" disabled={searching} onClick={() => void runSearch(searchCursor, true)}>
                {matchesCapped
                  ? zh
                    ? '下一批 16 MB'
                    : 'Next +16 MB batch'
                  : zh
                    ? '继续扫 16 MB'
                    : 'Scan +16 MB'}
              </Button>
            )}
          </form>
        )}
      </div>

      {searchError && (
        <div className="shrink-0 border-b bg-destructive/10 px-3 py-1 text-[10.5px] text-destructive">{searchError}</div>
      )}

      {matches.length > 0 && (
        <div className="max-h-28 shrink-0 overflow-auto border-b bg-muted/10 px-2.5 py-1">
          <div className="mb-1 text-[10px] text-muted-foreground">
            {zh
              ? `命中 ${matches.length} 条${matchesCapped ? '（已达显示上限 500）' : ''}${searchEof ? '（已扫至末尾）' : '（未到末尾，可继续扫描）'}`
              : `${matches.length} match(es)${matchesCapped ? ' (display cap 500)' : ''}${searchEof ? ' (EOF)' : ' (more)'}`}
          </div>
          <div className="space-y-0.5">
            {matches.map((m, idx) => (
              <button
                key={`${m.byte_offset}-${idx}`}
                type="button"
                onClick={() => void loadWindow('window', Math.max(0, m.byte_offset - 256))}
                className="flex w-full cursor-pointer items-center gap-2 rounded px-1.5 py-0.5 text-left font-mono text-[10px] hover:bg-muted"
              >
                <span className="shrink-0 text-primary tabular-nums">@{formatBytesCompact(m.byte_offset)}</span>
                <span className="truncate text-muted-foreground">{m.snippet}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="min-h-0 flex-1 overflow-auto bg-background p-3">
        {loading && !win ? (
          <div className="flex h-full items-center justify-center gap-2 text-xs text-muted-foreground">
            <Loader2 className="size-4 animate-spin" />
            {zh ? '加载窗口切片…' : 'Loading window slice…'}
          </div>
        ) : error ? (
          <div className="flex h-full items-center justify-center text-xs text-destructive">{error}</div>
        ) : (
          <pre className={cn('font-mono text-[11.5px] leading-relaxed text-foreground', wrap ? 'whitespace-pre-wrap break-all' : 'whitespace-pre')}>
            {win?.text ?? ''}
          </pre>
        )}
      </div>
    </div>
  );
}
