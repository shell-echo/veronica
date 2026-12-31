import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { SandboxInteractionPolicyCard } from '@/components/admin/SandboxInteractionPolicyCard';

interface SandboxConnRecord {
  connection_id: string;
  version: number;
  adapter_kind: string;
  guarantee_tier: string;
  endpoint_fencing_proven: boolean;
  approved_profiles: string[];
  state: string;
  health_status: string;
}

export function TenantSandboxConnectionsPanel({
  csrf,
  canManage,
}: {
  csrf: string;
  canManage: boolean;
}) {
  const { t } = useI18n();
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const setError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [sandboxEnabled, setSandboxEnabled] = useState(true);
  const [connections, setConnections] = useState<SandboxConnRecord[]>([]);
  const [secrets, setSecrets] = useState<
    Array<{ logical_secret_id: string; service_identity: string; purpose: string }>
  >([]);
  const [form, setForm] = useState({
    connection_id: '',
    adapter_kind: 'neutral_http',
    endpoint_url: '',
    logical_secret_id: '',
    approved_profiles: ['workspace', 'exec'],
  });

  const loadConnections = useCallback(async () => {
    setLoading(true);
    setError(null);
    const [connRes, secRes] = await Promise.all([
      apiJson<{ sandbox_enabled?: boolean; connections?: SandboxConnRecord[] }>(
        '/api/tenant/sandbox/connections',
      ),
      canManage
        ? apiJson<{
            secrets?: Array<{ logical_secret_id: string; service_identity: string; purpose: string }>;
          }>('/api/tenant/sandbox/secrets')
        : Promise.resolve({ ok: false, status: 403, data: {} as { secrets?: [] }, error: undefined }),
    ]);
    setLoading(false);
    if (!connRes.ok) {
      setError(connRes.error || t('capabilities.loadError'));
      return;
    }
    setSandboxEnabled(connRes.data.sandbox_enabled !== false);
    setConnections(connRes.data.connections ?? []);
    if (secRes.ok) {
      setSecrets(secRes.data.secrets ?? []);
    }
  }, [canManage, setError, t]);

  useEffect(() => {
    void loadConnections();
  }, [loadConnections]);

  const handleCreateDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!canManage || !form.connection_id.trim() || !form.endpoint_url.trim()) return;
    setBusy('create');
    setError(null);
    const res = await apiJson('/api/tenant/sandbox/connections', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        connection_id: form.connection_id.trim(),
        adapter_kind: form.adapter_kind,
        endpoint_url: form.endpoint_url.trim(),
        logical_secret_id: form.logical_secret_id.trim() || null,
        approved_profiles: form.approved_profiles,
      },
    });
    setBusy(null);
    if (!res.ok) {
      setError(`${t('capabilities.sandboxes.saveFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(t('capabilities.sandboxes.savedDraft'));
    setForm({
      connection_id: '',
      adapter_kind: 'neutral_http',
      endpoint_url: '',
      logical_secret_id: '',
      approved_profiles: ['workspace', 'exec'],
    });
    await loadConnections();
  };

  const handleProbe = async (connectionId: string) => {
    setBusy(`probe:${connectionId}`);
    setError(null);
    const res = await apiJson<{ ctk_report?: { all_required_passed?: boolean; error?: string } }>(
      `/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/probe`,
      { method: 'POST', csrfToken: csrf, body: { apply_ctk_evidence: true } },
    );
    setBusy(null);
    if (!res.ok) {
      setError(`${t('capabilities.sandboxes.probeFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    if (res.data.ctk_report?.all_required_passed) {
      toast.success(t('capabilities.sandboxes.probePassed', { id: connectionId }));
    } else {
      const msg = `${t('capabilities.sandboxes.probeIncomplete', { id: connectionId })}: ${res.data.ctk_report?.error ?? ''}`;
      toast.warning(msg);
    }
    await loadConnections();
  };

  const handleTransition = async (connectionId: string, state: string, expectedVersion: number) => {
    setBusy(`state:${connectionId}`);
    setError(null);
    const res = await apiJson(`/api/tenant/sandbox/connections/${encodeURIComponent(connectionId)}/state`, {
      method: 'POST',
      csrfToken: csrf,
      body: { state, expected_version: expectedVersion, tenant_explicit_grant: true },
    });
    setBusy(null);
    if (!res.ok) {
      setError(`${t('capabilities.sandboxes.stateFailed')} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(t('capabilities.sandboxes.stateUpdated', { id: connectionId, state }));
    await loadConnections();
  };

  return (
    <div className="space-y-5">
      {!sandboxEnabled && (
        <Alert className="border-amber-500/30 bg-amber-500/5 text-amber-800 dark:text-amber-200">
          <AlertDescription>{t('capabilities.sandboxDisabledBanner')}</AlertDescription>
        </Alert>
      )}

      {sandboxEnabled && <SandboxInteractionPolicyCard csrf={csrf} canManage={canManage} />}

      {canManage && sandboxEnabled && (
        <Card>
          <CardHeader className="pb-3">
            <div className="min-w-0">
              <CardTitle className="text-sm">{t('capabilities.sandboxes.addConnection')}</CardTitle>
              <CardDescription className="text-xs">{t('capabilities.sandboxes.connectionsDesc')}</CardDescription>
            </div>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleCreateDraft(e)} className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldId')}</Label>
                <Input
                  required
                  value={form.connection_id}
                  onChange={(e) => setForm((f) => ({ ...f, connection_id: e.target.value }))}
                  placeholder="k8s-sandbox-prod"
                  className="h-8 font-mono text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldAdapter')}</Label>
                <NativeSelect
                  value={form.adapter_kind}
                  onChange={(e) => setForm((f) => ({ ...f, adapter_kind: e.target.value }))}
                  className="h-8 w-full text-xs"
                >
                  <option value="neutral_http">Neutral HTTP Sandbox</option>
                  <option value="shell_echo_provider">Shell Echo Provider</option>
                </NativeSelect>
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldEndpoint')}</Label>
                <Input
                  required
                  value={form.endpoint_url}
                  onChange={(e) => setForm((f) => ({ ...f, endpoint_url: e.target.value }))}
                  placeholder="https://sandbox.example.com"
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{t('capabilities.sandboxes.fieldSecret')}</Label>
                {secrets.length > 0 ? (
                  <NativeSelect
                    value={form.logical_secret_id}
                    onChange={(e) => setForm((f) => ({ ...f, logical_secret_id: e.target.value }))}
                    className="h-8 w-full text-xs"
                  >
                    <option value="">{t('capabilities.sandboxes.noSecret')}</option>
                    {secrets
                      .filter((s) => s.purpose === 'sandbox_api')
                      .map((s) => (
                        <option key={s.logical_secret_id} value={s.logical_secret_id}>
                          {s.logical_secret_id} ({s.service_identity})
                        </option>
                      ))}
                  </NativeSelect>
                ) : (
                  <Input
                    value={form.logical_secret_id}
                    onChange={(e) => setForm((f) => ({ ...f, logical_secret_id: e.target.value }))}
                    placeholder="logical-secret-id (optional)"
                    className="h-8 text-xs"
                  />
                )}
              </div>
              <div className="flex justify-end sm:col-span-2">
                <Button type="submit" size="sm" disabled={busy !== null}>
                  {t('capabilities.sandboxes.saveDraftBtn')}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-muted-foreground">
          {t('capabilities.sandboxes.connectionsHeading')} ({connections.length})
        </span>
        <Button type="button" size="xs" variant="outline" disabled={loading} onClick={() => void loadConnections()}>
          <RefreshCw className={loading ? 'size-3 animate-spin' : 'size-3'} />
        </Button>
      </div>

      {connections.length === 0 ? (
        <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
          {t('capabilities.empty')}
        </div>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {connections.map((conn) => (
            <Card key={conn.connection_id} className="min-w-0 overflow-hidden">
              <CardHeader className="pb-2">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <CardTitle className="truncate text-sm">{conn.connection_id}</CardTitle>
                    <div className="truncate font-mono text-[11px] text-muted-foreground tabular-nums">
                      {conn.adapter_kind} · {conn.guarantee_tier} · v{conn.version}
                    </div>
                  </div>
                  <Badge
                    variant={
                      conn.state === 'active'
                        ? 'success'
                        : conn.state === 'draining' || conn.state === 'draft'
                          ? 'warning'
                          : 'outline'
                    }
                    className="shrink-0"
                  >
                    {conn.state}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-1.5 text-[11px]">
                  <Badge variant="secondary">health: {conn.health_status}</Badge>
                  <Badge variant="outline">
                    {conn.endpoint_fencing_proven
                      ? t('capabilities.sandboxes.fencingProven')
                      : t('capabilities.sandboxes.fencingUnproven')}
                  </Badge>
                </div>
                {canManage && (
                  <div className="flex flex-wrap gap-1.5 border-t pt-2.5">
                    <Button
                      type="button"
                      size="xs"
                      variant="outline"
                      disabled={busy !== null}
                      onClick={() => void handleProbe(conn.connection_id)}
                    >
                      {t('capabilities.sandboxes.probeBtn')}
                    </Button>
                    {conn.state !== 'active' && (
                      <Button
                        type="button"
                        size="xs"
                        disabled={busy !== null || !conn.endpoint_fencing_proven}
                        onClick={() => void handleTransition(conn.connection_id, 'active', conn.version)}
                      >
                        {t('capabilities.sandboxes.activateBtn')}
                      </Button>
                    )}
                    {conn.state === 'active' && (
                      <Button
                        type="button"
                        size="xs"
                        variant="outline"
                        disabled={busy !== null}
                        onClick={() => void handleTransition(conn.connection_id, 'draining', conn.version)}
                      >
                        {t('capabilities.sandboxes.drainBtn')}
                      </Button>
                    )}
                    {conn.state !== 'disabled' && conn.state !== 'archived' && (
                      <Button
                        type="button"
                        size="xs"
                        variant="ghost"
                        disabled={busy !== null}
                        onClick={() => void handleTransition(conn.connection_id, 'disabled', conn.version)}
                      >
                        {t('common.disable')}
                      </Button>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
