'use client';

import React, { useCallback, useEffect, useState } from 'react';
import {
  Cpu,
  Globe,
  Plus,
  RefreshCw,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import { apiJson } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  AdminSectionIcon,
  GovernedModuleIcon,
  StatusBadgeIcon,
} from '@/components/ui/semanticIcons';
import { Switch } from '@/components/ui/switch';

interface ExternalMcpServerSummary {
  server_id: string;
  display_name: string;
  endpoint: string;
  enabled: boolean;
  require_read_only: boolean;
  allowed_tools_count: number;
  denied_tools_count: number;
  has_auth: boolean;
}

interface AgentCapabilityDiagnostics {
  tenant_id?: string;
  capabilities?: {
    subagent_delegation?: {
      available?: boolean;
      postgres_supported?: boolean;
      supports_tool_enabled_profiles?: boolean;
      max_parallel_subagents?: number;
    };
    external_mcp?: {
      available?: boolean;
      registered_servers?: number;
      enabled_servers?: number;
      deferred_loading_supported?: boolean;
    };
    long_term_memory?: {
      available?: boolean;
      backend?: string;
    };
    sandbox?: {
      configured?: boolean;
      provider?: string;
    };
  };
}

export function ExternalMcpServersPanel({
  csrf,
  canManage,
}: {
  csrf: string;
  canManage: boolean;
}) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const [servers, setServers] = useState<ExternalMcpServerSummary[]>([]);
  const [diagnostics, setDiagnostics] = useState<AgentCapabilityDiagnostics | null>(null);
  const [diagError, setDiagError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [removingId, setRemovingId] = useState<string | null>(null);

  const [serverId, setServerId] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [endpointUrl, setEndpointUrl] = useState('');
  const [requireReadOnly, setRequireReadOnly] = useState(true);
  const [authHeaderName, setAuthHeaderName] = useState('Authorization');
  const [authToken, setAuthToken] = useState('');

  const loadAll = useCallback(async () => {
    setLoading(true);
    const [srvRes, diagRes] = await Promise.all([
      apiJson<{ servers?: ExternalMcpServerSummary[] }>('/api/tenant/agent/mcp-servers'),
      apiJson<AgentCapabilityDiagnostics>('/api/tenant/agent/capabilities/diagnostics'),
    ]);
    setLoading(false);
    if (srvRes.ok) {
      setServers(Array.isArray(srvRes.data.servers) ? srvRes.data.servers : []);
    } else if (srvRes.status !== 403) {
      toast.error(srvRes.error || (zh ? '加载外部 MCP 服务器列表失败' : 'Failed to load external MCP servers'));
    }
    if (diagRes.ok) {
      setDiagnostics(diagRes.data);
      setDiagError(null);
    } else {
      setDiagnostics(null);
      setDiagError(diagRes.error || `HTTP ${diagRes.status}`);
    }
  }, [zh]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    const sid = serverId.trim().toLowerCase();
    const url = endpointUrl.trim();
    if (!sid || !url) {
      toast.error(zh ? '请填写服务器 ID 与 HTTPS 端点地址' : 'Please provide Server ID and HTTPS endpoint URL');
      return;
    }
    if (sid.includes('_')) {
      toast.error(zh ? '服务器 ID 仅允许小写字母、数字和连字符（禁止下划线）' : 'Server ID allows lowercase letters, digits, and hyphens only (no underscores)');
      return;
    }
    setSubmitting(true);
    const res = await apiJson<{ server?: ExternalMcpServerSummary }>('/api/tenant/agent/mcp-servers', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        server_id: sid,
        display_name: displayName.trim() || sid,
        endpoint_url: url,
        require_read_only: requireReadOnly,
        ...(authToken.trim()
          ? {
              auth_header_name: authHeaderName.trim() || 'Authorization',
              auth_token: authToken.trim(),
            }
          : {}),
      },
    });
    setSubmitting(false);
    if (!res.ok) {
      toast.error(res.error || (zh ? '注册外部 MCP 服务器失败' : 'Failed to register external MCP server'));
      return;
    }
    toast.success(zh ? `已注册外部 MCP 服务器 ${sid}` : `Registered external MCP server ${sid}`);
    setServerId('');
    setDisplayName('');
    setEndpointUrl('');
    setAuthToken('');
    void loadAll();
  };

  const handleUnregister = async (sid: string) => {
    setRemovingId(sid);
    const res = await apiJson(`/api/tenant/agent/mcp-servers/${encodeURIComponent(sid)}`, {
      method: 'DELETE',
      csrfToken: csrf,
    });
    setRemovingId(null);
    if (!res.ok) {
      toast.error(res.error || (zh ? '注销外部 MCP 服务器失败' : 'Failed to unregister external MCP server'));
      return;
    }
    toast.success(zh ? `已注销 ${sid}` : `Unregistered ${sid}`);
    void loadAll();
  };

  const caps = diagnostics?.capabilities;

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex min-w-0 items-start gap-2.5">
              <AdminSectionIcon section="security" badged size="sm" />
              <div className="min-w-0">
                <CardTitle className="text-sm">
                  {zh ? 'Agent 核心能力就绪诊断' : 'Agent Core Capability Diagnostics'}
                </CardTitle>
                <CardDescription className="mt-1 text-xs">
                  {zh
                    ? '实时检测并行子代理、受治理外部 MCP 延迟加载与隔离长期记忆底座状态。'
                    : 'Live readiness status for parallel subagents, deferred external MCP loading, and isolated long-term memory.'}
                </CardDescription>
              </div>
            </div>
            <Button type="button" variant="outline" size="xs" onClick={() => void loadAll()} disabled={loading}>
              <RefreshCw className={cn('mr-1 size-3 shrink-0', loading && 'animate-spin')} />
              {zh ? '刷新' : 'Refresh'}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {diagError ? (
            <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              {zh
                ? `无法读取能力诊断接口（${diagError}），以下状态暂不可用。`
                : `Capability diagnostics unavailable (${diagError}).`}
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              <div className="rounded-lg border bg-muted/20 p-3">
                <div className="flex items-center justify-between gap-2 text-xs font-medium">
                  <span className="flex min-w-0 items-center gap-1.5">
                    <Cpu className="size-3.5 shrink-0 text-indigo-500" />
                    <span className="truncate">{zh ? '并行只读子代理' : 'Parallel Subagents'}</span>
                  </span>
                  <Badge variant={caps?.subagent_delegation?.available ? 'success' : 'secondary'} className="text-[10px]">
                    <StatusBadgeIcon
                      status={caps?.subagent_delegation?.available ? 'ready' : 'disabled'}
                      className="size-3 shrink-0"
                    />
                    {caps?.subagent_delegation?.available ? (zh ? '就绪' : 'Ready') : (zh ? '未启用' : 'Off')}
                  </Badge>
                </div>
                <p className="mt-1.5 text-[11px] text-muted-foreground">
                  {zh
                    ? `最大并发 ${caps?.subagent_delegation?.max_parallel_subagents ?? 3} · 支持 SQLite & PostgreSQL`
                    : `Max ${caps?.subagent_delegation?.max_parallel_subagents ?? 3} concurrent · SQLite & PostgreSQL`}
                </p>
              </div>

              <div className="rounded-lg border bg-muted/20 p-3">
                <div className="flex items-center justify-between gap-2 text-xs font-medium">
                  <span className="flex min-w-0 items-center gap-1.5">
                    <Globe className="size-3.5 shrink-0 text-emerald-500" />
                    <span className="truncate">{zh ? '外部 MCP 延迟加载' : 'Deferred External MCP'}</span>
                  </span>
                  <Badge variant="outline" className="text-[10px] tabular-nums">
                    <StatusBadgeIcon
                      status={(caps?.external_mcp?.registered_servers ?? servers.length) > 0 ? 'active' : 'discoverable'}
                      className="size-3 shrink-0"
                    />
                    {caps?.external_mcp?.registered_servers ?? servers.length} {zh ? '台' : 'servers'}
                  </Badge>
                </div>
                <p className="mt-1.5 text-[11px] text-muted-foreground">
                  {caps?.external_mcp?.deferred_loading_supported
                    ? (zh
                        ? '首轮仅暴露 tool_search，按需激活并强制 SSRF / 只读门禁'
                        : 'Exposes compact tool_search upfront with SSRF & read-only enforcement')
                    : (zh ? '外部 MCP 延迟加载状态未知' : 'Deferred MCP status unknown')}
                </p>
              </div>

              <div className="rounded-lg border bg-muted/20 p-3">
                <div className="flex items-center justify-between gap-2 text-xs font-medium">
                  <span className="flex min-w-0 items-center gap-1.5">
                    <ShieldCheck className="size-3.5 shrink-0 text-violet-500" />
                    <span className="truncate">{zh ? '隔离长期记忆' : 'Isolated Long-Term Memory'}</span>
                  </span>
                  <Badge variant={caps?.long_term_memory?.available ? 'success' : 'secondary'} className="text-[10px]">
                    <StatusBadgeIcon
                      status={caps?.long_term_memory?.available ? 'ready' : 'disabled'}
                      className="size-3 shrink-0"
                    />
                    {caps?.long_term_memory?.backend || (caps?.long_term_memory?.available ? 'ready' : 'off')}
                  </Badge>
                </div>
                <p className="mt-1.5 text-[11px] text-muted-foreground">
                  {zh
                    ? '租户/主体/项目三层隔离 · 秘钥阻断 · 不可逆擦除墓碑'
                    : 'Tenant/principal/project isolated · secret blocking · erasure tombstones'}
                </p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-3">
          <div className="flex min-w-0 items-start gap-2.5">
            <AdminSectionIcon section="mcp" badged size="sm" />
            <div className="min-w-0">
              <CardTitle className="text-sm">
                {zh ? '受治理外部 MCP 服务器（Streamable HTTP）' : 'Governed External MCP Servers (Streamable HTTP)'}
              </CardTitle>
              <CardDescription className="text-xs">
                {zh
                  ? '通过 HTTPS + Pinned Egress 策略安全接入外部只读工具。所有认证令牌仅存内存且绝不回显。'
                  : 'Connect external MCP tool servers over HTTPS with SSRF-pinned egress. Auth tokens are write-only and never echoed.'}
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {servers.length === 0 ? (
            <div className="rounded-lg border border-dashed py-6 text-center text-xs text-muted-foreground">
              {zh ? '当前租户尚未注册外部 MCP 服务器。' : 'No external MCP servers registered for this tenant yet.'}
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {servers.map((srv) => (
                <div key={srv.server_id} className="min-w-0 rounded-lg border bg-card p-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex min-w-0 flex-1 items-start gap-2.5">
                      <GovernedModuleIcon
                        moduleId={`mcp.${srv.server_id}`}
                        sourceKind="mcp_projection"
                        badged
                        size="sm"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-1.5">
                          <span className="truncate font-mono text-xs font-semibold">{srv.server_id}</span>
                          {srv.display_name && srv.display_name !== srv.server_id && (
                            <span className="truncate text-xs text-muted-foreground">({srv.display_name})</span>
                          )}
                        </div>
                        <p className="mt-1 truncate font-mono text-[11px] text-muted-foreground">{srv.endpoint}</p>
                      </div>
                    </div>
                    {canManage && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        className="h-7 px-2 text-destructive hover:bg-destructive/10"
                        disabled={removingId === srv.server_id}
                        onClick={() => void handleUnregister(srv.server_id)}
                      >
                        <Trash2 className="size-3.5 shrink-0" />
                      </Button>
                    )}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    <Badge variant={srv.enabled ? 'success' : 'secondary'} className="text-[10px]">
                      <StatusBadgeIcon status={srv.enabled ? 'enabled' : 'disabled'} className="size-3 shrink-0" />
                      {srv.enabled ? (zh ? '已启用' : 'Enabled') : (zh ? '已停用' : 'Disabled')}
                    </Badge>
                    <Badge variant={srv.require_read_only ? 'outline' : 'warning'} className="text-[10px]">
                      <StatusBadgeIcon
                        status={srv.require_read_only ? 'verified' : 'warning'}
                        className="size-3 shrink-0"
                      />
                      {srv.require_read_only ? (zh ? '强制只读' : 'Read-Only Enforced') : (zh ? '允许写操作' : 'Write Allowed')}
                    </Badge>
                    {srv.has_auth && (
                      <Badge variant="secondary" className="text-[10px]">
                        <StatusBadgeIcon status="approved" className="size-3 shrink-0" />
                        {zh ? '已配置认证' : 'Auth Configured'}
                      </Badge>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {canManage && (
            <form onSubmit={handleRegister} className="space-y-3 rounded-lg border bg-muted/20 p-3.5">
              <div className="text-xs font-semibold">
                {zh ? '注册外部 MCP 服务器' : 'Register External MCP Server'}
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label className="text-xs">{zh ? '服务器 ID（仅小写字母/数字/连字符）' : 'Server ID (lowercase, digits, hyphens)'}</Label>
                  <Input
                    value={serverId}
                    onChange={(e) => setServerId(e.target.value)}
                    placeholder="erp-docs"
                    className="h-8 font-mono text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">{zh ? '显示名称（可选）' : 'Display Name (optional)'}</Label>
                  <Input
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder={zh ? '企业知识库 MCP' : 'Enterprise Docs MCP'}
                    className="h-8 text-xs"
                  />
                </div>
              </div>
              <div className="space-y-1">
                <Label className="text-xs">{zh ? 'HTTPS 端点地址（强制防 SSRF / 禁止内嵌凭据）' : 'HTTPS Endpoint URL (SSRF-pinned, no embedded creds)'}</Label>
                <Input
                  value={endpointUrl}
                  onChange={(e) => setEndpointUrl(e.target.value)}
                  placeholder="https://mcp.example.com/v1"
                  className="h-8 font-mono text-xs"
                />
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label className="text-xs">{zh ? '认证请求头（可选）' : 'Auth Header Name (optional)'}</Label>
                  <Input
                    value={authHeaderName}
                    onChange={(e) => setAuthHeaderName(e.target.value)}
                    placeholder="Authorization"
                    className="h-8 font-mono text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label className="text-xs">{zh ? '认证令牌（只写，不回显）' : 'Auth Token (write-only, never echoed)'}</Label>
                  <Input
                    type="password"
                    value={authToken}
                    onChange={(e) => setAuthToken(e.target.value)}
                    placeholder="Bearer …"
                    className="h-8 font-mono text-xs"
                    autoComplete="off"
                  />
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <div className="flex items-center gap-2">
                  <Switch checked={requireReadOnly} onCheckedChange={setRequireReadOnly} id="mcp-ro-switch" />
                  <Label htmlFor="mcp-ro-switch" className="cursor-pointer text-xs">
                    {zh ? '默认强制只读工具（拦截破坏性操作）' : 'Require read-only tool annotations (recommended)'}
                  </Label>
                </div>
                <Button type="submit" size="sm" disabled={submitting} className="gap-1.5">
                  <Plus className="size-3.5" />
                  {submitting ? (zh ? '注册中…' : 'Registering…') : (zh ? '注册服务器' : 'Register Server')}
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
