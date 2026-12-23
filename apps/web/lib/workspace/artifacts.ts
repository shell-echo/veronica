export interface Delivery {
  delivery_id: string;
  alias?: string;
  visual_passed?: boolean | null;
  artifact_id: string;
  revision_id: string;
  receipt?: {
    alias: string; execution_id: string; tool_call_id: string; input_digest: string;
    output_digest: string; revision_id: string; operation: string; rule_version: string; exit_code: number;
  };
  sha256: string;
  entry_id: string;
  path?: string;
  assets?: { asset_id: string; relative: string; media_type: string; sha256: string; byte_length: number }[];
  filename: string;
  title?: string;
  description?: string;
  byte_length: number;
  media_type: string;
  representation: string;
  expires: number;
  status: 'available' | 'pending_scan' | 'rejected' | 'revoked' | 'source_changed';
  acceptance: 'passed' | 'failed';
}

export interface Catalog {
  version: number;
  active_leaf_id: string | null;
  artifacts: Delivery[];
}

export function deliveryPath(sid: string, revision?: string, kind?: 'content' | 'preview') {
  const root = '/api/tenant/agent/sessions/' + encodeURIComponent(sid) + '/artifacts';
  return revision ? root + '/' + encodeURIComponent(revision) + (kind ? '/' + kind : '') : root;
}

export function currentDeliveries(catalog: Catalog, version: number, leaf: string | null, entries: Set<string>) {
  if (catalog.version !== version || catalog.active_leaf_id !== leaf || !Array.isArray(catalog.artifacts)) return [];
  const unique = new Map<string, Delivery>();
  for (const row of catalog.artifacts) {
    if (row.delivery_id && row.revision_id && entries.has(row.entry_id)) unique.set(row.delivery_id, row);
  }
  return Array.from(unique.values());
}

// A lost response can mean the server already committed a different branch.
export async function reconcileBranch(
  reply: { ok: boolean; status: number },
  invalidate: () => void,
  reload: () => Promise<void>,
) {
  if (reply.ok || reply.status === 409 || reply.status === 0 || reply.status >= 500) {
    invalidate();
    await reload();
  }
  return reply.ok;
}

export async function readSnapshot<T>(read: () => Promise<T>, stale: () => boolean) {
  try {
    return await read();
  } catch {
    if (stale()) return null;
    return read().catch(() => null);
  }
}

export function deliveryReceipt(file: Delivery) {
  const receipt = file.receipt;
  return receipt && receipt.revision_id === file.revision_id && receipt.output_digest === file.sha256
    && receipt.execution_id && receipt.tool_call_id && receipt.input_digest && receipt.rule_version
    && /^\[r[1-9]\d*\]$/.test(receipt.alias) ? receipt : null;
}

export function deliveryStates(file: Delivery, now = Date.now()) {
  return {
    generated: Boolean(file.revision_id),
    structural: file.acceptance === 'passed',
    visual: file.visual_passed ?? null,
    downloadable: file.status === 'available' && file.acceptance === 'passed' && file.expires * 1000 > now,
  };
}
