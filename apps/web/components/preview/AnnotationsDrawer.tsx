'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Loader2,
  MessageSquarePlus,
  Pencil,
  RefreshCw,
  RotateCcw,
  Trash2,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { NativeSelect } from '@/components/ui/select';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import {
  createDocumentAnnotation,
  deleteDocumentAnnotation,
  listDocumentAnnotations,
  patchDocumentAnnotation,
} from '@/lib/preview/api';
import type {
  AnnotationAnchorKind,
  DocumentAnnotationRecord,
  PreviewFormat,
} from '@/lib/preview/contract';

export interface AnnotationsDrawerProps {
  descriptorId: string;
  format: PreviewFormat;
  csrfToken?: string;
  zh: boolean;
  onClose: () => void;
  onOpenCountChange?: (count: number) => void;
}

function defaultAnchorKindForFormat(fmt: PreviewFormat): AnnotationAnchorKind {
  if (fmt === 'pdf' || fmt === 'docx' || fmt === 'pptx' || fmt === 'odt' || fmt === 'odp') return 'page';
  if (fmt === 'xlsx' || fmt === 'ods' || fmt === 'csv' || fmt === 'tsv') return 'cell';
  if (fmt === 'code' || fmt === 'text' || fmt === 'markdown' || fmt === 'json' || fmt === 'yaml' || fmt === 'html') return 'line';
  return 'document';
}

function formatAnchorLabel(ann: DocumentAnnotationRecord, zh: boolean): string {
  const a = ann.anchor || {};
  if (ann.anchor_kind === 'page' && typeof a.page === 'number') {
    return zh ? `第 ${a.page} 页` : `Page ${a.page}`;
  }
  if (ann.anchor_kind === 'line' && typeof a.line === 'number') {
    return zh ? `第 ${a.line} 行` : `Line ${a.line}`;
  }
  if (ann.anchor_kind === 'cell' && typeof a.cell === 'string' && a.cell) {
    return zh ? `单元格 ${a.cell}` : `Cell ${a.cell}`;
  }
  return zh ? '整篇文档' : 'Document';
}

