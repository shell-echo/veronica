'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Brain,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

interface LongTermMemoryRecord {
  tenant_id: string;
  principal_id: string;
  scope: 'principal' | 'project';
  project_id?: string;
  memory_key: string;
  category: 'preference' | 'deliverable_standard' | 'workspace_fact' | 'terminology';
  value: string;
  tags?: string[];
  updated_at?: number;
}

const MEMORY_CATEGORIES: Array<{
  value: LongTermMemoryRecord['category'];
  zh: string;
  en: string;
}> = [
  { value: 'preference', zh: '个人偏好', en: 'Preference' },
  { value: 'deliverable_standard', zh: '交付标准', en: 'Deliverable Standard' },
  { value: 'workspace_fact', zh: '工作区事实', en: 'Workspace Fact' },
  { value: 'terminology', zh: '术语规范', en: 'Terminology' },
];

export function AgentMemoryPopover({
  csrf,
  canExecute,
  projectId,
  projectName,
}: {
  csrf: string;
  canExecute: boolean;
  projectId?: string | null;
  projectName?: string | null;
}) {
  const { locale } = useI18n();
  const zh = locale === 'zh-CN';

  const [open, setOpen] = useState(false);
  const effProjectId = projectId && projectId.trim() ? projectId.trim() : '';
  const [itemsState, setItemsState] = useState<{ contextId: string; rows: LongTermMemoryRecord[] }>({
    contextId: effProjectId,
    rows: [],
  });
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [scopeFilter, setScopeFilter] = useState<'all' | 'principal' | 'project'>('all');
  const [showAddForm, setShowAddForm] = useState(false);
  const [confirmClearAll, setConfirmClearAll] = useState(false);

  const [newScope, setNewScope] = useState<'principal' | 'project'>('principal');
  const [newCategory, setNewCategory] = useState<LongTermMemoryRecord['category']>('deliverable_standard');
  const [newKey, setNewKey] = useState('');
  const [newValue, setNewValue] = useState('');

  // Render-layer isolation: never display previous project rows on the first render after a context switch.
  const items = itemsState.contextId === effProjectId ? itemsState.rows : [];
  const loadSeqRef = useRef(0);
  const loadAbortRef = useRef<AbortController | null>(null);
  const activeContextRef = useRef(effProjectId);
  activeContextRef.current = effProjectId;

  const loadMemories = useCallback(async () => {
    const reqProjectId = effProjectId;
    // Reject stale closures BEFORE mutating loadSeqRef or aborting the active context's in-flight request!
    if (activeContextRef.current !== reqProjectId) {
      return;
    }
    const seq = ++loadSeqRef.current;
    safeAbort(loadAbortRef.current);
    const ac = new AbortController();
    loadAbortRef.current = ac;

    setLoading(true);
    const params = new URLSearchParams();
    params.set('limit', '50');
    if (reqProjectId) params.set('project_id', reqProjectId);
    if (scopeFilter !== 'all') {
      if (scopeFilter === 'project' && !reqProjectId) {
        if (seq === loadSeqRef.current && activeContextRef.current === reqProjectId) {
          setItemsState({ contextId: reqProjectId, rows: [] });
          setLoading(false);
        }
        return;
      }
      params.set('scope', scopeFilter);
    }
    if (searchQuery.trim()) params.set('q', searchQuery.trim());
    const res = await apiJson<{ memories?: LongTermMemoryRecord[] }>(
      `/api/tenant/agent/memories?${params.toString()}`,
      { signal: ac.signal },
    );
    if (seq !== loadSeqRef.current || activeContextRef.current !== reqProjectId) {
      return;
    }
    setLoading(false);
    if (!res.ok) {
      if (res.errorKind !== 'abort') {
        setItemsState({ contextId: reqProjectId, rows: [] });
        toast.error(res.error || (zh ? '加载长期记忆失败' : 'Failed to load long-term memories'));
      }
      return;
    }
    setItemsState({
      contextId: reqProjectId,
      rows: Array.isArray(res.data.memories) ? res.data.memories : [],
    });
  }, [effProjectId, scopeFilter, searchQuery, zh]);

  useEffect(() => {
    // Immediately invalidate in-flight loads and reset transient UI state on project switch.
    loadSeqRef.current += 1;
    safeAbort(loadAbortRef.current);
    setLoading(false);
    setSaving(false);
    setItemsState({ contextId: effProjectId, rows: [] });
    setConfirmClearAll(false);
  }, [effProjectId]);

  useEffect(() => {
    if (!open) {
      loadSeqRef.current += 1;
      safeAbort(loadAbortRef.current);
      setLoading(false);
      setConfirmClearAll(false);
      return;
    }
    void loadMemories();
    return () => {
      safeAbort(loadAbortRef.current);
    };
  }, [open, loadMemories]);

  useEffect(() => {
    if (!effProjectId && newScope === 'project') {
      setNewScope('principal');
    }
    if (!effProjectId && scopeFilter === 'project') {
      setScopeFilter('all');
    }
  }, [effProjectId, newScope, scopeFilter]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    const opContextId = effProjectId;
    const k = newKey.trim().toLowerCase();
    const v = newValue.trim();
    if (!k || !v) {
      toast.error(zh ? '请填写记忆键名与内容' : 'Please provide both memory key and value');
      return;
    }
    setSaving(true);
    const res = await apiJson('/api/tenant/agent/memories', {
      method: 'POST',
      csrfToken: csrf,
      body: {
        scope: newScope,
        memory_key: k,
        category: newCategory,
        value: v,
        ...(newScope === 'project' && opContextId ? { project_id: opContextId } : {}),
      },
    });
    if (activeContextRef.current !== opContextId) {
      return;
    }
    setSaving(false);
    if (!res.ok) {
      toast.error(res.error || (zh ? '保存记忆失败（含密钥/凭据内容会被自动拦截）' : 'Failed to save memory (secrets are blocked)'));
      return;
    }
    toast.success(zh ? '已保存长期记忆' : 'Long-term memory saved');
    setNewKey('');
    setNewValue('');
    setShowAddForm(false);
    void loadMemories();
  };

  const handleDelete = async (item: LongTermMemoryRecord) => {
    const opContextId = effProjectId;
    const qs = item.scope === 'project' && item.project_id
      ? `?project_id=${encodeURIComponent(item.project_id)}`
      : '';
    const res = await apiJson(
      `/api/tenant/agent/memories/${encodeURIComponent(item.scope)}/${encodeURIComponent(item.memory_key)}${qs}`,
      { method: 'DELETE', csrfToken: csrf },
    );
    if (!res.ok) {
      toast.error(res.error || (zh ? '删除记忆失败' : 'Failed to delete memory'));
      return;
    }
    if (activeContextRef.current !== opContextId) {
      return;
    }
    setItemsState((prev) => {
      if (prev.contextId !== opContextId) return prev;
      return {
        contextId: prev.contextId,
        rows: prev.rows.filter(
          (m) => !(m.scope === item.scope && m.memory_key === item.memory_key && (m.project_id || '') === (item.project_id || '')),
        ),
      };
    });
  };

  const handleEraseAllPersonal = async () => {
    if (!confirmClearAll) {
      setConfirmClearAll(true);
      return;
    }
    const opContextId = effProjectId;
    const res = await apiJson<{ erased_count?: number }>('/api/tenant/agent/memories', {
      method: 'DELETE',
      csrfToken: csrf,
      body: { confirm_erase_all: true },
    });
    if (activeContextRef.current !== opContextId) {
      return;
    }
    setConfirmClearAll(false);
    if (!res.ok) {
      toast.error(res.error || (zh ? '清空个人记忆失败' : 'Failed to erase personal memories'));
      return;
    }
    toast.success(
      zh
        ? `已清空 ${res.data.erased_count ?? 0} 条个人长期记忆（项目记忆不受影响）`
        : `Cleared ${res.data.erased_count ?? 0} personal memories (project memories preserved)`,
    );
    void loadMemories();
  };

  const catLabel = (cat: string) => {
    const found = MEMORY_CATEGORIES.find((c) => c.value === cat);
    return found ? (zh ? found.zh : found.en) : cat;
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          className={cn(
            'inline-flex h-7 items-center gap-1.5 rounded-full border border-border/70 bg-background/80 px-2.5 text-[11px] font-medium text-muted-foreground transition-colors hover:border-border hover:bg-muted/60 hover:text-foreground',
            items.length > 0 && 'text-foreground',
          )}
          title={zh ? '管理个人与当前项目的隔离长期记忆' : 'Manage isolated personal & project long-term memories'}
        >
          <Brain className="size-3.5 text-violet-500" />
          <span className="hidden sm:inline">{zh ? '记忆' : 'Memory'}</span>
          {items.length > 0 && (
            <span className="rounded bg-violet-500/15 px-1 text-[10px] font-semibold tabular-nums text-violet-600 dark:text-violet-300">
              {items.length}
            </span>
          )}
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-[340px] p-3 sm:w-[390px]">
        <div className="space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <Brain className="size-4 text-violet-500" />
              <span className="text-xs font-semibold">{zh ? '隔离长期记忆' : 'Isolated Long-Term Memory'}</span>
            </div>
            <div className="flex items-center gap-1">
              {canExecute && (
                <Button
                  type="button"
                  size="xs"
                  variant={showAddForm ? 'secondary' : 'outline'}
                  className="h-6 gap-1 px-2 text-[10.5px]"
                  onClick={() => setShowAddForm((v) => !v)}
                >
                  <Plus className="size-3" />
                  {zh ? '新增' : 'Add'}
                </Button>
              )}
              <Button
                type="button"
                size="xs"
                variant="ghost"
                className="h-6 w-6 p-0"
                onClick={() => void loadMemories()}
                disabled={loading}
                title={zh ? '刷新' : 'Refresh'}
              >
                <RefreshCw className={cn('size-3', loading && 'animate-spin')} />
              </Button>
            </div>
          </div>

          <div className="flex items-center gap-1.5 rounded-md border border-border/60 bg-muted/30 px-2 py-1 text-[10.5px] text-muted-foreground">
            <ShieldCheck className="size-3.5 shrink-0 text-emerald-500" />
            <span>
              {zh
                ? '仅当前账号/项目可见，自动拦截密钥与凭据，绝不写入系统提示词。'
                : 'Isolated per account/project. Secrets are blocked automatically.'}
            </span>
          </div>

          <div className="flex items-center gap-1.5">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-2 top-1/2 size-3 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') void loadMemories();
                }}
                placeholder={zh ? '检索记忆关键词…' : 'Search memories…'}
                className="h-7 pl-6 text-[11px]"
              />
            </div>
            <div className="flex rounded-md border bg-muted/40 p-0.5 text-[10.5px]">
              {(['all', 'principal', 'project'] as const).map((sc) => {
                const disabled = sc === 'project' && !effProjectId;
                return (
                  <button
                    key={sc}
                    type="button"
                    disabled={disabled}
                    onClick={() => setScopeFilter(sc)}
                    className={cn(
                      'rounded px-1.5 py-0.5 transition-colors',
                      scopeFilter === sc ? 'bg-background font-medium text-foreground shadow-xs' : 'text-muted-foreground',
                      disabled && 'cursor-not-allowed opacity-40',
                    )}
                  >
                    {sc === 'all' ? (zh ? '全部' : 'All') : sc === 'principal' ? (zh ? '个人' : 'Personal') : (zh ? '项目' : 'Project')}
                  </button>
                );
              })}
            </div>
          </div>

          {showAddForm && canExecute && (
            <form onSubmit={handleSave} className="space-y-2 rounded-lg border bg-muted/20 p-2.5">
              <div className="grid grid-cols-2 gap-1.5">
                <select
                  value={newScope}
                  onChange={(e) => setNewScope(e.target.value as 'principal' | 'project')}
                  className="h-7 rounded-md border bg-background px-2 text-[11px]"
                >
                  <option value="principal">{zh ? '个人全局 (principal)' : 'Personal (principal)'}</option>
                  {effProjectId && (
                    <option value="project">
                      {zh ? `项目 (${projectName || effProjectId})` : `Project (${projectName || effProjectId})`}
                    </option>
                  )}
                </select>
                <select
                  value={newCategory}
                  onChange={(e) => setNewCategory(e.target.value as LongTermMemoryRecord['category'])}
                  className="h-7 rounded-md border bg-background px-2 text-[11px]"
                >
                  {MEMORY_CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>
                      {zh ? c.zh : c.en}
                    </option>
                  ))}
                </select>
              </div>
              <Input
                value={newKey}
                onChange={(e) => setNewKey(e.target.value)}
                placeholder={zh ? '键名（如 deck_style、currency_unit）' : 'Key (e.g. deck_style, currency_unit)'}
                className="h-7 font-mono text-[11px]"
              />
              <textarea
                value={newValue}
                onChange={(e) => setNewValue(e.target.value)}
                rows={2}
                placeholder={zh ? '例如：所有财务表金额单位使用人民币百万元，保留两位小数' : 'e.g. Report all financial figures in USD millions with 2 decimals'}
                className="w-full resize-none rounded-md border bg-background px-2 py-1.5 text-[11px] focus:outline-none focus:ring-1 focus:ring-ring"
              />
              <div className="flex justify-end gap-1.5">
                <Button type="button" size="xs" variant="ghost" onClick={() => setShowAddForm(false)}>
                  {zh ? '取消' : 'Cancel'}
                </Button>
                <Button type="submit" size="xs" disabled={saving}>
                  {saving ? (zh ? '保存中…' : 'Saving…') : (zh ? '保存记忆' : 'Save Memory')}
                </Button>
              </div>
            </form>
          )}

          <div className="max-h-60 space-y-1.5 overflow-y-auto pr-0.5">
            {items.length === 0 ? (
              <div className="rounded-md border border-dashed py-6 text-center text-[11px] text-muted-foreground">
                {loading
                  ? (zh ? '加载中…' : 'Loading…')
                  : (zh ? '暂无长期记忆。可在上方手动添加，或在对话中让助手记住你的交付偏好。' : 'No long-term memories yet.')}
              </div>
            ) : (
              items.map((item) => (
                <div
                  key={`${item.scope}:${item.project_id || ''}:${item.memory_key}`}
                  className="group rounded-md border bg-card/70 p-2 text-[11px]"
                >
                  <div className="flex items-center justify-between gap-1.5">
                    <div className="flex min-w-0 items-center gap-1.5">
                      <span className="truncate font-mono font-medium text-foreground">{item.memory_key}</span>
                      <Badge variant="secondary" className="h-4 px-1 text-[9.5px]">
                        {item.scope === 'project' ? (zh ? '项目' : 'project') : (zh ? '个人' : 'personal')}
                      </Badge>
                      <Badge variant="outline" className="h-4 px-1 text-[9.5px]">
                        {catLabel(item.category)}
                      </Badge>
                    </div>
                    {canExecute && (
                      <button
                        type="button"
                        onClick={() => void handleDelete(item)}
                        className="rounded p-0.5 text-muted-foreground opacity-70 hover:bg-destructive/10 hover:text-destructive hover:opacity-100"
                        title={zh ? '删除该条记忆' : 'Delete memory'}
                      >
                        <Trash2 className="size-3" />
                      </button>
                    )}
                  </div>
                  <p className="mt-1 whitespace-pre-wrap break-words text-muted-foreground">{item.value}</p>
                </div>
              ))
            )}
          </div>

          {canExecute && (
            <div className="flex items-center justify-between border-t pt-2">
              <span className="text-[10px] text-muted-foreground">
                {effProjectId
                  ? (zh ? `已关联项目：${projectName || effProjectId}` : `Project: ${projectName || effProjectId}`)
                  : (zh ? '当前未绑定项目（仅个人记忆）' : 'No active project (personal scope)')}
              </span>
              <Button
                type="button"
                size="xs"
                variant={confirmClearAll ? 'destructive' : 'ghost'}
                className="h-6 px-2 text-[10px]"
                onClick={() => void handleEraseAllPersonal()}
              >
                {confirmClearAll
                  ? (zh ? '确认清空全部个人记忆？' : 'Confirm Clear Personal?')
                  : (zh ? '清空个人记忆' : 'Clear Personal')}
              </Button>
            </div>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
