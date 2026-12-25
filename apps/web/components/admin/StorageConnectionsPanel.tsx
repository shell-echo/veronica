'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Cloud,
  HardDrive,
  Plus,
  RefreshCw,
  ShieldCheck,
} from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { NativeSelect } from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import type { StorageAllowedOperation, StorageBackendKind, StorageConnectionRecord } from '@/lib/preview/contract';
import { listStorageConnections } from '@/lib/preview/api';

interface StorageConnWithMeta extends StorageConnectionRecord {
  last_probe?: {
    ok?: boolean;
    latency_ms?: number;
    error?: string | null;
    checked_at?: number;
  } | null;
}

export function StorageConnectionsPanel({ csrf, canManage }: { csrf: string; canManage: boolean }) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const [items, setItems] = useState<StorageConnWithMeta[]>([]);
  const [secrets, setSecrets] = useState<Array<{ logical_secret_id: string; service_identity: string; purpose: string }>>([]);
  const [effectiveManage, setEffectiveManage] = useState(canManage);
  const [loading, setLoading] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Registration form
  const [connId, setConnId] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [backendKind, setBackendKind] = useState<StorageBackendKind>('object_storage');
  const [provider, setProvider] = useState('s3');
  const [secretId, setSecretId] = useState('');
  const [endpointUrl, setEndpointUrl] = useState('https://s3.example.internal');
  const [region, setRegion] = useState('us-east-1');
  const [buckets, setBuckets] = useState('tenant-docs');
  const [prefixes, setPrefixes] = useState('shared');
  const [mountRootId, setMountRootId] = useState('tenant-nfs-root');
  const [subpaths, setSubpaths] = useState('projects');
  const [allowRead, setAllowRead] = useState(true);
  const [allowOverwrite, setAllowOverwrite] = useState(false);
  const [allowCreateCopy, setAllowCreateCopy] = useState(true);
  const [allowPrivate, setAllowPrivate] = useState(false);
  const [supportsCondWrite, setSupportsCondWrite] = useState(true);

  const loadConnections = useCallback(async () => {
    setLoading(true);
    setError(null);
    const res = await listStorageConnections(false);
    setLoading(false);
    if (!res.ok) {
      setError(res.error || (zh ? '加载存储连接失败' : 'Failed to load storage connections'));
      return;
    }
    setItems((res.data.items ?? []) as StorageConnWithMeta[]);
    setSecrets(res.data.secrets ?? []);
    setEffectiveManage(Boolean(canManage && res.data.can_manage));
  }, [canManage, zh]);

  useEffect(() => {
    void loadConnections();
  }, [loadConnections]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!effectiveManage) return;
    setError(null);
    setNotice(null);

    const ops: StorageAllowedOperation[] = [];
    if (allowRead) ops.push('read');
    if (allowOverwrite) ops.push('overwrite');
    if (allowCreateCopy) ops.push('create_copy');
    if (ops.length === 0) {
      setError(zh ? '至少选择一项允许操作' : 'Select at least one allowed operation');
      return;
    }

    const body: Record<string, unknown> = {
      connection_id: connId.trim(),
      display_name: displayName.trim() || connId.trim(),
      backend_kind: backendKind,
      provider,
      logical_secret_id: secretId.trim() || null,
      allowed_operations: ops,
      reason: 'admin-console-register',
    };
    if (backendKind === 'object_storage') {
      body.endpoint_url = endpointUrl.trim();
      body.region = region.trim() || 'us-east-1';
      body.allowed_buckets = buckets
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      body.allowed_prefixes = prefixes
        .split(',')
        .map((s) => s.trim())
        .filter((s) => s.length > 0);
      if ((body.allowed_prefixes as string[]).length === 0) body.allowed_prefixes = [''];
      body.allow_private_endpoint = allowPrivate;
      body.supports_conditional_write = supportsCondWrite;
    } else {
      body.mount_root_id = mountRootId.trim();
      body.allowed_subpaths = subpaths
        .split(',')
        .map((s) => s.trim())
        .filter((s) => s.length > 0);
      if ((body.allowed_subpaths as string[]).length === 0) body.allowed_subpaths = [''];
      body.supports_atomic_replace = supportsCondWrite;
      body.supports_exclusive_lock = supportsCondWrite;
    }

    const res = await apiJson('/api/tenant/storage/connections', {
      method: 'POST',
      csrfToken: csrf,
      body,
    });
    if (!res.ok) {
      setError(`${zh ? '注册连接失败' : 'Create failed'} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    setConnId('');
    setDisplayName('');
    toast.success(zh ? '存储连接已注册为草稿，请执行预检探活后再启用。' : 'Connection registered in draft state. Probe to verify before activating.');
    await loadConnections();
  };

  const handleProbe = async (id: string) => {
    setBusyId(id);
    setError(null);
    setNotice(null);
    const res = await apiJson<{ probe?: { ok?: boolean; error?: string | null; latency_ms?: number } }>(
      `/api/tenant/storage/connections/${encodeURIComponent(id)}/probe`,
      { method: 'POST', csrfToken: csrf, body: {} },
    );
    setBusyId(null);
    if (!res.ok) {
      setError(`${zh ? '探活失败' : 'Probe failed'} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    const ok = res.data.probe?.ok;
    if (ok) {
      toast.success(
        zh
          ? `连接 ${id} 预检通过（${res.data.probe?.latency_ms ?? 0}ms），已进入 verified 状态。`
          : `Connection ${id} verified (${res.data.probe?.latency_ms ?? 0}ms).`,
      );
    } else {
      toast.warning(
        zh
          ? `连接 ${id} 预检未通过：${res.data.probe?.error ?? 'unreachable'}`
          : `Connection ${id} probe failed: ${res.data.probe?.error ?? 'unreachable'}`,
      );
    }
    await loadConnections();
  };

  const handleTransition = async (conn: StorageConnWithMeta, targetState: string) => {
    setBusyId(conn.connection_id);
    setError(null);
    setNotice(null);
    const res = await apiJson(`/api/tenant/storage/connections/${encodeURIComponent(conn.connection_id)}/transition`, {
      method: 'POST',
      csrfToken: csrf,
      body: {
        target_state: targetState,
        expected_version: conn.version,
        reason: `admin-transition-${targetState}`,
      },
    });
    setBusyId(null);
    if (!res.ok) {
      setError(`${zh ? '状态流转失败' : 'Transition failed'} (${res.status}): ${res.error ?? ''}`);
      return;
    }
    toast.success(zh ? `连接 ${conn.connection_id} 已切换为 ${targetState}。` : `Connection ${conn.connection_id} transitioned to ${targetState}.`);
    await loadConnections();
  };

  return (
    <Card data-testid="storage-connections-panel">
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="space-y-1">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Cloud className="size-4 text-primary" />
              <span>{zh ? '对象存储与云文件系统连接治理' : 'Object Storage & Cloud FS Connections'}</span>
            </CardTitle>
            <CardDescription className="text-xs leading-relaxed">
              {zh
                ? '按租户注册受控 S3 / OSS / GCS / MinIO 与 NFS / EFS / CFS / 租户云盘连接。凭据仅通过逻辑密钥 ID（logical_secret_id）在服务端受控解析，绝不向浏览器下发桶密钥或宿主机路径。'
                : 'Register tenant-scoped S3/OSS/GCS/MinIO and NFS/EFS/CFS/Drive mounts. Credentials resolve server-side via logical_secret_id and are never sent to browsers.'}
            </CardDescription>
          </div>
          <Button type="button" variant="ghost" size="icon-sm" className="size-7" disabled={loading} onClick={() => void loadConnections()}>
            <RefreshCw className={cn('size-3.5', loading && 'animate-spin')} />
          </Button>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {error && (
          <Alert variant="destructive" className="py-2">
            <AlertCircle className="size-3.5" />
            <AlertDescription className="text-xs">{error}</AlertDescription>
          </Alert>
        )}
        {notice && (
          <Alert className="border-emerald-500/30 bg-emerald-500/10 py-2 text-emerald-700 dark:text-emerald-300">
            <CheckCircle2 className="size-3.5" />
            <AlertDescription className="text-xs">{notice}</AlertDescription>
          </Alert>
        )}

        {/* Existing Connections List */}
        <div className="space-y-2.5">
          {items.length === 0 ? (
            <div className="rounded-xl border border-dashed p-6 text-center text-xs text-muted-foreground">
              {zh ? '尚未配置外部对象存储或云文件系统连接。' : 'No external storage connections registered yet.'}
            </div>
          ) : (
            items.map((conn) => (
              <div key={conn.connection_id} className="space-y-2 rounded-xl border bg-muted/15 p-3.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    {conn.backend_kind === 'object_storage' ? (
                      <Cloud className="size-4 text-sky-500" />
                    ) : (
                      <HardDrive className="size-4 text-amber-500" />
                    )}
                    <span className="font-semibold">{conn.display_name}</span>
                    <span className="font-mono text-[10.5px] text-muted-foreground">{conn.connection_id}</span>
                    <Badge variant="outline" className="text-[10px] uppercase">
                      {conn.provider}
                    </Badge>
                    <Badge
                      variant={conn.state === 'active' ? 'default' : 'secondary'}
                      className="text-[10px] uppercase"
                    >
                      {conn.state}
                    </Badge>
                    <span className="font-mono text-[10px] text-muted-foreground">v{conn.version}</span>
                  </div>
                  {effectiveManage && (
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Button
                        type="button"
                        size="xs"
                        variant="outline"
                        className="h-6 gap-1 text-[10.5px]"
                        disabled={busyId === conn.connection_id}
                        onClick={() => void handleProbe(conn.connection_id)}
                      >
                        <Activity className="size-3" />
                        {zh ? '探活预检' : 'Probe'}
                      </Button>
                      {(conn.state === 'verified' || conn.state === 'draining') && (
                        <Button
                          type="button"
                          size="xs"
                          className="h-6 text-[10.5px]"
                          disabled={busyId === conn.connection_id}
                          onClick={() => void handleTransition(conn, 'active')}
                        >
                          {zh ? '启用' : 'Activate'}
                        </Button>
                      )}
                      {conn.state === 'active' && (
                        <>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            className="h-6 text-[10.5px]"
                            disabled={busyId === conn.connection_id}
                            onClick={() => void handleTransition(conn, 'draining')}
                          >
                            {zh ? '排空' : 'Drain'}
                          </Button>
                          <Button
                            type="button"
                            size="xs"
                            variant="outline"
                            className="h-6 text-[10.5px]"
                            disabled={busyId === conn.connection_id}
                            onClick={() => void handleTransition(conn, 'disabled')}
                          >
                            {zh ? '停用' : 'Disable'}
                          </Button>
                        </>
                      )}
                      {conn.state !== 'active' && conn.state !== 'archived' && (
                        <Button
                          type="button"
                          size="xs"
                          variant="ghost"
                          className="h-6 text-[10.5px] text-destructive"
                          disabled={busyId === conn.connection_id}
                          onClick={() => void handleTransition(conn, 'archived')}
                        >
                          {zh ? '归档' : 'Archive'}
                        </Button>
                      )}
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-x-4 gap-y-1 font-mono text-[10.5px] text-muted-foreground">
                  <span>ops: {conn.allowed_operations.join(', ')}</span>
                  {conn.logical_secret_id && <span>secret_ref: {conn.logical_secret_id}</span>}
                  {conn.backend_kind === 'object_storage' ? (
                    <>
                      <span>endpoint: {conn.endpoint_url}</span>
                      <span>buckets: {(conn.allowed_buckets ?? []).join(', ')}</span>
                      <span>prefixes: {(conn.allowed_prefixes ?? ['*']).map((p) => p || '*').join(', ')}</span>
                      <span>
                        cas_write: {conn.supports_conditional_write ? 'enabled' : 'disabled (save-as-only)'}
                      </span>
                    </>
                  ) : (
                    <>
                      <span>mount_root_id: {conn.mount_root_id}</span>
                      <span>subpaths: {(conn.allowed_subpaths ?? ['*']).map((p) => p || '*').join(', ')}</span>
                      <span>
                        atomic_write: {conn.supports_atomic_replace && conn.supports_exclusive_lock ? 'enabled' : 'disabled'}
                      </span>
                    </>
                  )}
                </div>

                {conn.last_probe && (
                  <div className="flex items-center gap-1.5 text-[10.5px] text-muted-foreground">
                    <ShieldCheck className={cn('size-3', conn.last_probe.ok ? 'text-emerald-500' : 'text-destructive')} />
                    <span>
                      {conn.last_probe.ok
                        ? zh
                          ? `最近探活通过 (${conn.last_probe.latency_ms ?? 0}ms)`
                          : `Last probe OK (${conn.last_probe.latency_ms ?? 0}ms)`
                        : zh
                          ? `最近探活失败：${conn.last_probe.error ?? 'error'}`
                          : `Last probe failed: ${conn.last_probe.error ?? 'error'}`}
                    </span>
                  </div>
                )}
              </div>
            ))
          )}
        </div>

        {/* Register New Connection Form */}
        {effectiveManage && (
          <form onSubmit={(e) => void handleCreate(e)} className="space-y-3 rounded-xl border bg-card p-4">
            <div className="text-xs font-semibold">{zh ? '注册新存储连接' : 'Register New Storage Connection'}</div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '连接 ID' : 'Connection ID'}</Label>
                <Input
                  required
                  value={connId}
                  onChange={(e) => setConnId(e.target.value)}
                  placeholder="corp-s3-docs"
                  className="h-8 font-mono text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '显示名称' : 'Display Name'}</Label>
                <Input
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder={zh ? '企业文档存储' : 'Enterprise Docs Bucket'}
                  className="h-8 text-xs"
                />
              </div>
              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '后端类型' : 'Backend Kind'}</Label>
                <NativeSelect
                  value={backendKind}
                  onChange={(e) => {
                    const next = e.target.value as StorageBackendKind;
                    setBackendKind(next);
                    setProvider(next === 'object_storage' ? 's3' : 'nfs');
                  }}
                  className="h-8 w-full text-xs"
                >
                  <option value="object_storage">{zh ? '对象存储 (S3/OSS/GCS/MinIO)' : 'Object Storage'}</option>
                  <option value="cloud_fs">{zh ? '云文件系统 (NFS/EFS/CFS/云盘)' : 'Cloud File System'}</option>
                </NativeSelect>
              </div>

              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '提供商' : 'Provider'}</Label>
                <NativeSelect value={provider} onChange={(e) => setProvider(e.target.value)} className="h-8 w-full text-xs">
                  {backendKind === 'object_storage' ? (
                    <>
                      <option value="s3">AWS S3</option>
                      <option value="oss">Aliyun OSS</option>
                      <option value="gcs">Google Cloud Storage</option>
                      <option value="minio">MinIO</option>
                      <option value="s3_compatible">S3 Compatible</option>
                    </>
                  ) : (
                    <>
                      <option value="nfs">NFS</option>
                      <option value="efs">AWS EFS</option>
                      <option value="cfs">Cloud File Storage (CFS)</option>
                      <option value="managed_drive">Managed Drive</option>
                    </>
                  )}
                </NativeSelect>
              </div>

              <div className="space-y-1">
                <Label className="text-[11px]">{zh ? '逻辑密钥 ID（logical_secret_id）' : 'Logical Secret ID'}</Label>
                <Input
                  value={secretId}
                  onChange={(e) => setSecretId(e.target.value)}
                  placeholder={secrets[0]?.logical_secret_id || 'sec-tenant-s3-prod'}
                  className="h-8 font-mono text-xs"
                />
              </div>

              {backendKind === 'object_storage' ? (
                <>
                  <div className="space-y-1">
                    <Label className="text-[11px]">{zh ? '受控端点 URL' : 'Endpoint URL'}</Label>
                    <Input
                      required
                      value={endpointUrl}
                      onChange={(e) => setEndpointUrl(e.target.value)}
                      placeholder="https://s3.us-east-1.amazonaws.com"
                      className="h-8 font-mono text-xs"
                    />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-[11px]">{zh ? 'Region' : 'Region'}</Label>
                    <Input value={region} onChange={(e) => setRegion(e.target.value)} className="h-8 font-mono text-xs" />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-[11px]">{zh ? '允许桶白名单（逗号分隔）' : 'Allowed Buckets (CSV)'}</Label>
                    <Input required value={buckets} onChange={(e) => setBuckets(e.target.value)} className="h-8 font-mono text-xs" />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-[11px]">{zh ? '允许键前缀白名单' : 'Allowed Prefixes (CSV)'}</Label>
                    <Input value={prefixes} onChange={(e) => setPrefixes(e.target.value)} className="h-8 font-mono text-xs" />
                  </div>
                </>
              ) : (
                <>
                  <div className="space-y-1">
                    <Label className="text-[11px]">{zh ? '服务端挂载根 ID' : 'Server Mount Root ID'}</Label>
                    <Input required value={mountRootId} onChange={(e) => setMountRootId(e.target.value)} className="h-8 font-mono text-xs" />
                  </div>
                  <div className="space-y-1">
                    <Label className="text-[11px]">{zh ? '允许相对子目录白名单' : 'Allowed Subpaths (CSV)'}</Label>
                    <Input value={subpaths} onChange={(e) => setSubpaths(e.target.value)} className="h-8 font-mono text-xs" />
                  </div>
                </>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-4 pt-1 text-xs">
              <label className="flex items-center gap-1.5">
                <Switch checked={allowRead} onCheckedChange={(v) => setAllowRead(Boolean(v))} />
                <span>{zh ? '允许读取' : 'Read'}</span>
              </label>
              <label className="flex items-center gap-1.5">
                <Switch checked={allowOverwrite} onCheckedChange={(v) => setAllowOverwrite(Boolean(v))} />
                <span>{zh ? '允许 CAS 原地覆盖' : 'CAS Overwrite'}</span>
              </label>
              <label className="flex items-center gap-1.5">
                <Switch checked={allowCreateCopy} onCheckedChange={(v) => setAllowCreateCopy(Boolean(v))} />
                <span>{zh ? '允许新建另存' : 'Create Copy'}</span>
              </label>
              <label className="flex items-center gap-1.5">
                <Switch checked={supportsCondWrite} onCheckedChange={(v) => setSupportsCondWrite(Boolean(v))} />
                <span>{zh ? '后端支持原生条件/原子写' : 'Backend Supports Atomic/CAS Write'}</span>
              </label>
              {backendKind === 'object_storage' && (
                <label className="flex items-center gap-1.5">
                  <Switch checked={allowPrivate} onCheckedChange={(v) => setAllowPrivate(Boolean(v))} />
                  <span>{zh ? '显式批准私网端点（仍禁 IMDS）' : 'Approve Private Endpoint (IMDS always blocked)'}</span>
                </label>
              )}
            </div>

            <div className="flex justify-end">
              <Button type="submit" size="sm" className="h-8 gap-1.5 text-xs">
                <Plus className="size-3.5" />
                {zh ? '注册连接（草稿）' : 'Register Connection (Draft)'}
              </Button>
            </div>
          </form>
        )}
      </CardContent>
    </Card>
  );
}
