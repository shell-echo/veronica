/**
 * Domain-neutral live JSONL stream projector for structured Studio canvases (CAP-05).
 *
 * Pure TypeScript (zero React, zero DOM, zero external dependencies). Projects the latest
 * matching `LiveArtifactSnapshot` for a structured stream language into numbered line entries
 * with parsed `op`, `entityType`, `entityId`, and deduplicated in-flight `partialLinePreview`.
 */

import type { LiveArtifactSnapshot } from './liveArtifacts.ts';

export interface LiveJsonlLineEntry {
  lineNumber: number;
  text: string;
  op: string | null;
  entityType: string | null;
  entityId: string | null;
  isPartial: boolean;
}

export interface LiveJsonlSourceView {
  rawText: string;
  lines: readonly LiveJsonlLineEntry[];
  totalLines: number;
}

function inspectJsonlLineMeta(line: string): {
  op: string | null;
  entityType: string | null;
  entityId: string | null;
} {
  const trimmed = line.trim();
  if (!trimmed.startsWith('{')) {
    return { op: null, entityType: null, entityId: null };
  }
  try {
    const parsed = JSON.parse(trimmed) as Record<string, unknown>;
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      return { op: null, entityType: null, entityId: null };
    }
    return {
      op: typeof parsed.op === 'string' ? parsed.op : null,
      entityType: typeof parsed.type === 'string' ? parsed.type : null,
      entityId: typeof parsed.id === 'string' ? parsed.id : null,
    };
  } catch {
    const opMatch = /"op"\s*:\s*"([a-zA-Z0-9_-]+)"/.exec(trimmed);
    const typeMatch = /"type"\s*:\s*"([a-zA-Z0-9_-]+)"/.exec(trimmed);
    const idMatch = /"id"\s*:\s*"([a-zA-Z0-9._-]+)"/.exec(trimmed);
    return {
      op: opMatch ? opMatch[1] : null,
      entityType: typeMatch ? typeMatch[1] : null,
      entityId: idMatch ? idMatch[1] : null,
    };
  }
}

/**
 * Select the latest matching snapshot for a structured stream language and project it into
 * numbered JSONL operation lines, cleanly folding any in-flight trailing partial line without
 * duplication.
 */
export function projectActiveJsonlSource(
  snapshots: readonly LiveArtifactSnapshot[],
  language: string,
  partialLinePreview = '',
): LiveJsonlSourceView {
  const targetLang = language.trim().toLowerCase();
  let latest: LiveArtifactSnapshot | null = null;
  for (let i = snapshots.length - 1; i >= 0; i -= 1) {
    if (snapshots[i].language === targetLang) {
      latest = snapshots[i];
      break;
    }
  }

  const baseRaw = latest ? latest.rawContent.replace(/\r\n/g, '\n').replace(/\r/g, '\n') : '';
  const rawLines = baseRaw.split('\n').filter((ln) => ln.length > 0);
  const cleanPartial = partialLinePreview.trim();

  const entries: LiveJsonlLineEntry[] = rawLines.map((text, idx) => {
    const meta = inspectJsonlLineMeta(text);
    const isLastRaw = idx === rawLines.length - 1;
    const isPartial = Boolean(cleanPartial && isLastRaw && text.trim() === cleanPartial);
    return {
      lineNumber: idx + 1,
      text,
      op: meta.op,
      entityType: meta.entityType,
      entityId: meta.entityId,
      isPartial,
    };
  });

  if (
    cleanPartial &&
    (entries.length === 0 || entries[entries.length - 1].text.trim() !== cleanPartial)
  ) {
    const meta = inspectJsonlLineMeta(cleanPartial);
    entries.push({
      lineNumber: entries.length + 1,
      text: cleanPartial,
      op: meta.op,
      entityType: meta.entityType,
      entityId: meta.entityId,
      isPartial: true,
    });
  }

  return {
    rawText: entries.map((e) => e.text).join('\n'),
    lines: entries,
    totalLines: entries.length,
  };
}
