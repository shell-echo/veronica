'use client';

import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  Archive,
  ArchiveRestore,
  ArrowLeft,
  Blocks,
  BookOpen,
  Check,
  Download,
  ExternalLink,
  Eye,
  FileText,
  FolderArchive,
  FolderKanban,
  Loader2,
  MessageSquare,
  Plus,
  Search,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  Unlink,
} from 'lucide-react';
import { apiJson, type SessionInfoResponse } from '@/lib/studioApi';
import { toast } from '@/lib/toast';
import { deliveryPath, type Delivery } from '@/lib/workspace/artifacts';
import {
  assignSessionToProject,
  buildSessionPrefsScope,
  clearProjectFromAllSessions,
  loadSessionPreferences,
  SESSION_PREFS_EVENT,
  type SessionPreferenceMap,
} from '@/lib/workspace/sessionPreferences';
import {
  bindSessionToProject,
  buildProjectsScope,
  createProject,
  deleteProject,
  generateNoteId,
  listProjects,
  loadLocalProjects,
  PROJECTS_CHANGED_EVENT,
  unbindSessionFromProject,
  updateProject,
  type ProjectAccent,
  type ProjectKnowledgeNote,
  type ProjectRecord,
} from '@/lib/projects/store';
import { resolvePreviewDescriptor } from '@/lib/preview/api';
import type { PreviewDescriptor } from '@/lib/preview/contract';
import { PreviewHost } from '@/components/preview/PreviewHost';
import { FileTypeIcon } from '@/components/preview/FileTypeIcon';
import {
  AdminSectionIcon,
  SectionIconBadge,
  SkillVisualIcon,
  StatusBadgeIcon,
} from '@/components/ui/semanticIcons';
import { AUTO_ROUTE_MODEL_ID, ModelIcon } from '@/components/workspace/ModelIcon';
import { resolveLocalizedText, type WorkspaceSkill } from '@/plugins/registry';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Separator } from '@/components/ui/separator';
import { Textarea } from '@/components/ui/textarea';

interface ProjectSessionItem {
  session_id: string;
  title?: string;
  state?: string;
  status?: string;
  model?: string;
  default_model?: string;
  tombstone_digest?: string;
}

interface ProjectArtifactItem {
  sessionId: string;
  file: Delivery;
}

const ACCENT_STYLES: Record<ProjectAccent, { dot: string; labelZh: string; labelEn: string }> = {
  slate: { dot: 'bg-zinc-500', labelZh: '石墨灰', labelEn: 'Slate' },
  blue: { dot: 'bg-sky-500', labelZh: '天空蓝', labelEn: 'Blue' },
  emerald: { dot: 'bg-emerald-500', labelZh: '翡翠绿', labelEn: 'Emerald' },
  amber: { dot: 'bg-amber-500', labelZh: '琥珀黄', labelEn: 'Amber' },
  violet: { dot: 'bg-violet-500', labelZh: '紫罗兰', labelEn: 'Violet' },
  rose: { dot: 'bg-rose-500', labelZh: '玫瑰红', labelEn: 'Rose' },
};

const ACCENT_LIST: ProjectAccent[] = ['slate', 'blue', 'emerald', 'amber', 'violet', 'rose'];

export interface ProjectsHubClientProps {
  sessionInfo: SessionInfoResponse;
  headerLeading?: React.ReactNode;
  initialProjectId?: string;
  availableSessions?: ProjectSessionItem[];
  entitledSkills?: WorkspaceSkill[];
  sessionTitles?: Record<string, string>;
  appId?: string;
  defaultModel?: string;
  disabledSessionSwitch?: boolean;
  onSelectProjectId?: (projectId: string | null) => void;
  onOpenSession?: (sessionId: string, artifactRevisionId?: string) => void;
  onStartChatInProject?: (project: ProjectRecord) => void;
}