function formatShortTime(epochSec: number, zh: boolean): string {
  if (!Number.isFinite(epochSec)) return '';
  try {
    return new Date(epochSec * 1000).toLocaleString(zh ? 'zh-CN' : 'en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return '';
  }
}

export function AnnotationsDrawer({
  descriptorId,
  format,
  csrfToken,
  zh,
  onClose,
  onOpenCountChange,
}: AnnotationsDrawerProps) {
  const [items, setItems] = useState<DocumentAnnotationRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [transportError, setTransportError] = useState<string | null>(null);
  const [conflictNotice, setConflictNotice] = useState<string | null>(null);
  const [filter, setFilter] = useState<'all' | 'open' | 'resolved'>('all');

  const [anchorKind, setAnchorKind] = useState<AnnotationAnchorKind>(() => defaultAnchorKindForFormat(format));
  const [anchorValue, setAnchorValue] = useState('');
  const [body, setBody] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState('');
  const [busyId, setBusyId] = useState<string | null>(null);

  // P1-06: Separate descriptor scope generation from list-load generation so concurrent refreshes
  // never orphan submitting/busyId state on active mutations, while descriptor switches discard all stale replies.
  const scopeGenRef = useRef(0);
  const loadGenRef = useRef(0);
  const activeDescRef = useRef(descriptorId);
  activeDescRef.current = descriptorId;

  const loadAnnotations = useCallback(async (opts?: { clearConflict?: boolean }) => {
    const myScopeGen = scopeGenRef.current;
    const myLoadGen = ++loadGenRef.current;
    const targetDescId = descriptorId;
    setLoading(true);
    setTransportError(null);
    if (opts?.clearConflict) {
      setConflictNotice(null);
    }
    const res = await listDocumentAnnotations(targetDescId);
    if (
      scopeGenRef.current !== myScopeGen ||
      loadGenRef.current !== myLoadGen ||
      activeDescRef.current !== targetDescId
    ) {
      return;
    }
    setLoading(false);
    if (!res.ok) {
      setTransportError(res.error || `HTTP ${res.status}`);
      return;
    }
    const list = Array.isArray(res.data.items) ? res.data.items : [];
    setItems(list);
    onOpenCountChange?.(list.filter((i) => i.state === 'open').length);
  }, [descriptorId, onOpenCountChange]);

  useEffect(() => {
    // Immediately clear previous document's items & drafts before loading next descriptor
    scopeGenRef.current += 1;
    loadGenRef.current += 1;
    setItems([]);
    setTransportError(null);
    setConflictNotice(null);
    setBody('');
    setAnchorKind(defaultAnchorKindForFormat(format));
    setAnchorValue('');
    setEditingId(null);
    setEditDraft('');
    setBusyId(null);
    setSubmitting(false);
    void loadAnnotations({ clearConflict: true });
    return () => {
      scopeGenRef.current += 1;
      loadGenRef.current += 1;
    };
  }, [descriptorId, format, loadAnnotations]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = body.trim();
    if (!trimmed || submitting) return;
    const anchor: Record<string, unknown> = {};
    const v = anchorValue.trim();
    if (anchorKind === 'page' && v) {
      const n = Number.parseInt(v, 10);
      if (Number.isFinite(n) && n >= 1) anchor.page = n;
    } else if (anchorKind === 'line' && v) {
      const n = Number.parseInt(v, 10);
      if (Number.isFinite(n) && n >= 1) anchor.line = n;
    } else if (anchorKind === 'cell' && v) {
      anchor.cell = v.toUpperCase().slice(0, 24);
    }

    const myScopeGen = scopeGenRef.current;
    const targetDescId = descriptorId;
    setSubmitting(true);
    setTransportError(null);
    setConflictNotice(null);
    try {
      const res = await createDocumentAnnotation(
        targetDescId,
        { anchor_kind: anchorKind, anchor, body: trimmed },
        { csrfToken },
      );
      if (scopeGenRef.current !== myScopeGen || activeDescRef.current !== targetDescId) return;
      if (!res.ok) {
        if (res.status === 409) {
          setConflictNotice(
            zh
              ? '当前文档版本批注已达 200 条上限。'
              : 'Reached the 200 annotations limit for this document version.',
          );
        } else {
          setTransportError(res.error || `HTTP ${res.status}`);
        }
        return;
      }
      setBody('');
      setAnchorValue('');
      toast.success(zh ? '已添加加密批注' : 'Encrypted annotation added');
      await loadAnnotations({ clearConflict: true });
    } finally {
      if (scopeGenRef.current === myScopeGen && activeDescRef.current === targetDescId) {
        setSubmitting(false);
      }
    }
  };

  const handleToggleResolve = async (ann: DocumentAnnotationRecord) => {
    if (busyId) return;
    const myScopeGen = scopeGenRef.current;
    const targetDescId = descriptorId;
    const nextState = ann.state === 'open' ? 'resolved' : 'open';
    setBusyId(ann.annotation_id);
    setTransportError(null);
    setConflictNotice(null);
    try {
      const res = await patchDocumentAnnotation(
        targetDescId,
        ann.annotation_id,
        { expected_version: ann.version, state: nextState },
        { csrfToken },
      );
      if (scopeGenRef.current !== myScopeGen || activeDescRef.current !== targetDescId) return;
      if (!res.ok) {
        if (res.status === 409) {
          setConflictNotice(zh ? '批注已被他人更新（409 冲突），已刷新最新内容。' : 'Annotation conflict (409); refreshed.');
          await loadAnnotations();
          return;
        }
        setTransportError(res.error || `HTTP ${res.status}`);
        return;
      }
      await loadAnnotations({ clearConflict: true });
    } finally {
      if (scopeGenRef.current === myScopeGen && activeDescRef.current === targetDescId) {
        setBusyId(null);
      }
    }
  };

  const handleSaveEdit = async (ann: DocumentAnnotationRecord) => {
    const trimmed = editDraft.trim();
    if (!trimmed || busyId) return;
    const myScopeGen = scopeGenRef.current;
    const targetDescId = descriptorId;
    setBusyId(ann.annotation_id);
    setTransportError(null);
    setConflictNotice(null);
    try {
      const res = await patchDocumentAnnotation(
        targetDescId,
        ann.annotation_id,
        { expected_version: ann.version, body: trimmed },
        { csrfToken },
      );
      if (scopeGenRef.current !== myScopeGen || activeDescRef.current !== targetDescId) return;
      if (!res.ok) {
        if (res.status === 403) {
          setTransportError(zh ? '仅批注作者本人可修改正文内容。' : 'Only the annotation author can edit the body.');
          return;
        }
        if (res.status === 409) {
          setConflictNotice(zh ? '批注版本冲突（409），已刷新最新内容。' : 'Version conflict (409); refreshed.');
          await loadAnnotations();
          return;
        }
        setTransportError(res.error || `HTTP ${res.status}`);
        return;
      }
      setEditingId(null);
      toast.success(zh ? '批注已更新' : 'Annotation updated');
      await loadAnnotations({ clearConflict: true });
    } finally {
      if (scopeGenRef.current === myScopeGen && activeDescRef.current === targetDescId) {
        setBusyId(null);
      }
    }
  };

  const handleDelete = async (ann: DocumentAnnotationRecord) => {
    if (busyId) return;
    const myScopeGen = scopeGenRef.current;
    const targetDescId = descriptorId;
    setBusyId(ann.annotation_id);
    setTransportError(null);
    setConflictNotice(null);
    try {
      const res = await deleteDocumentAnnotation(targetDescId, ann.annotation_id, {
        expectedVersion: ann.version,
        csrfToken,
      });
      if (scopeGenRef.current !== myScopeGen || activeDescRef.current !== targetDescId) return;
      if (!res.ok) {
        if (res.status === 403) {
          setTransportError(zh ? '仅作者或租户管理员可删除此批注。' : 'Only the author or tenant admin can delete this annotation.');
          return;
        }
        if (res.status === 409) {
          setConflictNotice(zh ? '批注版本冲突（409），已刷新最新内容。' : 'Version conflict (409); refreshed.');
          await loadAnnotations();
          return;
        }
        setTransportError(res.error || `HTTP ${res.status}`);
        return;
      }
      toast.success(zh ? '批注已删除' : 'Annotation deleted');
      await loadAnnotations({ clearConflict: true });
    } finally {
      if (scopeGenRef.current === myScopeGen && activeDescRef.current === targetDescId) {
        setBusyId(null);
      }
    }
  };

  const filtered = items.filter((it) => (filter === 'all' ? true : it.state === filter));
  const openCount = items.filter((it) => it.state === 'open').length;

  return (
    <aside
      data-testid="annotations-drawer"
      className="flex w-72 shrink-0 flex-col border-l bg-background text-xs sm:w-80"
    >
      {/* Header */}
      <div className="flex shrink-0 items-center justify-between border-b bg-muted/25 px-3 py-2">
        <div className="flex items-center gap-1.5">
          <MessageSquarePlus className="size-3.5 text-primary" />
          <span className="font-semibold">{zh ? '文档批注' : 'Annotations'}</span>
          <Badge variant="secondary" className="h-4 px-1.5 font-mono text-[9.5px]">
            {openCount}
          </Badge>
        </div>
        <div className="flex items-center gap-1">
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            className="size-6"
            disabled={loading}
            onClick={() => void loadAnnotations({ clearConflict: true })}
            title={zh ? '刷新批注' : 'Refresh'}
          >
            <RefreshCw className={cn('size-3', loading && 'animate-spin')} />
          </Button>
          <Button type="button" variant="ghost" size="icon-sm" className="size-6" onClick={onClose}>
            <X className="size-3.5" />
          </Button>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex shrink-0 items-center justify-between border-b px-2.5 py-1.5 text-[10.5px]">
        <div className="inline-flex rounded-md border bg-muted/30 p-0.5">
          {(['all', 'open', 'resolved'] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setFilter(tab)}
              className={cn(
                'cursor-pointer rounded px-2 py-0.5 font-medium transition-colors',
                filter === tab ? 'bg-background text-foreground shadow-2xs' : 'text-muted-foreground hover:text-foreground',
              )}
            >
              {tab === 'all'
                ? zh
                  ? `全部 (${items.length})`
                  : `All (${items.length})`
                : tab === 'open'
                  ? zh
                    ? `待处理 (${openCount})`
                    : `Open (${openCount})`
                  : zh
                    ? `已解决 (${items.length - openCount})`
                    : `Resolved (${items.length - openCount})`}
            </button>
          ))}
        </div>
        <span
          className="font-mono text-[9.5px] text-muted-foreground"
          title={zh ? '加密存储并支持会话彻底擦除' : 'Encrypted storage with verified session erasure'}
        >
          {zh ? '加密存储' : 'Encrypted'}
        </span>
      </div>

      {conflictNotice && (
        <div
          role="status"
          data-testid="annotations-conflict-banner"
          className="flex shrink-0 items-center gap-1.5 border-b border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-[11px] text-amber-800 dark:text-amber-300"
        >
          <AlertTriangle className="size-3.5 shrink-0" />
          <span className="min-w-0 flex-1 break-words">{conflictNotice}</span>
          <button
            type="button"
            className="shrink-0 opacity-70 hover:opacity-100"
            onClick={() => setConflictNotice(null)}
            aria-label={zh ? '关闭冲突提示' : 'Dismiss conflict notice'}
          >
            <X className="size-3" />
          </button>
        </div>
      )}

      {transportError && (
        <div
          role="alert"
          data-testid="annotations-transport-error"
          className="flex shrink-0 items-center gap-1.5 border-b border-destructive/25 bg-destructive/10 px-3 py-1.5 text-[11px] text-destructive"
        >
          <AlertTriangle className="size-3.5 shrink-0" />
          <span className="min-w-0 flex-1 break-words">{transportError}</span>
        </div>
      )}

      {/* List */}
      <div className="min-h-0 flex-1 space-y-2 overflow-y-auto p-2.5">
        {loading && items.length === 0 ? (
          <div className="flex items-center justify-center gap-1.5 py-8 text-muted-foreground">
            <Loader2 className="size-3.5 animate-spin" />
            <span>{zh ? '正在解密加载批注…' : 'Loading encrypted annotations…'}</span>
          </div>
        ) : filtered.length === 0 ? (
          <div className="rounded-lg border border-dashed p-4 text-center text-[11px] text-muted-foreground">
            {zh
              ? '当前文档版本暂无批注。批注按会话代际密钥加密，随文件版本隔离并在会话擦除时同步销毁。'
              : 'No annotations on this document version yet. Encrypted with the session generation key.'}
          </div>
        ) : (
          filtered.map((ann) => {
            const isEditing = editingId === ann.annotation_id;
            const isBusy = busyId === ann.annotation_id;
            return (
              <div
                key={ann.annotation_id}
                className={cn(
                  'space-y-1.5 rounded-lg border p-2.5 transition-colors',
                  ann.state === 'resolved' ? 'border-border/60 bg-muted/20 opacity-80' : 'bg-card',
                )}
              >
                <div className="flex items-center justify-between gap-1.5">
                  <div className="flex min-w-0 items-center gap-1.5">
                    <Badge variant="outline" className="h-4 px-1.5 font-mono text-[9.5px]">
                      {formatAnchorLabel(ann, zh)}
                    </Badge>
                    <span className="truncate font-mono text-[10px] text-muted-foreground" title={ann.author_principal_id}>
                      {ann.author_principal_id}
                    </span>
                  </div>
                  <Badge
                    variant={ann.state === 'resolved' ? 'secondary' : 'default'}
                    className="h-4 px-1.5 text-[9.5px]"
                  >
                    {ann.state === 'resolved' ? (zh ? '已解决' : 'Resolved') : zh ? '待处理' : 'Open'}
                  </Badge>
                </div>

                {isEditing ? (
                  <div className="space-y-1.5">
                    <textarea
                      value={editDraft}
                      onChange={(e) => setEditDraft(e.target.value)}
                      maxLength={4000}
                      rows={3}
                      className="w-full rounded-md border bg-background p-2 text-[11.5px] outline-none focus:border-primary"
                    />
                    <div className="flex justify-end gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        size="xs"
                        className="h-6 text-[10px]"
                        disabled={isBusy}
                        onClick={() => setEditingId(null)}
                      >
                        {zh ? '取消' : 'Cancel'}
                      </Button>
                      <Button
                        type="button"
                        size="xs"
                        className="h-6 gap-1 text-[10px]"
                        disabled={isBusy || !editDraft.trim()}
                        onClick={() => void handleSaveEdit(ann)}
                      >
                        {isBusy ? <Loader2 className="size-2.5 animate-spin" /> : <Check className="size-2.5" />}
                        {zh ? '保存' : 'Save'}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <p className="whitespace-pre-wrap break-words text-[11.5px] leading-relaxed text-foreground">
                    {ann.body}
                  </p>
                )}

                <div className="flex items-center justify-between border-t border-border/50 pt-1.5 text-[10px] text-muted-foreground">
                  <span className="font-mono">
                    {formatShortTime(ann.updated_at, zh)} · v{ann.version}
                  </span>
                  <div className="flex items-center gap-0.5">
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      className="size-5"
                      disabled={isBusy}
                      onClick={() => void handleToggleResolve(ann)}
                      title={ann.state === 'open' ? (zh ? '标记已解决' : 'Resolve') : zh ? '重新打开' : 'Reopen'}
                    >
                      {ann.state === 'open' ? (
                        <CheckCircle2 className="size-3 text-emerald-600 dark:text-emerald-400" />
                      ) : (
                        <RotateCcw className="size-3" />
                      )}
                    </Button>
                    {!isEditing && (
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon-sm"
                        className="size-5"
                        disabled={isBusy}
                        onClick={() => {
                          setEditingId(ann.annotation_id);
                          setEditDraft(ann.body);
                        }}
                        title={zh ? '编辑（仅作者）' : 'Edit (author only)'}
                      >
                        <Pencil className="size-2.5" />
                      </Button>
                    )}
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      className="size-5 text-destructive/80 hover:text-destructive"
                      disabled={isBusy}
                      onClick={() => void handleDelete(ann)}
                      title={zh ? '删除' : 'Delete'}
                    >
                      <Trash2 className="size-2.5" />
                    </Button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Composer */}
      <form onSubmit={(e) => void handleCreate(e)} className="shrink-0 space-y-2 border-t bg-muted/15 p-2.5">
        <div className="flex items-center gap-1.5">
          <NativeSelect
            aria-label={zh ? '定位类型' : 'Anchor kind'}
            value={anchorKind}
            onChange={(e) => setAnchorKind(e.target.value as AnnotationAnchorKind)}
            className="h-7 w-24 text-[11px]"
          >
            <option value="document">{zh ? '整篇文档' : 'Document'}</option>
            <option value="page">{zh ? '页码' : 'Page'}</option>
            <option value="line">{zh ? '行号' : 'Line'}</option>
            <option value="cell">{zh ? '单元格' : 'Cell'}</option>
          </NativeSelect>
          {anchorKind !== 'document' && (
            <Input
              value={anchorValue}
              onChange={(e) => setAnchorValue(e.target.value)}
              placeholder={
                anchorKind === 'page'
                  ? zh
                    ? '页码 (如 3)'
                    : 'Page # (e.g. 3)'
                  : anchorKind === 'line'
                    ? zh
                      ? '行号 (如 42)'
                      : 'Line # (e.g. 42)'
                    : zh
                      ? '坐标 (如 B5)'
                      : 'Ref (e.g. B5)'
              }
              className="h-7 flex-1 font-mono text-[11px]"
            />
          )}
        </div>
        <textarea
          value={body}
          onChange={(e) => setBody(e.target.value)}
          maxLength={4000}
          rows={2}
          placeholder={zh ? '输入批注内容（明文仅加密存储，随会话擦除销毁）…' : 'Add an encrypted annotation…'}
          className="w-full resize-none rounded-md border bg-background p-2 text-[11.5px] outline-none focus:border-primary"
        />
        <div className="flex items-center justify-between">
          <span className="font-mono text-[9.5px] text-muted-foreground">{body.length}/4000</span>
          <Button
            type="submit"
            size="xs"
            className="h-7 gap-1 px-2.5 text-[11px]"
            disabled={submitting || !body.trim()}
          >
            {submitting ? <Loader2 className="size-3 animate-spin" /> : <MessageSquarePlus className="size-3" />}
            {zh ? '添加批注' : 'Add'}
          </Button>
        </div>
      </form>
    </aside>
  );
}
