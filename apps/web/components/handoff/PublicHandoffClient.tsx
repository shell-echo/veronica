import { useCallback, useEffect, useState } from 'react';
import { Check, Clock, Copy, Download, Image as ImageIcon, Loader2, ShieldAlert } from 'lucide-react';

interface PublicSlot {
  slot_index: number;
  filename: string;
  media_type: string;
  byte_length: number;
  remaining_fetches: number;
}

interface PreparedMedia {
  slot_index: number;
  filename: string;
  media_type: string;
  byte_length: number;
  path: string;
  expires_at: number;
  remaining_fetches: number;
}

interface PublicHandoffPayload {
  title: string;
  plain_text: string;
  status: string;
  expires_at: number;
  remaining_prepares: number;
  slots: PublicSlot[];
  media?: PreparedMedia[];
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatCountdown(expiresAtSec: number, nowMs: number): string {
  const rem = Math.max(0, Math.floor(expiresAtSec - nowMs / 1000));
  const m = Math.floor(rem / 60);
  const s = rem % 60;
  return `${m}:${String(s).padStart(2, '0')}`;
}

export function PublicHandoffClient({ token }: { token: string }) {
  const [data, setData] = useState<PublicHandoffPayload | null>(null);
  const [media, setMedia] = useState<PreparedMedia[]>([]);
  const [error, setError] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [preparing, setPreparing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [nowMs, setNowMs] = useState(() => Date.now());

  useEffect(() => {
    const id = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError('');
    fetch(`/api/handoff/${encodeURIComponent(token)}`, { cache: 'no-store' })
      .then(async (res) => {
        const body = (await res.json().catch(() => ({}))) as PublicHandoffPayload & { error?: string };
        if (cancelled) return;
        if (!res.ok) {
          setError(body.error || `HTTP ${res.status}`);
          setData(null);
          return;
        }
        setData(body);
      })
      .catch(() => {
        if (!cancelled) setError('network-error');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  const handleCopyText = useCallback(async () => {
    if (!data?.plain_text) return;
    try {
      await navigator.clipboard.writeText(data.plain_text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard errors on restricted browsers
    }
  }, [data?.plain_text]);

  const handlePrepare = useCallback(async () => {
    setPreparing(true);
    setError('');
    try {
      const res = await fetch(`/api/handoff/${encodeURIComponent(token)}/prepare`, {
        method: 'POST',
        cache: 'no-store',
      });
      const body = (await res.json().catch(() => ({}))) as PublicHandoffPayload & { error?: string };
      if (!res.ok) {
        setError(body.error || `HTTP ${res.status}`);
        return;
      }
      setData(body);
      setMedia(Array.isArray(body.media) ? body.media : []);
    } catch {
      setError('network-error');
    } finally {
      setPreparing(false);
    }
  }, [token]);

  return (
    <main className="min-h-screen bg-zinc-950 px-4 py-6 text-zinc-100">
      <div className="mx-auto max-w-lg space-y-4">
        <header className="flex items-center justify-between border-b border-zinc-800 pb-3">
          <div>
            <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
              Veronica Media Handoff
            </p>
            <h1 className="text-base font-semibold text-zinc-50">
              {data?.title || 'External Media Package'}
            </h1>
          </div>
          {data && (
            <span className="inline-flex items-center gap-1 rounded-md border border-zinc-800 bg-zinc-900 px-2 py-1 font-mono text-xs text-zinc-300 tabular-nums">
              <Clock className="size-3.5 text-zinc-400" />
              {formatCountdown(data.expires_at, nowMs)}
            </span>
          )}
        </header>

        {loading && (
          <div className="flex items-center gap-2 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4 text-sm text-zinc-300">
            <Loader2 className="size-4 animate-spin text-zinc-300" />
            Loading handoff package...
          </div>
        )}

        {error && (
          <div className="flex items-start gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">
            <ShieldAlert className="mt-0.5 size-4 shrink-0 text-rose-400" />
            <div>
              <p className="font-medium">Handoff unavailable</p>
              <p className="font-mono text-xs text-rose-300/90">{error}</p>
            </div>
          </div>
        )}

        {data && (
          <>
            {data.plain_text && (
              <section className="space-y-2 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-zinc-400">Companion Text</span>
                  <button
                    type="button"
                    onClick={handleCopyText}
                    className="inline-flex items-center gap-1 rounded-md bg-zinc-800 px-2.5 py-1 text-xs font-medium text-zinc-100 hover:bg-zinc-700"
                  >
                    {copied ? <Check className="size-3.5 text-emerald-400" /> : <Copy className="size-3.5" />}
                    {copied ? 'Copied' : 'Copy Text'}
                  </button>
                </div>
                <pre className="max-h-48 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-zinc-950/80 p-3 font-sans text-sm text-zinc-200">
                  {data.plain_text}
                </pre>
              </section>
            )}

            <section className="space-y-3 rounded-xl border border-zinc-800 bg-zinc-900/60 p-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <ImageIcon className="size-4 text-zinc-300" />
                  <span className="text-sm font-medium text-zinc-100 tabular-nums">
                    Media Assets ({data.slots.length})
                  </span>
                </div>
                <button
                  type="button"
                  onClick={handlePrepare}
                  disabled={preparing || data.remaining_prepares <= 0}
                  className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 transition-colors hover:bg-zinc-200 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {preparing && <Loader2 className="size-3.5 animate-spin" />}
                  {media.length > 0 ? 'Refresh Media Links' : 'Prepare Media'}
                </button>
              </div>

              {media.length === 0 ? (
                <ul className="divide-y divide-zinc-800/80 text-xs text-zinc-400">
                  {data.slots.map((slot) => (
                    <li key={slot.slot_index} className="flex items-center justify-between py-2">
                      <span className="font-mono text-zinc-200">{slot.filename}</span>
                      <span className="tabular-nums">
                        {slot.media_type} · {formatBytes(slot.byte_length)}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {media.map((item) => (
                    <figure
                      key={item.slot_index}
                      className="overflow-hidden rounded-lg border border-zinc-800 bg-zinc-950"
                    >
                      <img
                        src={item.path}
                        alt={item.filename}
                        className="aspect-square w-full object-contain bg-zinc-950"
                      />
                      <figcaption className="flex items-center justify-between gap-2 border-t border-zinc-800 px-3 py-2 text-xs">
                        <span className="truncate font-mono text-zinc-300">{item.filename}</span>
                        <a
                          href={item.path}
                          download={item.filename}
                          className="inline-flex shrink-0 items-center gap-1 rounded bg-zinc-800 px-2 py-1 text-zinc-100 hover:bg-zinc-700"
                        >
                          <Download className="size-3" />
                          Save
                        </a>
                      </figcaption>
                    </figure>
                  ))}
                </div>
              )}
            </section>
          </>
        )}
      </div>
    </main>
  );
}