export function ProjectsHubClient({
  sessionInfo,
  headerLeading,
  initialProjectId = '',
  availableSessions = [],
  entitledSkills = [],
  sessionTitles,
  appId,
  defaultModel,
  disabledSessionSwitch = false,
  onSelectProjectId,
  onOpenSession,
  onStartChatInProject,
}: ProjectsHubClientProps) {
  const { locale, t } = useI18n();
  const zh = locale === 'zh-CN';
  const idPrefix = useId();
  const tenantId = sessionInfo.session?.tenantId ?? '';
  const principalId = sessionInfo.session?.principalId ?? '';
  const csrf = sessionInfo.csrfToken ?? '';
  const identityKey = `${tenantId}:${principalId}`;
  const projectsScope = useMemo(() => buildProjectsScope(tenantId, principalId), [tenantId, principalId]);
  const prefsScope = useMemo(() => buildSessionPrefsScope(tenantId, principalId), [tenantId, principalId]);

  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [sessionPrefs, setSessionPrefs] = useState<SessionPreferenceMap>({});
  const [loading, setLoading] = useState(true);
  const setActionError = useCallback((msg: string | null) => {
    if (msg) toast.error(msg);
  }, []);
  const [selectedId, setSelectedId] = useState<string>(initialProjectId);
  const [detailTab, setDetailTab] = useState<'sessions' | 'config' | 'notes' | 'artifacts'>('sessions');
  const [searchQuery, setSearchQuery] = useState('');
  const [showArchived, setShowArchived] = useState(false);

  // Create project dialog state
  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [newAccent, setNewAccent] = useState<ProjectAccent>('blue');
  const [newInstructions, setNewInstructions] = useState('');
  const [creating, setCreating] = useState(false);

  // Edit config form state (hydrated strictly by project_id + version so edits aren't clobbered)
  const [editName, setEditName] = useState('');
  const [editDesc, setEditDesc] = useState('');
  const [editAccent, setEditAccent] = useState<ProjectAccent>('slate');
  const [editInstructions, setEditInstructions] = useState('');
  const [editCaps, setEditCaps] = useState<string[]>([]);
  const [savingConfig, setSavingConfig] = useState(false);
  const hydratedVersionRef = useRef<string>('');

  // Knowledge note editor
  const [noteTitle, setNoteTitle] = useState('');
  const [noteContent, setNoteContent] = useState('');

  // Link existing session picker
  const [bindSessionPick, setBindSessionPick] = useState('');

  // Cross-session artifacts for active project + sequence-guarded preview
  const [projectArtifacts, setProjectArtifacts] = useState<ProjectArtifactItem[]>([]);
  const [artifactsLoading, setArtifactsLoading] = useState(false);
  const [artifactsNotice, setArtifactsNotice] = useState<string | null>(null);
  const [previewArtifact, setPreviewArtifact] = useState<ProjectArtifactItem | null>(null);
  const [previewDescriptor, setPreviewDescriptor] = useState<PreviewDescriptor | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState<string | null>(null);

  const identityRef = useRef(identityKey);
  identityRef.current = identityKey;
  const loadSeqRef = useRef(0);
  const previewSeqRef = useRef(0);
  const activePreviewKeyRef = useRef<string>('');

  const fetchProjects = useCallback(async () => {
    if (!tenantId || !principalId) {
      setProjects([]);
      setLoading(false);
      return;
    }
    const seq = ++loadSeqRef.current;
    const expectedIdentity = `${tenantId}:${principalId}`;
    setLoading(true);
    setActionError(null);
    const res = await listProjects({ tenantId, principalId, includeArchived: true });
    if (seq !== loadSeqRef.current || identityRef.current !== expectedIdentity) return;
    setLoading(false);
    if (res.ok) {
      setProjects(res.data);
    } else {
      setActionError(res.error);
    }
  }, [tenantId, principalId]);

  // Reset all identity-bound state immediately when tenant/principal changes (P1-01)
  useEffect(() => {
    loadSeqRef.current += 1;
    previewSeqRef.current += 1;
    activePreviewKeyRef.current = '';
    hydratedVersionRef.current = '';
    setProjects([]);
    setActionError(null);
    setPreviewArtifact(null);
    setPreviewDescriptor(null);
    setPreviewError(null);
    setPreviewLoading(false);
    setNoteTitle('');
    setNoteContent('');
    setBindSessionPick('');
    setSessionPrefs(loadSessionPreferences(prefsScope));
    void fetchProjects();

    if (typeof window === 'undefined') return;
    const onProjChanged = (ev: Event) => {
      const detail = (ev as CustomEvent<{ scopeKey?: string; items?: ProjectRecord[] }>).detail;
      if (detail?.scopeKey && detail.scopeKey !== projectsScope) return;
      if (Array.isArray(detail?.items)) {
        setProjects(detail.items);
      } else {
        setProjects(loadLocalProjects(projectsScope, tenantId, principalId));
      }
    };
    const onPrefsChanged = (ev: Event) => {
      const detail = (ev as CustomEvent<{ scopeKey?: string }>).detail;
      if (detail?.scopeKey && detail.scopeKey !== prefsScope) return;
      setSessionPrefs(loadSessionPreferences(prefsScope));
    };
    const onStorage = (ev: StorageEvent) => {
      if (ev.key === projectsScope) {
        setProjects(loadLocalProjects(projectsScope, tenantId, principalId));
      } else if (ev.key === prefsScope) {
        setSessionPrefs(loadSessionPreferences(prefsScope));
      }
    };
    window.addEventListener(PROJECTS_CHANGED_EVENT, onProjChanged);
    window.addEventListener(SESSION_PREFS_EVENT, onPrefsChanged);
    window.addEventListener('storage', onStorage);
    return () => {
      window.removeEventListener(PROJECTS_CHANGED_EVENT, onProjChanged);
      window.removeEventListener(SESSION_PREFS_EVENT, onPrefsChanged);
      window.removeEventListener('storage', onStorage);
    };
  }, [identityKey, projectsScope, prefsScope, tenantId, principalId, fetchProjects]);

  // Sync controlled route projectId including empty string (fixes P2-02 Back button to /projects)
  useEffect(() => {
    setSelectedId(initialProjectId);
  }, [initialProjectId]);

  // Reset per-project ephemeral drafts when switching selected project (P2-04)
  useEffect(() => {
    setNoteTitle('');
    setNoteContent('');
    setBindSessionPick('');
    setDetailTab('sessions');
    setActionError(null);
    previewSeqRef.current += 1;
    activePreviewKeyRef.current = '';
    setPreviewArtifact(null);
    setPreviewDescriptor(null);
    setPreviewError(null);
    setPreviewLoading(false);
  }, [selectedId]);

  const activeProject = useMemo(
    () => projects.find((p) => p.project_id === selectedId) ?? null,
    [projects, selectedId],
  );

  // Hydrate edit fields ONLY when project_id or version changes (never clobber unsaved edits)
  useEffect(() => {
    if (!activeProject) {
      hydratedVersionRef.current = '';
      return;
    }
    const verKey = `${activeProject.project_id}:v${activeProject.version}`;
    if (hydratedVersionRef.current === verKey) return;
    hydratedVersionRef.current = verKey;
    setEditName(activeProject.name);
    setEditDesc(activeProject.description);
    setEditAccent(activeProject.accent);
    setEditInstructions(activeProject.instructions);
    setEditCaps(activeProject.capability_ids);
  }, [activeProject]);

  const sessionById = useMemo(
    () => new Map(availableSessions.map((s) => [s.session_id, s])),
    [availableSessions],
  );

  const erasedSessionIds = useMemo(() => {
    const set = new Set<string>();
    for (const s of availableSessions) {
      if (s.tombstone_digest || s.state === 'deleted' || s.status === 'erased') {
        set.add(s.session_id);
      }
    }
    return set;
  }, [availableSessions]);

  // Authoritative linked non-erased sessions for activeProject
  const linkedSessionIds = useMemo(() => {
    if (!activeProject) return [];
    const set = new Set<string>(activeProject.session_ids);
    for (const [sid, pref] of Object.entries(sessionPrefs)) {
      if (pref.projectId === activeProject.project_id) set.add(sid);
    }
    return Array.from(set).filter((sid) => !erasedSessionIds.has(sid));
  }, [activeProject, sessionPrefs, erasedSessionIds]);

  // Load cross-session artifacts whenever viewing Artifacts tab for activeProject (P2-05)
  useEffect(() => {
    if (!activeProject || detailTab !== 'artifacts') {
      setArtifactsLoading(false);
      return;
    }
    if (linkedSessionIds.length === 0) {
      setProjectArtifacts([]);
      setArtifactsNotice(null);
      setArtifactsLoading(false);
      return;
    }
    let cancelled = false;
    const expectedIdentity = identityKey;
    setArtifactsLoading(true);
    setArtifactsNotice(null);
    const scanned = linkedSessionIds.slice(0, 20);
    const truncatedSessions = linkedSessionIds.length - scanned.length;

    void Promise.allSettled(
      scanned.map((sid) =>
        apiJson<{ files?: Delivery[]; artifacts?: Delivery[] }>(
          `/api/tenant/agent/sessions/${encodeURIComponent(sid)}/artifacts`,
        ).then((res) => ({ sid, res })),
      ),
    ).then((settled) => {
      if (cancelled || identityRef.current !== expectedIdentity) return;
      const collected: ProjectArtifactItem[] = [];
      let failedCount = 0;
      for (const item of settled) {
        if (item.status !== 'fulfilled' || !item.value.res.ok) {
          failedCount += 1;
          continue;
        }
        const { sid, res } = item.value;
        const files = res.data.files ?? res.data.artifacts ?? [];
        for (const f of files) {
          if (f.status === 'available' || !f.status) {
            collected.push({ sessionId: sid, file: f });
          }
        }
      }
      setProjectArtifacts(collected);
      if (failedCount > 0 || truncatedSessions > 0) {
        const parts: string[] = [];
        if (failedCount > 0) {
          parts.push(zh ? `${failedCount} 个会话产物读取失败` : `${failedCount} session(s) failed to load`);
        }
        if (truncatedSessions > 0) {
          parts.push(zh ? `仅展示最近 20 个关联会话（另有 ${truncatedSessions} 个）` : `Showing first 20 sessions (${truncatedSessions} more)`);
        }
        setArtifactsNotice(parts.join(' · '));
      }
      setArtifactsLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, [activeProject, detailTab, linkedSessionIds, identityKey, zh]);

  const resolveSessionTitle = useCallback(
    (sid: string) => sessionPrefs[sid]?.title?.trim() || sessionTitles?.[sid]?.trim() || sid,
    [sessionPrefs, sessionTitles],
  );

  const selectProject = (id: string | null) => {
    setSelectedId(id ?? '');
    onSelectProjectId?.(id);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newName.trim() || creating) return;
    setCreating(true);
    setActionError(null);
    const res = await createProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      name: newName,
      description: newDesc,
      accent: newAccent,
      instructions: newInstructions,
    });
    setCreating(false);
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    setCreateOpen(false);
    setNewName('');
    setNewDesc('');
    setNewInstructions('');
    setProjects((prev) => [res.data, ...prev.filter((p) => p.project_id !== res.data.project_id)]);
    selectProject(res.data.project_id);
    toast.success(zh ? `已创建项目「${res.data.name}」` : `Created project "${res.data.name}"`);
  };

  const handleSaveConfig = async () => {
    if (!activeProject || !editName.trim() || savingConfig) return;
    setSavingConfig(true);
    setActionError(null);
    const res = await updateProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      project: activeProject,
      patch: {
        name: editName.trim(),
        description: editDesc.trim(),
        accent: editAccent,
        instructions: editInstructions.trim(),
        capability_ids: editCaps,
      },
    });
    setSavingConfig(false);
    if (!res.ok) {
      toast.error(
        res.conflict
          ? zh
            ? '项目已被其他操作更新（版本冲突），请刷新后重试。'
            : 'Project version conflict. Please refresh and retry.'
          : res.error,
      );
      return;
    }
    setProjects((prev) => prev.map((p) => (p.project_id === res.data.project_id ? res.data : p)));
    toast.success(zh ? '项目配置已保存' : 'Project settings saved');
  };

  const handleToggleArchive = async (proj: ProjectRecord) => {
    setActionError(null);
    const nextState = proj.state === 'archived' ? 'active' : 'archived';
    const res = await updateProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      project: proj,
      patch: { state: nextState },
    });
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    setProjects((prev) => prev.map((p) => (p.project_id === res.data.project_id ? res.data : p)));
    toast.success(
      nextState === 'archived'
        ? zh
          ? `已归档项目「${proj.name}」`
          : `Archived "${proj.name}"`
        : zh
          ? `已恢复项目「${proj.name}」`
          : `Restored "${proj.name}"`,
    );
  };

  const handleDeleteProject = async (proj: ProjectRecord) => {
    setActionError(null);
    const res = await deleteProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      projectId: proj.project_id,
      expectedVersion: proj.version,
    });
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    clearProjectFromAllSessions(prefsScope, proj.project_id);
    setProjects((prev) => prev.filter((p) => p.project_id !== proj.project_id));
    if (selectedId === proj.project_id) selectProject(null);
    toast.success(zh ? `已删除项目「${proj.name}」` : `Deleted "${proj.name}"`);
  };

  const handleAddNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeProject || !noteTitle.trim()) return;
    const targetProjectId = activeProject.project_id;
    setActionError(null);
    const nextNote: ProjectKnowledgeNote = {
      note_id: generateNoteId(),
      title: noteTitle.trim(),
      content: noteContent.trim(),
      updated_at: Math.floor(Date.now() / 1000),
    };
    const res = await updateProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      project: activeProject,
      patch: { knowledge_notes: [nextNote, ...activeProject.knowledge_notes] },
    });
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    setProjects((prev) => prev.map((p) => (p.project_id === res.data.project_id ? res.data : p)));
    if (selectedId === targetProjectId) {
      setNoteTitle('');
      setNoteContent('');
    }
    toast.success(zh ? '已添加项目资料' : 'Reference note added');
  };

  const handleDeleteNote = async (noteId: string) => {
    if (!activeProject) return;
    setActionError(null);
    const res = await updateProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      project: activeProject,
      patch: { knowledge_notes: activeProject.knowledge_notes.filter((n) => n.note_id !== noteId) },
    });
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    setProjects((prev) => prev.map((p) => (p.project_id === res.data.project_id ? res.data : p)));
    toast.success(zh ? '已删除参考资料' : 'Reference note removed');
  };

  const handleBindSession = async (sid: string) => {
    if (!activeProject || !sid) return;
    setActionError(null);
    const res = await bindSessionToProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      projectId: activeProject.project_id,
      sessionId: sid,
    });
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    assignSessionToProject(prefsScope, sid, activeProject.project_id);
    setProjects(res.data);
    setBindSessionPick('');
    toast.success(zh ? '已关联会话到该项目' : 'Conversation linked to project');
  };

  const handleUnbindSession = async (sid: string) => {
    if (!activeProject) return;
    setActionError(null);
    const res = await unbindSessionFromProject({
      tenantId,
      principalId,
      csrfToken: csrf,
      projectId: activeProject.project_id,
      sessionId: sid,
    });
    if (!res.ok) {
      toast.error(res.error);
      return;
    }
    assignSessionToProject(prefsScope, sid, null);
    setProjects(res.data);
    toast.success(zh ? '已从项目移出该会话' : 'Conversation unlinked from project');
  };

  const closeArtifactPreview = useCallback(() => {
    previewSeqRef.current += 1;
    activePreviewKeyRef.current = '';
    setPreviewArtifact(null);
    setPreviewDescriptor(null);
    setPreviewError(null);
    setPreviewLoading(false);
  }, []);

  const openArtifactPreview = async (item: ProjectArtifactItem) => {
    const seq = ++previewSeqRef.current;
    const expectedIdentity = identityKey;
    const key = `${item.sessionId}:${item.file.revision_id}`;
    activePreviewKeyRef.current = key;
    setPreviewArtifact(item);
    setPreviewDescriptor(null);
    setPreviewError(null);
    setPreviewLoading(true);
    try {
      const res = await resolvePreviewDescriptor(
        { kind: 'delivery_revision', session_id: item.sessionId, revision_id: item.file.revision_id },
        { csrfToken: csrf, appId: appId || undefined },
      );
      if (seq !== previewSeqRef.current || identityRef.current !== expectedIdentity || activePreviewKeyRef.current !== key) {
        return;
      }
      setPreviewLoading(false);
      if (res.ok) setPreviewDescriptor(res.descriptor);
      else setPreviewError(res.error);
    } catch (err) {
      if (seq !== previewSeqRef.current || identityRef.current !== expectedIdentity) return;
      setPreviewLoading(false);
      setPreviewError(err instanceof Error ? err.message : 'preview-resolve-failed');
    }
  };

  const filteredProjects = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return projects.filter((p) => {
      if (!showArchived && p.state === 'archived') return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q) ||
        p.instructions.toLowerCase().includes(q)
      );
    });
  }, [projects, showArchived, searchQuery]);

  const unlinkedSessions = useMemo(() => {
    const linkedSet = new Set(linkedSessionIds);
    return availableSessions.filter(
      (s) => !linkedSet.has(s.session_id) && !erasedSessionIds.has(s.session_id),
    );
  }, [availableSessions, linkedSessionIds, erasedSessionIds]);

  return (
    <div className="flex h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
      {/* Compact Header */}
      <header className="flex h-11 shrink-0 items-center justify-between gap-2 border-b border-border/60 px-2.5 sm:gap-3 sm:px-4">
        <div className="flex min-w-0 flex-1 items-center gap-1.5 sm:gap-2">
          {headerLeading}
          <Separator orientation="vertical" className="h-4 shrink-0" />
          <div className="flex min-w-0 flex-1 items-center gap-1.5 text-xs text-muted-foreground">
            <span className="hidden shrink-0 sm:inline">{t('shell.nav.workspace')}</span>
            <span aria-hidden="true" className="hidden text-border sm:inline">/</span>
            {activeProject ? (
              <>
                <button
                  type="button"
                  onClick={() => selectProject(null)}
                  className="hidden shrink-0 cursor-pointer hover:text-foreground sm:inline"
                >
                  {zh ? '项目空间' : 'Projects'}
                </button>
                <span aria-hidden="true" className="hidden text-border sm:inline">/</span>
                <button
                  type="button"
                  onClick={() => selectProject(null)}
                  className="inline-flex size-6 shrink-0 cursor-pointer items-center justify-center rounded-md text-muted-foreground hover:bg-accent hover:text-foreground sm:hidden"
                  aria-label={zh ? '返回全部项目' : 'All Projects'}
                  title={zh ? '返回全部项目' : 'All Projects'}
                >
                  <ArrowLeft className="size-3.5" />
                </button>
                <span className="min-w-0 truncate font-medium text-foreground/90">{activeProject.name}</span>
              </>
            ) : (
              <span className="min-w-0 truncate font-medium text-foreground/90">{zh ? '项目空间' : 'Projects'}</span>
            )}
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          {activeProject ? (
            <>
              <Button
                type="button"
                variant="outline"
                size="xs"
                className="hidden h-7 gap-1 px-2.5 text-xs sm:inline-flex"
                onClick={() => selectProject(null)}
              >
                <ArrowLeft className="size-3.5" />
                <span>{zh ? '全部项目' : 'All Projects'}</span>
              </Button>
              {onStartChatInProject && (
                <Button
                  type="button"
                  size="xs"
                  disabled={disabledSessionSwitch}
                  className="h-7 gap-1 px-2 text-xs sm:gap-1.5 sm:px-2.5"
                  onClick={() => onStartChatInProject(activeProject)}
                >
                  <Plus className="size-3.5" />
                  <span className="hidden sm:inline">{zh ? '新建项目对话' : 'New Project Chat'}</span>
                  <span className="sm:hidden">{zh ? '新对话' : 'Chat'}</span>
                </Button>
              )}
            </>
          ) : (
            <Button
              type="button"
              size="xs"
              className="h-7 gap-1 px-2.5 text-xs sm:gap-1.5"
              onClick={() => {
                setActionError(null);
                setCreateOpen(true);
              }}
            >
              <Plus className="size-3.5" />
              <span>{zh ? '新建项目' : 'New Project'}</span>
            </Button>
          )}
        </div>
      </header>

      <div className="app-scroll-viewport min-h-0 flex-1 overflow-y-auto overflow-x-hidden">
        {!activeProject ? (
          /* Projects Directory View */
          <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0 space-y-1">
                <div className="flex items-center gap-2.5">
                  <AdminSectionIcon section="projects" badged size="sm" />
                  <h1 className="text-lg font-semibold tracking-tight text-foreground">
                    {zh ? '项目空间' : 'Projects'}
                  </h1>
                  <Badge variant="outline" className="font-mono text-[11px] tabular-nums">
                    {projects.filter((p) => p.state !== 'archived').length} {zh ? '个活跃项目' : 'active'}
                  </Badge>
                </div>
                <p className="max-w-2xl text-[13px] leading-relaxed text-muted-foreground">
                  {zh
                    ? '按项目维度组织专属指令、参考资料、默认能力配置、关联会话与跨会话交付产物，严格遵循租户与主体隔离。'
                    : 'Organize project-scoped instructions, knowledge notes, default capabilities, sessions, and cross-session deliverables under strict tenant isolation.'}
                </p>
              </div>
              <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
                <div className="relative min-w-0 flex-1 sm:w-56 sm:flex-none">
                  <Search className="pointer-events-none absolute top-2.5 left-2.5 size-3.5 text-muted-foreground" />
                  <Input
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder={zh ? '搜索项目名称或指令…' : 'Search projects…'}
                    className="h-8 pl-8 text-xs"
                  />
                </div>
                <Button
                  type="button"
                  size="xs"
                  variant={showArchived ? 'secondary' : 'outline'}
                  className="h-8 gap-1 px-2.5 text-xs"
                  aria-pressed={showArchived}
                  onClick={() => setShowArchived((v) => !v)}
                >
                  <Archive className="size-3.5" />
                  <span>{zh ? '含已归档' : 'Archived'}</span>
                </Button>
              </div>
            </div>

            {loading && projects.length === 0 ? (
              <div
                aria-busy="true"
                aria-label={t('common.loading')}
                className="grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]"
              >
                {Array.from({ length: 6 }).map((_, idx) => (
                  <div
                    key={idx}
                    className="flex min-h-[156px] min-w-0 flex-col justify-between gap-3 overflow-hidden rounded-xl border bg-card p-4 shadow-2xs"
                  >
                    <div className="space-y-2">
                      <div className="flex items-center gap-2">
                        <div className="size-2.5 shrink-0 animate-pulse rounded-full bg-muted/70" />
                        <div className="h-4 w-3/5 animate-pulse rounded bg-muted/70" />
                      </div>
                      <div className="h-3 w-full animate-pulse rounded bg-muted/45" />
                      <div className="h-3 w-2/3 animate-pulse rounded bg-muted/40" />
                    </div>
                    <div className="space-y-2 border-t border-border/50 pt-2.5">
                      <div className="h-3 w-3/4 animate-pulse rounded bg-muted/50" />
                      <div className="h-3 w-1/3 animate-pulse rounded bg-muted/45" />
                    </div>
                  </div>
                ))}
              </div>
            ) : filteredProjects.length === 0 ? (
              <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-dashed p-12 text-center">
                <AdminSectionIcon section="projects" badged size="md" />
                <div className="space-y-1">
                  <div className="text-sm font-medium text-foreground">
                    {zh ? '还没有创建项目空间' : 'No projects yet'}
                  </div>
                  <p className="max-w-md text-xs text-muted-foreground">
                    {zh
                      ? '创建一个项目来沉淀固定任务指令、背景资料和常用技能，让同主题多轮会话与交付产物清晰归档。'
                      : 'Create a project to keep shared instructions, knowledge notes, capabilities, and multi-session outputs organized.'}
                  </p>
                </div>
                <Button type="button" size="sm" className="gap-1.5" onClick={() => setCreateOpen(true)}>
                  <Plus className="size-4" />
                  <span>{zh ? '创建第一个项目' : 'Create First Project'}</span>
                </Button>
              </div>
            ) : (
              <div className="grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]">
                {filteredProjects.map((proj) => {
                  const accent = ACCENT_STYLES[proj.accent] ?? ACCENT_STYLES.slate;
                  const sessionCount = new Set([
                    ...proj.session_ids.filter((sid) => !erasedSessionIds.has(sid)),
                    ...Object.entries(sessionPrefs)
                      .filter(([sid, sp]) => sp.projectId === proj.project_id && !erasedSessionIds.has(sid))
                      .map(([sid]) => sid),
                  ]).size;
                  return (
                    <div
                      key={proj.project_id}
                      role="button"
                      tabIndex={0}
                      onClick={() => selectProject(proj.project_id)}
                      onKeyDown={(e) => {
                        if (e.target !== e.currentTarget) return;
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault();
                          selectProject(proj.project_id);
                        }
                      }}
                      className={cn(
                        'group flex min-w-0 cursor-pointer flex-col justify-between gap-3 overflow-hidden rounded-xl border bg-card p-4 shadow-2xs transition-[border-color,box-shadow] hover:border-primary/50 hover:shadow-sm',
                        proj.state === 'archived' && 'opacity-70',
                      )}
                    >
                      <div className="space-y-2">
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex min-w-0 items-center gap-2">
                            <span className="inline-flex size-7 shrink-0 items-center justify-center rounded-lg border border-border/70 bg-muted/50">
                              <FolderKanban className="size-3.5 text-muted-foreground" aria-hidden="true" />
                            </span>
                            <span className={cn('size-2 shrink-0 rounded-full', accent.dot)} />
                            <h3 className="truncate text-sm font-semibold text-foreground group-hover:text-primary">
                              {proj.name}
                            </h3>
                          </div>
                          {proj.state === 'archived' && (
                            <Badge variant="outline" className="inline-flex h-4 items-center gap-1 px-1.5 text-[10px]">
                              <StatusBadgeIcon status="archived" className="size-2.5 shrink-0" />
                              <span>{zh ? '已归档' : 'Archived'}</span>
                            </Badge>
                          )}
                        </div>
                        <p className="line-clamp-2 min-h-[32px] text-xs leading-relaxed text-muted-foreground">
                          {proj.description || proj.instructions || (zh ? '暂无项目说明' : 'No description yet')}
                        </p>
                      </div>

                      <div className="space-y-2.5 border-t border-border/50 pt-2.5">
                        <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground tabular-nums">
                          <span className="inline-flex items-center gap-1">
                            <MessageSquare className="size-3" />
                            {sessionCount} {zh ? '会话' : 'sessions'}
                          </span>
                          <span className="inline-flex items-center gap-1">
                            <BookOpen className="size-3" />
                            {proj.knowledge_notes.length} {zh ? '资料' : 'notes'}
                          </span>
                          <span className="inline-flex items-center gap-1">
                            <Blocks className="size-3" />
                            {proj.capability_ids.length} {zh ? '能力' : 'skills'}
                          </span>
                        </div>
                        <div className="flex items-center justify-between gap-2">
                          {onStartChatInProject && proj.state !== 'archived' ? (
                            <button
                              type="button"
                              disabled={disabledSessionSwitch}
                              onClick={(e) => {
                                e.stopPropagation();
                                onStartChatInProject(proj);
                              }}
                              className="inline-flex cursor-pointer items-center gap-1 text-xs font-medium text-primary hover:underline disabled:pointer-events-none disabled:opacity-50"
                            >
                              <Sparkles className="size-3" />
                              <span>{zh ? '发起对话' : 'Start Chat'}</span>
                            </button>
                          ) : (
                            <span className="text-[11px] text-muted-foreground">{zh ? '点击进入详情' : 'Open details'}</span>
                          )}
                          <div className="flex items-center gap-1">
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              className="size-6 text-muted-foreground hover:text-foreground"
                              aria-label={proj.state === 'archived' ? (zh ? '恢复项目' : 'Restore project') : zh ? '归档项目' : 'Archive project'}
                              title={proj.state === 'archived' ? (zh ? '恢复项目' : 'Restore') : zh ? '归档项目' : 'Archive'}
                              onClick={(e) => {
                                e.stopPropagation();
                                void handleToggleArchive(proj);
                              }}
                            >
                              {proj.state === 'archived' ? (
                                <ArchiveRestore className="size-3.5" />
                              ) : (
                                <Archive className="size-3.5" />
                              )}
                            </Button>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              className="size-6 text-muted-foreground hover:text-destructive"
                              aria-label={zh ? '删除项目' : 'Delete project'}
                              title={zh ? '删除项目' : 'Delete project'}
                              onClick={(e) => {
                                e.stopPropagation();
                                void handleDeleteProject(proj);
                              }}
                            >
                              <Trash2 className="size-3.5" />
                            </Button>
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ) : (
          /* Project Detail Workspace */
          <div className="mx-auto flex w-full min-w-0 max-w-6xl flex-col gap-5 px-4 py-4 sm:gap-6 sm:px-8 sm:py-6">
            <div className="flex flex-wrap items-start justify-between gap-3 rounded-xl border bg-card p-4 sm:gap-4 sm:p-5">
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <AdminSectionIcon section="projects" badged size="sm" />
                  <span className={cn('size-2.5 shrink-0 rounded-full', (ACCENT_STYLES[activeProject.accent] ?? ACCENT_STYLES.slate).dot)} />
                  <h1 className="truncate text-lg font-semibold text-foreground">{activeProject.name}</h1>
                  <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                    v{activeProject.version}
                  </Badge>
                  {defaultModel && (
                    <Badge variant="outline" className="inline-flex items-center gap-1 font-mono text-[10px]">
                      <ModelIcon modelId={defaultModel} className="size-3.5 shrink-0" />
                      <span className="max-w-[140px] truncate">
                        {defaultModel === AUTO_ROUTE_MODEL_ID ? (zh ? '自动路由' : 'Auto route') : defaultModel}
                      </span>
                    </Badge>
                  )}
                  {activeProject.state === 'archived' && (
                    <Badge variant="secondary" className="inline-flex items-center gap-1 text-[10px]">
                      <StatusBadgeIcon status="archived" className="size-3 shrink-0" />
                      <span>{zh ? '已归档' : 'Archived'}</span>
                    </Badge>
                  )}
                </div>
                {activeProject.description && (
                  <p className="max-w-2xl text-xs leading-relaxed text-muted-foreground">{activeProject.description}</p>
                )}
              </div>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-7 gap-1 px-2.5 text-xs"
                  onClick={() => void handleToggleArchive(activeProject)}
                >
                  {activeProject.state === 'archived' ? (
                    <>
                      <ArchiveRestore className="size-3.5" />
                      {zh ? '恢复' : 'Restore'}
                    </>
                  ) : (
                    <>
                      <Archive className="size-3.5" />
                      {zh ? '归档' : 'Archive'}
                    </>
                  )}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="xs"
                  className="h-7 gap-1 px-2.5 text-xs text-destructive hover:text-destructive"
                  onClick={() => void handleDeleteProject(activeProject)}
                >
                  <Trash2 className="size-3.5" />
                  {zh ? '删除' : 'Delete'}
                </Button>
              </div>
            </div>

            {/* Detail Tabs */}
            <div className="flex flex-nowrap items-center gap-1 overflow-x-auto border-b pb-2.5 text-xs sm:flex-wrap">
              {(
                [
                  { id: 'sessions', label: zh ? `项目会话 (${linkedSessionIds.length})` : `Sessions (${linkedSessionIds.length})`, icon: MessageSquare, tint: 'text-blue-600 dark:text-blue-400' },
                  { id: 'config', label: zh ? '指令与能力' : 'Instructions & Skills', icon: SlidersHorizontal, tint: 'text-indigo-600 dark:text-indigo-400' },
                  { id: 'notes', label: zh ? `项目资料 (${activeProject.knowledge_notes.length})` : `Knowledge (${activeProject.knowledge_notes.length})`, icon: BookOpen, tint: 'text-amber-600 dark:text-amber-400' },
                  { id: 'artifacts', label: zh ? '跨会话产物' : 'Artifacts', icon: FolderArchive, tint: 'text-emerald-600 dark:text-emerald-400' },
                ] as const
              ).map(({ id, label, icon: Icon, tint }) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => setDetailTab(id)}
                  className={cn(
                    'inline-flex shrink-0 cursor-pointer items-center gap-1.5 whitespace-nowrap rounded-lg px-2.5 py-1.5 font-medium tabular-nums transition-colors sm:px-3',
                    detailTab === id
                      ? 'bg-secondary text-foreground shadow-2xs'
                      : 'text-muted-foreground hover:bg-accent hover:text-foreground',
                  )}
                >
                  <Icon className={cn('size-3.5 shrink-0', detailTab === id ? tint : 'text-muted-foreground')} />
                  <span>{label}</span>
                </button>
              ))}
            </div>

            {/* Tab 1: Linked Sessions */}
            {detailTab === 'sessions' && (
              <div className="space-y-4">
                <div className="flex flex-col gap-2.5 rounded-xl border bg-card p-3.5 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between sm:gap-3 sm:p-4">
                  <div className="flex w-full min-w-0 items-center gap-2 sm:w-auto sm:flex-1">
                    <select
                      aria-label={zh ? '选择已有会话关联到此项目' : 'Select existing session to link'}
                      value={bindSessionPick}
                      onChange={(e) => setBindSessionPick(e.target.value)}
                      className="h-9 min-w-0 flex-1 rounded-md border bg-background px-2.5 text-xs sm:h-8 sm:max-w-xs"
                    >
                      <option value="">{zh ? '选择已有会话关联到此项目…' : 'Link an existing session…'}</option>
                      {unlinkedSessions.map((s) => (
                        <option key={s.session_id} value={s.session_id}>
                          {resolveSessionTitle(s.session_id)} ({s.session_id})
                        </option>
                      ))}
                    </select>
                    <Button
                      type="button"
                      variant="outline"
                      size="xs"
                      className="h-9 shrink-0 px-3 text-xs sm:h-8"
                      disabled={!bindSessionPick}
                      onClick={() => void handleBindSession(bindSessionPick)}
                    >
                      {zh ? '关联会话' : 'Link Session'}
                    </Button>
                  </div>
                  {onStartChatInProject && (
                    <Button
                      type="button"
                      size="xs"
                      disabled={disabledSessionSwitch}
                      className="h-9 w-full shrink-0 gap-1.5 px-3 text-xs sm:h-8 sm:w-auto"
                      onClick={() => onStartChatInProject(activeProject)}
                    >
                      <Plus className="size-3.5" />
                      {zh ? '使用项目指令新建对话' : 'New Chat with Project Context'}
                    </Button>
                  )}
                </div>

                {linkedSessionIds.length === 0 ? (
                  <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center text-xs text-muted-foreground">
                    <SectionIconBadge
                      tone="blue"
                      size="sm"
                      icon={<MessageSquare className="size-3.5 shrink-0" aria-hidden="true" />}
                    />
                    <span>
                      {zh ? '该项目尚未关联会话。可点击上方「使用项目指令新建对话」或关联已有会话。' : 'No sessions linked to this project yet.'}
                    </span>
                  </div>
                ) : (
                  <div className="divide-y rounded-xl border bg-card">
                    {linkedSessionIds.map((sid) => {
                      const sessionRecord = sessionById.get(sid);
                      const sessionModel = sessionRecord?.model || sessionRecord?.default_model || '';
                      return (
                      <div key={sid} className="flex items-center justify-between gap-3 px-4 py-3 text-xs">
                        <button
                          type="button"
                          disabled={disabledSessionSwitch}
                          onClick={() => onOpenSession?.(sid)}
                          className="flex min-w-0 flex-1 cursor-pointer items-center gap-2.5 text-left hover:text-primary disabled:pointer-events-none disabled:opacity-50"
                        >
                          <MessageSquare className="size-4 shrink-0 text-muted-foreground" />
                          <div className="min-w-0">
                            <div className="truncate font-medium">{resolveSessionTitle(sid)}</div>
                            <div className="truncate font-mono text-[10px] text-muted-foreground">{sid}</div>
                          </div>
                        </button>
                        <div className="flex shrink-0 items-center gap-2">
                          {sessionModel && (
                            <Badge variant="secondary" className="hidden items-center gap-1 font-mono text-[10px] sm:inline-flex">
                              <ModelIcon modelId={sessionModel} className="size-3.5 shrink-0" />
                              <span className="max-w-[120px] truncate">{sessionModel}</span>
                            </Badge>
                          )}
                          <Button
                            type="button"
                            variant="outline"
                            size="xs"
                            disabled={disabledSessionSwitch}
                            className="h-7 gap-1 px-2 text-[11px]"
                            onClick={() => onOpenSession?.(sid)}
                          >
                            <ExternalLink className="size-3" />
                            {zh ? '打开' : 'Open'}
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon-sm"
                            className="size-7 text-muted-foreground hover:text-destructive"
                            aria-label={zh ? '移出项目' : 'Unlink from project'}
                            title={zh ? '移出项目' : 'Unlink from project'}
                            onClick={() => void handleUnbindSession(sid)}
                          >
                            <Unlink className="size-3.5" />
                          </Button>
                        </div>
                      </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

            {/* Tab 2: Instructions & Capabilities */}
            {detailTab === 'config' && (
              <div className="space-y-5 rounded-xl border bg-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/60 pb-3.5">
                  <div className="flex items-center gap-2.5">
                    <AdminSectionIcon section="capabilities" badged size="sm" />
                    <div>
                      <div className="text-xs font-semibold text-foreground">
                        {zh ? '项目指令与能力配置' : 'Project Instructions & Capabilities'}
                      </div>
                      <div className="text-[11px] text-muted-foreground">
                        {zh ? '配置项目元信息、自动注入指令及默认启用的技能。' : 'Configure metadata, system instructions, and default bound skills.'}
                      </div>
                    </div>
                  </div>
                  {defaultModel && (
                    <Badge variant="outline" className="inline-flex items-center gap-1.5 font-mono text-[10.5px]">
                      <ModelIcon modelId={defaultModel} className="size-3.5 shrink-0" />
                      <span>
                        {defaultModel === AUTO_ROUTE_MODEL_ID ? (zh ? '自动路由' : 'Auto route') : defaultModel}
                      </span>
                    </Badge>
                  )}
                </div>
                <div className="grid gap-5 sm:grid-cols-2">
                  <div className="grid gap-2">
                    <Label htmlFor={`${idPrefix}-edit-name`} className="text-xs font-medium">
                      {zh ? '项目名称' : 'Project Name'}
                    </Label>
                    <Input
                      id={`${idPrefix}-edit-name`}
                      value={editName}
                      onChange={(e) => setEditName(e.target.value)}
                      className="h-9 text-xs"
                    />
                  </div>
                  <div className="grid gap-2">
                    <span className="text-xs leading-none font-medium">{zh ? '标识色' : 'Accent Color'}</span>
                    <div className="flex h-9 items-center gap-2.5">
                      {ACCENT_LIST.map((acc) => (
                        <button
                          key={acc}
                          type="button"
                          aria-label={zh ? ACCENT_STYLES[acc].labelZh : ACCENT_STYLES[acc].labelEn}
                          aria-pressed={editAccent === acc}
                          onClick={() => setEditAccent(acc)}
                          className={cn(
                            'size-6 cursor-pointer rounded-full border-2 transition-transform',
                            ACCENT_STYLES[acc].dot,
                            editAccent === acc ? 'scale-110 border-foreground ring-2 ring-foreground/20' : 'border-transparent opacity-70 hover:opacity-100',
                          )}
                        />
                      ))}
                    </div>
                  </div>
                </div>

                <div className="grid gap-2">
                  <Label htmlFor={`${idPrefix}-edit-desc`} className="text-xs font-medium">
                    {zh ? '项目简介' : 'Description'}
                  </Label>
                  <Input
                    id={`${idPrefix}-edit-desc`}
                    value={editDesc}
                    onChange={(e) => setEditDesc(e.target.value)}
                    placeholder={zh ? '一句话描述项目目标与范围' : 'Brief description of project scope'}
                    className="h-9 text-xs"
                  />
                </div>

                <div className="grid gap-2">
                  <Label htmlFor={`${idPrefix}-edit-inst`} className="text-xs font-medium">
                    {zh ? '项目专属指令（自动注入项目内新对话）' : 'Custom Project Instructions'}
                  </Label>
                  <Textarea
                    id={`${idPrefix}-edit-inst`}
                    value={editInstructions}
                    onChange={(e) => setEditInstructions(e.target.value)}
                    rows={5}
                    placeholder={
                      zh
                        ? '例如：所有输出使用中文并附带数据来源；优先生成可预览的 Markdown 报告与 CSV 明细…'
                        : 'E.g. Always cite verified sources, produce structured Markdown reports and downloadable CSV tables…'
                    }
                    className="text-xs leading-relaxed"
                  />
                </div>

                <div className="grid gap-2.5">
                  <span className="text-xs leading-none font-medium">
                    {zh ? '项目默认能力 / 技能绑定' : 'Bound Project Capabilities & Skills'}
                  </span>
                  {entitledSkills.length === 0 ? (
                    <p className="text-xs text-muted-foreground">
                      {zh ? '当前应用暂无可绑定的已开通技能。' : 'No entitled skills available to bind.'}
                    </p>
                  ) : (
                    <div className="flex flex-wrap gap-2">
                      {entitledSkills.map((sk) => {
                        const selected = editCaps.includes(sk.id);
                        return (
                          <button
                            key={sk.id}
                            type="button"
                            aria-pressed={selected}
                            onClick={() =>
                              setEditCaps((prev) =>
                                prev.includes(sk.id) ? prev.filter((id) => id !== sk.id) : [...prev, sk.id],
                              )
                            }
                            className={cn(
                              'inline-flex cursor-pointer items-center gap-1.5 rounded-full border px-3 py-1 text-xs transition-colors',
                              selected
                                ? 'border-primary bg-primary/10 font-medium text-primary'
                                : 'border-border bg-background text-muted-foreground hover:text-foreground',
                            )}
                          >
                            {selected ? (
                              <Check className="size-3 shrink-0" />
                            ) : (
                              <SkillVisualIcon skillId={sk.id} category={sk.category} className="size-3 shrink-0" />
                            )}
                            <span>{resolveLocalizedText(sk.name, locale)}</span>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="flex items-center justify-end gap-2 border-t pt-4">
                  <Button type="button" size="sm" disabled={savingConfig || !editName.trim()} onClick={() => void handleSaveConfig()}>
                    {savingConfig ? <Loader2 className="size-3.5 animate-spin" /> : zh ? '保存配置' : 'Save Changes'}
                  </Button>
                </div>
              </div>
            )}

            {/* Tab 3: Knowledge Notes */}
            {detailTab === 'notes' && (
              <div className="space-y-4">
                <form onSubmit={(e) => void handleAddNote(e)} className="grid gap-4 rounded-xl border bg-card p-5">
                  <div className="flex items-center gap-2.5 text-xs font-semibold text-foreground">
                    <SectionIconBadge
                      tone="amber"
                      size="sm"
                      icon={<BookOpen className="size-3.5 shrink-0" aria-hidden="true" />}
                    />
                    <span>{zh ? '添加项目参考资料 / 规范片段' : 'Add Reference Note'}</span>
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor={`${idPrefix}-note-title`} className="text-xs font-medium">
                      {zh ? '资料标题' : 'Title'}
                    </Label>
                    <Input
                      id={`${idPrefix}-note-title`}
                      value={noteTitle}
                      onChange={(e) => setNoteTitle(e.target.value)}
                      placeholder={zh ? '例如：品牌视觉规范、API 约定、指标口径' : 'e.g. Brand Guidelines, KPI Definitions'}
                      className="h-9 text-xs"
                    />
                  </div>
                  <div className="grid gap-2">
                    <Label htmlFor={`${idPrefix}-note-content`} className="text-xs font-medium">
                      {zh ? '正文内容' : 'Content'}
                    </Label>
                    <Textarea
                      id={`${idPrefix}-note-content`}
                      value={noteContent}
                      onChange={(e) => setNoteContent(e.target.value)}
                      rows={3}
                      placeholder={zh ? '新建项目对话时可自动作为上下文背景参考' : 'Reference content used as grounding context for project sessions'}
                      className="text-xs"
                    />
                  </div>
                  <div className="flex justify-end">
                    <Button type="submit" size="xs" className="h-8 gap-1 px-3 text-xs" disabled={!noteTitle.trim()}>
                      <Plus className="size-3.5" />
                      {zh ? '添加资料' : 'Add Note'}
                    </Button>
                  </div>
                </form>

                {activeProject.knowledge_notes.length === 0 ? (
                  <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-8 text-center text-xs text-muted-foreground">
                    <SectionIconBadge
                      tone="amber"
                      size="sm"
                      icon={<BookOpen className="size-3.5 shrink-0" aria-hidden="true" />}
                    />
                    <span>
                      {zh ? '暂无项目资料。添加背景规范或术语口径后，项目内新对话可自动复用。' : 'No knowledge notes yet.'}
                    </span>
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 sm:grid-cols-[repeat(2,minmax(0,1fr))]">
                    {activeProject.knowledge_notes.map((note) => (
                      <div key={note.note_id} className="flex min-w-0 flex-col justify-between gap-2 overflow-hidden rounded-xl border bg-card p-4">
                        <div className="space-y-1.5">
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex items-center gap-1.5 text-xs font-semibold">
                              <FileText className="size-3.5 text-primary" />
                              <span>{note.title}</span>
                            </div>
                            <Button
                              type="button"
                              variant="ghost"
                              size="icon-sm"
                              className="size-6 text-muted-foreground hover:text-destructive"
                              aria-label={zh ? `删除资料 ${note.title}` : `Delete note ${note.title}`}
                              onClick={() => void handleDeleteNote(note.note_id)}
                            >
                              <Trash2 className="size-3" />
                            </Button>
                          </div>
                          <p className="whitespace-pre-wrap text-xs leading-relaxed text-muted-foreground">
                            {note.content || (zh ? '（无正文）' : '(Empty)')}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Tab 4: Cross-Session Project Artifacts */}
            {detailTab === 'artifacts' && (
              <div className="space-y-3">
                {artifactsNotice && (
                  <div className="flex items-center gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3.5 py-2 text-xs text-amber-700 dark:text-amber-300">
                    <AlertCircle className="size-3.5 shrink-0" />
                    <span>{artifactsNotice}</span>
                  </div>
                )}
                {artifactsLoading ? (
                  <div className="rounded-xl border border-dashed p-10 text-center text-xs text-muted-foreground">
                    <Loader2 className="mx-auto mb-2 size-4 animate-spin" />
                    {t('common.loading')}
                  </div>
                ) : projectArtifacts.length === 0 ? (
                  <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-dashed p-10 text-center text-xs text-muted-foreground">
                    <AdminSectionIcon section="library" badged size="sm" />
                    <span>
                      {zh ? '当前项目关联的会话中尚未产生交付产物。' : 'No delivered artifacts across sessions in this project yet.'}
                    </span>
                  </div>
                ) : (
                  <div className="grid grid-cols-[minmax(0,1fr)] gap-3 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(3,minmax(0,1fr))]">
                    {projectArtifacts.map((item) => (
                      <div
                        key={`${item.sessionId}:${item.file.revision_id}`}
                        role="button"
                        tabIndex={0}
                        onClick={() => void openArtifactPreview(item)}
                        onKeyDown={(e) => {
                          if (e.target !== e.currentTarget) return;
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            void openArtifactPreview(item);
                          }
                        }}
                        className="flex min-w-0 cursor-pointer flex-col justify-between gap-3 overflow-hidden rounded-xl border bg-card p-4 transition-colors hover:border-primary/50"
                      >
                        <div className="flex items-start gap-2.5">
                          <span className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg border bg-muted/40">
                            <FileTypeIcon
                              filename={item.file.filename}
                              mediaType={item.file.media_type}
                              className="size-4"
                            />
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="truncate text-xs font-semibold">{item.file.filename}</div>
                            <div className="truncate font-mono text-[10px] text-muted-foreground">
                              {resolveSessionTitle(item.sessionId)}
                            </div>
                          </div>
                        </div>
                        <div className="flex items-center justify-between border-t pt-2 text-[11px]">
                          <span className="inline-flex items-center gap-1 font-medium text-primary">
                            <Eye className="size-3" />
                            {zh ? '预览' : 'Preview'}
                          </span>
                          <div className="flex items-center gap-2.5">
                            <button
                              type="button"
                              disabled={disabledSessionSwitch}
                              onClick={(e) => {
                                e.stopPropagation();
                                onOpenSession?.(item.sessionId, item.file.revision_id);
                              }}
                              className="cursor-pointer text-muted-foreground hover:text-foreground disabled:opacity-50"
                            >
                              {zh ? '原会话' : 'Session'}
                            </button>
                            <a
                              href={deliveryPath(item.sessionId, item.file.revision_id, 'content')}
                              download={item.file.filename}
                              onClick={(e) => e.stopPropagation()}
                              className="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground"
                            >
                              <Download className="size-3" />
                              {zh ? '下载' : 'Download'}
                            </a>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Create Project Dialog (shadcn Radix Dialog: proper focus trap, Esc, scroll & crisp Label/Input spacing) */}
      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="app-scroll-viewport max-h-[calc(100dvh-2rem)] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <div className="flex items-start gap-3">
              <AdminSectionIcon section="projects" badged size="sm" className="mt-0.5" />
              <div className="min-w-0 space-y-1">
                <DialogTitle>{zh ? '新建项目空间' : 'Create Project'}</DialogTitle>
                <DialogDescription>
                  {zh
                    ? '为同主题多轮任务配置专属指令、参考资料与常用能力。'
                    : 'Configure shared instructions, notes, and capabilities for related conversations.'}
                </DialogDescription>
              </div>
            </div>
          </DialogHeader>
          <form onSubmit={(e) => void handleCreate(e)} className="grid gap-4 pt-1">
            <div className="grid gap-2">
              <Label htmlFor={`${idPrefix}-new-name`} className="text-xs font-medium">
                {zh ? '项目名称 *' : 'Project Name *'}
              </Label>
              <Input
                id={`${idPrefix}-new-name`}
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder={zh ? '例如：Q4 财务分析、新品发布文案' : 'e.g. Q4 Financial Review'}
                autoFocus
                className="h-9 text-xs"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor={`${idPrefix}-new-desc`} className="text-xs font-medium">
                {zh ? '简介' : 'Description'}
              </Label>
              <Input
                id={`${idPrefix}-new-desc`}
                value={newDesc}
                onChange={(e) => setNewDesc(e.target.value)}
                placeholder={zh ? '可选：说明项目背景或交付目标' : 'Optional project overview'}
                className="h-9 text-xs"
              />
            </div>
            <div className="grid gap-2">
              <span className="text-xs leading-none font-medium">{zh ? '标识色' : 'Accent'}</span>
              <div className="flex items-center gap-2.5 pt-0.5">
                {ACCENT_LIST.map((acc) => (
                  <button
                    key={acc}
                    type="button"
                    aria-label={zh ? ACCENT_STYLES[acc].labelZh : ACCENT_STYLES[acc].labelEn}
                    aria-pressed={newAccent === acc}
                    onClick={() => setNewAccent(acc)}
                    className={cn(
                      'size-6 cursor-pointer rounded-full border-2 transition-transform',
                      ACCENT_STYLES[acc].dot,
                      newAccent === acc ? 'scale-110 border-foreground ring-2 ring-foreground/20' : 'border-transparent opacity-70 hover:opacity-100',
                    )}
                  />
                ))}
              </div>
            </div>
            <div className="grid gap-2">
              <Label htmlFor={`${idPrefix}-new-inst`} className="text-xs font-medium">
                {zh ? '项目专属指令' : 'Custom Instructions'}
              </Label>
              <Textarea
                id={`${idPrefix}-new-inst`}
                value={newInstructions}
                onChange={(e) => setNewInstructions(e.target.value)}
                rows={4}
                placeholder={zh ? '可选：为该项目下的对话定义统一输出规范与约束' : 'Optional instructions for conversations in this project'}
                className="text-xs leading-relaxed"
              />
            </div>
            <DialogFooter className="pt-2">
              <Button type="button" variant="outline" size="sm" onClick={() => setCreateOpen(false)}>
                {t('common.cancel')}
              </Button>
              <Button type="submit" size="sm" disabled={!newName.trim() || creating}>
                {creating ? <Loader2 className="size-3.5 animate-spin" /> : zh ? '创建项目' : 'Create Project'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Project Artifact Preview Dialog (shadcn Radix Dialog + sequence/scope guarded) */}
      <Dialog open={Boolean(previewArtifact)} onOpenChange={(open) => !open && closeArtifactPreview()}>
        <DialogContent className="flex h-[min(88dvh,840px)] max-w-[min(94vw,1200px)] flex-col gap-0 overflow-hidden p-0 sm:max-w-[min(94vw,1200px)]">
          <DialogHeader className="flex h-12 shrink-0 flex-row items-center justify-between border-b bg-muted/25 px-4 pr-12">
            <DialogTitle className="truncate text-xs font-semibold">
              {previewArtifact?.file.filename ?? ''}
            </DialogTitle>
            <DialogDescription className="sr-only">
              {zh ? '项目关联产物预览' : 'Project artifact preview'}
            </DialogDescription>
          </DialogHeader>
          <div className="flex min-h-0 flex-1 flex-col overflow-hidden bg-background">
            {previewLoading ? (
              <div className="flex flex-1 items-center justify-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="size-4 animate-spin" />
                {zh ? '正在加载预览…' : 'Loading preview…'}
              </div>
            ) : previewError ? (
              <div className="flex flex-1 flex-col items-center justify-center gap-2 overflow-y-auto p-6 text-center text-xs">
                <AlertCircle className="size-6 text-destructive" />
                <div className="font-medium text-foreground">{zh ? '产物预览加载失败' : 'Failed to load preview'}</div>
                <div className="max-w-md break-words font-mono text-[11px] text-muted-foreground">{previewError}</div>
              </div>
            ) : previewDescriptor && previewArtifact ? (
              <PreviewHost
                descriptor={previewDescriptor}
                csrfToken={csrf}
                tenantId={tenantId}
                sessionId={previewArtifact.sessionId}
                borderless
                className="h-full min-h-0 flex-1 rounded-none border-0 shadow-none"
                onDescriptorUpdated={(next) => {
                  if (activePreviewKeyRef.current === `${previewArtifact.sessionId}:${previewArtifact.file.revision_id}`) {
                    setPreviewDescriptor(next);
                  }
                }}
              />
            ) : null}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
